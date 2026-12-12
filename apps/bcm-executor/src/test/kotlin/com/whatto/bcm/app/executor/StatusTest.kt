package com.whatto.bcm.app.executor

import com.whatto.bcm.app.executor.FakeTransfers.Companion.body
import com.whatto.bcm.app.executor.FakeTransfers.Companion.pending
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import com.whatto.bcm.ledger.usecase.LedgerDuplicateException
import com.whatto.bcm.transfer.port.FailureReason
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorHoldReason
import com.whatto.bcm.transfer.port.VendorResponse
import com.whatto.bcm.transfer.usecase.ProcessTransfers
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.extension.ExtendWith
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.context.TestConfiguration
import org.springframework.boot.test.system.CapturedOutput
import org.springframework.boot.test.system.OutputCaptureExtension
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.context.annotation.Primary
import java.time.Instant

/** 상태 확인·종결·원장(transfer.md 3.1·5절) — 실제 DB, 시험 벤더. 벤더 id가 있는 송금부터 시작한다. */
@SpringBootTest(
    properties = ["bcm.provider=local", "bcm.api-env=http://localhost:18080", "bcm.transfer-run-interval=PT1H"],
)
@Import(TestDatabase::class, RecordedBinding::class, StatusTest.Vendor::class)
@ExtendWith(OutputCaptureExtension::class)
class StatusTest(@Autowired private val process: ProcessTransfers, @Autowired private val vendor: FakeTransfers) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        fun fakeTransfers() = FakeTransfers()

        @Bean
        @Primary
        fun testTransferPort(fake: FakeTransfers): TransferPort = fake
    }

    private lateinit var pool: LedgerTestData.Address

    @BeforeEach
    fun clean() {
        RoleSql.owner(
            "TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m, bcm_evnt_otbx_l",
        )
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false")
        LedgerTestData.clear()
        vendor.reset()
        pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
    }

    @Test
    fun `진행 중 — 벤더 상태가 같으면 아무것도 남기지 않고, 바뀌면 시도의 벤더 상태와 응답만 남긴다`() {
        val id = submitted()

        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.status = { pending("Executing") }
        process.runOnce()

        assertThat(vendor.statusAsked.map { it.second }).containsExactly("vt-$id", "vt-$id")
        assertThat(vendor.statusAsked[0].first.requestKey).isEqualTo("$id-a1")
        assertThat(state(id)).isEqualTo("SUBMITTED null null null 30")
        assertThat(rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m")).containsExactly("Executing null")
        assertThat(rows("SELECT rsp_knd_cd, convert_from(rsp_body, 'UTF8') FROM bcm_trf_rsp_l"))
            .containsExactly("STATUS {\"status\":\"Executing\"}")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l") + events()).isEmpty()
    }

    @Test
    fun `전파됨 — BROADCAST·처음 본 해시·바뀐 시각, 이벤트 BROADCAST(벤더 시각), 같은 해시를 다시 봐도 그대로`() {
        val id = submitted()
        vendor.status = { pending("Broadcasted", HASH, AT) }

        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()

        assertThat(state(id)).isEqualTo("BROADCAST null null null 30")
        assertThat(one("SELECT stts_chng_dttm > now() - interval '1 minute' FROM bcm_trf_m")).isEqualTo("t")
        assertThat(rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m")).containsExactly("Broadcasted $HASH")
        assertThat(rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l")).containsExactly("BROADCAST null")
        assertThat(events()).containsExactly("1 BROADCAST $HASH $AT_TEXT null")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("STATUS")
    }

    @Test
    fun `처음 본 것이 확정 — FINALIZED·다음 실행 없음, BROADCAST·CONFIRMED·FINALIZED 같은 해시·시각, 원장 보낸 주소 −`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = submitted(amount = "10.5")
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", HASH, AT) }

        process.runOnce()

        assertThat(state(id)).isEqualTo("FINALIZED null null null null")
        assertThat(events()).containsExactly(
            "1 BROADCAST $HASH $AT_TEXT null",
            "2 CONFIRMED $HASH $AT_TEXT null",
            "3 FINALIZED $HASH $AT_TEXT null",
        )
        assertThat(rows("SELECT bctx_id, leg_no, rsn_cd, wllt_addr, tkn_smbl, dlt_amt FROM bcm_addr_bal_l"))
            .containsExactly("$id 0 TRANSFER_FINALIZED ${pool.address} USDC -10.5")
        assertThat(
            rows("SELECT bal_amt FROM bcm_addr_bal_m WHERE wllt_addr = '${pool.address}'"),
        ).containsExactly("89.5")
        assertThat(rows("SELECT trf_stcd FROM bcm_trf_trns_l")).containsExactly("FINALIZED")
        assertThat(process.runOnce()).isFalse()
    }

    @Test
    fun `전파됨 뒤 확정 — 못 본 CONFIRMED·FINALIZED만 이어서`() {
        val id = submitted()
        vendor.status = { pending("Broadcasted", HASH, AT) }
        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", HASH, LATER) }

        process.runOnce()

        assertThat(state(id)).isEqualTo("FINALIZED null null null null")
        assertThat(events()).containsExactly(
            "1 BROADCAST $HASH $AT_TEXT null",
            "2 CONFIRMED $HASH $LATER_TEXT null",
            "3 FINALIZED $HASH $LATER_TEXT null",
        )
    }

    @Test
    fun `내부 이동 확정 — 원장 보낸 주소 −·받은 주소 +, 이벤트에 받는 계정`() {
        val omnibus = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        val id = submitted(type = "INTERNAL_TRANSFER", to = omnibus.address, amount = "3")
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", HASH, AT) }

        process.runOnce()

        assertThat(rows("SELECT rsn_cd, wllt_addr, dlt_amt FROM bcm_addr_bal_l ORDER BY dlt_amt")).containsExactly(
            "INTERNAL_FINALIZED_OUT ${pool.address} -3",
            "INTERNAL_FINALIZED_IN ${omnibus.address} 3",
        )
        assertThat(one("SELECT evnt_body->'legs'->0->>'toAccountId' FROM bcm_evnt_otbx_l WHERE evnt_seq = 3"))
            .isEqualTo(omnibus.accountId)
        assertThat(state(id)).startsWith("FINALIZED ")
    }

    @Test
    fun `체인 전 실패 — FAILED·사유, 이벤트 FAILED 하나(txHash null, 벤더 시각이 없으면 바뀐 시각), 원장 없음`() {
        val id = submitted()
        vendor.status = {
            StatusReply.Failed(body("Failed"), "Failed", FailureReason.INSUFFICIENT_FUNDS, null, null)
        }

        process.runOnce()

        assertThat(state(id)).isEqualTo("FAILED null INSUFFICIENT_FUNDS null null")
        val changed = one(
            "SELECT to_char(stts_chng_dttm AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.MS\"Z\"') FROM bcm_trf_m",
        )
        assertThat(events()).containsExactly("1 FAILED null $changed INSUFFICIENT_FUNDS")
        assertThat(rows("SELECT bctx_id FROM bcm_addr_bal_l")).isEmpty()
    }

    @Test
    fun `해시 있는 실패·빠짐 — 앞 BROADCAST를 같은 해시·시각으로 함께, 빠짐은 DROPPED_BY_CHAIN`() {
        val failed = submitted()
        val dropped = submitted()
        vendor.status = {
            if (it == "vt-$failed") {
                StatusReply.Failed(body("Failed"), "Failed", FailureReason.ONCHAIN_REVERTED, HASH, AT)
            } else {
                StatusReply.Dropped(body("Dropped"), "Dropped", OTHER_HASH, AT)
            }
        }

        process.runOnce()
        process.runOnce()

        assertThat(state(failed)).isEqualTo("FAILED null ONCHAIN_REVERTED null null")
        assertThat(state(dropped)).isEqualTo("DROPPED null DROPPED_BY_CHAIN null null")
        assertThat(events(failed)).containsExactly(
            "1 BROADCAST $HASH $AT_TEXT null",
            "2 FAILED $HASH $AT_TEXT ONCHAIN_REVERTED",
        )
        assertThat(events(dropped)).containsExactly(
            "1 BROADCAST $OTHER_HASH $AT_TEXT null",
            "2 DROPPED $OTHER_HASH $AT_TEXT DROPPED_BY_CHAIN",
        )
    }

    @Test
    fun `앞서 본 해시와 다른 확정·해시가 사라진 실패 — 바꾸지 않고 보류(TX_HASH_CHANGED), 원장·이벤트 없음`(output: CapturedOutput) {
        val other = broadcast()
        val gone = broadcast()
        vendor.status = {
            if (it == "vt-$other") {
                StatusReply.Finalized(body("Confirmed"), "Confirmed", OTHER_HASH, AT)
            } else {
                StatusReply.Failed(body("Failed"), "Failed", FailureReason.VENDOR_FAILED, null, AT)
            }
        }

        process.runOnce()
        process.runOnce()

        assertThat(state(other)).isEqualTo("BROADCAST TX_HASH_CHANGED null held 600")
        assertThat(state(gone)).isEqualTo("BROADCAST TX_HASH_CHANGED null held 600")
        assertThat(rows("SELECT DISTINCT tx_hash FROM bcm_trf_atmp_m")).containsExactly(HASH)
        assertThat(rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l"))
            .containsExactly("BROADCAST TX_HASH_CHANGED", "BROADCAST TX_HASH_CHANGED")
        assertThat(events() + rows("SELECT bctx_id FROM bcm_addr_bal_l")).isEmpty()
        assertThat(output).contains("alert=TRANSFER_HELD bcTxId=$other holdReason=TX_HASH_CHANGED")
    }

    @Test
    fun `벤더가 판단 불가 — 보류(사유·시각), 보류 중 다른 판단 불가를 봐도 사유·시각·상태 기록 그대로`() {
        val id = submitted()
        vendor.status = { StatusReply.Hold(body("Weird"), "Weird", VendorHoldReason.UNJUDGEABLE_RESPONSE) }
        process.runOnce()
        val heldAt = one("SELECT held_dttm FROM bcm_trf_m")
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.status = { StatusReply.Hold(body("Failed"), "Failed", VendorHoldReason.MISSING_EVIDENCE) }

        process.runOnce()

        assertThat(state(id)).isEqualTo("SUBMITTED UNJUDGEABLE_RESPONSE null held 600")
        assertThat(one("SELECT held_dttm FROM bcm_trf_m")).isEqualTo(heldAt)
        assertThat(
            rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l"),
        ).containsExactly("SUBMITTED UNJUDGEABLE_RESPONSE")
        assertThat(rows("SELECT vndr_stcd FROM bcm_trf_atmp_m")).containsExactly("Failed")
    }

    @Test
    fun `보류 중 진행 중이면 보류 그대로, 종결을 보면 보류를 풀고 반영한다`() {
        val id = submitted()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'MISSING_EVIDENCE', held_dttm = now()")
        vendor.status = { pending("Broadcasted", HASH, AT) }
        process.runOnce()
        val whileHeld = state(id)
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", HASH, AT) }

        process.runOnce()

        assertThat(whileHeld).isEqualTo("SUBMITTED MISSING_EVIDENCE null held 600")
        assertThat(state(id)).isEqualTo("FINALIZED null null null null")
        assertThat(one("SELECT held_dttm FROM bcm_trf_m")).isNull()
        assertThat(events()).hasSize(3)
    }

    @Test
    fun `보류 중 진행 중에서 본 해시를 남겨, 뒤에 다른 해시로 확정되면 보류 그대로 — 원장·이벤트 없음`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = submitted()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'MISSING_EVIDENCE', held_dttm = now()")
        vendor.status = { pending("Broadcasted", HASH, AT) }
        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", OTHER_HASH, AT) }

        process.runOnce()

        assertThat(state(id)).isEqualTo("SUBMITTED MISSING_EVIDENCE null held 600")
        assertThat(rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m")).containsExactly("Confirmed $HASH")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("STATUS", "STATUS")
        assertThat(events() + rows("SELECT bctx_id FROM bcm_addr_bal_l") + rows("SELECT trf_id FROM bcm_trf_trns_l"))
            .isEmpty()
    }

    @Test
    fun `보류 중 벤더 상태는 같고 해시만 처음 보여도 해시를 남겨, 뒤에 다른 해시로 확정되면 보류 그대로`() {
        val id = submitted()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'MISSING_EVIDENCE', held_dttm = now()")
        RoleSql.owner("UPDATE bcm_trf_atmp_m SET vndr_stcd = 'Broadcasted'")
        vendor.status = { pending("Broadcasted", HASH, AT) }
        process.runOnce()
        val afterFirst = rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m")
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", OTHER_HASH, AT) }

        process.runOnce()

        assertThat(afterFirst).containsExactly("Broadcasted $HASH")
        assertThat(state(id)).isEqualTo("SUBMITTED MISSING_EVIDENCE null held 600")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("STATUS", "STATUS")
        assertThat(events() + rows("SELECT bctx_id FROM bcm_addr_bal_l")).isEmpty()
    }

    @Test
    fun `이미 BROADCAST인 송금이 같은 해시로 실패 — FAILED 하나만`() {
        val id = broadcast()
        vendor.status = { StatusReply.Failed(body("Failed"), "Failed", FailureReason.ONCHAIN_REVERTED, HASH, AT) }

        process.runOnce()

        assertThat(state(id)).isEqualTo("FAILED null ONCHAIN_REVERTED null null")
        assertThat(events()).containsExactly("1 FAILED $HASH $AT_TEXT ONCHAIN_REVERTED")
    }

    @Test
    fun `확정 반영은 한 트랜잭션 — 원장 줄이 겹치면 모두 되돌려 SUBMITTED로 남고 응답 기록만 남는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = submitted()
        RoleSql.owner(
            "INSERT INTO bcm_addr_bal_l (bctx_id, leg_no, rsn_cd, ntwk_cd, wllt_addr, tkn_smbl, dlt_amt, " +
                "frst_reg_dttm) VALUES ('$id', 0, 'TRANSFER_FINALIZED', 'ETHEREUM_SEPOLIA', '${pool.address}', 'USDC', -1, now())",
        )
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", HASH, AT) }

        assertThatThrownBy { process.runOnce() }.cause().isInstanceOf(LedgerDuplicateException::class.java)

        assertThat(state(id)).matches("SUBMITTED null null null 300 [0-9a-f-]{36}")
        assertThat(rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m")).containsExactly("Pending null")
        assertThat(rows("SELECT bal_amt FROM bcm_addr_bal_m")).containsExactly("100")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("STATUS")
        assertThat(events() + rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
    }

    @Test
    fun `다시 읽기 실패 — 판단·기록 없이 다음 차례(보류 중이면 보류 확인 간격)`() {
        val open = submitted()
        val held = submitted()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'MISSING_EVIDENCE', held_dttm = now() WHERE trf_id = '$held'")
        vendor.status = { StatusReply.Unavailable(VendorResponse(503, "busy".toByteArray())) }

        process.runOnce()
        process.runOnce()

        assertThat(state(open)).isEqualTo("SUBMITTED null null null 30")
        assertThat(state(held)).isEqualTo("SUBMITTED MISSING_EVIDENCE null held 600")
        assertThat(rows("SELECT trf_id FROM bcm_trf_rsp_l") + rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
    }

    @Test
    fun `다시 읽기가 429 아닌 4xx면 그대로 두되 응답 기록·경보, 429는 남기지 않는다`(output: CapturedOutput) {
        val gone = submitted()
        val busy = submitted()
        vendor.status = {
            val code = if (it == "vt-$gone") 404 else 429
            StatusReply.Unavailable(VendorResponse(code, "x".toByteArray()))
        }

        process.runOnce()
        process.runOnce()

        assertThat(state(gone)).isEqualTo("SUBMITTED null null null 30")
        assertThat(state(busy)).isEqualTo("SUBMITTED null null null 30")
        assertThat(rows("SELECT trf_id, http_status FROM bcm_trf_rsp_l")).containsExactly("$gone 404")
        assertThat(output).containsOnlyOnce("alert=TRANSFER_STATUS_REJECTED bcTxId=$gone httpStatus=404")
        assertThat(output).doesNotContain("bcTxId=$busy httpStatus")
    }

    @Test
    fun `벤더 호출 중 선점을 잃으면 반영하지 않는다 — 판단이 바뀌는 응답은 기록만 남는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = submitted()
        vendor.duringStatus = { RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'other'") }
        vendor.status = { StatusReply.Finalized(body("Confirmed"), "Confirmed", HASH, AT) }

        process.runOnce()

        assertThat(state(id)).startsWith("SUBMITTED null null null ")
        assertThat(rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m")).containsExactly("Pending null")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("STATUS")
        assertThat(events() + rows("SELECT bctx_id FROM bcm_addr_bal_l") + rows("SELECT trf_id FROM bcm_trf_trns_l"))
            .isEmpty()
    }

    @Test
    fun `벤더 호출 중 선점을 잃으면 바뀐 벤더 상태도 시도에 쓰지 않고 보류도 하지 않는다`() {
        val progressed = submitted()
        val weird = submitted()
        vendor.duringStatus = { RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'other' WHERE lease_tkn IS NOT NULL") }
        vendor.status = {
            if (it == "vt-$progressed") {
                pending("Executing")
            } else {
                StatusReply.Hold(body("Weird"), "Weird", VendorHoldReason.UNJUDGEABLE_RESPONSE)
            }
        }

        process.runOnce()
        process.runOnce()

        assertThat(rows("SELECT vndr_stcd FROM bcm_trf_atmp_m")).containsExactly("Pending", "Pending")
        assertThat(state(weird)).startsWith("SUBMITTED null null null ")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
        assertThat(state(progressed)).endsWith(" other")
    }

    /** 벤더가 만든 송금(SUBMITTED, 시도 1의 벤더 id `vt-<trf_id>`, 벤더 상태 Pending). */
    private fun submitted(type: String = "WITHDRAWAL", to: String = TO, amount: String = "1"): String {
        val id = Ids.next("trf")
        val ext = "ext-${Ids.next("x")}"
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, sbmt_dttm, " +
                "next_run_dttm, frst_reg_dttm, stts_chng_dttm) VALUES ('$id', '$type', '$ext', 'tid-$ext', " +
                "'ETHEREUM_SEPOLIA', '${pool.address}', 'SUBMITTED', now(), now(), now() - interval '1 minute', " +
                "now() - interval '1 minute')",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_leg_l (trf_id, leg_no, tkn_smbl, amt, rcv_addr) VALUES ('$id', 0, 'USDC', $amount, '$to')",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, vndr_trf_id, vndr_stcd, frst_reg_dttm) " +
                "VALUES ('$id', 1, 'x', 'vt-$id', 'Pending', now())",
        )
        return id
    }

    /** 전파됨까지 본 송금(해시 [HASH]). */
    private fun broadcast(): String = submitted().also {
        RoleSql.owner("UPDATE bcm_trf_m SET trf_stcd = 'BROADCAST' WHERE trf_id = '$it'")
        RoleSql.owner("UPDATE bcm_trf_atmp_m SET vndr_stcd = 'Broadcasted', tx_hash = '$HASH' WHERE trf_id = '$it'")
    }

    /** 상태 · 보류 사유 · 실패 사유 · 보류 시각 있음(held) · 다음 실행까지 초 — 선점 토큰이 남아 있으면 그 값을 덧붙인다. */
    private fun state(id: String): String = rows(
        "SELECT trf_stcd, hold_rsn_cd, fail_rsn_cd, CASE WHEN held_dttm IS NOT NULL THEN 'held' END, " +
            "round(extract(epoch FROM next_run_dttm - now()))::bigint, lease_tkn FROM bcm_trf_m WHERE trf_id = '$id'",
    ).single().removeSuffix(" null")

    /** 순번 · 단계 · txHash · occurredAt · failureReason. */
    private fun events(id: String? = null): List<String> = rows(
        "SELECT evnt_seq, evnt_body->>'status', evnt_body->>'txHash', evnt_body->>'occurredAt', " +
            "evnt_body->>'failureReason' FROM bcm_evnt_otbx_l" + (id?.let { " WHERE bctx_id = '$it'" } ?: "") +
            " ORDER BY bctx_id, evnt_seq",
    )

    private fun rows(sql: String) = LedgerTestData.rows(sql)

    private fun one(sql: String): String? = rows(sql).single().takeUnless { it == "null" }

    private companion object {
        const val TO = "0x00000000000000000000000000000000000000a1"
        const val HASH = "0x1111111111111111111111111111111111111111111111111111111111111111"
        const val OTHER_HASH = "0x2222222222222222222222222222222222222222222222222222222222222222"
        val AT: Instant = Instant.parse("2026-12-12T01:02:03.456Z")
        val LATER: Instant = Instant.parse("2026-12-12T01:05:00.000Z")
        const val AT_TEXT = "2026-12-12T01:02:03.456Z"
        const val LATER_TEXT = "2026-12-12T01:05:00.000Z"
    }
}
