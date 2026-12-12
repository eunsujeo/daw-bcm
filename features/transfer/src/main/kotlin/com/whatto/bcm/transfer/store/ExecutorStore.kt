package com.whatto.bcm.transfer.store

import org.springframework.jdbc.core.simple.JdbcClient
import java.time.Duration
import java.time.OffsetDateTime

/** 선점한 송금 — 처리 분기에 쓰는 칸과 이동들. */
internal data class ClaimedTransfer(
    val id: String,
    val type: String,
    val externalTxId: String,
    val network: String,
    val from: String,
    val status: String,
    val submitted: Boolean,
    /** 제출 기록부터 지금까지(DB 시각), 제출 기록 없으면 null. */
    val sinceSubmit: Duration?,
    val holdReason: String?,
    val legs: List<StoredLeg>,
    val attempt: VendorAttempt?,
)

/** 시도 1의 벤더 쪽 칸 — 벤더 id가 없으면 벤더에 생겼는지 모른다. */
internal class VendorAttempt(
    val vendorTransferId: String?,
    val vendorStatus: String?,
    val txHash: String?,
    val request: ByteArray,
)

/** `bcm-executor`의 송금 처리 쓰기(transfer.md 3·4절, 10절 흐름) — 바꾸는 문장은 모두 내 선점 토큰 조건. */
internal class ExecutorStore(private val jdbc: JdbcClient) {
    /**
     * 다음 실행 시각이 지난 열린 송금 중 가장 이른 하나에 [token]을 쓰고 다음 실행 시각을 [lease] 뒤로 민다.
     * 정지 중이면(정지 행을 못 읽어도) 제출 기록 없는 REQUESTED는 고르지 않는다.
     */
    fun claim(token: String, lease: Duration): ClaimedTransfer? {
        val head = jdbc
            .sql(
                """
                UPDATE bcm_trf_m t
                SET lease_tkn = :token, next_run_dttm = now() + CAST(:leaseMs AS bigint) * interval '1 millisecond'
                WHERE t.trf_id = (
                    SELECT c.trf_id FROM bcm_trf_m c
                    WHERE c.trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED') AND c.next_run_dttm <= now()
                      AND NOT (c.trf_stcd = 'REQUESTED' AND c.sbmt_dttm IS NULL
                               AND (SELECT h.hlt_yn FROM bcm_trf_hlt_m h WHERE h.hlt_no = 1) IS NOT FALSE)
                    ORDER BY c.next_run_dttm, c.trf_id
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED
                )
                RETURNING t.trf_id, t.trf_typ_cd, t.ext_tx_id, t.ntwk_cd, t.src_addr, t.trf_stcd,
                          t.sbmt_dttm IS NOT NULL AS submitted, t.hold_rsn_cd,
                          (extract(epoch FROM now() - t.sbmt_dttm) * 1000)::bigint AS since_submit_ms
                """.trimIndent(),
            ).param("token", token)
            .param("leaseMs", lease.toMillis())
            .query { rs, _ ->
                ClaimedTransfer(
                    rs.getString("trf_id"),
                    rs.getString("trf_typ_cd"),
                    rs.getString("ext_tx_id"),
                    rs.getString("ntwk_cd"),
                    rs.getString("src_addr"),
                    rs.getString("trf_stcd"),
                    rs.getBoolean("submitted"),
                    rs.getObject("since_submit_ms")?.let { Duration.ofMillis((it as Number).toLong()) },
                    rs.getString("hold_rsn_cd"),
                    emptyList(),
                    null,
                )
            }.optional()
            .orElse(null) ?: return null
        val legs = jdbc
            .sql("SELECT tkn_smbl, amt, rcv_addr FROM bcm_trf_leg_l WHERE trf_id = :id ORDER BY leg_no")
            .param("id", head.id)
            .query { rs, _ -> StoredLeg(rs.getString("tkn_smbl"), rs.getBigDecimal("amt"), rs.getString("rcv_addr")) }
            .list()
        val attempt = jdbc
            .sql(
                "SELECT vndr_trf_id, vndr_stcd, tx_hash, req_body FROM bcm_trf_atmp_m WHERE trf_id = :id AND atmp_no = 1",
            )
            .param("id", head.id)
            .query { rs, _ ->
                VendorAttempt(
                    rs.getString("vndr_trf_id"),
                    rs.getString("vndr_stcd"),
                    rs.getString("tx_hash"),
                    rs.getBytes("req_body"),
                )
            }
            .optional()
            .orElse(null)
        return head.copy(legs = legs, attempt = attempt)
    }

    /** 내 토큰일 때만 토큰을 비우고 다음 실행 시각을 [next] 뒤로(종결이면 그대로 NULL). */
    fun release(id: String, token: String, next: Duration): Int = jdbc
        .sql(
            """
            UPDATE bcm_trf_m
            SET lease_tkn = NULL,
                next_run_dttm = CASE WHEN trf_stcd IN ('FINALIZED', 'FAILED', 'DROPPED') THEN NULL
                                     ELSE now() + CAST(:nextMs AS bigint) * interval '1 millisecond' END
            WHERE trf_id = :id AND lease_tkn = :token
            """.trimIndent(),
        ).param("id", id)
        .param("token", token)
        .param("nextMs", next.toMillis())
        .update()

    /** 보내는 주소의 벤더 지갑 id — 서명 경로(재고 → 네트워크 자원). 없으면 null. */
    fun vendorWallet(network: String, address: String): String? = jdbc
        .sql(
            """
            SELECT r.vndr_ref FROM bcm_acnt_addr_m a
            JOIN bcm_ntwk_rsrc_m r ON r.stck_no = a.stck_no AND r.ntwk_cd = a.ntwk_cd
            WHERE a.ntwk_cd = :network AND a.wllt_addr = :address
            """.trimIndent(),
        ).param("network", network)
        .param("address", address)
        .query { rs, _ -> rs.getString("vndr_ref") }
        .optional()
        .orElse(null)

    /**
     * 제출 기록 — 내 토큰·REQUESTED·제출 기록 없음·보류 아님·정지 아님(정지 행을 같은 문장에서 FOR SHARE)일 때만.
     * 1이면 시도 행도 넣는다. 0이면 보내지 않는다.
     */
    fun recordSubmit(id: String, token: String, request: ByteArray): Int {
        val marked = jdbc
            .sql(
                """
                UPDATE bcm_trf_m t SET sbmt_dttm = now()
                FROM (SELECT 1 FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE) h
                WHERE t.trf_id = :id AND t.lease_tkn = :token AND t.trf_stcd = 'REQUESTED' AND t.sbmt_dttm IS NULL
                  AND t.hold_rsn_cd IS NULL
                """.trimIndent(),
            ).param("id", id)
            .param("token", token)
            .update()
        if (marked == 1) {
            jdbc
                .sql(
                    "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, frst_reg_dttm) VALUES (:id, 1, :body, now())",
                ).param("id", id)
                .param("body", request)
                .update()
        }
        return marked
    }

    /**
     * 다시 보내는 찾기를 해도 되는지 — 내 토큰이고 정지 아님. 정지 행을 `FOR SHARE`로 읽어 정지 켜기와 순서가 정해진다
     * (제출 기록과 같은 꼴 — 정지가 먼저 커밋되면 false, 이 확인이 먼저면 정지 UPDATE가 이 트랜잭션 끝을 기다림).
     */
    fun mayFind(id: String, token: String): Boolean = jdbc
        .sql(
            """
            SELECT count(*) AS n
            FROM bcm_trf_m t, (SELECT 1 FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE) h
            WHERE t.trf_id = :id AND t.lease_tkn = :token
            """.trimIndent(),
        ).param("id", id)
        .param("token", token)
        .query { rs, _ -> rs.getInt("n") }
        .single() == 1

    /** 받은 응답 원문 — 선점과 상관없이 남긴다. */
    fun logResponse(id: String, attempt: Int, kind: String, httpStatus: Int, body: ByteArray?) {
        jdbc
            .sql(
                """
                INSERT INTO bcm_trf_rsp_l (trf_id, atmp_no, rsp_knd_cd, http_status, rsp_body, rcv_dttm)
                VALUES (:id, :attempt, :kind, :status, :body, now())
                """.trimIndent(),
            ).param("id", id)
            .param("attempt", attempt)
            .param("kind", kind)
            .param("status", httpStatus)
            .param("body", body)
            .update()
    }

    /**
     * 만들어짐·찾음 — 제출 기록 있는 REQUESTED → SUBMITTED, 보류였으면 풂(조회 status는 그대로라 바뀐 시각은 두고),
     * 시도에 벤더 id·상태.
     */
    fun markCreated(id: String, token: String, vendorTransferId: String, vendorStatus: String): Int {
        val changed = jdbc
            .sql(
                """
                UPDATE bcm_trf_m SET trf_stcd = 'SUBMITTED', hold_rsn_cd = NULL, held_dttm = NULL
                WHERE trf_id = :id AND lease_tkn = :token AND trf_stcd = 'REQUESTED' AND sbmt_dttm IS NOT NULL
                """.trimIndent(),
            ).param("id", id)
            .param("token", token)
            .update()
        if (changed == 1) {
            jdbc
                .sql(
                    "UPDATE bcm_trf_atmp_m SET vndr_trf_id = :vid, vndr_stcd = :vst WHERE trf_id = :id AND atmp_no = 1",
                )
                .param("id", id)
                .param("vid", vendorTransferId)
                .param("vst", vendorStatus)
                .update()
            transition(id, "SUBMITTED", null)
        }
        return changed
    }

    /** 생성 거절로 실패 — 종결(다음 실행 없음). 바뀐 시각(= BCM이 거절을 받아 반영한 시각)을 돌려준다, 잃었으면 null. */
    fun markFailed(id: String, token: String, reason: String?): OffsetDateTime? {
        val at = jdbc
            .sql(
                """
                UPDATE bcm_trf_m
                SET trf_stcd = 'FAILED', fail_rsn_cd = :reason, stts_chng_dttm = now(), next_run_dttm = NULL
                WHERE trf_id = :id AND lease_tkn = :token AND trf_stcd = 'REQUESTED' AND hold_rsn_cd IS NULL
                RETURNING stts_chng_dttm
                """.trimIndent(),
            ).param("id", id)
            .param("token", token)
            .param("reason", reason)
            .query { rs, _ -> rs.getObject("stts_chng_dttm", OffsetDateTime::class.java) }
            .optional()
            .orElse(null) ?: return null
        transition(id, "FAILED", null)
        return at
    }

    /** 보류 — 열린 송금이고 보류가 아닐 때만(이미 보류면 사유·시각·상태 기록 그대로). 상태는 그대로. */
    fun hold(id: String, token: String, reason: String): Int {
        val status = jdbc
            .sql(
                """
                UPDATE bcm_trf_m SET hold_rsn_cd = :reason, held_dttm = now()
                WHERE trf_id = :id AND lease_tkn = :token AND trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')
                  AND hold_rsn_cd IS NULL
                RETURNING trf_stcd
                """.trimIndent(),
            ).param("id", id)
            .param("token", token)
            .param("reason", reason)
            .query { rs, _ -> rs.getString("trf_stcd") }
            .optional()
            .orElse(null) ?: return 0
        transition(id, status, reason)
        return 1
    }

    /**
     * 벤더 상태 확인 결과로 [from] → [to](조회 status가 바뀌는 전이만), 보류는 풀고 종결이면 다음 실행 없음.
     * 바뀐 시각을 돌려준다, 잃었으면(토큰·상태 다름) null.
     */
    fun advance(id: String, token: String, from: String, to: String, failureReason: String?): OffsetDateTime? {
        val at = jdbc
            .sql(
                """
                UPDATE bcm_trf_m
                SET trf_stcd = :to, fail_rsn_cd = :reason, stts_chng_dttm = now(), hold_rsn_cd = NULL, held_dttm = NULL,
                    next_run_dttm = CASE WHEN :to IN ('FINALIZED', 'FAILED', 'DROPPED') THEN NULL ELSE next_run_dttm END
                WHERE trf_id = :id AND lease_tkn = :token AND trf_stcd = :from
                RETURNING stts_chng_dttm
                """.trimIndent(),
            ).param("id", id)
            .param("token", token)
            .param("from", from)
            .param("to", to)
            .param("reason", failureReason)
            .query { rs, _ -> rs.getObject("stts_chng_dttm", OffsetDateTime::class.java) }
            .optional()
            .orElse(null) ?: return null
        transition(id, to, null)
        return at
    }

    /** 내 토큰일 때만 시도 1의 벤더 상태, 처음 본 해시(이미 있으면 그대로 — 다르면 부르는 쪽이 먼저 보류). */
    fun updateAttempt(id: String, token: String, vendorStatus: String?, txHash: String?) {
        jdbc
            .sql(
                """
                UPDATE bcm_trf_atmp_m a SET vndr_stcd = coalesce(:vst, a.vndr_stcd), tx_hash = coalesce(a.tx_hash, :hash)
                FROM bcm_trf_m t
                WHERE a.trf_id = :id AND a.atmp_no = 1 AND t.trf_id = a.trf_id AND t.lease_tkn = :token
                """.trimIndent(),
            ).param("id", id)
            .param("token", token)
            .param("vst", vendorStatus)
            .param("hash", txHash)
            .update()
    }

    private fun transition(id: String, status: String, holdReason: String?) {
        jdbc
            .sql(
                "INSERT INTO bcm_trf_trns_l (trf_id, trf_stcd, hold_rsn_cd, trns_dttm) VALUES (:id, :status, :hold, now())",
            ).param("id", id)
            .param("status", status)
            .param("hold", holdReason)
            .update()
    }
}
