package com.whatto.bcm.app.scheduler

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.StartupRefusedException
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import org.springframework.boot.SpringApplication

class StartupRefusalTest {
    @Test
    fun `DB에 기록된 연결 환경과 테넌트가 다르면 뜨지 않는다`() {
        TestDatabase.recordBinding()
        val app = SpringApplication(SchedulerApplication::class.java)

        assertThatThrownBy { app.run(*TestDatabase.startArgs(mapOf("bcm.tenant-id" to "local-test-OTHER"))).close() }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("연결 환경")
    }

    @Test
    fun `채우기 설정이 범위 밖이면 뜨지 않는다 — 확인 간격 0·벤더 호출 timeout 1분`() {
        TestDatabase.recordBinding()
        val app = SpringApplication(SchedulerApplication::class.java)
        val fill = mapOf(
            "bcm.fill-check-interval" to "PT30S",
            "bcm.fill-target-count" to "4",
            "bcm.fill-round-max" to "3",
            "bcm.fill-start-percent" to "25",
            "bcm.vendor-call-timeout" to "PT30S",
        )

        listOf("bcm.fill-check-interval" to "PT0S", "bcm.vendor-call-timeout" to "PT1M").forEach { (key, value) ->
            assertThatThrownBy { app.run(*TestDatabase.startArgs(fill + (key to value))).close() }
                .isInstanceOf(StartupRefusedException::class.java)
                .hasMessageContaining(value)
        }
    }
}
