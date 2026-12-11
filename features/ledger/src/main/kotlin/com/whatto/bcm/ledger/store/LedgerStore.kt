package com.whatto.bcm.ledger.store

import com.whatto.bcm.ledger.usecase.LedgerLine
import jakarta.persistence.Column
import jakarta.persistence.Embeddable
import jakarta.persistence.EmbeddedId
import jakarta.persistence.Entity
import jakarta.persistence.Table
import org.hibernate.annotations.Immutable
import org.springframework.data.jpa.repository.JpaRepository
import org.springframework.jdbc.core.simple.JdbcClient
import java.io.Serializable
import java.math.BigDecimal

/** 주소별 잔고·원장 내역(ledger.md 4.1·4.2절). 쓰기는 확정 트랜잭션 안에서만 부른다. */
internal class LedgerStore(private val jdbc: JdbcClient, private val balances: BalanceRepository) {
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

    fun balance(key: BalanceKey): BigDecimal? = balances.findById(key).map { it.balAmt }.orElse(null)
}

@Embeddable
internal data class BalanceKey(
    @Column(name = "ntwk_cd") val ntwkCd: String,
    @Column(name = "wllt_addr") val wlltAddr: String,
    @Column(name = "tkn_smbl") val tknSmbl: String,
) : Serializable,
    Comparable<BalanceKey> {
    // 잠금 순서 — 모든 확정이 같은 순서로 잔고 행을 잠근다
    override fun compareTo(other: BalanceKey): Int =
        compareValuesBy(this, other, { it.ntwkCd }, { it.wlltAddr }, { it.tknSmbl })
}

@Entity
@Immutable
@Table(name = "bcm_addr_bal_m")
internal class BalanceEntity(
    @EmbeddedId
    val key: BalanceKey,
    @Column(name = "bal_amt")
    val balAmt: BigDecimal,
)

internal interface BalanceRepository : JpaRepository<BalanceEntity, BalanceKey>
