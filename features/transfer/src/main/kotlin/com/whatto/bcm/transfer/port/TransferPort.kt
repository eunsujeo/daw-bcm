package com.whatto.bcm.transfer.port

import com.whatto.bcm.common.usecase.Asset
import java.math.BigDecimal
import java.time.Instant

/**
 * 벤더 송금 — 시도 하나(레그 하나)를 보내고 그 상태를 읽는다(transfer.md 4~6절).
 * 벤더 응답을 무엇으로 읽을지는 어댑터가 정하고, 결과는 벤더 이름 없이 돌려준다.
 */
interface TransferPort {
    /** [find]가 같은 요청을 다시 보내는 것이면(처음 제출이 닿지 않았으면 그때 만들어짐) true — 정지 중에는 찾지 않는다. */
    val findResends: Boolean

    /** 시도에 저장해 보낼 요청 바이트 — 같은 [target]이면 늘 같은 바이트. 이 벤더로 보낼 수 없는 대상이면 여기서 던진다. */
    fun request(target: SendTarget): ByteArray

    /** 저장한 [request]를 그대로 보낸다. [request]가 `request(target)`와 다르면 던진다 — 부르는 쪽이 먼저 비교해 보류한다. */
    fun submit(target: SendTarget, request: ByteArray): SubmitReply

    /** 만들어진 벤더 송금의 지금 상태. */
    fun status(target: SendTarget, vendorTransferId: String): StatusReply

    /**
     * 벤더에 생겼는지 모를 때 그 시도의 벤더 송금을 찾는다(6절) — 두 번째 송금은 만들지 않는다. 같은 요청을 다시 보내는
     * 벤더면 처음 제출이 닿지 않았을 때 이 호출로 만들어질 수 있다. [request]는 [submit]과 같은 약속.
     */
    fun find(target: SendTarget, request: ByteArray): FindReply
}

/**
 * 보낼 시도 하나. [requestKey]는 벤더 요청 키(`<trf_id>-a<n>`), [fromWallet]은 보내는 주소의 벤더 지갑 id,
 * [amount]는 자산 단위 값(어댑터가 [Asset.decimals]로 최소 단위로 바꾼다).
 */
data class SendTarget(
    val requestKey: String,
    val asset: Asset,
    val fromWallet: String,
    val to: String,
    val amount: BigDecimal,
)

/** 받은 응답 원문 — 응답 기록(`bcm_trf_rsp_l`)에 그대로 남긴다. 본문이 없으면 [body]는 null. */
class VendorResponse(val httpStatus: Int, val body: ByteArray?)

/** 등록된 근거로 정한 실패 사유 — 계약 `failureReason`(체인에서 빠짐은 [StatusReply.Dropped]). `ONCHAIN_REVERTED`는 지금 내는 벤더 없음. */
enum class FailureReason { POLICY_REJECTED, POLICY_BLOCKED, VENDOR_FAILED, INSUFFICIENT_FUNDS, ONCHAIN_REVERTED }

/** 어댑터가 판단하지 못해 보류하는 사유(vendor-error-handling.md). */
enum class VendorHoldReason {
    /** 상태 목록 밖이거나 응답 모양이 틀림. */
    UNJUDGEABLE_RESPONSE,

    /** 실패인데 판단에 쓸 칸(사유·시각 등)이 없음. */
    MISSING_EVIDENCE,

    /** 뜻이 등록되지 않은 실패. */
    UNREGISTERED_FAILURE,

    /** 다른 요청으로 자금이 움직였을 수 있음. */
    DUPLICATE_TRANSACTION,

    /** 자금이 움직였는지 정할 수 없음. */
    FUNDS_STATE_UNKNOWN,
}

sealed interface SubmitReply {
    /** 만들어짐 — [vendorStatus]는 시도의 벤더 상태로 남긴다. */
    data class Created(val response: VendorResponse, val vendorTransferId: String, val vendorStatus: String) :
        SubmitReply

    /** 등록된 근거가 있는 생성 거절 — 실패 시각은 BCM이 받은 시각. [reason]이 null이면 사유를 정하지 못함. */
    data class Failed(val response: VendorResponse, val reason: FailureReason?) : SubmitReply

    /** 근거 없는 거절·응답 이상·응답 없음([response] null) — 벤더에 생겼는지 모른다(6절). */
    data class Unknown(val response: VendorResponse?) : SubmitReply
}

/**
 * 이벤트 시각 [at]이 null이면 BCM이 읽은 시각을 쓴다 — 어댑터는 그 대체가 등록된 근거로 정해진 때만 null을 주고,
 * 시각을 정할 수 없으면 [Hold]를 준다. 해시 없는 [Pending]의 [at]은 쓰지 않는다.
 */
sealed interface StatusReply {
    /** 진행 중 — [txHash]가 있으면 체인에 나감(그 시각 [at]). */
    data class Pending(val response: VendorResponse, val vendorStatus: String, val txHash: String?, val at: Instant?) :
        StatusReply

    data class Finalized(val response: VendorResponse, val vendorStatus: String, val txHash: String, val at: Instant?) :
        StatusReply

    /** 등록된 근거가 있는 실패. 체인에 나가기 전 실패면 [txHash]는 null. */
    data class Failed(
        val response: VendorResponse,
        val vendorStatus: String,
        val reason: FailureReason?,
        val txHash: String?,
        val at: Instant?,
    ) : StatusReply

    /** 등록된 근거가 있는 체인에서 빠짐(체인에 나간 것이라 해시가 있다) — 지금 내는 벤더 없음. */
    data class Dropped(val response: VendorResponse, val vendorStatus: String, val txHash: String, val at: Instant?) :
        StatusReply

    data class Hold(val response: VendorResponse, val vendorStatus: String?, val reason: VendorHoldReason) : StatusReply

    /** 다시 읽기 실패(2xx 아닌 응답·응답 없음) — 판단 없이 다음 차례에 다시 읽는다. */
    data class Unavailable(val response: VendorResponse?) : StatusReply
}

sealed interface FindReply {
    /** 응답 칸(벤더 요청 키·네트워크·자산·보낸 지갑·받는 주소·금액)이 시도와 모두 같은 벤더 송금 하나. */
    data class Found(val response: VendorResponse, val vendorTransferId: String, val vendorStatus: String) : FindReply

    /** 잠시 불가(5xx·429·응답 없음) — 제출 기록부터 정한 시간 안이면 다시 찾는다. */
    data class Retry(val response: VendorResponse?, val retryAfterSeconds: Long?) : FindReply

    /** 없음·다른 4xx·응답 칸이 다름 — 보류. */
    data class NotFound(val response: VendorResponse) : FindReply
}
