package com.whatto.bcm.provider.transfer.local

import com.whatto.bcm.provider.transfer.Outcome
import com.whatto.bcm.provider.transfer.VendorCall
import com.whatto.bcm.provider.transfer.isPathId
import com.whatto.bcm.provider.transfer.requirePathId
import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorHoldReason
import tools.jackson.core.JacksonException
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import java.time.Duration
import java.time.Instant
import java.time.format.DateTimeParseException

/**
 * 로컬 벤더(개발 전용, architecture.md 로컬 벤더) 송금. API 모양·상태의 정본은 로컬 벤더 저장소 README —
 * 체인 없이 만들면 바로 Broadcasted, 정한 초 뒤 Confirmed, 실패는 없다. 같은 `externalId`·같은 요청이면 처음 송금을 준다.
 */
class LocalTransferPort(baseUrl: String, callTimeout: Duration) : TransferPort {
    // 찾기는 같은 벤더 요청 키로 저장한 요청을 다시 보내는 것이다
    override val findResends = true

    private val call = VendorCall(baseUrl, callTimeout)
    private val mapper = JsonMapper.builder().build()

    override fun request(target: SendTarget): ByteArray {
        require(target.asset.network in NETWORKS) { "로컬 벤더 대응이 없는 네트워크: ${target.asset.network}" }
        // 시도를 적어 커밋한 뒤에 submit·find가 입력 때문에 던지지 않게 여기서 본다
        requirePathId("벤더 지갑 id", target.fromWallet)
        return mapper.writeValueAsBytes(body(target))
    }

    override fun submit(target: SendTarget, request: ByteArray): SubmitReply {
        requireSame(request, target)
        val outcome = call.send("POST", transfersPath(target), request)
        // 거절(4xx)도 만들지 않았다는 근거로 쓰지 않는다 — 찾기(6절)로 넘긴다
        val received = outcome as? Outcome.Received ?: return SubmitReply.Unknown(null)
        val transfer = matching(received, target) ?: return SubmitReply.Unknown(received.response())
        return SubmitReply.Created(received.response(), transfer.id, transfer.status)
    }

    override fun status(target: SendTarget, vendorTransferId: String): StatusReply {
        requirePathId("벤더 송금 id", vendorTransferId)
        val outcome = call.send("GET", "${transfersPath(target)}/$vendorTransferId", null)
        val received = outcome as? Outcome.Received ?: return StatusReply.Unavailable(null)
        val response = received.response()
        if (received.status != 200) return StatusReply.Unavailable(response)
        val transfer = matching(received, target)?.takeIf { it.id == vendorTransferId }
            ?: return StatusReply.Hold(response, null, VendorHoldReason.UNJUDGEABLE_RESPONSE)
        val hash = transfer.txHash
        return when {
            hash == null -> StatusReply.Hold(response, transfer.status, VendorHoldReason.UNJUDGEABLE_RESPONSE)

            transfer.status == BROADCASTED && transfer.broadcastedAt != null ->
                StatusReply.Pending(response, transfer.status, hash, transfer.broadcastedAt)

            transfer.status == CONFIRMED && transfer.confirmedAt != null ->
                StatusReply.Finalized(response, transfer.status, hash, transfer.confirmedAt)

            else -> StatusReply.Hold(response, transfer.status, VendorHoldReason.UNJUDGEABLE_RESPONSE)
        }
    }

    // 같은 요청을 다시 보내면 처음 송금을 준다(README). 409는 그 키에 다른 요청이 있다는 뜻이라 맞는 송금이 아니다
    override fun find(target: SendTarget, request: ByteArray): FindReply {
        requireSame(request, target)
        val outcome = call.send("POST", transfersPath(target), request)
        val received = outcome as? Outcome.Received ?: return FindReply.Retry(null, null)
        val response = received.response()
        if (received.status == 429 || received.status >= 500) {
            return FindReply.Retry(response, received.retryAfterSeconds())
        }
        val transfer = matching(received, target) ?: return FindReply.NotFound(response)
        return FindReply.Found(response, transfer.id, transfer.status)
    }

    private class Read(
        val id: String,
        val status: String,
        val txHash: String?,
        val broadcastedAt: Instant?,
        val confirmedAt: Instant?,
    )

    /** 200이고 응답 칸(지갑·네트워크·요청 본문)이 시도와 모두 같을 때만. */
    private fun matching(received: Outcome.Received, target: SendTarget): Read? {
        if (received.status != 200) return null
        val node = tree(received.body) ?: return null
        val sent = node.get("requestBody")?.takeIf { it.isObject } ?: return null
        val same = node.text("walletId") == target.fromWallet &&
            node.text("network") == target.asset.network &&
            sent == mapper.valueToTree<JsonNode>(body(target))
        if (!same) return null
        return Read(
            node.text("id")?.takeIf(::isPathId) ?: return null,
            node.text("status") ?: return null,
            node.text("txHash"),
            node.time("dateBroadcasted"),
            node.time("dateConfirmed"),
        )
    }

    // Solana는 Dfns와 같이 받는 쪽 토큰 계정 만들기 칸을 싣는다(로컬 벤더는 받은 그대로 되돌린다 — README)
    private fun body(target: SendTarget): Map<String, Any> = linkedMapOf<String, Any>(
        "token" to target.asset.contract,
        "to" to target.to,
        "amount" to target.amount.movePointRight(target.asset.decimals).toBigIntegerExact().also {
            require(it.signum() > 0) { "금액은 0보다 커야 한다: ${target.amount}" }
        }.toString(),
        "externalId" to target.requestKey,
    ) + (if (target.asset.network == SOLANA) mapOf("createDestinationAccount" to true) else emptyMap())

    private fun requireSame(request: ByteArray, target: SendTarget) =
        require(request.contentEquals(request(target))) { "다른 대상을 위해 준비한 요청" }

    private fun transfersPath(target: SendTarget) = "/wallets/${requirePathId("벤더 지갑 id", target.fromWallet)}/transfers"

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

    private companion object {
        const val BROADCASTED = "Broadcasted"
        const val CONFIRMED = "Confirmed"

        // 로컬 벤더가 받는 네트워크 — BCM 네트워크 코드 그대로(README)
        const val SOLANA = "SOLANA_DEVNET"
        val NETWORKS = setOf("ETHEREUM_SEPOLIA", "BASE_SEPOLIA", SOLANA)
    }
}
