package com.whatto.bcm.account.store

import com.whatto.bcm.account.usecase.AccountAddress
import com.whatto.bcm.common.usecase.AssetKey
import org.springframework.jdbc.core.simple.JdbcClient

/**
 * 계정 주소·계정 매핑·매핑 이력(account.md 5.9절)과 재고 연결(3.4절). 조회 말고는 발급·빼기 트랜잭션 안에서 부른다.
 * 조합 목록 인자는 비어 있지 않아야 한다(`IN ()`·`VALUES` 빈 목록은 SQL 오류).
 */
internal class AddressStore(private val jdbc: JdbcClient) {
    /** 계정 행을 잠근다(FOR UPDATE). 그 종류의 계정이 없으면 false. */
    fun lockAccount(accountId: String, accountType: String): Boolean = jdbc
        .sql("SELECT acnt_id FROM bcm_acnt_m WHERE acnt_id = :accountId AND acnt_typ_cd = :accountType FOR UPDATE")
        .param("accountId", accountId)
        .param("accountType", accountType)
        .query(String::class.java)
        .optional()
        .isPresent

    /** 잠그지 않고 본다 — 조회용. */
    fun accountExists(accountId: String, accountType: String): Boolean = jdbc
        .sql(
            "SELECT EXISTS (SELECT 1 FROM bcm_acnt_m WHERE acnt_id = :accountId AND acnt_typ_cd = :accountType) AS found",
        ).param("accountId", accountId)
        .param("accountType", accountType)
        .query(Boolean::class.java)
        .single()

    /** [keys] 가운데 이 계정에서 뺀(`UNMAPPED`) 조합. */
    fun unmapped(accountId: String, keys: Collection<AssetKey>): Set<AssetKey> = jdbc
        .sql(
            """
                SELECT ntwk_cd AS network, tkn_smbl AS symbol FROM bcm_acnt_ast_m
                WHERE acnt_id = :accountId AND map_stcd = 'UNMAPPED' AND (ntwk_cd, tkn_smbl) IN (:keys)
            """.trimIndent(),
        ).param("accountId", accountId)
        .param("keys", tuples(keys))
        .query { rs, _ -> AssetKey(rs.getString("network"), rs.getString("symbol")) }
        .set()

    fun hasAddress(accountId: String): Boolean = jdbc
        .sql("SELECT EXISTS (SELECT 1 FROM bcm_acnt_addr_m WHERE acnt_id = :accountId) AS has_address")
        .param("accountId", accountId)
        .query(Boolean::class.java)
        .single()

    /**
     * 이 벤더의 `READY` 재고 가운데 [keys]의 자산 자원이 다 있는 것 하나를 잠근다(재고 번호 작은 것부터, 잠긴 것은 건너뜀).
     * 잠금은 재고 행만 — 자산 자원은 EXISTS로 본다(bcm_api는 그 표에 잠금 권한이 없다).
     */
    fun lockReadyStock(provider: String, keys: Collection<AssetKey>): Long? = jdbc
        .sql(
            """
                SELECT s.stck_no AS stock_no FROM bcm_stck_m s
                WHERE s.prvd_cd = :provider AND s.stck_stcd = 'READY'
                  AND (SELECT count(*) FROM bcm_ast_rsrc_m a
                       WHERE a.stck_no = s.stck_no AND (a.ntwk_cd, a.tkn_smbl) IN (:keys)) = :keyCount
                ORDER BY s.stck_no
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            """.trimIndent(),
        ).param("provider", provider)
        .param("keys", tuples(keys))
        .param("keyCount", keys.size)
        .query(Long::class.java)
        .optional()
        .orElse(null)

    /** `READY` → `ASSIGNED`(조건부 UPDATE). 바뀌었으면 true. */
    fun assignStock(stockNo: Long): Boolean = jdbc
        .sql(
            "UPDATE bcm_stck_m SET stck_stcd = 'ASSIGNED', chng_dttm = now() " +
                "WHERE stck_no = :stockNo AND stck_stcd = 'READY'",
        ).param("stockNo", stockNo)
        .update() == 1

    /** 재고의 네트워크 주소를 모두 이 계정의 계정 주소로 — UPDATE 뒤 따로 낸 문장이라 직전 커밋을 본다(3.4절). */
    fun insertAddressesFromStock(accountId: String, stockNo: Long): Int = jdbc
        .sql(
            """
                INSERT INTO bcm_acnt_addr_m (acnt_id, ntwk_cd, wllt_addr, stck_no, frst_reg_dttm)
                SELECT :accountId, ntwk_cd, wllt_addr, stck_no, now() FROM bcm_ntwk_rsrc_m WHERE stck_no = :stockNo
            """.trimIndent(),
        ).param("accountId", accountId)
        .param("stockNo", stockNo)
        .update()

    /** 없는 조합만 `MAPPED`로 넣고, 넣은 조합마다 이력 `MAP` 한 줄(한 문장). */
    fun map(accountId: String, keys: Collection<AssetKey>, requestId: String) {
        jdbc
            .sql(
                """
                    WITH added AS (
                        INSERT INTO bcm_acnt_ast_m (acnt_id, ntwk_cd, tkn_smbl, map_stcd)
                        SELECT :accountId, k.ntwk_cd, k.tkn_smbl, 'MAPPED' FROM (VALUES :keys) AS k (ntwk_cd, tkn_smbl)
                        ON CONFLICT (acnt_id, ntwk_cd, tkn_smbl) DO NOTHING
                        RETURNING acnt_id, ntwk_cd, tkn_smbl
                    )
                    INSERT INTO bcm_acnt_ast_l (acnt_id, ntwk_cd, tkn_smbl, act_cd, req_id, act_dttm)
                    SELECT acnt_id, ntwk_cd, tkn_smbl, 'MAP', :requestId, now() FROM added
                """.trimIndent(),
            ).param("accountId", accountId)
            .param("keys", tuples(keys))
            .param("requestId", requestId)
            .update()
    }

    /** `MAPPED`인 조합만 `UNMAPPED`로, 바뀐 조합마다 이력 `UNMAP` 한 줄(한 문장). */
    fun unmap(accountId: String, keys: Collection<AssetKey>, requestId: String) {
        jdbc
            .sql(
                """
                    WITH removed AS (
                        UPDATE bcm_acnt_ast_m SET map_stcd = 'UNMAPPED'
                        WHERE acnt_id = :accountId AND map_stcd = 'MAPPED' AND (ntwk_cd, tkn_smbl) IN (:keys)
                        RETURNING acnt_id, ntwk_cd, tkn_smbl
                    )
                    INSERT INTO bcm_acnt_ast_l (acnt_id, ntwk_cd, tkn_smbl, act_cd, req_id, act_dttm)
                    SELECT acnt_id, ntwk_cd, tkn_smbl, 'UNMAP', :requestId, now() FROM removed
                """.trimIndent(),
            ).param("accountId", accountId)
            .param("keys", tuples(keys))
            .param("requestId", requestId)
            .update()
    }

    /** 이 계정의 `MAPPED` 조합마다 그 네트워크의 계정 주소. 순서는 부르는 쪽이 정한다. */
    fun mappedAddresses(accountId: String): List<AccountAddress> = jdbc
        .sql(
            """
                SELECT m.ntwk_cd AS network, m.tkn_smbl AS symbol, a.wllt_addr AS address
                FROM bcm_acnt_ast_m m
                JOIN bcm_acnt_addr_m a ON a.acnt_id = m.acnt_id AND a.ntwk_cd = m.ntwk_cd
                WHERE m.acnt_id = :accountId AND m.map_stcd = 'MAPPED'
            """.trimIndent(),
        ).param("accountId", accountId)
        .query { rs, _ -> AccountAddress(rs.getString("network"), rs.getString("symbol"), rs.getString("address")) }
        .list()

    // JdbcClient가 배열 목록을 (?, ?), (?, ?)로 펼친다
    private fun tuples(keys: Collection<AssetKey>): List<Array<String>> {
        require(keys.isNotEmpty()) { "조합 목록이 비었다" }
        return keys.map { arrayOf(it.network, it.symbol) }
    }
}
