package com.whatto.bcm.app.api.web

import com.whatto.bcm.ledger.usecase.PoolBalance
import com.whatto.bcm.ledger.usecase.PoolBalances
import jakarta.servlet.http.HttpServletRequest
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

/** 원장 조회 — openapi `GET /ledger/pool-balances`. */
@RestController
class LedgerController(private val poolBalances: PoolBalances) {
    @GetMapping("/ledger/pool-balances")
    fun poolBalances(request: HttpServletRequest): ApiBody<List<PoolBalanceView>> =
        ApiBody(poolBalances.list().map(::PoolBalanceView), Meta(RequestIdFilter.of(request)))
}

/** openapi `LedgerPoolBalance`. */
data class PoolBalanceView(val pool: String, val network: String, val symbol: String, val balance: String) {
    // NUMERIC은 넣은 소수 자리를 그대로 둔다 — 끝 0·지수 표기 없는 소수 문자열로(ledger.md 2절)
    constructor(b: PoolBalance) : this(b.pool, b.network, b.symbol, b.balance.stripTrailingZeros().toPlainString())
}
