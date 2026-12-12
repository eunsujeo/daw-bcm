package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import com.whatto.bcm.transfer.usecase.ProcessTransfers
import org.assertj.core.api.Assertions.assertThat
import java.math.BigDecimal
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** 동시 시험 바탕 — 출금 Pool(USDC 100, 처음 잔고도 내역 한 줄)에서 출금 스물·내부 이동 열을 넣고 실행기 여럿을 돌린다. */
class RacingRun {
    val pool: LedgerTestData.Address
    val omnibus: LedgerTestData.Address
    val ids: List<String>

    init {
        RoleSql.owner(
            "TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_evnt_otbx_l",
        )
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false")
        LedgerTestData.clear()
        pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
        omnibus = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        LedgerTestData.balance(pool, "USDC", "100")
        RoleSql.owner(
            "INSERT INTO bcm_addr_bal_l (bctx_id, leg_no, rsn_cd, ntwk_cd, wllt_addr, tkn_smbl, dlt_amt, " +
                "frst_reg_dttm) VALUES ('seed', 0, 'SEED', '${pool.network}', '${pool.address}', 'USDC', 100, now())",
        )
        val withdrawals = List(20) { seed("WITHDRAWAL", TO, "1") }
        ids = withdrawals + List(10) { seed("INTERNAL_TRANSFER", omnibus.address, "2") }
    }

    /** 실행기 [workers]개가 열린 송금이 없을 때까지(또는 2분) 처리 한 바퀴를 되풀이한다. 실행기의 예외는 시험 실패. */
    fun run(process: ProcessTransfers, workers: Int = 8) {
        val executors = Executors.newFixedThreadPool(workers)
        val deadline = System.nanoTime() + TimeUnit.MINUTES.toNanos(2)
        val runs = List(workers) {
            executors.submit {
                while (System.nanoTime() < deadline) {
                    // 고를 것이 없을 때만 열린 송금을 센다(바퀴마다 DB 연결을 열지 않게)
                    if (!process.runOnce()) {
                        if (open() == 0) break
                        Thread.sleep(10)
                    }
                }
            }
        }
        executors.shutdown()
        check(executors.awaitTermination(3, TimeUnit.MINUTES)) { "실행기가 3분 안에 끝나지 않았다" }
        runs.forEach { it.get() }
    }

    /**
     * 끝 상태 — 열린 송금 없음, 모두 보류 없이 확정, 송금마다 벤더 만들기 한 번·시도 하나, 이벤트 BROADCAST·CONFIRMED·FINALIZED
     * 하나씩, 잔고 = 내역 합(Pool 100 − 출금 20 − 내부 이동 20 = 60, 옴니버스 20).
     */
    fun assertSafe(vendor: RacingVendor) {
        assertThat(open()).describedAs("열린 송금").isZero()
        assertThat(LedgerTestData.rows("SELECT DISTINCT trf_stcd || ' ' || coalesce(hold_rsn_cd, '-') FROM bcm_trf_m"))
            .containsExactly("FINALIZED -")
        assertThat(vendor.submitted).hasSize(ids.size).doesNotHaveDuplicates()
        assertThat(LedgerTestData.rows("SELECT count(*), count(DISTINCT trf_id) FROM bcm_trf_atmp_m"))
            .containsExactly("${ids.size} ${ids.size}")
        assertThat(eventOrders()).hasSize(ids.size).containsOnly("BROADCAST,CONFIRMED,FINALIZED")
        assertThat(balances()).isEqualTo(lineSums())
            .containsEntry(pool.address, "60")
            .containsEntry(omnibus.address, "20")
    }

    fun open(): Int = LedgerTestData
        .rows("SELECT count(*) FROM bcm_trf_m WHERE trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')")
        .single()
        .toInt()

    /** 송금마다 이벤트 상태 순서. */
    fun eventOrders(): List<String> = LedgerTestData.rows(
        "SELECT string_agg(evnt_body->>'status', ',' ORDER BY evnt_seq) FROM bcm_evnt_otbx_l GROUP BY bctx_id",
    )

    /** 주소 → 잔고(끝 0 없이). */
    fun balances(): Map<String, String> = LedgerTestData
        .rows("SELECT wllt_addr, bal_amt FROM bcm_addr_bal_m")
        .associate { it.split(" ").let { (a, b) -> a to BigDecimal(b).stripTrailingZeros().toPlainString() } }

    /** 주소 → 내역 합(끝 0 없이). */
    fun lineSums(): Map<String, String> = LedgerTestData
        .rows("SELECT wllt_addr, sum(dlt_amt) FROM bcm_addr_bal_l GROUP BY wllt_addr")
        .associate { it.split(" ").let { (a, b) -> a to BigDecimal(b).stripTrailingZeros().toPlainString() } }

    private fun seed(type: String, to: String, amount: String): String {
        val id = Ids.next("trf")
        val ext = "ext-${Ids.next("x")}"
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, next_run_dttm, " +
                "frst_reg_dttm, stts_chng_dttm) VALUES ('$id', '$type', '$ext', 'tid-$ext', 'ETHEREUM_SEPOLIA', " +
                "'${pool.address}', 'REQUESTED', now(), now() - interval '1 minute', now() - interval '1 minute')",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_leg_l (trf_id, leg_no, tkn_smbl, amt, rcv_addr) " +
                "VALUES ('$id', 0, 'USDC', $amount, '$to')",
        )
        return id
    }

    private companion object {
        const val TO = "0x00000000000000000000000000000000000000a1"
    }
}
