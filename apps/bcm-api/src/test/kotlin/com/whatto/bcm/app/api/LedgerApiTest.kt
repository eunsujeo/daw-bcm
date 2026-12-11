package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.nio.file.Files
import java.nio.file.Path

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class LedgerApiTest(@Value("\${local.server.port}") port: Int) {
    private val http = TestHttp(port)

    @BeforeEach
    fun clear() = LedgerTestData.clear()

    @Test
    fun `풀 잔고 — 계정 용도로 풀을 정해 (풀, 네트워크, 자산)별로 더하고, 금액은 끝 0·지수 표기 없이`() {
        mapOf(
            LedgerTestData.address("ETHEREUM_SEPOLIA") to listOf("USDC" to "100.50"),
            LedgerTestData.address("ETHEREUM_SEPOLIA") to listOf("USDC" to "0.000"),
            LedgerTestData.address("ETHEREUM_SEPOLIA", "CUSTOMER_OMNIBUS") to listOf("USDC" to "25"),
            LedgerTestData.address("BASE_SEPOLIA") to listOf("KRWK" to "1000.000"),
            LedgerTestData.address("SOLANA_DEVNET") to listOf("USDC" to "30.50"),
            LedgerTestData.address("ETHEREUM_SEPOLIA", "BANK_TREASURY") to listOf("USDC" to "0.10"),
            LedgerTestData.address("ETHEREUM_SEPOLIA", "BANK_WITHDRAWAL_POOL") to listOf("USDC" to "-0.10"),
            LedgerTestData.address("BASE_SEPOLIA", "BANK_WITHDRAWAL_POOL") to
                listOf("KRWK" to "250.75", "USDC" to "-1.50"),
            LedgerTestData.address(
                "SOLANA_DEVNET",
                "BANK_TREASURY",
            ) to listOf("USDC" to "123456789012345678.000000001"),
        ).forEach { (at, balances) ->
            balances.forEach { (symbol, amount) -> LedgerTestData.balance(at, symbol, amount) }
        }

        val reply = http.get("/ledger/pool-balances", requestId = "req-pool-0001")

        assertThat(reply.status).isEqualTo(200)
        assertThat(reply.body).isEqualTo(
            http.tree(
                """{"data": [
                    {"pool": "BANK", "network": "BASE_SEPOLIA", "symbol": "KRWK", "balance": "250.75"},
                    {"pool": "BANK", "network": "BASE_SEPOLIA", "symbol": "USDC", "balance": "-1.5"},
                    {"pool": "BANK", "network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "balance": "0"},
                    {"pool": "BANK", "network": "SOLANA_DEVNET", "symbol": "USDC", "balance": "123456789012345678.000000001"},
                    {"pool": "CUSTOMER", "network": "BASE_SEPOLIA", "symbol": "KRWK", "balance": "1000"},
                    {"pool": "CUSTOMER", "network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "balance": "125.5"},
                    {"pool": "CUSTOMER", "network": "SOLANA_DEVNET", "symbol": "USDC", "balance": "30.5"}],
                    "meta": {"requestId": "req-pool-0001"}}""",
            ),
        )
        reply.body["data"].items().forEach { assertThat(it["balance"].asString()).matches(BALANCE_PATTERN) }
    }

    @Test
    fun `잔고 행이 없으면 빈 목록`() {
        val reply = http.get("/ledger/pool-balances")

        assertThat(reply.status).isEqualTo(200)
        assertThat(reply.body["data"]).isEqualTo(http.tree("[]"))
        assertThat(reply.body["meta"]["requestId"].asString()).isEqualTo(reply.requestId)
    }

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }

        /** openapi `LedgerPoolBalance.balance`의 pattern. */
        private val BALANCE_PATTERN: String = Files
            .readString(Path.of(System.getProperty("bcm.repoRoot"), "docs/api/openapi.yaml"))
            .substringAfter("    LedgerPoolBalance:\n", missingDelimiterValue = "")
            .let { Regex("""pattern: '([^']+)'""").find(it)!!.groupValues[1] }
    }
}
