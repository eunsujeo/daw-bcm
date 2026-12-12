package com.whatto.bcm.transfer

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.CHECK
import com.whatto.bcm.common.testing.RoleSql.DENIED
import com.whatto.bcm.common.testing.RoleSql.FK
import com.whatto.bcm.common.testing.RoleSql.UNIQUE
import com.whatto.bcm.common.testing.RoleSql.asRole
import com.whatto.bcm.common.testing.RoleSql.exec
import com.whatto.bcm.common.testing.RoleSql.sqlState
import com.whatto.bcm.common.testing.RoleSql.text
import com.whatto.bcm.common.testing.RoleSql.update
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test

/** 송금 표 일곱과 출금 주소 배정 표 DDL(sql/ddl/04_transfer.sql·02_account.sql)의 권한·제약·인덱스 — transfer.md 10절. */
class TransferDdlTest {
    private lateinit var from: LedgerTestData.Address

    @BeforeEach
    fun seed() {
        RoleSql.owner(
            "TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_trf_hlt_l, " +
                "bcm_addr_asgn_m",
        )
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false, ver_no = 1")
        from = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
    }

    @Test
    fun `api는 송금·이동을 넣고 읽기만 — 정지 확인을 문장 안에서 FOR SHARE로 읽는다`() {
        asRole("bcm_api") { c ->
            assertThat(c.update(accept("trf_api1", "ext-api1"))).isEqualTo(1)
            assertThat(c.update(accept("trf_api2", "ext-api1"))).isEqualTo(0)
            c.exec(leg("trf_api1", 0))
            assertThat(c.text("SELECT count(*) FROM bcm_trf_atmp_m")).isEqualTo("0")
            listOf(
                "UPDATE bcm_trf_m SET trf_stcd = 'SUBMITTED'",
                "UPDATE bcm_trf_m SET next_run_dttm = now()",
                "DELETE FROM bcm_trf_m",
                "UPDATE bcm_trf_leg_l SET amt = 1",
                "DELETE FROM bcm_trf_leg_l",
                "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, frst_reg_dttm) VALUES ('trf_api1', 1, '\\x00', now())",
                "SELECT * FROM bcm_trf_rsp_l",
                "SELECT * FROM bcm_trf_trns_l",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
    }

    @Test
    fun `정지 중이면 접수 문장과 제출 기록 문장이 0행`() {
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true, ver_no = 2")
        asRole("bcm_api") { c -> assertThat(c.update(accept("trf_h1", "ext-h1"))).isEqualTo(0) }

        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false, ver_no = 3")
        asRole("bcm_api") { c -> assertThat(c.update(accept("trf_h1", "ext-h1"))).isEqualTo(1) }
        RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'L1' WHERE trf_id = 'trf_h1'")
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true, ver_no = 4")
        asRole("bcm_executor") { c -> assertThat(c.update(submit("trf_h1", "L1"))).isEqualTo(0) }

        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false, ver_no = 5")
        asRole("bcm_executor") { c ->
            assertThat(c.update(submit("trf_h1", "L2"))).describedAs("남의 토큰").isEqualTo(0)
            assertThat(c.update(submit("trf_h1", "L1"))).isEqualTo(1)
            assertThat(c.update(submit("trf_h1", "L1"))).describedAs("제출 기록은 한 번").isEqualTo(0)
        }
    }

    @Test
    fun `executor는 송금 상태 칸·시도·응답·상태 기록만 — 키·접수 값·요청 본문은 못 바꾼다`() {
        asRole("bcm_api") { c ->
            c.update(accept("trf_ex1", "ext-ex1"))
            c.exec(leg("trf_ex1", 0))
        }
        asRole("bcm_executor") { c ->
            val pick = "UPDATE bcm_trf_m SET lease_tkn = 'L1', next_run_dttm = now() + interval '5 minutes' " +
                "WHERE trf_id = (SELECT trf_id FROM bcm_trf_m " +
                "WHERE trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED') AND next_run_dttm <= now() " +
                "ORDER BY next_run_dttm LIMIT 1 FOR UPDATE SKIP LOCKED)"
            assertThat(c.update(pick)).isEqualTo(1)
            assertThat(c.update(submit("trf_ex1", "L1"))).isEqualTo(1)
            c.exec(attempt("trf_ex1"))
            c.exec(response("trf_ex1"))
            c.exec(
                "UPDATE bcm_trf_atmp_m SET vndr_trf_id = 'xfr-1', vndr_stcd = 'Pending', tx_hash = '0xab' " +
                    "WHERE trf_id = 'trf_ex1' AND tx_hash IS NULL",
            )
            c.exec(
                "UPDATE bcm_trf_m SET trf_stcd = 'SUBMITTED', stts_chng_dttm = now(), hold_rsn_cd = NULL, " +
                    "held_dttm = NULL, fail_rsn_cd = NULL WHERE trf_id = 'trf_ex1' AND lease_tkn = 'L1'",
            )
            c.exec("INSERT INTO bcm_trf_trns_l (trf_id, trf_stcd, trns_dttm) VALUES ('trf_ex1', 'SUBMITTED', now())")
            listOf(
                accept("trf_ex2", "ext-ex2"),
                leg("trf_ex1", 1),
                "UPDATE bcm_trf_m SET trf_typ_cd = 'X'",
                "UPDATE bcm_trf_m SET ext_tx_id = 'X'",
                "UPDATE bcm_trf_m SET tid = 'X'",
                "UPDATE bcm_trf_m SET src_addr = 'X'",
                "UPDATE bcm_trf_m SET frst_reg_dttm = now()",
                "DELETE FROM bcm_trf_m",
                "UPDATE bcm_trf_atmp_m SET req_body = '\\x01'",
                "DELETE FROM bcm_trf_atmp_m",
                "SELECT * FROM bcm_trf_rsp_l",
                "UPDATE bcm_trf_rsp_l SET http_status = 500",
                "DELETE FROM bcm_trf_rsp_l",
                "SELECT * FROM bcm_trf_trns_l",
                "DELETE FROM bcm_trf_trns_l",
                "UPDATE bcm_trf_hlt_m SET hlt_yn = true",
                "UPDATE bcm_trf_hlt_m SET ver_no = 9",
                "SELECT * FROM bcm_trf_hlt_l",
                "SELECT * FROM bcm_addr_asgn_m",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
    }

    @Test
    fun `relay는 다음 실행 시각만 당기고 송금·이동·시도를 읽는다`() {
        asRole("bcm_api") { c -> c.update(accept("trf_rl1", "ext-rl1")) }
        asRole("bcm_relay") { c ->
            val pull = "UPDATE bcm_trf_m SET next_run_dttm = now() WHERE trf_id = 'trf_rl1' " +
                "AND trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED') AND lease_tkn IS NULL"
            assertThat(c.update(pull)).isEqualTo(1)
            assertThat(c.text("SELECT count(*) FROM bcm_trf_leg_l")).isEqualTo("0")
            assertThat(c.text("SELECT count(*) FROM bcm_trf_atmp_m")).isEqualTo("0")
            listOf(
                "UPDATE bcm_trf_m SET trf_stcd = 'SUBMITTED'",
                "UPDATE bcm_trf_m SET lease_tkn = 'x'",
                accept("trf_rl2", "ext-rl2"),
                "UPDATE bcm_trf_atmp_m SET vndr_stcd = 'x'",
                "SELECT * FROM bcm_trf_hlt_m",
                "SELECT * FROM bcm_trf_hlt_l",
                "SELECT * FROM bcm_trf_rsp_l",
                "SELECT * FROM bcm_trf_trns_l",
                leg("trf_rl1", 0),
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
        asRole("bcm_scheduler") { c ->
            listOf(
                "bcm_trf_m",
                "bcm_trf_leg_l",
                "bcm_trf_atmp_m",
                "bcm_trf_rsp_l",
                "bcm_trf_trns_l",
                "bcm_trf_hlt_m",
                "bcm_trf_hlt_l",
                "bcm_addr_asgn_m",
            ).forEach {
                assertThat(c.sqlState("SELECT * FROM $it")).describedAs(it).isEqualTo(DENIED)
            }
        }
    }

    @Test
    fun `송금 CHECK — 종결과 다음 실행, 실패 사유, 보류 짝, 제출 기록`() {
        RoleSql.owner(row("trf_ck0", "REQUESTED", next = "now()"))
        val bad = listOf(
            row("trf_ck1", "REQUESTED", next = "NULL"),
            row("trf_ck2", "FINALIZED", next = "now()", submitted = true),
            row("trf_ck3", "SUBMITTED", next = "now()", fail = "'X'", submitted = true),
            row("trf_ck4", "DROPPED", next = "NULL", submitted = true),
            row("trf_ck5", "REQUESTED", next = "now()", hold = "'UNKNOWN_OUTCOME'"),
            row("trf_ck6", "REQUESTED", next = "now()", heldAt = "now()"),
            row("trf_ck7", "FAILED", next = "NULL", hold = "'X'", heldAt = "now()", submitted = true),
            row("trf_ck8", "SUBMITTED", next = "now()"),
        )
        asRole("bcm") { c -> bad.forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(CHECK) } }

        val dropped = "'DROPPED_BY_CHAIN'"
        val good = listOf("FINALIZED", "FAILED", "DROPPED").mapIndexed { i, s ->
            row("trf_ok$i", s, next = "NULL", fail = dropped.takeIf { s == "DROPPED" } ?: "NULL", submitted = true)
        } + row("trf_ok9", "REQUESTED", next = "now()", hold = "'UNKNOWN_OUTCOME'", heldAt = "now()", submitted = true)
        asRole("bcm") { c -> good.forEach { assertThat(c.sqlState(it)).describedAs(it).isNull() } }
    }

    @Test
    fun `보내는 주소는 그 네트워크의 계정 주소, 같은 멱등 키는 하나, 이동·시도 범위`() {
        asRole("bcm") { c ->
            assertThat(c.sqlState(row("trf_fk1", "REQUESTED", next = "now()", network = "BASE_SEPOLIA")))
                .isEqualTo(FK)
            assertThat(c.sqlState(row("trf_fk2", "REQUESTED", next = "now()", address = "0xdead"))).isEqualTo(FK)
            c.exec(row("trf_u1", "REQUESTED", next = "now()"))
            assertThat(c.sqlState(row("trf_u2", "REQUESTED", next = "now()", ext = "ext-trf_u1"))).isEqualTo(UNIQUE)

            c.exec(leg("trf_u1", 9))
            assertThat(c.sqlState(leg("trf_u1", 10))).isEqualTo(CHECK)
            assertThat(c.sqlState(leg("trf_u1", -1))).isEqualTo(CHECK)
            assertThat(c.sqlState(leg("trf_u1", 0, amount = "0"))).isEqualTo(CHECK)
            assertThat(c.sqlState(leg("trf_u1", 0, receiver = "0xab cd"))).isEqualTo(CHECK)
            assertThat(c.sqlState(leg("trf_u1", 9))).isEqualTo(UNIQUE)
            assertThat(c.sqlState(leg("trf_none", 0))).isEqualTo(FK)
            c.exec(leg("trf_u1", 0, amount = "12.750"))
            assertThat(
                c.text("SELECT amt FROM bcm_trf_leg_l WHERE trf_id = 'trf_u1' AND leg_no = 0"),
            ).isEqualTo("12.750")

            assertThat(c.sqlState(attempt("trf_u1", 0))).isEqualTo(CHECK)
            assertThat(c.sqlState(response("trf_u1"))).describedAs("시도 없는 응답").isEqualTo(FK)
        }
    }

    @Test
    fun `벤더 송금 id는 시도 하나에만, txHash는 송금끼리 같아도 된다`() {
        asRole("bcm") { c ->
            listOf("trf_v1", "trf_v2", "trf_v3").forEach {
                c.exec(row(it, "REQUESTED", next = "now()"))
                c.exec(attempt(it))
            }
            c.exec("UPDATE bcm_trf_atmp_m SET tx_hash = '0xsame'")
            c.exec("UPDATE bcm_trf_atmp_m SET vndr_trf_id = 'xfr-1' WHERE trf_id = 'trf_v1'")
            assertThat(c.sqlState("UPDATE bcm_trf_atmp_m SET vndr_trf_id = 'xfr-1' WHERE trf_id = 'trf_v2'"))
                .isEqualTo(UNIQUE)
            assertThat(c.text("SELECT count(*) FROM bcm_trf_atmp_m WHERE vndr_trf_id IS NULL")).isEqualTo("2")
        }
    }

    @Test
    fun `정지 행은 하나 — api는 값·버전만, 이력은 버전 2부터`() {
        assertThat(asRole("bcm") { it.text("SELECT hlt_no || ' ' || hlt_yn || ' ' || ver_no FROM bcm_trf_hlt_m") })
            .isEqualTo("1 false 1")
        asRole("bcm_api") { c ->
            val flip = "UPDATE bcm_trf_hlt_m SET hlt_yn = true, ver_no = ver_no + 1 WHERE ver_no = 1 AND hlt_yn <> true"
            assertThat(c.update(flip)).isEqualTo(1)
            assertThat(c.update(flip)).isEqualTo(0)
            c.exec(history(2))
            assertThat(c.sqlState(history(1))).isEqualTo(CHECK)
            assertThat(c.sqlState(history(2))).isEqualTo(UNIQUE)
            listOf(
                "UPDATE bcm_trf_hlt_m SET hlt_no = 2",
                "INSERT INTO bcm_trf_hlt_m VALUES (2, false, 1)",
                "DELETE FROM bcm_trf_hlt_m",
                "UPDATE bcm_trf_hlt_l SET chng_rsn = 'x'",
                "DELETE FROM bcm_trf_hlt_l",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
            assertThat(c.sqlState("UPDATE bcm_trf_hlt_m SET ver_no = 0")).isEqualTo(CHECK)
        }
        asRole("bcm_executor") { c ->
            assertThat(c.text("SELECT hlt_yn FROM bcm_trf_hlt_m WHERE hlt_no = 1 FOR SHARE")).isEqualTo("t")
            assertThat(c.sqlState("UPDATE bcm_trf_hlt_m SET hlt_no = 2")).isEqualTo(CHECK)
        }
        asRole("bcm") { c -> assertThat(c.sqlState("INSERT INTO bcm_trf_hlt_m VALUES (2, false, 1)")).isEqualTo(CHECK) }
    }

    @Test
    fun `출금 주소 배정 — 읽은 값과 같을 때만 한 문장으로 배정, 계정 주소만`() {
        asRole("bcm_api") { c ->
            assertThat(c.update(assign("NULL"))).describedAs("이력 없음").isEqualTo(1)
            assertThat(c.update(assign("NULL"))).describedAs("그사이 배정됨").isEqualTo(0)
            val last = c.text("SELECT last_asgn_dttm FROM bcm_addr_asgn_m")!!
            assertThat(c.update(assign("'$last'"))).isEqualTo(1)
            assertThat(c.update(assign("'$last'"))).isEqualTo(0)
            assertThat(c.sqlState("INSERT INTO bcm_addr_asgn_m VALUES ('${from.network}', '0xdead', now())"))
                .isEqualTo(FK)
            listOf(
                "UPDATE bcm_addr_asgn_m SET wllt_addr = 'x'",
                "DELETE FROM bcm_addr_asgn_m",
            ).forEach { assertThat(c.sqlState(it)).describedAs(it).isEqualTo(DENIED) }
        }
        listOf("bcm_executor", "bcm_relay").forEach { role ->
            asRole(role) { c -> assertThat(c.sqlState("SELECT * FROM bcm_addr_asgn_m")).isEqualTo(DENIED) }
        }
    }

    @Test
    fun `인덱스 — 설계의 부분 인덱스 조건 그대로`() {
        val defs = asRole("bcm") { c ->
            c.createStatement().executeQuery(
                "SELECT indexname, indexdef FROM pg_indexes WHERE tablename LIKE 'bcm\\_trf\\_%' " +
                    "AND indexname NOT LIKE '%\\_pk' ORDER BY indexname",
            ).use { rs ->
                buildMap { while (rs.next()) put(rs.getString(1), rs.getString(2).substringAfter(" USING ")) }
            }
        }
        val open = "WHERE ((trf_stcd)::text <> ALL ((ARRAY['FINALIZED'::character varying, " +
            "'FAILED'::character varying, 'DROPPED'::character varying])::text[]))"

        assertThat(defs).containsExactlyInAnyOrderEntriesOf(
            mapOf(
                "bcm_trf_m_uk1" to "btree (ext_tx_id)",
                "bcm_trf_m_ix1" to "btree (tid, trf_id)",
                "bcm_trf_m_ix2" to "btree (ntwk_cd, src_addr) $open",
                "bcm_trf_m_ix3" to "btree (next_run_dttm) $open",
                "bcm_trf_atmp_m_ux1" to "btree (vndr_trf_id) WHERE (vndr_trf_id IS NOT NULL)",
                "bcm_trf_atmp_m_ix1" to "btree (tx_hash) WHERE (tx_hash IS NOT NULL)",
                "bcm_trf_rsp_l_ix1" to "btree (trf_id, atmp_no, rsp_id)",
                "bcm_trf_trns_l_ix1" to "btree (trf_id, trns_id)",
            ),
        )
    }

    /** 접수 문장의 꼴(transfer.md 10.8절) — 정지가 아닐 때만, 같은 키면 0행. */
    private fun accept(id: String, ext: String) =
        "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, next_run_dttm, " +
            "frst_reg_dttm, stts_chng_dttm) SELECT '$id', 'WITHDRAWAL', '$ext', 'tid-1', '${from.network}', " +
            "'${from.address}', 'REQUESTED', now(), now(), now() FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn " +
            "FOR SHARE ON CONFLICT (ext_tx_id) DO NOTHING"

    /** 제출 기록 문장의 꼴(transfer.md 10.8절). */
    private fun submit(id: String, token: String) =
        "UPDATE bcm_trf_m SET sbmt_dttm = now() WHERE trf_id = '$id' AND lease_tkn = '$token' " +
            "AND trf_stcd = 'REQUESTED' AND sbmt_dttm IS NULL " +
            "AND EXISTS (SELECT 1 FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE)"

    private fun row(
        id: String,
        status: String,
        next: String,
        fail: String = "NULL",
        hold: String = "NULL",
        heldAt: String = "NULL",
        submitted: Boolean = false,
        network: String = from.network,
        address: String = from.address,
        ext: String = "ext-$id",
    ) = "INSERT INTO bcm_trf_m VALUES ('$id', 'WITHDRAWAL', '$ext', 'tid-1', '$network', '$address', '$status', " +
        "$fail, $hold, $heldAt, ${if (submitted) "now()" else "NULL"}, NULL, $next, now(), now())"

    private fun leg(
        id: String,
        no: Int,
        amount: String = "1.5",
        receiver: String = "0x8ba1f109551bd432803012645ac136ddd64dba72",
    ) = "INSERT INTO bcm_trf_leg_l VALUES ('$id', $no, 'USDC', $amount, '$receiver')"

    private fun attempt(id: String, no: Int = 1) =
        "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, frst_reg_dttm) VALUES ('$id', $no, '\\x7b7d', now())"

    private fun response(id: String) =
        "INSERT INTO bcm_trf_rsp_l (trf_id, atmp_no, rsp_knd_cd, http_status, rsp_body, rcv_dttm) " +
            "VALUES ('$id', 1, 'SUBMIT', 200, '\\x7b7d', now())"

    private fun history(version: Int) = "INSERT INTO bcm_trf_hlt_l VALUES ($version, true, 'ops-01', '벤더 장애', now())"

    /** 배정 문장의 꼴(transfer.md 10절 출금 접수 ②) — [read]는 읽은 마지막 배정 시각(이력 없음이면 NULL). */
    private fun assign(read: String) = "INSERT INTO bcm_addr_asgn_m (ntwk_cd, wllt_addr, last_asgn_dttm) " +
        "VALUES ('${from.network}', '${from.address}', clock_timestamp()) " +
        "ON CONFLICT (ntwk_cd, wllt_addr) DO UPDATE SET last_asgn_dttm = clock_timestamp() " +
        "WHERE bcm_addr_asgn_m.last_asgn_dttm IS NOT DISTINCT FROM $read::timestamptz"
}
