package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import com.whatto.bcm.common.testing.RoleDb
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.asRole
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.extension.ExtendWith
import org.springframework.boot.test.system.CapturedOutput
import org.springframework.boot.test.system.OutputCaptureExtension
import java.time.Duration
import java.time.Instant
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** 처리 확인(events.md 3절, api 역할)과 확인 없는 이벤트 점검(4절, relay 역할). */
@ExtendWith(OutputCaptureExtension::class)
class EventAckTest {
    private val api = RoleDb("bcm_api")
    private val ack = AckEvent(OutboxStore(api.jdbc), api.tx)

    @BeforeEach
    fun clear() = RoleSql.owner("TRUNCATE bcm_evnt_otbx_l")

    @AfterEach
    fun close() = api.close()

    @Test
    fun `처음 확인은 지금 시각과 요청 번호를 남기고, 다시 확인하면 처음 값 그대로`() {
        insert("evt_a1", published = "now()")

        val first = ack.ack("evt_a1", "req-1")
        val again = ack.ack("evt_a1", "req-2")

        assertThat(first).isNotNull().isEqualTo(again)
        assertThat(rows("SELECT ack_rqst_id FROM bcm_evnt_otbx_l")).containsExactly("req-1")
    }

    @Test
    fun `아직 보내지 않은 이벤트도 확인하고, 없는 이벤트는 null`() {
        insert("evt_u1", published = "NULL")

        assertThat(ack.ack("evt_u1", "req-1")).isNotNull()
        assertThat(ack.ack("evt_none", "req-1")).isNull()
        assertThat(ack.ack("not-an-id", "req-1")).isNull()
    }

    @Test
    fun `첫 확인이 커밋 전이면 다른 확인은 기다렸다가 처음 시각을 받고 요청 번호는 하나만`() {
        insert("evt_c1", published = "now()")
        val pool = Executors.newSingleThreadExecutor()
        val first = RoleDb("bcm_api")
        val firstAt = first.tx.execute {
            val at = AckEvent(OutboxStore(first.jdbc), first.tx).ack("evt_c1", "req-1")
            val second = pool.submit<Instant?> {
                RoleDb("bcm_api").use { db -> AckEvent(OutboxStore(db.jdbc), db.tx).ack("evt_c1", "req-2") }
            }
            waitForLock()
            at to second
        }!!
        first.close()

        assertThat(firstAt.second.get(30, TimeUnit.SECONDS)).isEqualTo(firstAt.first)
        pool.shutdown()
        assertThat(rows("SELECT ack_rqst_id FROM bcm_evnt_otbx_l")).containsExactly("req-1")
    }

    // 둘째 UPDATE가 첫 트랜잭션의 행 잠금을 기다리기 시작할 때까지
    private fun waitForLock() {
        val deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(10)
        while (rows("SELECT pid FROM pg_stat_activity WHERE wait_event_type = 'Lock'").isEmpty()) {
            check(System.nanoTime() < deadline) { "둘째 확인이 잠금을 기다리지 않는다" }
            Thread.sleep(20)
        }
    }

    @Test
    fun `확인 기한이 지나도록 확인 없는 보낸 이벤트만 세어 경보 — 가장 오래된 eventId`(output: CapturedOutput) {
        insert("evt_o2", published = "now() - interval '20 minutes'")
        insert("evt_o1", published = "now() - interval '30 minutes'")
        insert("evt_acked", published = "now() - interval '30 minutes'", acked = true)
        insert("evt_recent", published = "now() - interval '1 minute'")
        insert("evt_unsent", published = "NULL")

        RoleDb("bcm_relay").use { OverdueEventCheck(OutboxStore(it.jdbc), Duration.ofMinutes(10)).run() }

        assertThat(output.out).contains("alert=EVENT_ACK_OVERDUE count=2 oldestEventId=evt_o1")
    }

    @Test
    fun `기한이 지난 것이 없으면 경보 없음`(output: CapturedOutput) {
        insert("evt_r1", published = "now() - interval '1 minute'")

        RoleDb("bcm_relay").use { OverdueEventCheck(OutboxStore(it.jdbc), Duration.ofMinutes(10)).run() }

        assertThat(output.out).doesNotContain("EVENT_ACK_OVERDUE")
    }

    private fun insert(id: String, published: String, acked: Boolean = false) = RoleSql.owner(
        "INSERT INTO bcm_evnt_otbx_l (evnt_id, bctx_id, evnt_seq, evnt_body, frst_reg_dttm, pbls_dttm, ack_dttm, " +
            "ack_rqst_id) VALUES ('$id', 'trf_$id', 1, '{}', now(), $published, " +
            (if (acked) "now(), 'req-0'" else "NULL, NULL") + ")",
    )

    private fun rows(sql: String): List<String> = asRole("bcm") { c ->
        c.createStatement().executeQuery(sql).use { rs ->
            buildList { while (rs.next()) add(rs.getString(1) ?: "null") }
        }
    }
}
