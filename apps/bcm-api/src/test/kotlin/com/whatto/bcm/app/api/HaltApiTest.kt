package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.RoleSql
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

/** `GET·POST /admin/transfer-halt`(openapi, transfer.md 8절). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class HaltApiTest(@Value("\${local.server.port}") private val port: Int) {
    private val http = TestHttp(port)

    @BeforeEach
    fun reset() {
        RoleSql.owner("TRUNCATE bcm_trf_hlt_l")
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false, ver_no = 1")
    }

    @Test
    fun `처음 상태 — 정지 아님, 버전 1, 마지막 변경 null, 이력 없음`() {
        val reply = http.get(PATH, requestId = "req-halt-0001")

        assertThat(reply.status).isEqualTo(200)
        assertThat(reply.body).isEqualTo(
            http.tree(
                """{"data": {"halted": false, "version": 1, "lastChange": null, "history": []},
                    "meta": {"requestId": "req-halt-0001"}}""",
            ),
        )
    }

    @Test
    fun `켜고 끄기 — 버전이 1씩 늘고 이력은 최근부터, 마지막 변경은 이력 첫 줄`() {
        val on = change(true, 1, reason = "벤더 장애 공지 — 송금 중지")
        val off = change(false, 2, operator = "ops-02", reason = "벤더 점검 끝 — 송금 다시")
        val read = http.get(PATH)

        assertThat(on.status).isEqualTo(200)
        assertThat(on.body["data"]["halted"].asBoolean()).isTrue()
        assertThat(on.body["data"]["version"].asLong()).isEqualTo(2)
        assertThat(off.status).isEqualTo(200)
        val data = read.body["data"]
        assertThat(data).isEqualTo(off.body["data"])
        val at = data["history"].items().map { it["changedAt"].asString() }
        assertThat(at).allMatch { it.matches(Regex("^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$")) }
        val latest = """{"version": 3, "halted": false, "operator": "ops-02", "reason": "벤더 점검 끝 — 송금 다시",
            "changedAt": "${at[0]}"}"""
        assertThat(data).isEqualTo(
            http.tree(
                """{"halted": false, "version": 3, "lastChange": $latest, "history": [$latest,
                    {"version": 2, "halted": true, "operator": "ops-01", "reason": "벤더 장애 공지 — 송금 중지",
                     "changedAt": "${at[1]}"}]}""",
            ),
        )
    }

    @Test
    fun `이미 그 값이면 바꾸지 않고 지금 상태 200 — 이력 그대로`() {
        change(true, 1)

        val same = change(true, 2, operator = "ops-09", reason = "다시 정지")

        assertThat(same.status).isEqualTo(200)
        assertThat(same.body["data"]).isEqualTo(http.get(PATH).body["data"])
        assertThat(same.body["data"]["version"].asLong()).isEqualTo(2)
        assertThat(LedgerTestData.rows("SELECT oprt_id FROM bcm_trf_hlt_l")).containsExactly("ops-01")
    }

    @Test
    fun `읽은 버전이 지금과 다르면 409 CONFLICT HALT_VERSION_CHANGED — 값이 같아도, 바꾸지 않는다`() {
        change(true, 1)

        val other = change(false, 1, requestId = "req-halt-0002")
        val alreadySame = change(true, 1)

        assertThat(other.status).isEqualTo(409)
        assertThat(other.body).isEqualTo(
            http.tree(
                """{"error": {"code": "CONFLICT", "message": "the halt version has changed — read it again",
                    "details": {"reason": "HALT_VERSION_CHANGED"}}, "meta": {"requestId": "req-halt-0002"}}""",
            ),
        )
        assertThat(alreadySame.status).isEqualTo(409)
        assertThat(LedgerTestData.rows("SELECT hlt_yn || ' ' || ver_no FROM bcm_trf_hlt_m")).containsExactly("true 2")
        assertThat(LedgerTestData.rows("SELECT ver_no FROM bcm_trf_hlt_l")).containsExactly("2")
    }

    @Test
    fun `이력은 최근 20개`() {
        (1L..21L).forEach { change(it % 2 == 1L, it) }

        val history = http.get(PATH).body["data"]["history"].items().map { it["version"].asLong() }

        assertThat(history).isEqualTo((22L downTo 3L).toList())
    }

    @Test
    fun `본문 형식이 틀리면 400 VALIDATION_FAILED — 바꾸지 않는다`() {
        val cases = mapOf(
            body(operator = "ops 01") to "operator",
            body(operator = "") to "operator",
            body(operator = "o".repeat(65)) to "operator",
            body(operator = "o\\u0000") to "operator",
            body(reason = "") to "reason",
            body(reason = "가".repeat(501)) to "reason",
            body(reason = "벤더\\u0000장애") to "reason",
            body(version = "0") to "version",
            body(version = "1.0") to "version",
            body(version = "\"1\"") to "version",
            body(version = "9223372036854775808") to "version",
            body(halted = "\"true\"") to "halted",
            body(halted = "null") to "halted",
            """{"halted": true, "operator": "ops-01", "reason": "r"}""" to "version",
            body().replace("}", ", \"note\": 1}") to "note",
            "[]" to "body",
        )

        cases.forEach { (text, field) ->
            val reply = http.post(PATH, text)
            assertThat(reply.status).describedAs(text).isEqualTo(400)
            assertThat(reply.body["error"]["code"].asString()).isEqualTo("VALIDATION_FAILED")
            assertThat(reply.body["error"]["details"][0]["field"].asString()).describedAs(text).isEqualTo(field)
        }
        assertThat(http.post(PATH, body(operator = "o".repeat(64), reason = "가".repeat(500))).status).isEqualTo(200)
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_hlt_l")).containsExactly("1")
    }

    @Test
    fun `JSON이 아니면 415`() {
        assertThat(http.post(PATH, body(), contentType = "text/plain").status).isEqualTo(415)
        assertThat(LedgerTestData.rows("SELECT ver_no FROM bcm_trf_hlt_m")).containsExactly("1")
    }

    private fun change(
        halted: Boolean,
        version: Long,
        operator: String = "ops-01",
        reason: String = "벤더 장애",
        requestId: String? = null,
    ) = http.post(PATH, body(halted.toString(), operator, reason, version.toString()), requestId = requestId)

    private fun body(
        halted: String = "true",
        operator: String = "ops-01",
        reason: String = "벤더 장애",
        version: String = "1",
    ) = """{"halted": $halted, "operator": "$operator", "reason": "$reason", "version": $version}"""

    companion object {
        private const val PATH = "/admin/transfer-halt"

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
