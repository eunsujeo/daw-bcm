package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.WalletAddress
import com.whatto.bcm.account.usecase.WithdrawalPool
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.common.usecase.ListAssets
import com.whatto.bcm.ledger.usecase.AddressBalances
import com.whatto.bcm.transfer.store.NewTransfer
import com.whatto.bcm.transfer.store.StoredLeg
import com.whatto.bcm.transfer.store.StoredTransfer
import com.whatto.bcm.transfer.store.TransferStore
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.math.BigDecimal
import java.time.Duration

/** 출금 요청 — 받은 그대로(형식은 [AcceptWithdrawal.accept]가 본다). `from`은 없다(BCM이 고름). */
data class WithdrawalRequest(
    val externalTxId: String,
    val network: String,
    val symbol: String,
    val amount: String,
    val toType: String,
    val toAddress: String,
    val tid: String,
)

sealed interface WithdrawalResult {
    /** 202 — 새로 접수했거나 같은 키·같은 내용(처음 받은 송금 id). */
    data class Accepted(val transferId: String) : WithdrawalResult

    data class Invalid(val problems: List<FieldProblem>) : WithdrawalResult

    data class PrecisionExceeded(val decimals: Int) : WithdrawalResult

    data object AssetNotSupported : WithdrawalResult

    /** 그 (네트워크, 자산)으로 출금할 지갑 없음(매핑된 출금용 계정·주소·벤더 지갑 없음). */
    data object SourceNotFound : WithdrawalResult

    /** 받는 주소가 그 네트워크의 BCM 주소. */
    data object InternalDestination : WithdrawalResult

    data class KeyReused(val transferId: String) : WithdrawalResult

    data object Halted : WithdrawalResult
}

/**
 * 출금 접수(transfer.md 1절). 형식 → 같은 키 → 자산 → 자릿수 → 출발 → 받는 곳 → 배정·저장 순.
 * 배정과 송금 저장은 한 트랜잭션이고, 배정을 잃거나(그사이 다른 접수) 저장이 0행이면(같은 키·정지) 그 트랜잭션을 되돌린다.
 * 벤더를 부르지 않는다.
 */
class AcceptWithdrawal internal constructor(
    private val store: TransferStore,
    private val pool: WithdrawalPool,
    private val balances: AddressBalances,
    private val listAssets: ListAssets,
    private val tx: TransactionTemplate,
    private val blockAfter: Duration,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    fun accept(request: WithdrawalRequest): WithdrawalResult {
        problems(request).takeIf { it.isNotEmpty() }?.let { return WithdrawalResult.Invalid(it) }
        val amount = BigDecimal(request.amount).stripTrailingZeros()
        // 주소 형식을 모르는 네트워크는 받은 그대로 — 자산 확인에서 거절된다
        val to = WalletAddress.normalize(request.network, request.toAddress) ?: request.toAddress
        val leg = StoredLeg(request.symbol, amount, to)
        existing(request, leg)?.let { return it }

        val asset = listAssets.list().find { it.network == request.network && it.symbol == request.symbol }
            ?: return WithdrawalResult.AssetNotSupported
        if (TransferRules.tooPrecise(amount, asset.decimals)) return WithdrawalResult.PrecisionExceeded(asset.decimals)
        val candidates = pool.addresses(request.network, request.symbol)
        if (candidates.isEmpty()) return WithdrawalResult.SourceNotFound
        if (pool.isBcmAddress(request.network, to)) return WithdrawalResult.InternalDestination

        val targets = targets(request, candidates, amount)
        val id = Ids.next("trf")
        while (true) {
            when (save(id, request, leg, targets)) {
                Saved.YES -> return WithdrawalResult.Accepted(id)
                Saved.NOT_INSERTED -> return existing(request, leg) ?: WithdrawalResult.Halted
                Saved.ASSIGN_LOST -> continue
            }
        }
    }

    // 막히지 않았고 원장 잔고가 출금액 이상인 주소. 없으면 Pool 전체에서 고르고 경보(거절하지 않음)
    private fun targets(request: WithdrawalRequest, candidates: List<String>, amount: BigDecimal): List<String> {
        val blocked = store.blocked(request.network, candidates, blockAfter)
        val ready = candidates.filter {
            it !in blocked && balances.of(request.network, it, request.symbol) >= amount
        }
        if (ready.isNotEmpty()) return ready
        log.warn(
            "alert=WITHDRAWAL_POOL_NOT_READY network={} symbol={} blocked={} pool={}",
            request.network,
            request.symbol,
            blocked.size,
            candidates.size,
        )
        return candidates
    }

    private fun save(id: String, request: WithdrawalRequest, leg: StoredLeg, targets: List<String>): Saved =
        tx.execute { status ->
            val from = pool.assign(request.network, targets)
            if (from == null) {
                status.setRollbackOnly()
                return@execute Saved.ASSIGN_LOST
            }
            val transfer = NewTransfer(id, WITHDRAWAL, request.externalTxId, request.tid, request.network, from)
            if (!store.insert(transfer)) {
                status.setRollbackOnly()
                return@execute Saved.NOT_INSERTED
            }
            store.insertLeg(id, 0, leg)
            Saved.YES
        }!!

    /** 같은 키가 있으면 같은 내용이면 202, 다르면 409. 없으면 null. */
    private fun existing(request: WithdrawalRequest, leg: StoredLeg): WithdrawalResult? {
        val stored = store.find(request.externalTxId) ?: return null
        return if (sameContent(stored, request, leg)) {
            WithdrawalResult.Accepted(stored.id)
        } else {
            WithdrawalResult.KeyReused(stored.id)
        }
    }

    private fun sameContent(stored: StoredTransfer, request: WithdrawalRequest, leg: StoredLeg): Boolean {
        val storedLeg = stored.legs.singleOrNull() ?: return false
        return stored.type == WITHDRAWAL &&
            stored.network == request.network &&
            stored.tid == request.tid &&
            storedLeg.symbol == leg.symbol &&
            storedLeg.amount.compareTo(leg.amount) == 0 &&
            storedLeg.to == leg.to
    }

    private fun problems(request: WithdrawalRequest): List<FieldProblem> = listOfNotNull(
        TransferRules.externalTxId(request.externalTxId),
        TransferRules.network(request.network),
        TransferRules.symbol(request.symbol),
        TransferRules.amount(request.amount),
        FieldProblem("to.type", "must be ADDRESS").takeUnless { request.toType == ADDRESS },
        toAddressProblem(request),
        TransferRules.tid(request.tid),
    )

    // 주소 형식을 아는 네트워크만 본다
    private fun toAddressProblem(request: WithdrawalRequest): FieldProblem? {
        if (!WalletAddress.supports(request.network)) return null
        return FieldProblem("to.address", "must be a ${request.network} address")
            .takeIf { WalletAddress.normalize(request.network, request.toAddress) == null }
    }

    private enum class Saved { YES, NOT_INSERTED, ASSIGN_LOST }

    private companion object {
        const val WITHDRAWAL = "WITHDRAWAL"
        const val ADDRESS = "ADDRESS"
    }
}
