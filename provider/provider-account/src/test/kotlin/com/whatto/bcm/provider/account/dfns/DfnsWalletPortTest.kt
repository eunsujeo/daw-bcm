package com.whatto.bcm.provider.account.dfns

import co.dfns.sdk.auth.KeySigner
import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.account.port.BulkStartTarget
import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.CreateTarget
import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.VendorWallet
import com.whatto.bcm.account.port.WalletPage
import com.whatto.bcm.provider.account.FakeVendor
import com.whatto.bcm.provider.account.FakeVendor.Reply
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.Test
import tools.jackson.databind.json.JsonMapper
import java.time.Duration

class DfnsWalletPortTest {
    private val dfns = FakeVendor().also(::onAuth)
    private val signer = KeySigner.fromEd25519PrivateKey("cr-test", ByteArray(32) { it.toByte() })
    private val port = DfnsWalletPort(dfns.baseUrl, "test-token", signer, Duration.ofSeconds(5))
    private val mapper = JsonMapper.builder().build()

    private val evmJob = BulkJob("EVM", "EVM_KEY", "ETHEREUM_SEPOLIA", listOf("BASE_SEPOLIA"), "evm")
    private val bulkTarget = BulkStartTarget(evmJob, 4, "bcm-r1-evm-")
    private val createTarget = CreateTarget("key-evm-101", "BASE_SEPOLIA")

    @AfterEach
    fun stop() = dfns.close()

    @Test
    fun `bulk jobs put the first network of each key family in bulk and the rest on key reuse`() {
        val jobs = port.bulkJobs(setOf("SOLANA_DEVNET", "BASE_SEPOLIA", "ETHEREUM_SEPOLIA"))

        assertThat(jobs).containsExactly(evmJob, BulkJob("SOLANA", "SOLANA_KEY", "SOLANA_DEVNET", emptyList(), "sol"))
        assertThat(
            port.bulkJobs(setOf("BASE_SEPOLIA")),
        ).containsExactly(BulkJob("EVM", "EVM_KEY", "BASE_SEPOLIA", emptyList(), "evm"))
        assertThatThrownBy { port.bulkJobs(setOf("ETHEREUM_SEPOLIA", "TRON_NILE")) }.hasMessageContaining("TRON_NILE")
    }

    @Test
    fun `bulk start sends the stored request after user action signing`() {
        dfns.on("POST", "/wallets/bulk-create", Reply(200, """{"id":"bwj-1","status":"Pending"}"""))
        val request = port.bulkStartRequest(bulkTarget)

        val reply = port.startBulk(bulkTarget, request)

        assertThat(String(request)).isEqualTo("""{"networks":["EthereumSepolia"],"count":4,"name":"bcm-r1-evm-"}""")
        assertThat(port.bulkStartRequest(bulkTarget)).isEqualTo(request)
        assertThat(dfns.seen.map { "${it.method} ${it.path}" })
            .containsExactly("POST /auth/action/init", "POST /auth/action", "POST /wallets/bulk-create")
        val init = mapper.readTree(dfns.seen[0].body)
        assertThat(init.get("userActionHttpMethod").stringValue()).isEqualTo("POST")
        assertThat(init.get("userActionHttpPath").stringValue()).isEqualTo("/wallets/bulk-create")
        assertThat(init.get("userActionPayload").stringValue()).isEqualTo(String(request))
        val action = mapper.readTree(dfns.seen[1].body)
        assertThat(action.get("challengeIdentifier").stringValue()).isEqualTo("ch-1")
        assertThat(action.at("/firstFactor/credentialAssertion/credId").stringValue()).isEqualTo("cr-test")
        val sent = dfns.seen[2]
        assertThat(sent.body).isEqualTo(request)
        assertThat(sent.headers["x-dfns-useraction"]).isEqualTo("ua-token")
        assertThat(dfns.seen.map { it.headers["authorization"] }.toSet()).containsExactly("Bearer test-token")
        val done = reply as VendorReply.Done
        assertThat(done.value).isEqualTo("bwj-1")
        assertThat(done.response.httpStatus).isEqualTo(200)
        assertThat(String(done.response.body)).isEqualTo("""{"id":"bwj-1","status":"Pending"}""")
    }

    @Test
    fun `bulk start takes 202 too and needs a job id fit for a path`() {
        dfns.on(
            "POST",
            "/wallets/bulk-create",
            Reply(202, """{"id":"bwj-2","status":"Pending"}"""),
            Reply(200, """{"status":"Pending"}"""),
            Reply(200, """{"id":"../wallets","status":"Pending"}"""),
        )
        val request = port.bulkStartRequest(bulkTarget)

        assertThat((port.startBulk(bulkTarget, request) as VendorReply.Done).value).isEqualTo("bwj-2")
        assertThat(port.startBulk(bulkTarget, request)).isInstanceOfSatisfying(VendorReply.Failed::class.java) {
            assertThat(it.response!!.httpStatus).isEqualTo(200)
            assertThat(it.reason).isEqualTo("job id 없음")
        }
        assertThat((port.startBulk(bulkTarget, request) as VendorReply.Failed).reason).startsWith("job id 모양")
    }

    @Test
    fun `a request prepared for another target is refused before reaching the vendor`() {
        val otherBulk = port.bulkStartRequest(bulkTarget.copy(count = 5))
        val otherCreate = port.createRequest(createTarget.copy(keyRef = "key-evm-102"))

        assertThatThrownBy { port.startBulk(bulkTarget, otherBulk) }.isInstanceOf(IllegalArgumentException::class.java)
        assertThatThrownBy { port.create(createTarget, otherCreate) }.isInstanceOf(IllegalArgumentException::class.java)
        assertThat(dfns.seen).isEmpty()
    }

    @Test
    fun `bulk start refuses count and prefix out of the vendor range`() {
        assertThatThrownBy { port.bulkStartRequest(bulkTarget.copy(count = 0)) }.hasMessageContaining("count")
        assertThatThrownBy { port.bulkStartRequest(bulkTarget.copy(count = 1_000_001)) }.hasMessageContaining("count")
        assertThatThrownBy {
            port.bulkStartRequest(bulkTarget.copy(namePrefix = "p".repeat(95)))
        }.hasMessageContaining("접두어")
        assertThat(port.bulkMaxCount).isEqualTo(1_000_000)
        assertThat(port.bulkStartRequest(bulkTarget.copy(count = 1_000_000, namePrefix = "p".repeat(94)))).isNotEmpty()
    }

    @Test
    fun `429 carries Retry-After seconds and an unreadable header gives null`() {
        dfns.on(
            "POST",
            "/wallets",
            Reply(429, """{"error":"TooManyRequests"}""", mapOf("Retry-After" to "23")),
            Reply(429, ""),
            Reply(429, "", mapOf("Retry-After" to "Wed, 21 Oct 2026 07:28:00 GMT")),
            Reply(429, "", mapOf("Retry-After" to "-5")),
            Reply(429, "", mapOf("Retry-After" to "0")),
        )
        val request = port.createRequest(createTarget)

        val first = port.create(createTarget, request) as VendorReply.RateLimited
        assertThat(first.retryAfterSeconds).isEqualTo(23)
        assertThat(first.response.httpStatus).isEqualTo(429)
        assertThat(String(first.response.body)).isEqualTo("""{"error":"TooManyRequests"}""")
        assertThat((port.create(createTarget, request) as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat((port.create(createTarget, request) as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat((port.create(createTarget, request) as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat((port.create(createTarget, request) as VendorReply.RateLimited).retryAfterSeconds).isEqualTo(0)
    }

    @Test
    fun `bulk status maps the vendor states and keeps the master key`() {
        val states =
            listOf(
                "Pending",
                "InProgress",
                "Completed",
                "PartiallyCompleted",
                "Failed",
                "Paused",
            ).associateWith { status ->
                dfns.on(
                    "GET",
                    "/wallets/bulk-create/bwj-1",
                    Reply(200, """{"id":"bwj-1","status":"$status","masterKeyId":"key-m1"}"""),
                )
                (port.bulkStatus("bwj-1") as VendorReply.Done).value
            }

        assertThat(states.mapValues { it.value.state }).containsExactlyEntriesOf(
            mapOf(
                "Pending" to BulkState.RUNNING,
                "InProgress" to BulkState.RUNNING,
                "Completed" to BulkState.COMPLETED,
                "PartiallyCompleted" to BulkState.INCOMPLETE,
                "Failed" to BulkState.INCOMPLETE,
                "Paused" to BulkState.UNKNOWN,
            ),
        )
        assertThat(states.getValue("Completed").masterKeyRef).isEqualTo("key-m1")
        assertThat(states.getValue("Paused").vendorStatus).isEqualTo("Paused")
        assertThat(dfns.seen.map { it.headers["x-dfns-useraction"] }).containsOnlyNulls()
        assertThatThrownBy { port.bulkStatus("bwj/1") }.isInstanceOf(IllegalArgumentException::class.java)
    }

    @Test
    fun `bulk wallet pages follow the token and map networks`() {
        dfns.on(
            "GET",
            "/wallets/bulk-create/bwj-1/wallets",
            Reply(200, page(listOf(wallet("wa-0", "key-0", "EthereumSepolia", "0xa0", "bcm-r1-evm-0")), "p 2/=")),
            Reply(200, page(listOf(wallet("wa-1", "key-1", "EthereumSepolia", null, null)), null)),
        )

        val first = (port.bulkWalletsPage("bwj-1", null) as VendorReply.Done).value
        val second = (port.bulkWalletsPage("bwj-1", first.nextPageToken) as VendorReply.Done).value

        assertThat(String(port.bulkWalletsRequest("bwj-1"))).isEqualTo("GET /wallets/bulk-create/bwj-1/wallets")
        assertThat(
            first.wallets,
        ).containsExactly(VendorWallet("wa-0", "key-0", "ETHEREUM_SEPOLIA", "0xa0", "bcm-r1-evm-0"))
        assertThat(first.nextPageToken).isEqualTo("p 2/=")
        assertThat(second.wallets).containsExactly(VendorWallet("wa-1", "key-1", "ETHEREUM_SEPOLIA", null, null))
        assertThat(second.nextPageToken).isNull()
        assertThat(dfns.seen.map { it.query }).containsExactly(null, "paginationToken=p+2%2F%3D")
    }

    @Test
    fun `only a missing or null token ends the list, any other token shape fails the page`() {
        val items = """"items":[${wallet("wa-0", "key-0", "EthereumSepolia", "0xa0", "n0")}]"""
        dfns.on(
            "GET",
            "/wallets/bulk-create/bwj-1/wallets",
            Reply(200, "{$items}"),
            Reply(200, "{$items,\"nextPageToken\":null}"),
            Reply(200, "{$items,\"nextPageToken\":2}"),
            Reply(200, "{$items,\"nextPageToken\":\"\"}"),
            Reply(200, "{$items,\"nextPageToken\":{}}"),
        )

        repeat(2) {
            val last = port.bulkWalletsPage("bwj-1", null) as VendorReply.Done
            assertThat(last.value.nextPageToken).isNull()
        }
        repeat(3) {
            assertThat(port.bulkWalletsPage("bwj-1", null)).isInstanceOfSatisfying(VendorReply.Failed::class.java) {
                assertThat(it.reason).contains("nextPageToken")
            }
        }
    }

    @Test
    fun `a wallet the adapter cannot read fails the whole page`() {
        dfns.on(
            "GET",
            "/wallets/bulk-create/bwj-1/wallets",
            Reply(
                200,
                page(
                    listOf(
                        wallet("wa-0", "key-0", "EthereumSepolia", "0xa0", "n0"),
                        wallet("wa-1", "key-1", "Tron", "T1", "n1"),
                    ),
                    null,
                ),
            ),
            Reply(200, page(listOf(wallet("wa-0", null, "EthereumSepolia", "0xa0", "n0")), null)),
            Reply(200, """{"nextPageToken":null}"""),
            Reply(200, "not json"),
        )

        repeat(4) {
            assertThat(port.bulkWalletsPage("bwj-1", null)).isInstanceOfSatisfying(VendorReply.Failed::class.java) {
                assertThat(it.response!!.httpStatus).isEqualTo(200)
            }
        }
    }

    @Test
    fun `exist find reads the one wallet named by walletId in the already-exists body, without signing`() {
        dfns.on(
            "GET",
            "/wallets/wa-1",
            Reply(200, wallet("wa-1", "key-evm-101", "BaseSepolia", "0xa0", null)),
            Reply(200, wallet("wa-1", "key-evm-101", "Tron", "T1", null)),
            Reply(200, wallet("wa-1", null, "BaseSepolia", "0xa0", null)),
            Reply(404, """{"error":{"message":"not found"}}"""),
        )
        val exists = alreadyExists("wa-1")

        val found = (port.existFindPage(createTarget, exists, null) as VendorReply.Done).value
        val otherNetwork = (port.existFindPage(createTarget, exists, null) as VendorReply.Done).value

        assertThat(String(port.existFindRequest(createTarget, exists))).isEqualTo("GET /wallets/wa-1")
        assertThat(found).isEqualTo(
            WalletPage(listOf(VendorWallet("wa-1", "key-evm-101", "BASE_SEPOLIA", "0xa0", null)), null),
        )
        assertThat(otherNetwork).isEqualTo(WalletPage(emptyList(), null))
        // 아는 네트워크인데 읽지 못하는 지갑·404는 실패
        repeat(2) {
            assertThat(port.existFindPage(createTarget, exists, null)).isInstanceOf(VendorReply.Failed::class.java)
        }
        assertThat(dfns.seen.map { "${it.method} ${it.path} ${it.query}" }).containsOnly("GET /wallets/wa-1 null")
    }

    @Test
    fun `exist find without a usable walletId fails before reaching the vendor`() {
        listOf(alreadyExists(null), alreadyExists("../keys"), VendorResponse(400, "not json".toByteArray())).forEach {
            assertThat(
                port.existFindPage(createTarget, it, null),
            ).isInstanceOfSatisfying(VendorReply.Failed::class.java) {
                assertThat(it.response).isNull()
            }
        }
        assertThat(dfns.seen).isEmpty()
    }

    // 관찰 모양(DFNS-WALLET-29)의 '이미 있음' 본문
    private fun alreadyExists(walletId: String?): VendorResponse {
        val id = walletId?.let { ""","walletId":"$it"""" } ?: ""
        val body = """{"error":{"message":"key already used for network",""" +
            """"details":{"keyId":"key-evm-101","network":"BaseSepolia"$id}}}"""
        return VendorResponse(400, body.toByteArray())
    }

    @Test
    fun `create returns the wallet only when the vendor part of the completion check passes`() {
        dfns.on(
            "POST",
            "/wallets",
            Reply(200, wallet("wa-b1", "key-evm-101", "BaseSepolia", "0xa0", null)),
            Reply(200, wallet("wa-b1", "key-evm-999", "BaseSepolia", "0xa0", null)),
            Reply(200, wallet("wa-b1", "key-evm-101", "EthereumSepolia", "0xa0", null)),
            Reply(200, wallet("wa-b1", "key-evm-101", "BaseSepolia", null, null)),
            Reply(200, wallet(null, "key-evm-101", "BaseSepolia", "0xa0", null)),
        )
        val request = port.createRequest(createTarget)

        val done = port.create(createTarget, request) as VendorReply.Done
        val reasons = List(4) { (port.create(createTarget, request) as VendorReply.Failed).reason }

        assertThat(String(request)).isEqualTo("""{"network":"BaseSepolia","signingKey":{"id":"key-evm-101"}}""")
        assertThat(dfns.calls("POST", "/wallets").map { it.body }).allSatisfy { assertThat(it).isEqualTo(request) }
        assertThat(done.value).isEqualTo(VendorWallet("wa-b1", "key-evm-101", "BASE_SEPOLIA", "0xa0", null))
        assertThat(reasons[0]).startsWith("signingKey.id가 요청과 다름")
        assertThat(reasons[1]).startsWith("network가 요청과 다름")
        assertThat(reasons[2]).isEqualTo("주소 없음")
        assertThat(reasons[3]).isEqualTo("지갑을 읽지 못함")
    }

    @Test
    fun `only the key-used 400 for the requested key and network is already exists, other errors fail`() {
        dfns.on(
            "POST",
            "/wallets",
            Reply(400, keyUsed("key-evm-101", "BaseSepolia")),
            Reply(400, keyUsed("key-other", "BaseSepolia")),
            Reply(400, keyUsed("key-evm-101", "EthereumSepolia")),
            Reply(400, keyUsed("key-evm-101", "BaseSepolia").replace("key already used", "key not usable")),
            Reply(400, VALIDATION_400),
            Reply(400, """{"error":"BadRequest","message":"key already used for network"}"""),
            Reply(400, ""),
            Reply(500, "boom"),
        )
        val request = port.createRequest(createTarget)

        val replies = List(8) { port.create(createTarget, request) }

        assertThat(replies[0]).isInstanceOf(VendorReply.AlreadyExists::class.java)
        replies.drop(1).take(6).forEach {
            assertThat((it as VendorReply.Failed).response!!.httpStatus).isEqualTo(400)
        }
        assertThat(String((replies[7] as VendorReply.Failed).response!!.body)).isEqualTo("boom")
    }

    @Test
    fun `stored responses read like sent ones without calling the vendor, and a stored 429 has no Retry-After`() {
        fun stored(status: Int, body: String) = VendorResponse(status, body.toByteArray())
        val made = wallet("wa-9", "key-evm-101", "BaseSepolia", "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c", null)

        val starts = listOf(
            stored(202, """{"id":"bwj-7","status":"Pending"}"""),
            stored(200, """{"id":"bwj/../x"}"""),
            stored(429, "{}"),
        ).map(port::readBulkStart)
        val creates = listOf(
            stored(200, made),
            stored(200, made.replace("key-evm-101", "key-other")),
            stored(400, keyUsed("key-evm-101", "BaseSepolia")),
            stored(400, VALIDATION_400),
            stored(429, "{}"),
        ).map { port.readCreate(createTarget, it) }

        assertThat((starts[0] as VendorReply.Done).value).isEqualTo("bwj-7")
        assertThat(starts[1]).isInstanceOf(VendorReply.Failed::class.java)
        assertThat((starts[2] as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat((creates[0] as VendorReply.Done).value.ref).isEqualTo("wa-9")
        assertThat((creates[1] as VendorReply.Failed).reason).isEqualTo("signingKey.id가 요청과 다름: key-other")
        assertThat(creates[2]).isInstanceOf(VendorReply.AlreadyExists::class.java)
        assertThat(creates[3]).isInstanceOf(VendorReply.Failed::class.java)
        assertThat((creates[4] as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat(dfns.seen).isEmpty()
    }

    @Test
    fun `a stop in the signing step is not sent, never already exists, and never reaches the vendor call`() {
        val challenge = """{"challenge":"Y2hhbGxlbmdl","challengeIdentifier":"ch-1","allowCredentials":{}}"""
        dfns.on(
            "POST",
            "/auth/action/init",
            Reply(400, """{"message":"Bad Request"}"""),
            Reply(429, "", mapOf("Retry-After" to "5")),
            Reply(200, """{"challenge":"Y2hhbGxlbmdl"}"""),
            Reply(200, challenge),
        )
        dfns.on("POST", "/auth/action", Reply(403, """{"error":"Forbidden"}"""), Reply(200, """{"other":"x"}"""))
        val request = port.createRequest(createTarget)

        val replies = List(5) { port.create(createTarget, request) }

        assertThat(replies).allSatisfy { assertThat(it).isInstanceOf(VendorReply.NotSent::class.java) }
        val notSent = replies.map { it as VendorReply.NotSent }
        assertThat(notSent.map { it.rateLimited }).containsExactly(false, true, false, false, false)
        assertThat(notSent[1].retryAfterSeconds).isEqualTo(5)
        assertThat(notSent.map { it.reason })
            .containsExactly(
                "서명 요청 거절 HTTP 400",
                "서명 요청 한도 초과",
                "서명 요청 응답을 읽지 못함",
                "서명 완료 거절 HTTP 403",
                "사용자 액션 토큰을 읽지 못함",
            )
        assertThat(dfns.calls("POST", "/auth/action")).hasSize(2)
        assertThat(dfns.calls("POST", "/wallets")).isEmpty()
    }

    @Test
    fun `no answer in the signing step is not sent`() {
        val quick = DfnsWalletPort(dfns.baseUrl, "test-token", signer, Duration.ofMillis(500))
        dfns.on("POST", "/auth/action/init", Reply(200, "{}", delayMillis = 1_500))
        val closed = FakeVendor().also { it.close() }
        val refused = DfnsWalletPort(closed.baseUrl, "test-token", signer, Duration.ofSeconds(5))

        val late = quick.create(createTarget, quick.createRequest(createTarget))
        val down = refused.startBulk(bulkTarget, refused.bulkStartRequest(bulkTarget))

        assertThat((late as VendorReply.NotSent).reason).startsWith("서명 요청 응답 없음")
        assertThat((down as VendorReply.NotSent).reason).startsWith("서명 요청 응답 없음")
        assertThat(dfns.calls("POST", "/wallets")).isEmpty()
    }

    @Test
    fun `no response within the call timeout is failed without a response`() {
        val quick = DfnsWalletPort(dfns.baseUrl, "test-token", signer, Duration.ofMillis(500))
        dfns.on(
            "POST",
            "/wallets",
            Reply(200, wallet("wa-b1", "key-evm-101", "BaseSepolia", "0xa0", null), delayMillis = 1_500),
        )

        val started = System.nanoTime()
        val reply = quick.create(createTarget, quick.createRequest(createTarget))

        assertThat(reply).isInstanceOfSatisfying(VendorReply.Failed::class.java) { assertThat(it.response).isNull() }
        assertThat(Duration.ofNanos(System.nanoTime() - started)).isLessThan(Duration.ofMillis(1_400))
    }

    @Test
    fun `a body that stops after the headers is cut at the call timeout`() {
        val quick = DfnsWalletPort(dfns.baseUrl, "test-token", signer, Duration.ofMillis(500))
        dfns.on(
            "GET",
            "/wallets/bulk-create/bwj-1",
            Reply(200, """{"id":"bwj-1","status":"Pending"}""", bodyDelayMillis = 1_500),
        )

        val started = System.nanoTime()
        val reply = quick.bulkStatus("bwj-1")

        assertThat(reply).isInstanceOfSatisfying(VendorReply.Failed::class.java) { assertThat(it.response).isNull() }
        assertThat(Duration.ofNanos(System.nanoTime() - started)).isLessThan(Duration.ofMillis(1_400))
    }

    // sandbox 실호출(2026-12-11)의 오류 본문 모양
    private fun keyUsed(keyId: String, network: String) =
        """{"error":{"id":"6140682217577976543","status":400,"message":"key already used for network",""" +
            """"details":{"keyId":"$keyId","network":"$network","walletId":"wa-1"}}}"""

    private fun wallet(id: String?, keyId: String?, network: String, address: String?, name: String?): String =
        mapper.writeValueAsString(
            buildMap {
                id?.let { put("id", it) }
                put("network", network)
                keyId?.let {
                    put(
                        "signingKey",
                        mapOf(
                            "id" to it,
                            "scheme" to "ECDSA",
                            "curve" to "secp256k1",
                            "publicKey" to "02ab",
                        ),
                    )
                }
                address?.let { put("address", it) }
                name?.let { put("name", it) }
                put("status", "Active")
                put("custodial", true)
                put("tags", emptyList<String>())
            },
        )

    private fun page(items: List<String>, next: String?) =
        """{"items":[${items.joinToString(",")}],"nextPageToken":${next?.let {
            mapper.writeValueAsString(it)
        } ?: "null"}}"""

    // 서명 단계(/auth/action/init → /auth/action)는 기본으로 통과
    private fun onAuth(fake: FakeVendor) {
        fake.on(
            "POST",
            "/auth/action/init",
            Reply(200, """{"challenge":"Y2hhbGxlbmdl","challengeIdentifier":"ch-1","allowCredentials":{}}"""),
        )
        fake.on("POST", "/auth/action", Reply(200, """{"userAction":"ua-token"}"""))
    }

    private companion object {
        const val VALIDATION_400 =
            """{"error":{"id":"10338229204307708544","status":400,"message":"Request body failed validation",""" +
                """"details":[{"path":["network"],"message":"Invalid option"}]}}"""
    }
}
