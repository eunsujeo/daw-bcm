package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.common.testing.LeaseClock
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.FillLease
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.context.TestConfiguration
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.context.annotation.Primary
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.time.Duration

/**
 * backfill(account.md 3.5절) — 설정 composition은 Ethereum × USDC·KRWK, Base × USDC, Solana × USDC. 재고를 다 채운 뒤
 * [Db.forget]으로 그 조합 없이 만든 재고처럼 되돌리고(설정 composition에 나중에 더한 조합) 한 실행을 돌린다.
 */
@SpringBootTest
@Import(TestDatabase::class, BackfillTest.Vendor::class)
class BackfillTest(@Autowired private val runner: StockFillRunner) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        @Primary
        fun fakeWalletPort(): WalletPort = WALLETS

        @Bean
        @Primary
        fun shiftedLease(jdbc: JdbcClient): FillLease = LeaseClock.lease(jdbc)
    }

    @BeforeEach
    fun fillThree() {
        WALLETS.reset()
        LeaseClock.shift = Duration.ZERO
        Db.emptyFill()
        runner.run() // bulk 시작
        runner.run()
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY").hasSize(3)
        WALLETS.reset()
    }

    private fun key(stockNo: Int, kind: String = "EVM_KEY") = Db.strings(
        "SELECT vndr_ref FROM bcm_acnt_rsrc_m WHERE stck_no = $stockNo AND rsrc_knd_cd = '$kind'",
    ).single()!!

    private fun assets(network: String, symbol: String) = Db.strings(
        "SELECT stck_no::text FROM bcm_ast_rsrc_m WHERE ntwk_cd = '$network' AND tkn_smbl = '$symbol' ORDER BY stck_no",
    )

    @Test
    fun `READY 재고 — 새 네트워크는 재고 키로 CREATE, 지갑 있는 네트워크는 자산 행만, public asset이 빠진 재고 먼저, 다 채우면 올림`() {
        // 재고 3은 public인 Base/USDC가 빠짐, 재고 1은 public이 아닌 Solana/USDC가 빠짐
        Db.forget("BASE_SEPOLIA", null, "3")
        Db.forget("SOLANA_DEVNET", null, "1", closePublic = true)
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        val before = Db.count("SELECT max(call_id) FROM bcm_vndr_call_l")

        runner.run()

        // 재고 번호와 거꾸로 — public asset이 빠진 READY 재고가 먼저
        assertThat(WALLETS.creates.map { it.keyRef to it.network })
            .containsExactly(key(3) to "BASE_SEPOLIA", key(1, "SOLANA_KEY") to "SOLANA_DEVNET")
        assertThat(
            Db.strings(
                """
                SELECT stck_no || ' ' || call_knd_cd || ' ' || ntwk_cd || ' ' || coalesce(tkn_smbl, '-') || ' ' || rslt_dvcd
                FROM bcm_vndr_call_l WHERE call_id > $before ORDER BY call_id
                """.trimIndent(),
            ),
        ).containsExactly("3 CREATE BASE_SEPOLIA - DONE", "1 CREATE SOLANA_DEVNET - DONE")
        // 같은 EVM 키라 Base 주소가 Ethereum 주소와 같다
        assertThat(
            Db.count(
                """
                SELECT count(*) FROM bcm_ntwk_rsrc_m b JOIN bcm_ntwk_rsrc_m e USING (stck_no)
                WHERE b.ntwk_cd = 'BASE_SEPOLIA' AND e.ntwk_cd = 'ETHEREUM_SEPOLIA' AND b.wllt_addr = e.wllt_addr
                """.trimIndent(),
            ),
        ).isEqualTo(3)
        assertThat(assets("SOLANA_DEVNET", "USDC")).containsExactly("1", "2", "3")
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("1", "2", "3")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("1", "2", "3")
        // stock composition은 그대로 — 더한 조합은 자산 행으로만
        assertThat(Db.count("SELECT count(*) FROM bcm_stck_cmps_l WHERE tkn_smbl = 'KRWK'")).isZero()
        assertThat(Db.strings("SELECT ntwk_cd || '/' || tkn_smbl FROM bcm_pblc_ast_m ORDER BY 1"))
            .containsExactly(
                "BASE_SEPOLIA/USDC",
                "ETHEREUM_SEPOLIA/KRWK",
                "ETHEREUM_SEPOLIA/USDC",
                "SOLANA_DEVNET/USDC",
            )
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
        assertThat(Db.leaseToken()).isNull()

        runner.run()

        // 다 채운 뒤에는 부르지 않는다
        assertThat(WALLETS.creates).hasSize(2)
    }

    @Test
    fun `READY 재고 CREATE 실패·이미 있음 — 조회 없이 그 재고를 버리고 남은 조합도 하지 않음, 다른 재고는 이어 감`() {
        Db.forget("BASE_SEPOLIA", null, "1, 2, 3")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        WALLETS.createReplies += { VendorReply.Failed(null, "응답 없음") }
        WALLETS.createReplies += { VendorReply.AlreadyExists(VendorResponse(409, "{}".toByteArray())) }

        runner.run()

        assertThat(WALLETS.creates).hasSize(3)
        assertThat(Db.strings("SELECT stck_no || ' ' || stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("1 DISCARDED", "2 DISCARDED", "3 READY")
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_call_l WHERE call_knd_cd = 'EXIST_FIND'")).isZero()
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("3")
        // 버린 재고는 세지 않아 Ethereum/KRWK가 오른다
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m WHERE tkn_smbl = 'KRWK'")).isOne()
    }

    @Test
    fun `만료 1분 전 경계 — 남은 backfill(자산 행만 넣기 포함)을 건너뛰고 마무리·해제`() {
        // 재고 1의 Base 만들기 뒤 경계 — 다음 일은 벤더 호출 없는 자산 행 넣기
        Db.forget("BASE_SEPOLIA", null, "1")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        WALLETS.createReplies += {
            LeaseClock.shift = LeaseClock.shift.plusMinutes(4)
            null
        }

        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("1", "2", "3")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).isEmpty()
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m WHERE tkn_smbl = 'KRWK'")).isZero()
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `backfill 429 — 남은 backfill 없이 대기, 대기 뒤 이어 채움`() {
        Db.forget("BASE_SEPOLIA", null, "1, 2")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        WALLETS.createReplies += { VendorReply.RateLimited(VendorResponse(429, "{}".toByteArray()), 30) }

        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).isEmpty()
        assertThat(Db.leaseSecondsLeft()).isEqualTo(30)

        Db.expireLease()
        runner.run()

        assertThat(WALLETS.creates).hasSize(3)
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("1", "2", "3")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("1", "2", "3")
    }

    @Test
    fun `그 네트워크의 키가 재고에 없음 — 만들지 않음(경보), 다른 조합은 이어 감`() {
        Db.forget("SOLANA_DEVNET", null, "2")
        Db.owner("DELETE FROM bcm_acnt_rsrc_m WHERE stck_no = 2 AND rsrc_knd_cd = 'SOLANA_KEY'")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)

        runner.run()

        assertThat(WALLETS.creates).isEmpty()
        assertThat(assets("SOLANA_DEVNET", "USDC")).containsExactly("1", "3")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("1", "2", "3")
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m WHERE tkn_smbl = 'KRWK'")).isOne()
    }

    @Test
    fun `ASSIGNED 재고 — 지갑 있는 네트워크의 자산 행만 넣고, 새 네트워크 지갑은 만들지 않음`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        Db.owner("UPDATE bcm_stck_m SET stck_stcd = 'ASSIGNED' WHERE stck_no = 1")

        runner.run()

        assertThat(WALLETS.creates).isEmpty()
        assertThat(
            Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"),
        ).isZero()
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("2", "3")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("1", "2", "3")
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `CREATE를 보낸 뒤 반영 전에 연결된 READY 재고 — 지갑을 넣지 않고 FAILED만, 버리지 않음`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        WALLETS.createReplies += {
            Db.owner("UPDATE bcm_stck_m SET stck_stcd = 'ASSIGNED' WHERE stck_no = 1")
            null
        }
        val before = Db.count("SELECT max(call_id) FROM bcm_vndr_call_l")

        runner.run()

        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_id > $before"),
        ).containsExactly("FAILED")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m WHERE stck_no = 1")).containsExactly("ASSIGNED")
        assertThat(
            Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"),
        ).isZero()
    }

    @Test
    fun `앞 lease의 결과 없는 backfill CREATE — 저장된 완료면 지갑과 자산 행, 응답이 없으면 READY 재고를 버리고 새로 보내지 않음`() {
        Db.forget("BASE_SEPOLIA", null, "1, 2")
        val done = openCreate(1)
        Db.owner(
            "INSERT INTO bcm_vndr_rsp_l (call_id, http_status, rsp_body, lease_tkn, rcv_dttm) " +
                "VALUES ($done, 200, convert_to('{}', 'UTF8'), 'old', now())",
        )
        val lost = openCreate(2)

        runner.run()

        assertThat(WALLETS.creates).isEmpty()
        assertThat(
            Db.strings(
                "SELECT call_id || ' ' || rslt_dvcd FROM bcm_vndr_call_l WHERE call_id IN ($done, $lost) ORDER BY call_id",
            ),
        )
            .containsExactly("$done DONE", "$lost FAILED")
        assertThat(Db.strings("SELECT vndr_ref FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"))
            .containsExactly("wa-${key(1)}-BASE_SEPOLIA")
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("1", "3")
        assertThat(Db.strings("SELECT stck_no || ' ' || stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("1 READY", "2 DISCARDED", "3 READY")
    }

    // 앞 lease가 적어 두고 반영 전에 멈춘 CREATE 호출 행
    private fun openCreate(stockNo: Int): Long {
        val request = """{"network":"BASE_SEPOLIA","signingKey":{"id":"${key(stockNo)}"}}"""
        Db.owner(
            """
            INSERT INTO bcm_vndr_call_l (call_knd_cd, stck_no, ntwk_cd, req_body, req_dttm)
            VALUES ('CREATE', $stockNo, 'BASE_SEPOLIA', convert_to('$request', 'UTF8'), now())
            """.trimIndent(),
        )
        return Db.count("SELECT max(call_id) FROM bcm_vndr_call_l")
    }

    companion object {
        val WALLETS = FakeWallets()

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
            mapOf(
                "bcm.composition[1].network" to "ETHEREUM_SEPOLIA",
                "bcm.composition[1].symbol" to "KRWK",
                "bcm.composition[2].network" to "BASE_SEPOLIA",
                "bcm.composition[2].symbol" to "USDC",
                "bcm.composition[3].network" to "SOLANA_DEVNET",
                "bcm.composition[3].symbol" to "USDC",
                // 한 라운드(3)로 목표에 닿고, 재고를 연결해도(READY 2) 기준 위·이어 채우기 아님 — 새 라운드를 넣지 않게
                "bcm.fill-target-count" to "3",
                "bcm.fill-round-max" to "4",
                "bcm.fill-start-percent" to "25",
                "bcm.fill-check-interval" to "PT1H",
            ).forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
