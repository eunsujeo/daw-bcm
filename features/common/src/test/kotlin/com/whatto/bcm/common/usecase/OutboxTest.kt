package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import com.whatto.bcm.common.testing.RoleDb
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.asRole
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper

/** 아웃박스 쓰기(events.md 1절) — 상태를 바꾸는 트랜잭션 안에서, BCTX마다 순번을 이어 간다. */
class OutboxTest {
    private val db = RoleDb("bcm_executor")
    private val outbox = Outbox(OutboxStore(db.jdbc))
    private val json = JsonMapper.builder().build()

    @BeforeEach
    fun clear() = RoleSql.owner("TRUNCATE bcm_evnt_otbx_l")

    @AfterEach
    fun close() = db.close()

    @Test
    fun `BCTX마다 순번 1부터, 다음 트랜잭션은 이어서 — 본문 앞에 eventId, 넣은 시각은 그 트랜잭션의 now()`() {
        val first = db.tx.execute {
            outbox.append("trf_a", listOf(body("BROADCAST"), body("CONFIRMED"))) +
                outbox.append("trf_b", listOf(body("BROADCAST")))
        }!!
        val next = db.tx.execute { outbox.append("trf_a", listOf(body("FINALIZED"))) }!!

        assertThat(first + next).allMatch {
            it.matches(Regex("^evt_[0-7][0-9a-hjkmnp-tv-z]{25}$"))
        }.doesNotHaveDuplicates()
        assertThat(rows("SELECT evnt_id, bctx_id, evnt_seq FROM bcm_evnt_otbx_l ORDER BY bctx_id, evnt_seq"))
            .containsExactly(
                "${first[0]} trf_a 1",
                "${first[1]} trf_a 2",
                "${next[0]} trf_a 3",
                "${first[2]} trf_b 1",
            )
        val stored = rows("SELECT evnt_body::text FROM bcm_evnt_otbx_l WHERE evnt_id = '${first[0]}'").single()
        assertThat(
            json.readTree(stored),
        ).isEqualTo(json.valueToTree<JsonNode>(mapOf("eventId" to first[0]) + body("BROADCAST")))
        assertThat(
            rows("SELECT count(DISTINCT frst_reg_dttm) FROM bcm_evnt_otbx_l WHERE bctx_id = 'trf_b' OR evnt_seq < 3"),
        )
            .containsExactly("1")
        assertThat(rows("SELECT count(*) FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NOT NULL OR ack_dttm IS NOT NULL"))
            .containsExactly("0")
    }

    @Test
    fun `되돌린 트랜잭션의 이벤트는 남지 않는다`() {
        db.tx.execute { status ->
            outbox.append("trf_r", listOf(body("BROADCAST")))
            status.setRollbackOnly()
        }

        assertThat(rows("SELECT count(*) FROM bcm_evnt_otbx_l")).containsExactly("0")
    }

    @Test
    fun `트랜잭션 밖·빈 목록·eventId를 넣은 본문은 거절`() {
        assertThatThrownBy { outbox.append("trf_o", listOf(body("BROADCAST"))) }
            .isInstanceOf(IllegalStateException::class.java)
        assertThatThrownBy { db.tx.execute { outbox.append("trf_o", emptyList()) } }
            .isInstanceOf(IllegalArgumentException::class.java)
        assertThatThrownBy { db.tx.execute { outbox.append("trf_o", listOf(mapOf("eventId" to "evt_x"))) } }
            .isInstanceOf(IllegalArgumentException::class.java)
        assertThat(rows("SELECT count(*) FROM bcm_evnt_otbx_l")).containsExactly("0")
    }

    private fun body(status: String): Map<String, Any?> = linkedMapOf(
        "kind" to "WITHDRAWAL",
        "status" to status,
        "txHash" to null,
        "legs" to listOf(mapOf("amount" to "10.5"), mapOf("amount" to "1")),
    )

    private fun rows(sql: String): List<String> = asRole("bcm") { c ->
        c.createStatement().executeQuery(sql).use { rs ->
            val n = rs.metaData.columnCount
            buildList { while (rs.next()) add((1..n).joinToString(" ") { rs.getString(it) ?: "null" }) }
        }
    }
}
