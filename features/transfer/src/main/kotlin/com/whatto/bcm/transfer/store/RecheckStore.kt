package com.whatto.bcm.transfer.store

import org.springframework.jdbc.core.simple.JdbcClient

/** 입금 처리(`bcm-relay`)가 송금 쪽에 넘기는 일의 문장(transfer.md 7절, 10절 DB 단계). `next_run_dttm`만 바꾼다. */
internal class RecheckStore(private val jdbc: JdbcClient) {
    /** 그 벤더 송금 id의 열린 송금을 선점 중이 아니면 다음 실행을 지금으로 — 바꾼 행 수. */
    fun pullByVendorId(vendorTransferId: String): Int = jdbc
        .sql(
            """
            UPDATE bcm_trf_m t SET next_run_dttm = now()
            FROM bcm_trf_atmp_m a
            WHERE a.vndr_trf_id = :vendorTransferId AND t.trf_id = a.trf_id
              AND t.trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED') AND t.lease_tkn IS NULL
            """.trimIndent(),
        ).param("vendorTransferId", vendorTransferId)
        .update()

    /** 그 네트워크에서 그 txHash를 가진 내부 이동이 있는지(종결 여부 상관없음). */
    fun internalWithHash(network: String, txHash: String): Boolean = jdbc
        .sql(
            """
            SELECT EXISTS (
                SELECT 1 FROM bcm_trf_atmp_m a JOIN bcm_trf_m t ON t.trf_id = a.trf_id
                WHERE a.tx_hash = :txHash AND t.ntwk_cd = :network AND t.trf_typ_cd = 'INTERNAL_TRANSFER'
            ) AS found
            """.trimIndent(),
        ).param("txHash", txHash)
        .param("network", network)
        .query { rs, _ -> rs.getBoolean("found") }
        .single()

    /**
     * 같은 (네트워크, 보낸 주소)에서 (받는 주소, 자산) 이동이 있는 열린 내부 이동을 찾고, 선점 중이 아닌 것은 다음 실행을
     * 지금으로 — 찾은 송금 수(선점 중이라 그대로 둔 것 포함).
     */
    fun pullOpenInternal(network: String, from: String, to: String, symbol: String): Int = jdbc
        .sql(
            """
            WITH found AS (
                SELECT t.trf_id FROM bcm_trf_m t
                WHERE t.ntwk_cd = :network AND t.src_addr = :from AND t.trf_typ_cd = 'INTERNAL_TRANSFER'
                  AND t.trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')
                  AND EXISTS (
                      SELECT 1 FROM bcm_trf_leg_l l WHERE l.trf_id = t.trf_id AND l.rcv_addr = :to AND l.tkn_smbl = :symbol
                  )
            ), pulled AS (
                UPDATE bcm_trf_m t SET next_run_dttm = now()
                FROM found f
                WHERE t.trf_id = f.trf_id AND t.lease_tkn IS NULL AND t.trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')
            )
            SELECT count(*) AS found FROM found
            """.trimIndent(),
        ).param("network", network)
        .param("from", from)
        .param("to", to)
        .param("symbol", symbol)
        .query { rs, _ -> rs.getInt("found") }
        .single()
}
