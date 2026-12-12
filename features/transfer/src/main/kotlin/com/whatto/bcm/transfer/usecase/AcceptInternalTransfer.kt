package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.TransferAccounts
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.common.usecase.ListAssets
import com.whatto.bcm.transfer.store.NewTransfer
import com.whatto.bcm.transfer.store.StoredLeg
import com.whatto.bcm.transfer.store.StoredTransfer
import com.whatto.bcm.transfer.store.TransferStore
import org.springframework.transaction.support.TransactionTemplate
import java.math.BigDecimal

/** 내부 이동 요청 — 받은 그대로(형식은 [AcceptInternalTransfer.accept]가 본다). */
data class InternalTransferRequest(
    val externalTxId: String,
    val tid: String,
    val network: String,
    val legs: List<InternalLegRequest>,
)

/** 이동 하나 — `from`·`to`는 계정 id. */
data class InternalLegRequest(val from: String, val to: String, val symbol: String, val amount: String)

sealed interface InternalTransferResult {
    /** 202 — 새로 접수했거나 같은 키·같은 내용(처음 받은 송금 id). */
    data class Accepted(val transferId: String) : InternalTransferResult

    data class Invalid(val problems: List<FieldProblem>) : InternalTransferResult

    /** 자산 목록에 없는 이동들의 위치. */
    data class AssetNotSupported(val indexes: List<Int>) : InternalTransferResult

    /** 자릿수를 넘은 이동들 — (위치, 자산 자릿수). */
    data class PrecisionExceeded(val items: List<Pair<Int, Int>>) : InternalTransferResult

    /** 출발 계정 오류 — 매핑 때문이면 그 이동 위치(앞 이동), 계정·주소·지갑 때문이면 null. */
    data class SourceNotFound(val index: Int?) : InternalTransferResult

    data class SameAccount(val index: Int) : InternalTransferResult

    data class DestinationNotFound(val index: Int) : InternalTransferResult

    data class KeyReused(val transferId: String) : InternalTransferResult

    data object Halted : InternalTransferResult

    /** 이동 둘 이상 — 지금은 이동 하나만 받는다(transfer.md 2절). */
    data object Unsupported : InternalTransferResult
}

/**
 * 내부 이동 접수(transfer.md 2절). 형식 → 같은 키 → 자산 → 자릿수 → 이동 둘 이상 → 출발 → 받는 곳 → 저장 순.
 * 송금 저장이 0행이면(같은 키·정지) 되돌리고 새 트랜잭션에서 같은 키를 다시 읽는다. 벤더를 부르지 않는다.
 */
class AcceptInternalTransfer internal constructor(
    private val store: TransferStore,
    private val accounts: TransferAccounts,
    private val listAssets: ListAssets,
    private val tx: TransactionTemplate,
) {
    fun accept(request: InternalTransferRequest): InternalTransferResult {
        problems(request).takeIf { it.isNotEmpty() }?.let { return InternalTransferResult.Invalid(it) }
        val amounts = request.legs.map { BigDecimal(it.amount).stripTrailingZeros() }
        existing(request, amounts)?.let { return it }

        val listed = listAssets.list().filter { it.network == request.network }.associateBy { it.symbol }
        val unlisted = request.legs.indices.filter { request.legs[it].symbol !in listed }
        if (unlisted.isNotEmpty()) return InternalTransferResult.AssetNotSupported(unlisted)
        val tooPrecise = request.legs.indices.mapNotNull { i ->
            val decimals = listed.getValue(request.legs[i].symbol).decimals
            (i to decimals).takeIf { TransferRules.tooPrecise(amounts[i], decimals) }
        }
        if (tooPrecise.isNotEmpty()) return InternalTransferResult.PrecisionExceeded(tooPrecise)
        if (request.legs.size > 1) return InternalTransferResult.Unsupported

        val fromAccount = request.legs.first().from
        val from = accounts.wallet(fromAccount, request.network)
        if (from == null || !from.hasVendorWallet) return InternalTransferResult.SourceNotFound(null)
        val sourceSymbols = accounts.mappedSymbols(fromAccount, request.network)
        request.legs.indexOfFirst { it.symbol !in sourceSymbols }
            .takeIf { it >= 0 }
            ?.let { return InternalTransferResult.SourceNotFound(it) }
        val legs = request.legs.mapIndexed { i, leg ->
            if (leg.to == leg.from) return InternalTransferResult.SameAccount(i)
            val to = accounts.wallet(leg.to, request.network)
            if (to == null || leg.symbol !in accounts.mappedSymbols(leg.to, request.network)) {
                return InternalTransferResult.DestinationNotFound(i)
            }
            StoredLeg(leg.symbol, amounts[i], to.address)
        }

        val id = Ids.next("trf")
        val saved = tx.execute { status ->
            val transfer = NewTransfer(
                id,
                TransferTypes.INTERNAL_TRANSFER,
                request.externalTxId,
                request.tid,
                request.network,
                from.address,
            )
            if (!store.insert(transfer)) {
                status.setRollbackOnly()
                return@execute false
            }
            legs.forEachIndexed { i, leg -> store.insertLeg(id, i, leg) }
            true
        }!!
        if (saved) return InternalTransferResult.Accepted(id)
        return existing(request, amounts) ?: InternalTransferResult.Halted
    }

    /** 같은 키가 있으면 같은 내용이면 202, 다르면 409. 없으면 null. */
    private fun existing(request: InternalTransferRequest, amounts: List<BigDecimal>): InternalTransferResult? {
        val stored = store.find(request.externalTxId) ?: return null
        return if (sameContent(stored, request, amounts)) {
            InternalTransferResult.Accepted(stored.id)
        } else {
            InternalTransferResult.KeyReused(stored.id)
        }
    }

    // 계정 id는 저장한 주소의 계정으로 비교한다(문자 그대로)
    private fun sameContent(
        stored: StoredTransfer,
        request: InternalTransferRequest,
        amounts: List<BigDecimal>,
    ): Boolean {
        if (stored.type != TransferTypes.INTERNAL_TRANSFER || stored.network != request.network ||
            stored.tid != request.tid || stored.legs.size != request.legs.size
        ) {
            return false
        }
        val owners = accounts.owners(stored.network, stored.legs.map { it.to } + stored.from)
        val fromAccount = owners[stored.from]?.accountId
        return stored.legs.indices.all { i ->
            val leg = request.legs[i]
            val storedLeg = stored.legs[i]
            leg.from == fromAccount &&
                leg.to == owners[storedLeg.to]?.accountId &&
                leg.symbol == storedLeg.symbol &&
                amounts[i].compareTo(storedLeg.amount) == 0
        }
    }

    private fun problems(request: InternalTransferRequest): List<FieldProblem> {
        val problems = listOfNotNull(
            TransferRules.externalTxId(request.externalTxId),
            TransferRules.tid(request.tid),
            TransferRules.network(request.network),
        ).toMutableList()
        if (request.legs.size !in 1..MAX_LEGS) return problems + FieldProblem(LEGS, "must have 1 to $MAX_LEGS items")
        val first = request.legs.first().from
        val seen = mutableSetOf<Pair<String, String>>()
        request.legs.forEachIndexed { i, leg ->
            val at = "$LEGS[$i]"
            problems += listOfNotNull(
                accountId(leg.from, "$at.from"),
                accountId(leg.to, "$at.to"),
                TransferRules.symbol(leg.symbol, "$at.symbol"),
                TransferRules.amount(leg.amount, "$at.amount"),
                FieldProblem("$at.from", "must be the same as legs[0].from").takeIf { i > 0 && leg.from != first },
                FieldProblem(at, "duplicate to and symbol").takeUnless { seen.add(leg.to to leg.symbol) },
            )
        }
        return problems
    }

    // 비었거나 UTF-16 36단위를 넘으면 형식 오류, 그 밖의 틀린 id는 없는 계정으로 거절한다(openapi InternalTransferLeg)
    private fun accountId(value: String, field: String): FieldProblem? =
        FieldProblem(field, "must be 1 to $MAX_ACCOUNT_ID characters").takeUnless { value.length in 1..MAX_ACCOUNT_ID }

    private companion object {
        const val LEGS = "legs"
        const val MAX_LEGS = 10
        const val MAX_ACCOUNT_ID = 36
    }
}
