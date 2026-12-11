package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.port.BulkStartTarget
import com.whatto.bcm.account.port.CreateTarget
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.provider.account.FakeVendor
import com.whatto.bcm.provider.account.FakeVendor.Reply
import com.whatto.bcm.provider.account.dfns.DfnsWalletPort
import com.whatto.bcm.provider.account.local.LocalWalletPort
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.context.TestConfiguration
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.context.annotation.Primary
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.time.Duration
import java.util.Base64

/** 실제 어댑터(로컬·Dfns)로 한 라운드를 `READY`·public asset까지 — 벤더는 가짜 HTTP 서버. */
@SpringBootTest
@Import(TestDatabase::class, AdapterFillTest.Vendor::class)
class AdapterFillTest(@Autowired private val runner: StockFillRunner) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        @Primary
        fun switchedWalletPort(): WalletPort = SWITCH
    }

    private val vendor = FakeVendor()

    @BeforeEach
    fun empty() = Db.emptyFill()

    @AfterEach
    fun close() = vendor.close()

    @Test
    fun `로컬 어댑터 — bulk 둘·목록·Base 만들기 셋으로 READY 셋`() {
        SWITCH.target = LocalWalletPort(vendor.baseUrl, Duration.ofSeconds(5))
        vendor.on("POST", "/wallets/bulk", Reply(200, """{"id":"lb_evm"}"""), Reply(200, """{"id":"lb_sol"}"""))
        listOf("lb_evm", "lb_sol").forEach {
            vendor.on("GET", "/wallets/bulk/$it", Reply(200, """{"status":"Completed","masterKeyId":"mk-$it"}"""))
        }
        vendor.on(
            "GET",
            "/wallets/bulk/lb_evm/wallets",
            Reply(200, page("lb_evm", "ETHEREUM_SEPOLIA", "bcm-r1-evm-", false)),
        )
        vendor.on(
            "GET",
            "/wallets/bulk/lb_sol/wallets",
            Reply(200, page("lb_sol", "SOLANA_DEVNET", "bcm-r1-sol-", false)),
        )
        vendor.on(
            "POST",
            "/wallets",
            *(0..2).map {
                Reply(200, wallet("lb_evm", it, "BASE_SEPOLIA", "base", false))
            }.toTypedArray(),
        )

        runner.run()
        runner.run()

        assertReady()
        assertThat(
            vendor.calls("POST", "/wallets").map {
                Regex(""""signingKey":\{"id":"([^"]+)"""").find(it.text)?.groupValues?.get(1)
            },
        )
            .containsExactly("key-lb_evm-0", "key-lb_evm-1", "key-lb_evm-2")
    }

    @Test
    fun `Dfns 어댑터 — 서명 단계를 거쳐 bulk 둘·목록·Base 만들기 셋으로 READY 셋`() {
        SWITCH.target = DfnsWalletPort.fromSecrets(
            vendor.baseUrl,
            "test-token",
            "cr-test",
            Base64.getEncoder().encodeToString(ByteArray(32) { it.toByte() }),
            Duration.ofSeconds(5),
        )
        vendor.on(
            "POST",
            "/auth/action/init",
            Reply(200, """{"challenge":"Y2hhbGxlbmdl","challengeIdentifier":"ch-1","allowCredentials":{}}"""),
        )
        vendor.on("POST", "/auth/action", Reply(200, """{"userAction":"ua-token"}"""))
        vendor.on(
            "POST",
            "/wallets/bulk-create",
            Reply(200, """{"id":"bwj-evm"}"""),
            Reply(202, """{"id":"bwj-sol"}"""),
        )
        listOf("bwj-evm", "bwj-sol").forEach {
            vendor.on(
                "GET",
                "/wallets/bulk-create/$it",
                Reply(200, """{"status":"Completed","masterKeyId":"mk-$it"}"""),
            )
        }
        vendor.on(
            "GET",
            "/wallets/bulk-create/bwj-evm/wallets",
            Reply(200, page("bwj-evm", "EthereumSepolia", "bcm-r1-evm-", true)),
        )
        vendor.on(
            "GET",
            "/wallets/bulk-create/bwj-sol/wallets",
            Reply(200, page("bwj-sol", "SolanaDevnet", "bcm-r1-sol-", true)),
        )
        vendor.on(
            "POST",
            "/wallets",
            *(0..2).map {
                Reply(200, wallet("bwj-evm", it, "BaseSepolia", "base", true))
            }.toTypedArray(),
        )

        runner.run()
        runner.run()

        assertReady()
        // 적어 두는 호출(bulk 시작 둘·만들기 셋)마다 서명 단계
        assertThat(vendor.calls("POST", "/auth/action")).hasSize(5)
    }

    @Test
    fun `bcm_provider로 어댑터를 고르고, Dfns 비밀 값이 비거나 틀리면 만들지 않는다`() {
        val local = VendorProperties("local", "http://127.0.0.1:1", Duration.ofSeconds(5))
        val dfns = local.copy(
            provider = "dfns",
            dfns = VendorProperties.Dfns("t", "cr", Base64.getEncoder().encodeToString(ByteArray(32))),
        )

        assertThat(walletPortFor(local)).isInstanceOf(LocalWalletPort::class.java)
        assertThat(walletPortFor(dfns)).isInstanceOf(DfnsWalletPort::class.java)
        assertThatThrownBy {
            walletPortFor(dfns.copy(dfns = dfns.dfns.copy(authToken = "")))
        }.hasMessageContaining("비었다")
        assertThatThrownBy {
            walletPortFor(dfns.copy(dfns = dfns.dfns.copy(privateKey = "AAAA")))
        }.hasMessageContaining("32바이트")
        assertThatThrownBy { walletPortFor(local.copy(provider = "fireblocks")) }.hasMessageContaining("fireblocks")
    }

    private fun assertReady() {
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY").hasSize(3)
        assertThat(Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m")).isEqualTo(9)
        assertThat(Db.strings("SELECT ntwk_cd || '/' || tkn_smbl FROM bcm_pblc_ast_m ORDER BY 1"))
            .containsExactly("BASE_SEPOLIA/USDC", "ETHEREUM_SEPOLIA/USDC", "SOLANA_DEVNET/USDC")
        assertThat(Db.leaseToken()).isNull()
    }

    private fun page(job: String, network: String, prefix: String, dfns: Boolean) =
        """{"items":[${(0..2).joinToString(",") {
            wallet(job, it, network, prefix + it, dfns)
        }}],"nextPageToken":null}"""

    // 같은 키의 Ethereum·Base는 같은 주소, Solana는 base58 32바이트
    private fun wallet(job: String, seq: Int, network: String, name: String, dfns: Boolean): String {
        val key = "key-$job-$seq"
        val address = FakeWallets.address(if (network.uppercase().startsWith("SOL")) "SOLANA" else "EVM", key)
        val curve = if (dfns) ""","scheme":"ECDSA","curve":"secp256k1"""" else ""
        return """{"id":"wa-$job-$seq-$name","network":"$network","signingKey":{"id":"$key"$curve},""" +
            """"address":"$address","name":"$name"}"""
    }

    companion object {
        val SWITCH = SwitchPort()

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            Db.fillSettings(registry)
        }
    }
}

/** 시험마다 바꿔 끼우는 어댑터. */
class SwitchPort : WalletPort {
    // 기동 검사(네트워크 대응)용 기본값 — 시험마다 바꿔 끼운다
    var target: WalletPort = LocalWalletPort("http://127.0.0.1:1", Duration.ofSeconds(1))
    private val port get() = target

    // 기동 검사가 어댑터를 끼우기 전에 읽는다 — 두 어댑터 상한(1,000·1,000,000)의 작은 쪽
    override val bulkMaxCount = 1000

    override fun bulkJobs(networks: Set<String>) = port.bulkJobs(networks)

    override fun bulkStartRequest(target: BulkStartTarget) = port.bulkStartRequest(target)

    override fun startBulk(target: BulkStartTarget, request: ByteArray) = port.startBulk(target, request)

    override fun bulkStatus(jobId: String) = port.bulkStatus(jobId)

    override fun bulkWalletsRequest(jobId: String) = port.bulkWalletsRequest(jobId)

    override fun bulkWalletsPage(jobId: String, pageToken: String?) = port.bulkWalletsPage(jobId, pageToken)

    override fun createRequest(target: CreateTarget) = port.createRequest(target)

    override fun create(target: CreateTarget, request: ByteArray) = port.create(target, request)

    override fun readBulkStart(response: VendorResponse) = port.readBulkStart(response)

    override fun readCreate(target: CreateTarget, response: VendorResponse) = port.readCreate(target, response)

    override fun existFindRequest(target: CreateTarget, alreadyExists: VendorResponse) =
        port.existFindRequest(target, alreadyExists)

    override fun existFindPage(target: CreateTarget, alreadyExists: VendorResponse, pageToken: String?) =
        port.existFindPage(target, alreadyExists, pageToken)
}
