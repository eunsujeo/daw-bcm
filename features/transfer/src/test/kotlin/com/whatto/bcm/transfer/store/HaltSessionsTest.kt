package com.whatto.bcm.transfer.store

import com.whatto.bcm.common.testing.RoleDb
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import java.util.concurrent.CompletableFuture
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * 정지와 접수·제출 기록·다시 보내는 찾기 확인의 순서 — 두 세션(transfer.md 10.8절 "구현 때 필수 시험").
 * 정지가 먼저 커밋되면 접수·제출 기록은 0행, 접수·제출 기록이 먼저면 정지 UPDATE가 그 커밋을 기다린다.
 */
class HaltSessionsTest {
    private val api = RoleDb("bcm_api")
    private val other = RoleDb("bcm_api")
    private val executor = RoleDb("bcm_executor")
    private val halts = HaltStore(api.jdbc)
    private lateinit var from: LedgerTestData.Address

    @BeforeEach
    fun seed() {
        RoleSql.owner("TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_trf_hlt_l")
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false, ver_no = 1")
        from = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
    }

    @AfterEach
    fun close() = listOf(api, other, executor).forEach { it.close() }

    @Test
    fun `정지 UPDATE가 커밋 전이면 접수는 기다렸다가 0행`() {
        val accepted = whileHalting { other.tx.execute { TransferStore(other.jdbc).insert(newTransfer()) } }

        assertThat(accepted).isFalse()
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_m")).containsExactly("0")
    }

    @Test
    fun `정지 UPDATE가 커밋 전이면 제출 기록은 기다렸다가 0행 — 시도 행도 없음`() {
        val id = requested()

        val marked = whileHalting { executor.tx.execute { ExecutorStore(executor.jdbc).recordSubmit(id, "L1", BODY) } }

        assertThat(marked).isEqualTo(0)
        assertThat(LedgerTestData.rows("SELECT sbmt_dttm FROM bcm_trf_m")).containsExactly("null")
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_atmp_m")).containsExactly("0")
    }

    @Test
    fun `접수가 커밋 전이면 정지 UPDATE가 기다린다 — 접수는 남고 정지는 그 뒤`() {
        val halted = whileHolding(other) { assertThat(TransferStore(other.jdbc).insert(newTransfer())).isTrue() }

        assertThat(halted).isEqualTo(2)
        assertThat(LedgerTestData.rows("SELECT trf_stcd FROM bcm_trf_m")).containsExactly("REQUESTED")
    }

    @Test
    fun `제출 기록이 커밋 전이면 정지 UPDATE가 기다린다 — 제출 기록은 남고 정지는 그 뒤`() {
        val id = requested()

        val halted = whileHolding(executor) {
            assertThat(ExecutorStore(executor.jdbc).recordSubmit(id, "L1", BODY)).isEqualTo(1)
        }

        assertThat(halted).isEqualTo(2)
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_trf_atmp_m")).containsExactly("1")
    }

    @Test
    fun `찾기 확인은 내 토큰이고 정지 아닐 때만 참`() {
        val id = requested()

        val mine = executor.tx.execute { ExecutorStore(executor.jdbc).mayFind(id, "L1") }
        val other = executor.tx.execute { ExecutorStore(executor.jdbc).mayFind(id, "L2") }
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true")
        val halted = executor.tx.execute { ExecutorStore(executor.jdbc).mayFind(id, "L1") }

        assertThat(listOf(mine, other, halted)).containsExactly(true, false, false)
    }

    @Test
    fun `정지 UPDATE가 커밋 전이면 다시 보내는 찾기 확인은 기다렸다가 false`() {
        val id = requested()

        val may = whileHalting { executor.tx.execute { ExecutorStore(executor.jdbc).mayFind(id, "L1") } }

        assertThat(may).isFalse()
    }

    @Test
    fun `찾기 확인이 커밋 전이면 정지 UPDATE가 기다린다 — 찾기 확인은 true, 정지는 그 뒤`() {
        val id = requested()

        val halted = whileHolding(executor) { assertThat(ExecutorStore(executor.jdbc).mayFind(id, "L1")).isTrue() }

        assertThat(halted).isEqualTo(2)
    }

    @Test
    fun `같은 버전으로 정지 둘 — 뒤쪽은 앞쪽 커밋을 기다렸다가 0행`() {
        val second = whileHalting { other.tx.execute { HaltStore(other.jdbc).change(true, 1) } }

        assertThat(second).isNull()
        assertThat(LedgerTestData.rows("SELECT hlt_yn || ' ' || ver_no FROM bcm_trf_hlt_m")).containsExactly("true 2")
    }

    /** 정지 UPDATE를 커밋하지 않은 채 [block]을 다른 세션에서 시작, 그 세션이 정지 세션을 기다리는지 본 뒤 정지를 커밋한다. */
    private fun <T> whileHalting(block: () -> T): T =
        holding(api, { assertThat(halts.change(true, 1)).isEqualTo(2) }, block)

    /** [db]에서 [block]을 커밋하지 않은 채 정지 UPDATE를 시작, 그것이 [db]를 기다리는지 본 뒤 [db]를 커밋한다. 바뀐 버전. */
    private fun whileHolding(db: RoleDb, block: () -> Unit): Long? =
        holding(db, block) { api.tx.execute { halts.change(true, 1) } }

    /** [db]에서 [first]를 커밋 전으로 잡아 두고 [then]을 다른 스레드에서 — [then]이 [db]의 세션을 기다리는 것을 본 뒤 커밋. */
    private fun <T> holding(db: RoleDb, first: () -> Unit, then: () -> T): T {
        val pid = checkNotNull(db.jdbc.sql("SELECT pg_backend_pid()").query(Int::class.java).single())
        val held = CountDownLatch(1)
        val commit = CountDownLatch(1)
        val holder = CompletableFuture.runAsync {
            db.tx.executeWithoutResult {
                first()
                held.countDown()
                commit.await(WAIT, TimeUnit.SECONDS)
            }
        }
        var waiter: CompletableFuture<T>? = null
        try {
            assertThat(held.await(WAIT, TimeUnit.SECONDS)).isTrue()
            waiter = CompletableFuture.supplyAsync(then)
            awaitBlockedBy(pid)
            assertThat(waiter).isNotDone()
        } finally {
            commit.countDown()
            holder.get(WAIT, TimeUnit.SECONDS)
            runCatching { waiter?.get(WAIT, TimeUnit.SECONDS) }
        }
        return checkNotNull(waiter).get(WAIT, TimeUnit.SECONDS)
    }

    /** 세션 [pid]가 막고 있는 세션이 생길 때까지. */
    private fun awaitBlockedBy(pid: Int) {
        val until = System.nanoTime() + TimeUnit.SECONDS.toNanos(WAIT)
        while (System.nanoTime() < until) {
            val blocked = TestDatabase.owner().use { c ->
                c.createStatement().use { s ->
                    s.executeQuery(
                        "SELECT count(*) FROM pg_stat_activity WHERE pg_blocking_pids(pid) @> ARRAY[$pid]",
                    ).use { rs -> rs.next() && rs.getInt(1) > 0 }
                }
            }
            if (blocked) return
            Thread.sleep(20)
        }
        error("세션 ${pid}를 기다리는 세션이 보이지 않는다")
    }

    private fun newTransfer() =
        NewTransfer(Ids.next("trf"), "WITHDRAWAL", "ext-${Ids.next("x")}", "tid-1", from.network, from.address)

    /** 선점 토큰 L1을 가진 REQUESTED 송금. */
    private fun requested(): String {
        val id = Ids.next("trf")
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, lease_tkn, " +
                "next_run_dttm, frst_reg_dttm, stts_chng_dttm) VALUES ('$id', 'WITHDRAWAL', 'ext-$id', 'tid-1', " +
                "'${from.network}', '${from.address}', 'REQUESTED', 'L1', now(), now(), now())",
        )
        return id
    }

    private companion object {
        const val WAIT = 10L
        val BODY = "{}".toByteArray()
    }
}
