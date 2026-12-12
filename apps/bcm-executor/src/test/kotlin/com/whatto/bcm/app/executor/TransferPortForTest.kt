package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.StartupRefusedException
import com.whatto.bcm.provider.transfer.local.LocalTransferPort
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import org.springframework.boot.SpringApplication
import java.time.Duration

class TransferPortForTest {
    @Test
    fun `provider로 어댑터를 고른다 — 어댑터가 없는 provider는 뜨지 않는다`() {
        val local = transferPortFor(VendorProperties("local", "http://127.0.0.1:9", Duration.ofSeconds(30)))

        assertThat(local).isInstanceOf(LocalTransferPort::class.java)
        assertThatThrownBy { transferPortFor(VendorProperties("other", "https://x", Duration.ofSeconds(30))) }
            .hasMessage("벤더 어댑터가 없는 provider: other")
    }

    @Test
    fun `DB에 기록된 연결 환경과 provider·API 환경이 다르면 뜨지 않는다`() {
        TestDatabase.recordBinding()
        val app = SpringApplication(ExecutorApplication::class.java)

        assertThatThrownBy {
            app.run(*TestDatabase.startArgs(mapOf("bcm.api-env" to "http://localhost:18081"))).close()
        }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("연결 환경이 DB에 기록된 것과 다르다")
    }

    @Test
    fun `연결 환경 행이 없으면 뜨지 않는다`() {
        TestDatabase.owner().use { it.createStatement().execute("DELETE FROM bcm_prvd_bndg_m") }
        try {
            assertThatThrownBy {
                SpringApplication(ExecutorApplication::class.java).run(*TestDatabase.startArgs(emptyMap())).close()
            }
                .isInstanceOf(StartupRefusedException::class.java)
                .hasMessageContaining("연결 환경이 DB에 없다")
        } finally {
            TestDatabase.recordBinding()
        }
    }
}
