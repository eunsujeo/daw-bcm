package com.whatto.bcm.provider.transfer.dfns

import com.whatto.bcm.provider.account.dfns.DfnsHttp
import com.whatto.bcm.provider.account.dfns.DfnsNetwork
import com.whatto.bcm.provider.transfer.isPathId
import com.whatto.bcm.provider.transfer.requirePathId
import com.whatto.bcm.transfer.port.FailureReason
import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorHoldReason
import com.whatto.bcm.transfer.port.VendorResponse
import tools.jackson.core.JacksonException
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import java.time.Instant
import java.time.format.DateTimeParseException

/** Dfns Transfer Asset(DFNS-TX-03) — 쓰기는 사용자 액션 서명까지([DfnsHttp]). */
class DfnsTransferPort(private val http: DfnsHttp) : TransferPort {
    private val mapper = JsonMapper.builder().build()

    override fun request(target: SendTarget): ByteArray {
        requirePathId("벤더 지갑 id", target.fromWallet)
        return mapper.writeValueAsBytes(body(target))
    }

    // 412 정책 차단도 만들지 않았다고 보지 않는다 — Rejected와 같이 근거가 자동 판정을 막는다(DFNS-TX-12 note)
    override fun submit(target: SendTarget, request: ByteArray): SubmitReply {
        requireSame(request, target)
        val received = http.postSigned(transfersPath(target), request) as? DfnsHttp.Outcome.Received
            ?: return SubmitReply.Unknown(null)
        val transfer = matching(received, target) ?: return SubmitReply.Unknown(response(received))
        return SubmitReply.Created(response(received), transfer.id, transfer.status)
    }

    override fun status(target: SendTarget, vendorTransferId: String): StatusReply {
        requirePathId("벤더 송금 id", vendorTransferId)
        val received = http.get("${transfersPath(target)}/$vendorTransferId") as? DfnsHttp.Outcome.Received
            ?: return StatusReply.Unavailable(null)
        val response = response(received)
        if (received.status !in 200..299) return StatusReply.Unavailable(response)
        val t = matching(received, target)?.takeIf { it.id == vendorTransferId }
            ?: return StatusReply.Hold(response, null, VendorHoldReason.UNJUDGEABLE_RESPONSE)
        return judge(response, t)
    }

    // 상태 목록 DFNS-TX-10, 시각 칸 DFNS-TX-09
    private fun judge(response: VendorResponse, t: Read): StatusReply {
        fun hold(reason: VendorHoldReason) = StatusReply.Hold(response, t.status, reason)
        return when (t.status) {
            "Pending", "Executing" -> StatusReply.Pending(response, t.status, null, null)

            "Broadcasted" ->
                if (t.txHash != null && t.broadcastedAt != null) {
                    StatusReply.Pending(response, t.status, t.txHash, t.broadcastedAt)
                } else {
                    hold(VendorHoldReason.MISSING_EVIDENCE)
                }

            // Confirmation Delay가 지난 확정(DFNS-ANS-32)
            "Confirmed" ->
                if (t.txHash != null && t.confirmedAt != null) {
                    StatusReply.Finalized(response, t.status, t.txHash, t.confirmedAt)
                } else {
                    hold(VendorHoldReason.MISSING_EVIDENCE)
                }

            "Failed" -> failed(response, t)

            // 정책 거절이 자금 미이동이라는 근거는 직접 시험 하나이고 그 근거가 자동 판정을 막는다(DFNS-TX-12 note)
            "Rejected" -> hold(VendorHoldReason.UNREGISTERED_FAILURE)

            else -> hold(VendorHoldReason.UNJUDGEABLE_RESPONSE)
        }
    }

    // 해시 없는 Failed는 브로드캐스트된 적 없고 nonce가 풀림, "duplicate transaction"은 예외(DFNS-ANS-29)
    private fun failed(response: VendorResponse, t: Read): StatusReply {
        fun hold(reason: VendorHoldReason) = StatusReply.Hold(response, t.status, reason)
        return when {
            // 채굴 뒤 revert — 지갑 이력 대조 전에는 자금이 움직였는지 모른다
            t.txHash != null -> hold(VendorHoldReason.FUNDS_STATE_UNKNOWN)

            t.reason == null -> hold(VendorHoldReason.MISSING_EVIDENCE)

            t.reason.startsWith("duplicate transaction", ignoreCase = true) ->
                hold(VendorHoldReason.DUPLICATE_TRANSACTION)

            // 실패 시각 칸이 없어 BCM이 읽은 시각(DFNS-TX-09). 사유는 분류만 — 가스 부족 문구는 DFNS-TX-11·DFNS-TX-21
            else -> StatusReply.Failed(
                response,
                t.status,
                if (t.reason.contains("insufficient funds", ignoreCase = true)) {
                    FailureReason.INSUFFICIENT_FUNDS
                } else {
                    FailureReason.VENDOR_FAILED
                },
                null,
                null,
            )
        }
    }

    // 같은 벤더 요청 키·같은 요청이면 어느 상태든 기존 송금을 돌려주고 새로 만들지 않는다(DFNS-ANS-30·DFNS-ANS-31).
    // 같은 바이트에 409면 그 키에 다른 요청이 있다는 뜻이라 이 시도의 송금이 아니다
    override fun find(target: SendTarget, request: ByteArray): FindReply {
        requireSame(request, target)
        return when (val outcome = http.postSigned(transfersPath(target), request)) {
            is DfnsHttp.Outcome.NotSent ->
                outcome.rateLimit?.let { FindReply.Retry(response(it), retryAfterSeconds(it)) }
                    ?: FindReply.Retry(null, null)

            is DfnsHttp.Outcome.NoResponse -> FindReply.Retry(null, null)

            is DfnsHttp.Outcome.Received -> {
                val response = response(outcome)
                val transfer = matching(outcome, target)
                when {
                    outcome.status == 429 || outcome.status >= 500 ->
                        FindReply.Retry(response, retryAfterSeconds(outcome))

                    transfer != null -> FindReply.Found(response, transfer.id, transfer.status)

                    else -> FindReply.NotFound(response)
                }
            }
        }
    }

    private class Read(
        val id: String,
        val status: String,
        val txHash: String?,
        val reason: String?,
        val broadcastedAt: Instant?,
        val confirmedAt: Instant?,
    )

    /**
     * 2xx이고 응답 칸(지갑·네트워크·요청 본문의 종류·토큰·받는 주소·금액·벤더 요청 키)이 시도와 모두 같을 때만.
     * 벤더 요청 키는 조직 전체에서 하나라(DFNS-ANS-31) 벤더가 더한 요청 칸은 보지 않는다. EVM 주소는 대소문자를 가리지 않는다.
     */
    private fun matching(received: DfnsHttp.Outcome.Received, target: SendTarget): Read? {
        if (received.status !in 200..299) return null
        val node = tree(received.body) ?: return null
        val sent = node.get("requestBody")?.takeIf { it.isObject } ?: return null
        val evm = kind(target) == ERC20
        val same = node.text("walletId") == target.fromWallet &&
            node.text("network") == DfnsNetwork.ofCode(target.asset.network).dfnsName &&
            body(target).all { (k, v) ->
                val got = sent.text(k)
                if (evm && k in ADDRESS_FIELDS) got?.lowercase() == v.lowercase() else got == v
            }
        if (!same) return null
        return Read(
            node.text("id")?.takeIf(::isPathId) ?: return null,
            node.text("status") ?: return null,
            node.text("txHash"),
            node.text("reason"),
            node.time("dateBroadcasted"),
            node.time("dateConfirmed"),
        )
    }

    // ERC-20 칸 DFNS-TX-03, SPL 칸(mint) DFNS-TX-26. 금액은 최소 단위 숫자 문자열
    private fun body(target: SendTarget): Map<String, String> {
        val amount = target.amount.movePointRight(target.asset.decimals).toBigIntegerExact()
        require(amount.signum() > 0) { "금액은 0보다 커야 한다: ${target.amount}" }
        val kind = kind(target)
        return linkedMapOf(
            "kind" to kind,
            (if (kind == ERC20) "contract" else "mint") to target.asset.contract,
            "to" to target.to,
            "amount" to amount.toString(),
            "externalId" to target.requestKey,
        )
    }

    private fun kind(target: SendTarget): String = when (DfnsNetwork.ofCode(target.asset.network)) {
        DfnsNetwork.ETHEREUM_SEPOLIA, DfnsNetwork.BASE_SEPOLIA -> ERC20
        DfnsNetwork.SOLANA_DEVNET -> SPL
    }

    private fun requireSame(request: ByteArray, target: SendTarget) =
        require(request.contentEquals(request(target))) { "다른 대상을 위해 준비한 요청" }

    private fun transfersPath(target: SendTarget) = "/wallets/${target.fromWallet}/transfers"

    private fun response(received: DfnsHttp.Outcome.Received) =
        VendorResponse(received.status, received.body.takeIf { it.isNotEmpty() })

    private fun retryAfterSeconds(received: DfnsHttp.Outcome.Received): Long? =
        received.retryAfter?.trim()?.toLongOrNull()?.takeIf { it >= 0 }

    private fun tree(bytes: ByteArray): JsonNode? = try {
        mapper.readTree(bytes)?.takeIf { it.isObject }
    } catch (_: JacksonException) {
        null
    }

    private fun JsonNode.text(field: String): String? =
        get(field)?.takeIf { it.isString }?.stringValue()?.takeIf { it.isNotBlank() }

    private fun JsonNode.time(field: String): Instant? = text(field)?.let {
        try {
            Instant.parse(it)
        } catch (_: DateTimeParseException) {
            null
        }
    }

    companion object {
        private const val ERC20 = "Erc20"
        private const val SPL = "Spl"
        private val ADDRESS_FIELDS = setOf("contract", "to")
    }
}
