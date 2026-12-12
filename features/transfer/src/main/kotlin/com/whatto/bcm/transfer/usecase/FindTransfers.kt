package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.AddressOwner
import com.whatto.bcm.account.usecase.TransferAccounts
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.transfer.store.StoredTransfer
import com.whatto.bcm.transfer.store.TransferStore
import java.time.Instant

/** 송금 조회 한 줄(openapi `Transfer`) — 시각은 그대로 두고 글 모양은 부르는 쪽이 정한다. */
data class TransferView(
    val bcTxId: String,
    val type: String,
    val status: String,
    val failureReason: String?,
    val createdAt: Instant,
    val statusChangedAt: Instant,
    val externalTxId: String,
    val tid: String,
    val network: String,
    val legs: List<TransferLegView>,
    val txHash: String?,
    val replacedTxHashes: List<String>,
)

/** 이동 하나 — 출금은 받는 쪽 계정 칸이 null. */
data class TransferLegView(
    val symbol: String,
    val amount: String,
    val from: String,
    val to: String,
    val fromAccountId: String,
    val fromPool: String,
    val toAccountId: String?,
    val toPool: String?,
)

sealed interface TransferLookup {
    data class Found(val transfer: TransferView) : TransferLookup

    data class Invalid(val problems: List<FieldProblem>) : TransferLookup

    data object NotFound : TransferLookup
}

sealed interface TransferListLookup {
    data class Found(val transfers: List<TransferView>) : TransferListLookup

    data class Invalid(val problems: List<FieldProblem>) : TransferListLookup
}

/** 송금 조회(transfer.md 9절) — 송금 표만 읽고 벤더를 부르지 않는다. */
class FindTransfers internal constructor(private val store: TransferStore, private val accounts: TransferAccounts) {
    fun byKey(externalTxId: String): TransferLookup {
        TransferRules.externalTxId(externalTxId)?.let { return TransferLookup.Invalid(listOf(it)) }
        // DAW-CORE 조회는 출금·내부 이동만(같은 키 비교용 읽기는 모든 종류)
        val stored = store.find(externalTxId)?.takeIf { it.type in CORE_TYPES } ?: return TransferLookup.NotFound
        return TransferLookup.Found(view(stored, owners(listOf(stored))))
    }

    /** 송금 id 순, 없으면 빈 목록. */
    fun byTid(tid: String): TransferListLookup {
        TransferRules.tid(tid)?.let { return TransferListLookup.Invalid(listOf(it)) }
        val transfers = store.findByTid(tid)
        val owners = owners(transfers)
        return TransferListLookup.Found(transfers.map { view(it, owners) })
    }

    private fun owners(transfers: List<StoredTransfer>) = ownersOf(accounts, transfers)

    private fun view(stored: StoredTransfer, owners: Map<Pair<String, String>, AddressOwner>) = TransferView(
        bcTxId = stored.id,
        type = stored.type,
        status = STATUS.getValue(stored.status),
        failureReason = stored.failureReason,
        createdAt = stored.createdAt,
        statusChangedAt = stored.statusChangedAt,
        externalTxId = stored.externalTxId,
        tid = stored.tid,
        network = stored.network,
        legs = legViews(stored, owners),
        txHash = stored.txHash,
        // 가속을 만들 때 대체된 시도의 hash를 싣는다(transfer.md 10.12절)
        replacedTxHashes = emptyList(),
    )

    private companion object {
        val CORE_TYPES = setOf(TransferTypes.WITHDRAWAL, TransferTypes.INTERNAL_TRANSFER)

        // 내부 상태 → 조회 status(transfer.md 3.1절)
        val STATUS = mapOf(
            "REQUESTED" to "REQUESTED",
            "SUBMITTED" to "REQUESTED",
            "BROADCAST" to "BROADCAST",
            "INCLUDED" to "CONFIRMED",
            "FINALIZED" to "FINALIZED",
            "FAILED" to "FAILED",
            "DROPPED" to "DROPPED",
        )
    }
}

// 네트워크마다 한 번 — (네트워크, 주소) → 계정
internal fun ownersOf(accounts: TransferAccounts, transfers: List<StoredTransfer>) = transfers
    .groupBy { it.network }
    .flatMap { (network, group) ->
        accounts.owners(network, group.flatMap { t -> t.legs.map { it.to } + t.from }.toSet())
            .map { (address, owner) -> (network to address) to owner }
    }.toMap()

/** 이동들 — 조회와 이벤트가 같은 모양(출금은 받는 쪽 계정 칸이 null). */
internal fun legViews(stored: StoredTransfer, owners: Map<Pair<String, String>, AddressOwner>): List<TransferLegView> {
    fun owner(address: String) = owners[stored.network to address]
    val from = owner(stored.from) ?: error("보내는 주소의 계정이 없다: ${stored.id}")
    val internal = stored.type == TransferTypes.INTERNAL_TRANSFER
    return stored.legs.map { leg ->
        val to = if (internal) owner(leg.to) ?: error("받는 주소의 계정이 없다: ${stored.id}") else null
        TransferLegView(
            symbol = leg.symbol,
            amount = leg.amount.stripTrailingZeros().toPlainString(),
            from = stored.from,
            to = leg.to,
            fromAccountId = from.accountId,
            fromPool = from.pool,
            toAccountId = to?.accountId,
            toPool = to?.pool,
        )
    }
}
