package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.binding.ProviderBinding
import com.whatto.bcm.common.binding.ProviderBindings
import com.whatto.bcm.common.catalog.AssetCatalog
import com.whatto.bcm.common.setting.BcmSettings
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatCode
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test

class StartupCheckTest {
    private val usdc = AssetKey("ETHEREUM_SEPOLIA", "USDC")
    private val settings = BcmSettings("local", "http://localhost:18080", "local-01", "testnet", listOf(usdc))

    /** DB 한 행을 흉내 낸다 — 처음 부르면 기록하고, 그 뒤는 기록된 값을 돌려준다. */
    private class OneRow(var row: ProviderBinding? = null) : ProviderBindings {
        override fun recordAndRead(binding: ProviderBinding): ProviderBinding = row ?: binding.also { row = it }
    }

    private fun check(s: BcmSettings, db: OneRow = OneRow()) = StartupCheck(s, AssetCatalog.load(), db)

    @Test
    fun `맞으면 연결 환경을 처음 기록하고 뜬다`() {
        val db = OneRow()

        assertThatCode { check(settings, db).run() }.doesNotThrowAnyException()
        assertThat(db.row).isEqualTo(ProviderBinding("local", "http://localhost:18080", "local-01", "testnet"))
    }

    @Test
    fun `로컬 벤더가 mainnet이면 연결 환경을 기록하기 전에 거절한다`() {
        val db = OneRow()

        assertThatThrownBy { check(settings.copy(networkMode = "mainnet"), db).run() }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("mainnet")
        assertThat(db.row).isNull()
    }

    @Test
    fun `연결 환경 네 값 가운데 하나라도 DB와 다르면 거절한다`() {
        val db = OneRow(ProviderBinding("local", "http://localhost:18080", "local-OLD", "testnet"))

        assertThatThrownBy { check(settings, db).run() }
            .isInstanceOf(StartupRefusedException::class.java)
            .hasMessageContaining("연결 환경")
    }

    @Test
    fun `모르는 provider·네트워크 모드와 빈 테넌트는 거절한다`() {
        assertThatThrownBy { check(settings.copy(provider = "dfns")).run() }.hasMessageContaining("provider")
        assertThatThrownBy { check(settings.copy(networkMode = "devnet")).run() }.hasMessageContaining("네트워크 모드")
        assertThatThrownBy { check(settings.copy(tenantId = " ")).run() }.hasMessageContaining("테넌트")
    }

    @Test
    fun `설정 composition이 0개·중복·카탈로그 밖이면 거절한다`() {
        val gas = AssetKey("ETHEREUM_SEPOLIA", "ETH")

        assertThatThrownBy { check(settings.copy(composition = emptyList())).run() }.hasMessageContaining("0개")
        assertThatThrownBy { check(settings.copy(composition = listOf(usdc, usdc))).run() }.hasMessageContaining("여러 번")
        assertThatThrownBy { check(settings.copy(composition = listOf(usdc, gas))).run() }
            .hasMessageContaining("카탈로그 밖")
            .hasMessageContaining("ETH")
    }
}
