package com.whatto.bcm.common.lease

import org.springframework.jdbc.core.simple.JdbcClient

/** 채우기 lease 칼럼(`bcm_prvd_bndg_m`, account.md 5.10절). 잡기 말고는 토큰만 보고 만료 시각은 보지 않는다. */
internal interface FillLeaseStore {
    /** 비었거나 만료된 lease만 [token]으로(만료 = now() + 5분). 잡았으면 true. */
    fun acquire(token: String): Boolean

    /** 아직 내 lease면 그 행을 잠그고 true — 트랜잭션 안에서 첫 문장으로 부른다. 커밋까지 takeover가 기다린다. */
    fun lockMine(token: String): Boolean

    fun release(token: String): Boolean

    /** 한도 초과(429) 대기 — 놓지 않고 만료 = now() + [seconds]초. */
    fun holdFor(token: String, seconds: Long): Boolean
}

internal class DbFillLeaseStore(private val jdbc: JdbcClient) : FillLeaseStore {
    override fun acquire(token: String): Boolean = jdbc
        .sql(
            """
                UPDATE bcm_prvd_bndg_m SET lease_tkn = :token, lease_expr_dttm = now() + interval '5 minutes'
                WHERE bndg_no = 1 AND (lease_tkn IS NULL OR lease_expr_dttm < now())
            """.trimIndent(),
        ).param("token", token)
        .update() == 1

    override fun lockMine(token: String): Boolean = jdbc
        .sql("SELECT bndg_no FROM bcm_prvd_bndg_m WHERE bndg_no = 1 AND lease_tkn = :token FOR UPDATE")
        .param("token", token)
        .query(Short::class.java)
        .optional()
        .isPresent

    override fun release(token: String): Boolean = jdbc
        .sql(
            "UPDATE bcm_prvd_bndg_m SET lease_tkn = NULL, lease_expr_dttm = NULL WHERE bndg_no = 1 AND lease_tkn = :token",
        )
        .param("token", token)
        .update() == 1

    override fun holdFor(token: String, seconds: Long): Boolean = jdbc
        .sql(
            "UPDATE bcm_prvd_bndg_m SET lease_expr_dttm = now() + make_interval(secs => :seconds) " +
                "WHERE bndg_no = 1 AND lease_tkn = :token",
        ).param("token", token)
        .param("seconds", seconds)
        .update() == 1
}
