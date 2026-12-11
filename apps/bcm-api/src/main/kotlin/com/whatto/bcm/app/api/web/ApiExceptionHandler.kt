package com.whatto.bcm.app.api.web

import jakarta.servlet.http.HttpServletRequest
import org.slf4j.LoggerFactory
import org.springframework.http.HttpStatus
import org.springframework.http.ResponseEntity
import org.springframework.web.ErrorResponse
import org.springframework.web.bind.annotation.ExceptionHandler
import org.springframework.web.bind.annotation.RestControllerAdvice

@RestControllerAdvice
class ApiExceptionHandler {
    private val log = LoggerFactory.getLogger(javaClass)

    @ExceptionHandler(ApiException::class)
    fun known(e: ApiException, request: HttpServletRequest): ResponseEntity<ErrorBody> = ResponseEntity
        .status(e.status)
        .headers { headers -> e.headers.forEach(headers::set) }
        .body(ErrorBody(ErrorBody.Error(e.code, e.message, e.details), Meta(RequestIdFilter.of(request))))

    /** 예상하지 못한 오류는 500 `INTERNAL`. 404·405·415 같은 프레임워크 오류는 기본 응답 그대로 둔다(openapi 공통 오류). */
    @ExceptionHandler(Exception::class)
    fun unexpected(e: Exception, request: HttpServletRequest): ResponseEntity<ErrorBody> {
        if (e is ErrorResponse) throw e
        log.error("unexpected error", e)
        val body = ErrorBody(ErrorBody.Error("INTERNAL", "internal error", null), Meta(RequestIdFilter.of(request)))
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(body)
    }
}
