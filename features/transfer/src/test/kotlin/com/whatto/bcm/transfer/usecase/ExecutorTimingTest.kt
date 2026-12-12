package com.whatto.bcm.transfer.usecase

import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import java.time.Duration

/** 실행기 시간 설정 기동 검사 — 벤더 호출 시간 한도는 선점 만료보다 짧아야 한다(transfer.md 3절). */
class ExecutorTimingTest {
    private val config = TransferExecutorConfiguration()
    private val s30 = Duration.ofSeconds(30)
    private val m5 = Duration.ofMinutes(5)

    @Test
    fun `호출 시간 한도가 선점 만료보다 짧으면 뜬다`() {
        assertThat(config.executorTiming(m5, s30, s30, s30, s30, m5, m5.minusMillis(1)).lease).isEqualTo(m5)
    }

    @Test
    fun `호출 시간 한도가 선점 만료 이상이면 뜨지 않는다`() {
        assertThatThrownBy { config.executorTiming(m5, s30, s30, s30, s30, m5, m5) }
            .hasMessage("bcm.vendor-call-timeout(PT5M)은 bcm.transfer-lease(PT5M)보다 짧아야 한다")
    }

    @Test
    fun `0이나 음수인 시간 설정이면 뜨지 않는다`() {
        assertThatThrownBy { config.executorTiming(m5, Duration.ZERO, s30, s30, s30, m5, s30) }
            .hasMessageStartingWith("송금 실행 시간 설정은 0보다 커야 한다")
        assertThatThrownBy { config.executorTiming(m5, s30, s30, s30, s30.negated(), m5, s30) }
            .hasMessageStartingWith("송금 실행 시간 설정은 0보다 커야 한다")
    }
}
