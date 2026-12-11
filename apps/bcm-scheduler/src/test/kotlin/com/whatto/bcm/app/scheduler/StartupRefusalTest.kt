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
}
