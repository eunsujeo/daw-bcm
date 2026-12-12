package com.whatto.bcm.app.api.web

import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

/** 응답 시각 — ISO 8601 UTC 밀리초(openapi 공통 규칙, `2026-09-30T01:02:03.123Z`). */
object ApiTime {
    private val FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'").withZone(ZoneOffset.UTC)

    fun format(at: Instant): String = FORMAT.format(at)
}
