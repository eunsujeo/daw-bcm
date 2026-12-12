package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.AckEvent
import jakarta.servlet.http.HttpServletRequest
import org.springframework.http.MediaType
import org.springframework.web.HttpMediaTypeNotSupportedException
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController

/** 이벤트 처리 확인 — openapi `POST /events/{eventId}/ack`(events.md 3절). */
@RestController
class EventController(private val ackEvent: AckEvent) {
    // 본문은 없어도 된다 — 있을 때만 Content-Type(415)과 빈 객체(400)를 본다
    @PostMapping("/events/{eventId}/ack")
    fun ack(
        @PathVariable eventId: String,
        @RequestBody(required = false) body: ByteArray?,
        request: HttpServletRequest,
    ): ApiBody<AckView> {
        if (body != null && body.isNotEmpty()) {
            val type = runCatching { MediaType.parseMediaType(request.contentType) }.getOrNull()
            if (type == null || !MediaType.APPLICATION_JSON.equalsTypeAndSubtype(type)) {
                throw HttpMediaTypeNotSupportedException(type, listOf(MediaType.APPLICATION_JSON))
            }
            JsonObjectBody.readStrings(body, emptyList())
        }
        val requestId = RequestIdFilter.of(request)
        val ackedAt = ackEvent.ack(eventId, requestId) ?: throw ApiException.eventNotFound()
        return ApiBody(AckView(eventId, ApiTime.format(ackedAt)), Meta(requestId))
    }
}

/** openapi `AckEventBody.data`. */
data class AckView(val eventId: String, val ackedAt: String)
