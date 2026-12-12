package com.whatto.bcm.account.store

import com.whatto.bcm.account.usecase.AddressOwner
import com.whatto.bcm.account.usecase.NetworkWallet
import org.springframework.jdbc.core.simple.JdbcClient

/** 송금이 읽는 계정 주소·매핑과 주소의 계정(account.md 5.9절). */
internal class OwnerStore(private val jdbc: JdbcClient) {
    /** 계정의 그 네트워크 주소와 벤더 지갑 유무. 계정·주소가 없으면 null. */
    fun wallet(accountId: String, network: String): NetworkWallet? = jdbc
        .sql(
            """
                SELECT a.wllt_addr AS address, r.vndr_ref IS NOT NULL AS has_wallet
                FROM bcm_acnt_addr_m a
                JOIN bcm_ntwk_rsrc_m r ON r.stck_no = a.stck_no AND r.ntwk_cd = a.ntwk_cd
                WHERE a.acnt_id = :accountId AND a.ntwk_cd = :network
            """.trimIndent(),
        ).param("accountId", accountId)
        .param("network", network)
        .query { rs, _ -> NetworkWallet(rs.getString("address"), rs.getBoolean("has_wallet")) }
        .optional()
        .orElse(null)

    /** 계정에 그 네트워크로 매핑된(`MAPPED`) 자산 기호들. */
    fun mappedSymbols(accountId: String, network: String): Set<String> = jdbc
        .sql(
            "SELECT tkn_smbl FROM bcm_acnt_ast_m WHERE acnt_id = :accountId AND ntwk_cd = :network AND map_stcd = 'MAPPED'",
        ).param("accountId", accountId)
        .param("network", network)
        .query { rs, _ -> rs.getString("tkn_smbl") }
        .set()

    /** 그 네트워크 주소들의 계정 — 계정 주소가 아닌 주소는 빠진다. */
    fun owners(network: String, addresses: Collection<String>): Map<String, AddressOwner> = jdbc
        .sql(
            """
                SELECT a.wllt_addr AS address, a.acnt_id, m.acnt_pps_cd AS purpose
                FROM bcm_acnt_addr_m a JOIN bcm_acnt_m m ON m.acnt_id = a.acnt_id
                WHERE a.ntwk_cd = :network AND a.wllt_addr IN (:addresses)
            """.trimIndent(),
        ).param("network", network)
        .param("addresses", addresses.toList())
        .query { rs, _ -> rs.getString("address") to AddressOwner(rs.getString("acnt_id"), rs.getString("purpose")) }
        .list()
        .toMap()
}
