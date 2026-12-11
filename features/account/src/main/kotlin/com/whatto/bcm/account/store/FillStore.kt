package com.whatto.bcm.account.store

import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.common.usecase.AssetKey
import org.springframework.jdbc.core.simple.JdbcClient

/**
 * 재고 채우기의 표(account.md 5.2~5.8절). 쓰는 문장은 lease 토큰을 잠근 트랜잭션 안에서 부른다(account.md 5.10절).
 * 조합 목록 인자는 비어 있지 않아야 한다(`VALUES` 빈 목록은 SQL 오류).
 */
internal class FillStore(private val jdbc: JdbcClient) {
    data class StockRow(val stockNo: Long, val round: Long, val seq: Int, val status: String)

    data class BatchRow(
        val batchId: Long,
        val round: Long,
        val kind: String,
        val namePrefix: String,
        val jobId: String?,
    )

    data class CallRow(val callId: Long, val request: ByteArray)

    data class KeyRow(val resourceId: Long, val kind: String, val ref: String)

    /** backfill할 조합 하나. [publicFirst]면 `READY` 재고에 빠진 public asset(account.md 3.5절 — 먼저 채움). */
    data class GapRow(val stockNo: Long, val network: String, val symbol: String, val publicFirst: Boolean)

    fun pendingStocks(provider: String): List<StockRow> = jdbc
        .sql(
            """
                SELECT stck_no AS stock_no, rnd_no AS round, rnd_seq AS seq, stck_stcd AS status FROM bcm_stck_m
                WHERE prvd_cd = :provider AND stck_stcd = 'PENDING' ORDER BY stck_no
            """.trimIndent(),
        ).param("provider", provider)
        .query(::stockRow)
        .list()

    fun readyCount(provider: String): Int = jdbc
        .sql("SELECT count(*) FROM bcm_stck_m WHERE prvd_cd = :provider AND stck_stcd = 'READY'")
        .param("provider", provider)
        .query(Int::class.java)
        .single()

    /** 직전 라운드(가장 큰 `rnd_no`)의 재고 행 수(상태 상관없이). 라운드가 없으면 null. */
    fun lastRoundSize(provider: String): Int? = jdbc
        .sql(
            """
                SELECT (SELECT count(*) FROM bcm_stck_m s WHERE s.rnd_no = r.rnd_no) AS size FROM bcm_stck_rnd_m r
                WHERE r.prvd_cd = :provider ORDER BY r.rnd_no DESC LIMIT 1
            """.trimIndent(),
        ).param("provider", provider)
        .query(Int::class.java)
        .optional()
        .orElse(null)

    /** 라운드 행·`PENDING` 재고 행(순번 0부터)·stock composition을 넣고 라운드 번호를 돌려준다. */
    fun insertRound(provider: String, count: Int, composition: List<AssetKey>): Long {
        val round = jdbc
            .sql("INSERT INTO bcm_stck_rnd_m (prvd_cd, frst_reg_dttm) VALUES (:provider, now()) RETURNING rnd_no")
            .param("provider", provider)
            .query(Long::class.java)
            .single()
        jdbc
            .sql(
                """
                    INSERT INTO bcm_stck_m (prvd_cd, stck_stcd, rnd_no, rnd_seq, frst_reg_dttm, chng_dttm)
                    SELECT :provider, 'PENDING', :round, seq, now(), now() FROM generate_series(0, :count - 1) AS seq
                """.trimIndent(),
            ).param("provider", provider)
            .param("round", round)
            .param("count", count)
            .update()
        jdbc
            .sql(
                """
                    INSERT INTO bcm_stck_cmps_l (stck_no, ntwk_cd, tkn_smbl)
                    SELECT s.stck_no, k.network, k.symbol FROM bcm_stck_m s
                    CROSS JOIN (VALUES ${values(composition)}) AS k (network, symbol)
                    WHERE s.rnd_no = :round
                """.trimIndent(),
            ).params(valueParams(composition))
            .param("round", round)
            .update()
        return round
    }

    fun insertBatch(round: Long, kind: String, namePrefix: String) {
        jdbc
            .sql(
                """
                    INSERT INTO bcm_stck_bat_m (rnd_no, bat_knd_cd, nm_prfx, frst_reg_dttm)
                    VALUES (:round, :kind, :prefix, now())
                """.trimIndent(),
            ).param("round", round)
            .param("kind", kind)
            .param("prefix", namePrefix)
            .update()
    }

    fun roundStocks(round: Long): List<StockRow> = jdbc
        .sql(
            """
                SELECT stck_no AS stock_no, rnd_no AS round, rnd_seq AS seq, stck_stcd AS status FROM bcm_stck_m
                WHERE rnd_no = :round ORDER BY rnd_seq
            """.trimIndent(),
        ).param("round", round)
        .query(::stockRow)
        .list()

    /** 반영 트랜잭션에서 — 라운드 재고를 잠그고 그때 상태로. */
    fun lockRoundStocks(round: Long): List<StockRow> = jdbc
        .sql(
            """
                SELECT stck_no AS stock_no, rnd_no AS round, rnd_seq AS seq, stck_stcd AS status FROM bcm_stck_m
                WHERE rnd_no = :round ORDER BY rnd_seq FOR UPDATE
            """.trimIndent(),
        ).param("round", round)
        .query(::stockRow)
        .list()

    /** 그 라운드의 `PENDING` 재고 가운데 그 종류 키가 없는 재고 번호. */
    fun stocksWithoutKey(round: Long, keyKind: String): List<Long> = jdbc
        .sql(
            """
                SELECT s.stck_no FROM bcm_stck_m s
                WHERE s.rnd_no = :round AND s.stck_stcd = 'PENDING'
                  AND NOT EXISTS (SELECT 1 FROM bcm_acnt_rsrc_m r WHERE r.stck_no = s.stck_no AND r.rsrc_knd_cd = :kind)
                ORDER BY s.stck_no
            """.trimIndent(),
        ).param("round", round)
        .param("kind", keyKind)
        .query { rs, _ -> rs.getLong(1) }
        .list()

    /** 이 라운드 재고들의 stock composition 네트워크(넣을 때의 설정 composition). */
    fun roundNetworks(round: Long): Set<String> = jdbc
        .sql(
            """
                SELECT DISTINCT c.ntwk_cd FROM bcm_stck_cmps_l c JOIN bcm_stck_m s ON s.stck_no = c.stck_no
                WHERE s.rnd_no = :round
            """.trimIndent(),
        ).param("round", round)
        .query { rs, _ -> rs.getString(1) }
        .set()

    fun batches(round: Long): List<BatchRow> = jdbc
        .sql(
            """
                SELECT bat_id AS batch_id, rnd_no AS round, bat_knd_cd AS kind, nm_prfx AS name_prefix,
                       vndr_job_id AS job_id
                FROM bcm_stck_bat_m WHERE rnd_no = :round ORDER BY bat_id
            """.trimIndent(),
        ).param("round", round)
        .query { rs, _ ->
            BatchRow(
                rs.getLong("batch_id"),
                rs.getLong("round"),
                rs.getString("kind"),
                rs.getString("name_prefix"),
                rs.getString("job_id"),
            )
        }.list()

    fun bulkStartCall(batchId: Long): CallRow? = jdbc
        .sql(
            "SELECT call_id, req_body FROM bcm_vndr_call_l WHERE bat_id = :batchId AND call_knd_cd = 'BULK_START'",
        ).param("batchId", batchId)
        .query { rs, _ -> CallRow(rs.getLong("call_id"), rs.getBytes("req_body")) }
        .optional()
        .orElse(null)

    fun hasBulkFind(batchId: Long): Boolean = jdbc
        .sql(
            """
                SELECT EXISTS (SELECT 1 FROM bcm_vndr_call_l WHERE bat_id = :batchId AND call_knd_cd = 'BULK_FIND')
                AS found
            """.trimIndent(),
        ).param("batchId", batchId)
        .query(Boolean::class.java)
        .single()

    fun insertBulkCall(kind: String, batchId: Long, refCallId: Long?, request: ByteArray): Long = jdbc
        .sql(
            """
                INSERT INTO bcm_vndr_call_l (call_knd_cd, bat_id, ref_call_id, req_body, req_dttm)
                VALUES (:kind, :batchId, :ref, :request, now()) RETURNING call_id
            """.trimIndent(),
        ).param("kind", kind)
        .param("batchId", batchId)
        .param("ref", refCallId)
        .param("request", request)
        .query(Long::class.java)
        .single()

    /** 2단계 `CREATE` — 지갑만 만드는 호출이라 자산은 NULL(vendor-differences.md 2.10절). */
    fun insertCreateCall(stockNo: Long, network: String, request: ByteArray): Long = jdbc
        .sql(
            """
                INSERT INTO bcm_vndr_call_l (call_knd_cd, stck_no, ntwk_cd, req_body, req_dttm)
                VALUES ('CREATE', :stockNo, :network, :request, now()) RETURNING call_id
            """.trimIndent(),
        ).param("stockNo", stockNo)
        .param("network", network)
        .param("request", request)
        .query(Long::class.java)
        .single()

    /** '이미 있음' 뒤 조회 — [createCallId]는 같은 대상의 `CREATE`(account.md 5.7절). */
    fun insertFindCall(stockNo: Long, network: String, createCallId: Long, request: ByteArray): Long = jdbc
        .sql(
            """
                INSERT INTO bcm_vndr_call_l (call_knd_cd, stck_no, ntwk_cd, ref_call_id, req_body, req_dttm)
                VALUES ('EXIST_FIND', :stockNo, :network, :ref, :request, now()) RETURNING call_id
            """.trimIndent(),
        ).param("stockNo", stockNo)
        .param("network", network)
        .param("ref", createCallId)
        .param("request", request)
        .query(Long::class.java)
        .single()

    /** 그 대상의 결과 없는 `CREATE` 호출 번호 — 결과는 바로 닫으므로 많아야 하나. */
    fun openCreate(stockNo: Long, network: String): Long? = jdbc
        .sql(
            """
                SELECT call_id FROM bcm_vndr_call_l
                WHERE stck_no = :stockNo AND ntwk_cd = :network AND tkn_smbl IS NULL
                  AND call_knd_cd = 'CREATE' AND rslt_dvcd IS NULL
                ORDER BY call_id LIMIT 1
            """.trimIndent(),
        ).param("stockNo", stockNo)
        .param("network", network)
        .query(Long::class.java)
        .optional()
        .orElse(null)

    /** 그 호출의 마지막 응답 기록 — 지금 벤더는 호출 하나를 한 번만 보내 많아야 하나. */
    fun lastResponse(callId: Long): VendorResponse? = jdbc
        .sql("SELECT http_status, rsp_body FROM bcm_vndr_rsp_l WHERE call_id = :callId ORDER BY rsp_id DESC LIMIT 1")
        .param("callId", callId)
        .query { rs, _ -> VendorResponse(rs.getInt("http_status"), rs.getBytes("rsp_body") ?: ByteArray(0)) }
        .optional()
        .orElse(null)

    fun insertResponse(callId: Long, status: Int, body: ByteArray, leaseToken: String) {
        jdbc
            .sql(
                """
                    INSERT INTO bcm_vndr_rsp_l (call_id, http_status, rsp_body, lease_tkn, rcv_dttm)
                    VALUES (:callId, :status, :body, :token, now())
                """.trimIndent(),
            ).param("callId", callId)
            .param("status", status)
            .param("body", body)
            .param("token", leaseToken)
            .update()
    }

    /** `CREATE` 결과 — 한 번만(비었을 때만). */
    fun closeCall(callId: Long, result: String) {
        jdbc
            .sql(
                """
                    UPDATE bcm_vndr_call_l SET rslt_dvcd = :result, rslt_dttm = now()
                    WHERE call_id = :callId AND rslt_dvcd IS NULL
                """.trimIndent(),
            ).param("callId", callId)
            .param("result", result)
            .update()
    }

    fun setJobId(batchId: Long, jobId: String): Boolean = jdbc
        .sql("UPDATE bcm_stck_bat_m SET vndr_job_id = :jobId WHERE bat_id = :batchId AND vndr_job_id IS NULL")
        .param("batchId", batchId)
        .param("jobId", jobId)
        .update() == 1

    fun setMasterKey(batchId: Long, ref: String) {
        jdbc
            .sql(
                """
                    UPDATE bcm_stck_bat_m SET vndr_mstr_key_ref = :ref
                    WHERE bat_id = :batchId AND vndr_mstr_key_ref IS NULL
                """.trimIndent(),
            ).param("batchId", batchId)
            .param("ref", ref)
            .update()
    }

    /** 재고 행을 잠그고 그때 상태. */
    fun lockStock(stockNo: Long): String = jdbc
        .sql("SELECT stck_stcd FROM bcm_stck_m WHERE stck_no = :stockNo FOR UPDATE")
        .param("stockNo", stockNo)
        .query(String::class.java)
        .single()

    /** `PENDING`·`READY` 재고만 `DISCARDED`로(조건부). */
    fun discard(stockNo: Long): Boolean = jdbc
        .sql(
            """
                UPDATE bcm_stck_m SET stck_stcd = 'DISCARDED', chng_dttm = now()
                WHERE stck_no = :stockNo AND stck_stcd IN ('PENDING', 'READY')
            """.trimIndent(),
        ).param("stockNo", stockNo)
        .update() == 1

    fun keys(stockNo: Long): List<KeyRow> = jdbc
        .sql("SELECT rsrc_id, rsrc_knd_cd AS kind, vndr_ref FROM bcm_acnt_rsrc_m WHERE stck_no = :stockNo")
        .param("stockNo", stockNo)
        .query { rs, _ -> KeyRow(rs.getLong("rsrc_id"), rs.getString("kind"), rs.getString("vndr_ref")) }
        .list()

    fun networks(stockNo: Long): Set<String> = jdbc
        .sql("SELECT ntwk_cd FROM bcm_ntwk_rsrc_m WHERE stck_no = :stockNo")
        .param("stockNo", stockNo)
        .query { rs, _ -> rs.getString(1) }
        .set()

    /** 재고의 네트워크마다 주소(정규형). */
    fun networkAddresses(stockNo: Long): Map<String, String> = jdbc
        .sql("SELECT ntwk_cd, wllt_addr FROM bcm_ntwk_rsrc_m WHERE stck_no = :stockNo")
        .param("stockNo", stockNo)
        .query { rs, _ -> rs.getString("ntwk_cd") to rs.getString("wllt_addr") }
        .list()
        .toMap()

    /**
     * `ASSIGNED` 재고에 더한 네트워크 주소를 그 재고를 출처로 가진 계정에 넣는다(account.md 3.5절 — 계정 주소의 `stck_no`로
     * 찾음, 그냥 INSERT). 계정이 하나가 아니면 예외 — 트랜잭션을 되돌린다.
     */
    fun insertAccountAddress(stockNo: Long, network: String, address: String) {
        val inserted = jdbc
            .sql(
                """
                    INSERT INTO bcm_acnt_addr_m (acnt_id, ntwk_cd, wllt_addr, stck_no, frst_reg_dttm)
                    SELECT DISTINCT acnt_id, :network, :address, :stockNo, now() FROM bcm_acnt_addr_m
                    WHERE stck_no = :stockNo
                """.trimIndent(),
            ).param("stockNo", stockNo)
            .param("network", network)
            .param("address", address)
            .update()
        check(inserted == 1) { "재고 $stockNo 를 출처로 가진 계정이 하나가 아님: $inserted" }
    }

    fun compositionNetworks(stockNo: Long): Set<String> = jdbc
        .sql("SELECT DISTINCT ntwk_cd FROM bcm_stck_cmps_l WHERE stck_no = :stockNo")
        .param("stockNo", stockNo)
        .query { rs, _ -> rs.getString(1) }
        .set()

    fun keyRefTaken(ref: String): Boolean = jdbc
        .sql("SELECT EXISTS (SELECT 1 FROM bcm_acnt_rsrc_m WHERE vndr_ref = :ref) AS found")
        .param("ref", ref)
        .query(Boolean::class.java)
        .single()

    /** 그 네트워크 주소나 벤더 지갑 id를 이미 다른 행이 쓰는지(UNIQUE 위반을 트랜잭션을 깨지 않고 미리 본다). */
    fun walletTaken(network: String, address: String, ref: String): Boolean = jdbc
        .sql(
            """
                SELECT EXISTS (SELECT 1 FROM bcm_ntwk_rsrc_m
                    WHERE (ntwk_cd = :network AND wllt_addr = :address) OR vndr_ref = :ref) AS found
            """.trimIndent(),
        ).param("network", network)
        .param("address", address)
        .param("ref", ref)
        .query(Boolean::class.java)
        .single()

    fun insertKey(stockNo: Long, kind: String, ref: String): Long = jdbc
        .sql(
            """
                INSERT INTO bcm_acnt_rsrc_m (stck_no, rsrc_knd_cd, vndr_ref, frst_reg_dttm)
                VALUES (:stockNo, :kind, :ref, now()) RETURNING rsrc_id
            """.trimIndent(),
        ).param("stockNo", stockNo)
        .param("kind", kind)
        .param("ref", ref)
        .query(Long::class.java)
        .single()

    /** 네트워크 지갑과, 그 네트워크의 stock composition 자산 행을 함께 넣는다(벤더 호출 없음, vendor-differences.md 2.10절). */
    fun insertWallet(stockNo: Long, network: String, keyResourceId: Long, ref: String, address: String) {
        jdbc
            .sql(
                """
                    INSERT INTO bcm_ntwk_rsrc_m (stck_no, ntwk_cd, acnt_rsrc_id, vndr_ref, wllt_addr, frst_reg_dttm)
                    VALUES (:stockNo, :network, :keyId, :ref, :address, now())
                """.trimIndent(),
            ).param("stockNo", stockNo)
            .param("network", network)
            .param("keyId", keyResourceId)
            .param("ref", ref)
            .param("address", address)
            .update()
        jdbc
            .sql(
                """
                    INSERT INTO bcm_ast_rsrc_m (stck_no, ntwk_cd, tkn_smbl, frst_reg_dttm)
                    SELECT stck_no, ntwk_cd, tkn_smbl, now() FROM bcm_stck_cmps_l
                    WHERE stck_no = :stockNo AND ntwk_cd = :network
                """.trimIndent(),
            ).param("stockNo", stockNo)
            .param("network", network)
            .update()
    }

    /** 지갑이 있는 네트워크에 자산 행을 넣는다 — 있으면 그대로(account.md 5.6절). */
    fun insertAssets(stockNo: Long, network: String, symbols: List<String>) {
        symbols.forEach { symbol ->
            jdbc
                .sql(
                    """
                        INSERT INTO bcm_ast_rsrc_m (stck_no, ntwk_cd, tkn_smbl, frst_reg_dttm)
                        VALUES (:stockNo, :network, :symbol, now())
                        ON CONFLICT (stck_no, ntwk_cd, tkn_smbl) DO NOTHING
                    """.trimIndent(),
                ).param("stockNo", stockNo)
                .param("network", network)
                .param("symbol", symbol)
                .update()
        }
    }

    /**
     * 설정 composition에 있는데 `READY`·`ASSIGNED` 재고에 자산 자원이 없는 조합(account.md 3.5절) — `READY` 재고에 빠진
     * public asset 먼저, 그 안에서 재고 번호·네트워크·자산 순.
     */
    fun backfillGaps(provider: String, composition: List<AssetKey>): List<GapRow> = jdbc
        .sql(
            """
                SELECT s.stck_no AS stock_no, k.network, k.symbol,
                       s.stck_stcd = 'READY' AND EXISTS (SELECT 1 FROM bcm_pblc_ast_m p
                           WHERE p.ntwk_cd = k.network AND p.tkn_smbl = k.symbol) AS public_first
                FROM bcm_stck_m s CROSS JOIN (VALUES ${values(composition)}) AS k (network, symbol)
                WHERE s.prvd_cd = :provider AND s.stck_stcd IN ('READY', 'ASSIGNED')
                  AND NOT EXISTS (SELECT 1 FROM bcm_ast_rsrc_m a
                      WHERE a.stck_no = s.stck_no AND a.ntwk_cd = k.network AND a.tkn_smbl = k.symbol)
                ORDER BY public_first DESC, s.stck_no, k.network, k.symbol
            """.trimIndent(),
        ).params(valueParams(composition))
        .param("provider", provider)
        .query { rs, _ ->
            GapRow(
                rs.getLong("stock_no"),
                rs.getString("network"),
                rs.getString("symbol"),
                rs.getBoolean("public_first"),
            )
        }.list()

    /** stock composition을 다 만든 `PENDING` 재고를 `READY`로(조건부). 바꾼 수. */
    fun markReady(provider: String): Int = jdbc
        .sql(
            """
                UPDATE bcm_stck_m s SET stck_stcd = 'READY', chng_dttm = now(), rdy_dttm = now()
                WHERE s.prvd_cd = :provider AND s.stck_stcd = 'PENDING'
                  AND NOT EXISTS (SELECT 1 FROM bcm_stck_cmps_l c
                      WHERE c.stck_no = s.stck_no AND NOT EXISTS (SELECT 1 FROM bcm_ast_rsrc_m a
                          WHERE a.stck_no = c.stck_no AND a.ntwk_cd = c.ntwk_cd AND a.tkn_smbl = c.tkn_smbl))
            """.trimIndent(),
        ).param("provider", provider)
        .update()

    /**
     * 설정 composition 가운데 아직 public이 아닌 조합을 올린다(account.md 5.8절): `READY`·`ASSIGNED` 재고 모두에 자산 자원이
     * 있고, 그런 재고가 하나 이상일 때만. 올린 조합.
     */
    fun openPublicAssets(provider: String, composition: List<AssetKey>): List<AssetKey> = jdbc
        .sql(
            """
                INSERT INTO bcm_pblc_ast_m (ntwk_cd, tkn_smbl, open_dttm)
                SELECT k.network, k.symbol, now() FROM (
                    -- 이미 올린 조합은 재고 표를 읽지 않는다
                    SELECT v.network, v.symbol FROM (VALUES ${values(composition)}) AS v (network, symbol)
                    WHERE NOT EXISTS (SELECT 1 FROM bcm_pblc_ast_m p WHERE p.ntwk_cd = v.network AND p.tkn_smbl = v.symbol)
                ) AS k
                WHERE NOT EXISTS (SELECT 1 FROM bcm_stck_m s
                        WHERE s.prvd_cd = :provider AND s.stck_stcd IN ('READY', 'ASSIGNED')
                          AND NOT EXISTS (SELECT 1 FROM bcm_ast_rsrc_m a
                              WHERE a.stck_no = s.stck_no AND a.ntwk_cd = k.network AND a.tkn_smbl = k.symbol))
                  AND EXISTS (SELECT 1 FROM bcm_stck_m s JOIN bcm_ast_rsrc_m a ON a.stck_no = s.stck_no
                        WHERE s.prvd_cd = :provider AND s.stck_stcd IN ('READY', 'ASSIGNED')
                          AND a.ntwk_cd = k.network AND a.tkn_smbl = k.symbol)
                ON CONFLICT (ntwk_cd, tkn_smbl) DO NOTHING
                RETURNING ntwk_cd AS network, tkn_smbl AS symbol
            """.trimIndent(),
        ).params(valueParams(composition))
        .param("provider", provider)
        .query { rs, _ -> AssetKey(rs.getString("network"), rs.getString("symbol")) }
        .list()

    private fun stockRow(rs: java.sql.ResultSet, row: Int) =
        StockRow(rs.getLong("stock_no"), rs.getLong("round"), rs.getInt("seq"), rs.getString("status"))

    private fun values(keys: List<AssetKey>): String {
        require(keys.isNotEmpty()) { "조합 목록이 비었다" }
        return keys.indices.joinToString(", ") { "(CAST(:n$it AS VARCHAR), CAST(:s$it AS VARCHAR))" }
    }

    private fun valueParams(keys: List<AssetKey>): Map<String, Any> = keys
        .flatMapIndexed { i, k -> listOf("n$i" to k.network, "s$i" to k.symbol) }
        .toMap()
}
