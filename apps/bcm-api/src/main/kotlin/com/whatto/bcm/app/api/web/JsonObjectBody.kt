package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.FieldProblem
import tools.jackson.core.JacksonException
import tools.jackson.core.JsonParser
import tools.jackson.core.JsonToken
import tools.jackson.databind.json.JsonMapper

/**
 * 요청 본문 — JSON 객체 하나(openapi 공통 notes "400 `VALIDATION_FAILED`가 되는 경우").
 * 모양 문제(깨진 JSON·중복 키·뒤에 붙은 값·모르는 칸·빠진 칸·타입이 다른 값·null)는 처음 찾은 하나만 알린다.
 */
object JsonObjectBody {
    private val factory = JsonMapper.builder().build().tokenStreamFactory()

    /** 문자열 칸만 있는 객체. */
    fun readStrings(body: ByteArray?, fields: List<String>): Map<String, String> = read(body) { p ->
        readObject(p, null, fields) { name, token ->
            if (token != JsonToken.VALUE_STRING) throw invalid(name, STRING)
            p.string
        }
    }

    /** `{"assets": [{"network", "symbol"}, …]}`(openapi `AssetsRequest`). 빈 배열·값 형식은 부르는 쪽이 본다. */
    fun readAssets(body: ByteArray?): List<AssetKey> = read(body) { p ->
        val fields = readObject(p, null, listOf(ASSETS)) { name, token ->
            if (token != JsonToken.START_ARRAY) throw invalid(name, "must be an array")
            val items = mutableListOf<AssetKey>()
            while (true) {
                val itemToken = p.nextToken()
                if (itemToken == JsonToken.END_ARRAY) break
                val path = "$ASSETS[${items.size}]"
                if (itemToken != JsonToken.START_OBJECT) throw invalid(path, "must be an object")
                val pair = readObjectFields(p, path, listOf(NETWORK, SYMBOL)) { field, valueToken ->
                    if (valueToken != JsonToken.VALUE_STRING) throw invalid("$path.$field", STRING)
                    p.string
                }
                items += AssetKey(pair.getValue(NETWORK), pair.getValue(SYMBOL))
            }
            items
        }
        fields.getValue(ASSETS)
    }

    private fun <T> read(body: ByteArray?, block: (JsonParser) -> T): T = try {
        factory.createParser(body ?: ByteArray(0)).use { p ->
            block(p).also { if (p.nextToken() != null) throw invalid(BODY, NOT_OBJECT) }
        }
    } catch (e: JacksonException) {
        throw invalid(BODY, NOT_OBJECT)
    }

    /** 맨 위 객체 — 첫 토큰이 객체 시작이어야 한다. */
    private fun <V : Any> readObject(
        p: JsonParser,
        path: String?,
        fields: List<String>,
        value: (String, JsonToken?) -> V,
    ): Map<String, V> {
        if (p.nextToken() != JsonToken.START_OBJECT) throw invalid(BODY, NOT_OBJECT)
        return readObjectFields(p, path, fields, value)
    }

    /** 객체 시작 바로 뒤부터 끝까지. 칸 이름은 [path] 아래로 알린다. */
    private fun <V : Any> readObjectFields(
        p: JsonParser,
        path: String?,
        fields: List<String>,
        value: (String, JsonToken?) -> V,
    ): Map<String, V> {
        val values = linkedMapOf<String, V>()
        while (p.nextToken() == JsonToken.PROPERTY_NAME) {
            val name = p.currentName()
            val token = p.nextToken()
            val at = if (path == null) name else "$path.$name"
            if (name in values) throw invalid(at, "duplicate field")
            if (name !in fields) throw invalid(at, "unknown field")
            values[name] = value(name, token)
        }
        fields.firstOrNull { it !in values }?.let { throw invalid(if (path == null) it else "$path.$it", "required") }
        return values
    }

    private const val BODY = "body"
    private const val NOT_OBJECT = "must be one JSON object"
    private const val STRING = "must be a string"
    private const val ASSETS = "assets"
    private const val NETWORK = "network"
    private const val SYMBOL = "symbol"

    private fun invalid(field: String, reason: String) =
        ApiException.validationFailed(listOf(FieldProblem(field, reason)))
}
