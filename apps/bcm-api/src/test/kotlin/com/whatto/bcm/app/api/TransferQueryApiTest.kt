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

/** 송금 조회 `GET /transactions/external/{externalTxId}`·`GET /transactions?tid=`(transfer.md 9절). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class TransferQueryApiTest(@Value("\${local.server.port}") port: Int) {
    private val http = TestHttp(port)

    @BeforeEach
    fun clean() {
        RoleSql.owner(
            "TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_addr_asgn_m",
        )
    }

    @Test
    fun `출금 하나 — 받는 쪽 계정 칸은 null, 금액은 끝 0을 뗀 모양, 시각은 UTC 밀리초`() {
        val pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
        insert("trf_q1", "WITHDRAWAL", "wd-q1", "tid-q", pool.address)
        leg("trf_q1", 0, "1.50", DEST)
        RoleSql.owner(
            "UPDATE bcm_trf_m SET stts_chng_dttm = frst_reg_dttm + interval '1.5 seconds' WHERE trf_id = 'trf_q1'",
        )

        val reply = http.get("/transactions/external/wd-q1", "req-q1")

        assertThat(reply.status).isEqualTo(200)
        val time = time("trf_q1", "frst_reg_dttm")
        val changed = time("trf_q1", "stts_chng_dttm")
        assertThat(reply.body).isEqualTo(
            http.tree(
                """{"data": {"bcTxId": "trf_q1", "type": "WITHDRAWAL", "status": "REQUESTED", "failureReason": null,
                    "createdAt": "$time", "statusChangedAt": "$changed", "externalTxId": "wd-q1", "tid": "tid-q",
                    "network": "ETHEREUM_SEPOLIA",
                    "legs": [{"symbol": "USDC", "amount": "1.5", "from": "${pool.address}", "to": "$DEST",
                              "fromAccountId": "${pool.accountId}", "fromPool": "BANK",
                              "toAccountId": null, "toPool": null}],
                    "txHash": null, "replacedTxHashes": []},
                    "meta": {"requestId": "req-q1"}}""",
            ),
        )
        assertThat(changed).isNotEqualTo(time)
        assertThat(time).matches("^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$")
    }

    @Test
    fun `내부 이동 — 이동 차례대로 받는 계정과 풀, 거래 hash는 마지막 시도의 것`() {
        val omnibus = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        val treasury = LedgerTestData.address(purpose = "BANK_TREASURY")
        val customer = LedgerTestData.address()
        insert("trf_q2", "INTERNAL_TRANSFER", "it-q2", "tid-q", omnibus.address, status = "INCLUDED")
        leg("trf_q2", 0, "20", treasury.address)
        leg("trf_q2", 1, "0.25", customer.address)
        attempt("trf_q2", 1, "0xaaa")
        attempt("trf_q2", 2, "0xbbb")

        val reply = http.get("/transactions/external/it-q2")

        assertThat(reply.body["data"]["status"].asString()).isEqualTo("CONFIRMED")
        assertThat(reply.body["data"]["txHash"].asString()).isEqualTo("0xbbb")
        assertThat(reply.body["data"]["legs"]).isEqualTo(
            http.tree(
                """[{"symbol": "USDC", "amount": "20", "from": "${omnibus.address}", "to": "${treasury.address}",
                     "fromAccountId": "${omnibus.accountId}", "fromPool": "CUSTOMER",
                     "toAccountId": "${treasury.accountId}", "toPool": "BANK"},
                    {"symbol": "USDC", "amount": "0.25", "from": "${omnibus.address}", "to": "${customer.address}",
                     "fromAccountId": "${omnibus.accountId}", "fromPool": "CUSTOMER",
                     "toAccountId": "${customer.accountId}", "toPool": "CUSTOMER"}]""",
            ),
        )
    }

    @Test
    fun `내부 상태를 조회 status로 — 벤더 접수는 REQUESTED, 실패는 사유와 함께`() {
        val pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
        mapOf(
            "SUBMITTED" to "REQUESTED",
            "BROADCAST" to "BROADCAST",
            "FINALIZED" to "FINALIZED",
            "FAILED" to "FAILED",
            "DROPPED" to "DROPPED",
        ).entries.forEachIndexed { i, (stored, shown) ->
            val reason = when (stored) {
                "FAILED" -> "'INSUFFICIENT_FUNDS'"
                "DROPPED" -> "'DROPPED_BY_CHAIN'"
                else -> "NULL"
            }
            insert("trf_s$i", "WITHDRAWAL", "wd-s$i", "tid-s", pool.address, stored, reason)
            leg("trf_s$i", 0, "1", DEST)

            val data = http.get("/transactions/external/wd-s$i").body["data"]

            assertThat(data["status"].asString()).describedAs(stored).isEqualTo(shown)
            assertThat(data["failureReason"]).isEqualTo(
                http.tree(
                    if (reason ==
                        "NULL"
                    ) {
                        "null"
                    } else {
                        reason.replace('\'', '"')
                    },
                ),
            )
        }
    }

    @Test
    fun `없는 키는 404, 형식이 틀린 키는 400`() {
        val missing = http.get("/transactions/external/wd-none", "req-q404")
        val malformed = http.get("/transactions/external/a%20b")

        assertThat(missing.status).isEqualTo(404)
        assertThat(missing.body).isEqualTo(
            http.tree(
                """{"error": {"code": "NOT_FOUND", "message": "no such transfer", "details": {"resource": "TRANSFER"}},
                    "meta": {"requestId": "req-q404"}}""",
            ),
        )
        assertThat(malformed.status).isEqualTo(400)
        assertThat(malformed.body["error"]["details"][0]["field"].asString()).isEqualTo("externalTxId")
    }

    @Test
    fun `tid로 — 송금 id 순으로 모두, 없으면 빈 목록, tid가 없거나 둘이거나 형식이 틀리면 400`() {
        val pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
        val omnibus = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        insert("trf_t2", "INTERNAL_TRANSFER", "it-t2", "tid-t", omnibus.address)
        leg("trf_t2", 0, "3", pool.address)
        insert("trf_t1", "WITHDRAWAL", "wd-t1", "tid-t", pool.address)
        leg("trf_t1", 0, "1", DEST)
        insert("trf_t3", "WITHDRAWAL", "wd-t3", "tid-other", pool.address)
        leg("trf_t3", 0, "1", DEST)

        val listed = http.get("/transactions?tid=tid-t", "req-tid")
        val one = http.get("/transactions/external/wd-t1").body["data"]
        val empty = http.get("/transactions?tid=tid-none")

        assertThat(listed.status).isEqualTo(200)
        assertThat(listed.body["data"].items().map { it["bcTxId"].asString() }).containsExactly("trf_t1", "trf_t2")
        assertThat(listed.body["data"][0]).isEqualTo(one)
        assertThat(listed.body["meta"]["requestId"].asString()).isEqualTo("req-tid")
        assertThat(empty.body).isEqualTo(http.tree("""{"data": [], "meta": {"requestId": "${empty.requestId}"}}"""))
        mapOf(
            "/transactions" to "required",
            "/transactions?tid=a&tid=b" to "must be given once",
            "/transactions?tid=a%20b" to "must be 1 to 64 characters without ASCII whitespace or U+0000",
            "/transactions?tid=a%00b" to "must be 1 to 64 characters without ASCII whitespace or U+0000",
            "/transactions?tid=" to "must be 1 to 64 characters without ASCII whitespace or U+0000",
        ).forEach { (path, reason) ->
            val reply = http.get(path)
            assertThat(reply.status).describedAs(path).isEqualTo(400)
            assertThat(reply.body["error"]["details"]).describedAs(path)
                .isEqualTo(http.tree("""[{"field": "tid", "reason": "$reason"}]"""))
        }
    }

    private fun insert(
        id: String,
        type: String,
        key: String,
        tid: String,
        from: String,
        status: String = "REQUESTED",
        reason: String = "NULL",
    ) {
        val open = status !in listOf("FINALIZED", "FAILED", "DROPPED")
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, fail_rsn_cd, " +
                "sbmt_dttm, next_run_dttm, frst_reg_dttm, stts_chng_dttm) VALUES ('$id', '$type', '$key', '$tid', " +
                "'ETHEREUM_SEPOLIA', '$from', '$status', $reason, " +
                (if (status == "REQUESTED") "NULL" else "now()") + ", " + (if (open) "now()" else "NULL") +
                ", now(), now())",
        )
    }

    private fun leg(id: String, no: Int, amount: String, to: String) =
        RoleSql.owner("INSERT INTO bcm_trf_leg_l VALUES ('$id', $no, 'USDC', $amount, '$to')")

    private fun attempt(id: String, no: Int, hash: String) = RoleSql.owner(
        "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, tx_hash, frst_reg_dttm) " +
            "VALUES ('$id', $no, '\\x00', '$hash', now())",
    )

    private fun time(id: String, column: String): String = LedgerTestData.rows(
        "SELECT to_char($column AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.MS\"Z\"') FROM bcm_trf_m " +
            "WHERE trf_id = '$id'",
    ).single()

    companion object {
        private const val DEST = "0x8ba1f109551bd432803012645ac136ddd64dba72"

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
