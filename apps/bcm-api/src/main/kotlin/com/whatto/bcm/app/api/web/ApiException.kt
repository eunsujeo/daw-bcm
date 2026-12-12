package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.FieldProblem
import org.springframework.http.HttpStatus

/** openapi 오류 본문으로 내보낼 오류(ApiExceptionHandler). */
class ApiException(
    val status: HttpStatus,
    val code: String,
    override val message: String,
    val details: Any?,
    val headers: Map<String, String> = emptyMap(),
) : RuntimeException(message) {
    companion object {
        fun validationFailed(problems: List<FieldProblem>) =
            ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_FAILED", "the request is invalid", problems)

        fun eventNotFound() = ApiException(HttpStatus.NOT_FOUND, "EVENT_NOT_FOUND", "event not found", null)

        fun accountNotFound() = ApiException(HttpStatus.NOT_FOUND, "ACCOUNT_NOT_FOUND", "account not found", null)

        fun purposeMismatch() = ApiException(
            HttpStatus.CONFLICT,
            "CONFLICT",
            "an account with this externalAccountId has another purpose",
            mapOf("reason" to "PURPOSE_MISMATCH"),
        )

        fun assetNotSupported(indexes: List<Int>) = ApiException(
            HttpStatus.BAD_REQUEST,
            "ASSET_NOT_SUPPORTED",
            "the asset is not supported",
            indexes.map { mapOf("index" to it) },
        )

        fun mappingRemoved(indexes: List<Int>) = ApiException(
            HttpStatus.CONFLICT,
            "CONFLICT",
            "a requested asset was removed from this account and cannot be added again",
            mapOf("reason" to "MAPPING_REMOVED", "indexes" to indexes),
        )

        fun addressStockUnavailable(retryAfterSeconds: Int) = ApiException(
            HttpStatus.SERVICE_UNAVAILABLE,
            "ADDRESS_STOCK_UNAVAILABLE",
            "addresses are not ready — send the same request again later",
            null,
            mapOf("Retry-After" to retryAfterSeconds.toString()),
        )
    }
}
