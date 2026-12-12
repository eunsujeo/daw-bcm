package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.asRole
import com.whatto.bcm.common.testing.TestDatabase
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse

/** `POST /events/{eventId}/ack`(openapi, events.md 3절). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class EventApiTest(@Value("\${local.server.port}") private val port: Int) {
    private val http = TestHttp(port)

    @BeforeEach
    fun seed() {
        RoleSql.owner("TRUNCATE bcm_evnt_otbx_l")
        RoleSql.owner(
            "INSERT INTO bcm_evnt_otbx_l (evnt_id, bctx_id, evnt_seq, evnt_body, frst_reg_dttm, pbls_dttm) " +
                "VALUES ('$EVENT', 'trf_01k7m1a2b3fh6sn2sz5regrjtt', 1, '{}', now(), now())",
        )
    }

    @Test
    fun `처음 확인 — 200 eventId·ackedAt(UTC 밀리초), 다시 확인하면 처음 시각과 이번 요청 번호`() {
        val first = http.post("/events/$EVENT/ack", "", contentType = null, requestId = "req-ack-0001")
        val again = http.post("/events/$EVENT/ack", "{}", requestId = "req-ack-0002")

        assertThat(first.status).isEqualTo(200)
        assertThat(first.requestId).isEqualTo("req-ack-0001")
        val ackedAt = first.body["data"]["ackedAt"].asString()
        assertThat(ackedAt).matches("^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$")
        assertThat(first.body).isEqualTo(
            http.tree(
                """{"data": {"eventId": "$EVENT", "ackedAt": "$ackedAt"}, "meta": {"requestId": "req-ack-0001"}}""",
            ),
        )
        assertThat(again.status).isEqualTo(200)
        assertThat(again.body).isEqualTo(
            http.tree(
                """{"data": {"eventId": "$EVENT", "ackedAt": "$ackedAt"}, "meta": {"requestId": "req-ack-0002"}}""",
            ),
        )
        assertThat(stored()).isEqualTo("req-ack-0001")
    }

    @Test
    fun `빈 객체는 공백·charset을 붙여도 받는다`() {
        val reply = http.post("/events/$EVENT/ack", " { } ", contentType = "application/json; charset=utf-8")

        assertThat(reply.status).isEqualTo(200)
    }

    @Test
    fun `본문이 빈 객체가 아니면 400 VALIDATION_FAILED — 아무것도 남기지 않는다`() {
        val field = http.post("/events/$EVENT/ack", """{"note": "done"}""", requestId = "req-ack-0003")
        val array = http.post("/events/$EVENT/ack", "[]")

        assertThat(field.status).isEqualTo(400)
        assertThat(field.body).isEqualTo(
            http.tree(
                """{"error": {"code": "VALIDATION_FAILED", "message": "the request is invalid",
                    "details": [{"field": "note", "reason": "unknown field"}]}, "meta": {"requestId": "req-ack-0003"}}""",
            ),
        )
        assertThat(array.status).isEqualTo(400)
        assertThat(array.body["error"]["details"][0]["field"].asString()).isEqualTo("body")
        assertThat(stored()).isEqualTo("null")
    }

    @Test
    fun `본문이 있는데 Content-Type이 없거나 JSON이 아니면 415 — 아무것도 남기지 않는다`() {
        val none = http.post("/events/$EVENT/ack", "{}", contentType = null, requestId = "req-ack-0004")
        val text = http.post("/events/$EVENT/ack", "{}", contentType = "text/plain")

        assertThat(none.status).isEqualTo(415)
        assertThat(none.requestId).isEqualTo("req-ack-0004")
        assertThat(text.status).isEqualTo(415)
        assertThat(stored()).isEqualTo("null")
    }

    @Test
    fun `없는 이벤트·형식이 틀린 id는 404 EVENT_NOT_FOUND`() {
        val missing = http.post(
            "/events/evt_01k7m2a0b1fh6sn2sz5regrjtz/ack",
            "",
            contentType = null,
            requestId = "r-404",
        )
        val malformed = http.post("/events/not-an-event/ack", "", contentType = null)

        assertThat(missing.status).isEqualTo(404)
        assertThat(missing.body).isEqualTo(
            http.tree(
                """{"error": {"code": "EVENT_NOT_FOUND", "message": "event not found", "details": null},
                    "meta": {"requestId": "r-404"}}""",
            ),
        )
        assertThat(malformed.status).isEqualTo(404)
        assertThat(malformed.body["error"]["code"].asString()).isEqualTo("EVENT_NOT_FOUND")
    }

    @Test
    fun `본문 없는 POST는 Content-Type 없이도 받는다 — 요청 번호가 없으면 BCM이 만든 값`() {
        val request = HttpRequest.newBuilder(
            URI.create("http://localhost:$port/blockchain/manage-api/events/$EVENT/ack"),
        )
            .POST(HttpRequest.BodyPublishers.noBody())
            .build()

        val response = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString())

        assertThat(response.statusCode()).isEqualTo(200)
        assertThat(stored()).isEqualTo(response.headers().firstValue("X-Request-Id").orElseThrow())
    }

    @Test
    fun `본문이 없으면 Content-Type을 보지 않는다 — JSON 아닌 값·해석 안 되는 값도 200`() {
        listOf("text/plain", "abc").forEach { type ->
            val request = HttpRequest.newBuilder(
                URI.create("http://localhost:$port/blockchain/manage-api/events/$EVENT/ack"),
            )
                .header("Content-Type", type)
                .POST(HttpRequest.BodyPublishers.noBody())
                .build()

            val response = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString())

            assertThat(response.statusCode()).describedAs(type).isEqualTo(200)
        }
    }

    private fun stored(): String = asRole("bcm") { c ->
        c.createStatement().executeQuery("SELECT ack_rqst_id FROM bcm_evnt_otbx_l WHERE evnt_id = '$EVENT'").use {
            it.next()
            it.getString(1) ?: "null"
        }
    }

    companion object {
        private const val EVENT = "evt_01k7m2a0b1fh6sn2sz5regrjtt"

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
