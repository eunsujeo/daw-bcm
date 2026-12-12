package com.whatto.bcm.common.event

import org.springframework.jdbc.core.simple.JdbcClient
import java.time.Duration
import java.time.Instant
import java.time.OffsetDateTime

/** 아웃박스에서 보낼 행 하나. */
internal data class UnsentEvent(val eventId: String, val bctxId: String, val body: String)

/** 확인 기한이 지난 이벤트 — 건수와 가장 오래된 하나. */
internal data class OverdueEvents(val count: Long, val oldestEventId: String)

/** 아웃박스·발행 작업 표(events.md 5절). */
internal class OutboxStore(private val jdbc: JdbcClient) {
    /** 그 BCTX의 마지막 순번(없으면 0). */
    fun lastSeq(bctxId: String): Int = jdbc
        .sql("SELECT coalesce(max(evnt_seq), 0) FROM bcm_evnt_otbx_l WHERE bctx_id = :bctx")
        .param("bctx", bctxId)
        .query(Int::class.java)
        .single()

    fun insert(eventId: String, bctxId: String, seq: Int, body: String) {
        jdbc
            .sql(
                """
                INSERT INTO bcm_evnt_otbx_l (evnt_id, bctx_id, evnt_seq, evnt_body, frst_reg_dttm)
                VALUES (:id, :bctx, :seq, CAST(:body AS jsonb), now())
                """.trimIndent(),
            ).param("id", eventId)
            .param("bctx", bctxId)
            .param("seq", seq)
            .param("body", body)
            .update()
    }

    /** 비었거나 만료된 발행 작업 행만 [token]으로. 잡았으면 true. */
    fun acquire(token: String, leaseMillis: Long): Boolean = jdbc
        .sql(
            """
            UPDATE bcm_evnt_pbls_m SET lease_tkn = :token, lease_expr_dttm = now() + CAST(:ms AS bigint) * interval '1 millisecond'
            WHERE pbls_no = 1 AND (lease_tkn IS NULL OR lease_expr_dttm < now())
            """.trimIndent(),
        ).param("token", token)
        .param("ms", leaseMillis)
        .update() == 1

    fun release(token: String) {
        jdbc
            .sql(
                "UPDATE bcm_evnt_pbls_m SET lease_tkn = NULL, lease_expr_dttm = NULL WHERE pbls_no = 1 AND lease_tkn = :token",
            )
            .param("token", token)
            .update()
    }

    /** BCTX마다 안 보낸 가장 앞 순번 하나를 이벤트 id 순으로 [limit]개. */
    fun unsent(limit: Int): List<UnsentEvent> = jdbc
        .sql(
            """
            SELECT evnt_id, bctx_id, evnt_body FROM (
                SELECT DISTINCT ON (bctx_id) evnt_id, bctx_id, evnt_body::text AS evnt_body
                FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NULL ORDER BY bctx_id, evnt_seq
            ) first_unsent ORDER BY evnt_id LIMIT :limit
            """.trimIndent(),
        ).param("limit", limit)
        .query { rs, _ -> UnsentEvent(rs.getString("evnt_id"), rs.getString("bctx_id"), rs.getString("evnt_body")) }
        .list()

    /** 보낸 시각 — 아직 안 보낸 행이고 발행 작업 행이 내 토큰일 때만. 바꿨으면 true. */
    fun markPublished(eventId: String, token: String): Boolean = jdbc
        .sql(
            """
            UPDATE bcm_evnt_otbx_l SET pbls_dttm = now()
            WHERE evnt_id = :id AND pbls_dttm IS NULL
              AND EXISTS (SELECT 1 FROM bcm_evnt_pbls_m WHERE pbls_no = 1 AND lease_tkn = :token)
            """.trimIndent(),
        ).param("id", eventId)
        .param("token", token)
        .update() == 1

    /** 처리 확인 — 확인 시각이 없는 행만. 바꿨으면 true. */
    fun ack(eventId: String, requestId: String): Boolean = jdbc
        .sql(
            "UPDATE bcm_evnt_otbx_l SET ack_dttm = now(), ack_rqst_id = :rqst WHERE evnt_id = :id AND ack_dttm IS NULL",
        )
        .param("id", eventId)
        .param("rqst", requestId)
        .update() == 1

    /** 처음 처리 확인 시각(행이 없거나 아직 확인 전이면 null). */
    fun ackedAt(eventId: String): Instant? = jdbc
        .sql("SELECT ack_dttm FROM bcm_evnt_otbx_l WHERE evnt_id = :id")
        .param("id", eventId)
        .query { rs, _ -> rs.getObject("ack_dttm", OffsetDateTime::class.java)?.toInstant() }
        .optional()
        .orElse(null)

    /** 보낸 지 [deadline]이 지나도록 처리 확인이 없는 이벤트(없으면 null). */
    fun overdue(deadline: Duration): OverdueEvents? = jdbc
        .sql(
            """
            SELECT count(*) OVER () AS cnt, evnt_id FROM bcm_evnt_otbx_l
            WHERE pbls_dttm < now() - CAST(:ms AS bigint) * interval '1 millisecond' AND ack_dttm IS NULL
            ORDER BY pbls_dttm, evnt_id LIMIT 1
            """.trimIndent(),
        ).param("ms", deadline.toMillis())
        .query { rs, _ -> OverdueEvents(rs.getLong("cnt"), rs.getString("evnt_id")) }
        .optional()
        .orElse(null)
}
