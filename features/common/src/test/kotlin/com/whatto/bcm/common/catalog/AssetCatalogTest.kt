package com.whatto.bcm.common.catalog

import com.whatto.bcm.common.usecase.AssetKey
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test

class AssetCatalogTest {
    @Test
    fun `저장소 카탈로그 파일을 읽는다`() {
        val catalog = AssetCatalog.load()

        assertThat(AssetKey("SOLANA_DEVNET", "USDC") in catalog).isTrue()
        assertThat(catalog.get(AssetKey("BASE_SEPOLIA", "KRWK")).decimals).isEqualTo(18)
        assertThat(AssetKey("ETHEREUM_SEPOLIA", "ETH") in catalog).isFalse()
    }

    @Test
    fun `같은 조합이 두 번이면 거절한다`() {
        assertThatThrownBy { AssetCatalog.parse(file(usdc(), usdc())) }
            .hasMessageContaining("같은 조합이 여러 번")
    }

    @Test
    fun `EVM 토큰 주소가 소문자 정규형이 아니면 거절한다`() {
        val upper = usdc().replace(
            "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238",
            "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238",
        )

        assertThatThrownBy { AssetCatalog.parse(file(upper)) }.hasMessageContaining("토큰 주소 모양")
    }

    @Test
    fun `자릿수가 음수거나 기호 모양이 틀리면 모두 알린다`() {
        val bad = usdc().replace("\"decimals\": 6", "\"decimals\": -1").replace("\"USDC\"", "\"usdc\"")

        assertThatThrownBy { AssetCatalog.parse(file(bad)) }
            .hasMessageContaining("자릿수가 음수")
            .hasMessageContaining("자산 기호 모양")
    }

    @Test
    fun `모르는 칸이나 빈 목록은 거절한다`() {
        val extra = usdc().replace("\"decimals\"", "\"kind\": \"customer\", \"decimals\"")

        assertThatThrownBy { AssetCatalog.parse(file(extra)) }.isInstanceOf(Exception::class.java)
        assertThatThrownBy { AssetCatalog.parse(file()) }.hasMessageContaining("자산이 0개")
    }

    @Test
    fun `칸이 빠지거나 자릿수가 정수가 아니면 거절한다`() {
        assertThatThrownBy {
            AssetCatalog.parse(file(usdc().replace(", \"decimals\": 6", "")))
        }.isInstanceOf(Exception::class.java)
        assertThatThrownBy { AssetCatalog.parse(file(usdc().replace("\"decimals\": 6", "\"decimals\": \"6\""))) }
            .isInstanceOf(Exception::class.java)
        assertThatThrownBy { AssetCatalog.parse(file(usdc().replace("\"decimals\": 6", "\"decimals\": 6.9"))) }
            .isInstanceOf(Exception::class.java)
    }

    private fun usdc() =
        """{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "decimals": 6, "contract": "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238"}"""

    private fun file(vararg assets: String) = """{"assets": [${assets.joinToString(",")}]}"""
}
