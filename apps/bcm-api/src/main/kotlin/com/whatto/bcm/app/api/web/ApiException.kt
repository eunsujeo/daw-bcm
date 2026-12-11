package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.FieldProblem
import org.springframework.http.HttpStatus

/** openapi 오류 본문으로 내보낼 오류(ApiExceptionHandler). */
class ApiException(val status: HttpStatus, val code: String, override val message: String, val details: Any?) :
    RuntimeException(message) {
    companion object {
        fun validationFailed(problems: List<FieldProblem>) =
            ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_FAILED", "the request is invalid", problems)

        fun accountNotFound() = ApiException(HttpStatus.NOT_FOUND, "ACCOUNT_NOT_FOUND", "account not found", null)

        fun purposeMismatch() = ApiException(
            HttpStatus.CONFLICT,
            "CONFLICT",
            "an account with this externalAccountId has another purpose",
            mapOf("reason" to "PURPOSE_MISMATCH"),
        )
    }
}
