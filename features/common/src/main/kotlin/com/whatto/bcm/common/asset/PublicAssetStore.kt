package com.whatto.bcm.common.asset

import com.whatto.bcm.common.usecase.AssetKey
import org.springframework.jdbc.core.simple.JdbcClient

/** public asset 목록(`bcm_pblc_ast_m`, account.md 5.8절) 읽기. */
internal class PublicAssetStore(private val jdbc: JdbcClient) {
    fun keys(): List<AssetKey> = jdbc
        .sql("SELECT ntwk_cd AS network, tkn_smbl AS symbol FROM bcm_pblc_ast_m")
        .query { rs, _ -> AssetKey(rs.getString("network"), rs.getString("symbol")) }
        .list()
}
