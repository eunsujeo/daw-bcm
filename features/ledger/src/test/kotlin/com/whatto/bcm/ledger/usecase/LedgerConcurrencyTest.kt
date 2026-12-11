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
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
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
    fun `레그 둘 입금 입력·반대 순서 집금·레그 둘 내부 이동·한 줄 입금이 동시에 — 데드락 없음, 첫 행 동시 넣기 포함, 잔고 = 내역 합`() {
        val threads = 8
        val rounds = 30
        val gate = CountDownLatch(1)
        val pool = Executors.newFixedThreadPool(threads)
        // 시험 시작 때 잔고 행이 없다 — 첫 문장들이 같은 새 행을 동시에 넣는다
        val futures = (0 until threads).map { t ->
            pool.submit<Unit> {
                gate.await()
                repeat(rounds) { i -> confirm(kinds[(t + i) % kinds.size]("t$t-$i")) }
            }
        }
        gate.countDown()
        val errors = futures.mapNotNull { runCatching { it.get(2, TimeUnit.MINUTES) }.exceptionOrNull() }
        pool.shutdown()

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

        TestDatabase.owner().use { other ->
            other.autoCommit = false
            // 다른 확정이 키 순서로 앞 키(low)를 잡는다
            other.createStatement().execute(lock(low))
            val pool = Executors.newSingleThreadExecutor()
            // 입력은 high → low 순서 — 원장이 키 순서로 잠그면 low에서 기다리고 high는 잡지 않는다
            val posting = pool.submit {
                confirm(
                    listOf(
                        line("dep_2", LedgerReasons.DEPOSIT_FINALIZED, high, "5"),
                        line("dep_3", LedgerReasons.DEPOSIT_FINALIZED, low, "7"),
                    ),
                )
            }
            waitUntilBlocked()
            // high를 원장이 먼저 잡았다면 여기서 서로 기다려 데드락(40P01)이 난다
            other.createStatement().execute(lock(high))
            other.commit()
            posting.get(1, TimeUnit.MINUTES)
            pool.shutdown()
        }

        assertThat(balances()).isEqualTo(mapOf(low.address to "8", high.address to "6"))
        assertThat(lineSums()).isEqualTo(balances())
    }

    // --- 확정 종류 — bctx 접미어를 받아 그 확정의 줄들(입력 순서는 일부러 키 순서와 다르게)

    private val kinds: List<(String) -> List<LedgerLine>> = listOf(
        // 레그 둘 입금 입력 — 입금 둘을 한 트랜잭션에(deposit.md 3.1절)
        { s ->
            listOf(
                line("dep_${s}b", LedgerReasons.DEPOSIT_FINALIZED, depositB, "3"),
                line("dep_${s}a", LedgerReasons.DEPOSIT_FINALIZED, depositA, "2"),
            )
        },
        // 집금 — 입금 주소 A → 옴니버스
        { s ->
            listOf(
                line("trf_${s}s", LedgerReasons.SWEEP_FINALIZED_IN, omnibus, "1.5"),
                line("trf_${s}s", LedgerReasons.SWEEP_FINALIZED_OUT, depositA, "-1.5"),
            )
        },
        // 레그 둘 내부 이동 — 옴니버스 → 입금 주소 B·A
        { s ->
            listOf(
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_OUT, omnibus, "-0.25", leg = 0),
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_IN, depositB, "0.25", leg = 0),
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_OUT, omnibus, "-0.5", leg = 1),
                line("trf_${s}i", LedgerReasons.INTERNAL_FINALIZED_IN, depositA, "0.5", leg = 1),
            )
        },
        // 한 줄 입금
        { s -> listOf(line("dep_${s}o", LedgerReasons.DEPOSIT_FINALIZED, omnibus, "10")) },
    )

    // --- 도우미

    private fun confirm(lines: List<LedgerLine>) = tx.executeWithoutResult { ledger.post(lines) }

    private fun line(bctx: String, reason: String, at: LedgerTestData.Address, amount: String, leg: Int = 0) =
        LedgerLine(bctx, leg, reason, at.network, at.address, "USDC", BigDecimal(amount))

    private fun lock(at: LedgerTestData.Address) =
        "UPDATE bcm_addr_bal_m SET bal_amt = bal_amt WHERE wllt_addr = '${at.address}' AND tkn_smbl = 'USDC'"

    /** 원장 쓰기가 행 잠금을 기다리기 시작할 때까지. */
    private fun waitUntilBlocked() {
        val until = System.nanoTime() + TimeUnit.SECONDS.toNanos(30)
        while (LedgerTestData.rows("SELECT count(*) FROM pg_locks WHERE NOT granted").single() == "0") {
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
}
