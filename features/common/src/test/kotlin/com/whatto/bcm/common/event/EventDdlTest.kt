package com.whatto.bcm.common.event

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.CHECK
import com.whatto.bcm.common.testing.RoleSql.DENIED
import com.whatto.bcm.common.testing.RoleSql.UNIQUE
import com.whatto.bcm.common.testing.RoleSql.asRole
import com.whatto.bcm.common.testing.RoleSql.exec
import com.whatto.bcm.common.testing.RoleSql.sqlState
import com.whatto.bcm.common.testing.RoleSql.text
import com.whatto.bcm.common.testing.RoleSql.update
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test

/** 아웃박스·발행 작업 DDL(sql/ddl/01_common.sql)의 권한·제약 — events.md 5.1·5.2절. */
class EventDdlTest {
    @BeforeEach
    fun clear() {
        RoleSql.owner("TRUNCATE bcm_evnt_otbx_l")
        RoleSql.owner("UPDATE bcm_evnt_pbls_m SET lease_tkn = NULL, lease_expr_dttm = NULL")
    }

    @Test
    fun `executor는 넣고 읽기만, relay는 넣고 보낸 시각만, api는 처리 확인만 쓴다 — 지우기는 모두 거절`() {
        asRole("bcm_executor") { c ->
            c.exec(insert("evt_x1", "trf_a", 1))
            assertThat(c.text("SELECT max(evnt_seq) FROM bcm_evnt_otbx_l WHERE bctx_id = 'trf_a'")).isEqualTo("1")
            listOf(
                "UPDATE bcm_evnt_otbx_l SET pbls_dttm = now()",
                "UPDATE bcm_evnt_otbx_l SET ack_dttm = now(), ack_rqst_id = 'r'",
                "UPDATE bcm_evnt_otbx_l SET evnt_body = '{}'",
                "DELETE FROM bcm_evnt_otbx_l",
                "SELECT * FROM bcm_evnt_pbls_m",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
        asRole("bcm_relay") { c ->
            c.exec(insert("evt_x2", "dep_a", 1))
            assertThat(c.update("UPDATE bcm_evnt_otbx_l SET pbls_dttm = now() WHERE pbls_dttm IS NULL")).isEqualTo(2)
            listOf(
                "UPDATE bcm_evnt_otbx_l SET ack_dttm = now(), ack_rqst_id = 'r'",
                "UPDATE bcm_evnt_otbx_l SET evnt_body = '{}'",
                "UPDATE bcm_evnt_otbx_l SET evnt_seq = 9",
                "DELETE FROM bcm_evnt_otbx_l",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
        asRole("bcm_api") { c ->
            val acked = "UPDATE bcm_evnt_otbx_l SET ack_dttm = now(), ack_rqst_id = 'req-1' " +
                "WHERE evnt_id = 'evt_x1' AND ack_dttm IS NULL"
            assertThat(c.update(acked)).isEqualTo(1)
            assertThat(c.update(acked)).isEqualTo(0)
            listOf(
                insert("evt_x3", "trf_b", 1),
                "UPDATE bcm_evnt_otbx_l SET pbls_dttm = now()",
                "UPDATE bcm_evnt_otbx_l SET evnt_body = '{}'",
                "SELECT * FROM bcm_evnt_pbls_m",
                "DELETE FROM bcm_evnt_otbx_l",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
        asRole("bcm_scheduler") { c ->
            assertThat(c.sqlState("SELECT * FROM bcm_evnt_otbx_l")).isEqualTo(DENIED)
            assertThat(c.sqlState("SELECT * FROM bcm_evnt_pbls_m")).isEqualTo(DENIED)
        }
    }

    @Test
    fun `BCTX 안 순번은 하나이고 1부터, 처리 확인 시각과 요청 번호는 함께`() {
        asRole("bcm_executor") { c ->
            c.exec(insert("evt_s1", "trf_s", 1))
            c.exec(insert("evt_s2", "trf_s", 2))
            c.exec(insert("evt_t1", "trf_t", 1))
            assertThat(c.sqlState(insert("evt_s3", "trf_s", 2))).isEqualTo(UNIQUE)
            assertThat(c.sqlState(insert("evt_s1", "trf_u", 1))).isEqualTo(UNIQUE)
            assertThat(c.sqlState(insert("evt_s0", "trf_v", 0))).isEqualTo(CHECK)
        }
        asRole("bcm_api") { c ->
            assertThat(c.sqlState("UPDATE bcm_evnt_otbx_l SET ack_dttm = now() WHERE evnt_id = 'evt_s1'"))
                .isEqualTo(CHECK)
            assertThat(c.sqlState("UPDATE bcm_evnt_otbx_l SET ack_rqst_id = 'r' WHERE evnt_id = 'evt_s1'"))
                .isEqualTo(CHECK)
        }
    }

    @Test
    fun `발행 작업 행은 DDL이 넣은 하나 — relay는 lease 칸만 바꾸고, 토큰과 만료는 함께`() {
        assertThat(rows("SELECT pbls_no, lease_tkn, lease_expr_dttm FROM bcm_evnt_pbls_m")).isEqualTo("1 null null")
        asRole("bcm_relay") { c ->
            val take = "UPDATE bcm_evnt_pbls_m SET lease_tkn = 't1', lease_expr_dttm = now() + interval '1 minute' " +
                "WHERE lease_tkn IS NULL OR lease_expr_dttm < now()"
            assertThat(c.update(take)).isEqualTo(1)
            assertThat(c.update(take)).isEqualTo(0)
            assertThat(c.sqlState("UPDATE bcm_evnt_pbls_m SET lease_expr_dttm = NULL")).isEqualTo(CHECK)
            listOf(
                "UPDATE bcm_evnt_pbls_m SET pbls_no = 2",
                "INSERT INTO bcm_evnt_pbls_m VALUES (2, NULL, NULL)",
                "DELETE FROM bcm_evnt_pbls_m",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
        RoleSql.asRole("bcm") { c ->
            assertThat(c.sqlState("INSERT INTO bcm_evnt_pbls_m VALUES (2, NULL, NULL)")).isEqualTo(CHECK)
        }
    }

    @Test
    fun `인덱스 — 설계의 부분 인덱스 조건 그대로`() {
        val defs = asRole("bcm") { c ->
            c.createStatement().executeQuery(
                "SELECT indexname, indexdef FROM pg_indexes WHERE tablename LIKE 'bcm\\_evnt\\_%' " +
                    "AND indexname NOT LIKE '%\\_pk' ORDER BY indexname",
            ).use { rs ->
                buildMap { while (rs.next()) put(rs.getString(1), rs.getString(2).substringAfter(" USING ")) }
            }
        }

        assertThat(defs).containsExactlyInAnyOrderEntriesOf(
            mapOf(
                "bcm_evnt_otbx_l_uk1" to "btree (bctx_id, evnt_seq)",
                "bcm_evnt_otbx_l_ix1" to "btree (bctx_id, evnt_seq) WHERE (pbls_dttm IS NULL)",
                "bcm_evnt_otbx_l_ix2" to "btree (pbls_dttm) WHERE ((pbls_dttm IS NOT NULL) AND (ack_dttm IS NULL))",
            ),
        )
    }

    private fun insert(id: String, bctx: String, seq: Int) =
        "INSERT INTO bcm_evnt_otbx_l (evnt_id, bctx_id, evnt_seq, evnt_body, frst_reg_dttm) " +
            "VALUES ('$id', '$bctx', $seq, '{\"eventId\":\"$id\"}', now())"

    private fun rows(sql: String) = asRole("bcm") { c ->
        c.createStatement().executeQuery(sql).use { rs ->
            rs.next()
            (1..rs.metaData.columnCount).joinToString(" ") { rs.getString(it) ?: "null" }
        }
    }
}
