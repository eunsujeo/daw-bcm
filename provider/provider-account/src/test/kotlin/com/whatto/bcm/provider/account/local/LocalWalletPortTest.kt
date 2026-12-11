package com.whatto.bcm.provider.account.local

import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.account.port.BulkStartTarget
import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.BulkStatus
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
import java.time.Duration

class LocalWalletPortTest {
    private val vendor = FakeVendor()
    private val port = LocalWalletPort(vendor.baseUrl, Duration.ofSeconds(2))

    private val evmJob = BulkJob("EVM", "EVM_KEY", "ETHEREUM_SEPOLIA", listOf("BASE_SEPOLIA"), "evm")
    private val bulkTarget = BulkStartTarget(evmJob, 4, "bcm-r1-evm-")
    private val createTarget = CreateTarget("key_evm101", "BASE_SEPOLIA")
    private val jobPath = "/wallets/bulk/job_1"

    @AfterEach
    fun stop() = vendor.close()

    @Test
    fun `bulk job은 키 묶음마다 하나 — 앞 네트워크가 bulk, 나머지는 같은 키로 만들기`() {
        assertThat(port.bulkJobs(setOf("SOLANA_DEVNET", "BASE_SEPOLIA", "ETHEREUM_SEPOLIA")))
            .containsExactly(evmJob, BulkJob("SOLANA", "SOLANA_KEY", "SOLANA_DEVNET", emptyList(), "sol"))
        assertThat(
            port.bulkJobs(setOf("BASE_SEPOLIA")),
        ).containsExactly(BulkJob("EVM", "EVM_KEY", "BASE_SEPOLIA", emptyList(), "evm"))
        assertThatThrownBy { port.bulkJobs(setOf("ETHEREUM_SEPOLIA", "TRON_NILE")) }.hasMessageContaining("TRON_NILE")
        assertThat(port.bulkMaxCount).isEqualTo(1000)
    }

    @Test
    fun `bulk 시작은 저장한 바이트 그대로 보내고 job id를 받는다 — 인증 헤더 없음`() {
        vendor.on("POST", "/wallets/bulk", Reply(200, job("Completed")))
        val request = port.bulkStartRequest(bulkTarget)

        val reply = port.startBulk(bulkTarget, request)

        assertThat(String(request)).isEqualTo("""{"network":"ETHEREUM_SEPOLIA","count":4,"name":"bcm-r1-evm-"}""")
        assertThat(port.bulkStartRequest(bulkTarget)).isEqualTo(request)
        val sent = vendor.calls("POST", "/wallets/bulk").single()
        assertThat(sent.body).isEqualTo(request)
        assertThat(sent.headers).doesNotContainKey("authorization")
        assertThat(reply).isInstanceOf(VendorReply.Done::class.java)
        assertThat((reply as VendorReply.Done).value).isEqualTo("job_1")
        assertThat(String(reply.response.body)).isEqualTo(job("Completed"))
    }

    @Test
    fun `다른 대상의 요청·범위 밖 값은 보내지 않고 예외`() {
        val other = port.bulkStartRequest(BulkStartTarget(evmJob, 5, "bcm-r1-evm-"))

        assertThatThrownBy { port.startBulk(bulkTarget, other) }.hasMessageContaining("다른 대상")
        assertThatThrownBy { port.create(createTarget, port.createRequest(CreateTarget("key_other", "BASE_SEPOLIA"))) }
            .hasMessageContaining("다른 대상")
        listOf(
            BulkStartTarget(evmJob, 0, "p-"),
            BulkStartTarget(evmJob, 1001, "p-"),
            BulkStartTarget(evmJob, 1, ""),
            BulkStartTarget(evmJob, 1, "a b"),
            BulkStartTarget(evmJob, 1, "p".repeat(65)),
            BulkStartTarget(evmJob.copy(network = "TRON_NILE"), 1, "p-"),
        ).forEach { target ->
            assertThatThrownBy { port.bulkStartRequest(target) }.isInstanceOf(IllegalArgumentException::class.java)
        }
        assertThatThrownBy { port.createRequest(CreateTarget("key_1", "TRON_NILE")) }.hasMessageContaining("TRON_NILE")
        assertThatThrownBy { port.bulkStatus("job/../x") }.hasMessageContaining("job id")
        port.bulkStartRequest(BulkStartTarget(evmJob, 1000, "p".repeat(64)))
        assertThat(vendor.seen).isEmpty()
    }

    @Test
    fun `bulk 시작 응답에 job id가 없거나 경로를 깨는 모양이면 응답 이상`() {
        val request = port.bulkStartRequest(bulkTarget)
        listOf("""{"status":"Completed"}""", """{"id":"job/1"}""", "not json", "[]").forEach { body ->
            vendor.on("POST", "/wallets/bulk", Reply(200, body))
            val reply = port.startBulk(bulkTarget, request)
            assertThat(reply).describedAs(body).isInstanceOf(VendorReply.Failed::class.java)
            assertThat((reply as VendorReply.Failed).response?.httpStatus).isEqualTo(200)
        }
    }

    @Test
    fun `429는 Retry-After 초를 그대로, 읽지 못하면 null`() {
        val request = port.bulkStartRequest(bulkTarget)
        val waits = listOf(
            mapOf("Retry-After" to "23"),
            emptyMap(),
            mapOf("Retry-After" to "-5"),
            mapOf("Retry-After" to "0"),
        )
            .map { headers ->
                vendor.on(
                    "POST",
                    "/wallets/bulk",
                    Reply(429, """{"error":"RateLimited","message":"too many requests"}""", headers),
                )
                (port.startBulk(bulkTarget, request) as VendorReply.RateLimited).retryAfterSeconds
            }

        assertThat(waits).containsExactly(23L, null, null, 0L)
    }

    @Test
    fun `job 상태 — Completed만 완료, 그 밖은 모르는 상태, 없는 job은 실패`() {
        vendor.on(
            "GET",
            jobPath,
            Reply(200, job("Completed")),
            Reply(200, job("Running")),
            Reply(404, """{"error":"JobNotFound"}"""),
        )

        val completed = port.bulkStatus("job_1") as VendorReply.Done
        val running = port.bulkStatus("job_1") as VendorReply.Done
        val missing = port.bulkStatus("job_1")

        assertThat(completed.value).isEqualTo(BulkStatus(BulkState.COMPLETED, "mk_1", "Completed"))
        assertThat(running.value).isEqualTo(BulkStatus(BulkState.UNKNOWN, "mk_1", "Running"))
        assertThat(missing).isInstanceOf(VendorReply.Failed::class.java)
        assertThat(vendor.seen.map { it.headers }).allSatisfy { assertThat(it).doesNotContainKey("authorization") }
    }

    @Test
    fun `job 지갑 목록 — 요청 바이트는 경로, 페이지 토큰은 인코딩, 못 읽는 항목이면 페이지 전체 실패`() {
        vendor.on(
            "GET",
            "$jobPath/wallets",
            Reply(200, page(listOf(wallet("wa_1", "ETHEREUM_SEPOLIA", "key_1", "bcm-r1-evm-0")), "2")),
            Reply(200, page(listOf(wallet("wa_2", "ETHEREUM_SEPOLIA", "key_2", "bcm-r1-evm-1")), null)),
            Reply(200, page(listOf(wallet("wa_3", "ETHEREUM_MAINNET", "key_3", "bcm-r1-evm-2")), null)),
        )

        val first = port.bulkWalletsPage("job_1", null) as VendorReply.Done
        val second = port.bulkWalletsPage("job_1", "a b&c") as VendorReply.Done
        val unknownNetwork = port.bulkWalletsPage("job_1", null)

        assertThat(String(port.bulkWalletsRequest("job_1"))).isEqualTo("GET /wallets/bulk/job_1/wallets")
        assertThat(first.value).isEqualTo(
            WalletPage(listOf(VendorWallet("wa_1", "key_1", "ETHEREUM_SEPOLIA", ADDRESS, "bcm-r1-evm-0")), "2"),
        )
        assertThat(second.value.nextPageToken).isNull()
        assertThat(vendor.seen.map { it.query }).containsExactly(null, "pageToken=a+b%26c", null)
        assertThat(unknownNetwork).isInstanceOf(VendorReply.Failed::class.java)
    }

    @Test
    fun `이미 있음 뒤 조회 — 지갑 전체 목록을 페이지 토큰으로, 요청 바이트는 경로`() {
        vendor.on(
            "GET",
            "/wallets",
            Reply(200, page(listOf(wallet("wa_1", "ETHEREUM_SEPOLIA", "key_evm101", "bcm-r1-evm-0")), "p 2")),
            Reply(200, page(listOf(wallet("wa_2", "BASE_SEPOLIA", "key_evm101", null)), null)),
        )

        val exists =
            VendorResponse(409, """{"error":"WalletExists","message":"the key already has a wallet"}""".toByteArray())
        val first = port.existFindPage(createTarget, exists, null) as VendorReply.Done
        val second = port.existFindPage(createTarget, exists, first.value.nextPageToken) as VendorReply.Done

        assertThat(String(port.existFindRequest(createTarget, exists))).isEqualTo("GET /wallets")
        assertThat(first.value.wallets.map { it.ref }).containsExactly("wa_1")
        assertThat(second.value).isEqualTo(
            WalletPage(listOf(VendorWallet("wa_2", "key_evm101", "BASE_SEPOLIA", ADDRESS, null)), null),
        )
        assertThat(vendor.seen.map { it.query }).containsExactly(null, "pageToken=p+2")
    }

    @Test
    fun `칸 없음·null만 마지막 페이지, 그 밖의 토큰 모양은 페이지 실패`() {
        val items = """"items":[${wallet("wa_1", "ETHEREUM_SEPOLIA", "key_1", "bcm-r1-evm-0")}]"""
        vendor.on(
            "GET",
            "$jobPath/wallets",
            Reply(200, "{$items}"),
            Reply(200, "{$items,\"nextPageToken\":null}"),
            Reply(200, "{$items,\"nextPageToken\":2}"),
            Reply(200, "{$items,\"nextPageToken\":\" \"}"),
        )

        repeat(2) {
            assertThat((port.bulkWalletsPage("job_1", null) as VendorReply.Done).value.nextPageToken).isNull()
        }
        repeat(2) {
            assertThat(port.bulkWalletsPage("job_1", null)).isInstanceOfSatisfying(VendorReply.Failed::class.java) {
                assertThat(it.reason).contains("nextPageToken")
            }
        }
    }

    @Test
    fun `지갑 만들기 — 완료 검사(키·네트워크 같음, 주소 있음), 409 WalletExists만 이미 있음`() {
        val request = port.createRequest(createTarget)
        vendor.on(
            "POST",
            "/wallets",
            Reply(200, wallet("wa_9", "BASE_SEPOLIA", "key_evm101", null)),
            Reply(200, wallet("wa_9", "ETHEREUM_SEPOLIA", "key_evm101", null)),
            Reply(200, wallet("wa_9", "BASE_SEPOLIA", "key_other", null)),
            Reply(200, wallet("wa_9", "BASE_SEPOLIA", "key_evm101", null).replace(""""address":"$ADDRESS",""", "")),
            Reply(409, """{"error":"WalletExists","message":"the key already has a wallet on BASE_SEPOLIA"}"""),
            Reply(409, """{"error":"Other"}"""),
            Reply(404, """{"error":"KeyNotFound"}"""),
        )

        val replies = (1..7).map { port.create(createTarget, request) }

        assertThat(String(request)).isEqualTo("""{"network":"BASE_SEPOLIA","signingKey":{"id":"key_evm101"}}""")
        assertThat(
            (replies[0] as VendorReply.Done).value,
        ).isEqualTo(VendorWallet("wa_9", "key_evm101", "BASE_SEPOLIA", ADDRESS, null))
        assertThat(replies.subList(1, 4).map { (it as VendorReply.Failed).reason })
            .containsExactly("network가 요청과 다름: ETHEREUM_SEPOLIA", "signingKey.id가 요청과 다름: key_other", "주소 없음")
        assertThat(replies[4]).isInstanceOf(VendorReply.AlreadyExists::class.java)
        assertThat(replies[5]).isInstanceOf(VendorReply.Failed::class.java)
        assertThat(replies[6]).isInstanceOf(VendorReply.Failed::class.java)
        assertThat(vendor.calls("POST", "/wallets").map { it.body.toList() }).allMatch { it == request.toList() }
    }

    @Test
    fun `저장된 응답 기록은 보낸 응답과 같이 읽는다 — 벤더를 부르지 않고, 헤더가 없어 429는 Retry-After null`() {
        fun stored(status: Int, body: String) = VendorResponse(status, body.toByteArray())

        val starts = listOf(
            stored(200, """{"id":"lb_7","status":"Completed"}"""),
            stored(200, """{"status":"Completed"}"""),
            stored(429, """{"error":"RateLimited"}"""),
        ).map(port::readBulkStart)
        val creates = listOf(
            stored(200, wallet("wa_9", "BASE_SEPOLIA", "key_evm101", null)),
            stored(200, wallet("wa_9", "BASE_SEPOLIA", "key_other", null)),
            stored(409, """{"error":"WalletExists"}"""),
            stored(429, """{"error":"RateLimited"}"""),
            stored(500, "oops"),
        ).map { port.readCreate(createTarget, it) }

        assertThat((starts[0] as VendorReply.Done).value).isEqualTo("lb_7")
        assertThat(starts[1]).isInstanceOf(VendorReply.Failed::class.java)
        assertThat((starts[2] as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat((creates[0] as VendorReply.Done).value.ref).isEqualTo("wa_9")
        assertThat((creates[1] as VendorReply.Failed).reason).isEqualTo("signingKey.id가 요청과 다름: key_other")
        assertThat(creates[2]).isInstanceOf(VendorReply.AlreadyExists::class.java)
        assertThat((creates[3] as VendorReply.RateLimited).retryAfterSeconds).isNull()
        assertThat((creates[4] as VendorReply.Failed).response!!.httpStatus).isEqualTo(500)
        assertThat(vendor.seen).isEmpty()
    }

    @Test
    fun `응답이 늦거나 연결이 안 되면 보냈는지 모름(응답 없는 실패)`() {
        vendor.on("GET", jobPath, Reply(200, job("Completed"), delayMillis = 3000))
        val slow = port.bulkStatus("job_1")
        val closed = FakeVendor().also { it.close() }
        val refused = LocalWalletPort(closed.baseUrl, Duration.ofSeconds(2)).bulkStatus("job_1")

        assertThat((slow as VendorReply.Failed).response).isNull()
        assertThat((refused as VendorReply.Failed).response).isNull()
    }

    @Test
    fun `base URL이 http·https가 아니면 만들 때 멈춘다`() {
        listOf("localhost:8790", "ftp://127.0.0.1", "", "http//x").forEach { url ->
            assertThatThrownBy { LocalWalletPort(url, Duration.ofSeconds(1)) }
                .describedAs(url)
                .isInstanceOf(IllegalArgumentException::class.java)
        }
    }

    private fun job(status: String) =
        """{"id":"job_1","network":"ETHEREUM_SEPOLIA","count":4,"name":"bcm-r1-evm-","status":"$status","masterKeyId":"mk_1"}"""

    private fun wallet(id: String, network: String, key: String, name: String?) =
        """{"id":"$id","network":"$network","address":"$ADDRESS","name":${name?.let { "\"$it\"" } ?: "null"},""" +
            """"signingKey":{"id":"$key"}}"""

    private fun page(items: List<String>, next: String?) =
        """{"items":[${items.joinToString(",")}],"nextPageToken":${next?.let { "\"$it\"" } ?: "null"}}"""

    private companion object {
        const val ADDRESS = "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
    }
}
