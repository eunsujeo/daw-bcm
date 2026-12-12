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

        /** 출금 — 요청에 자산이 하나라 `details`는 null. */
        fun transferAssetNotSupported() =
            ApiException(HttpStatus.BAD_REQUEST, "ASSET_NOT_SUPPORTED", "the asset is not supported", null)

        fun amountPrecisionExceeded(field: String, decimals: Int) = ApiException(
            HttpStatus.BAD_REQUEST,
            "AMOUNT_PRECISION_EXCEEDED",
            "amount has more decimals than the asset allows",
            mapOf("field" to field, "decimals" to decimals),
        )

        fun withdrawalSourceNotFound() = ApiException(
            HttpStatus.BAD_REQUEST,
            "SOURCE_NOT_ALLOWED",
            "no withdrawal wallet is ready for this asset",
            mapOf("reason" to "SOURCE_NOT_FOUND"),
        )

        fun internalDestination() = ApiException(
            HttpStatus.BAD_REQUEST,
            "DESTINATION_NOT_ALLOWED",
            "the destination address is managed by BCM",
            mapOf("reason" to "INTERNAL_DESTINATION"),
        )

        fun idempotencyKeyReused(transferId: String) = ApiException(
            HttpStatus.CONFLICT,
            "IDEMPOTENCY_KEY_REUSED",
            "the idempotency key was used for another transfer",
            mapOf("bcTxId" to transferId),
        )

        fun transfersHalted() = ApiException(
            HttpStatus.SERVICE_UNAVAILABLE,
            "TRANSFERS_HALTED",
            "transfers are halted — send the same request again later",
            null,
        )

        /** 내부 이동 — 자릿수를 넘은 이동들(위치, 자산 자릿수). */
        fun legsAmountPrecisionExceeded(items: List<Pair<Int, Int>>) = ApiException(
            HttpStatus.BAD_REQUEST,
            "AMOUNT_PRECISION_EXCEEDED",
            "amount has more decimals than the asset allows",
            items.map { (index, decimals) ->
                mapOf(
                    "index" to index,
                    "field" to "legs[$index].amount",
                    "decimals" to decimals,
                )
            },
        )

        /** 내부 이동 출발 계정 — 매핑 때문이면 이동 위치, 계정 자체 때문이면 null. */
        fun internalSourceNotFound(index: Int?) = ApiException(
            HttpStatus.BAD_REQUEST,
            "SOURCE_NOT_ALLOWED",
            if (index == null) "the source account was not found" else "the source account cannot send this asset",
            mapOf("reason" to "SOURCE_NOT_FOUND", "index" to index),
        )

        fun sameAccount(index: Int) = ApiException(
            HttpStatus.BAD_REQUEST,
            "DESTINATION_NOT_ALLOWED",
            "source and destination accounts are the same",
            mapOf("reason" to "SAME_ACCOUNT", "index" to index),
        )

        fun destinationNotFound(index: Int) = ApiException(
            HttpStatus.BAD_REQUEST,
            "DESTINATION_NOT_ALLOWED",
            "the destination account cannot receive this asset",
            mapOf("reason" to "DESTINATION_NOT_FOUND", "index" to index),
        )

        fun transferNotFound() =
            ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "no such transfer", mapOf("resource" to "TRANSFER"))

        fun unsupportedOperation() = ApiException(
            HttpStatus.BAD_REQUEST,
            "UNSUPPORTED_OPERATION",
            "this transfer is not supported — send one leg per request",
            null,
        )

        fun haltVersionChanged() = ApiException(
            HttpStatus.CONFLICT,
            "CONFLICT",
            "the halt version has changed — read it again",
            mapOf("reason" to "HALT_VERSION_CHANGED"),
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
