package com.whatto.bcm.app.api.web

/** 성공 응답 `{data, meta}`. */
data class ApiBody<T>(val data: T, val meta: Meta)

data class Meta(val requestId: String)

/** 오류 응답 `{error, meta}` — `details`는 늘 있고, 상세가 없으면 null. */
data class ErrorBody(val error: Error, val meta: Meta) {
    data class Error(val code: String, val message: String, val details: Any?)
}

data class FieldProblem(val field: String, val reason: String)
