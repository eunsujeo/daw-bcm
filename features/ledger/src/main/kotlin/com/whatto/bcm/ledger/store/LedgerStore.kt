package com.whatto.bcm.ledger.store

import com.whatto.bcm.ledger.usecase.LedgerLine
import org.springframework.jdbc.core.simple.JdbcClient
import java.math.BigDecimal

/** 주소별 잔고·원장 내역(ledger.md 4.1·4.2절). 쓰기는 확정 트랜잭션 안에서만 부른다. */
internal class LedgerStore(private val jdbc: JdbcClient) {
    /** 잔고에 [delta]를 더하고(없으면 그 값으로 넣음) 반영 뒤 잔고를 돌려준다 — 행은 커밋까지 잠긴다. */
    fun addBalance(key: BalanceKey, delta: BigDecimal): BigDecimal = jdbc
        .sql(
            """
                INSERT INTO bcm_addr_bal_m (ntwk_cd, wllt_addr, tkn_smbl, bal_amt)
                VALUES (:network, :address, :symbol, :delta)
                ON CONFLICT (ntwk_cd, wllt_addr, tkn_smbl) DO UPDATE SET bal_amt = bcm_addr_bal_m.bal_amt + EXCLUDED.bal_amt
                RETURNING bal_amt AS balance
            """.trimIndent(),
        ).param("network", key.ntwkCd)
        .param("address", key.wlltAddr)
        .param("symbol", key.tknSmbl)
        .param("delta", delta)
        .query(BigDecimal::class.java)
        .single()

    fun insertLine(line: LedgerLine) {
        jdbc
            .sql(
                """
                    INSERT INTO bcm_addr_bal_l
                        (bctx_id, leg_no, rsn_cd, ntwk_cd, wllt_addr, tkn_smbl, dlt_amt, frst_reg_dttm)
                    VALUES (:bctxId, :leg, :reason, :network, :address, :symbol, :amount, now())
                """.trimIndent(),
            ).param("bctxId", line.bctxId)
            .param("leg", line.leg)
            .param("reason", line.reason)
            .param("network", line.network)
            .param("address", line.address)
            .param("symbol", line.symbol)
            .param("amount", line.amount)
            .update()
    }

    // 잔고는 네이티브 SQL로 바뀌므로 JPA로 읽지 않는다 — 한 트랜잭션 안 JPA 1차 캐시는 그 뒤 반영·커밋을 보지 못한다
    fun balance(key: BalanceKey): BigDecimal? = jdbc
        .sql(
            "SELECT bal_amt AS balance FROM bcm_addr_bal_m " +
                "WHERE ntwk_cd = :network AND wllt_addr = :address AND tkn_smbl = :symbol",
        ).param("network", key.ntwkCd)
        .param("address", key.wlltAddr)
        .param("symbol", key.tknSmbl)
        .query(BigDecimal::class.java)
        .optional()
        .orElse(null)
}

/** 잔고 행 키. 정렬 순서가 잔고 행 잠금 순서다 — 모든 확정이 같은 순서로 잠근다. */
internal data class BalanceKey(val ntwkCd: String, val wlltAddr: String, val tknSmbl: String) : Comparable<BalanceKey> {
    override fun compareTo(other: BalanceKey): Int =
        compareValuesBy(this, other, { it.ntwkCd }, { it.wlltAddr }, { it.tknSmbl })
}
