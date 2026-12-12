package com.whatto.bcm.transfer.store

import org.springframework.jdbc.core.simple.JdbcClient
import java.math.BigDecimal
import java.time.Duration

/** 송금·이동 표(transfer.md 10.1·10.2절) — 접수 쪽 읽기·쓰기. */
internal class TransferStore(private val jdbc: JdbcClient) {
    /** 같은 멱등 키의 송금과 이동들(leg_no 순). 없으면 null. */
    fun find(externalTxId: String): StoredTransfer? {
        val head = jdbc
            .sql("SELECT trf_id, trf_typ_cd, ntwk_cd, tid FROM bcm_trf_m WHERE ext_tx_id = :key")
            .param("key", externalTxId)
            .query { rs, _ ->
                StoredTransfer(
                    rs.getString("trf_id"),
                    rs.getString("trf_typ_cd"),
                    rs.getString("ntwk_cd"),
                    rs.getString("tid"),
                    emptyList(),
                )
            }.optional()
            .orElse(null) ?: return null
        val legs = jdbc
            .sql("SELECT tkn_smbl, amt, rcv_addr FROM bcm_trf_leg_l WHERE trf_id = :id ORDER BY leg_no")
            .param("id", head.id)
            .query { rs, _ -> StoredLeg(rs.getString("tkn_smbl"), rs.getBigDecimal("amt"), rs.getString("rcv_addr")) }
            .list()
        return head.copy(legs = legs)
    }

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

internal data class StoredTransfer(
    val id: String,
    val type: String,
    val network: String,
    val tid: String,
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
