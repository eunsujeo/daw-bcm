package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.BulkStatus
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
import java.util.concurrent.CompletableFuture
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** 재고 채우기 한 실행(account.md 3.1·3.2절) — 메모리 벤더([FakeWallets])와 시험 DB로. */
@SpringBootTest
@Import(TestDatabase::class, StockFillTest.Vendor::class)
class StockFillTest(@Autowired private val runner: StockFillRunner, @Autowired private val lease: FillLease) {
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
    fun empty() {
        WALLETS.reset()
        LeaseClock.shift = Duration.ZERO
        Db.emptyFill()
    }

    /** 이 실행 안에서 lease를 잡은 지 4분이 지난 것으로 — 만료 1분 전 경계(account.md 5.10절). */
    private fun pastCallWindow() {
        LeaseClock.shift = LeaseClock.shift.plusMinutes(4)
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
    fun `READY가 기준보다 많고 이어 채우기도 아니면 넣지 않고, 기준 이하가 되면 넣는다`() {
        repeat(5) { runner.run() }
        // 라운드 1:3, 2:1로 READY 4 — 하나 빠져 READY 3(기준 25%인 1보다 많음), 직전 라운드 1(최대 3보다 적음)
        Db.owner("UPDATE bcm_stck_m SET stck_stcd = 'DISCARDED' WHERE stck_no = 1")

        runner.run()

        assertThat(Db.count("SELECT count(*) FROM bcm_stck_rnd_m")).isEqualTo(2)

        Db.owner("UPDATE bcm_stck_m SET stck_stcd = 'DISCARDED' WHERE stck_no IN (2, 3)")
        runner.run()

        // READY 1 = 기준(4의 25%) — 넣는 수 min(4 − 1, 3)
        assertThat(Db.strings("SELECT rnd_no || ':' || count(*) FROM bcm_stck_m GROUP BY rnd_no ORDER BY rnd_no"))
            .containsExactly("1:3", "2:1", "3:3")
    }

    @Test
    fun `1단계 결과 — 같은 이름 둘·네트워크 다름이면 그 재고만 PENDING, 나머지는 READY`() {
        WALLETS.listEdits["job-1"] = { list ->
            list += list[0].copy(ref = "wa-dup")
            list[1] = list[1].copy(network = "SOLANA_DEVNET")
        }

        runner.run()
        runner.run()

        assertThat(Db.strings("SELECT rnd_seq || ' ' || stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("0 PENDING", "1 PENDING", "2 READY")
        assertThat(keysBySeq()).containsExactly("0 SOLANA_KEY", "1 SOLANA_KEY", "2 EVM_KEY", "2 SOLANA_KEY")
        assertThat(WALLETS.creates).hasSize(1)
    }

    @Test
    fun `1단계 결과 — 키 겹침·주소 겹침·지갑 id 겹침·주소 이상이면 그 재고의 그 지갑만 넣지 않는다`() {
        WALLETS.listEdits["job-1"] = { list ->
            list[1] = list[1].copy(keyRef = list[0].keyRef)
            list[2] = list[2].copy(address = list[0].address!!.lowercase())
        }
        WALLETS.listEdits["job-2"] = { list ->
            list[0] = list[0].copy(address = "0OIl")
            list[1] = list[1].copy(ref = "wa-job-1-0")
        }

        runner.run()
        runner.run()

        assertThat(keysBySeq()).containsExactly("0 EVM_KEY", "2 SOLANA_KEY")
        assertThat(
            Db.strings(
                "SELECT s.rnd_seq || ' ' || r.ntwk_cd FROM bcm_stck_m s JOIN bcm_ntwk_rsrc_m r USING (stck_no) ORDER BY 1",
            ),
        ).containsExactly("0 ETHEREUM_SEPOLIA", "2 SOLANA_DEVNET")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("PENDING")
        assertThat(WALLETS.creates).isEmpty()
    }

    @Test
    fun `만료 1분 전을 넘으면 bulk 시작 call 기록을 적기 전에 멈추고 일반 해제한다`() {
        WALLETS.startReplies += {
            pastCallWindow()
            null
        }

        runner.run()

        assertThat(WALLETS.starts.map { it.job.kind }).containsExactly("EVM")
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_call_l WHERE call_knd_cd = 'BULK_START'")).isEqualTo(1)
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `만료 1분 전을 넘으면 읽던 목록을 버리고 아무것도 적지 않는다`() {
        WALLETS.pageSize = 2
        runner.run() // bulk 시작
        WALLETS.pageReplies += { _, _ ->
            pastCallWindow()
            null
        }

        runner.run()

        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_call_l WHERE call_knd_cd = 'BULK_FIND'")).isZero()
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_rsp_l")).isEqualTo(2)
        assertThat(Db.count("SELECT count(*) FROM bcm_acnt_rsrc_m")).isZero()
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `만료 1분 전을 넘으면 CREATE call 기록을 적기 전에 멈추고, 마무리(READY) 뒤 일반 해제한다`() {
        WALLETS.createReplies += {
            pastCallWindow()
            null
        }
        runner.run() // bulk 시작

        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
        assertThat(Db.count("SELECT count(*) FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'")).isEqualTo(1)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("READY", "PENDING", "PENDING")
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `반영이 깨지면 응답 기록은 따로 남고, 남은 호출을 멈춘 뒤 마무리(READY)·해제한다`() {
        WALLETS.createReplies += { null }
        WALLETS.createReplies += {
            Db.owner("REVOKE INSERT ON bcm_ast_rsrc_m FROM bcm_scheduler")
            null
        }
        runner.run() // bulk 시작

        try {
            runner.run()
        } finally {
            Db.owner("GRANT INSERT ON bcm_ast_rsrc_m TO bcm_scheduler")
        }

        assertThat(WALLETS.creates).hasSize(2)
        assertThat(
            Db.strings(
                """
                SELECT c.stck_no || ' ' || coalesce(c.rslt_dvcd, '-') || ' ' || count(r.call_id)
                FROM bcm_vndr_call_l c LEFT JOIN bcm_vndr_rsp_l r USING (call_id)
                WHERE c.call_knd_cd = 'CREATE' GROUP BY c.call_id ORDER BY c.call_id
                """.trimIndent(),
            ),
        ).containsExactly("1 DONE 1", "2 - 1")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("READY", "PENDING", "PENDING")
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `벤더 호출 중 인터럽트 — 마무리·해제를 하고 인터럽트 표시를 되살린다`() {
        WALLETS.createReplies += { null }
        WALLETS.createReplies += {
            Thread.currentThread().interrupt()
            throw InterruptedException()
        }
        runner.run() // bulk 시작

        runner.run()

        assertThat(Thread.interrupted()).isTrue()
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("READY", "PENDING", "PENDING")
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `보내지 않음 뒤 기다리다 인터럽트 — 다시 보내지 않고 끝내 못 보냄으로 FAILED·lease 대기`() {
        WALLETS.createReplies += {
            // 다음 sleep이 바로 인터럽트로 끝난다
            Thread.currentThread().interrupt()
            VendorReply.NotSent("서명 단계 429", true, 1)
        }
        runner.run() // bulk 시작

        runner.run()

        assertThat(Thread.interrupted()).isTrue()
        assertThat(WALLETS.creates).hasSize(1)
        assertThat(
            Db.strings("SELECT rslt_dvcd FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE'"),
        ).containsExactly("FAILED")
        assertThat(Db.leaseToken()).isNotNull()
    }

    @Test
    fun `그 사이 버린 재고에는 CREATE call 기록을 적지 않고 보내지 않는다`() {
        WALLETS.createReplies += {
            Db.owner("UPDATE bcm_stck_m SET stck_stcd = 'DISCARDED' WHERE stck_no = 2")
            null
        }
        runner.run() // bulk 시작

        runner.run()

        assertThat(WALLETS.creates).hasSize(2)
        assertThat(Db.strings("SELECT stck_no::text FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE' ORDER BY 1"))
            .containsExactly("1", "3")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("READY", "DISCARDED", "READY")
    }

    // 앞 실행이 CREATE 응답을 기다리는 동안 takeover — 결과 없는 call 기록을 다시 보내지 않고 닫고, 늦은 응답은 기록만
    @Test
    fun `scheduler 둘 — CREATE 중 takeover하면 결과 없는 call 기록은 FAILED·버림, 앞 실행은 응답 기록만`() {
        runner.run() // bulk 시작
        val first = runPaused { p ->
            WALLETS.createReplies += {
                p.pause()
                null
            }
        }
        val firstToken = Db.leaseToken()!!
        Db.expireLease()

        runner.run()
        val afterSecond = Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no")
        first.finish()

        assertThat(afterSecond).containsExactly("DISCARDED", "READY", "READY")
        assertThat(WALLETS.creates.map { it.keyRef }).doesNotHaveDuplicates().hasSize(3)
        assertThat(createCalls()).containsExactly("1 FAILED", "2 DONE", "3 DONE")
        // 앞 실행은 응답만 남기고 반영·마무리·놓기를 하지 않는다
        assertThat(
            Db.strings(
                "SELECT r.lease_tkn FROM bcm_vndr_rsp_l r JOIN bcm_vndr_call_l c USING (call_id) WHERE c.stck_no = 1",
            ),
        )
            .containsExactly(firstToken)
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("DISCARDED", "READY", "READY")
        assertThat(
            Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"),
        ).isZero()
        assertThat(Db.leaseToken()).isNull()
    }

    // 앞 실행이 bulk 시작 응답을 기다리는 동안 takeover — 다시 보내지 않고, 앞 실행이 남긴 응답 기록의 job id를 이어 쓴다
    @Test
    fun `scheduler 둘 — bulk 시작 중 takeover하면 다시 보내지 않고, 늦게 남은 응답의 job id를 다음 실행이 쓴다`() {
        val first = runPaused { p ->
            WALLETS.startReplies += {
                p.pause()
                null
            }
        }
        Db.expireLease()

        runner.run()
        val afterSecond = Db.strings("SELECT coalesce(vndr_job_id, '-') FROM bcm_stck_bat_m ORDER BY bat_id")
        first.finish()
        runner.run()

        // 둘째 실행: EVM은 응답이 아직 없어 job id 없음 — 다시 보내지 않음, Solana는 처음 보냄(job-1)
        assertThat(afterSecond).containsExactly("-", "job-1")
        assertThat(WALLETS.starts.map { it.job.kind }).containsExactly("EVM", "SOLANA")
        // 앞 실행이 받은 job-2를 셋째 실행이 응답 기록에서 이어 씀
        assertThat(
            Db.strings("SELECT vndr_job_id FROM bcm_stck_bat_m ORDER BY bat_id"),
        ).containsExactly("job-2", "job-1")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY").hasSize(3)
    }

    @Test
    fun `job id 없는 bulk 시작 — 응답 기록에서 job id를 읽지 못하면(실패 응답) 이어 쓰지 않고 다시 보내지도 않는다`() {
        WALLETS.startReplies += { loseLease(VendorReply.Failed(VendorResponse(500, "oops".toByteArray()), "HTTP 500")) }
        runner.run()
        Db.owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = NULL, lease_expr_dttm = NULL")

        runner.run()

        // 둘째 실행: EVM은 job id 없음 — 다시 보내지 않음, Solana는 처음 보냄
        assertThat(WALLETS.starts.map { it.job.kind }).containsExactly("EVM", "SOLANA")
        assertThat(Db.strings("SELECT coalesce(vndr_job_id, '-') FROM bcm_stck_bat_m ORDER BY bat_id"))
            .containsExactly("-", "job-1")
    }

    @Test
    fun `결과 없는 CREATE — 저장된 응답이 완료 검사를 통과하면 다시 보내지 않고 DONE으로 닫는다`() {
        WALLETS.createReplies += { loseLease(null) }
        runner.run() // bulk 시작
        runner.run()
        Db.owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = NULL, lease_expr_dttm = NULL")

        runner.run()

        assertThat(WALLETS.creates).hasSize(3)
        assertThat(createCalls()).containsExactly("1 DONE", "2 DONE", "3 DONE")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
    }

    @Test
    fun `결과 없는 CREATE — 저장된 응답이 429면 FAILED·재고 그대로·60초 대기, 대기 뒤 새 요청`() {
        WALLETS.createReplies += { loseLease(VendorReply.RateLimited(VendorResponse(429, "{}".toByteArray()), 5)) }
        runner.run() // bulk 시작
        runner.run()
        Db.owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = NULL, lease_expr_dttm = NULL")

        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
        assertThat(createCalls()).containsExactly("1 FAILED")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("PENDING")
        assertThat(Db.leaseSecondsLeft()).isEqualTo(60)

        Db.expireLease()
        runner.run()

        assertThat(WALLETS.creates.map { it.keyRef }).hasSize(4)
        assertThat(createCalls()).containsExactly("1 FAILED", "1 DONE", "2 DONE", "3 DONE")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY")
    }

    @Test
    fun `결과 없는 CREATE — 저장된 응답이 실패면 FAILED로 닫고 그 재고를 버린다`() {
        WALLETS.createReplies +=
            { loseLease(VendorReply.Failed(VendorResponse(500, "oops".toByteArray()), "HTTP 500")) }
        runner.run() // bulk 시작
        runner.run()
        Db.owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = NULL, lease_expr_dttm = NULL")

        runner.run()

        assertThat(WALLETS.creates).hasSize(3)
        assertThat(createCalls()).containsExactly("1 FAILED", "2 DONE", "3 DONE")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("DISCARDED", "READY", "READY")
    }

    @Test
    fun `Retry-After가 1시간을 넘으면 1시간 — 인증 단계 429는 기다리지 않고 끝내 못 보냄, 대기는 1시간`() {
        WALLETS.createReplies += { VendorReply.NotSent("서명 단계 429", true, Long.MAX_VALUE) }
        runner.run() // bulk 시작

        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
        assertThat(createCalls()).containsExactly("1 FAILED")
        assertThat(Db.leaseSecondsLeft()).isEqualTo(3600)
    }

    /** 다른 scheduler가 lease를 가져간 뒤 [reply]를 돌려준다(보통 응답이면 null). */
    private fun <T> loseLease(reply: VendorReply<T>?): VendorReply<T>? {
        Db.owner("UPDATE bcm_prvd_bndg_m SET lease_tkn = 'other', lease_expr_dttm = now() + interval '5 minutes'")
        return reply
    }

    private fun createCalls() = Db.strings(
        "SELECT stck_no || ' ' || coalesce(rslt_dvcd, '-') FROM bcm_vndr_call_l WHERE call_knd_cd = 'CREATE' ORDER BY call_id",
    )

    /** 다른 스레드(앞 scheduler)에서 한 실행 — [arm]이 벤더 호출에 넣은 [Paused.pause]에서 [Paused.finish]까지 멈춘다. */
    private fun runPaused(arm: (Paused) -> Unit): Paused = Paused().also {
        arm(it)
        it.start { runner.run() }
    }

    class Paused {
        private val inCall = CountDownLatch(1)
        private val go = CountDownLatch(1)
        private lateinit var run: CompletableFuture<Void>

        // 시험이 중간에 실패해도 앞 실행이 남아 뒤 시험에 끼어들지 않게 기한을 둔다
        fun pause() {
            inCall.countDown()
            go.await(10, TimeUnit.SECONDS)
        }

        fun start(block: () -> Unit) {
            run = CompletableFuture.runAsync(block)
            assertThat(inCall.await(10, TimeUnit.SECONDS)).isTrue()
        }

        fun finish() {
            go.countDown()
            run.get(10, TimeUnit.SECONDS)
        }
    }

    private fun keysBySeq() = Db.strings(
        "SELECT s.rnd_seq || ' ' || r.rsrc_knd_cd FROM bcm_stck_m s JOIN bcm_acnt_rsrc_m r USING (stck_no) ORDER BY 1",
    )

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
