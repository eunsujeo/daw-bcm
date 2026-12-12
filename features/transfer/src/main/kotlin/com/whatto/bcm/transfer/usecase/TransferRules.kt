package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.common.usecase.FieldProblem
import java.math.BigDecimal

/** 송금 요청 값 형식(openapi `CreateWithdrawalRequest`·`CreateInternalTransfersRequest`) — 틀리면 400 `VALIDATION_FAILED`. */
internal object TransferRules {
    private val EXTERNAL_TX_ID = Regex("^[A-Za-z0-9_.:-]{1,128}$")
    private val NETWORK = Regex("^[A-Z][A-Z0-9_]{1,63}$")
    private val SYMBOL = Regex("^[A-Z][A-Z0-9]{1,15}$")
    private val AMOUNT = Regex("^(0|[1-9][0-9]{0,17})(\\.[0-9]{1,18})?$")
    private val ASCII_SPACE_OR_NUL = Regex("[ \\t\\n\\u000B\\f\\r\\u0000]")
    private const val MAX_TID = 64

    fun externalTxId(value: String, field: String = "externalTxId"): FieldProblem? =
        FieldProblem(field, "must match ^[A-Za-z0-9_.:-]{1,128}$ and not be . or ..")
            .takeUnless { EXTERNAL_TX_ID.matches(value) && value != "." && value != ".." }

    fun network(value: String, field: String = "network"): FieldProblem? =
        FieldProblem(field, "must match ^[A-Z][A-Z0-9_]{1,63}$").takeUnless { NETWORK.matches(value) }

    fun symbol(value: String, field: String = "symbol"): FieldProblem? =
        FieldProblem(field, "must match ^[A-Z][A-Z0-9]{1,15}$").takeUnless { SYMBOL.matches(value) }

    /** 소수 문자열, 0보다 큼, 정수부·소수부 각 18자리 이하. */
    fun amount(value: String, field: String = "amount"): FieldProblem? =
        FieldProblem(field, "must be a decimal string greater than 0 with at most 18 integer and 18 fraction digits")
            .takeUnless { AMOUNT.matches(value) && BigDecimal(value).signum() > 0 }

    /** ASCII 공백·U+0000 없는 1~64자(U+0000은 PostgreSQL 문자열에 못 넣는다). */
    fun tid(value: String, field: String = "tid"): FieldProblem? {
        val length = value.codePointCount(0, value.length)
        return FieldProblem(field, "must be 1 to 64 characters without ASCII whitespace or U+0000")
            .takeUnless { length in 1..MAX_TID && !ASCII_SPACE_OR_NUL.containsMatchIn(value) }
    }

    /** 소수 끝의 0을 뗀 뒤 소수 자릿수가 [decimals]보다 길면 true. */
    fun tooPrecise(amount: BigDecimal, decimals: Int): Boolean = amount.stripTrailingZeros().scale() > decimals
}
