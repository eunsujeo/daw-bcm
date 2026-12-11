package com.whatto.bcm.app.api

import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import javax.sql.DataSource

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class, ApiApplicationTest.Failing::class)
class ApiApplicationTest(@Autowired private val dataSource: DataSource) {
    @Value("\${local.server.port}")
    private var port: Int = 0

    private val http = HttpClient.newHttpClient()
    private val json = JsonMapper.builder().build()

    @Test
    fun `뜨면 연결 환경을 기록한다`() {
        TestDatabase.owner().use { c ->
            val rs = c.createStatement().executeQuery(
                "SELECT prvd_cd, vndr_tnnt_id, ntwk_mode_cd, lease_tkn FROM bcm_prvd_bndg_m",
            )
            assertThat(rs.next()).isTrue()
            assertThat(rs.getString("prvd_cd")).isEqualTo("local")
            assertThat(rs.getString("vndr_tnnt_id")).isEqualTo("local-test-01")
            assertThat(rs.getString("ntwk_mode_cd")).isEqualTo("testnet")
            assertThat(rs.getString("lease_tkn")).isNull()
            assertThat(rs.next()).isFalse()
        }
    }

    @Test
    fun `앱 연결은 앱 역할·UTC로 붙는다`() {
        dataSource.connection.use { c ->
            val rs = c.createStatement().executeQuery("SELECT current_user AS who, current_setting('TimeZone') AS tz")
            rs.next()
            assertThat(rs.getString("who")).isEqualTo("bcm_api")
            assertThat(rs.getString("tz")).isEqualTo("UTC")
        }
    }

    @Test
    fun `예상하지 못한 오류는 500 INTERNAL이고 details는 null로 늘 싣는다`() {
        val (status, body, requestId) = get("/test-failing", "req-20261211-0002")

        assertThat(status).isEqualTo(500)
        assertThat(requestId).isEqualTo("req-20261211-0002")
        assertThat(body.toString()).isEqualTo(
            json
                .readTree(
                    """{"error": {"code": "INTERNAL", "message": "internal error", "details": null}, "meta": {"requestId": "req-20261211-0002"}}""",
                ).toString(),
        )
    }

    @Test
    fun `자산 목록은 public asset 가운데 설정 composition 안의 조합에 카탈로그 자릿수·토큰 주소를 붙인다`() {
        // 설정 composition은 Ethereum USDC·Solana USDC — Base KRWK는 올라 있어도 composition 밖이라 빠진다
        TestDatabase.owner().use { c ->
            c.createStatement().execute(
                """
                INSERT INTO bcm_pblc_ast_m (ntwk_cd, tkn_smbl, open_dttm) VALUES
                ('SOLANA_DEVNET', 'USDC', now()), ('ETHEREUM_SEPOLIA', 'USDC', now()), ('BASE_SEPOLIA', 'KRWK', now())
                ON CONFLICT DO NOTHING
                """.trimIndent(),
            )
        }

        val (status, body, requestId) = get("/assets", "req-20261211-0001")

        assertThat(status).isEqualTo(200)
        assertThat(requestId).isEqualTo("req-20261211-0001")
        assertThat(body["meta"]["requestId"].asString()).isEqualTo("req-20261211-0001")
        assertThat(body["data"].toString()).isEqualTo(
            json
                .readTree(
                    """
                    [
                      {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "decimals": 6, "contract": "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238"},
                      {"network": "SOLANA_DEVNET", "symbol": "USDC", "decimals": 6, "contract": "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"}
                    ]
                    """.trimIndent(),
                ).toString(),
        )
    }

    @Test
    fun `X-Request-Id 형식이 틀리면 새 UUID로 400 VALIDATION_FAILED`() {
        val (status, body, requestId) = get("/assets", "bad id!")

        assertThat(status).isEqualTo(400)
        assertThat(requestId).matches("[0-9a-f-]{36}")
        assertThat(body["meta"]["requestId"].asString()).isEqualTo(requestId)
        assertThat(body["error"]["code"].asString()).isEqualTo("VALIDATION_FAILED")
        assertThat(body["error"]["details"][0]["field"].asString()).isEqualTo("X-Request-Id")
    }

    @Test
    fun `X-Request-Id가 없으면 UUID를 만들고 없는 경로에도 헤더를 싣는다`() {
        val (status, _, requestId) = get("/no-such-path", null)

        assertThat(status).isEqualTo(404)
        assertThat(requestId).matches("[0-9a-f-]{36}")
    }

    private fun get(path: String, requestId: String?): Triple<Int, JsonNode, String?> {
        val request =
            HttpRequest
                .newBuilder(URI.create("http://localhost:$port/blockchain/manage-api$path"))
                .apply { requestId?.let { header("X-Request-Id", it) } }
                .GET()
                .build()
        val response = http.send(request, HttpResponse.BodyHandlers.ofString())
        val body = if (response.body().isBlank()) json.nullNode() else json.readTree(response.body())
        return Triple(response.statusCode(), body, response.headers().firstValue("X-Request-Id").orElse(null))
    }

    /** 500 모양을 보려고 늘 예외를 던지는 시험 전용 경로. */
    @RestController
    class Failing {
        @GetMapping("/test-failing")
        fun fail(): String = error("시험용 예외")
    }

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
