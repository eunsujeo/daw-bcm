package com.whatto.bcm.app.scheduler

import com.whatto.bcm.common.testing.TestDatabase
import org.springframework.test.context.DynamicPropertyRegistry

/** 채우기 시험이 표 소유자로 보는·비우는 것. */
object Db {
    /** 설정 composition — Ethereum·Base × USDC, Solana × USDC. 목표 4·라운드 최대 3·시작 25%. */
    fun fillSettings(registry: DynamicPropertyRegistry) {
        TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        mapOf(
            "bcm.composition[1].network" to "BASE_SEPOLIA",
            "bcm.composition[1].symbol" to "USDC",
            "bcm.composition[2].network" to "SOLANA_DEVNET",
            "bcm.composition[2].symbol" to "USDC",
            "bcm.fill-target-count" to "4",
            "bcm.fill-round-max" to "3",
            "bcm.fill-start-percent" to "25",
            // 시험 중에는 예약 실행이 돌지 않게
            "bcm.fill-check-interval" to "PT1H",
        ).forEach { (k, v) -> registry.add(k) { v } }
    }

    fun emptyFill() {
        owner(
            """
            TRUNCATE bcm_stck_rnd_m, bcm_stck_m, bcm_stck_cmps_l, bcm_stck_bat_m, bcm_acnt_rsrc_m, bcm_ntwk_rsrc_m,
                bcm_ast_rsrc_m, bcm_vndr_call_l, bcm_vndr_rsp_l, bcm_pblc_ast_m RESTART IDENTITY CASCADE
            """.trimIndent(),
        )
        owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = NULL, lease_expr_dttm = NULL")
    }

    fun expireLease() {
        owner("UPDATE bcm_prvd_bndg_m SET lease_expr_dttm = now() - interval '1 second'")
    }

    fun leaseToken(): String? = strings("SELECT lease_tkn FROM bcm_prvd_bndg_m").single()

    fun leaseSecondsLeft(): Long? =
        strings("SELECT round(extract(epoch FROM lease_expr_dttm - now()))::bigint::text FROM bcm_prvd_bndg_m")
            .single()
            ?.toLong()

    fun count(sql: String): Long = strings(sql).single()!!.toLong()

    fun strings(sql: String): List<String?> = TestDatabase.owner().use { c ->
        val rs = c.createStatement().executeQuery(sql)
        buildList { while (rs.next()) add(rs.getString(1)) }
    }

    fun owner(sql: String): Int = TestDatabase.owner().use { it.createStatement().executeUpdate(sql) }
}
