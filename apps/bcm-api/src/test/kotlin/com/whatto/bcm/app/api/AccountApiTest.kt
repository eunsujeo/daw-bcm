package com.whatto.bcm.app.api

import com.whatto.bcm.common.testing.TestDatabase
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.util.UUID
import java.util.concurrent.Callable
import java.util.concurrent.Executors

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestDatabase::class)
class AccountApiTest(@Value("\${local.server.port}") port: Int) {
    private val http = TestHttp(port)

    // 시험 DB를 함께 쓰므로 ref는 시험마다 새로
    private fun ref(name: String) = "$name-${UUID.randomUUID()}"

    @Test
    fun `고객 계정 — 처음 201, 같은 ref 다시 200과 같은 계정, 조회`() {
        val ref = ref("user")

        val first = http.post("/accounts", """{"externalAccountId": "$ref"}""", requestId = "req-acc-0001")
        val again = http.post("/accounts", """{"externalAccountId": "$ref"}""")

        assertThat(first.status).isEqualTo(201)
        assertThat(first.body["meta"]["requestId"].asString()).isEqualTo("req-acc-0001")
        val accountId = first.body["data"]["accountId"].asString()
        assertThat(accountId).matches("^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$")
        assertThat(
            first.body["data"],
        ).isEqualTo(http.tree("""{"accountId": "$accountId", "externalAccountId": "$ref"}"""))
        assertThat(again.status).isEqualTo(200)
        assertThat(again.body["data"]).isEqualTo(first.body["data"])
        assertThat(http.get("/accounts/$accountId").body["data"]).isEqualTo(first.body["data"])
        TestDatabase.owner().use { c ->
            val rs = c.createStatement().executeQuery(
                "SELECT acnt_typ_cd, acnt_pps_cd FROM bcm_acnt_m WHERE acnt_id = '$accountId'",
            )
            rs.next()
            assertThat(rs.getString("acnt_typ_cd")).isEqualTo("CUSTOMER")
            assertThat(rs.getString("acnt_pps_cd")).isEqualTo("CUSTOMER_DEPOSIT")
        }
    }

    @Test
    fun `은행 계정 — 같은 ref·같은 용도면 200, 다른 용도·고객 ref는 409이고 아무것도 바꾸지 않는다`() {
        val bankRef = ref("bank-treasury")
        val customerRef = ref("user")
        http.post("/accounts", """{"externalAccountId": "$customerRef"}""")

        val created = http.post("/admin/accounts", """{"externalAccountId": "$bankRef", "purpose": "BANK_TREASURY"}""")
        val again = http.post("/admin/accounts", """{"externalAccountId": "$bankRef", "purpose": "BANK_TREASURY"}""")
        val otherPurpose = http.post(
            "/admin/accounts",
            """{"externalAccountId": "$bankRef", "purpose": "CUSTOMER_OMNIBUS"}""",
        )
        val customerRefAsBank = http.post(
            "/admin/accounts",
            """{"externalAccountId": "$customerRef", "purpose": "BANK_TREASURY"}""",
        )
        val bankRefAsCustomer = http.post("/accounts", """{"externalAccountId": "$bankRef"}""")

        assertThat(created.status).isEqualTo(201)
        assertThat(created.body["data"]["accountType"].asString()).isEqualTo("BANK")
        assertThat(created.body["data"]["purpose"].asString()).isEqualTo("BANK_TREASURY")
        assertThat(again.status).isEqualTo(200)
        assertThat(again.body["data"]).isEqualTo(created.body["data"])
        listOf(otherPurpose, customerRefAsBank, bankRefAsCustomer).forEach {
            assertThat(it.status).isEqualTo(409)
            assertThat(it.body["error"]).isEqualTo(
                http.tree(
                    """{"code": "CONFLICT", "message": "an account with this externalAccountId has another purpose", "details": {"reason": "PURPOSE_MISMATCH"}}""",
                ),
            )
        }
        TestDatabase.owner().use { c ->
            val rs = c.createStatement().executeQuery(
                "SELECT count(*) AS n FROM bcm_acnt_m WHERE ext_acnt_id IN ('$bankRef', '$customerRef')",
            )
            rs.next()
            assertThat(rs.getInt("n")).isEqualTo(2)
        }
    }

    @Test
    fun `같은 ref 동시 요청도 계정 하나 — 201 하나와 200들이 같은 id`() {
        val ref = ref("user")
        val pool = Executors.newFixedThreadPool(8)
        val replies =
            try {
                pool.invokeAll(
                    List(8) {
                        Callable { http.post("/accounts", """{"externalAccountId": "$ref"}""") }
                    },
                ).map { it.get() }
            } finally {
                pool.shutdown()
            }

        assertThat(replies.map { it.status }.sorted()).isEqualTo(listOf(200, 200, 200, 200, 200, 200, 200, 201))
        assertThat(replies.map { it.body["data"]["accountId"].asString() }.toSet()).hasSize(1)
    }

    @Test
    fun `공개 조회는 고객 계정만 — 은행 계정 id·형식이 틀린 id·없는 id는 404`() {
        val bank = http.post(
            "/admin/accounts",
            """{"externalAccountId": "${ref("omnibus")}", "purpose": "CUSTOMER_OMNIBUS"}""",
        )
        val bankId = bank.body["data"]["accountId"].asString()

        listOf(bankId, "acc_not-a-valid-id", "acc_01k71t2ysefh6sn2sz5regrjtt").forEach {
            val reply = http.get("/accounts/$it")
            assertThat(reply.status).isEqualTo(404)
            assertThat(
                reply.body["error"],
            ).isEqualTo(http.tree("""{"code": "ACCOUNT_NOT_FOUND", "message": "account not found", "details": null}"""))
        }
    }

    @Test
    fun `은행 계정 목록은 계정 id 순, 용도로 거르고, 은행 용도가 아니면 400`() {
        val a = http.post(
            "/admin/accounts",
            """{"externalAccountId": "${ref("pool")}", "purpose": "BANK_WITHDRAWAL_POOL"}""",
        )
        val b = http.post(
            "/admin/accounts",
            """{"externalAccountId": "${ref("pool")}", "purpose": "BANK_WITHDRAWAL_POOL"}""",
        )
        val customer = http.post(
            "/accounts",
            """{"externalAccountId": "${ref("user")}"}""",
        ).body["data"]["accountId"].asString()

        val all = http.get("/admin/accounts").body["data"].items().map { it["accountId"].asString() }
        val pools = http.get("/admin/accounts?purpose=BANK_WITHDRAWAL_POOL").body["data"]
        val customerPurpose = http.get("/admin/accounts?purpose=CUSTOMER_DEPOSIT")

        assertThat(
            all,
        ).isSorted().contains(a.body["data"]["accountId"].asString(), b.body["data"]["accountId"].asString())
        assertThat(all).doesNotContain(customer)
        assertThat(pools.items().map { it["purpose"].asString() }.toSet()).containsExactly("BANK_WITHDRAWAL_POOL")
        assertThat(pools.items().map { it["accountType"].asString() }.toSet()).containsExactly("BANK")
        assertThat(pools.items().map { it["accountId"].asString() }).contains(a.body["data"]["accountId"].asString())
        assertThat(customerPurpose.status).isEqualTo(400)
        assertThat(
            customerPurpose.body["error"]["details"],
        ).isEqualTo(http.tree("""[{"field": "purpose", "reason": "must be a bank account purpose"}]"""))
    }

    @Test
    fun `계정 용도 목록은 은행 용도 셋을 정의 순서로`() {
        val reply = http.get("/admin/account-purposes")

        assertThat(reply.status).isEqualTo(200)
        assertThat(
            reply.body["data"].items().map {
                it["code"].asString()
            },
        ).containsExactly("CUSTOMER_OMNIBUS", "BANK_TREASURY", "BANK_WITHDRAWAL_POOL")
        assertThat(reply.body["data"][0]).isEqualTo(
            http.tree(
                """
                {"code": "CUSTOMER_OMNIBUS", "displayName": "고객용 옴니버스", "description": "고객 받는 주소의 집금처.",
                 "accountTypes": ["BANK"], "pool": "CUSTOMER", "addressRole": "OMNIBUS", "issuesAddresses": true}
                """.trimIndent(),
            ),
        )
    }

    @Test
    fun `본문 모양이 틀리면 처음 문제 하나만 400`() {
        val cases =
            mapOf(
                """{"externalAccountId": "a"""" to ("body" to "must be one JSON object"),
                """["a"]""" to ("body" to "must be one JSON object"),
                """{"externalAccountId": "a"} {}""" to ("body" to "must be one JSON object"),
                """{"externalAccountId": "a", "externalAccountId": "b"}"""
                    to ("externalAccountId" to "duplicate field"),
                """{"note": 1, "externalAccountId": 2}""" to ("note" to "unknown field"),
                """{"externalAccountId": null}""" to ("externalAccountId" to "must be a string"),
                """{"externalAccountId": 1001}""" to ("externalAccountId" to "must be a string"),
                """{}""" to ("externalAccountId" to "required"),
                "" to ("body" to "must be one JSON object"),
            )
        cases.forEach { (body, problem) ->
            val reply = http.post("/accounts", body)
            assertThat(reply.status).`as`(body).isEqualTo(400)
            assertThat(reply.body["error"]["code"].asString()).isEqualTo("VALIDATION_FAILED")
            assertThat(reply.body["error"]["details"]).`as`(body).isEqualTo(
                http.tree("""[{"field": "${problem.first}", "reason": "${problem.second}"}]"""),
            )
        }
    }

    @Test
    fun `값 규칙은 모아서 한 번에 400 — 길이·앞뒤 공백(유니코드 공백 포함), 은행 용도`() {
        val rule = "must be 1..128 characters without leading or trailing whitespace"
        listOf("", " ", " user-1", "user-1 ", "\\u3000user-1", "user-1\\u00a0", "x".repeat(129)).forEach {
            val reply = http.post("/accounts", """{"externalAccountId": "$it"}""")
            assertThat(reply.status).`as`(it).isEqualTo(400)
            assertThat(
                reply.body["error"]["details"],
            ).isEqualTo(http.tree("""[{"field": "externalAccountId", "reason": "$rule"}]"""))
        }
        assertThat(http.post("/accounts", """{"externalAccountId": "${"가".repeat(128)}"}""").status).isEqualTo(201)
        // 글자 수는 code point — UTF-16 두 단위인 보충 문자도 한 글자
        val supplementary = "\uD840\uDC00"
        assertThat(
            http.post("/accounts", """{"externalAccountId": "${supplementary.repeat(128)}"}""").status,
        ).isEqualTo(201)
        assertThat(
            http.post("/accounts", """{"externalAccountId": "${supplementary.repeat(129)}"}""").status,
        ).isEqualTo(400)

        val bank = http.post("/admin/accounts", """{"externalAccountId": " x", "purpose": "CUSTOMER_DEPOSIT"}""")
        assertThat(bank.status).isEqualTo(400)
        assertThat(bank.body["error"]["details"]).isEqualTo(
            http.tree(
                """[{"field": "externalAccountId", "reason": "$rule"}, {"field": "purpose", "reason": "must be a bank account purpose"}]""",
            ),
        )
    }

    @Test
    fun `제어 문자(C0·DEL·C1)는 어느 자리든, 짝 없는 surrogate도 400 — 고객·은행 둘 다`() {
        val rule = "must not contain control characters or unpaired surrogates"
        val values = listOf(
            "a\\u0000b", "a\\tb", "a\\nb", "a\\rb", "\\tuser", "user\\n", "a\\u007fb", "a\\u0085b", "a\\u009fb",
            "a\\ud800b", "a\\udc00b",
        )
        values.forEach {
            val customer = http.post("/accounts", """{"externalAccountId": "$it"}""")
            val bank = http.post("/admin/accounts", """{"externalAccountId": "$it", "purpose": "BANK_TREASURY"}""")
            listOf(customer, bank).forEach { reply ->
                assertThat(reply.status).`as`(it).isEqualTo(400)
                assertThat(reply.body["error"]["details"]).`as`(it).isEqualTo(
                    http.tree("""[{"field": "externalAccountId", "reason": "$rule"}]"""),
                )
            }
        }
    }

    @Test
    fun `폭 없는 글자(U+200B·U+FEFF)는 바꾸지 않고 그대로 받는다`() {
        val id = "user-\u200b-${UUID.randomUUID()}-\ufeff"
        val escaped = id.replace("\u200b", "\\u200b").replace("\ufeff", "\\ufeff")

        val created = http.post("/accounts", """{"externalAccountId": "$escaped"}""")
        val bank = http.post(
            "/admin/accounts",
            """{"externalAccountId": "\ufeff$escaped", "purpose": "BANK_TREASURY"}""",
        )

        assertThat(created.status).isEqualTo(201)
        assertThat(created.body["data"]["externalAccountId"].asString()).isEqualTo(id)
        val found = http.get("/accounts/${created.body["data"]["accountId"].asString()}")
        assertThat(found.body["data"]["externalAccountId"].asString()).isEqualTo(id)
        assertThat(bank.status).isEqualTo(201)
        assertThat(bank.body["data"]["externalAccountId"].asString()).isEqualTo("\ufeff$id")
    }

    @Test
    fun `본문이 없으면 Content-Type이 없거나 JSON이 아닐 때 415, JSON이면 400`() {
        assertThat(http.post("/accounts", "", contentType = null).status).isEqualTo(415)
        assertThat(http.post("/accounts", "", contentType = "text/plain").status).isEqualTo(415)
        assertThat(http.post("/admin/accounts", "", contentType = null).status).isEqualTo(415)
        val emptyJson = http.post("/accounts", "", contentType = "application/json")
        assertThat(emptyJson.status).isEqualTo(400)
        assertThat(
            emptyJson.body["error"]["details"],
        ).isEqualTo(http.tree("""[{"field": "body", "reason": "must be one JSON object"}]"""))
    }

    @Test
    fun `본문이 JSON이 아니면 415(프레임워크 기본), charset 파라미터는 받는다`() {
        assertThat(
            http.post("/accounts", """{"externalAccountId": "${ref("user")}"}""", contentType = "text/plain").status,
        ).isEqualTo(415)
        assertThat(
            http.post("/accounts", """{"externalAccountId": "${ref("user")}"}""", contentType = null).status,
        ).isEqualTo(415)
        assertThat(
            http.post(
                "/accounts",
                """{"externalAccountId": "${ref("user")}"}""",
                contentType = "application/json; charset=UTF-8",
            ).status,
        )
            .isEqualTo(201)
    }

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
