package com.whatto.bcm.provider.transfer.local

import com.whatto.bcm.common.usecase.Asset
import com.whatto.bcm.provider.account.FakeVendor
import com.whatto.bcm.provider.account.FakeVendor.Reply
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

class LocalTransferPortTest {
    private val vendor = FakeVendor()
    private val port = LocalTransferPort(vendor.baseUrl, Duration.ofSeconds(2))

    private val usdc = Asset("ETHEREUM_SEPOLIA", "USDC", 6, TOKEN)
    private val target = SendTarget("trf_1-a1", usdc, WALLET, TO, BigDecimal("1.5"))
    private val path = "/wallets/$WALLET/transfers"

    @AfterEach
    fun stop() = vendor.close()

    @Test
    fun `찾기는 저장한 요청을 같은 벤더 요청 키로 다시 보내는 것 — 정지 중에는 찾지 않게 알린다`() {
        assertThat(port.findResends).isTrue()
    }

    @Test
    fun `요청은 토큰 계약·받는 주소·최소 단위 금액·벤더 요청 키, 같은 대상이면 같은 바이트`() {
        val request = port.request(target)

        assertThat(String(request)).isEqualTo(
            """{"token":"$TOKEN","to":"$TO","amount":"1500000","externalId":"trf_1-a1"}""",
        )
        assertThat(port.request(target.copy(amount = BigDecimal("1.500000")))).isEqualTo(request)
        assertThatThrownBy { port.request(target.copy(amount = BigDecimal("0.0000001"))) }
            .isInstanceOf(ArithmeticException::class.java)
        assertThatThrownBy { port.request(target.copy(asset = usdc.copy(network = "TRON_NILE"))) }
            .hasMessageContaining("TRON_NILE")
        assertThatThrownBy { port.request(target.copy(amount = BigDecimal.ZERO)) }.hasMessageContaining("0보다")
        assertThatThrownBy { port.request(target.copy(amount = BigDecimal("-1"))) }.hasMessageContaining("0보다")
        assertThatThrownBy { port.request(target.copy(fromWallet = "../x")) }.hasMessageContaining("벤더 지갑 id")
    }

    @Test
    fun `Solana — mint·base58 주소 그대로, 최소 단위 금액, 받는 쪽 토큰 계정 만들기`() {
        val solUsdc = Asset("SOLANA_DEVNET", "USDC", 6, MINT)
        val solTarget = SendTarget("trf_9-a1", solUsdc, WALLET, SOL_TO, BigDecimal("0.01"))

        assertThat(String(port.request(solTarget))).isEqualTo(
            """{"token":"$MINT","to":"$SOL_TO","amount":"10000","externalId":"trf_9-a1","createDestinationAccount":true}""",
        )
    }

    @Test
    fun `Solana 응답 대조 — 토큰 계정 만들기 칸까지 되돌려 줘야 같은 송금`() {
        val solTarget =
            SendTarget("trf_1-a1", Asset("SOLANA_DEVNET", "USDC", 6, MINT), WALLET, SOL_TO, BigDecimal("0.01"))
        fun sol(extra: String) = transfer(token = MINT, to = SOL_TO, amount = "10000")
            .replace(""""externalId": "trf_1-a1"}""", """"externalId": "trf_1-a1"$extra}""")
            .replace(""""network": "ETHEREUM_SEPOLIA"""", """"network": "SOLANA_DEVNET"""")
        vendor.on("POST", path, Reply(200, sol(""", "createDestinationAccount": true""")), Reply(200, sol("")))
        val request = port.request(solTarget)

        assertThat(port.submit(solTarget, request)).isInstanceOf(SubmitReply.Created::class.java)
        assertThat(port.submit(solTarget, request)).isInstanceOf(SubmitReply.Unknown::class.java)
    }

    @Test
    fun `제출 200이고 응답 칸이 같으면 만들어짐, 다르거나 거절·응답 없음은 모름`() {
        val request = port.request(target)
        vendor.on(
            "POST",
            path,
            Reply(200, transfer()),
            Reply(200, transfer(amount = "1500001")),
            Reply(200, transfer(walletId = "wa_other")),
            Reply(400, """{"error":"InvalidRequest","message":"x"}"""),
            Reply(500, "oops"),
            Reply(200, transfer(), delayMillis = 3000),
            Reply(200, "not json"),
            Reply(200, transfer().replace(""""externalId": "trf_1-a1"}""", """"externalId": "trf_1-a1", "x": "1"}""")),
            Reply(200, transfer(id = "xfr/1")),
            Reply(200, transfer(status = "Confirmed", confirmed = "\"2026-12-12T01:00:05.123Z\"")),
        )

        val created = port.submit(target, request)
        val others = (1..8).map { port.submit(target, request) }
        val resent = port.submit(target, request)

        assertThat(created).isInstanceOfSatisfying(SubmitReply.Created::class.java) {
            assertThat(it.vendorTransferId).isEqualTo("xfr_1")
            assertThat(it.vendorStatus).isEqualTo("Broadcasted")
            assertThat(it.response.httpStatus).isEqualTo(200)
        }
        assertThat(others).allSatisfy { assertThat(it).isInstanceOf(SubmitReply.Unknown::class.java) }
        assertThat((others[3] as SubmitReply.Unknown).response!!.httpStatus).isEqualTo(500)
        assertThat((others[4] as SubmitReply.Unknown).response).isNull()
        // 같은 키로 다시 보낸 제출이 이미 확정된 처음 송금을 돌려줘도 만들어짐
        assertThat(resent).isInstanceOfSatisfying(SubmitReply.Created::class.java) {
            assertThat(it.vendorStatus).isEqualTo("Confirmed")
        }
        assertThat(vendor.calls("POST", path).first().body).isEqualTo(request)
        assertThatThrownBy { port.submit(target.copy(requestKey = "trf_1-a2"), request) }
            .hasMessageContaining("다른 대상")
    }

    @Test
    fun `상태 — Broadcasted는 체인에 나감, Confirmed는 확정, 시각은 벤더 시각`() {
        vendor.on(
            "GET",
            "$path/xfr_1",
            Reply(200, transfer()),
            Reply(200, transfer(status = "Confirmed", confirmed = "\"2026-12-12T01:00:05.123Z\"")),
        )

        val pending = port.status(target, "xfr_1")
        val finalized = port.status(target, "xfr_1")

        assertThat(pending).isInstanceOfSatisfying(StatusReply.Pending::class.java) {
            assertThat(it.txHash).isEqualTo(HASH)
            assertThat(it.at).isEqualTo(Instant.parse("2026-12-12T01:00:00.123Z"))
            assertThat(it.vendorStatus).isEqualTo("Broadcasted")
        }
        assertThat(finalized).isInstanceOfSatisfying(StatusReply.Finalized::class.java) {
            assertThat(it.txHash).isEqualTo(HASH)
            assertThat(it.at).isEqualTo(Instant.parse("2026-12-12T01:00:05.123Z"))
        }
    }

    @Test
    fun `상태 — 다시 읽기 실패는 다음 차례, 모르는 상태·칸 없음·다른 송금은 보류`() {
        vendor.on(
            "GET",
            "$path/xfr_1",
            Reply(404, """{"error":"TransferNotFound"}"""),
            Reply(429, """{"error":"RateLimited"}"""),
            Reply(503, ""),
            Reply(200, transfer(status = "Failed")),
            Reply(200, transfer(status = "Confirmed")),
            Reply(200, transfer().replace(""""txHash": "$HASH"""", """"txHash": null""")),
            Reply(200, transfer(id = "xfr_2")),
            Reply(200, transfer(token = TO)),
            Reply(200, "not json"),
            Reply(
                200,
                transfer().replace(""""dateBroadcasted": "2026-12-12T01:00:00.123Z"""", """"dateBroadcasted": null"""),
            ),
            Reply(200, transfer(), delayMillis = 3000),
        )

        val unavailable = (1..3).map { port.status(target, "xfr_1") }
        val held = (1..7).map { port.status(target, "xfr_1") }
        val noResponse = port.status(target, "xfr_1")

        assertThat(unavailable).allSatisfy { assertThat(it).isInstanceOf(StatusReply.Unavailable::class.java) }
        assertThat(held).allSatisfy {
            assertThat(it).isInstanceOfSatisfying(StatusReply.Hold::class.java) { hold ->
                assertThat(hold.reason).isEqualTo(VendorHoldReason.UNJUDGEABLE_RESPONSE)
            }
        }
        assertThat((held[0] as StatusReply.Hold).vendorStatus).isEqualTo("Failed")
        assertThat((held[6] as StatusReply.Hold).vendorStatus).isEqualTo("Broadcasted")
        assertThat(noResponse).isEqualTo(StatusReply.Unavailable(null))
        assertThatThrownBy { port.status(target, "../x") }.hasMessageContaining("벤더 송금 id")
    }

    @Test
    fun `찾기 — 같은 요청을 다시 보내 응답 칸이 같은 하나, 잠시 불가는 다시, 409·다른 칸·4xx는 없음`() {
        val request = port.request(target)
        vendor.on(
            "POST",
            path,
            Reply(200, transfer(status = "Confirmed", confirmed = "\"2026-12-12T01:00:05.123Z\"")),
            Reply(429, "", mapOf("Retry-After" to "7")),
            Reply(502, ""),
            Reply(409, """{"error":"DuplicateExternalId","message":"x","transferId":"xfr_1"}"""),
            Reply(200, transfer(to = TOKEN)),
            Reply(404, """{"error":"WalletNotFound"}"""),
            Reply(200, transfer(), delayMillis = 3000),
        )

        val found = port.find(target, request)
        val retries = (1..2).map { port.find(target, request) }
        val notFound = (1..3).map { port.find(target, request) }

        val noResponse = port.find(target, request)

        assertThat(found).isInstanceOfSatisfying(FindReply.Found::class.java) {
            assertThat(it.vendorTransferId).isEqualTo("xfr_1")
            assertThat(it.vendorStatus).isEqualTo("Confirmed")
        }
        assertThat(noResponse).isEqualTo(FindReply.Retry(null, null))
        assertThat((retries[0] as FindReply.Retry).retryAfterSeconds).isEqualTo(7)
        assertThat((retries[1] as FindReply.Retry).retryAfterSeconds).isNull()
        assertThat(notFound).allSatisfy { assertThat(it).isInstanceOf(FindReply.NotFound::class.java) }
        assertThat(vendor.calls("POST", path)).allSatisfy { assertThat(it.body).isEqualTo(request) }
    }

    private fun transfer(
        id: String = "xfr_1",
        walletId: String = WALLET,
        token: String = TOKEN,
        to: String = TO,
        amount: String = "1500000",
        status: String = "Broadcasted",
        confirmed: String = "null",
    ) = """
        {
          "id": "$id",
          "walletId": "$walletId",
          "network": "ETHEREUM_SEPOLIA",
          "requestBody": {"token": "$token", "to": "$to", "amount": "$amount", "externalId": "trf_1-a1"},
          "status": "$status",
          "txHash": "$HASH",
          "dateRequested": "2026-12-12T01:00:00.123Z",
          "dateBroadcasted": "2026-12-12T01:00:00.123Z",
          "dateConfirmed": $confirmed
        }
    """.trimIndent()

    private companion object {
        const val WALLET = "wa_5d1c2e7f9a3b4c6d8e0f1a2b3c4d5e6f"
        const val TOKEN = "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238"
        const val TO = "0x8ba1f109551bd432803012645ac136ddd64dba72"
        const val MINT = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
        const val SOL_TO = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"
        const val HASH = "0x9e2c4a6b8d0f1e3c5a7b9d1f3e5c7a9b1d3f5e7c9a1b3d5f7e9c1a3b5d7f9e1c"
    }
}
