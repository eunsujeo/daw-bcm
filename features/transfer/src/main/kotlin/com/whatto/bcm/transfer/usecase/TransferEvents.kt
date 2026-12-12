package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.TransferAccounts
import com.whatto.bcm.common.usecase.Outbox
import com.whatto.bcm.transfer.store.StoredTransfer
import com.whatto.bcm.transfer.store.TransferStore
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

/** 송금 단계 이벤트(asyncapi `BctxEvent`) — 상태를 바꾼 트랜잭션 안에서, 바뀐 뒤 송금 행으로 칸을 채운다. */
internal class TransferEvents(
    private val transfers: TransferStore,
    private val accounts: TransferAccounts,
    private val outbox: Outbox,
) {
    /** [steps]를 이 순서로 — 같은 관찰이라 `txHash`·`occurredAt`이 같다. 바뀐 뒤 송금 행을 돌려준다. */
    fun append(externalTxId: String, steps: List<String>, txHash: String?, at: Instant): StoredTransfer {
        val stored = transfers.find(externalTxId) ?: error("송금이 없다: $externalTxId")
        val legs = legViews(stored, ownersOf(accounts, listOf(stored))).map {
            mapOf(
                "symbol" to it.symbol,
                "from" to it.from,
                "to" to it.to,
                "amount" to it.amount,
                "fromAccountId" to it.fromAccountId,
                "toAccountId" to it.toAccountId,
                "fromPool" to it.fromPool,
                "toPool" to it.toPool,
            )
        }
        outbox.append(
            stored.id,
            steps.map { step ->
                mapOf(
                    "kind" to stored.type,
                    "tid" to stored.tid,
                    "status" to step,
                    "bcTxId" to stored.id,
                    "occurredAt" to TIME.format(at),
                    "network" to stored.network,
                    "txHash" to txHash,
                    "externalTxId" to stored.externalTxId,
                    "replacedTxHashes" to emptyList<String>(),
                    "failureReason" to if (step in CLOSED_WITH_REASON) stored.failureReason else null,
                    "legs" to legs,
                )
            },
        )
        return stored
    }

    private companion object {
        val CLOSED_WITH_REASON = setOf("FAILED", "DROPPED")
        val TIME: DateTimeFormatter = DateTimeFormatter.ofPattern(
            "yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",
        ).withZone(ZoneOffset.UTC)
    }
}
