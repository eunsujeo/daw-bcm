package com.whatto.bcm.provider.transfer.dfns

import com.whatto.bcm.common.usecase.Asset
import com.whatto.bcm.provider.account.FakeVendor
import com.whatto.bcm.provider.account.FakeVendor.Reply
import com.whatto.bcm.transfer.port.FailureReason
import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.VendorHoldReason
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.Test
import java.math.BigDecimal
import java.time.Duration
import java.time.Instant
import java.util.Base64

class DfnsTransferPortTest {
    private val dfns = FakeVendor().also(::onAuth)
    private val key = Base64.getEncoder().encodeToString(ByteArray(32) { it.toByte() })
    private val port = DfnsTransferPort.fromSecrets(dfns.baseUrl, "test-token", "cr-test", key, Duration.ofSeconds(2))

    private val usdc = Asset("ETHEREUM_SEPOLIA", "USDC", 6, TOKEN)
    private val target = SendTarget("trf_1-a1", usdc, WALLET, TO, BigDecimal("1.5"))
    private val path = "/wallets/$WALLET/transfers"

    @AfterEach
    fun stop() = dfns.close()

    @Test
    fun `찾기는 저장한 요청을 같은 벤더 요청 키로 다시 보내는 것 — 정지 중에는 찾지 않게 알린다`() {
        assertThat(port.findResends).isTrue()
    }

    @Test
    fun `요청 — ERC-20은 contract, Solana는 mint, 금액은 최소 단위, 벤더 요청 키는 externalId`() {
        val sol = SendTarget("trf_2-a1", Asset("SOLANA_DEVNET", "USDC", 6, MINT), WALLET, SOL_TO, BigDecimal("0.01"))

        assertThat(String(port.request(target))).isEqualTo(
            """{"kind":"Erc20","contract":"$TOKEN","to":"$TO","amount":"1500000","externalId":"trf_1-a1"}""",
        )
        assertThat(String(port.request(sol))).isEqualTo(
            """{"kind":"Spl","mint":"$MINT","to":"$SOL_TO","amount":"10000","externalId":"trf_2-a1",""" +
                """"createDestinationAccount":true}""",
        )
        assertThat(port.request(target.copy(amount = BigDecimal("1.500000")))).isEqualTo(port.request(target))
        assertThatThrownBy { port.request(target.copy(amount = BigDecimal.ZERO)) }.hasMessageContaining("0보다")
        assertThatThrownBy { port.request(target.copy(amount = BigDecimal("0.0000001"))) }
            .isInstanceOf(ArithmeticException::class.java)
        assertThatThrownBy { port.request(target.copy(fromWallet = "../x")) }.hasMessageContaining("벤더 지갑 id")
        assertThatThrownBy { port.request(target.copy(asset = usdc.copy(network = "TRON_NILE"))) }
            .hasMessageContaining("TRON_NILE")
    }

    @Test
    fun `제출 — 서명 뒤 저장한 바이트를 보내고, 응답 칸이 같으면 만들어짐(EVM 주소 대소문자는 가리지 않음)`() {
        dfns.on("POST", path, Reply(200, transfer(status = "Pending", to = TO.uppercase().replace("0X", "0x"))))
        val request = port.request(target)

        val reply = port.submit(target, request)

        assertThat(reply).isInstanceOfSatisfying(SubmitReply.Created::class.java) {
            assertThat(it.vendorTransferId).isEqualTo("xfr-1")
            assertThat(it.vendorStatus).isEqualTo("Pending")
        }
        assertThat(dfns.seen.map { "${it.method} ${it.path}" })
            .containsExactly("POST /auth/action/init", "POST /auth/action", "POST $path")
        assertThat(dfns.seen[2].body).isEqualTo(request)
        assertThat(dfns.seen[2].headers["x-dfns-useraction"]).isEqualTo("ua-token")
    }

    @Test
    fun `제출 — 412 정책 차단·그 밖 4xx·5xx·응답 칸 다름·서명 단계 실패·응답 없음은 모두 모름`() {
        val request = port.request(target)
        dfns.on(
            "POST",
            path,
            Reply(412, """{"error":{"status":412,"message":"Approval required"}}"""),
            Reply(412, """{"error":{"status":412,"message":"blocked by policy"}}"""),
            Reply(403, """{"error":{"status":403,"message":"Blocked by policy"}}"""),
            Reply(412, """{"error":{"status":412,"message":1}}"""),
            Reply(412, "Blocked by policy"),
            Reply(409, """{"error":{"status":409,"message":"externalId already used"}}"""),
            Reply(500, ""),
            Reply(200, transfer(externalId = "trf_1-a2")),
            Reply(200, transfer(contract = TO)),
            Reply(200, transfer(kind = "Native")),
            Reply(200, transfer(requestBody = "\"x\"")),
            Reply(200, transfer().replace("\"requestBody\"", "\"request\"")),
            Reply(200, "not json"),
            Reply(200, transfer(amount = "1500001")),
            Reply(200, transfer(walletId = "wa-other")),
            Reply(200, transfer(network = "BaseSepolia")),
            Reply(200, transfer(id = "xfr/1")),
            Reply(200, transfer(), delayMillis = 3000),
        )

        val replies = (1..18).map { port.submit(target, request) }

        assertThat(replies).allSatisfy { assertThat(it).isInstanceOf(SubmitReply.Unknown::class.java) }
        assertThat((replies[0] as SubmitReply.Unknown).response!!.httpStatus).isEqualTo(412)
        assertThat((replies[17] as SubmitReply.Unknown).response).isNull()

        dfns.on("POST", "/auth/action/init", Reply(500, ""))
        val before = dfns.calls("POST", path).size
        assertThat(port.submit(target, request)).isEqualTo(SubmitReply.Unknown(null))
        assertThat(dfns.calls("POST", path)).hasSize(before)
    }

    @Test
    fun `상태 — 진행·체인에 나감·확정, 시각은 벤더 시각`() {
        dfns.on(
            "GET",
            "$path/xfr-1",
            Reply(200, transfer(status = "Pending")),
            Reply(200, transfer(status = "Executing")),
            Reply(200, transfer(status = "Broadcasted", hash = HASH, broadcasted = AT1)),
            Reply(200, transfer(status = "Confirmed", hash = HASH, broadcasted = AT1, confirmed = AT2)),
        )

        val replies = (1..4).map { port.status(target, "xfr-1") }

        assertThat(replies[0]).isEqualTo(StatusReply.Pending(replies[0].response()!!, "Pending", null, null))
        assertThat(replies[1]).isEqualTo(StatusReply.Pending(replies[1].response()!!, "Executing", null, null))
        assertThat(replies[2])
            .isEqualTo(StatusReply.Pending(replies[2].response()!!, "Broadcasted", HASH, Instant.parse(AT1)))
        assertThat(replies[3])
            .isEqualTo(StatusReply.Finalized(replies[3].response()!!, "Confirmed", HASH, Instant.parse(AT2)))
    }

    @Test
    fun `상태 — 해시 없는 Failed는 실패(시각은 BCM이 읽은 시각), 가스 부족 문구는 INSUFFICIENT_FUNDS로 분류`() {
        dfns.on(
            "GET",
            "$path/xfr-1",
            Reply(200, transfer(status = "Failed", reason = "INTERNAL_ERROR: insufficient funds")),
            Reply(200, transfer(status = "Failed", reason = "insufficient funds for gas * price + value: have 0")),
            Reply(200, transfer(status = "Failed", reason = "Transaction failed when it was simulated")),
        )

        val replies = (1..3).map { port.status(target, "xfr-1") as StatusReply.Failed }

        assertThat(replies.map { it.reason }).containsExactly(
            FailureReason.INSUFFICIENT_FUNDS,
            FailureReason.INSUFFICIENT_FUNDS,
            FailureReason.VENDOR_FAILED,
        )
        assertThat(replies).allSatisfy {
            assertThat(it.txHash).isNull()
            assertThat(it.at).isNull()
        }
    }

    @Test
    fun `상태 — 판단할 수 없으면 보류, 다시 읽기 실패는 다음 차례`() {
        dfns.on(
            "GET",
            "$path/xfr-1",
            Reply(200, transfer(status = "Failed", reason = "execution reverted", hash = HASH)),
            Reply(200, transfer(status = "Failed")),
            Reply(200, transfer(status = "Failed", reason = "duplicate transaction: 0xabc")),
            Reply(200, transfer(status = "Rejected", reason = "blocked by policy", policyResolved = AT1, hash = HASH)),
            Reply(200, transfer(status = "Broadcasted", hash = HASH)),
            Reply(200, transfer(status = "Confirmed", confirmed = AT2)),
            Reply(200, transfer(status = "Queued")),
            Reply(200, transfer(id = "xfr-2", status = "Confirmed", hash = HASH, confirmed = AT2)),
            Reply(404, """{"error":{"status":404}}"""),
            Reply(429, ""),
            Reply(503, ""),
            Reply(200, transfer(status = "Pending"), delayMillis = 3000),
        )

        val held = (1..8).map { port.status(target, "xfr-1") }
        val unavailable = (1..4).map { port.status(target, "xfr-1") }
        dfns.on(
            "GET",
            "$path/xfr-1",
            Reply(200, transfer(status = "Failed", reason = "x", rawHash = "\"\"")),
            Reply(200, transfer(status = "Failed", reason = "x", rawHash = "1")),
            Reply(200, transfer(status = "Failed", reason = "x", broadcasted = AT1)),
            Reply(200, transfer(status = "Failed", reason = "x", confirmed = AT2)),
            Reply(200, transfer(status = "Rejected", reason = "blocked by policy")),
            Reply(200, transfer(status = "Broadcasted", broadcasted = AT1)),
            Reply(200, transfer(status = "Rejected", reason = "blocked by policy", policyResolved = "yesterday")),
            Reply(
                200,
                transfer(status = "Rejected", reason = "blocked by policy", policyResolved = AT1, broadcasted = AT1),
            ),
        )
        val strict = (1..8).map { (port.status(target, "xfr-1") as StatusReply.Hold).reason }

        assertThat(strict).containsExactly(
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.FUNDS_STATE_UNKNOWN,
            VendorHoldReason.FUNDS_STATE_UNKNOWN,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.UNREGISTERED_FAILURE,
        )

        assertThat(held.map { (it as StatusReply.Hold).reason }).containsExactly(
            VendorHoldReason.FUNDS_STATE_UNKNOWN,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.DUPLICATE_TRANSACTION,
            VendorHoldReason.UNREGISTERED_FAILURE,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.MISSING_EVIDENCE,
            VendorHoldReason.UNJUDGEABLE_RESPONSE,
            VendorHoldReason.UNJUDGEABLE_RESPONSE,
        )
        assertThat(unavailable).allSatisfy { assertThat(it).isInstanceOf(StatusReply.Unavailable::class.java) }
        assertThat((unavailable[3] as StatusReply.Unavailable).response).isNull()
        assertThat(dfns.seen.filter { it.path.startsWith("/auth") }).isEmpty()
    }

    @Test
    fun `찾기 — 저장한 바이트를 다시 보내 응답 칸이 같은 하나, 잠시 불가는 다시, 409·다른 칸·4xx는 없음`() {
        val request = port.request(target)
        dfns.on(
            "POST",
            path,
            Reply(200, transfer(status = "Confirmed", hash = HASH, confirmed = AT2)),
            Reply(429, "", mapOf("Retry-After" to "7")),
            Reply(502, ""),
            Reply(200, transfer(), delayMillis = 3000),
            Reply(409, """{"error":{"status":409,"message":"externalId already used"}}"""),
            Reply(200, transfer(to = TOKEN)),
            Reply(400, """{"error":{"status":400}}"""),
        )

        val found = port.find(target, request)
        val retries = (1..3).map { port.find(target, request) }
        val notFound = (1..3).map { port.find(target, request) }

        assertThat(found).isInstanceOfSatisfying(FindReply.Found::class.java) {
            assertThat(it.vendorTransferId).isEqualTo("xfr-1")
            assertThat(it.vendorStatus).isEqualTo("Confirmed")
        }
        assertThat(retries.map { (it as FindReply.Retry).retryAfterSeconds }).containsExactly(7L, null, null)
        assertThat((retries[2] as FindReply.Retry).response).isNull()
        assertThat(notFound).allSatisfy { assertThat(it).isInstanceOf(FindReply.NotFound::class.java) }
        assertThat(dfns.calls("POST", path)).allSatisfy { assertThat(it.body).isEqualTo(request) }
    }

    @Test
    fun `찾기 — 서명 단계 한도 초과는 그 응답으로 다시`() {
        dfns.on("POST", "/auth/action/init", Reply(429, "", mapOf("Retry-After" to "3")))

        val reply = port.find(target, port.request(target))

        assertThat(reply).isInstanceOfSatisfying(FindReply.Retry::class.java) {
            assertThat(it.retryAfterSeconds).isEqualTo(3)
            assertThat(it.response!!.httpStatus).isEqualTo(429)
        }
        assertThat(dfns.calls("POST", path)).isEmpty()
    }

    @Test
    fun `정책 — 해시 없는 Rejected는 POLICY_REJECTED(시각 datePolicyResolved), 첫 제출 412 Blocked by policy는 POLICY_BLOCKED`() {
        dfns.on(
            "GET",
            "$path/xfr-1",
            Reply(200, transfer(status = "Rejected", reason = "blocked by policy", policyResolved = AT1)),
        )
        dfns.on("POST", path, Reply(412, """{"error":{"status":412,"message":"Blocked by policy","details":{}}}"""))
        val request = port.request(target)

        val rejected = port.status(target, "xfr-1")
        val blocked = port.submit(target, request)
        val findBlocked = port.find(target, request)

        assertThat(rejected).isInstanceOfSatisfying(StatusReply.Failed::class.java) {
            assertThat(it.reason).isEqualTo(FailureReason.POLICY_REJECTED)
            assertThat(it.txHash).isNull()
            assertThat(it.at).isEqualTo(Instant.parse(AT1))
        }
        assertThat(blocked).isInstanceOfSatisfying(SubmitReply.Failed::class.java) {
            assertThat(it.reason).isEqualTo(FailureReason.POLICY_BLOCKED)
            assertThat(it.response.httpStatus).isEqualTo(412)
        }
        // 찾기에서는 정책 차단 규칙을 쓰지 않는다
        assertThat(findBlocked).isInstanceOf(FindReply.NotFound::class.java)
    }

    @Test
    fun `Solana 응답 대조 — mint·주소는 글자 그대로(대소문자가 다르면 다른 송금), 토큰 계정 만들기 칸은 보지 않는다`() {
        val sol = SendTarget("trf_2-a1", Asset("SOLANA_DEVNET", "USDC", 6, MINT), WALLET, SOL_TO, BigDecimal("0.01"))
        fun solTransfer(to: String, extra: String = "") = """
            {"id": "xfr-9", "walletId": "$WALLET", "network": "SolanaDevnet", "status": "Pending",
             "requestBody": {"kind": "Spl", "mint": "$MINT", "to": "$to", "amount": "10000", "externalId": "trf_2-a1"$extra},
             "dateRequested": "2026-12-12T01:00:00.000Z"}
        """.trimIndent()
        dfns.on(
            "POST",
            path,
            Reply(200, solTransfer(SOL_TO)),
            Reply(200, solTransfer(SOL_TO.lowercase())),
            Reply(200, solTransfer(SOL_TO, """, "createDestinationAccount": true""")),
        )
        val request = port.request(sol)

        val created = port.submit(sol, request)
        val otherCase = port.submit(sol, request)
        val echoed = port.submit(sol, request)

        assertThat(created).isInstanceOf(SubmitReply.Created::class.java)
        assertThat(otherCase).isInstanceOf(SubmitReply.Unknown::class.java)
        assertThat(echoed).isInstanceOf(SubmitReply.Created::class.java)
    }

    @Test
    fun `저장한 바이트가 지금 요청과 다르면 보내지 않고 던진다, 서명 단계 실패의 찾기는 다시`() {
        val request = port.request(target)
        val other = target.copy(requestKey = "trf_1-a2")

        assertThatThrownBy { port.submit(other, request) }.hasMessageContaining("다른 대상")
        assertThatThrownBy { port.find(other, request) }.hasMessageContaining("다른 대상")
        assertThat(dfns.seen).isEmpty()

        dfns.on("POST", "/auth/action/init", Reply(500, ""))
        assertThat(port.find(target, request)).isEqualTo(FindReply.Retry(null, null))
        assertThat(dfns.calls("POST", path)).isEmpty()
    }

    private fun StatusReply.response() = when (this) {
        is StatusReply.Pending -> response
        is StatusReply.Finalized -> response
        is StatusReply.Failed -> response
        is StatusReply.Dropped -> response
        is StatusReply.Hold -> response
        is StatusReply.Unavailable -> response
    }

    private fun transfer(
        id: String = "xfr-1",
        walletId: String = WALLET,
        network: String = "EthereumSepolia",
        to: String = TO,
        amount: String = "1500000",
        status: String = "Broadcasted",
        hash: String? = null,
        reason: String? = null,
        broadcasted: String? = null,
        confirmed: String? = null,
        policyResolved: String? = null,
        externalId: String = "trf_1-a1",
        contract: String = TOKEN,
        kind: String = "Erc20",
        rawHash: String? = null,
        requestBody: String? = null,
    ): String {
        fun opt(name: String, value: String?) = value?.let { ""","$name": "$it"""" } ?: ""
        val body = requestBody ?: """
            {"kind": "$kind", "contract": "$contract", "to": "$to", "amount": "$amount",
             "externalId": "$externalId", "priority": "Standard"}
        """.trimIndent()
        return """
            {
              "id": "$id",
              "walletId": "$walletId",
              "network": "$network",
              "requester": {"userId": "us-1"},
              "requestBody": $body,
              "status": "$status",
              "dateRequested": "2026-12-12T01:00:00.000Z"
              ${opt("txHash", hash)}${opt("reason", reason)}${opt("dateBroadcasted", broadcasted)}
              ${opt("dateConfirmed", confirmed)}${opt("datePolicyResolved", policyResolved)}
              ${rawHash?.let { ""","txHash": $it""" } ?: ""}
            }
        """.trimIndent()
    }

    private fun onAuth(fake: FakeVendor) {
        fake.on(
            "POST",
            "/auth/action/init",
            Reply(200, """{"challenge":"Y2hhbGxlbmdl","challengeIdentifier":"ch-1","allowCredentials":{}}"""),
        )
        fake.on("POST", "/auth/action", Reply(200, """{"userAction":"ua-token"}"""))
    }

    private companion object {
        const val WALLET = "wa-5d1c2-e7f9a-3b4c6d8e0f1a2b3c"
        const val TOKEN = "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238"
        const val TO = "0x8ba1f109551bd432803012645ac136ddd64dba72"
        const val MINT = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
        const val SOL_TO = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"
        const val HASH = "0x9e2c4a6b8d0f1e3c5a7b9d1f3e5c7a9b1d3f5e7c9a1b3d5f7e9c1a3b5d7f9e1c"
        const val AT1 = "2026-12-12T01:00:02.000Z"
        const val AT2 = "2026-12-12T01:03:10.000Z"
    }
}
