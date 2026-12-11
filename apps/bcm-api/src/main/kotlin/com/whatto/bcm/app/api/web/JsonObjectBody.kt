package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.FieldProblem
import tools.jackson.core.JacksonException
import tools.jackson.core.JsonToken
import tools.jackson.databind.json.JsonMapper

/**
 * 요청 본문 — 문자열 칸만 있는 JSON 객체 하나(openapi 공통 notes "400 `VALIDATION_FAILED`가 되는 경우").
 * 모양 문제(깨진 JSON·중복 키·뒤에 붙은 값·모르는 칸·빠진 칸·문자열 아닌 값·null)는 처음 찾은 하나만 알린다.
 */
object JsonObjectBody {
    private val factory = JsonMapper.builder().build().tokenStreamFactory()

    fun readStrings(body: ByteArray?, fields: List<String>): Map<String, String> {
        val values = linkedMapOf<String, String>()
        try {
            factory.createParser(body ?: ByteArray(0)).use { p ->
                if (p.nextToken() != JsonToken.START_OBJECT) throw invalid(BODY, NOT_OBJECT)
                while (p.nextToken() == JsonToken.PROPERTY_NAME) {
                    val name = p.currentName()
                    val token = p.nextToken()
                    if (name in values) throw invalid(name, "duplicate field")
                    if (name !in fields) throw invalid(name, "unknown field")
                    if (token != JsonToken.VALUE_STRING) throw invalid(name, "must be a string")
                    values[name] = p.string
                }
                if (p.nextToken() != null) throw invalid(BODY, NOT_OBJECT)
            }
        } catch (e: JacksonException) {
            throw invalid(BODY, NOT_OBJECT)
        }
        fields.firstOrNull { it !in values }?.let { throw invalid(it, "required") }
        return values
    }

    private const val BODY = "body"
    private const val NOT_OBJECT = "must be one JSON object"

    private fun invalid(field: String, reason: String) =
        ApiException.validationFailed(listOf(FieldProblem(field, reason)))
}
