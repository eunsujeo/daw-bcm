package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.TransferAccounts
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.CatalogAssets
import com.whatto.bcm.common.usecase.Outbox
import com.whatto.bcm.ledger.usecase.AddressBalances
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorResponse
import com.whatto.bcm.transfer.store.ClaimedTransfer
import com.whatto.bcm.transfer.store.ExecutorStore
import com.whatto.bcm.transfer.store.TransferStore
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration
import java.time.OffsetDateTime
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.UUID

/** 실행기 시간 설정(transfer.md 3절, 결정 14). */
data class ExecutorTiming(
    val lease: Duration,
    val statusInterval: Duration,
    val balanceInterval: Duration,
    val holdInterval: Duration,
    val unknownBackoff: Duration,
)

/**
 * 송금 하나 선점해 처리(transfer.md 3·4절) — 한 번 선점에 벤더 호출은 하나. 벤더 호출은 트랜잭션 밖.
 * 처리 중 예외면 해제하지 않는다(선점 만료 뒤 다시).
 */
class ProcessTransfers internal constructor(
    private val store: ExecutorStore,
    private val transfers: TransferStore,
    private val port: TransferPort,
    private val assets: CatalogAssets,
    private val balances: AddressBalances,
    private val accounts: TransferAccounts,
    private val outbox: Outbox,
    private val tx: TransactionTemplate,
    private val timing: ExecutorTiming,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    /** 하나 처리했으면 true, 고를 것이 없으면 false. */
    fun runOnce(): Boolean {
        val token = UUID.randomUUID().toString()
        val claimed = tx.execute { store.claim(token, timing.lease) } ?: return false
        val next = handle(claimed, token)
        tx.execute { store.release(claimed.id, token, next) }
        return true
    }

    private fun handle(claimed: ClaimedTransfer, token: String): Duration = when {
        claimed.status == "REQUESTED" && !claimed.submitted && claimed.holdReason == null -> submit(claimed, token)

        // 벤더 쪽 시도가 없는 보류 — 벤더를 부르지 않는다
        !claimed.submitted -> timing.holdInterval

        // 상태 확인·벤더에 생겼는지 모름 조회는 다음 단계에서 채운다 — 지금은 벤더를 부르지 않고 기다림
        claimed.holdReason != null -> timing.holdInterval

        claimed.status == "REQUESTED" -> timing.unknownBackoff

        else -> timing.statusInterval
    }

    private fun submit(claimed: ClaimedTransfer, token: String): Duration {
        // 이동 둘 이상은 보낼 길(묶음 실행)이 설계 전 — 보내지 않고 보류(사용자 결정 대기)
        val leg = claimed.legs.singleOrNull() ?: return holdUnsent(claimed, token, MULTI_LEG)
        val asset = assets.get(AssetKey(claimed.network, leg.symbol))
            ?: error("카탈로그에 없는 자산: ${claimed.id} ${claimed.network} ${leg.symbol}")
        val wallet = store.vendorWallet(claimed.network, claimed.from)
            ?: error("보내는 주소의 벤더 지갑이 없다: ${claimed.id}")
        if (claimed.type == TransferTypes.WITHDRAWAL) {
            val balance = balances.of(claimed.network, claimed.from, leg.symbol)
            if (balance < leg.amount) {
                log.warn(
                    "alert=WITHDRAWAL_BALANCE_SHORT bcTxId={} network={} address={} symbol={} balance={} amount={}",
                    claimed.id,
                    claimed.network,
                    claimed.from,
                    leg.symbol,
                    balance.toPlainString(),
                    leg.amount.toPlainString(),
                )
                return timing.balanceInterval
            }
        }
        val target = SendTarget("${claimed.id}-a1", asset, wallet, leg.to, leg.amount)
        val request = port.request(target)
        // 제출 기록을 못 하면(정지·선점 잃음·이미 기록) 보내지 않는다
        if (tx.execute { store.recordSubmit(claimed.id, token, request) } != 1) return timing.statusInterval
        val reply = port.submit(target, request)
        return tx.execute {
            when (reply) {
                is SubmitReply.Created -> {
                    record(claimed.id, reply.response)
                    store.markCreated(claimed.id, token, reply.vendorTransferId, reply.vendorStatus)
                    timing.statusInterval
                }

                is SubmitReply.Failed -> {
                    record(claimed.id, reply.response)
                    store.markFailed(claimed.id, token, reply.reason?.name)?.let { failed(claimed, it) }
                    timing.statusInterval
                }

                // 레그 하나 — 다음 선점에서 벤더에 생겼는지 모름 조회
                is SubmitReply.Unknown -> {
                    reply.response?.let { record(claimed.id, it) }
                    timing.unknownBackoff
                }
            }
        }!!
    }

    private fun holdUnsent(claimed: ClaimedTransfer, token: String, reason: String): Duration {
        if (tx.execute { store.holdUnsent(claimed.id, token, reason) } == 1) {
            log.warn("alert=TRANSFER_HELD bcTxId={} holdReason={}", claimed.id, reason)
        }
        return timing.holdInterval
    }

    private fun record(id: String, response: VendorResponse) =
        store.logResponse(id, 1, "SUBMIT", response.httpStatus, response.body)

    // 체인 전 실패 — txHash null(asyncapi FAILED), 시각은 BCM이 실패를 반영한 시각
    private fun failed(claimed: ClaimedTransfer, at: OffsetDateTime) {
        val stored = transfers.find(claimed.externalTxId) ?: error("송금이 없다: ${claimed.id}")
        val legs = legViews(stored, ownersOf(accounts, listOf(stored)))
        outbox.append(
            stored.id,
            listOf(
                mapOf(
                    "kind" to stored.type,
                    "tid" to stored.tid,
                    "status" to "FAILED",
                    "bcTxId" to stored.id,
                    "occurredAt" to TIME.format(at.withOffsetSameInstant(ZoneOffset.UTC)),
                    "network" to stored.network,
                    "txHash" to null,
                    "externalTxId" to stored.externalTxId,
                    "replacedTxHashes" to emptyList<String>(),
                    "failureReason" to stored.failureReason,
                    "legs" to legs.map {
                        mapOf(
                            "symbol" to it.symbol,
                            "from" to it.from,
                            "to" to it.to,
                            "amount" to it.amount,
                            "fromAccountId" to it.fromAccountId,
                            "toAccountId" to it.toAccountId,
                            "fromPool" to it.fromPool,
                            "toPool" to it.toPool,
                        )
                    },
                ),
            ),
        )
    }

    private companion object {
        const val MULTI_LEG = "MULTI_LEG_UNSUPPORTED"
        val TIME: DateTimeFormatter = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'")
    }
}
