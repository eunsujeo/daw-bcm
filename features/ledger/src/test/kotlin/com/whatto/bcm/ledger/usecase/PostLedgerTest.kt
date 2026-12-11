package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.extension.ExtendWith
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.system.CapturedOutput
import org.springframework.boot.test.system.OutputCaptureExtension
import org.springframework.context.annotation.Import
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import java.math.BigDecimal

@SpringBootTest(classes = [LedgerTestApp::class], properties = [LedgerTestApp.EXECUTOR_ROLE])
@Import(TestDatabase::class)
@ExtendWith(OutputCaptureExtension::class)
class PostLedgerTest(
    @Autowired private val ledger: PostLedger,
    @Autowired private val balances: AddressBalances,
    @Autowired transactions: PlatformTransactionManager,
) {
    private val tx = TransactionTemplate(transactions)
    private lateinit var deposit: LedgerTestData.Address
    private lateinit var omnibus: LedgerTestData.Address
    private lateinit var treasury: LedgerTestData.Address
    private lateinit var pool: LedgerTestData.Address

    @BeforeEach
    fun seed() {
        LedgerTestData.clear()
        deposit = LedgerTestData.address()
        omnibus = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        treasury = LedgerTestData.address(purpose = "BANK_TREASURY")
        pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
    }

    @Test
    fun `확정 기능의 역할로 붙는다`(@Autowired jdbc: JdbcClient) {
        assertThat(jdbc.sql("SELECT current_user").query(String::class.java).single()).isEqualTo("bcm_executor")
    }

    @Test
    fun `입금 한 줄 — 잔고 행이 생기고 내역 한 줄`() {
        confirm(line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "100.5"))

        assertThat(balance(deposit)).isEqualTo("100.5")
        assertThat(lines()).containsExactly("dep_1 0 DEPOSIT_FINALIZED ${deposit.address} USDC 100.5")
    }

    @Test
    fun `내부 이동 묶음 — 같은 보낸 주소의 줄 둘을 합쳐 더하고 내역은 네 줄`() {
        confirm(line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, omnibus, "100"))

        confirm(
            line("trf_1", 0, LedgerReasons.INTERNAL_FINALIZED_OUT, omnibus, "-25"),
            line("trf_1", 0, LedgerReasons.INTERNAL_FINALIZED_IN, treasury, "25"),
            line("trf_1", 1, LedgerReasons.INTERNAL_FINALIZED_OUT, omnibus, "-10"),
            line("trf_1", 1, LedgerReasons.INTERNAL_FINALIZED_IN, pool, "10"),
        )

        assertThat(listOf(balance(omnibus), balance(treasury), balance(pool))).containsExactly("65", "25", "10")
        assertThat(lines("trf_1")).containsExactlyInAnyOrder(
            "trf_1 0 INTERNAL_FINALIZED_IN ${treasury.address} USDC 25",
            "trf_1 0 INTERNAL_FINALIZED_OUT ${omnibus.address} USDC -25",
            "trf_1 1 INTERNAL_FINALIZED_IN ${pool.address} USDC 10",
            "trf_1 1 INTERNAL_FINALIZED_OUT ${omnibus.address} USDC -10",
        )
    }

    @Test
    fun `집금 — 레그 0에 입금 주소 빼기·옴니버스 더하기 두 줄`() {
        confirm(line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "100"))

        confirm(
            line("trf_s", 0, LedgerReasons.SWEEP_FINALIZED_OUT, deposit, "-100"),
            line("trf_s", 0, LedgerReasons.SWEEP_FINALIZED_IN, omnibus, "100"),
        )

        assertThat(listOf(balance(deposit), balance(omnibus))).containsExactly("0", "100")
        assertThat(lines("trf_s")).containsExactly(
            "trf_s 0 SWEEP_FINALIZED_IN ${omnibus.address} USDC 100",
            "trf_s 0 SWEEP_FINALIZED_OUT ${deposit.address} USDC -100",
        )
    }

    @Test
    fun `같은 (BCTX id, 레그, 사유)면 경보하고 먼저 더한 다른 키까지 트랜잭션 전체가 되돌아간다`(output: CapturedOutput) {
        confirm(line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "100"))

        assertThatThrownBy {
            confirm(
                line("dep_2", 0, LedgerReasons.DEPOSIT_FINALIZED, omnibus, "7"),
                line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "100"),
            )
        }.isInstanceOf(LedgerDuplicateException::class.java)

        assertThat(listOf(balance(deposit), balance(omnibus))).containsExactly("100", "0")
        assertThat(lines()).containsExactly("dep_1 0 DEPOSIT_FINALIZED ${deposit.address} USDC 100")
        assertThat(output.out).contains("alert=LEDGER_DUPLICATE bctxId=dep_1 leg=0 reason=DEPOSIT_FINALIZED")
    }

    @Test
    fun `부른 쪽이 되돌리면 잔고·내역도 없다`() {
        assertThatThrownBy {
            tx.executeWithoutResult {
                ledger.post(listOf(line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "100")))
                error("확정 기능의 뒤 쓰기 실패")
            }
        }.hasMessage("확정 기능의 뒤 쓰기 실패")

        assertThat(balance(deposit)).isEqualTo("0")
        assertThat(LedgerTestData.rows("SELECT count(*) FROM bcm_addr_bal_m")).containsExactly("0")
        assertThat(lines()).isEmpty()
    }

    @Test
    fun `음수 잔고는 반영하고 커밋된 뒤에만 경보 — 되돌리면 경보 없음`(output: CapturedOutput) {
        val alert = "alert=LEDGER_NEGATIVE_BALANCE network=ETHEREUM_SEPOLIA address=${pool.address} symbol=USDC"

        assertThatThrownBy {
            tx.executeWithoutResult {
                ledger.post(listOf(line("trf_x", 0, LedgerReasons.TRANSFER_FINALIZED, pool, "-5")))
                error("되돌림")
            }
        }.hasMessage("되돌림")
        val afterRollback = output.out.contains(alert)
        var beforeCommit = true
        tx.executeWithoutResult {
            ledger.post(listOf(line("trf_1", 0, LedgerReasons.TRANSFER_FINALIZED, pool, "-5")))
            beforeCommit = output.out.contains(alert)
        }

        assertThat(afterRollback).isFalse()
        assertThat(beforeCommit).isFalse()
        assertThat(output.out).contains("$alert balance=-5")
        assertThat(balance(pool)).isEqualTo("-5")
    }

    @Test
    fun `주소 잔고 읽기 — 행이 없으면 0, 넣은 소수 자리 그대로`() {
        confirm(line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "11.00"))

        val missing = balances.of("ETHEREUM_SEPOLIA", omnibus.address, "USDC")
        val other = balances.of("ETHEREUM_SEPOLIA", deposit.address, "KRWK")

        assertThat(missing).isEqualByComparingTo("0")
        assertThat(other).isEqualByComparingTo("0")
        assertThat(balances.of("ETHEREUM_SEPOLIA", deposit.address, "USDC").toPlainString()).isEqualTo("11.00")
    }

    @Test
    fun `트랜잭션 밖·모르는 사유·사유와 부호가 다름·음수 레그면 아무것도 쓰지 않고 거절`() {
        val good = line("dep_1", 0, LedgerReasons.DEPOSIT_FINALIZED, deposit, "1")

        assertThatThrownBy { ledger.post(listOf(good)) }.isInstanceOf(IllegalStateException::class.java)
        listOf(
            good.copy(reason = "DEPOSIT_REVERSED"),
            good.copy(amount = BigDecimal("-1")),
            good.copy(amount = BigDecimal.ZERO),
            good.copy(reason = LedgerReasons.TRANSFER_FINALIZED),
            good.copy(leg = -1),
        ).forEach { bad ->
            assertThatThrownBy { tx.executeWithoutResult { ledger.post(listOf(good.copy(bctxId = "dep_ok"), bad)) } }
                .describedAs(bad.toString())
                .isInstanceOf(IllegalArgumentException::class.java)
        }
        assertThatThrownBy { tx.executeWithoutResult { ledger.post(emptyList()) } }
            .isInstanceOf(IllegalArgumentException::class.java)

        assertThat(lines()).isEmpty()
    }

    // --- 도우미

    private fun confirm(vararg lines: LedgerLine) = tx.executeWithoutResult { ledger.post(lines.toList()) }

    private fun line(bctx: String, leg: Int, reason: String, at: LedgerTestData.Address, amount: String) =
        LedgerLine(bctx, leg, reason, at.network, at.address, "USDC", BigDecimal(amount))

    private fun balance(at: LedgerTestData.Address): String =
        balances.of(at.network, at.address, "USDC").toPlainString()

    private fun lines(bctx: String? = null): List<String> = LedgerTestData.rows(
        "SELECT bctx_id, leg_no, rsn_cd, wllt_addr, tkn_smbl, dlt_amt FROM bcm_addr_bal_l " +
            (bctx?.let { "WHERE bctx_id = '$it' " } ?: "") + "ORDER BY bctx_id, leg_no, rsn_cd",
    )
}
