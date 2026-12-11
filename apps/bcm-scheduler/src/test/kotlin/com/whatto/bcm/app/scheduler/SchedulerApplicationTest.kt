package com.whatto.bcm.app.scheduler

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
import org.springframework.transaction.support.TransactionTemplate
import javax.sql.DataSource

@SpringBootTest
@Import(TestDatabase::class, SchedulerApplicationTest.Vendor::class)
class SchedulerApplicationTest(
    @Autowired private val dataSource: DataSource,
    @Autowired private val lease: FillLease,
    @Autowired private val runner: StockFillRunner,
    @Autowired private val tx: TransactionTemplate,
) {
    // 채우기 한 주기가 로컬 벤더 주소로 나가지 않게
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        @Primary
        fun fakeWalletPort(): WalletPort = FakeWallets()
    }

    @BeforeEach
    fun empty() = Db.emptyFill()

    @Test
    fun `뜨면 연결 환경을 기록하고, 앱 연결은 bcm_scheduler 역할·UTC다`() {
        dataSource.connection.use { c ->
            val rs = c.createStatement().executeQuery(
                "SELECT current_user AS who, current_setting('TimeZone') AS tz, " +
                    "(SELECT vndr_tnnt_id FROM bcm_prvd_bndg_m) AS tenant",
            )
            rs.next()
            assertThat(rs.getString("who")).isEqualTo("bcm_scheduler")
            assertThat(rs.getString("tz")).isEqualTo("UTC")
            assertThat(rs.getString("tenant")).isEqualTo("local-test-01")
        }
    }

    @Test
    fun `lease 잡기 — 5분 만료로 잡고, 쥐고 있는 동안 다른 실행자는 잡지 못한다`() {
        val held = lease.tryAcquire()!!

        val other = lease.tryAcquire()

        assertThat(other).isNull()
        assertThat(leaseRow()).isEqualTo(held.token to 300L)
    }

    @Test
    fun `lease 놓기 — 비우고 나면 다시 잡을 수 있다, 두 번째 놓기는 아무것도 바꾸지 않는다`() {
        val held = lease.tryAcquire()!!

        val released = held.release()
        val again = held.release()

        assertThat(released).isTrue()
        assertThat(again).isFalse()
        assertThat(leaseRow()).isEqualTo(null to null)
        assertThat(lease.tryAcquire()).isNotNull()
    }

    @Test
    fun `만료된 lease는 새 실행자가 잡고(takeover), 옛 실행자는 확인·놓기·대기를 하지 못한다`() {
        val old = lease.tryAcquire()!!
        owner("UPDATE bcm_prvd_bndg_m SET lease_expr_dttm = now() - interval '1 second'")

        val taken = lease.tryAcquire()!!

        assertThat(tx.execute { old.lockIfMine() }).isFalse()
        assertThat(old.release()).isFalse()
        assertThat(old.holdForRetryAfter(30)).isFalse()
        assertThat(tx.execute { taken.lockIfMine() }).isTrue()
        assertThat(leaseRow().first).isEqualTo(taken.token)
    }

    @Test
    fun `만료됐어도 takeover 전이면 옛 토큰으로 확인·429 대기·놓기를 마친다 — 토큰만 보고 만료 시각은 보지 않는다`() {
        val held = lease.tryAcquire()!!
        owner("UPDATE bcm_prvd_bndg_m SET lease_expr_dttm = now() - interval '1 second'")

        val locked = tx.execute { held.lockIfMine() }
        val waited = held.holdForRetryAfter(30)
        val afterWait = leaseRow()
        owner("UPDATE bcm_prvd_bndg_m SET lease_expr_dttm = now() - interval '1 second'")
        val released = held.release()

        assertThat(locked).isTrue()
        assertThat(waited).isTrue()
        assertThat(afterWait).isEqualTo(held.token to 30L)
        assertThat(released).isTrue()
        assertThat(leaseRow()).isEqualTo(null to null)
    }

    @Test
    fun `한도 초과 대기 — 놓지 않고 만료를 Retry-After 뒤로, 그때까지 아무도 잡지 못한다`() {
        val held = lease.tryAcquire()!!

        assertThat(held.holdForRetryAfter(30)).isTrue()
        val after30 = leaseRow()
        held.holdForRetryAfter(null)

        assertThat(after30).isEqualTo(held.token to 30L)
        assertThat(leaseRow()).isEqualTo(held.token to 60L)
        assertThat(lease.tryAcquire()).isNull()
    }

    @Test
    fun `채우기 한 주기는 lease를 잡았다가 놓고, 남이 쥐고 있으면 건드리지 않는다`() {
        runner.run()
        val afterRun = leaseRow()
        val held = lease.tryAcquire()!!
        runner.run()

        assertThat(afterRun).isEqualTo(null to null)
        assertThat(leaseRow().first).isEqualTo(held.token)
    }

    /** (토큰, 만료까지 남은 초 — 반올림). */
    private fun leaseRow(): Pair<String?, Long?> = TestDatabase.owner().use { c ->
        val rs = c.createStatement().executeQuery(
            "SELECT lease_tkn, round(extract(epoch FROM lease_expr_dttm - now()))::bigint AS left_seconds " +
                "FROM bcm_prvd_bndg_m",
        )
        rs.next()
        rs.getString("lease_tkn") to rs.getObject("left_seconds")?.let { (it as Number).toLong() }
    }

    private fun owner(sql: String): Int = TestDatabase.owner().use { it.createStatement().executeUpdate(sql) }

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            Db.fillSettings(registry)
        }
    }
}
