package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.VendorWallet
import com.whatto.bcm.account.port.WalletPage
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
        Db.owner("TRUNCATE bcm_acnt_m CASCADE")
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

    /** bcm-api 연결(account.md 3.4절)처럼 — 재고를 `ASSIGNED`로, 그 네트워크 주소를 새 고객 계정의 계정 주소로. */
    private fun assign(stockNo: Int) {
        Db.owner(
            """
            INSERT INTO bcm_acnt_m (acnt_id, acnt_typ_cd, ext_acnt_id, acnt_pps_cd, frst_reg_dttm)
            VALUES ('acc_$stockNo', 'CUSTOMER', 'ext-$stockNo', 'CUSTOMER_DEPOSIT', now())
            """.trimIndent(),
        )
        Db.owner("UPDATE bcm_stck_m SET stck_stcd = 'ASSIGNED' WHERE stck_no = $stockNo")
        Db.owner(
            """
            INSERT INTO bcm_acnt_addr_m (acnt_id, ntwk_cd, wllt_addr, stck_no, frst_reg_dttm)
            SELECT 'acc_$stockNo', ntwk_cd, wllt_addr, stck_no, now() FROM bcm_ntwk_rsrc_m WHERE stck_no = $stockNo
            """.trimIndent(),
        )
    }

    private fun accountAddresses(accountId: String) = Db.strings(
        "SELECT ntwk_cd || ' ' || wllt_addr FROM bcm_acnt_addr_m WHERE acnt_id = '$accountId' ORDER BY ntwk_cd",
    )

    private fun calls(after: Long) = Db.strings(
        """
        SELECT call_knd_cd || ' ' || stck_no || ' ' || ntwk_cd || ' ' || coalesce(ref_call_id::text, '-') || ' ' ||
               coalesce(rslt_dvcd, '-') || ' ' || (SELECT count(*) FROM bcm_vndr_rsp_l r WHERE r.call_id = c.call_id)
        FROM bcm_vndr_call_l c WHERE call_id > $after ORDER BY call_id
        """.trimIndent(),
    )

    private fun lastCall() = Db.count("SELECT max(call_id) FROM bcm_vndr_call_l")

    private fun alreadyExists() = VendorReply.AlreadyExists(VendorResponse(409, EXISTS_BODY.toByteArray()))

    private fun baseWallet(ref: String, key: String, address: String = FakeWallets.address("BASE_SEPOLIA", key)) =
        VendorWallet(ref, key, "BASE_SEPOLIA", address, null)

    @Test
    fun `ASSIGNED 재고 — 새 네트워크 지갑을 그 계정의 계정 주소로도 넣음, 자산 행만은 계정 주소 그대로, 매핑은 바꾸지 않음`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        assign(1)
        val before = accountAddresses("acc_1").map { it!! }
        val ethereum = before.first().substringAfter(' ')

        runner.run()

        assertThat(WALLETS.creates.map { it.network }).containsExactly("BASE_SEPOLIA")
        // 같은 EVM 키 — 계정의 Base 주소는 Ethereum 주소와 같다
        assertThat(accountAddresses("acc_1")).containsExactly("BASE_SEPOLIA $ethereum", *before.toTypedArray())
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("1", "2", "3")
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("1", "2", "3")
        assertThat(Db.count("SELECT count(*) FROM bcm_acnt_ast_m")).isZero()
        assertThat(Db.strings("SELECT stck_no || ' ' || stck_stcd FROM bcm_stck_m ORDER BY stck_no"))
            .containsExactly("1 ASSIGNED", "2 READY", "3 READY")
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m")).isEqualTo(4)
    }

    @Test
    fun `ASSIGNED 재고 CREATE 실패 — 버리지 않고 FAILED, 그 조합은 오르지 않고 다음 lease 때 새 요청`() {
        Db.forget("BASE_SEPOLIA", null, "1, 2, 3", closePublic = true)
        assign(1)
        WALLETS.createReplies += { VendorReply.Failed(null, "응답 없음") }
        val before = lastCall()

        runner.run()

        assertThat(calls(before)).containsExactly(
            "CREATE 1 BASE_SEPOLIA - FAILED 0",
            "CREATE 2 BASE_SEPOLIA - DONE 1",
            "CREATE 3 BASE_SEPOLIA - DONE 1",
        )
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m WHERE stck_no = 1")).containsExactly("ASSIGNED")
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m WHERE ntwk_cd = 'BASE_SEPOLIA'")).isZero()

        runner.run()

        assertThat(WALLETS.creates).hasSize(4)
        assertThat(accountAddresses("acc_1")).hasSize(3)
        assertThat(Db.count("SELECT count(*) FROM bcm_pblc_ast_m WHERE ntwk_cd = 'BASE_SEPOLIA'")).isOne()
    }

    @Test
    fun `ASSIGNED 재고 이미 있음 — 목록을 끝까지 읽어 그 키·네트워크 지갑 하나·같은 주소면 저장, 호출·응답 행은 한 트랜잭션`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        assign(1)
        val key = key(1)
        WALLETS.createReplies += { alreadyExists() }
        WALLETS.pageSize = 2
        WALLETS.listed +=
            VendorWallet(
                "wa-other",
                "key-other",
                "BASE_SEPOLIA",
                FakeWallets.address("BASE_SEPOLIA", "key-other"),
                null,
            )
        WALLETS.listed +=
            VendorWallet("wa-eth", key, "ETHEREUM_SEPOLIA", FakeWallets.address("ETHEREUM_SEPOLIA", key), null)
        WALLETS.listed += baseWallet("wa-found", key)
        val before = lastCall()

        runner.run()

        assertThat(WALLETS.finds).hasSize(2)
        // 조회는 CREATE가 받은 '이미 있음' 응답을 그대로 받는다(Dfns는 거기서 지갑 id를 읽음)
        assertThat(WALLETS.findBodies).containsOnly(EXISTS_BODY)
        assertThat(calls(before)).containsExactly(
            "CREATE 1 BASE_SEPOLIA - FAILED 1",
            "EXIST_FIND 1 BASE_SEPOLIA ${before + 1} - 2",
        )
        assertThat(Db.strings("SELECT vndr_ref FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"))
            .containsExactly("wa-found")
        assertThat(accountAddresses("acc_1")).hasSize(3)
        assertThat(assets("BASE_SEPOLIA", "USDC")).containsExactly("1", "2", "3")

        runner.run()

        assertThat(WALLETS.creates).hasSize(1)
    }

    @Test
    fun `이미 있음 뒤 조회에서 못 찾음(없음·여럿·주소 다름·다른 재고의 지갑 id) — 호출·응답 행만, 경보, 다음 lease 때 만들기부터`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        assign(1)
        val key = key(1)
        val takenRef = Db.strings("SELECT vndr_ref FROM bcm_ntwk_rsrc_m WHERE stck_no = 2 AND ntwk_cd = 'BASE_SEPOLIA'")
        val cases = listOf(
            emptyList(),
            listOf(baseWallet("wa-a", key), baseWallet("wa-b", key)),
            listOf(baseWallet("wa-c", key, "0x" + "1".repeat(40))),
            listOf(baseWallet(takenRef.single()!!, key)),
        )
        for (listed in cases) {
            WALLETS.listed.clear()
            WALLETS.listed += listed
            WALLETS.createReplies += { alreadyExists() }
            val before = lastCall()

            runner.run()

            assertThat(calls(before)).containsExactly(
                "CREATE 1 BASE_SEPOLIA - FAILED 1",
                "EXIST_FIND 1 BASE_SEPOLIA ${before + 1} - 1",
            )
            assertThat(Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"))
                .isZero()
            assertThat(accountAddresses("acc_1")).hasSize(2)
        }
        assertThat(WALLETS.creates).hasSize(4)
    }

    @Test
    fun `이미 있음 뒤 조회 — 재고에 같은 형식 주소가 없으면 비교할 수 없어 저장하지 않음`() {
        Db.forget("SOLANA_DEVNET", null, "1")
        assign(1)
        val key = key(1, "SOLANA_KEY")
        WALLETS.listed += VendorWallet("wa-sol", key, "SOLANA_DEVNET", FakeWallets.address("SOLANA_DEVNET", key), null)
        WALLETS.createReplies += { alreadyExists() }
        val before = lastCall()

        runner.run()

        assertThat(calls(before)).containsExactly(
            "CREATE 1 SOLANA_DEVNET - FAILED 1",
            "EXIST_FIND 1 SOLANA_DEVNET ${before + 1} - 1",
        )
        assertThat(
            Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'SOLANA_DEVNET'"),
        ).isZero()
    }

    @Test
    fun `이미 있음 뒤 조회 중 429 — 읽은 것을 버리고 대기, 대기 뒤 만들기부터, 그 밖 실패는 경보·남은 backfill 이어 감`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        Db.forget("ETHEREUM_SEPOLIA", "KRWK", "1, 2, 3", closePublic = true)
        assign(1)
        WALLETS.pageSize = 1
        WALLETS.listed += baseWallet("wa-x", "key-x")
        WALLETS.listed += baseWallet("wa-found", key(1))
        WALLETS.createReplies += { alreadyExists() }
        WALLETS.findReplies += { _, _ -> null }
        WALLETS.findReplies += { _, _ -> VendorReply.RateLimited(VendorResponse(429, "{}".toByteArray()), 20) }
        val before = lastCall()

        runner.run()

        assertThat(calls(before)).containsExactly("CREATE 1 BASE_SEPOLIA - FAILED 1")
        assertThat(Db.leaseSecondsLeft()).isEqualTo(20)
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).isEmpty()

        Db.expireLease()
        WALLETS.createReplies += { alreadyExists() }
        WALLETS.findReplies += { _, _ -> VendorReply.Failed(null, "응답 없음") }
        runner.run()

        assertThat(WALLETS.creates).hasSize(2)
        assertThat(calls(before)).hasSize(2)
        assertThat(assets("ETHEREUM_SEPOLIA", "KRWK")).containsExactly("1", "2", "3")
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `앞 lease의 결과 없는 CREATE — ASSIGNED 재고는 저장된 응답으로 FAILED로 닫고 같은 실행에서 새 요청 하나`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        assign(1)
        val open = openCreate(1)
        Db.owner(
            "INSERT INTO bcm_vndr_rsp_l (call_id, http_status, rsp_body, lease_tkn, rcv_dttm) " +
                "VALUES ($open, 500, NULL, 'old', now())",
        )

        runner.run()

        assertThat(calls(open - 1)).containsExactly(
            "CREATE 1 BASE_SEPOLIA - FAILED 1",
            "CREATE 1 BASE_SEPOLIA - DONE 1",
        )
        assertThat(WALLETS.creates).hasSize(1)
        assertThat(accountAddresses("acc_1")).hasSize(3)
    }

    @Test
    fun `계정 주소 충돌(정상 경로엔 없음) — 자원·계정 주소를 되돌리고 CREATE 응답은 따로 남김`() {
        val before = conflictingAccountAddress()

        runner.run()

        assertThat(calls(before)).containsExactly("CREATE 1 BASE_SEPOLIA - - 1")
        assertThat(
            Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"),
        ).isZero()
        assertThat(Db.leaseToken()).isNull()
    }

    @Test
    fun `이미 있음 뒤 조회에서 계정 주소 충돌 — 조회 호출·응답 행도 함께 되돌려 남지 않음`() {
        val before = conflictingAccountAddress()
        WALLETS.createReplies += { alreadyExists() }
        WALLETS.listed += baseWallet("wa-found", key(1))

        runner.run()

        assertThat(calls(before)).containsExactly("CREATE 1 BASE_SEPOLIA - FAILED 1")
        assertThat(
            Db.count("SELECT count(*) FROM bcm_ntwk_rsrc_m WHERE stck_no = 1 AND ntwk_cd = 'BASE_SEPOLIA'"),
        ).isZero()
    }

    // 재고 1(연결됨, Base 빠짐)의 계정이 이미 재고 2의 Base 주소를 가진 것처럼. 앞 마지막 호출 번호
    private fun conflictingAccountAddress(): Long {
        Db.forget("BASE_SEPOLIA", null, "1")
        assign(1)
        Db.owner(
            """
            INSERT INTO bcm_acnt_addr_m (acnt_id, ntwk_cd, wllt_addr, stck_no, frst_reg_dttm)
            SELECT 'acc_1', ntwk_cd, wllt_addr, stck_no, now() FROM bcm_ntwk_rsrc_m WHERE stck_no = 2 AND ntwk_cd = 'BASE_SEPOLIA'
            """.trimIndent(),
        )
        return lastCall()
    }

    @Test
    fun `CREATE를 보낸 뒤 반영 전에 연결된 READY 재고 — 지갑과 함께 그 계정의 계정 주소도 넣음`() {
        Db.forget("BASE_SEPOLIA", null, "1")
        WALLETS.createReplies += {
            assign(1)
            null
        }
        val before = lastCall()

        runner.run()

        assertThat(calls(before)).containsExactly("CREATE 1 BASE_SEPOLIA - DONE 1")
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m WHERE stck_no = 1")).containsExactly("ASSIGNED")
        assertThat(accountAddresses("acc_1").map { it!!.substringBefore(' ') })
            .containsExactly("BASE_SEPOLIA", "ETHEREUM_SEPOLIA", "SOLANA_DEVNET")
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
            calls(done - 1),
        ).containsExactly("CREATE 1 BASE_SEPOLIA - DONE 1", "CREATE 2 BASE_SEPOLIA - FAILED 0")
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
        return lastCall()
    }

    companion object {
        val WALLETS = FakeWallets()
        const val EXISTS_BODY = """{"error":"WalletExists","walletId":"wa-1"}"""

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
