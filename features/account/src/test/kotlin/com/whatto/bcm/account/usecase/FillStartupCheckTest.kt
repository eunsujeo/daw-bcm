package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.StartupRefusedException
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.assertj.core.api.Assertions.catchThrowable
import org.junit.jupiter.api.Test
import java.time.Duration

class FillStartupCheckTest {
    private val ok = FillProperties(Duration.ofSeconds(30), 100, 50, 20, Duration.ofSeconds(30))
    private val composition = listOf(AssetKey("ETHEREUM_SEPOLIA", "USDC"), AssetKey("SOLANA_DEVNET", "USDC"))

    private fun check(
        p: FillProperties,
        keys: List<AssetKey> = composition,
        bulkJobs: (Set<String>) -> List<BulkJob> = { emptyList() },
    ) = FillStartupCheck(p, keys, 1000, bulkJobs).run()

    @Test
    fun `범위 안의 설정은 뜬다 — 경계 값 포함`() {
        listOf(
            ok,
            ok.copy(fillTargetCount = 1, fillRoundMax = 1, fillStartPercent = 10),
            ok.copy(fillRoundMax = 1000, fillStartPercent = 30, vendorCallTimeout = Duration.ofSeconds(59)),
        ).forEach(::check)
    }

    @Test
    fun `확인 간격·목표 수·라운드 최대 수·시작 비율·벤더 호출 timeout이 범위 밖이면 기동 거절`() {
        val refused = mapOf(
            ok.copy(fillCheckInterval = Duration.ZERO) to "확인 간격",
            ok.copy(fillCheckInterval = Duration.ofSeconds(-1)) to "확인 간격",
            ok.copy(fillTargetCount = 0) to "목표 수",
            ok.copy(fillRoundMax = 0) to "라운드 최대 수",
            ok.copy(fillRoundMax = 1001) to "라운드 최대 수",
            ok.copy(fillStartPercent = 9) to "시작 비율",
            ok.copy(fillStartPercent = 31) to "시작 비율",
            ok.copy(vendorCallTimeout = Duration.ZERO) to "timeout",
            ok.copy(vendorCallTimeout = Duration.ofMinutes(1)) to "timeout",
        ).map { (p, word) -> catchThrowable { check(p) } to word }

        refused.forEach { (e, word) ->
            assertThat(e).isInstanceOf(StartupRefusedException::class.java).hasMessageContaining(word)
        }
    }

    @Test
    fun `주소 형식을 모르는 네트워크가 설정 composition에 있으면 기동 거절`() {
        assertThatThrownBy { check(ok, composition + AssetKey("TRON_NILE", "USDT")) }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("TRON_NILE")
    }

    @Test
    fun `벤더 어댑터가 모르는 네트워크가 설정 composition에 있으면 기동 거절`() {
        val adapter: (Set<String>) -> List<BulkJob> = { throw IllegalArgumentException("대응이 없는 네트워크: BASE_SEPOLIA") }

        assertThatThrownBy { check(ok, bulkJobs = adapter) }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("BASE_SEPOLIA")
    }
}
