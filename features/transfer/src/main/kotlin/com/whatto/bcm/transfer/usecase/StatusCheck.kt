package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.ledger.usecase.LedgerLine
import com.whatto.bcm.ledger.usecase.LedgerReasons
import com.whatto.bcm.ledger.usecase.PostLedger
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.store.ClaimedTransfer
import com.whatto.bcm.transfer.store.ExecutorStore
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.math.BigDecimal
import java.time.Duration
import java.time.Instant

/** 상태 확인 한 번의 판단(transfer.md 3.1·5절) — 지금 상태·보류·앞서 본 해시와 벤더 응답으로. */
internal sealed interface StatusPlan {
    data object Keep : StatusPlan

    data class Hold(val reason: String) : StatusPlan

    /** [steps]는 낼 이벤트(못 본 앞 단계부터), [at]이 null이면 BCM이 반영한 시각. */
    data class Advance(
        val to: String,
        val steps: List<String>,
        val txHash: String?,
        val at: Instant?,
        val failureReason: String?,
    ) : StatusPlan
}

internal fun planStatus(status: String, held: Boolean, seenHash: String?, reply: StatusReply): StatusPlan {
    fun hashChanged(hash: String?) = seenHash != null && hash != seenHash
    fun hold(reason: String) = if (held) StatusPlan.Keep else StatusPlan.Hold(reason)
    fun broadcastFirst(hash: String?) = if (hash != null && status == SUBMITTED) listOf(BROADCAST) else emptyList()
    return when (reply) {
        is StatusReply.Unavailable -> StatusPlan.Keep

        is StatusReply.Hold -> hold(reply.reason.name)

        // 보류는 종결을 볼 때만 푼다
        is StatusReply.Pending -> when {
            reply.txHash != null && hashChanged(reply.txHash) -> hold(TX_HASH_CHANGED)
            held || reply.txHash == null || status != SUBMITTED -> StatusPlan.Keep
            else -> StatusPlan.Advance(BROADCAST, listOf(BROADCAST), reply.txHash, reply.at, null)
        }

        is StatusReply.Finalized ->
            if (hashChanged(reply.txHash)) {
                hold(TX_HASH_CHANGED)
            } else {
                // 블록 포함을 따로 알리는 벤더가 없어 확정 때 CONFIRMED를 함께 낸다
                StatusPlan.Advance(
                    FINALIZED,
                    broadcastFirst(reply.txHash) + CONFIRMED + FINALIZED,
                    reply.txHash,
                    reply.at,
                    null,
                )
            }

        // 앞서 본 해시가 실패 관찰에서 사라지거나 바뀌면 보류
        is StatusReply.Failed ->
            if (hashChanged(reply.txHash)) {
                hold(TX_HASH_CHANGED)
            } else {
                StatusPlan.Advance(
                    FAILED,
                    broadcastFirst(reply.txHash) + FAILED,
                    reply.txHash,
                    reply.at,
                    reply.reason?.name,
                )
            }

        is StatusReply.Dropped ->
            if (hashChanged(reply.txHash)) {
                hold(TX_HASH_CHANGED)
            } else {
                StatusPlan.Advance(
                    DROPPED,
                    broadcastFirst(reply.txHash) + DROPPED,
                    reply.txHash,
                    reply.at,
                    DROPPED_BY_CHAIN,
                )
            }
    }
}

/**
 * 벤더 id가 있는 송금의 상태 확인(transfer.md 5절, 10절 흐름) — 벤더 호출 하나, 응답 기록은 벤더 상태나 판단이 바뀔 때만 따로 커밋,
 * 반영은 내 토큰일 때만 한 트랜잭션(송금·시도·상태 기록·이벤트·확정이면 원장).
 */
internal class StatusCheck(
    private val store: ExecutorStore,
    private val port: TransferPort,
    private val events: TransferEvents,
    private val ledger: PostLedger,
    private val tx: TransactionTemplate,
    private val timing: ExecutorTiming,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    fun run(claimed: ClaimedTransfer, token: String, target: SendTarget): Duration {
        val attempt = checkNotNull(claimed.attempt)
        val held = claimed.holdReason != null
        val reply = port.status(target, checkNotNull(attempt.vendorTransferId))
        val plan = planStatus(claimed.status, held, attempt.txHash, reply)
        val vendorStatus = vendorStatus(reply)
        val statusChanged = vendorStatus != null && vendorStatus != attempt.vendorStatus
        // 그대로여도(보류 중 진행 등) 처음 본 해시는 남긴다 — 뒤에 다른 해시로 종결되면 보류하게
        val firstHash = (reply as? StatusReply.Pending)?.txHash?.takeIf { attempt.txHash == null }
        val response = response(reply)
        // 저절로 풀리지 않을 거절(429 아닌 4xx)은 판단 없이 그대로 두되 응답을 남기고 경보 — 조용히 머물지 않게
        val rejected = reply is StatusReply.Unavailable && response != null &&
            response.httpStatus in 400..499 && response.httpStatus != 429
        if (response != null && (statusChanged || firstHash != null || plan != StatusPlan.Keep || rejected)) {
            tx.execute { store.logResponse(claimed.id, 1, "STATUS", response.httpStatus, response.body) }
        }
        if (rejected) {
            log.warn("alert=TRANSFER_STATUS_REJECTED bcTxId={} httpStatus={}", claimed.id, response.httpStatus)
        }
        val waiting = if (held) timing.holdInterval else timing.statusInterval
        return tx.execute {
            when (plan) {
                StatusPlan.Keep -> {
                    if (statusChanged || firstHash != null) {
                        store.updateAttempt(claimed.id, token, vendorStatus, firstHash)
                    }
                    waiting
                }

                is StatusPlan.Hold -> {
                    if (store.hold(claimed.id, token, plan.reason) == 1) {
                        store.updateAttempt(claimed.id, token, vendorStatus, null)
                        log.warn("alert=TRANSFER_HELD bcTxId={} holdReason={}", claimed.id, plan.reason)
                    }
                    timing.holdInterval
                }

                is StatusPlan.Advance -> {
                    val changedAt = store.advance(claimed.id, token, claimed.status, plan.to, plan.failureReason)
                    if (changedAt != null) {
                        store.updateAttempt(claimed.id, token, vendorStatus, plan.txHash)
                        val at = plan.at ?: changedAt.toInstant()
                        events.append(claimed.externalTxId, plan.steps, plan.txHash, at)
                        if (plan.to == FINALIZED) ledger.post(ledgerLines(claimed))
                    }
                    timing.statusInterval
                }
            }
        }!!
    }

    // 확정 — 출금은 보낸 주소 −, 내부 이동은 이동마다 보낸 주소 −·받은 주소 +(ledger.md 1절)
    private fun ledgerLines(claimed: ClaimedTransfer): List<LedgerLine> = claimed.legs.flatMapIndexed { i, leg ->
        fun line(reason: String, address: String, amount: BigDecimal) =
            LedgerLine(claimed.id, i, reason, claimed.network, address, leg.symbol, amount)
        if (claimed.type == TransferTypes.INTERNAL_TRANSFER) {
            listOf(
                line(LedgerReasons.INTERNAL_FINALIZED_OUT, claimed.from, leg.amount.negate()),
                line(LedgerReasons.INTERNAL_FINALIZED_IN, leg.to, leg.amount),
            )
        } else {
            listOf(line(LedgerReasons.TRANSFER_FINALIZED, claimed.from, leg.amount.negate()))
        }
    }

    private fun vendorStatus(reply: StatusReply): String? = when (reply) {
        is StatusReply.Pending -> reply.vendorStatus
        is StatusReply.Finalized -> reply.vendorStatus
        is StatusReply.Failed -> reply.vendorStatus
        is StatusReply.Dropped -> reply.vendorStatus
        is StatusReply.Hold -> reply.vendorStatus
        is StatusReply.Unavailable -> null
    }

    private fun response(reply: StatusReply) = when (reply) {
        is StatusReply.Pending -> reply.response
        is StatusReply.Finalized -> reply.response
        is StatusReply.Failed -> reply.response
        is StatusReply.Dropped -> reply.response
        is StatusReply.Hold -> reply.response
        is StatusReply.Unavailable -> reply.response
    }
}

private const val SUBMITTED = "SUBMITTED"
private const val BROADCAST = "BROADCAST"
private const val CONFIRMED = "CONFIRMED"
private const val FINALIZED = "FINALIZED"
private const val FAILED = "FAILED"
private const val DROPPED = "DROPPED"
private const val DROPPED_BY_CHAIN = "DROPPED_BY_CHAIN"
private const val TX_HASH_CHANGED = "TX_HASH_CHANGED"
