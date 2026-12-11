package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.account.usecase.AccountAddresses
import com.whatto.bcm.account.usecase.AccountConfiguration
import com.whatto.bcm.account.usecase.AddressResult
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.CommonConfiguration
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.AfterAll
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.WebApplicationType
import org.springframework.boot.autoconfigure.EnableAutoConfiguration
import org.springframework.boot.builder.SpringApplicationBuilder
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.context.TestConfiguration
import org.springframework.context.ConfigurableApplicationContext
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.context.annotation.Primary
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.sql.Connection
import java.util.UUID
import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.concurrent.TimeUnit

/**
 * 연결(bcm-api 주소 발급, account.md 3.4절)과 backfill(3.5절)이 같은 재고에서 겹칠 때 — 발급은 bcm_api 역할로 띄운 account 설정의
 * 실제 [AccountAddresses]로 부른다. 잠금 순서는 표 소유자 연결의 커밋하지 않은 행으로 한쪽을 멈춰 정한다.
 */
@SpringBootTest
@Import(TestDatabase::class, BackfillRaceTest.Vendor::class)
class BackfillRaceTest(@Autowired private val runner: StockFillRunner) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        @Primary
        fun fakeWalletPort(): WalletPort = WALLETS
    }

    /** bcm-api 쪽 — 계정·주소 usecase만. */
    @TestConfiguration(proxyBeanMethods = false)
    @EnableAutoConfiguration
    @Import(CommonConfiguration::class, AccountConfiguration::class)
    class ApiSide

    private val pool = Executors.newCachedThreadPool()

    // 커밋하지 않은 행을 든 표 소유자 연결 — 시험이 어디서 깨져도 닫아 다음 시험의 TRUNCATE가 기다리지 않게
    private val blockers = mutableListOf<Connection>()

    @AfterEach
    fun release() {
        blockers.forEach { it.close() } // 닫으면 서버가 되돌린다, 이미 닫았어도 됨
        pool.shutdownNow()
    }

    @BeforeEach
    fun fillThreeWithoutBase() {
        API.getBean(AccountAddresses::class.java) // 발급 쪽 문맥을 먼저 띄워 둔다
        WALLETS.reset()
        Db.emptyFill()
        Db.owner("TRUNCATE bcm_acnt_m CASCADE")
        runner.run() // bulk 시작
        runner.run()
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY").hasSize(3)
        // Base/USDC를 나중에 더한 것처럼 — public asset이 아니라 발급은 Base 없는 재고를 고른다
        Db.forget("BASE_SEPOLIA", null, "1, 2, 3", closePublic = true)
        WALLETS.reset()
        listOf(ACCOUNT, OTHER).forEach {
            Db.owner(
                """
                INSERT INTO bcm_acnt_m (acnt_id, acnt_typ_cd, ext_acnt_id, acnt_pps_cd, frst_reg_dttm)
                VALUES ('$it', 'CUSTOMER', 'ext-$it', 'CUSTOMER_DEPOSIT', now())
                """.trimIndent(),
            )
        }
    }

    @Test
    fun `발급이 먼저 재고를 잠금 — backfill 반영은 기다렸다가 연결된 재고에 지갑과 그 계정의 계정 주소를 넣음`() {
        // 발급이 재고 1을 ASSIGNED로 바꾼 뒤 계정 주소 INSERT에서 멈추게 — 같은 Ethereum 주소를 다른 계정 행으로 잡아 둠
        val blocker = hold(
            """
            INSERT INTO bcm_acnt_addr_m (acnt_id, ntwk_cd, wllt_addr, stck_no, frst_reg_dttm)
            SELECT '$OTHER', ntwk_cd, wllt_addr, stck_no, now() FROM bcm_ntwk_rsrc_m
            WHERE stck_no = 1 AND ntwk_cd = 'ETHEREUM_SEPOLIA'
            """.trimIndent(),
        )
        lateinit var issued: Future<AddressResult>
        lateinit var released: Future<*>
        val before = Db.count("SELECT max(call_id) FROM bcm_vndr_call_l")
        WALLETS.createReplies += {
            // backfill이 재고 1의 CREATE를 보낸 사이(트랜잭션 밖) — 발급이 재고 1을 잡고 멈춘 뒤에 반영으로 넘어간다
            issued = pool.submit<AddressResult> { issue() }
            try {
                waitForWaiters(1)
            } catch (e: Exception) {
                blocker.close()
                throw e
            }
            released = pool.submit { releaseAfterWaiters(blocker, 2) } // 발급 + backfill 반영
            null
        }

        runner.run()

        assertThat(released.get(10, TimeUnit.SECONDS)).isNull()
        assertThat(issued.get(10, TimeUnit.SECONDS)).isInstanceOf(AddressResult.Done::class.java)
        assertThat(statuses()).containsExactly("1 ASSIGNED", "2 READY", "3 READY")
        assertThat(accountAddresses()).containsExactly(
            "BASE_SEPOLIA ${address(1, "BASE_SEPOLIA")} 1",
            "ETHEREUM_SEPOLIA ${address(1, "ETHEREUM_SEPOLIA")} 1",
            "SOLANA_DEVNET ${address(1, "SOLANA_DEVNET")} 1",
        )
        assertThat(
            Db.strings(
                "SELECT stck_no || ' ' || rslt_dvcd FROM bcm_vndr_call_l " +
                    "WHERE ntwk_cd = 'BASE_SEPOLIA' AND call_id > $before ORDER BY call_id",
            ),
        ).containsExactly("1 DONE", "2 DONE", "3 DONE")
    }

    @Test
    fun `backfill 반영이 먼저 재고를 잠금 — 발급은 그 재고를 건너뛰어 다음 재고, backfill은 그 재고에도 계정 주소까지`() {
        // backfill이 재고 1을 잠근 뒤 지갑 INSERT에서 멈추게 — 재고 1의 Base 주소(같은 EVM 키)를 재고 3 행으로 잡아 둠
        val blocker = hold(
            """
            INSERT INTO bcm_ntwk_rsrc_m (stck_no, ntwk_cd, acnt_rsrc_id, vndr_ref, wllt_addr, frst_reg_dttm)
            SELECT 3, 'BASE_SEPOLIA', r.rsrc_id, 'blocker', n.wllt_addr, now()
            FROM bcm_acnt_rsrc_m r, bcm_ntwk_rsrc_m n
            WHERE r.stck_no = 3 AND r.rsrc_knd_cd = 'EVM_KEY' AND n.stck_no = 1 AND n.ntwk_cd = 'ETHEREUM_SEPOLIA'
            """.trimIndent(),
        )
        lateinit var issued: Future<AddressResult>
        WALLETS.createReplies += {
            issued = pool.submit<AddressResult> {
                try {
                    waitForWaiters(1) // backfill 반영
                    issue()
                } finally {
                    blocker.close()
                }
            }
            null
        }

        runner.run()

        assertThat(issued.get(10, TimeUnit.SECONDS)).isInstanceOf(AddressResult.Done::class.java)
        assertThat(statuses()).containsExactly("1 READY", "2 ASSIGNED", "3 READY")
        assertThat(accountAddresses()).containsExactly(
            "BASE_SEPOLIA ${address(2, "BASE_SEPOLIA")} 2",
            "ETHEREUM_SEPOLIA ${address(2, "ETHEREUM_SEPOLIA")} 2",
            "SOLANA_DEVNET ${address(2, "SOLANA_DEVNET")} 2",
        )
        assertThat(Db.strings("SELECT stck_no::text FROM bcm_ast_rsrc_m WHERE ntwk_cd = 'BASE_SEPOLIA' ORDER BY 1"))
            .containsExactly("1", "2", "3")

        // backfill이 먼저 커밋한 재고 1 — 그 뒤 연결하면 발급이 Base까지 계정 주소로 넣는다(3.4절)
        assertThat(issue(OTHER)).isInstanceOf(AddressResult.Done::class.java)
        assertThat(accountAddresses(OTHER)).containsExactly(
            "BASE_SEPOLIA ${address(1, "BASE_SEPOLIA")} 1",
            "ETHEREUM_SEPOLIA ${address(1, "ETHEREUM_SEPOLIA")} 1",
            "SOLANA_DEVNET ${address(1, "SOLANA_DEVNET")} 1",
        )
    }

    private fun issue(accountId: String = ACCOUNT): AddressResult = API.getBean(AccountAddresses::class.java)
        .issue("CUSTOMER", accountId, listOf(AssetKey("ETHEREUM_SEPOLIA", "USDC")), UUID.randomUUID().toString())

    /** 표 소유자 연결에서 [sql]을 커밋하지 않고 둔다 — 같은 키를 넣는 쪽이 그 연결이 끝날 때까지 기다린다. */
    private fun hold(sql: String): Connection = TestDatabase.owner().apply {
        blockers += this
        autoCommit = false
        assertThat(createStatement().executeUpdate(sql)).isOne()
    }

    private fun releaseAfterWaiters(blocker: Connection, waiters: Int) {
        try {
            waitForWaiters(waiters)
        } finally {
            blocker.close()
        }
    }

    // 잠금을 기다리는 세션 수 — 이 DB에 다른 대기가 없다는 전제(시험은 차례로 돎). 못 채우면 실패(풀어 주는 쪽은 늘 닫는다)
    private fun waitForWaiters(count: Int) {
        val until = System.nanoTime() + TimeUnit.SECONDS.toNanos(10)
        while (Db.count("SELECT count(*) FROM pg_locks WHERE NOT granted") < count) {
            check(System.nanoTime() < until) { "잠금 대기 $count 개를 보지 못함: ${activity()}" }
            Thread.sleep(20)
        }
    }

    private fun activity() = Db.strings(
        "SELECT coalesce(wait_event_type, '-') || ' ' || state || ' ' || left(query, 90) FROM pg_stat_activity " +
            "WHERE state <> 'idle' AND pid <> pg_backend_pid()",
    )

    private fun statuses() = Db.strings("SELECT stck_no || ' ' || stck_stcd FROM bcm_stck_m ORDER BY stck_no")

    private fun accountAddresses(accountId: String = ACCOUNT) = Db.strings(
        "SELECT ntwk_cd || ' ' || wllt_addr || ' ' || stck_no FROM bcm_acnt_addr_m WHERE acnt_id = '$accountId' ORDER BY 1",
    )

    private fun address(stockNo: Int, network: String) = Db.strings(
        "SELECT wllt_addr FROM bcm_ntwk_rsrc_m WHERE stck_no = $stockNo AND ntwk_cd = '$network'",
    ).single()

    companion object {
        val WALLETS = FakeWallets()
        const val ACCOUNT = "acc_0aaaaaaaaaaaaaaaaaaaaaaaa1"
        const val OTHER = "acc_0aaaaaaaaaaaaaaaaaaaaaaaa2"

        private val COMPOSITION = mapOf(
            "bcm.composition[1].network" to "ETHEREUM_SEPOLIA",
            "bcm.composition[1].symbol" to "KRWK",
            "bcm.composition[2].network" to "BASE_SEPOLIA",
            "bcm.composition[2].symbol" to "USDC",
            "bcm.composition[3].network" to "SOLANA_DEVNET",
            "bcm.composition[3].symbol" to "USDC",
        )

        private val API: ConfigurableApplicationContext by lazy {
            val args = TestDatabase.startArgs(
                COMPOSITION + mapOf(
                    "spring.datasource.hikari.connection-init-sql" to "SET TIME ZONE 'UTC'; SET ROLE bcm_api",
                    "spring.application.name" to "bcm-api-side",
                ),
            )
            SpringApplicationBuilder(ApiSide::class.java).web(WebApplicationType.NONE).run(*args)
        }

        @JvmStatic
        @AfterAll
        fun closeApi() = API.close()

        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            TestDatabase.SETTINGS.forEach { (k, v) -> registry.add(k) { v } }
            (
                COMPOSITION + mapOf(
                    // 한 라운드(3)로 목표에 닿고, 재고 하나를 연결해도 새 라운드를 넣지 않게
                    "bcm.fill-target-count" to "3",
                    "bcm.fill-round-max" to "4",
                    "bcm.fill-start-percent" to "25",
                    "bcm.fill-check-interval" to "PT1H",
                )
                ).forEach { (k, v) -> registry.add(k) { v } }
        }
    }
}
