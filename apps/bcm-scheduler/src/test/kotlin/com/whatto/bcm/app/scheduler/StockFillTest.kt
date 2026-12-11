package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.BulkStatus
import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.WalletPort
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
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource

/** 재고 채우기 한 실행(account.md 3.1·3.2절) — 메모리 벤더([FakeWallets])와 시험 DB로. */
@SpringBootTest
@Import(TestDatabase::class, StockFillTest.Vendor::class)
class StockFillTest(@Autowired private val runner: StockFillRunner, @Autowired private val lease: FillLease) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        @Primary
        fun fakeWalletPort(): WalletPort = WALLETS
    }

    @BeforeEach
    fun empty() {
        WALLETS.reset()
        Db.emptyFill()
    }

    @Test
    fun `한 라운드 — 넣기·bulk 시작, 다음 주기에 결과 맞추기·Base 만들기·READY·public asset, 그 뒤 목표까지 이어 채운다`() {
        runner.run()
        val afterStart = Db.strings("SELECT stck_stcd FROM bcm_stck_m")
        val callsAfterStart = Db.strings("SELECT call_knd_cd FROM bcm_vndr_call_l")
        runner.run()

        assertThat(afterStart).containsOnly("PENDING").hasSize(3)
        assertThat(callsAfterStart).containsExactly("BULK_START", "BULK_START")

        assertThat(
            Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"),
        ).containsExactly("READY", "READY", "READY")
        assertThat(
            Db.strings(
                "SELECT nm_prfx || ' ' || vndr_job_id || ' ' || vndr_mstr_key_ref FROM bcm_stck_bat_m ORDER BY bat_id",
            ),
        )
            .containsExactly("bcm-r1-evm- job-1 mk-job-1", "bcm-r1-sol- job-2 mk-job-2")
        assertThat(WALLETS.starts.map { it.count }).containsExactly(3, 3)
        assertThat(
            Db.strings("SELECT call_knd_cd || ' ' || coalesce(rslt_dvcd, '-') FROM bcm_vndr_call_l ORDER BY call_id"),
        )
            .containsExactly(
                "BULK_START -",
                "BULK_START -",
                "BULK_FIND -",
                "BULK_FIND -",
                "CREATE DONE",
                "CREATE DONE",
                "CREATE DONE",
            )
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_rsp_l")).isEqualTo(7)
        // 같은 EVM 키 — Ethereum·Base 주소가 같고 소문자로 저장
        assertThat(
            Db.strings(
                "SELECT count(DISTINCT wllt_addr)::text FROM bcm_ntwk_rsrc_m WHERE ntwk_cd <> 'SOLANA_DEVNET' GROUP BY stck_no",
            ),
        )
            .containsOnly("1")
        assertThat(
            Db.count(
                "SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE wllt_addr <> lower(wllt_addr) AND ntwk_cd <> 'SOLANA_DEVNET'",
            ),
        )
            .isZero()
        assertThat(Db.count("SELECT count(*) FROM bcm_ast_rsrc_m")).isEqualTo(9)
        assertThat(Db.strings("SELECT ntwk_cd || '/' || tkn_smbl FROM bcm_pblc_ast_m ORDER BY 1"))
            .containsExactly("BASE_SEPOLIA/USDC", "ETHEREUM_SEPOLIA/USDC", "SOLANA_DEVNET/USDC")
        assertThat(Db.leaseToken()).isNull()

        repeat(3) { runner.run() }

        // 직전 라운드가 라운드 최대 수(3)라 기준(25%)과 상관없이 목표(4)까지 — 그 뒤는 목표에 닿아 넣지 않음
        assertThat(Db.strings("SELECT rnd_no || ':' || count(*) FROM bcm_stck_m GROUP BY rnd_no ORDER BY rnd_no"))
            .containsExactly("1:3", "2:1")
        assertThat(Db.count("SELECT count(*) FROM bcm_stck_m WHERE stck_stcd = 'READY'")).isEqualTo(4)
    }

    @Test
    fun `2단계 429 — 결과 FAILED·응답 기록, 재고 그대로, 남은 호출 멈추고 lease를 놓지 않고 대기, 대기 뒤 새 요청`() {
        WALLETS.createReplies += { VendorReply.RateLimited(VendorResponse(429, "{}".toByteArray()), 30) }

        runner.run() // bulk 시작
        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no")).containsOnly("PENDING")
        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsExactly("FAILED")
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_rsp_l WHERE http_status = 429")).isEqualTo(1)
        assertThat(Db.leaseSecondsLeft()).isEqualTo(30)

        Db.expireLease()
        runner.run()

        assertThat(WALLETS.creates).hasSize(4)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
    }

    @Test
    fun `2단계 이미 있음·그 밖 실패·주소 이상 — 결과 FAILED, 그 재고만 버림`() {
        WALLETS.createReplies += { VendorReply.AlreadyExists(VendorResponse(409, "{}".toByteArray())) }
        WALLETS.createReplies += { VendorReply.Failed(null, "응답 없음") }
        WALLETS.createReplies += { VendorReply.Done(FakeWallets.ok("{}"), WALLETS.wallet(it, "0x12")) }

        runner.run() // bulk 시작
        runner.run()

        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no")).containsOnly("DISCARDED")
        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsOnly("FAILED")
        assertThat(
            Db.count(
                "SELECT count(*) FROM bcm_vndr_rsp_l r JOIN bcm_vndr_call_l c USING (call_id) WHERE c.call_knd_cd = 'CREATE'",
            ),
        )
            .isEqualTo(2)
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m")).isZero()
    }

    @Test
    fun `보내지 않음 한 번 — 같은 call 기록으로 다시 보내 완료`() {
        WALLETS.createReplies += { VendorReply.NotSent("서명 단계 응답 없음", false, null) }

        runner.run() // bulk 시작
        runner.run()

        assertThat(WALLETS.creates).hasSize(4)
        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsOnly("DONE").hasSize(3)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
    }

    @Test
    fun `CREATE를 끝내 못 보냄 — 결과 FAILED(응답 기록 없음)·재고 그대로·남은 호출 멈춤, 다음 lease 때 새 요청`() {
        repeat(2) { WALLETS.createReplies += { VendorReply.NotSent("서명 거절", false, null) } }

        runner.run() // bulk 시작
        runner.run()

        assertThat(WALLETS.creates).hasSize(2)
        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsExactly("FAILED")
        assertThat(
            Db.count(
                "SELECT count(*) FROM bcm_vndr_rsp_l r JOIN bcm_vndr_call_l c USING (call_id) WHERE c.call_knd_cd = 'CREATE'",
            ),
        )
            .isZero()
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("PENDING")
        assertThat(Db.leaseToken()).isNull()

        runner.run()

        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
    }

    @Test
    fun `인증 단계 429로 끝내 못 보냄 — 같은 트랜잭션에서 FAILED와 lease 대기`() {
        repeat(2) { WALLETS.createReplies += { VendorReply.NotSent("서명 단계 429", true, 0) } }

        runner.run() // bulk 시작
        runner.run()

        // 첫 429(0초)는 기다리고 다시 보냄 — 다시 받은 429도 0초라 놓지 않고 대기(만료 = 지금)
        assertThat(WALLETS.creates).hasSize(2)
        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsExactly("FAILED")
        assertThat(Db.leaseToken()).isNotNull()
    }

    @Test
    fun `bulk 시작을 끝내 못 보냄 — call 기록만 남고 다음 실행은 다시 보내지 않는다(job id 없음 — 사람 처리)`() {
        repeat(2) { WALLETS.startReplies += { VendorReply.NotSent("서명 거절", false, null) } }

        runner.run()
        runner.run()

        // 첫 실행: EVM 시작 두 번(같은 call 기록) 뒤 멈춤. 다음 실행: EVM은 job id 없음 — 다시 보내지 않고, Solana는 처음 보냄
        assertThat(WALLETS.starts.map { it.job.kind }).containsExactly("EVM", "EVM", "SOLANA")
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_call_l WHERE call_knd_cd = 'BULK_START'")).isEqualTo(2)
        assertThat(
            Db.strings("SELECT coalesce(vndr_job_id, '-') FROM bcm_stck_bat_m ORDER BY bat_id"),
        ).containsExactly("-", "job-1")
        assertThat(Db.count("SELECT count(*) FROM bcm_stck_rnd_m")).isEqualTo(1)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("PENDING")
    }

    @Test
    fun `bulk 결과에 없는 이름의 재고는 PENDING으로 남고, 남은 동안 새 라운드를 넣지 않는다`() {
        WALLETS.hiddenNames += "bcm-r1-sol-1"
        WALLETS.pageSize = 2

        runner.run()
        runner.run()

        assertThat(Db.strings("SELECT rnd_seq || ' ' || stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("0 READY", "1 PENDING", "2 READY")
        assertThat(
            Db.count(
                "SELECT count(*) FROM bcm_vndr_rsp_l r JOIN bcm_vndr_call_l c USING (call_id) WHERE c.call_knd_cd = 'BULK_FIND'",
            ),
        )
            .isEqualTo(3)
        assertThat(Db.count("SELECT count(*) FROM bcm_stck_rnd_m")).isEqualTo(1)
    }

    @Test
    fun `job이 아직 도는 중이면 다음 주기에, 목록을 끝까지 읽지 못하면 아무것도 적지 않는다`() {
        WALLETS.statusReplies +=
            { VendorReply.Done(FakeWallets.ok("{}"), BulkStatus(BulkState.RUNNING, null, "Pending")) }
        WALLETS.pageReplies += { _, _ -> VendorReply.Failed(null, "응답 없음") }
        runner.run() // bulk 시작

        runner.run()

        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_call_l WHERE call_knd_cd = 'BULK_FIND'")).isZero()
        assertThat(Db.count("SELECT count(*) FROM bcm_acnt_rsrc_m")).isZero()

        runner.run()

        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
    }

    @Test
    fun `lease를 잃으면 응답 기록만 남기고 반영·마무리·놓기를 하지 않는다`() {
        WALLETS.createReplies += {
            Db.owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = 'other', lease_expr_dttm = now() + interval '5 minutes'")
            null
        }

        runner.run() // bulk 시작
        runner.run()

        assertThat(
            Db.strings("SELECT coalesce(rslt_dvcd, '-') FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsExactly("-")
        assertThat(
            Db.count(
                "SELECT count(*) FROM bcm_vndr_rsp_l r JOIN bcm_vndr_call_l c USING (call_id) WHERE c.call_knd_cd = 'CREATE'",
            ),
        )
            .isEqualTo(1)
        assertThat(Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE ntwk_cd = 'BASE_SEPOLIA'")).isZero()
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("PENDING")
        assertThat(Db.leaseToken()).isEqualTo("other")
    }

    @Test
    fun `남이 lease를 쥐고 있으면 아무것도 하지 않는다`() {
        val other = lease.tryAcquire()!!

        runner.run()

        assertThat(Db.count("SELECT count(*) FROM bcm_stck_rnd_m")).isZero()
        assertThat(Db.leaseToken()).isEqualTo(other.token)
    }

    companion object {
        val WALLETS = FakeWallets()

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            Db.fillSettings(registry)
        }
    }
}
