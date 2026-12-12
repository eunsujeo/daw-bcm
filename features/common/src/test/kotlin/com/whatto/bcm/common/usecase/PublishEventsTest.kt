package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import com.whatto.bcm.common.port.EventSink
import com.whatto.bcm.common.testing.RoleDb
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.asRole
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import java.time.Duration

/** 이벤트 발행 한 주기(events.md 2절) — relay 역할로 실제 문장을 돌리고 Kafka 대신 가짜 [EventSink]. */
class PublishEventsTest {
    private val db = RoleDb("bcm_relay")
    private val sink = FakeSink()
    private var now = 0L

    @BeforeEach
    fun clear() {
        RoleSql.owner("TRUNCATE bcm_evnt_otbx_l")
        RoleSql.owner("UPDATE bcm_evnt_pbls_m SET lease_tkn = NULL, lease_expr_dttm = NULL")
    }

    @AfterEach
    fun close() = db.close()

    @Test
    fun `BCTX마다 앞 순번이 보낸 뒤에만 다음 순번 — 보낸 행은 보낸 시각, 끝나면 lease를 놓는다`() {
        insert("evt_01", "trf_a", 1)
        insert("evt_02", "trf_b", 1)
        insert("evt_03", "trf_a", 2)
        insert("evt_04", "trf_a", 3)

        val cycles = (1..4).map {
            publish().run()
            sink.sent.toList().also { sink.sent.clear() }
        }

        assertThat(cycles).containsExactly(
            listOf("trf_a evt_01", "trf_b evt_02"),
            listOf("trf_a evt_03"),
            listOf("trf_a evt_04"),
            emptyList(),
        )
        assertThat(rows("SELECT count(*) FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NULL")).containsExactly("0")
        assertThat(rows("SELECT lease_tkn, lease_expr_dttm FROM bcm_evnt_pbls_m")).containsExactly("null null")
    }

    @Test
    fun `값은 넣은 본문 그대로, 키는 bcTxId`() {
        insert("evt_01", "trf_a", 1)

        publish().run()

        assertThat(sink.values).containsExactly(rows("SELECT evnt_body::text FROM bcm_evnt_otbx_l").single())
    }

    @Test
    fun `한 번에 고르는 수만큼 이벤트 id 순`() {
        insert("evt_03", "trf_c", 1)
        insert("evt_01", "trf_a", 1)
        insert("evt_02", "trf_b", 1)

        publish(batch = 2).run()

        assertThat(sink.sent).containsExactly("trf_a evt_01", "trf_b evt_02")
    }

    @Test
    fun `Kafka가 받지 못하면 보낸 시각 없이 이번 주기는 끝 — 다음 주기에 그 행부터 같은 본문으로`() {
        insert("evt_01", "trf_a", 1)
        insert("evt_02", "trf_b", 1)
        sink.failNext = true

        publish().run()
        val afterFail = rows("SELECT evnt_id FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NOT NULL")
        publish().run()

        assertThat(afterFail).isEmpty()
        assertThat(sink.sent).containsExactly("trf_a evt_01", "trf_b evt_02")
        assertThat(rows("SELECT lease_tkn FROM bcm_evnt_pbls_m")).containsExactly("null")
    }

    @Test
    fun `다른 실행자가 lease를 쥐고 있으면 보내지 않는다 — 만료됐으면 넘겨받는다`() {
        insert("evt_01", "trf_a", 1)
        RoleSql.owner("UPDATE bcm_evnt_pbls_m SET lease_tkn = 'other', lease_expr_dttm = now() + interval '1 minute'")

        publish().run()
        val whileHeld = sink.sent.toList()
        RoleSql.owner("UPDATE bcm_evnt_pbls_m SET lease_expr_dttm = now() - interval '1 second'")
        publish().run()

        assertThat(whileHeld).isEmpty()
        assertThat(sink.sent).containsExactly("trf_a evt_01")
    }

    @Test
    fun `보내는 중에 lease를 잃으면 보낸 시각을 쓰지 않고 멈춘다`() {
        insert("evt_01", "trf_a", 1)
        insert("evt_02", "trf_b", 1)
        sink.onSend = {
            RoleSql.owner(
                "UPDATE bcm_evnt_pbls_m SET lease_tkn = 'other', lease_expr_dttm = now() + interval '1 minute'",
            )
        }

        publish().run()

        assertThat(sink.sent).containsExactly("trf_a evt_01")
        assertThat(rows("SELECT count(*) FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NOT NULL")).containsExactly("0")
        assertThat(
            rows("SELECT lease_tkn FROM bcm_evnt_pbls_m"),
        ).describedAs("남의 lease는 놓지 않음").containsExactly("other")
    }

    @Test
    fun `lease 안에 보내기를 끝낼 수 없으면 새로 보내지 않는다 — 보내기 한도가 lease보다 길면 만들 수 없다`() {
        insert("evt_01", "trf_a", 1)
        insert("evt_02", "trf_b", 1)
        // 첫 보내기 뒤 50초 — 10초 한도로 1분 lease 안에 끝내지 못한다
        sink.onSend = { now += Duration.ofSeconds(50).toNanos() }

        publish().run()

        assertThat(sink.sent).containsExactly("trf_a evt_01")
        assertThat(rows("SELECT evnt_id FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NOT NULL")).containsExactly("evt_01")
        assertThatThrownBy { publish(sendTimeout = Duration.ofMinutes(1)) }
            .isInstanceOf(IllegalArgumentException::class.java)
    }

    private fun publish(batch: Int = 100, sendTimeout: Duration = Duration.ofSeconds(10)) =
        PublishEvents(OutboxStore(db.jdbc), sink, batch, Duration.ofMinutes(1), sendTimeout) { now }

    private fun insert(id: String, bctx: String, seq: Int) = RoleSql.owner(
        "INSERT INTO bcm_evnt_otbx_l (evnt_id, bctx_id, evnt_seq, evnt_body, frst_reg_dttm) " +
            "VALUES ('$id', '$bctx', $seq, '{\"eventId\": \"$id\", \"status\": \"S$seq\"}', now())",
    )

    private fun rows(sql: String): List<String> = asRole("bcm") { c ->
        c.createStatement().executeQuery(sql).use { rs ->
            val n = rs.metaData.columnCount
            buildList { while (rs.next()) add((1..n).joinToString(" ") { rs.getString(it) ?: "null" }) }
        }
    }

    /** 보낸 것을 "키 eventId"로 남기는 가짜 Kafka. */
    private class FakeSink : EventSink {
        val sent = mutableListOf<String>()
        val values = mutableListOf<String>()
        var failNext = false
        var onSend: () -> Unit = {}

        override fun send(key: String, value: String) {
            if (failNext) {
                failNext = false
                throw IllegalStateException("broker down")
            }
            sent += "$key ${Regex("evt_\\w+").find(value)!!.value}"
            values += value
            onSend()
        }
    }
}
