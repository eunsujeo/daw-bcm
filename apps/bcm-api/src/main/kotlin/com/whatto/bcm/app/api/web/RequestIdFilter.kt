package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.FieldProblem
import jakarta.servlet.FilterChain
import jakarta.servlet.http.HttpServletRequest
import jakarta.servlet.http.HttpServletResponse
import org.springframework.core.Ordered
import org.springframework.core.annotation.Order
import org.springframework.http.MediaType
import org.springframework.stereotype.Component
import org.springframework.web.filter.OncePerRequestFilter
import tools.jackson.databind.json.JsonMapper
import java.util.UUID

/** `X-Request-Id` — 받은 값을 그대로, 없으면 UUID. 형식이 틀리면 새 UUID로 400. 응답 헤더에는 늘 싣는다(404·405 포함). */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
class RequestIdFilter(private val json: JsonMapper) : OncePerRequestFilter() {
    override fun doFilterInternal(request: HttpServletRequest, response: HttpServletResponse, chain: FilterChain) {
        val given = request.getHeader(HEADER)
        val valid = given == null || PATTERN.matches(given)
        val requestId = if (given != null && valid) given else UUID.randomUUID().toString()
        request.setAttribute(ATTRIBUTE, requestId)
        response.setHeader(HEADER, requestId)
        if (valid) {
            chain.doFilter(request, response)
            return
        }
        val body =
            ErrorBody(
                ErrorBody.Error(
                    code = "VALIDATION_FAILED",
                    message = "the request is invalid",
                    details = listOf(FieldProblem(HEADER, "must be 1..64 characters of A-Z a-z 0-9 - _")),
                ),
                Meta(requestId),
            )
        response.status = HttpServletResponse.SC_BAD_REQUEST
        response.contentType = MediaType.APPLICATION_JSON_VALUE
        json.writeValue(response.outputStream, body)
    }

    companion object {
        const val HEADER = "X-Request-Id"
        private const val ATTRIBUTE = "bcm.requestId"
        private val PATTERN = Regex("^[A-Za-z0-9_-]{1,64}$")

        fun of(request: HttpServletRequest): String = request.getAttribute(ATTRIBUTE) as String
    }
}
