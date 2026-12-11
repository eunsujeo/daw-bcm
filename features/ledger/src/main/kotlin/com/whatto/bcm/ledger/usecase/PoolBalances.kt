package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.account.usecase.AccountPurposes
import com.whatto.bcm.ledger.store.LedgerStore
import java.math.BigDecimal

/** 풀·네트워크·자산별 확정 잔고 하나. */
data class PoolBalance(val pool: String, val network: String, val symbol: String, val balance: BigDecimal)

/** 풀 잔고 조회(ledger.md 2절) — 주소 잔고를 계정 용도별로 더한 뒤 용도 → 풀로 바꿔 다시 더한다. 잠그지 않는다. */
class PoolBalances internal constructor(private val store: LedgerStore) {
    /** (풀, 네트워크, 자산) 순. 잔고 행이 있는 조합만 — 합이 0이어도 싣는다. */
    fun list(): List<PoolBalance> = store
        .purposeBalances()
        .groupBy { Triple(pool(it.purpose), it.network, it.symbol) }
        .map { (key, rows) -> PoolBalance(key.first, key.second, key.third, rows.sumOf { it.balance }) }
        .sortedWith(compareBy({ it.pool }, { it.network }, { it.symbol }))

    private fun pool(purpose: String): String = AccountPurposes.poolOf(purpose) ?: error("풀을 모르는 계정 용도: $purpose")
}
