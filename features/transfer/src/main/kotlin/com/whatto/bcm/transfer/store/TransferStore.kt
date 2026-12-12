package com.whatto.bcm.transfer.store

import org.springframework.jdbc.core.simple.JdbcClient
import java.math.BigDecimal
import java.sql.ResultSet
import java.time.Duration
import java.time.Instant
import java.time.OffsetDateTime

/** 송금·이동 표(transfer.md 10.1·10.2절) — 접수·조회 쪽 읽기·쓰기. */
internal class TransferStore(private val jdbc: JdbcClient) {
    /** 같은 멱등 키의 송금과 이동들. 없으면 null. */
    fun find(externalTxId: String): StoredTransfer? = transfers("t.ext_tx_id = :value", externalTxId).singleOrNull()

    /** 그 `tid`의 출금·내부 이동, 송금 id 순(DAW-CORE 조회 — 다른 종류는 빼고). */
    fun findByTid(tid: String): List<StoredTransfer> =
        transfers("t.tid = :value AND t.trf_typ_cd IN ('WITHDRAWAL', 'INTERNAL_TRANSFER')", tid)

    private fun transfers(condition: String, value: String): List<StoredTransfer> {
        val heads = jdbc
            .sql(
                """
                    SELECT t.trf_id, t.trf_typ_cd, t.ext_tx_id, t.tid, t.ntwk_cd, t.src_addr, t.trf_stcd, t.fail_rsn_cd,
                           t.frst_reg_dttm, t.stts_chng_dttm,
                           (SELECT a.tx_hash FROM bcm_trf_atmp_m a WHERE a.trf_id = t.trf_id
                            ORDER BY a.atmp_no DESC LIMIT 1) AS tx_hash
                    FROM bcm_trf_m t WHERE $condition ORDER BY t.trf_id
                """.trimIndent(),
            ).param("value", value)
            .query { rs, _ -> head(rs) }
            .list()
        if (heads.isEmpty()) return heads
        val legs = jdbc
            .sql(
                "SELECT trf_id, tkn_smbl, amt, rcv_addr FROM bcm_trf_leg_l WHERE trf_id IN (:ids) ORDER BY trf_id, leg_no",
            ).param("ids", heads.map { it.id })
            .query { rs, _ ->
                rs.getString("trf_id") to
                    StoredLeg(rs.getString("tkn_smbl"), rs.getBigDecimal("amt"), rs.getString("rcv_addr"))
            }.list()
            .groupBy({ it.first }, { it.second })
        return heads.map { it.copy(legs = legs.getValue(it.id)) }
    }

    private fun head(rs: ResultSet) = StoredTransfer(
        id = rs.getString("trf_id"),
        type = rs.getString("trf_typ_cd"),
        externalTxId = rs.getString("ext_tx_id"),
        tid = rs.getString("tid"),
        network = rs.getString("ntwk_cd"),
        from = rs.getString("src_addr"),
        status = rs.getString("trf_stcd"),
        failureReason = rs.getString("fail_rsn_cd"),
        createdAt = rs.getObject("frst_reg_dttm", OffsetDateTime::class.java).toInstant(),
        statusChangedAt = rs.getObject("stts_chng_dttm", OffsetDateTime::class.java).toInstant(),
        txHash = rs.getString("tx_hash"),
        legs = emptyList(),
    )

    /**
     * [addresses] 가운데 막힌 주소 — 열린 송금 중 벤더에 생겼는지 모름(제출 기록 있는 `REQUESTED`)·보류가 있거나,
     * 블록 포함 전(`REQUESTED`·`SUBMITTED`·`BROADCAST`) 송금이 접수 뒤 [blockAfter]를 넘긴 주소(10.1절).
     */
    fun blocked(network: String, addresses: Collection<String>, blockAfter: Duration): Set<String> = jdbc
        .sql(
            """
                SELECT DISTINCT src_addr AS address FROM bcm_trf_m
                WHERE ntwk_cd = :network AND src_addr IN (:addresses)
                  AND trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')
                  AND ((trf_stcd = 'REQUESTED' AND sbmt_dttm IS NOT NULL)
                    OR hold_rsn_cd IS NOT NULL
                    OR (trf_stcd IN ('REQUESTED', 'SUBMITTED', 'BROADCAST')
                        AND frst_reg_dttm < now() - CAST(:ms AS bigint) * interval '1 millisecond'))
            """.trimIndent(),
        ).param("network", network)
        .param("addresses", addresses.toList())
        .param("ms", blockAfter.toMillis())
        .query { rs, _ -> rs.getString("address") }
        .set()

    /** 정지 중이 아닐 때만 `REQUESTED`로 넣는다 — 정지 행을 같은 문장에서 FOR SHARE로 읽는다. 0행이면 같은 키 또는 정지. */
    fun insert(transfer: NewTransfer): Boolean = jdbc
        .sql(
            """
                INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd,
                                       next_run_dttm, frst_reg_dttm, stts_chng_dttm)
                SELECT :id, :type, :key, :tid, :network, :from, 'REQUESTED', now(), now(), now()
                FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE
                ON CONFLICT (ext_tx_id) DO NOTHING
            """.trimIndent(),
        ).param("id", transfer.id)
        .param("type", transfer.type)
        .param("key", transfer.externalTxId)
        .param("tid", transfer.tid)
        .param("network", transfer.network)
        .param("from", transfer.from)
        .update() == 1

    fun insertLeg(transferId: String, legNo: Int, leg: StoredLeg) {
        jdbc
            .sql(
                "INSERT INTO bcm_trf_leg_l (trf_id, leg_no, tkn_smbl, amt, rcv_addr) " +
                    "VALUES (:id, :legNo, :symbol, :amount, :to)",
            ).param("id", transferId)
            .param("legNo", legNo)
            .param("symbol", leg.symbol)
            .param("amount", leg.amount)
            .param("to", leg.to)
            .update()
    }
}

/** 송금 한 건 — 상태는 내부 상태(`trf_stcd`), 거래 hash는 마지막 시도의 것. */
internal data class StoredTransfer(
    val id: String,
    val type: String,
    val externalTxId: String,
    val tid: String,
    val network: String,
    val from: String,
    val status: String,
    val failureReason: String?,
    val createdAt: Instant,
    val statusChangedAt: Instant,
    val txHash: String?,
    val legs: List<StoredLeg>,
)

/** 이동 하나 — 금액은 끝자리 0을 뗀 실제 값, 받는 주소는 정규형. */
internal data class StoredLeg(val symbol: String, val amount: BigDecimal, val to: String)

internal data class NewTransfer(
    val id: String,
    val type: String,
    val externalTxId: String,
    val tid: String,
    val network: String,
    val from: String,
)
