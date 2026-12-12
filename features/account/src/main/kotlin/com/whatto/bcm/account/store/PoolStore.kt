package com.whatto.bcm.account.store

import org.springframework.jdbc.core.simple.JdbcClient
import java.sql.Types
import java.time.OffsetDateTime

/** 출금 Pool 주소·BCM 주소 확인·출금 주소 배정(account.md 2.1절, transfer.md 1절·10.7절). */
internal class PoolStore(private val jdbc: JdbcClient) {
    /** 그 (네트워크, 자산)이 매핑된 출금용 계정의 그 네트워크 주소 가운데 벤더 지갑이 있는 것, 주소 순. */
    fun addresses(network: String, symbol: String): List<String> = jdbc
        .sql(
            """
                SELECT a.wllt_addr AS address
                FROM bcm_acnt_m m
                JOIN bcm_acnt_ast_m s ON s.acnt_id = m.acnt_id AND s.ntwk_cd = :network AND s.tkn_smbl = :symbol
                JOIN bcm_acnt_addr_m a ON a.acnt_id = m.acnt_id AND a.ntwk_cd = :network
                JOIN bcm_ntwk_rsrc_m r ON r.stck_no = a.stck_no AND r.ntwk_cd = a.ntwk_cd
                WHERE m.acnt_typ_cd = 'BANK' AND m.acnt_pps_cd = 'BANK_WITHDRAWAL_POOL'
                  AND s.map_stcd = 'MAPPED' AND r.vndr_ref IS NOT NULL
                ORDER BY a.wllt_addr
            """.trimIndent(),
        ).param("network", network)
        .param("symbol", symbol)
        .query { rs, _ -> rs.getString("address") }
        .list()

    /** 계정 주소이거나 같은 네트워크의 재고 기본 주소(연결 전·버린 재고 포함). */
    fun isBcmAddress(network: String, address: String): Boolean = jdbc
        .sql(
            """
                SELECT EXISTS (SELECT 1 FROM bcm_acnt_addr_m WHERE ntwk_cd = :network AND wllt_addr = :address)
                    OR EXISTS (SELECT 1 FROM bcm_ntwk_rsrc_m WHERE ntwk_cd = :network AND wllt_addr = :address) AS found
            """.trimIndent(),
        ).param("network", network)
        .param("address", address)
        .query(Boolean::class.java)
        .single()

    /** [addresses] 가운데 마지막 배정 시각이 가장 이른 하나(이력 없음이 먼저)와 그 값 — 잠그지 않는다. */
    fun oldest(network: String, addresses: Collection<String>): Assignment = jdbc
        .sql(
            """
                SELECT a.wllt_addr AS address, g.last_asgn_dttm AS assigned_at
                FROM bcm_acnt_addr_m a
                LEFT JOIN bcm_addr_asgn_m g ON g.ntwk_cd = a.ntwk_cd AND g.wllt_addr = a.wllt_addr
                WHERE a.ntwk_cd = :network AND a.wllt_addr IN (:addresses)
                ORDER BY g.last_asgn_dttm NULLS FIRST, a.wllt_addr
                LIMIT 1
            """.trimIndent(),
        ).param("network", network)
        .param("addresses", addresses.toList())
        .query { rs, _ -> Assignment(rs.getString("address"), rs.getObject("assigned_at", OffsetDateTime::class.java)) }
        .single()

    /** 마지막 배정 시각을 지금으로 — 읽은 값([Assignment.at], 이력 없음은 null)과 같을 때만. 0행이면 그사이 다른 배정. */
    fun assign(network: String, read: Assignment): Boolean = jdbc
        .sql(
            """
                INSERT INTO bcm_addr_asgn_m (ntwk_cd, wllt_addr, last_asgn_dttm) VALUES (:network, :address, now())
                ON CONFLICT (ntwk_cd, wllt_addr) DO UPDATE SET last_asgn_dttm = now()
                WHERE bcm_addr_asgn_m.last_asgn_dttm IS NOT DISTINCT FROM :read
            """.trimIndent(),
        ).param("network", network)
        .param("address", read.address)
        .param("read", read.at, Types.TIMESTAMP_WITH_TIMEZONE)
        .update() == 1
}

internal data class Assignment(val address: String, val at: OffsetDateTime?)
