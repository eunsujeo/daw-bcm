package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.common.testing.RoleDb
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import com.whatto.bcm.transfer.store.RecheckStore
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test

/** 입금 처리가 부를 일 둘(transfer.md 7절) — 앱 역할 bcm_relay로. 바꾸는 것은 다음 실행 시각뿐이다. */
class TransferRechecksTest {
    private val db = RoleDb("bcm_relay")
    private val rechecks = TransferRechecks(RecheckStore(db.jdbc))
    private val from = LedgerTestData.address().address
    private val to = LedgerTestData.address().address

    @BeforeEach
    fun clear() = RoleSql.owner("TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m")

    @AfterEach
    fun close() = db.close()

    @Test
    fun `송금 재확인 요청 — 열리고(보류 포함) 선점 중이 아닌 송금만 다음 실행을 지금으로`() {
        val open = transfer(vendorId = "vt-open")
        val held = transfer(vendorId = "vt-held", hold = "UNKNOWN_OUTCOME")
        val leased = transfer(vendorId = "vt-leased", lease = "other")
        val done = transfer(vendorId = "vt-done", status = "FINALIZED")
        val failed = transfer(vendorId = "vt-failed", status = "FAILED")
        val dropped = transfer(vendorId = "vt-dropped", status = "DROPPED")

        val results = listOf("vt-open", "vt-held", "vt-leased", "vt-done", "vt-failed", "vt-dropped", "vt-none")
            .map { rechecks.recheck(it) }

        assertThat(results).containsExactly(true, true, false, false, false, false, false)
        assertThat(due(open, held, leased, done, failed, dropped)).containsExactly(
            "$open true",
            "$held true",
            "$leased false",
            "$done null",
            "$failed null",
            "$dropped null",
        )
    }

    @Test
    fun `도착 확인 — 그 네트워크의 내부 이동이 그 txHash를 가졌으면 종결이어도 그대로 둔다`() {
        val known = transfer(txHash = "0xknown", status = "FINALIZED")
        val open = transfer(txHash = "0xopen")

        val result = rechecks.internalArrival(arrival(txHash = "0xknown"))

        assertThat(result).isEqualTo(ArrivalResult.KNOWN)
        assertThat(due(known, open)).containsExactly("$known null", "$open false")
    }

    @Test
    fun `도착 확인 — 해시를 모르면 같은 보낸 주소·받는 주소·자산의 열린 내부 이동을 당긴다, 선점 중이면 그대로`() {
        val open = transfer()
        val leased = transfer(lease = "other")
        val otherLeg = transfer(to = LedgerTestData.address().address)

        val result = rechecks.internalArrival(arrival())

        assertThat(result).isEqualTo(ArrivalResult.RECHECK_REQUESTED)
        assertThat(due(open, leased, otherLeg)).containsExactly("$open true", "$leased false", "$otherLeg false")
    }

    @Test
    fun `도착 확인 — 찾은 열린 내부 이동이 모두 선점 중이어도 찾음, 다음 실행은 그대로`() {
        val leased = transfer(lease = "other")
        val held = transfer(lease = "other", hold = "UNKNOWN_OUTCOME")

        val result = rechecks.internalArrival(arrival())

        assertThat(result).isEqualTo(ArrivalResult.RECHECK_REQUESTED)
        assertThat(due(leased, held)).containsExactly("$leased false", "$held false")
    }

    @Test
    fun `도착 확인 — 같은 해시라도 출금이거나 다른 네트워크면 내부 이동이 아니다`() {
        transfer(type = "WITHDRAWAL", txHash = "0xsame")
        transfer(network = "BASE_SEPOLIA", txHash = "0xsame", from = LedgerTestData.address("BASE_SEPOLIA").address)

        val result = rechecks.internalArrival(arrival(txHash = "0xsame", to = LedgerTestData.address().address))

        assertThat(result).isEqualTo(ArrivalResult.NOT_FOUND)
    }

    @Test
    fun `도착 확인 — 받는 주소·자산·보낸 주소·종류·열림 가운데 하나라도 다르면 없음, 아무것도 바꾸지 않는다`() {
        val rows = listOf(
            transfer(to = LedgerTestData.address().address),
            transfer(symbol = "KRWK"),
            transfer(from = LedgerTestData.address().address),
            transfer(type = "WITHDRAWAL"),
            transfer(status = "FINALIZED"),
            transfer(status = "FAILED"),
            transfer(status = "DROPPED"),
        )

        val result = rechecks.internalArrival(arrival())

        assertThat(result).isEqualTo(ArrivalResult.NOT_FOUND)
        assertThat(due(*rows.toTypedArray())).noneMatch { it.endsWith(" true") }
    }

    private fun arrival(txHash: String = "0xnew", to: String = this.to) =
        InternalArrival("ETHEREUM_SEPOLIA", txHash, from, to, "USDC")

    private fun transfer(
        type: String = "INTERNAL_TRANSFER",
        network: String = "ETHEREUM_SEPOLIA",
        from: String = this.from,
        to: String = this.to,
        symbol: String = "USDC",
        status: String = "BROADCAST",
        lease: String? = null,
        vendorId: String? = null,
        txHash: String? = null,
        hold: String? = null,
    ): String {
        val id = Ids.next("trf")
        val closed = status in setOf("FINALIZED", "FAILED", "DROPPED")
        val reason = when (status) {
            "FAILED" -> "'VENDOR_FAILED'"
            "DROPPED" -> "'DROPPED_BY_CHAIN'"
            else -> "NULL"
        }
        val held = hold?.let { "'$it', now()" } ?: "NULL, NULL"
        val nextRun = if (closed) "NULL" else "now() + interval '1 hour'"
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, fail_rsn_cd, " +
                "hold_rsn_cd, held_dttm, sbmt_dttm, lease_tkn, next_run_dttm, frst_reg_dttm, stts_chng_dttm) VALUES " +
                "('$id', '$type', 'ext-$id', 'tid-$id', '$network', '$from', '$status', $reason, $held, now(), " +
                "${lease?.let { "'$it'" } ?: "NULL"}, $nextRun, now(), now())",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_leg_l (trf_id, leg_no, tkn_smbl, amt, rcv_addr) VALUES ('$id', 0, '$symbol', 1, '$to')",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, vndr_trf_id, tx_hash, frst_reg_dttm) VALUES " +
                "('$id', 1, 'x', ${vendorId?.let { "'$it'" } ?: "NULL"}, ${txHash?.let { "'$it'" } ?: "NULL"}, now())",
        )
        return id
    }

    /** 송금마다 "id 다음 실행이 지났는지"(종결이면 null). */
    private fun due(vararg ids: String): List<String> = ids.map { id ->
        LedgerTestData.rows(
            "SELECT trf_id, CASE WHEN next_run_dttm IS NULL THEN 'null' WHEN next_run_dttm <= now() THEN 'true' " +
                "ELSE 'false' END FROM bcm_trf_m WHERE trf_id = '$id'",
        ).single()
    }
}
