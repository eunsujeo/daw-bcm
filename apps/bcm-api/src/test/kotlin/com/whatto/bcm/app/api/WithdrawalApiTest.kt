package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.extension.ExtendWith
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.system.CapturedOutput
import org.springframework.boot.test.system.OutputCaptureExtension
import org.springframework.context.annotation.Import
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.util.UUID
import java.util.concurrent.CyclicBarrier
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** 출금 접수 `POST /transactions/withdrawals`(transfer.md 1절). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
@ExtendWith(OutputCaptureExtension::class)
class WithdrawalApiTest(@Value("\${local.server.port}") port: Int) {
    private val http = TestHttp(port)

    // 시험 DB를 함께 쓰므로 다른 시험이 만든 출금용 계정은 매핑을 빼 후보에서 없앤다
    @BeforeEach
    fun clean() {
        RoleSql.owner(
            "TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_addr_asgn_m",
        )
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false")
        RoleSql.owner(
            "UPDATE bcm_acnt_ast_m SET map_stcd = 'UNMAPPED' WHERE acnt_id IN " +
                "(SELECT acnt_id FROM bcm_acnt_m WHERE acnt_pps_cd = 'BANK_WITHDRAWAL_POOL')",
        )
        RoleSql.owner(
            """
            INSERT INTO bcm_pblc_ast_m (ntwk_cd, tkn_smbl, open_dttm) VALUES
            ('ETHEREUM_SEPOLIA', 'USDC', now()), ('SOLANA_DEVNET', 'USDC', now())
            ON CONFLICT DO NOTHING
            """.trimIndent(),
        )
    }

    @Test
    fun `새 키는 202 — 송금·이동·배정을 남기고, 같은 키·같은 내용은 같은 bcTxId, 다른 내용은 409`() {
        val pool = pool(balance = "100")

        val first = withdraw(body(amount = "1.50", to = DEST.uppercase().replace("0X", "0x")), "req-wd-1")
        val id = first.body["data"]["bcTxId"].asString()
        val again = withdraw(body(amount = "1.5"), "req-wd-2")

        assertThat(first.status).isEqualTo(202)
        assertThat(first.body).isEqualTo(
            http.tree("""{"data": {"bcTxId": "$id"}, "meta": {"requestId": "req-wd-1"}}"""),
        )
        assertThat(id).matches("^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$")
        assertThat(again.status).isEqualTo(202)
        assertThat(again.body["data"]["bcTxId"].asString()).isEqualTo(id)
        assertThat(
            LedgerTestData.rows(
                "SELECT trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, " +
                    "sbmt_dttm IS NULL, lease_tkn IS NULL, next_run_dttm IS NOT NULL FROM bcm_trf_m",
            ),
        ).containsExactly("$id WITHDRAWAL wd-0001 tid-0001 ETHEREUM_SEPOLIA ${pool.address} REQUESTED t t t")
        assertThat(LedgerTestData.rows("SELECT trf_id, leg_no, tkn_smbl, amt, rcv_addr FROM bcm_trf_leg_l"))
            .containsExactly("$id 0 USDC 1.5 $DEST")
        assertThat(LedgerTestData.rows("SELECT ntwk_cd, wllt_addr FROM bcm_addr_asgn_m"))
            .containsExactly("ETHEREUM_SEPOLIA ${pool.address}")

        listOf(
            body(amount = "1.51"),
            body(tid = "tid-0002"),
            body(to = "0x8ba1f109551bd432803012645ac136ddd64dba73"),
            body(symbol = "KRWK"),
            body(network = "BASE_SEPOLIA"),
        ).forEach { other ->
            val reused = withdraw(other, "req-wd-3")
            assertThat(reused.status).describedAs(other).isEqualTo(409)
            assertThat(reused.body).isEqualTo(
                http.tree(
                    """{"error": {"code": "IDEMPOTENCY_KEY_REUSED",
                        "message": "the idempotency key was used for another transfer",
                        "details": {"bcTxId": "$id"}}, "meta": {"requestId": "req-wd-3"}}""",
                ),
            )
        }
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("1")
    }

    @Test
    fun `내부 이동에 쓴 키는 409, Solana 받는 주소는 대소문자를 가린다`() {
        val evm = pool(balance = "10")
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, next_run_dttm, " +
                "frst_reg_dttm, stts_chng_dttm) VALUES ('trf_it1', 'INTERNAL_TRANSFER', 'wd-0001', 'tid-0001', " +
                "'ETHEREUM_SEPOLIA', '${evm.address}', 'REQUESTED', now(), now(), now())",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_leg_l VALUES ('trf_it1', 0, 'USDC', 1.5, '$DEST')",
        )
        pool(network = "SOLANA_DEVNET", balance = "10")

        val internal = withdraw(body())
        val sol = withdraw(body(key = "wd-sol", network = "SOLANA_DEVNET", to = SOL_DEST))
        val solOtherCase = withdraw(body(key = "wd-sol", network = "SOLANA_DEVNET", to = SOL_DEST_OTHER_CASE))

        assertThat(internal.status).isEqualTo(409)
        assertThat(internal.body["error"]["details"]["bcTxId"].asString()).isEqualTo("trf_it1")
        assertThat(sol.status).isEqualTo(202)
        assertThat(solOtherCase.status).isEqualTo(409)
        assertThat(LedgerTestData.rows("SELECT rcv_addr FROM bcm_trf_leg_l WHERE trf_id <> 'trf_it1'"))
            .containsExactly(SOL_DEST)
    }

    @Test
    fun `형식이 틀리면 400 VALIDATION_FAILED — 같은 키가 있어도 형식이 먼저`() {
        pool(balance = "10")
        assertThat(withdraw(body()).status).isEqualTo(202)

        val cases = mapOf(
            body().trimEnd().removeSuffix("}") + ""","from": "0x1"}""" to listOf("from" to "unknown field"),
            body().replace("\"1.5\"", "1.5") to listOf("amount" to "must be a string"),
            body().replace(""", "tid": "tid-0001"""", "") to listOf("tid" to "required"),
            body().replace(""""type": "ADDRESS",""", "") to listOf("to.type" to "required"),
            body(key = "..") to listOf("externalTxId" to EXTERNAL_TX_ID_RULE),
            body(key = "a".repeat(129)) to listOf("externalTxId" to EXTERNAL_TX_ID_RULE),
            body(amount = "0") to listOf("amount" to AMOUNT_RULE),
            body(amount = "01.5") to listOf("amount" to AMOUNT_RULE),
            body(amount = ".5") to listOf("amount" to AMOUNT_RULE),
            body(amount = "5.") to listOf("amount" to AMOUNT_RULE),
            body(amount = "1e6") to listOf("amount" to AMOUNT_RULE),
            body(amount = "1" + "0".repeat(18)) to listOf("amount" to AMOUNT_RULE),
            body(amount = "0." + "0".repeat(18) + "1") to listOf("amount" to AMOUNT_RULE),
            body(type = "ACCOUNT") to listOf("to.type" to "must be ADDRESS"),
            body(to = "0x8ba1") to listOf("to.address" to "must be a ETHEREUM_SEPOLIA address"),
            body(network = "SOLANA_DEVNET", to = DEST) to listOf("to.address" to "must be a SOLANA_DEVNET address"),
            body(tid = "tid 1") to listOf("tid" to TID_RULE),
            body(tid = "t".repeat(65)) to listOf("tid" to TID_RULE),
            body(tid = "t\\u00001") to listOf("tid" to TID_RULE),
            body(network = "ethereum", symbol = "usdc") to listOf(
                "network" to "must match ^[A-Z][A-Z0-9_]{1,63}$",
                "symbol" to "must match ^[A-Z][A-Z0-9]{1,15}$",
            ),
        )
        cases.forEach { (text, problems) ->
            val reply = withdraw(text)
            assertThat(reply.status).describedAs(text).isEqualTo(400)
            assertThat(reply.body["error"]["code"].asString()).isEqualTo("VALIDATION_FAILED")
            assertThat(reply.body["error"]["details"].items().map { it["field"].asString() to it["reason"].asString() })
                .describedAs(text)
                .isEqualTo(problems)
        }
        assertThat(withdraw(body(), contentType = "text/plain").status).isEqualTo(415)
        assertThat(withdraw(body(tid = "t".repeat(64))).status).isEqualTo(409)
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("1")
    }

    @Test
    fun `자산·자릿수·출발·받는 곳 순으로 400 — 아무것도 남기지 않는다`() {
        val customer = LedgerTestData.address()
        val stockOnly = stockAddress()

        // 출금 지갑이 없어도 자산·자릿수가 먼저
        assertThat(withdraw(body(symbol = "KRWK")).body["error"]).isEqualTo(
            http.tree("""{"code": "ASSET_NOT_SUPPORTED", "message": "the asset is not supported", "details": null}"""),
        )
        assertThat(withdraw(body(network = "TRON_NILE", to = "T-any")).body["error"]["code"].asString())
            .isEqualTo("ASSET_NOT_SUPPORTED")
        val precision = withdraw(body(amount = "1.1234567"))
        assertThat(precision.status).isEqualTo(400)
        assertThat(precision.body["error"]).isEqualTo(
            http.tree(
                """{"code": "AMOUNT_PRECISION_EXCEEDED", "message": "amount has more decimals than the asset allows",
                    "details": {"field": "amount", "decimals": 6}}""",
            ),
        )
        val sourceError = http.tree(
            """{"code": "SOURCE_NOT_ALLOWED", "message": "no withdrawal wallet is ready for this asset",
                "details": {"reason": "SOURCE_NOT_FOUND"}}""",
        )
        assertThat(withdraw(body(to = customer.address)).body["error"]).isEqualTo(sourceError)

        // 매핑을 뺀 출금용 계정, 벤더 지갑이 없는 출금용 계정은 후보가 아니다
        val unmapped = pool(balance = "10")
        RoleSql.owner("UPDATE bcm_acnt_ast_m SET map_stcd = 'UNMAPPED' WHERE acnt_id = '${unmapped.accountId}'")
        val noWallet = pool(balance = "10")
        RoleSql.owner(
            "UPDATE bcm_ntwk_rsrc_m SET vndr_ref = NULL WHERE (ntwk_cd, wllt_addr) = " +
                "('ETHEREUM_SEPOLIA', '${noWallet.address}')",
        )
        assertThat(withdraw(body()).body["error"]).isEqualTo(sourceError)

        val pool = pool(balance = "10")
        val destinationError = http.tree(
            """{"code": "DESTINATION_NOT_ALLOWED", "message": "the destination address is managed by BCM",
                "details": {"reason": "INTERNAL_DESTINATION"}}""",
        )
        listOf(customer.address, pool.address, stockOnly, customer.address.uppercase().replace("0X", "0x"))
            .forEach { to ->
                val reply = withdraw(body(to = to))
                assertThat(reply.status).describedAs(to).isEqualTo(400)
                assertThat(reply.body["error"]).describedAs(to).isEqualTo(destinationError)
            }
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("0")
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_addr_asgn_m")).containsExactly("0")
    }

    @Test
    fun `Pool 주소를 마지막 배정 시각 순으로 돌아가며 고른다 — 잔고 모자람·막힌 주소는 뺀다`() {
        val a = pool(balance = "10")
        val b = pool(balance = "10")
        val c = pool(balance = "1")
        val (first, second) = listOf(a.address, b.address).sorted()

        val picked = (1..4).map { withdraw(body(key = "wd-rr-$it", amount = "2")) }.map { source(it) }

        assertThat(picked).containsExactly(first, second, first, second)
        assertThat(picked).doesNotContain(c.address)

        // 보류·벤더에 생겼는지 모름·막힘 기준을 넘긴 블록 포함 전 송금이 있으면 그 주소는 뺀다
        listOf(
            "hold_rsn_cd = 'UNKNOWN_OUTCOME', held_dttm = now(), sbmt_dttm = now()",
            "sbmt_dttm = now()",
            "trf_stcd = 'SUBMITTED', sbmt_dttm = now(), frst_reg_dttm = now() - interval '31 minutes'",
            "frst_reg_dttm = now() - interval '31 minutes'",
        ).forEachIndexed { i, change ->
            RoleSql.owner(
                "UPDATE bcm_trf_m SET trf_stcd = 'FINALIZED', next_run_dttm = NULL, sbmt_dttm = now() " +
                    "WHERE src_addr = '$first'",
            )
            val blocker = withdraw(body(key = "wd-block-$i-a", amount = "2"))
            val blockedAddress = source(blocker)
            RoleSql.owner("UPDATE bcm_trf_m SET $change WHERE trf_id = '${id(blocker)}'")

            val next = (1..2).map { source(withdraw(body(key = "wd-block-$i-$it", amount = "2"))) }

            assertThat(next).describedAs(change).containsOnly(listOf(first, second).single { it != blockedAddress })
            RoleSql.owner(
                "UPDATE bcm_trf_m SET trf_stcd = 'FINALIZED', next_run_dttm = NULL, hold_rsn_cd = NULL, " +
                    "held_dttm = NULL, sbmt_dttm = coalesce(sbmt_dttm, now())",
            )
        }
    }

    @Test
    fun `고를 주소가 없으면 Pool에서 가장 오래 쉰 주소를 고르고 경보 — 거절하지 않는다`(output: CapturedOutput) {
        val a = pool(balance = "1")
        val b = pool(balance = "1")
        val first = source(withdraw(body(key = "wd-low-1", amount = "5")))
        val second = source(withdraw(body(key = "wd-low-2", amount = "5")))

        assertThat(listOf(first, second)).containsExactlyInAnyOrder(a.address, b.address)
        assertThat(output.out).contains(
            "alert=WITHDRAWAL_POOL_NOT_READY network=ETHEREUM_SEPOLIA symbol=USDC blocked=0 pool=2",
        )
    }

    @Test
    fun `정지 중이면 새 키는 503 — 송금·배정을 남기지 않고, 이미 있는 키는 202·409`() {
        pool(balance = "10")
        pool(balance = "10")
        val before = withdraw(body())
        val assigned = LedgerTestData.rows("SELECT wllt_addr, last_asgn_dttm FROM bcm_addr_asgn_m")
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true")

        val halted = withdraw(body(key = "wd-halt"), "req-halt")
        val same = withdraw(body())
        val other = withdraw(body(amount = "2"))

        assertThat(halted.status).isEqualTo(503)
        assertThat(halted.headers).doesNotContainKey("Retry-After")
        assertThat(halted.body).isEqualTo(
            http.tree(
                """{"error": {"code": "TRANSFERS_HALTED",
                    "message": "transfers are halted — send the same request again later", "details": null},
                    "meta": {"requestId": "req-halt"}}""",
            ),
        )
        assertThat(same.status).isEqualTo(202)
        assertThat(id(same)).isEqualTo(id(before))
        assertThat(other.status).isEqualTo(409)
        assertThat(LedgerTestData.rows("SELECT ext_tx_id FROM bcm_trf_m")).containsExactly("wd-0001")
        assertThat(LedgerTestData.rows("SELECT wllt_addr, last_asgn_dttm FROM bcm_addr_asgn_m")).isEqualTo(assigned)
    }

    @Test
    fun `같은 키 동시 요청은 송금 하나 — 모두 같은 bcTxId, 배정도 하나`() {
        pool(balance = "10")
        pool(balance = "10")

        val replies = concurrently(8) { withdraw(body(key = "wd-same")) }

        assertThat(replies.map { it.status }).containsOnly(202)
        assertThat(replies.map { id(it) }.toSet()).hasSize(1)
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("1")
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_addr_asgn_m")).containsExactly("1")
    }

    @Test
    fun `배정을 그사이 다른 접수가 가져가면 되돌리고 다시 골라 다음 주소로 접수`() {
        val (first, second) = listOf(pool(balance = "10").address, pool(balance = "10").address).sorted()
        val pool = Executors.newSingleThreadExecutor()
        TestDatabase.owner().use { other ->
            other.autoCommit = false
            other.createStatement().use {
                it.execute(
                    "INSERT INTO bcm_addr_asgn_m (ntwk_cd, wllt_addr, last_asgn_dttm) " +
                        "VALUES ('ETHEREUM_SEPOLIA', '$first', now())",
                )
            }
            val reply = pool.submit<TestHttp.Reply> { withdraw(body(key = "wd-lost")) }
            waitForLock()
            other.commit()

            assertThat(source(reply.get(30, TimeUnit.SECONDS))).isEqualTo(second)
        }
        pool.shutdown()
        assertThat(LedgerTestData.rows("SELECT wllt_addr FROM bcm_addr_asgn_m ORDER BY 1"))
            .containsExactly(first, second)
    }

    @Test
    fun `블록 포함된 송금은 막힘 기준을 넘겨도 막지 않는다`() {
        val (first, second) = listOf(pool(balance = "10").address, pool(balance = "10").address).sorted()
        val included = withdraw(body(key = "wd-inc"))
        RoleSql.owner(
            "UPDATE bcm_trf_m SET trf_stcd = 'INCLUDED', sbmt_dttm = now(), " +
                "frst_reg_dttm = now() - interval '31 minutes' WHERE trf_id = '${id(included)}'",
        )

        val next = (1..2).map { source(withdraw(body(key = "wd-inc-$it"))) }

        assertThat(source(included)).isEqualTo(first)
        assertThat(next).containsExactly(second, first)
    }

    // 접수의 배정 문장이 다른 세션의 행 잠금을 기다리기 시작할 때까지
    private fun waitForLock() {
        val deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(10)
        while (LedgerTestData.rows("SELECT pid FROM pg_stat_activity WHERE wait_event_type = 'Lock'").isEmpty()) {
            check(System.nanoTime() < deadline) { "접수가 배정 행 잠금을 기다리지 않는다" }
            Thread.sleep(20)
        }
    }

    @Test
    fun `다른 키 동시 요청 — 배정을 잃은 접수는 다시 골라 모두 접수, 두 주소를 다 쓴다`() {
        val a = pool(balance = "100")
        val b = pool(balance = "100")

        val replies = concurrently(8) { n -> withdraw(body(key = "wd-par-$n")) }

        assertThat(replies.map { it.status }).containsOnly(202)
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("8")
        assertThat(LedgerTestData.rows("SELECT DISTINCT src_addr FROM bcm_trf_m ORDER BY 1"))
            .containsExactly(*listOf(a.address, b.address).sorted().toTypedArray())
    }

    private fun concurrently(n: Int, call: (Int) -> TestHttp.Reply): List<TestHttp.Reply> {
        val barrier = CyclicBarrier(n)
        val pool = Executors.newFixedThreadPool(n)
        try {
            return (1..n).map { i ->
                pool.submit<TestHttp.Reply> {
                    barrier.await(10, TimeUnit.SECONDS)
                    call(i)
                }
            }.map { it.get(60, TimeUnit.SECONDS) }
        } finally {
            pool.shutdown()
        }
    }

    /** 그 네트워크·USDC가 매핑된 출금용 계정 주소 하나와 원장 잔고. */
    private fun pool(network: String = "ETHEREUM_SEPOLIA", balance: String): LedgerTestData.Address {
        val at = LedgerTestData.address(network, "BANK_WITHDRAWAL_POOL")
        RoleSql.owner(
            "INSERT INTO bcm_acnt_ast_m (acnt_id, ntwk_cd, tkn_smbl, map_stcd) " +
                "VALUES ('${at.accountId}', '$network', 'USDC', 'MAPPED')",
        )
        LedgerTestData.balance(at, "USDC", balance)
        return at
    }

    // 계정에 연결되지 않은(버린) 재고의 기본 주소
    private fun stockAddress(): String {
        val address = "0x" + UUID.randomUUID().toString().replace("-", "") + "11111111"
        RoleSql.owner(
            """
            WITH r AS (INSERT INTO bcm_stck_rnd_m (prvd_cd, frst_reg_dttm) VALUES ('local', now()) RETURNING rnd_no),
            s AS (INSERT INTO bcm_stck_m (prvd_cd, stck_stcd, rnd_no, rnd_seq, frst_reg_dttm, chng_dttm)
                  SELECT 'local', 'DISCARDED', rnd_no, 0, now(), now() FROM r RETURNING stck_no),
            k AS (INSERT INTO bcm_acnt_rsrc_m (stck_no, rsrc_knd_cd, vndr_ref, frst_reg_dttm)
                  SELECT stck_no, 'WALLET_KEY', 'key-${UUID.randomUUID()}', now() FROM s RETURNING rsrc_id, stck_no)
            INSERT INTO bcm_ntwk_rsrc_m (stck_no, ntwk_cd, acnt_rsrc_id, vndr_ref, wllt_addr, frst_reg_dttm)
            SELECT stck_no, 'ETHEREUM_SEPOLIA', rsrc_id, 'wa-${UUID.randomUUID()}', '$address', now() FROM k
            """.trimIndent(),
        )
        return address
    }

    private fun withdraw(body: String, requestId: String? = null, contentType: String = "application/json") =
        http.post("/transactions/withdrawals", body, contentType, requestId)

    private fun id(reply: TestHttp.Reply): String = reply.body["data"]["bcTxId"].asString()

    private fun source(reply: TestHttp.Reply): String {
        assertThat(reply.status).describedAs(reply.body.toString()).isEqualTo(202)
        return LedgerTestData.rows("SELECT src_addr FROM bcm_trf_m WHERE trf_id = '${id(reply)}'").single()
    }

    private fun body(
        key: String = "wd-0001",
        network: String = "ETHEREUM_SEPOLIA",
        symbol: String = "USDC",
        amount: String = "1.5",
        type: String = "ADDRESS",
        to: String = DEST,
        tid: String = "tid-0001",
    ) = """{"externalTxId": "$key", "network": "$network", "symbol": "$symbol", "amount": "$amount",
        "to": {"type": "$type", "address": "$to"}, "tid": "$tid"}"""

    companion object {
        private const val DEST = "0x8ba1f109551bd432803012645ac136ddd64dba72"
        private const val SOL_DEST = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
        private const val SOL_DEST_OTHER_CASE = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDu"
        private const val EXTERNAL_TX_ID_RULE = "must match ^[A-Za-z0-9_.:-]{1,128}$ and not be . or .."
        private const val AMOUNT_RULE =
            "must be a decimal string greater than 0 with at most 18 integer and 18 fraction digits"
        private const val TID_RULE = "must be 1 to 64 characters without ASCII whitespace or U+0000"

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
