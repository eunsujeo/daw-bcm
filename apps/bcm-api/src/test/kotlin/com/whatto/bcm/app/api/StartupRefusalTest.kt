package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.StartupRefusedException
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import org.springframework.boot.SpringApplication
import org.springframework.boot.WebApplicationType

class StartupRefusalTest {
    @Test
    fun `DB에 기록된 연결 환경과 테넌트가 다르면 뜨지 않는다`() {
        val s = TestDatabase.SETTINGS
        TestDatabase.owner().use { c ->
            c
                .prepareStatement(
                    """
                    INSERT INTO bcm_prvd_bndg_m (bndg_no, prvd_cd, api_env, vndr_tnnt_id, ntwk_mode_cd, frst_reg_dttm)
                    VALUES (1, ?, ?, ?, ?, now()) ON CONFLICT DO NOTHING
                    """.trimIndent(),
                ).apply {
                    setString(1, s.getValue("bcm.provider"))
                    setString(2, s.getValue("bcm.api-env"))
                    setString(3, s.getValue("bcm.tenant-id"))
                    setString(4, s.getValue("bcm.network-mode"))
                }.executeUpdate()
        }
        val db = TestDatabase.CONTAINER
        val args =
            (s + mapOf("bcm.tenant-id" to "local-test-OTHER"))
                .plus(
                    mapOf(
                        "spring.datasource.url" to db.jdbcUrl,
                        "spring.datasource.username" to db.username,
                        "spring.datasource.password" to db.password,
                    ),
                ).map { (k, v) -> "--$k=$v" }
                .toTypedArray()
        val app = SpringApplication(ApiApplication::class.java).apply { setWebApplicationType(WebApplicationType.NONE) }

        assertThatThrownBy { app.run(*args).close() }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("연결 환경")
    }
}
