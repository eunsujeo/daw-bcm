package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.CatalogAssets
import com.whatto.bcm.ledger.usecase.AddressBalances
import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.store.ClaimedTransfer
import com.whatto.bcm.transfer.store.ExecutorStore
import com.whatto.bcm.transfer.store.StoredLeg
import com.whatto.bcm.transfer.store.VendorAttempt
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration
import java.util.UUID

/** 실행기 시간 설정(transfer.md 3절, 결정 14). */
data class ExecutorTiming(
    val lease: Duration,
    val statusInterval: Duration,
    val balanceInterval: Duration,
    val holdInterval: Duration,
    /** 벤더에 생겼는지 모를 때 첫 찾기까지·백오프 시작. */
    val unknownBackoff: Duration,
    /** 제출 기록부터 이 시간 안에서만 잠시 불가를 다시 찾고, 넘으면 보류. */
    val unknownWindow: Duration,
)

/**
 * 송금 하나 선점해 처리(transfer.md 3·4절) — 한 번 선점에 벤더 호출은 하나. 벤더 호출은 트랜잭션 밖.
 * 처리 중 예외면 해제하지 않는다(선점 만료 뒤 다시).
 */
class ProcessTransfers internal constructor(
    private val store: ExecutorStore,
    private val port: TransferPort,
    private val assets: CatalogAssets,
    private val balances: AddressBalances,
    private val events: TransferEvents,
    private val statusCheck: StatusCheck,
    private val tx: TransactionTemplate,
    private val timing: ExecutorTiming,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    /** 하나 처리했으면 true, 고를 것이 없으면 false. */
    fun runOnce(): Boolean {
        val token = UUID.randomUUID().toString()
        val claimed = tx.execute { store.claim(token, timing.lease) } ?: return false
        val next = try {
            handle(claimed, token)
        } catch (e: Exception) {
            // 해제하지 않는다 — 선점 만료 뒤 다시 고른다. 경보에 송금 id를 싣게 감싼다
            throw TransferProcessException(claimed.id, e)
        }
        tx.execute { store.release(claimed.id, token, next) }
        return true
    }

    private fun handle(claimed: ClaimedTransfer, token: String): Duration = when {
        claimed.status == "REQUESTED" && !claimed.submitted && claimed.holdReason == null -> submit(claimed, token)

        // 벤더 쪽 시도가 없는 보류 — 벤더를 부르지 않는다
        !claimed.submitted -> timing.holdInterval

        claimed.attempt?.vendorTransferId == null -> findUnknown(claimed, token, checkNotNull(claimed.attempt))

        else -> statusCheck.run(claimed, token, target(claimed, claimed.legs.single()))
    }

    private fun target(claimed: ClaimedTransfer, leg: StoredLeg): SendTarget {
        val asset = assets.get(AssetKey(claimed.network, leg.symbol))
            ?: error("카탈로그에 없는 자산: ${claimed.id} ${claimed.network} ${leg.symbol}")
        val wallet = store.vendorWallet(claimed.network, claimed.from)
            ?: error("보내는 주소의 벤더 지갑이 없다: ${claimed.id}")
        return SendTarget("${claimed.id}-a1", asset, wallet, leg.to, leg.amount)
    }

    private fun submit(claimed: ClaimedTransfer, token: String): Duration {
        // 이동 하나만 접수한다(transfer.md 2절)
        val leg = claimed.legs.single()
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
        val target = target(claimed, leg)
        val request = port.request(target)
        // 제출 기록을 못 하면(정지·선점 잃음·이미 기록) 보내지 않는다
        if (tx.execute { store.recordSubmit(claimed.id, token, request) } != 1) return timing.statusInterval
        val reply = port.submit(target, request)
        // 응답 원문은 반영과 따로 먼저 커밋 — 반영이 실패해도 남게
        val response = when (reply) {
            is SubmitReply.Created -> reply.response
            is SubmitReply.Failed -> reply.response
            is SubmitReply.Unknown -> reply.response
        }
        response?.let { r -> tx.execute { store.logResponse(claimed.id, 1, "SUBMIT", r.httpStatus, r.body) } }
        return tx.execute {
            when (reply) {
                is SubmitReply.Created -> {
                    store.markCreated(claimed.id, token, reply.vendorTransferId, reply.vendorStatus)
                    timing.statusInterval
                }

                is SubmitReply.Failed -> {
                    // 체인 전 실패 — txHash null, 시각은 BCM이 거절을 받아 반영한 시각
                    store.markFailed(claimed.id, token, reply.reason?.name)?.let {
                        events.append(claimed.externalTxId, listOf("FAILED"), null, it.toInstant())
                    }
                    timing.statusInterval
                }

                // 다음 선점에서 벤더에 생겼는지 모름 조회
                is SubmitReply.Unknown -> timing.unknownBackoff
            }
        }!!
    }

    /**
     * 벤더에 생겼는지 모름 — 새로 만들지 않고 저장한 요청으로 찾는다(transfer.md 6절).
     * 잠시 불가면 제출 기록부터 [ExecutorTiming.unknownWindow] 안에서 백오프(지난 시간만큼 — 두 배씩, 창 끝까지), 넘으면 보류.
     */
    private fun findUnknown(claimed: ClaimedTransfer, token: String, attempt: VendorAttempt): Duration {
        val leg = claimed.legs.single()
        val target = target(claimed, leg)
        if (!port.request(target).contentEquals(attempt.request)) return hold(claimed, token, REQUEST_CHANGED)
        // 찾기가 곧 다시 보내기인 벤더는 정지 중 찾지 않는다 — 제출 기록과 같은 정지 확인(transfer.md 6절·10.8절).
        // 그대로 두고 다음 확인 때 다시 본다
        if (port.findResends && tx.execute { store.mayFind(claimed.id, token) } != true) {
            return if (claimed.holdReason != null) timing.holdInterval else timing.statusInterval
        }
        val reply = port.find(target, attempt.request)
        val response = when (reply) {
            is FindReply.Found -> reply.response
            is FindReply.NotFound -> reply.response
            is FindReply.Retry -> reply.response
        }
        response?.let { r -> tx.execute { store.logResponse(claimed.id, 1, "FIND", r.httpStatus, r.body) } }
        return when (reply) {
            is FindReply.Found -> {
                tx.execute { store.markCreated(claimed.id, token, reply.vendorTransferId, reply.vendorStatus) }
                timing.statusInterval
            }

            is FindReply.NotFound -> hold(claimed, token, UNKNOWN_OUTCOME)

            is FindReply.Retry -> {
                val since = checkNotNull(claimed.sinceSubmit)
                when {
                    since >= timing.unknownWindow -> hold(claimed, token, UNKNOWN_OUTCOME)

                    claimed.holdReason != null -> timing.holdInterval

                    // 지난 시간만큼(두 배씩)·Retry-After 이상, 단 창의 남은 시간까지 — 마지막 찾기가 창 끝에서
                    else -> minOf(
                        maxOf(timing.unknownBackoff, since, Duration.ofSeconds(reply.retryAfterSeconds ?: 0)),
                        timing.unknownWindow - since,
                    )
                }
            }
        }
    }

    private fun hold(claimed: ClaimedTransfer, token: String, reason: String): Duration {
        if (tx.execute { store.hold(claimed.id, token, reason) } == 1) {
            log.warn("alert=TRANSFER_HELD bcTxId={} holdReason={}", claimed.id, reason)
        }
        return timing.holdInterval
    }

    private companion object {
        const val UNKNOWN_OUTCOME = "UNKNOWN_OUTCOME"
        const val REQUEST_CHANGED = "REQUEST_CHANGED"
    }
}

/** 선점한 송금 하나를 처리하다 난 예외 — [bcTxId]를 경보에 싣는다. */
class TransferProcessException(val bcTxId: String, cause: Exception) : RuntimeException("bcTxId=$bcTxId", cause)
