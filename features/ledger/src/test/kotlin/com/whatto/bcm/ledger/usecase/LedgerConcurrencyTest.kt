package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import java.math.BigDecimal
import java.sql.Connection
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.concurrent.TimeUnit

/** 같은 주소를 바꾸는 확정이 동시에 와도 데드락 없이 하나씩 반영되고, 끝에 잔고 = 내역 합(ledger.md 4.1절). 실제 DB. */
@SpringBootTest(classes = [LedgerTestApp::class])
@Import(TestDatabase::class)
class LedgerConcurrencyTest(
    @Autowired private val ledger: PostLedger,
    @Autowired transactions: PlatformTransactionManager,
) {
    private val tx = TransactionTemplate(transactions)
    private lateinit var depositA: LedgerTestData.Address
    private lateinit var depositB: LedgerTestData.Address
    private lateinit var omnibus: LedgerTestData.Address

    @BeforeEach
    fun seed() {
        LedgerTestData.clear()
        depositA = LedgerTestData.address()
        depositB = LedgerTestData.address()
        omnibus = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
    }

    @Test
    fun `레그 셋 입금 입력·반대 키 순서 집금·레그 둘 내부 이동·한 줄 입금이 동시에 — 데드락 없음, 잔고 = 내역 합`() {
        val threads = 8
        val rounds = 30
        val gate = CountDownLatch(1)
        val pool = Executors.newFixedThreadPool(threads)
        val errors = try {
            // 시험 시작 때 잔고 행이 없다 — 첫 문장들이 같은 새 행을 동시에 넣기를 노린다
            val futures = (0 until threads).map { t ->
                pool.submit<Unit> {
                    gate.await()
                    repeat(rounds) { i -> confirm(kinds[(t + i) % kinds.size]("t$t-$i")) }
                }
            }
            gate.countDown()
            pool.shutdown()
            check(pool.awaitTermination(3, TimeUnit.MINUTES)) { "동시 확정이 3분 안에 끝나지 않았다" }
            futures.mapNotNull { runCatching { it.get() }.exceptionOrNull() }
        } finally {
            pool.shutdownNow()
        }

        // 줄마다 같은 금액이라 기대 잔고는 종류마다 횟수 × 증감
        val count = (0 until threads).flatMap { t -> (0 until rounds).map { i -> (t + i) % kinds.size } }
            .groupingBy { it }
            .eachCount()
        val expected = mutableMapOf<String, BigDecimal>()
        count.forEach { (kind, n) ->
            kinds[kind]("x").forEach { expected.merge(it.address, it.amount * BigDecimal(n), BigDecimal::add) }
        }
        assertThat(errors).isEmpty()
        assertThat(balances()).isEqualTo(expected.mapValues { it.value.stripTrailingZeros().toPlainString() })
        assertThat(lineSums()).isEqualTo(balances())
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_addr_bal_l").single())
            .isEqualTo(count.entries.sumOf { (kind, n) -> kinds[kind]("x").size * n }.toString())
    }

    @Test
    fun `다른 확정이 앞 키를 잡고 있으면 뒤 키를 잡지 않고 기다린다 — 입력 순서가 반대여도 키 순서로 잠근다`() {
        val (low, high) = listOf(depositA, depositB).sortedBy { it.address }
        confirm(
            listOf(
                line("dep_0", LedgerReasons.DEPOSIT_FINALIZED, low, "1"),
                line("dep_1", LedgerReasons.DEPOSIT_FINALIZED, high, "1"),
            ),
        )

        // 입력은 high → low 순서 — 원장이 키 순서로 잠그면 low에서 기다리고 high는 잡지 않는다
        val posted = listOf(
            line("dep_2", LedgerReasons.DEPOSIT_FINALIZED, high, "5"),
            line("dep_3", LedgerReasons.DEPOSIT_FINALIZED, low, "7"),
        )
        whileOtherHolds(lock(low), posted) { other ->
            // high를 원장이 먼저 잡았다면 여기서 서로 기다려 데드락(40P01)이 난다
            other.createStatement().execute(lock(high))
        }

        assertThat(balances()).isEqualTo(mapOf(low.address to "8", high.address to "6"))
        assertThat(lineSums()).isEqualTo(balances())
    }

    @Test
    fun `다른 확정이 같은 새 잔고 행을 넣는 중이면 기다렸다가 그 값에 더한다`() {
        val first = "INSERT INTO bcm_addr_bal_m VALUES ('${depositA.network}', '${depositA.address}', 'USDC', 4)"

        whileOtherHolds(first, listOf(line("dep_1", LedgerReasons.DEPOSIT_FINALIZED, depositA, "5"))) {}

        assertThat(balances()).isEqualTo(mapOf(depositA.address to "9"))
    }

    // --- 확정 종류 — bctx 접미어를 받아 그 확정의 줄들(입력 순서는 종류끼리 서로 반대로)

    private val kinds: List<(String) -> List<LedgerLine>> = listOf(
        // 레그 셋 입금 입력 — 입금 셋을 한 트랜잭션에(deposit.md 3.1절). 입력 순서 A → B → 옴니버스는 아래 집금·내부 이동과 반대
        { s ->
            listOf(
                line("dep_${s}a", LedgerReasons.DEPOSIT_FINALIZED, depositA, "2"),
                line("dep_${s}b", LedgerReasons.DEPOSIT_FINALIZED, depositB, "3"),
                line("dep_${s}o", LedgerReasons.DEPOSIT_FINALIZED, omnibus, "4"),
            )
        },
        // 집금 — 입금 주소 A → 옴니버스, 입력 순서 옴니버스 → A
        { s ->
            listOf(
                line("trf_${s}s", LedgerReasons.SWEEP_FINALIZED_IN, omnibus, "1.5"),
                line("trf_${s}s", LedgerReasons.SWEEP_FINALIZED_OUT, depositA, "-1.5"),
            )
        },
        // 레그 둘 내부 이동 — 옴니버스 → 입금 주소 B·A, 입력 순서 옴니버스 → B → A
        { s ->
            listOf(
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_OUT, omnibus, "-0.25", leg = 0),
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_IN, depositB, "0.25", leg = 0),
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_OUT, omnibus, "-0.5", leg = 1),
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_IN, depositA, "0.5", leg = 1),
            )
        },
        // 한 줄 입금
        { s -> listOf(line("dep_${s}x", LedgerReasons.DEPOSIT_FINALIZED, omnibus, "10")) },
    )

    // --- 도우미

    private fun confirm(lines: List<LedgerLine>) = tx.executeWithoutResult { ledger.post(lines) }

    private fun line(bctx: String, reason: String, at: LedgerTestData.Address, amount: String, leg: Int = 0) =
        LedgerLine(bctx, leg, reason, at.network, at.address, "USDC", BigDecimal(amount))

    private fun lock(at: LedgerTestData.Address) =
        "UPDATE bcm_addr_bal_m SET bal_amt = bal_amt WHERE wllt_addr = '${at.address}' AND tkn_smbl = 'USDC'"

    /**
     * 다른 확정(표 소유자 연결, 커밋 전)이 [held]로 잔고 행을 잡은 동안 [lines]를 원장에 쓰고, 원장 쓰기가 잠금을 기다리기
     * 시작하면 [then]을 한 뒤 다른 확정을 커밋한다. 원장 쓰기가 끝날 때까지 기다린다.
     */
    private fun whileOtherHolds(held: String, lines: List<LedgerLine>, then: (Connection) -> Unit) {
        val pool = Executors.newSingleThreadExecutor()
        try {
            TestDatabase.owner().use { other ->
                other.autoCommit = false
                other.createStatement().execute(held)
                val posting = pool.submit { confirm(lines) }
                waitUntilBlocked(posting)
                then(other)
                other.commit()
                posting.get(1, TimeUnit.MINUTES)
            }
        } finally {
            pool.shutdownNow()
        }
    }

    /** 원장 쓰기가 잔고 행 잠금을 기다리기 시작할 때까지 — 그 전에 끝나면 그 결과(예외)를 바로 낸다. */
    private fun waitUntilBlocked(posting: Future<*>) {
        val until = System.nanoTime() + TimeUnit.SECONDS.toNanos(30)
        while (LedgerTestData.rows(WAITING).single() == "0") {
            if (posting.isDone) {
                posting.get()
                error("원장 쓰기가 잠금을 기다리지 않고 끝났다")
            }
            check(System.nanoTime() < until) { "원장 쓰기가 잠금을 기다리지 않았다" }
            Thread.sleep(20)
        }
    }

    /** 주소 → 잔고(끝 0 없이). */
    private fun balances(): Map<String, String> = LedgerTestData
        .rows("SELECT wllt_addr, bal_amt FROM bcm_addr_bal_m")
        .associate { it.split(" ").let { (a, b) -> a to BigDecimal(b).stripTrailingZeros().toPlainString() } }

    /** 주소 → 내역 합(끝 0 없이). */
    private fun lineSums(): Map<String, String> = LedgerTestData
        .rows("SELECT wllt_addr, sum(dlt_amt) FROM bcm_addr_bal_l GROUP BY wllt_addr")
        .associate { it.split(" ").let { (a, b) -> a to BigDecimal(b).stripTrailingZeros().toPlainString() } }

    private companion object {
        /** 잔고 행 잠금을 기다리는 원장 쓰기 세션 수. */
        const val WAITING =
            "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' AND query LIKE 'INSERT INTO bcm_addr_bal_m%'"
    }
}
