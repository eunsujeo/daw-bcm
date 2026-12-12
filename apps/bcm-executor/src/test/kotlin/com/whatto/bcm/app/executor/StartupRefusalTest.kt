package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.StartupRefusedException
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import org.springframework.boot.SpringApplication

/** 실행기는 연결 환경을 기록하지 않고 읽어 대조만 한다(account.md 5.10절). */
class StartupRefusalTest {
    private fun start(overrides: Map<String, String> = emptyMap()) =
        SpringApplication(ExecutorApplication::class.java).run(*TestDatabase.startArgs(overrides)).close()

    private fun owner(sql: String) = TestDatabase.owner().use { it.createStatement().execute(sql) }

    @Test
    fun `API 환경이 DB에 기록된 것과 다르면 뜨지 않는다`() {
        TestDatabase.recordBinding()

        assertThatThrownBy { start(mapOf("bcm.api-env" to "http://localhost:18081")) }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("연결 환경이 DB에 기록된 것과 다르다")
    }

    @Test
    fun `provider가 DB에 기록된 것과 다르면 뜨지 않는다`() {
        TestDatabase.recordBinding()
        owner("UPDATE bcm_prvd_bndg_m SET prvd_cd = 'dfns'")
        try {
            assertThatThrownBy { start() }
                .isInstanceOf(StartupRefusedException::class.java)
                .hasMessageContaining("DB (dfns,")
        } finally {
            owner("DELETE FROM bcm_prvd_bndg_m")
            TestDatabase.recordBinding()
        }
    }

    @Test
    fun `연결 환경 행이 없으면 뜨지 않는다`() {
        owner("DELETE FROM bcm_prvd_bndg_m")
        try {
            assertThatThrownBy { start() }
                .isInstanceOf(StartupRefusedException::class.java)
                .hasMessageContaining("연결 환경이 DB에 없다")
        } finally {
            TestDatabase.recordBinding()
        }
    }
}
