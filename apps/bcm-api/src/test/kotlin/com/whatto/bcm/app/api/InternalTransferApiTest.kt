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
import java.util.concurrent.CyclicBarrier
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** 내부 이동 접수 `POST /transactions/internal-transfers`(transfer.md 2절). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class InternalTransferApiTest(@Value("\${local.server.port}") port: Int) {
    private val http = TestHttp(port)

    @BeforeEach
    fun clean() {
        RoleSql.owner(
            "TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_addr_asgn_m",
        )
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false")
        RoleSql.owner(
            """
            INSERT INTO bcm_pblc_ast_m (ntwk_cd, tkn_smbl, open_dttm) VALUES
            ('ETHEREUM_SEPOLIA', 'USDC', now()), ('ETHEREUM_SEPOLIA', 'KRWK', now()), ('SOLANA_DEVNET', 'USDC', now())
            ON CONFLICT DO NOTHING
            """.trimIndent(),
        )
    }

    @Test
    fun `새 키는 202 — 송금 하나에 이동 하나, 같은 키·같은 내용은 같은 bcTxId, 다른 내용은 409`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        val pool = account("BANK_WITHDRAWAL_POOL")
        val legs = listOf(leg(omnibus, treasury, "1.50"))
        omnibus2Same = omnibus2()

        val first = move(body(legs = legs), "req-it-1")
        val id = first.body["data"]["bcTxId"].asString()
        val again = move(body(legs = listOf(leg(omnibus, treasury, "1.5"))))

        assertThat(first.status).isEqualTo(202)
        assertThat(first.body).isEqualTo(
            http.tree(
                """{"data": {"externalTxId": "it-0001", "bcTxId": "$id"}, "meta": {"requestId": "req-it-1"}}""",
            ),
        )
        assertThat(again.status).isEqualTo(202)
        assertThat(again.body["data"]["bcTxId"].asString()).isEqualTo(id)
        assertThat(
            LedgerTestData.rows("SELECT trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd FROM bcm_trf_m"),
        ).containsExactly("INTERNAL_TRANSFER it-0001 tid-0001 ETHEREUM_SEPOLIA ${omnibus.address} REQUESTED")
        assertThat(LedgerTestData.rows("SELECT leg_no, tkn_smbl, amt, rcv_addr FROM bcm_trf_leg_l ORDER BY leg_no"))
            .containsExactly("0 USDC 1.5 ${treasury.address}")

        listOf(
            body(legs = listOf(leg(omnibus, treasury, "1.5"), leg(omnibus, pool, "2"))),
            body(legs = listOf(leg(omnibus, treasury, "3"))),
            body(legs = listOf(leg(omnibus, pool, "1.5"))),
            body(tid = "tid-0002", legs = legs),
            body(network = "SOLANA_DEVNET", legs = legs),
            body(legs = listOf(leg(omnibus2Same, treasury, "1.5"))),
        ).forEach { other ->
            val reused = move(other)
            assertThat(reused.status).describedAs(other).isEqualTo(409)
            assertThat(reused.body["error"]).isEqualTo(
                http.tree(
                    """{"code": "IDEMPOTENCY_KEY_REUSED", "message": "the idempotency key was used for another transfer",
                        "details": {"bcTxId": "$id"}}""",
                ),
            )
        }
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("1")

        // 같은 내용이면 규칙을 다시 보지 않는다 — 접수 뒤 매핑을 빼도 202
        RoleSql.owner("UPDATE bcm_acnt_ast_m SET map_stcd = 'UNMAPPED' WHERE acnt_id = '${omnibus.accountId}'")
        assertThat(move(body(legs = legs)).body["data"]["bcTxId"].asString()).isEqualTo(id)
    }

    @Test
    fun `출금에 쓴 키는 409`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        account("BANK_WITHDRAWAL_POOL", balance = "10")
        val withdrawal = http.post(
            "/transactions/withdrawals",
            """{"externalTxId": "it-0001", "network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "amount": "1",
                "to": {"type": "ADDRESS", "address": "0x8ba1f109551bd432803012645ac136ddd64dba72"}, "tid": "tid-0001"}""",
        )
        assertThat(withdrawal.status).isEqualTo(202)

        val reused = move(body(legs = listOf(leg(omnibus, treasury, "1"))))

        assertThat(reused.status).isEqualTo(409)
        assertThat(reused.body["error"]["details"]["bcTxId"]).isEqualTo(withdrawal.body["data"]["bcTxId"])
    }

    @Test
    fun `형식이 틀리면 400 VALIDATION_FAILED — 이동 칸은 legs 위치까지`() {
        val a = "acc_01k71v4at0fh6sn2sz5regrjtt"
        val b = "acc_01k71v6ct0fh6sn2sz5regrjtt"
        val c = "acc_01k71v7dt0fh6sn2sz5regrjtt"
        val one = """{"from": "$a", "to": "$b", "symbol": "USDC", "amount": "1"}"""
        val cases = mapOf(
            body(legsJson = "[]") to listOf("legs" to "must have 1 to 10 items"),
            body(legsJson = "[" + List(11) { one }.joinToString() + "]") to listOf("legs" to "must have 1 to 10 items"),
            body(legsJson = "{}") to listOf("legs" to "must be an array"),
            body(legsJson = "[1]") to listOf("legs[0]" to "must be an object"),
            body(legsJson = """[{"from": "$a", "to": "$b", "symbol": "USDC"}]""") to
                listOf("legs[0].amount" to "required"),
            body(legsJson = """[{"from": "$a", "to": "$b", "symbol": "USDC", "amount": 1}]""") to
                listOf("legs[0].amount" to "must be a string"),
            body(legsJson = """[$one, {"from": "$a", "to": "$b", "symbol": "USDC", "amount": "1", "x": "1"}]""") to
                listOf("legs[1].x" to "unknown field"),
            body(legsJson = """[$one, {"from": "$c", "to": "$b", "symbol": "USDC", "amount": "2"}]""") to listOf(
                "legs[1].from" to "must be the same as legs[0].from",
                "legs[1]" to "duplicate to and symbol",
            ),
            body(legsJson = """[{"from": "", "to": "${"x".repeat(37)}", "symbol": "usdc", "amount": "0"}]""") to listOf(
                "legs[0].from" to "must be 1 to 36 characters",
                "legs[0].to" to "must be 1 to 36 characters",
                "legs[0].symbol" to "must match ^[A-Z][A-Z0-9]{1,15}$",
                "legs[0].amount" to
                    "must be a decimal string greater than 0 with at most 18 integer and 18 fraction digits",
            ),
            body(key = "..", tid = "t 1", network = "eth", legsJson = "[$one]") to listOf(
                "externalTxId" to "must match ^[A-Za-z0-9_.:-]{1,128}$ and not be . or ..",
                "tid" to "must be 1 to 64 characters without ASCII whitespace or U+0000",
                "network" to "must match ^[A-Z][A-Z0-9_]{1,63}$",
            ),
            body(tid = "t\\u0000", legsJson = "[$one]") to
                listOf("tid" to "must be 1 to 64 characters without ASCII whitespace or U+0000"),
        )
        cases.forEach { (text, problems) ->
            val reply = move(text)
            assertThat(reply.status).describedAs(text).isEqualTo(400)
            assertThat(reply.body["error"]["code"].asString()).isEqualTo("VALIDATION_FAILED")
            assertThat(reply.body["error"]["details"].items().map { it["field"].asString() to it["reason"].asString() })
                .describedAs(text)
                .isEqualTo(problems)
        }
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("0")
    }

    @Test
    fun `자산·자릿수는 틀린 이동 모두, 지원하지 않는 네트워크면 모든 이동`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        val pool = account("BANK_WITHDRAWAL_POOL")

        val asset = move(body(legs = listOf(leg(omnibus, treasury, "1"), leg(omnibus, pool, "1", "USDT"))))
        val network = move(
            body(network = "TRON_NILE", legs = listOf(leg(omnibus, treasury, "1"), leg(omnibus, pool, "1"))),
        )
        val precision = move(
            body(legs = listOf(leg(omnibus, treasury, "1.1234567"), leg(omnibus, pool, "1.0000001"))),
        )

        assertThat(asset.body["error"]).isEqualTo(
            http.tree(
                """{"code": "ASSET_NOT_SUPPORTED", "message": "the asset is not supported", "details": [{"index": 1}]}""",
            ),
        )
        assertThat(network.body["error"]["details"]).isEqualTo(http.tree("""[{"index": 0}, {"index": 1}]"""))
        assertThat(precision.status).isEqualTo(400)
        assertThat(precision.body["error"]).isEqualTo(
            http.tree(
                """{"code": "AMOUNT_PRECISION_EXCEEDED", "message": "amount has more decimals than the asset allows",
                    "details": [{"index": 0, "field": "legs[0].amount", "decimals": 6},
                                {"index": 1, "field": "legs[1].amount", "decimals": 6}]}""",
            ),
        )
    }

    @Test
    fun `출발 계정 — 계정·주소·벤더 지갑 문제는 index null, 매핑이 없으면 앞 이동의 위치`() {
        val treasury = account("BANK_TREASURY")
        val pool = account("BANK_WITHDRAWAL_POOL")
        val solanaOnly = account("CUSTOMER_OMNIBUS", network = "SOLANA_DEVNET")
        val noWallet = account("CUSTOMER_OMNIBUS")
        RoleSql.owner(
            "UPDATE bcm_ntwk_rsrc_m SET vndr_ref = NULL WHERE (ntwk_cd, wllt_addr) = " +
                "('ETHEREUM_SEPOLIA', '${noWallet.address}')",
        )
        val unmapped = account("CUSTOMER_OMNIBUS", symbols = emptyList())
        val missing = LedgerTestData.Address("acc_01k71v9zt0fh6sn2sz5regrjtt", "ETHEREUM_SEPOLIA", "-")
        val badFormat = LedgerTestData.Address("not-an-account", "ETHEREUM_SEPOLIA", "-")
        val nul = LedgerTestData.Address("acc_\\u0000", "ETHEREUM_SEPOLIA", "-")

        val noAccount = http.tree(
            """{"code": "SOURCE_NOT_ALLOWED", "message": "the source account was not found",
                "details": {"reason": "SOURCE_NOT_FOUND", "index": null}}""",
        )
        listOf(missing, badFormat, nul, solanaOnly, noWallet).forEach { from ->
            val reply = move(body(legs = listOf(leg(from, treasury, "1"))))
            assertThat(reply.status).describedAs(from.accountId).isEqualTo(400)
            assertThat(reply.body["error"]).describedAs(from.accountId).isEqualTo(noAccount)
        }
        val usdcOnly = account("CUSTOMER_OMNIBUS")
        val krwkNotMapped = move(body(legs = listOf(leg(usdcOnly, pool, "1", "KRWK"))))
        assertThat(krwkNotMapped.body["error"]["details"])
            .isEqualTo(http.tree("""{"reason": "SOURCE_NOT_FOUND", "index": 0}"""))
        val notMapped = move(body(legs = listOf(leg(unmapped, treasury, "1"))))
        assertThat(notMapped.body["error"]).isEqualTo(
            http.tree(
                """{"code": "SOURCE_NOT_ALLOWED", "message": "the source account cannot send this asset",
                    "details": {"reason": "SOURCE_NOT_FOUND", "index": 0}}""",
            ),
        )
    }

    @Test
    fun `받는 계정 — 같은 계정이거나 없거나 매핑이 없으면 그 이동의 위치`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        val unmapped = account("BANK_WITHDRAWAL_POOL", symbols = emptyList())
        val missing = LedgerTestData.Address("acc_01k71v9zt0fh6sn2sz5regrjtt", "ETHEREUM_SEPOLIA", "-")

        val same = move(body(legs = listOf(leg(omnibus, omnibus, "1"))))
        val notFound = move(body(legs = listOf(leg(omnibus, missing, "1"))))
        val notMapped = move(body(legs = listOf(leg(omnibus, unmapped, "1"))))
        val nul = move(body(legs = listOf(leg(omnibus, LedgerTestData.Address("acc_\\u0000", "-", "-"), "1"))))

        assertThat(same.body["error"]).isEqualTo(
            http.tree(
                """{"code": "DESTINATION_NOT_ALLOWED", "message": "source and destination accounts are the same",
                    "details": {"reason": "SAME_ACCOUNT", "index": 0}}""",
            ),
        )
        val notFoundError = """{"code": "DESTINATION_NOT_ALLOWED",
            "message": "the destination account cannot receive this asset",
            "details": {"reason": "DESTINATION_NOT_FOUND", "index": %d}}"""
        assertThat(notFound.body["error"]).isEqualTo(http.tree(notFoundError.format(0)))
        assertThat(notMapped.body["error"]).isEqualTo(http.tree(notFoundError.format(0)))
        assertThat(nul.body["error"]).isEqualTo(http.tree(notFoundError.format(0)))
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("0")
    }

    @Test
    fun `정지 중이면 새 키는 503, 이미 있는 키는 202 — 같은 키 동시 요청은 송금 하나`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        val legs = listOf(leg(omnibus, treasury, "1"))

        val replies = concurrently(8) { move(body(legs = legs)) }
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true")
        val halted = move(body(key = "it-halt", legs = legs))
        val same = move(body(legs = legs))

        assertThat(replies.map { it.status }).containsOnly(202)
        assertThat(replies.map { it.body["data"]["bcTxId"].asString() }.toSet()).hasSize(1)
        assertThat(halted.status).isEqualTo(503)
        assertThat(halted.body["error"]["code"].asString()).isEqualTo("TRANSFERS_HALTED")
        assertThat(same.status).isEqualTo(202)
        assertThat(LedgerTestData.rows("SELECT ext_tx_id FROM bcm_trf_m")).containsExactly("it-0001")
    }

    private fun concurrently(n: Int, call: () -> TestHttp.Reply): List<TestHttp.Reply> {
        val barrier = CyclicBarrier(n)
        val pool = Executors.newFixedThreadPool(n)
        try {
            return (1..n).map {
                pool.submit<TestHttp.Reply> {
                    barrier.await(10, TimeUnit.SECONDS)
                    call()
                }
            }.map { it.get(60, TimeUnit.SECONDS) }
        } finally {
            pool.shutdown()
        }
    }

    private lateinit var omnibus2Same: LedgerTestData.Address

    @Test
    fun `오류가 겹치면 자산 → 이동 둘 이상 → 출발 → 받는 곳`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        val missing = LedgerTestData.Address("acc_01k71v9zt0fh6sn2sz5regrjtt", "ETHEREUM_SEPOLIA", "-")

        val assetFirst = move(body(network = "TRON_NILE", legs = listOf(leg(missing, treasury, "1"))))
        val sourceBeforeSame = move(body(legs = listOf(leg(omnibus, omnibus, "1", "KRWK"))))
        val assetBeforeLegs = move(
            body(network = "TRON_NILE", legs = listOf(leg(omnibus, treasury, "1"), leg(omnibus, missing, "1"))),
        )
        val legsBeforeSource = move(body(legs = listOf(leg(missing, treasury, "1"), leg(missing, omnibus, "1"))))

        assertThat(assetFirst.body["error"]["code"].asString()).isEqualTo("ASSET_NOT_SUPPORTED")
        assertThat(sourceBeforeSame.body["error"]["details"])
            .isEqualTo(http.tree("""{"reason": "SOURCE_NOT_FOUND", "index": 0}"""))
        assertThat(assetBeforeLegs.body["error"]["code"].asString()).isEqualTo("ASSET_NOT_SUPPORTED")
        assertThat(legsBeforeSource.body["error"]["code"].asString()).isEqualTo("UNSUPPORTED_OPERATION")
    }

    @Test
    fun `이동 둘 이상은 400 UNSUPPORTED_OPERATION — 저장하지 않는다, 이동 하나는 202`() {
        val omnibus = account("CUSTOMER_OMNIBUS")
        val treasury = account("BANK_TREASURY")
        val pool = account("BANK_WITHDRAWAL_POOL")

        val two = move(body(legs = listOf(leg(omnibus, treasury, "1"), leg(omnibus, pool, "2"))), "req-it-2")
        val three = move(
            body(key = "it-0010", legs = listOf(treasury, pool, omnibus2()).map { leg(omnibus, it, "1") }),
        )
        val one = move(body(key = "it-0011", legs = listOf(leg(omnibus, pool, "2"))))

        assertThat(two.status).isEqualTo(400)
        assertThat(two.body).isEqualTo(
            http.tree(
                """{"error": {"code": "UNSUPPORTED_OPERATION",
                    "message": "this transfer is not supported — send one leg per request", "details": null},
                    "meta": {"requestId": "req-it-2"}}""",
            ),
        )
        assertThat(three.body["error"]["code"].asString()).isEqualTo("UNSUPPORTED_OPERATION")
        assertThat(one.status).isEqualTo(202)
        assertThat(LedgerTestData.rows("SELECT ext_tx_id FROM bcm_trf_m")).containsExactly("it-0011")
    }

    private fun omnibus2() = account("CUSTOMER_OMNIBUS")

    /** [purpose] 계정의 [network] 주소 하나와 그 네트워크 매핑. */
    private fun account(
        purpose: String,
        network: String = "ETHEREUM_SEPOLIA",
        symbols: List<String> = listOf("USDC"),
        balance: String? = null,
    ): LedgerTestData.Address {
        val at = LedgerTestData.address(network, purpose)
        symbols.forEach {
            RoleSql.owner(
                "INSERT INTO bcm_acnt_ast_m (acnt_id, ntwk_cd, tkn_smbl, map_stcd) " +
                    "VALUES ('${at.accountId}', '$network', '$it', 'MAPPED')",
            )
        }
        balance?.let { LedgerTestData.balance(at, "USDC", it) }
        return at
    }

    private fun leg(from: LedgerTestData.Address, to: LedgerTestData.Address, amount: String, symbol: String = "USDC") =
        """{"from": "${from.accountId}", "to": "${to.accountId}", "symbol": "$symbol", "amount": "$amount"}"""

    private fun move(body: String, requestId: String? = null) =
        http.post("/transactions/internal-transfers", body, requestId = requestId)

    private fun body(
        key: String = "it-0001",
        tid: String = "tid-0001",
        network: String = "ETHEREUM_SEPOLIA",
        legs: List<String> = emptyList(),
        legsJson: String = "[" + legs.joinToString() + "]",
    ) = """{"externalTxId": "$key", "tid": "$tid", "network": "$network", "legs": $legsJson}"""

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
            // 한 네트워크에 자산 둘 — 이동마다 다른 매핑을 보려고
            registry.add("bcm.composition[2].network") { "ETHEREUM_SEPOLIA" }
            registry.add("bcm.composition[2].symbol") { "KRWK" }
        }
    }
}
