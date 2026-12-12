package com.whatto.bcm.transfer.store

import org.springframework.jdbc.core.simple.JdbcClient
import java.time.Instant

/** 송금 비상 정지 행(`bcm_trf_hlt_m`, 하나뿐)과 이력(`bcm_trf_hlt_l`) — `bcm-api`만 쓴다(transfer.md 8절·10절). */
internal class HaltStore(private val jdbc: JdbcClient) {
    /** 지금 값과 최근 이력 [limit]개(버전 내림차순)를 한 문장으로 — 값과 이력이 같은 시점. */
    fun read(limit: Int): StoredHalt {
        val rows = jdbc
            .sql(
                """
                SELECT m.hlt_yn, m.ver_no, l.ver_no AS chng_ver_no, l.hlt_yn AS chng_hlt_yn, l.oprt_id, l.chng_rsn,
                       l.chng_dttm
                FROM bcm_trf_hlt_m m
                LEFT JOIN LATERAL (SELECT * FROM bcm_trf_hlt_l ORDER BY ver_no DESC LIMIT :limit) l ON true
                WHERE m.hlt_no = 1
                ORDER BY l.ver_no DESC
                """.trimIndent(),
            ).param("limit", limit)
            .query { rs, _ ->
                val change = rs.getObject("chng_ver_no")?.let {
                    StoredHaltChange(
                        rs.getLong("chng_ver_no"),
                        rs.getBoolean("chng_hlt_yn"),
                        rs.getString("oprt_id"),
                        rs.getString("chng_rsn"),
                        rs.getTimestamp("chng_dttm").toInstant(),
                    )
                }
                Triple(rs.getBoolean("hlt_yn"), rs.getLong("ver_no"), change)
            }.list()
        val (halted, version) = rows.first()
        return StoredHalt(halted, version, rows.mapNotNull { it.third })
    }

    /** 읽은 [version] 그대로이고 값이 다를 때만 바꾼다. 바뀐 버전, 0행이면 null. */
    fun change(halted: Boolean, version: Long): Long? = jdbc
        .sql(
            """
            UPDATE bcm_trf_hlt_m SET hlt_yn = :halted, ver_no = ver_no + 1
            WHERE hlt_no = 1 AND ver_no = :version AND hlt_yn <> :halted
            RETURNING ver_no
            """.trimIndent(),
        ).param("halted", halted)
        .param("version", version)
        .query(Long::class.java)
        .optional()
        .orElse(null)

    fun record(version: Long, halted: Boolean, operator: String, reason: String) {
        jdbc
            .sql(
                "INSERT INTO bcm_trf_hlt_l (ver_no, hlt_yn, oprt_id, chng_rsn, chng_dttm) " +
                    "VALUES (:version, :halted, :operator, :reason, now())",
            ).param("version", version)
            .param("halted", halted)
            .param("operator", operator)
            .param("reason", reason)
            .update()
    }
}

internal data class StoredHalt(val halted: Boolean, val version: Long, val history: List<StoredHaltChange>)

internal data class StoredHaltChange(
    val version: Long,
    val halted: Boolean,
    val operator: String,
    val reason: String,
    val changedAt: Instant,
)
