package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.ledger.store.BalanceKey
import com.whatto.bcm.ledger.store.LedgerStore
import java.math.BigDecimal

/** 주소 잔고 읽기(ledger.md 4절 흐름) — 한 주소·자산의 확정 잔고, 잠그지 않는다. 출금 주소 고르기·제출 전 확인이 부른다. */
class AddressBalances internal constructor(private val store: LedgerStore) {
    /** 행이 없으면(확정된 이동이 없음) 0. */
    fun of(network: String, address: String, symbol: String): BigDecimal =
        store.balance(BalanceKey(network, address, symbol)) ?: BigDecimal.ZERO
}
