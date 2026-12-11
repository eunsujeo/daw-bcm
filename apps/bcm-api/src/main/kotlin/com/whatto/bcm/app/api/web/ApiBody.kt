package com.whatto.bcm.app.api.web

/** 성공 응답 `{data, meta}`. */
data class ApiBody<T>(val data: T, val meta: Meta)

data class Meta(val requestId: String)

/** 페이지로 나누는 목록 `{data, pagination, meta}` — 마지막 페이지면 `nextCursor` null. */
data class PageBody<T>(val data: List<T>, val pagination: Pagination, val meta: Meta)

data class Pagination(val nextCursor: String?, val hasMore: Boolean)

/** 오류 응답 `{error, meta}` — `details`는 늘 있고, 상세가 없으면 null. */
data class ErrorBody(val error: Error, val meta: Meta) {
    data class Error(val code: String, val message: String, val details: Any?)
}
