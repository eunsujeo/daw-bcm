package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.TestDatabase
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.sql.Connection
import java.util.Base64
import java.util.UUID
import java.util.concurrent.Callable
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.Future

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class AddressApiTest(@Value("\${local.server.port}") port: Int) {
    private val http = TestHttp(port)

    // 시험 DB를 함께 쓰므로 시험마다 READY 재고를 비우고 필요한 만큼 새로 넣는다
    @BeforeEach
    fun clearReadyStock() {
        TestDatabase.owner().use { c ->
            c.createStatement().execute("UPDATE bcm_stck_m SET stck_stcd = 'DISCARDED' WHERE stck_stcd = 'READY'")
            c.createStatement().execute(
                """
                INSERT INTO bcm_pblc_ast_m (ntwk_cd, tkn_smbl, open_dttm) VALUES
                ('ETHEREUM_SEPOLIA', 'USDC', now()), ('ETHEREUM_SEPOLIA', 'KRWK', now()),
                ('SOLANA_DEVNET', 'USDC', now()), ('BASE_SEPOLIA', 'KRWK', now())
                ON CONFLICT DO NOTHING
                """.trimIndent(),
            )
        }
    }

    @Test
    fun `고객 발급 — 처음엔 재고를 연결하고, 조합을 더해도 같은 주소, 같은 요청은 그대로`() {
        val stock = seedStock()
        val account = customer()

        val first = issue(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""", "req-addr-0001")
        val added = issue(
            account,
            """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}, {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""",
            "req-addr-0002",
        )
        val again = issue(account, """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""", "req-addr-0003")

        assertThat(first.status).isEqualTo(200)
        assertThat(first.body).isEqualTo(
            http.tree(
                """{"data": {"accountId": "$account", "items": [
                    {"network": "SOLANA_DEVNET", "symbol": "USDC", "address": "${stock.solana}"}]},
                    "meta": {"requestId": "req-addr-0001"}}""",
            ),
        )
        val both = http.tree(
            """{"accountId": "$account", "items": [
                {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"},
                {"network": "SOLANA_DEVNET", "symbol": "USDC", "address": "${stock.solana}"}]}""",
        )
        assertThat(added.status).isEqualTo(200)
        assertThat(added.body["data"]).isEqualTo(both)
        assertThat(again.status).isEqualTo(200)
        assertThat(again.body["data"]).isEqualTo(both)
        assertThat(stockState(stock.no)).isEqualTo("ASSIGNED")
        assertThat(addressRows(account)).containsExactly(
            "BASE_SEPOLIA ${stock.evm} ${stock.no}",
            "ETHEREUM_SEPOLIA ${stock.evm} ${stock.no}",
            "SOLANA_DEVNET ${stock.solana} ${stock.no}",
        )
        assertThat(mappingRows(account)).containsExactly("ETHEREUM_SEPOLIA USDC MAPPED", "SOLANA_DEVNET USDC MAPPED")
        // 실제로 더한 조합만 한 줄씩 — 같은 요청을 다시 보내도 늘지 않는다
        assertThat(historyRows(account)).containsExactly(
            "SOLANA_DEVNET USDC MAP req-addr-0001",
            "ETHEREUM_SEPOLIA USDC MAP req-addr-0002",
        )
    }

    @Test
    fun `은행 발급은 운영 경로로만 — 경로와 계정 종류가 다르거나 형식이 틀린 id·없는 id는 404`() {
        val stock = seedStock()
        val bank = bankAccount()
        val customer = customer()
        val body = """{"assets": [{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]}"""

        val issued = http.post("/admin/accounts/$bank/addresses", body)
        val notFound = listOf(
            http.post("/accounts/$bank/addresses", body),
            http.post("/admin/accounts/$customer/addresses", body),
            http.post("/accounts/$bank/addresses/remove", body),
            http.post("/admin/accounts/$customer/addresses/remove", body),
            http.post("/accounts/acc_not-an-id/addresses", body),
            http.post("/accounts/acc_01k71t2ysefh6sn2sz5regrjtt/addresses", body),
        )

        assertThat(issued.status).isEqualTo(200)
        assertThat(issued.body["data"]).isEqualTo(
            http.tree(
                """{"accountId": "$bank", "items": [
                    {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"}]}""",
            ),
        )
        notFound.forEach {
            assertThat(it.status).isEqualTo(404)
            assertThat(it.body["error"]).isEqualTo(
                http.tree("""{"code": "ACCOUNT_NOT_FOUND", "message": "account not found", "details": null}"""),
            )
        }
        assertThat(addressRows(customer)).isEmpty()
    }

    @Test
    fun `자산 목록에 없는 조합은 그 번째 전부 400이고 아무것도 바꾸지 않는다`() {
        val stock = seedStock()
        val account = customer()

        // Base KRWK는 public asset이지만 설정 composition 밖이라 목록에 없다
        val reply = issue(
            account,
            """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}, {"network": "BASE_SEPOLIA", "symbol": "KRWK"},
                {"network": "ETHEREUM_SEPOLIA", "symbol": "USDT"}, {"network": "BASE_SEPOLIA", "symbol": "KRWK"}]""",
        )

        assertThat(reply.status).isEqualTo(400)
        assertThat(reply.body["error"]).isEqualTo(
            http.tree(
                """{"code": "ASSET_NOT_SUPPORTED", "message": "the asset is not supported",
                    "details": [{"index": 1}, {"index": 2}, {"index": 3}]}""",
            ),
        )
        assertThat(stockState(stock.no)).isEqualTo("READY")
        assertThat(addressRows(account)).isEmpty()
    }

    @Test
    fun `매핑 빼기 — 남은 매핑을 돌려주고, 뺀 조합은 다시 더하면 409, 매핑한 적 없는 조합은 빼기 뒤에도 더할 수 있다`() {
        val stock = seedStock()
        val account = customer()
        issue(account, """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""", "req-map-0001")

        // Solana USDC는 매핑한 적이 없다 — 빼도 UNMAPPED가 되지 않는다. 목록에 없는 조합도 받는다
        val neverMapped = remove(
            account,
            """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}, {"network": "TRON_NILE", "symbol": "USDT"}]""",
            "req-map-0002",
        )
        val addSolana = issue(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""", "req-map-0003")
        val removed = remove(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""", "req-map-0004")
        val removedAgain = remove(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""", "req-map-0005")
        val addRemoved = issue(
            account,
            """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}, {"network": "SOLANA_DEVNET", "symbol": "USDC"},
                {"network": "SOLANA_DEVNET", "symbol": "USDC"}]""",
        )
        // 목록 확인이 먼저다
        val removedAndNotListed = issue(
            account,
            """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}, {"network": "BASE_SEPOLIA", "symbol": "KRWK"}]""",
        )

        val ethereumOnly = http.tree(
            """{"accountId": "$account", "items": [
                {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"}]}""",
        )
        assertThat(neverMapped.status).isEqualTo(200)
        assertThat(neverMapped.body["data"]).isEqualTo(ethereumOnly)
        assertThat(addSolana.status).isEqualTo(200)
        assertThat(addSolana.body["data"]["items"].size()).isEqualTo(2)
        assertThat(removed.status).isEqualTo(200)
        assertThat(removed.body["data"]).isEqualTo(ethereumOnly)
        assertThat(removedAgain.status).isEqualTo(200)
        assertThat(removedAgain.body["data"]).isEqualTo(ethereumOnly)
        assertThat(addRemoved.status).isEqualTo(409)
        assertThat(addRemoved.body["error"]).isEqualTo(
            http.tree(
                """{"code": "CONFLICT",
                    "message": "a requested asset was removed from this account and cannot be added again",
                    "details": {"reason": "MAPPING_REMOVED", "indexes": [1, 2]}}""",
            ),
        )
        assertThat(removedAndNotListed.status).isEqualTo(400)
        assertThat(removedAndNotListed.body["error"]["code"].asString()).isEqualTo("ASSET_NOT_SUPPORTED")
        assertThat(mappingRows(account)).containsExactly("ETHEREUM_SEPOLIA USDC MAPPED", "SOLANA_DEVNET USDC UNMAPPED")
        assertThat(historyRows(account)).containsExactly(
            "ETHEREUM_SEPOLIA USDC MAP req-map-0001",
            "SOLANA_DEVNET USDC MAP req-map-0003",
            "SOLANA_DEVNET USDC UNMAP req-map-0004",
        )
    }

    @Test
    fun `은행 계정 매핑 빼기도 같다`() {
        seedStock()
        val bank = bankAccount()
        http.post(
            "/admin/accounts/$bank/addresses",
            """{"assets": [{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}, {"network": "SOLANA_DEVNET", "symbol": "USDC"}]}""",
        )

        val removed = http.post(
            "/admin/accounts/$bank/addresses/remove",
            """{"assets": [{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]}""",
        )
        val addRemoved = http.post(
            "/admin/accounts/$bank/addresses",
            """{"assets": [{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]}""",
        )

        assertThat(removed.status).isEqualTo(200)
        assertThat(removed.body["data"]["items"].items().map { it["network"].asString() })
            .containsExactly("SOLANA_DEVNET")
        assertThat(addRemoved.status).isEqualTo(409)
        assertThat(addRemoved.body["error"]["details"]).isEqualTo(
            http.tree("""{"reason": "MAPPING_REMOVED", "indexes": [0]}"""),
        )
    }

    @Test
    fun `줄 재고가 없으면 503과 Retry-After, 아무것도 바꾸지 않는다 — public asset이 빠진 재고·다른 벤더 재고는 고르지 않는다`() {
        val missingSolana = seedStock(keys = listOf("ETHEREUM_SEPOLIA" to "USDC"))
        val otherProvider = seedStock(provider = "dfns")
        val account = customer()

        val reply = issue(account, """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""", "req-503-0001")

        assertThat(reply.status).isEqualTo(503)
        assertThat(reply.headers["Retry-After"]).isEqualTo("60")
        assertThat(reply.body).isEqualTo(
            http.tree(
                """{"error": {"code": "ADDRESS_STOCK_UNAVAILABLE",
                    "message": "addresses are not ready — send the same request again later", "details": null},
                    "meta": {"requestId": "req-503-0001"}}""",
            ),
        )
        assertThat(stockState(missingSolana.no)).isEqualTo("READY")
        assertThat(stockState(otherProvider.no)).isEqualTo("READY")
        assertThat(addressRows(account)).isEmpty()
        assertThat(mappingRows(account)).isEmpty()
    }

    @Test
    fun `주소가 있는 계정은 재고가 없어도 발급된다`() {
        seedStock()
        val account = customer()
        issue(account, """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""")

        val reply = issue(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""")

        assertThat(reply.status).isEqualTo(200)
        assertThat(reply.body["data"]["items"].size()).isEqualTo(2)
    }

    @Test
    fun `본문 모양이 틀리면 처음 문제 하나만 400, 값 규칙은 모아서 — 계정 확인보다 먼저`() {
        val missing = "acc_01k71t2ysefh6sn2sz5regrjtt"
        val shapes = mapOf(
            "{}" to "assets required",
            """{"assets": {}}""" to "assets must be an array",
            """{"assets": [1]}""" to "assets[0] must be an object",
            """{"assets": [{"network": "SOLANA_DEVNET"}]}""" to "assets[0].symbol required",
            """{"assets": [{"network": "SOLANA_DEVNET", "symbol": "USDC", "memo": "x"}]}""" to
                "assets[0].memo unknown field",
            """{"assets": [{"network": "SOLANA_DEVNET", "symbol": "USDC"}, {"network": 1, "symbol": "USDC"}]}""" to
                "assets[1].network must be a string",
            """{"assets": [{"network": null, "symbol": "USDC"}]}""" to "assets[0].network must be a string",
            """{"assets": [], "assets": []}""" to "assets duplicate field",
            """{"assets": [{"network": "SOLANA_DEVNET", "symbol": "USDC"}]} {}""" to "body must be one JSON object",
            """{"assets": [""" to "body must be one JSON object",
            "" to "body must be one JSON object",
            "{} {}" to "body must be one JSON object",
        )
        val values = mapOf(
            """{"assets": []}""" to listOf("assets must have at least 1 item"),
            """{"assets": [{"network": "solana_devnet", "symbol": "USDC"},
                {"network": "SOLANA_DEVNET", "symbol": "usdc"}]}""" to
                listOf(
                    "assets[0].network must match ^[A-Z][A-Z0-9_]{1,63}$",
                    "assets[1].symbol must match ^[A-Z][A-Z0-9]{1,15}$",
                ),
        )

        listOf("/accounts/$missing/addresses", "/admin/accounts/$missing/addresses/remove").forEach { path ->
            (shapes.mapValues { listOf(it.value) } + values).forEach { (body, problems) ->
                val reply = http.post(path, body)
                assertThat(reply.status).`as`("$path $body").isEqualTo(400)
                assertThat(reply.body["error"]["code"].asString()).isEqualTo("VALIDATION_FAILED")
                assertThat(
                    reply.body["error"]["details"].items().map {
                        "${it["field"].asString()} ${it["reason"].asString()}"
                    },
                )
                    .`as`("$path $body")
                    .isEqualTo(problems)
            }
        }
        assertThat(http.post("/accounts/$missing/addresses", "", contentType = null).status).isEqualTo(415)
        assertThat(http.post("/accounts/$missing/addresses/remove", "{}", contentType = "text/plain").status)
            .isEqualTo(415)
    }

    // 요청이 겹치면 SKIP LOCKED로, 차례로 처리되면 READY 조건으로 — 어느 쪽이든 하나만 연결된다.
    // 겹침을 확실히 만드는 것은 아래 '잠근 재고는 건너뛴다' 시험이다
    @Test
    fun `같은 재고를 여러 계정이 동시에 — 하나만 연결되고 나머지는 503`() {
        val stock = seedStock()
        val accounts = List(8) { customer() }

        val replies =
            concurrently(accounts.map { { issue(it, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""") } })

        assertThat(replies.map { it.status }.sorted()).isEqualTo(listOf(200) + List(7) { 503 })
        val winner = accounts[replies.indexOfFirst { it.status == 200 }]
        assertThat(stockState(stock.no)).isEqualTo("ASSIGNED")
        assertThat(stockOwners(stock.no)).containsExactly(winner)
    }

    @Test
    fun `다른 발급이 잠근 재고는 기다리지 않고 건너뛴다`() {
        val stock = seedStock()
        val account = customer()

        val whileLocked = TestDatabase.owner().use { c ->
            c.autoCommit = false
            c.createStatement().execute("SELECT stck_no FROM bcm_stck_m WHERE stck_no = ${stock.no} FOR UPDATE")
            issue(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""").also { c.rollback() }
        }
        val afterRelease = issue(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""")

        assertThat(whileLocked.status).isEqualTo(503)
        assertThat(afterRelease.status).isEqualTo(200)
        assertThat(stockOwners(stock.no)).containsExactly(account)
    }

    @Test
    fun `같은 계정 동시 발급 — 계정 잠금으로 하나씩, 재고는 하나만 쓰고 같은 주소`() {
        val stocks = listOf(seedStock(), seedStock())
        val account = customer()
        val body = """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"},
            {"network": "SOLANA_DEVNET", "symbol": "USDC"}]"""

        // 계정 행을 잡아 두어 요청들이 잠금에서 함께 기다리게 한 뒤 놓는다
        val replies = TestDatabase.owner().use { c ->
            c.autoCommit = false
            c.createStatement().execute("SELECT acnt_id FROM bcm_acnt_m WHERE acnt_id = '$account' FOR UPDATE")
            val pool = Executors.newFixedThreadPool(4)
            try {
                val futures: List<Future<TestHttp.Reply>> = List(4) { pool.submit(Callable { issue(account, body) }) }
                awaitLockWaiters(c, 4)
                c.rollback()
                futures.map { it.get() }
            } finally {
                pool.shutdown()
            }
        }

        assertThat(replies.map { it.status }).containsOnly(200)
        assertThat(replies.map { it.body["data"] }.toSet()).hasSize(1)
        assertThat(stocks.map { stockState(it.no) }.sorted()).containsExactly("ASSIGNED", "READY")
        assertThat(addressRows(account)).hasSize(3)
        assertThat(historyRows(account)).hasSize(2)
    }

    @Test
    fun `자산 목록에 없는 조합의 매핑은 발급·빼기 응답에서 빠진다`() {
        val stock = seedStock()
        val account = customer()
        issue(account, """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""")
        // Base KRWK는 public asset이지만 설정 composition 밖 — 목록 밖 조합의 매핑 행을 표 소유자로 넣는다
        TestDatabase.owner().use { c ->
            c.createStatement().execute(
                "INSERT INTO bcm_acnt_ast_m (acnt_id, ntwk_cd, tkn_smbl, map_stcd) " +
                    "VALUES ('$account', 'BASE_SEPOLIA', 'KRWK', 'MAPPED')",
            )
        }

        val issued = issue(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""")
        val removed = remove(account, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""")

        assertThat(issued.body["data"]["items"]).isEqualTo(
            http.tree(
                """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"},
                    {"network": "SOLANA_DEVNET", "symbol": "USDC", "address": "${stock.solana}"}]""",
            ),
        )
        assertThat(removed.body["data"]["items"]).isEqualTo(
            http.tree("""[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"}]"""),
        )
        assertThat(mappingRows(account)).contains("BASE_SEPOLIA KRWK MAPPED")
    }

    @Test
    fun `주소 조회 — 발급하지 않고, 매핑된 조합만 (network, symbol) 순으로 페이지를 넘기며, 마지막 페이지 커서는 null`() {
        val stock = seedStock()
        val account = customer()
        val empty = http.get("/accounts/$account/addresses", "req-list-0001")
        issue(
            account,
            """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}, {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"},
                {"network": "ETHEREUM_SEPOLIA", "symbol": "KRWK"}]""",
        )
        // 목록 밖 조합(Base KRWK)의 매핑 — 맨 앞에 오는 조합이라 자르기 전에 걸러야 첫 페이지가 비지 않는다
        TestDatabase.owner().use { c ->
            c.createStatement().execute(
                "INSERT INTO bcm_acnt_ast_m (acnt_id, ntwk_cd, tkn_smbl, map_stcd) " +
                    "VALUES ('$account', 'BASE_SEPOLIA', 'KRWK', 'MAPPED')",
            )
        }
        // 같은 네트워크의 두 조합은 symbol 순 — 커서가 symbol까지 봐야 다음 조합이 빠지지 않는다
        val ethKrwk = """{"network": "ETHEREUM_SEPOLIA", "symbol": "KRWK", "address": "${stock.evm}"}"""
        val ethUsdc = """{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"}"""
        val sol = """{"network": "SOLANA_DEVNET", "symbol": "USDC", "address": "${stock.solana}"}"""

        val first = list(account, "limit=1", "req-list-0002")
        val second = list(account, "limit=1&cursor=${first.cursor()}")
        val last = list(account, "limit=1&cursor=${second.cursor()}")
        val descFirst = list(account, "limit=2&order=desc")
        val descLast = list(account, "limit=2&order=desc&cursor=${descFirst.cursor()}")

        assertThat(empty.status).isEqualTo(200)
        assertThat(empty.body).isEqualTo(
            http.tree(
                """{"data": [], "pagination": {"nextCursor": null, "hasMore": false},
                    "meta": {"requestId": "req-list-0001"}}""",
            ),
        )
        assertThat(first.status).isEqualTo(200)
        assertThat(first.body["data"]).isEqualTo(http.tree("[$ethKrwk]"))
        assertThat(first.body["pagination"]["hasMore"].asBoolean()).isTrue()
        assertThat(first.body["meta"]).isEqualTo(http.tree("""{"requestId": "req-list-0002"}"""))
        assertThat(second.body["data"]).isEqualTo(http.tree("[$ethUsdc]"))
        assertThat(second.body["pagination"]["hasMore"].asBoolean()).isTrue()
        assertThat(last.body).isEqualTo(page("[$sol]", last.requestId))
        assertThat(descFirst.body["data"]).isEqualTo(http.tree("[$sol, $ethUsdc]"))
        assertThat(descLast.body).isEqualTo(page("[$ethKrwk]", descLast.requestId))
        assertThat(list(account, "").body["data"]).isEqualTo(http.tree("[$ethKrwk, $ethUsdc, $sol]"))
        assertThat(list(account, "limit=3").body["pagination"]["hasMore"].asBoolean()).isFalse()
        val ethereum = list(account, "network=ETHEREUM_SEPOLIA")
        assertThat(ethereum.body["data"]).isEqualTo(http.tree("[$ethKrwk, $ethUsdc]"))
        assertThat(list(account, "symbol=USDC&order=desc").body["data"]).isEqualTo(http.tree("[$sol, $ethUsdc]"))
        assertThat(list(account, "network=BASE_SEPOLIA").body["data"]).isEqualTo(http.tree("[]"))

        remove(account, """[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""")
        assertThat(list(account, "").body["data"]).isEqualTo(http.tree("[$ethKrwk, $sol]"))
        // 이어 받던 커서(마지막 줄이 뺀 조합)도 그 다음부터
        assertThat(list(account, "limit=1&cursor=${first.cursor()}").body["data"]).isEqualTo(http.tree("[$sol]"))
    }

    @Test
    fun `은행 주소 조회는 운영 경로로만 — 경로와 계정 종류가 다르거나 형식이 틀린 id·없는 id는 404`() {
        val stock = seedStock()
        val bank = bankAccount()
        val customer = customer()
        http.post(
            "/admin/accounts/$bank/addresses",
            """{"assets": [{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]}""",
        )

        val found = http.get("/admin/accounts/$bank/addresses?limit=1")
        val notFound = listOf(
            http.get("/accounts/$bank/addresses"),
            http.get("/admin/accounts/$customer/addresses"),
            http.get("/accounts/acc_not-an-id/addresses"),
            http.get("/admin/accounts/acc_01k71t2ysefh6sn2sz5regrjtt/addresses"),
        )

        assertThat(found.body).isEqualTo(
            page("""[{"network": "ETHEREUM_SEPOLIA", "symbol": "USDC", "address": "${stock.evm}"}]""", found.requestId),
        )
        notFound.forEach {
            assertThat(it.status).isEqualTo(404)
            assertThat(it.body["error"]["code"].asString()).isEqualTo("ACCOUNT_NOT_FOUND")
        }
    }

    @Test
    fun `조회 쿼리 형식은 모아서 400 — 계정 확인보다 먼저, 커서는 같은 경로·계정·조건·방향에서만`() {
        seedStock()
        val account = customer()
        val other = customer()
        issue(
            account,
            """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}, {"network": "ETHEREUM_SEPOLIA", "symbol": "USDC"}]""",
        )
        issue(other, """[{"network": "SOLANA_DEVNET", "symbol": "USDC"}]""")
        val cursor = list(account, "limit=1").cursor()
        val rule = "must be nextCursor of a previous response with the same path, filters and order"

        val all = http.get(
            "/accounts/acc_01k71t2ysefh6sn2sz5regrjtt/addresses?network=eth&symbol=usdc&limit=0&order=up&cursor=x",
        )
        assertThat(all.status).isEqualTo(400)
        assertThat(all.body["error"]).isEqualTo(
            http.tree(
                """{"code": "VALIDATION_FAILED", "message": "the request is invalid", "details": [
                    {"field": "network", "reason": "must match ^[A-Z][A-Z0-9_]{1,63}${'$'}"},
                    {"field": "symbol", "reason": "must match ^[A-Z][A-Z0-9]{1,15}${'$'}"},
                    {"field": "limit", "reason": "must be an integer from 1 to 500"},
                    {"field": "order", "reason": "must be asc or desc"},
                    {"field": "cursor", "reason": "$rule"}]}""",
            ),
        )
        listOf("limit=501", "limit=abc", "limit=", "limit=1&limit=2").forEach {
            assertThat(fields(list(account, it))).describedAs(it).containsExactly("limit")
        }
        assertThat(list(account, "limit=500").status).isEqualTo(200)
        assertThat(list(account, "order=asc&cursor=$cursor").status).isEqualTo(200)
        // 다른 칸이 틀렸으면 맞는 커서는 문제로 치지 않는다
        assertThat(fields(list(account, "order=up&cursor=$cursor"))).containsExactly("order")
        val broken = listOf(
            "/accounts/$account/addresses?cursor=not*base64",
            "/accounts/$account/addresses?cursor=" + encode("1\nsomething else"),
            "/accounts/$account/addresses?cursor=${cursor}AA",
            "/accounts/$account/addresses?cursor=$cursor&order=desc",
            "/accounts/$account/addresses?cursor=$cursor&network=SOLANA_DEVNET",
            "/accounts/$account/addresses?cursor=$cursor&symbol=USDC",
            "/accounts/$account/addresses?cursor=$cursor&limit=1&cursor=$cursor",
            "/accounts/$other/addresses?cursor=$cursor",
            // 다른 경로 — 계정 확인(404)보다 먼저 커서가 맞지 않는다
            "/admin/accounts/$account/addresses?cursor=$cursor",
        )
        broken.forEach { assertThat(fields(http.get(it))).describedAs(it).containsExactly("cursor") }
    }

    // --- 도우미

    data class Stock(val no: Long, val evm: String, val solana: String)

    /** 표 소유자로 READY 재고 하나(Ethereum·Base·Solana 네트워크 주소, [keys]의 자산 자원)를 넣는다. */
    private fun seedStock(provider: String = "local", keys: List<Pair<String, String>> = LISTED): Stock =
        TestDatabase.owner().use { c ->
            val evm = "0x" + UUID.randomUUID().toString().replace("-", "") + "00000000"
            val solana = base58(UUID.randomUUID().toString() + UUID.randomUUID())
            val round = c.long(
                "INSERT INTO bcm_stck_rnd_m (prvd_cd, frst_reg_dttm) VALUES ('$provider', now()) RETURNING rnd_no",
            )
            val no = c.long(
                "INSERT INTO bcm_stck_m (prvd_cd, stck_stcd, rnd_no, rnd_seq, frst_reg_dttm, chng_dttm, rdy_dttm) " +
                    "VALUES ('$provider', 'READY', $round, 0, now(), now(), now()) RETURNING stck_no",
            )
            val resource = c.long(
                "INSERT INTO bcm_acnt_rsrc_m (stck_no, rsrc_knd_cd, vndr_ref, frst_reg_dttm) " +
                    "VALUES ($no, 'WALLET_KEY', 'key-${UUID.randomUUID()}', now()) RETURNING rsrc_id",
            )
            mapOf(
                "ETHEREUM_SEPOLIA" to evm,
                "BASE_SEPOLIA" to evm,
                "SOLANA_DEVNET" to solana,
            ).forEach { (network, address) ->
                c.createStatement().execute(
                    "INSERT INTO bcm_ntwk_rsrc_m " +
                        "(stck_no, ntwk_cd, acnt_rsrc_id, vndr_ref, wllt_addr, frst_reg_dttm) " +
                        "VALUES ($no, '$network', $resource, 'wa-${UUID.randomUUID()}', '$address', now())",
                )
            }
            keys.forEach { (network, symbol) ->
                c.createStatement().execute(
                    "INSERT INTO bcm_ast_rsrc_m (stck_no, ntwk_cd, tkn_smbl, frst_reg_dttm) " +
                        "VALUES ($no, '$network', '$symbol', now())",
                )
            }
            Stock(no, evm, solana)
        }

    private fun customer(): String = http.post("/accounts", """{"externalAccountId": "user-${UUID.randomUUID()}"}""")
        .body["data"]["accountId"]
        .asString()

    private fun bankAccount(): String = http.post(
        "/admin/accounts",
        """{"externalAccountId": "bank-${UUID.randomUUID()}", "purpose": "CUSTOMER_OMNIBUS"}""",
    ).body["data"]["accountId"]
        .asString()

    private fun issue(account: String, assets: String, requestId: String? = null) =
        http.post("/accounts/$account/addresses", """{"assets": $assets}""", requestId = requestId)

    private fun remove(account: String, assets: String, requestId: String? = null) =
        http.post("/accounts/$account/addresses/remove", """{"assets": $assets}""", requestId = requestId)

    private fun list(account: String, query: String, requestId: String? = null) =
        http.get("/accounts/$account/addresses?$query", requestId)

    private fun TestHttp.Reply.cursor(): String = body["pagination"]["nextCursor"].asString()

    /** 400이어야 하고, 문제 칸 이름들. */
    private fun fields(reply: TestHttp.Reply): List<String> {
        assertThat(reply.status).isEqualTo(400)
        return reply.body["error"]["details"].items().map { it["field"].asString() }
    }

    /** 마지막 페이지 응답 전체. */
    private fun page(data: String, requestId: String?) = http.tree(
        """{"data": $data, "pagination": {"nextCursor": null, "hasMore": false}, "meta": {"requestId": "$requestId"}}""",
    )

    private fun encode(text: String) = Base64.getUrlEncoder().withoutPadding().encodeToString(text.toByteArray())

    /** [calls]를 스레드마다 하나씩 함께 출발시킨다. */
    private fun <T> concurrently(calls: List<() -> T>): List<T> {
        val pool = Executors.newFixedThreadPool(calls.size)
        val start = CountDownLatch(1)
        return try {
            val futures = calls.map { call -> pool.submit(Callable { start.await().let { call() } }) }
            start.countDown()
            futures.map { it.get() }
        } finally {
            pool.shutdown()
        }
    }

    /** 앱 연결 [count]개가 행 잠금을 기다릴 때까지(최대 10초). */
    private fun awaitLockWaiters(owner: Connection, count: Int) {
        val deadline = System.nanoTime() + 10_000_000_000
        while (System.nanoTime() < deadline) {
            val waiting = owner.long(
                "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' AND pid <> pg_backend_pid()",
            )
            if (waiting >= count) return
            Thread.sleep(20)
        }
        error("잠금을 기다리는 요청이 $count 개가 되지 않았다")
    }

    private fun stockState(no: Long) = query("SELECT stck_stcd FROM bcm_stck_m WHERE stck_no = $no").single()

    private fun stockOwners(no: Long) = query("SELECT DISTINCT acnt_id FROM bcm_acnt_addr_m WHERE stck_no = $no")

    private fun addressRows(account: String) = query(
        "SELECT ntwk_cd || ' ' || wllt_addr || ' ' || stck_no FROM bcm_acnt_addr_m " +
            "WHERE acnt_id = '$account' ORDER BY ntwk_cd",
    )

    private fun mappingRows(account: String) = query(
        "SELECT ntwk_cd || ' ' || tkn_smbl || ' ' || map_stcd FROM bcm_acnt_ast_m " +
            "WHERE acnt_id = '$account' ORDER BY ntwk_cd, tkn_smbl",
    )

    private fun historyRows(account: String) = query(
        "SELECT ntwk_cd || ' ' || tkn_smbl || ' ' || act_cd || ' ' || req_id FROM bcm_acnt_ast_l " +
            "WHERE acnt_id = '$account' ORDER BY hist_no",
    )

    private fun query(sql: String): List<String> = TestDatabase.owner().use { c ->
        val rs = c.createStatement().executeQuery(sql)
        buildList { while (rs.next()) add(rs.getString(1)) }
    }

    private fun Connection.long(sql: String): Long {
        val rs = createStatement().executeQuery(sql)
        rs.next()
        return rs.getLong(1)
    }

    private fun base58(seed: String): String {
        val alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        return seed.filter { it != '-' }.take(44).map { alphabet[it.code % alphabet.length] }.joinToString("")
    }

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
            // 같은 네트워크에 조합 둘(조회 순서·커서 시험) — 공통 시험 설정 composition 뒤에 더한다
            registry.add("bcm.composition[2].network") { "ETHEREUM_SEPOLIA" }
            registry.add("bcm.composition[2].symbol") { "KRWK" }
        }

        /** 이 시험의 자산 목록(설정 composition ∩ public asset). */
        val LISTED = listOf("ETHEREUM_SEPOLIA" to "USDC", "ETHEREUM_SEPOLIA" to "KRWK", "SOLANA_DEVNET" to "USDC")
    }
}
