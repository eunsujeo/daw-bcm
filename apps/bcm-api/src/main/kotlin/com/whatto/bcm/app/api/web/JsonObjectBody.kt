package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.transfer.usecase.HaltChangeRequest
import com.whatto.bcm.transfer.usecase.InternalLegRequest
import com.whatto.bcm.transfer.usecase.InternalTransferRequest
import com.whatto.bcm.transfer.usecase.WithdrawalRequest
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
    fun readStrings(body: ByteArray?, fields: List<String>): Map<String, String> =
        readObject(body, fields) { p, name, token ->
            if (token != JsonToken.VALUE_STRING) throw invalid(name, STRING)
            p.string
        }

    /** `{"assets": [{"network", "symbol"}, …]}`(openapi `AssetsRequest`). 빈 배열·값 형식은 부르는 쪽이 본다. */
    fun readAssets(body: ByteArray?): List<AssetKey> = readObject(body, listOf(ASSETS)) { p, name, token ->
        if (token != JsonToken.START_ARRAY) throw invalid(name, "must be an array")
        val items = mutableListOf<AssetKey>()
        while (true) {
            val itemToken = p.nextToken()
            if (itemToken == JsonToken.END_ARRAY) break
            val path = "$ASSETS[${items.size}]"
            if (itemToken != JsonToken.START_OBJECT) throw invalid(path, "must be an object")
            val pair = readFields(p, path, listOf(NETWORK, SYMBOL)) { field, valueToken ->
                if (valueToken != JsonToken.VALUE_STRING) throw invalid("$path.$field", STRING)
                p.string
            }
            requireAll(pair, path, listOf(NETWORK, SYMBOL))
            items += AssetKey(pair.getValue(NETWORK), pair.getValue(SYMBOL))
        }
        items
    }.getValue(ASSETS)

    /** 출금 요청(openapi `CreateWithdrawalRequest`) — `to`만 객체 `{type, address}`, 나머지는 문자열. */
    fun readWithdrawal(body: ByteArray?): WithdrawalRequest {
        val values = readObject(body, WITHDRAWAL_FIELDS) { p, name, token ->
            if (name != TO) {
                if (token != JsonToken.VALUE_STRING) throw invalid(name, STRING)
                return@readObject p.string
            }
            if (token != JsonToken.START_OBJECT) throw invalid(TO, "must be an object")
            readFields(p, TO, TO_FIELDS) { field, valueToken ->
                if (valueToken != JsonToken.VALUE_STRING) throw invalid("$TO.$field", STRING)
                p.string
            }.also { requireAll(it, TO, TO_FIELDS) }
        }
        fun text(name: String) = values.getValue(name) as String
        val to = values.getValue(TO) as Map<*, *>
        return WithdrawalRequest(
            externalTxId = text("externalTxId"),
            network = text(NETWORK),
            symbol = text(SYMBOL),
            amount = text("amount"),
            toType = to[TYPE] as String,
            toAddress = to[ADDRESS] as String,
            tid = text("tid"),
        )
    }

    /** 내부 이동 요청(openapi `CreateInternalTransfersRequest`) — `legs`는 `{from, to, symbol, amount}` 객체 배열. */
    fun readInternalTransfer(body: ByteArray?): InternalTransferRequest {
        val values = readObject(body, INTERNAL_FIELDS) { p, name, token ->
            if (name != LEGS) {
                if (token != JsonToken.VALUE_STRING) throw invalid(name, STRING)
                return@readObject p.string
            }
            if (token != JsonToken.START_ARRAY) throw invalid(LEGS, "must be an array")
            val legs = mutableListOf<InternalLegRequest>()
            while (true) {
                val itemToken = p.nextToken()
                if (itemToken == JsonToken.END_ARRAY) break
                val path = "$LEGS[${legs.size}]"
                if (itemToken != JsonToken.START_OBJECT) throw invalid(path, "must be an object")
                val leg = readFields(p, path, LEG_FIELDS) { field, valueToken ->
                    if (valueToken != JsonToken.VALUE_STRING) throw invalid("$path.$field", STRING)
                    p.string
                }
                requireAll(leg, path, LEG_FIELDS)
                legs += InternalLegRequest(
                    leg.getValue("from"),
                    leg.getValue(TO),
                    leg.getValue(SYMBOL),
                    leg.getValue("amount"),
                )
            }
            legs
        }
        fun text(name: String) = values.getValue(name) as String

        @Suppress("UNCHECKED_CAST")
        val legs = values.getValue(LEGS) as List<InternalLegRequest>
        return InternalTransferRequest(text("externalTxId"), text("tid"), text(NETWORK), legs)
    }

    /** 정지 바꾸기(openapi `ChangeTransferHaltRequest`) — `halted` 불리언, `version` 정수(int64), 나머지 문자열. */
    fun readHaltChange(body: ByteArray?): HaltChangeRequest {
        val values = readObject(body, HALT_FIELDS) { p, name, token ->
            when (name) {
                HALTED -> when (token) {
                    JsonToken.VALUE_TRUE -> true
                    JsonToken.VALUE_FALSE -> false
                    else -> throw invalid(name, "must be a boolean")
                }

                VERSION -> {
                    val long = token == JsonToken.VALUE_NUMBER_INT &&
                        p.numberType in setOf(JsonParser.NumberType.INT, JsonParser.NumberType.LONG)
                    if (!long) throw invalid(name, "must be an integer")
                    p.longValue
                }

                else -> {
                    if (token != JsonToken.VALUE_STRING) throw invalid(name, STRING)
                    p.string
                }
            }
        }
        return HaltChangeRequest(
            values.getValue(HALTED) as Boolean,
            values.getValue(OPERATOR) as String,
            values.getValue(REASON) as String,
            values.getValue(VERSION) as Long,
        )
    }

    /** 맨 위 객체 하나. 빠진 칸은 뒤에 붙은 값까지 본 뒤에 알린다(깨진 본문은 늘 `body`로). */
    private fun <V : Any> readObject(
        body: ByteArray?,
        fields: List<String>,
        value: (JsonParser, String, JsonToken?) -> V,
    ): Map<String, V> {
        val values = try {
            factory.createParser(body ?: ByteArray(0)).use { p ->
                if (p.nextToken() != JsonToken.START_OBJECT) throw invalid(BODY, NOT_OBJECT)
                readFields(p, null, fields) { name, token -> value(p, name, token) }
                    .also { if (p.nextToken() != null) throw invalid(BODY, NOT_OBJECT) }
            }
        } catch (e: JacksonException) {
            throw invalid(BODY, NOT_OBJECT)
        }
        requireAll(values, null, fields)
        return values
    }

    /** 객체 시작 바로 뒤부터 끝까지. 칸 이름은 [path] 아래로 알린다. */
    private fun <V : Any> readFields(
        p: JsonParser,
        path: String?,
        fields: List<String>,
        value: (String, JsonToken?) -> V,
    ): Map<String, V> {
        val values = linkedMapOf<String, V>()
        while (p.nextToken() == JsonToken.PROPERTY_NAME) {
            val name = p.currentName()
            val token = p.nextToken()
            val at = at(path, name)
            if (name in values) throw invalid(at, "duplicate field")
            if (name !in fields) throw invalid(at, "unknown field")
            values[name] = value(name, token)
        }
        return values
    }

    private fun requireAll(values: Map<String, *>, path: String?, fields: List<String>) {
        fields.firstOrNull { it !in values }?.let { throw invalid(at(path, it), "required") }
    }

    private fun at(path: String?, name: String) = if (path == null) name else "$path.$name"

    private const val BODY = "body"
    private const val NOT_OBJECT = "must be one JSON object"
    private const val STRING = "must be a string"
    private const val ASSETS = "assets"
    private const val NETWORK = "network"
    private const val SYMBOL = "symbol"
    private const val TO = "to"
    private const val TYPE = "type"
    private const val ADDRESS = "address"
    private val WITHDRAWAL_FIELDS = listOf("externalTxId", NETWORK, SYMBOL, "amount", TO, "tid")
    private val TO_FIELDS = listOf(TYPE, ADDRESS)
    private const val LEGS = "legs"
    private val INTERNAL_FIELDS = listOf("externalTxId", "tid", NETWORK, LEGS)
    private val LEG_FIELDS = listOf("from", TO, SYMBOL, "amount")
    private const val HALTED = "halted"
    private const val OPERATOR = "operator"
    private const val REASON = "reason"
    private const val VERSION = "version"
    private val HALT_FIELDS = listOf(HALTED, OPERATOR, REASON, VERSION)

    private fun invalid(field: String, reason: String) =
        ApiException.validationFailed(listOf(FieldProblem(field, reason)))
}
