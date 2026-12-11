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

    /** 주소 잔고를 (계정 용도, 네트워크, 자산)별로 더한 것 — 주소의 계정과 그 용도로 잇는다(ledger.md 4.3절 결정 3). */
    fun purposeBalances(): List<PurposeBalance> = jdbc
        .sql(
            """
                SELECT a.acnt_pps_cd AS purpose, b.ntwk_cd AS network, b.tkn_smbl AS symbol, sum(b.bal_amt) AS balance
                FROM bcm_addr_bal_m b
                JOIN bcm_acnt_addr_m d ON d.ntwk_cd = b.ntwk_cd AND d.wllt_addr = b.wllt_addr
                JOIN bcm_acnt_m a ON a.acnt_id = d.acnt_id
                GROUP BY a.acnt_pps_cd, b.ntwk_cd, b.tkn_smbl
            """.trimIndent(),
        ).query { rs, _ ->
            PurposeBalance(
                rs.getString("purpose"),
                rs.getString("network"),
                rs.getString("symbol"),
                rs.getBigDecimal("balance"),
            )
        }.list()
}

internal data class PurposeBalance(
    val purpose: String,
    val network: String,
    val symbol: String,
    val balance: BigDecimal,
)

/** 잔고 행 키. 정렬 순서가 잔고 행 잠금 순서다 — 모든 확정이 같은 순서로 잠근다. */
internal data class BalanceKey(val ntwkCd: String, val wlltAddr: String, val tknSmbl: String) : Comparable<BalanceKey> {
    override fun compareTo(other: BalanceKey): Int =
        compareValuesBy(this, other, { it.ntwkCd }, { it.wlltAddr }, { it.tknSmbl })
}
