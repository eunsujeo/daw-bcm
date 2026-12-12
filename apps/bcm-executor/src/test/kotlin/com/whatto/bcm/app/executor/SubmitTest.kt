package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import com.whatto.bcm.transfer.port.FailureReason
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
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
import javax.sql.DataSource

/** 선점·제출(transfer.md 3·4절) — 실제 DB, 시험 벤더. 처리 주기는 시험이 직접 돌린다. */
@SpringBootTest(
    properties = ["bcm.provider=local", "bcm.api-env=http://127.0.0.1:9", "bcm.transfer-run-interval=PT1H"],
)
@Import(TestDatabase::class, SubmitTest.Vendor::class)
@ExtendWith(OutputCaptureExtension::class)
class SubmitTest(
    @Autowired private val process: ProcessTransfers,
    @Autowired private val vendor: FakeTransfers,
    @Autowired private val dataSource: DataSource,
) {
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
    fun `앱 연결은 bcm_executor 역할이다`() {
        dataSource.connection.use { c ->
            val rs = c.createStatement().executeQuery("SELECT current_user")
            rs.next()
            assertThat(rs.getString(1)).isEqualTo("bcm_executor")
        }
    }

    @Test
    fun `출금 만들어짐 — 시도에 보낸 바이트 그대로, SUBMITTED·벤더 id, 응답·상태 기록, 선점 풀고 확인 간격 뒤`() {
        LedgerTestData.balance(pool, "USDC", "10.5")
        val id = withdrawal(amount = "10.5")
        val changedBefore = one("SELECT stts_chng_dttm FROM bcm_trf_m WHERE trf_id = '$id'")

        assertThat(process.runOnce()).isTrue()
        assertThat(process.runOnce()).isFalse()

        val (target, request) = vendor.submitted.single()
        assertThat(target.requestKey).isEqualTo("$id-a1")
        assertThat(
            target.fromWallet,
        ).isEqualTo(one("SELECT vndr_ref FROM bcm_ntwk_rsrc_m WHERE wllt_addr = '${pool.address}'"))
        assertThat(target.to).isEqualTo(TO)
        assertThat(target.amount).isEqualByComparingTo("10.5")
        assertThat(target.asset.contract).isEqualTo("0x1c7d4b196cb0c7b01d743fbc6116a902379c7238")
        assertThat(transfer(id)).isEqualTo("SUBMITTED null null true null 30")
        assertThat(one("SELECT stts_chng_dttm FROM bcm_trf_m WHERE trf_id = '$id'")).isEqualTo(changedBefore)
        assertThat(rows("SELECT atmp_no, convert_from(req_body, 'UTF8'), vndr_trf_id, vndr_stcd FROM bcm_trf_atmp_m"))
            .containsExactly("1 ${String(request)} vt-$id-a1 Pending")
        assertThat(rows("SELECT atmp_no, rsp_knd_cd, http_status, convert_from(rsp_body, 'UTF8') FROM bcm_trf_rsp_l"))
            .containsExactly("1 SUBMIT 200 {\"id\":\"vt-$id-a1\"}")
        assertThat(rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l")).containsExactly("SUBMITTED null")
        assertThat(rows("SELECT evnt_id FROM bcm_evnt_otbx_l")).isEmpty()
    }

    @Test
    fun `근거 있는 실패 — FAILED·사유·다음 실행 없음, 아웃박스 FAILED(체인 전이라 txHash null, 시각은 바뀐 시각)`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = withdrawal(amount = "10.50")
        vendor.reply = { SubmitReply.Failed(VendorResponse(412, BLOCKED), FailureReason.POLICY_BLOCKED) }

        process.runOnce()

        assertThat(transfer(id)).isEqualTo("FAILED null POLICY_BLOCKED true null null")
        assertThat(rows("SELECT trf_stcd FROM bcm_trf_trns_l")).containsExactly("FAILED")
        assertThat(rows("SELECT rsp_knd_cd, http_status FROM bcm_trf_rsp_l")).containsExactly("SUBMIT 412")
        val ext = one("SELECT ext_tx_id FROM bcm_trf_m WHERE trf_id = '$id'")
        val at = one(
            "SELECT to_char(stts_chng_dttm AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.MS\"Z\"') " +
                "FROM bcm_trf_m WHERE trf_id = '$id'",
        )
        assertThat(rows("SELECT bctx_id, evnt_seq, evnt_body->>'eventId' LIKE 'evt\\_%' FROM bcm_evnt_otbx_l"))
            .containsExactly("$id 1 t")
        assertThat(rows("SELECT key, value::text FROM bcm_evnt_otbx_l, jsonb_each(evnt_body - 'eventId') ORDER BY key"))
            .containsExactly(
                "bcTxId \"$id\"",
                "externalTxId \"$ext\"",
                "failureReason \"POLICY_BLOCKED\"",
                "kind \"WITHDRAWAL\"",
                "legs [{\"to\": \"$TO\", \"from\": \"${pool.address}\", \"amount\": \"10.5\", \"symbol\": \"USDC\", " +
                    "\"toPool\": null, \"fromPool\": \"BANK\", \"toAccountId\": null, " +
                    "\"fromAccountId\": \"${pool.accountId}\"}]",
                "network \"ETHEREUM_SEPOLIA\"",
                "occurredAt \"$at\"",
                "replacedTxHashes []",
                "status \"FAILED\"",
                "tid \"tid-$ext\"",
                "txHash null",
            )
    }

    @Test
    fun `사유를 정하지 못한 실패 — fail_rsn_cd·failureReason null`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = withdrawal()
        vendor.reply = { SubmitReply.Failed(VendorResponse(400, BLOCKED), null) }

        process.runOnce()

        assertThat(transfer(id)).isEqualTo("FAILED null null true null null")
        assertThat(one("SELECT evnt_body->>'failureReason' FROM bcm_evnt_otbx_l")).isNull()
        assertThat(one("SELECT evnt_body->>'status' FROM bcm_evnt_otbx_l")).isEqualTo("FAILED")
    }

    @Test
    fun `모름 — 응답만 기록, 제출 기록 남고 REQUESTED·벤더 id 없음, 백오프 뒤, 다시 고르면 보내지 않고 찾는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val withBody = withdrawal()
        val noResponse = withdrawal()
        vendor.reply = {
            if (it.requestKey.startsWith(withBody)) {
                SubmitReply.Unknown(VendorResponse(500, "oops".toByteArray()))
            } else {
                SubmitReply.Unknown(null)
            }
        }

        process.runOnce()
        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()
        process.runOnce()

        assertThat(vendor.submitted).hasSize(2)
        assertThat(vendor.findAsked.map { String(it.second) })
            .containsExactlyInAnyOrderElementsOf(vendor.submitted.map { String(it.second) })
        assertThat(transfer(withBody)).isEqualTo("REQUESTED null null true null 5")
        assertThat(transfer(noResponse)).isEqualTo("REQUESTED null null true null 5")
        assertThat(rows("SELECT trf_id, rsp_knd_cd, http_status FROM bcm_trf_rsp_l"))
            .containsExactly("$withBody SUBMIT 500")
        assertThat(rows("SELECT vndr_trf_id FROM bcm_trf_atmp_m")).containsExactly("null", "null")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
    }

    @Test
    fun `출금 잔고 부족 — 제출 기록 없이 REQUESTED, 주소를 담은 경보, 잔고 확인 간격 뒤`(output: CapturedOutput) {
        LedgerTestData.balance(pool, "USDC", "10.49")
        val id = withdrawal(amount = "10.5")

        process.runOnce()

        assertThat(vendor.submitted).isEmpty()
        assertThat(transfer(id)).isEqualTo("REQUESTED null null false null 60")
        assertThat(rows("SELECT trf_id FROM bcm_trf_atmp_m")).isEmpty()
        assertThat(
            output,
        ).contains("alert=WITHDRAWAL_BALANCE_SHORT bcTxId=$id network=ETHEREUM_SEPOLIA address=${pool.address}")
    }

    @Test
    fun `내부 이동은 잔고를 보지 않고 보낸다`() {
        val to = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        val id = internal(listOf(to.address))

        process.runOnce()

        assertThat(vendor.submitted.single().first.to).isEqualTo(to.address)
        assertThat(transfer(id)).startsWith("SUBMITTED ")
    }

    @Test
    fun `이동 둘 내부 이동 — 보내지 않고 보류(MULTI_LEG_UNSUPPORTED), 상태 기록, 보류 확인 간격 뒤, 다시 골라도 그대로`(output: CapturedOutput) {
        val a = LedgerTestData.address(purpose = "CUSTOMER_OMNIBUS")
        val id = internal(listOf(a.address, a.address))

        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()

        assertThat(vendor.submitted).isEmpty()
        assertThat(transfer(id)).isEqualTo("REQUESTED MULTI_LEG_UNSUPPORTED null false null 600")
        assertThat(
            rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l"),
        ).containsExactly("REQUESTED MULTI_LEG_UNSUPPORTED")
        assertThat(output).containsOnlyOnce("alert=TRANSFER_HELD bcTxId=$id holdReason=MULTI_LEG_UNSUPPORTED")
    }

    @Test
    fun `정지 중 — 제출 기록 없는 REQUESTED는 고르지 않고, 제출 기록 있는 송금은 고른다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val unsent = withdrawal()
        val sent = withdrawal()
        RoleSql.owner("UPDATE bcm_trf_m SET sbmt_dttm = now() WHERE trf_id = '$sent'")
        RoleSql.owner(
            "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, frst_reg_dttm) VALUES ('$sent', 1, " +
                "convert_to('${String(FakeTransfers.requestOf("$sent-a1", TO, "1"))}', 'UTF8'), now())",
        )
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true")

        assertThat(process.runOnce()).isTrue()
        assertThat(process.runOnce()).isFalse()

        assertThat(vendor.submitted).isEmpty()
        assertThat(transfer(unsent)).isEqualTo("REQUESTED null null false null 0")
        assertThat(transfer(sent)).isEqualTo("REQUESTED null null true null 5")
        assertThat(vendor.findAsked).hasSize(1)
    }

    @Test
    fun `정지 행을 못 읽으면 정지로 본다 — 고르지도 제출 기록을 하지도 않는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = withdrawal()
        RoleSql.owner("DELETE FROM bcm_trf_hlt_m")
        try {
            assertThat(process.runOnce()).isFalse()
            RoleSql.owner("INSERT INTO bcm_trf_hlt_m (hlt_no, hlt_yn, ver_no) VALUES (1, false, 1)")
            vendor.beforeSubmitRecord = { RoleSql.owner("DELETE FROM bcm_trf_hlt_m") }
            process.runOnce()
        } finally {
            RoleSql.owner(
                "INSERT INTO bcm_trf_hlt_m (hlt_no, hlt_yn, ver_no) VALUES (1, false, 1) ON CONFLICT DO NOTHING",
            )
        }

        assertThat(vendor.submitted).isEmpty()
        assertThat(transfer(id)).isEqualTo("REQUESTED null null false null 30")
    }

    @Test
    fun `선점 뒤 정지가 먼저 커밋되면 제출 기록을 못 해 보내지 않는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = withdrawal()
        vendor.beforeSubmitRecord = { RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true") }

        process.runOnce()

        assertThat(vendor.submitted).isEmpty()
        assertThat(transfer(id)).isEqualTo("REQUESTED null null false null 30")
        assertThat(rows("SELECT trf_id FROM bcm_trf_atmp_m")).isEmpty()
    }

    @Test
    fun `선점 뒤·제출 기록 전에 선점을 잃거나 다른 실행기가 제출 기록을 하면 보내지 않는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val lost = withdrawal()
        vendor.beforeSubmitRecord = { RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'other' WHERE trf_id = '$lost'") }
        process.runOnce()
        val recorded = withdrawal()
        vendor.beforeSubmitRecord =
            { RoleSql.owner("UPDATE bcm_trf_m SET sbmt_dttm = now() WHERE trf_id = '$recorded'") }
        process.runOnce()

        assertThat(vendor.submitted).isEmpty()
        assertThat(rows("SELECT trf_id FROM bcm_trf_atmp_m")).isEmpty()
        assertThat(transfer(lost)).startsWith("REQUESTED null null false other ")
        assertThat(transfer(recorded)).isEqualTo("REQUESTED null null true null 30")
    }

    @Test
    fun `선점 만료 뒤에는 남은 토큰과 상관없이 새로 골라 한 번만 보낸다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = withdrawal()
        RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'expired' WHERE trf_id = '$id'")

        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()

        assertThat(vendor.submitted).hasSize(1)
        assertThat(transfer(id)).isEqualTo("SUBMITTED null null true null 30")
    }

    @Test
    fun `벤더 호출이 던지면 해제하지 않고(선점 만료 시각 그대로), 만료 뒤 다시 골라도 다시 보내지 않는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val id = withdrawal()
        vendor.reply = { throw IllegalStateException("벤더 호출 실패") }

        assertThatThrownBy { process.runOnce() }.hasMessage("벤더 호출 실패")
        val held = transfer(id)
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()

        assertThat(held).matches("REQUESTED null null true [0-9a-f-]{36} 300")
        assertThat(vendor.submitted).hasSize(1)
        assertThat(vendor.findAsked).hasSize(1)
        assertThat(transfer(id)).isEqualTo("REQUESTED null null true null 5")
    }

    @Test
    fun `반영 중 예외여도 받은 응답 원문은 남는다`() {
        val id = internal(listOf(TO))
        vendor.reply = { SubmitReply.Failed(VendorResponse(412, BLOCKED), FailureReason.POLICY_BLOCKED) }

        assertThatThrownBy { process.runOnce() }.hasMessageContaining("받는 주소의 계정이 없다")

        assertThat(rows("SELECT trf_id, rsp_knd_cd, http_status FROM bcm_trf_rsp_l")).containsExactly("$id SUBMIT 412")
        assertThat(transfer(id)).matches("REQUESTED null null true [0-9a-f-]{36} 300")
        assertThat(rows("SELECT evnt_id FROM bcm_evnt_otbx_l")).isEmpty()
    }

    @Test
    fun `벤더 호출 중 선점을 잃으면 결과를 반영하지 않는다 — 응답 기록만 남는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val created = withdrawal()
        val failed = withdrawal()
        vendor.duringSubmit = { RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'other' WHERE lease_tkn IS NOT NULL") }
        vendor.reply = {
            if (it.requestKey.startsWith(created)) {
                FakeTransfers.created(it)
            } else {
                SubmitReply.Failed(VendorResponse(412, BLOCKED), FailureReason.POLICY_BLOCKED)
            }
        }

        process.runOnce()
        process.runOnce()

        assertThat(vendor.submitted).hasSize(2)
        assertThat(transfer(created)).startsWith("REQUESTED null null true other ")
        assertThat(transfer(failed)).startsWith("REQUESTED null null true other ")
        assertThat(rows("SELECT vndr_trf_id FROM bcm_trf_atmp_m")).containsExactly("null", "null")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("SUBMIT", "SUBMIT")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
        assertThat(rows("SELECT evnt_id FROM bcm_evnt_otbx_l")).isEmpty()
    }

    @Test
    fun `다음 실행 시각 전·종결·선점 중인 송금은 고르지 않는다`() {
        LedgerTestData.balance(pool, "USDC", "100")
        val later = withdrawal()
        val done = withdrawal()
        val leased = withdrawal()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now() + interval '1 minute' WHERE trf_id = '$later'")
        RoleSql.owner(
            "UPDATE bcm_trf_m SET trf_stcd = 'FINALIZED', sbmt_dttm = now(), next_run_dttm = NULL WHERE trf_id = '$done'",
        )
        RoleSql.owner(
            "UPDATE bcm_trf_m SET lease_tkn = 'other', next_run_dttm = now() + interval '5 minutes' " +
                "WHERE trf_id = '$leased'",
        )

        assertThat(process.runOnce()).isFalse()
        assertThat(vendor.submitted).isEmpty()
    }

    private fun withdrawal(amount: String = "1"): String = seed("WITHDRAWAL", pool.address, listOf(TO), amount)

    private fun internal(to: List<String>): String = seed("INTERNAL_TRANSFER", pool.address, to, "1")

    private fun seed(type: String, from: String, to: List<String>, amount: String): String {
        val id = Ids.next("trf")
        val ext = "ext-${Ids.next("x")}"
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, next_run_dttm, " +
                "frst_reg_dttm, stts_chng_dttm) VALUES ('$id', '$type', '$ext', 'tid-$ext', 'ETHEREUM_SEPOLIA', " +
                "'$from', 'REQUESTED', now(), now() - interval '1 minute', now() - interval '1 minute')",
        )
        to.forEachIndexed { i, address ->
            RoleSql.owner(
                "INSERT INTO bcm_trf_leg_l (trf_id, leg_no, tkn_smbl, amt, rcv_addr) " +
                    "VALUES ('$id', $i, 'USDC', $amount, '$address')",
            )
        }
        return id
    }

    /** 상태 · 보류 사유 · 실패 사유 · 제출 기록 · 선점 토큰 · 다음 실행까지 초. */
    private fun transfer(id: String): String = rows(
        "SELECT trf_stcd, hold_rsn_cd, fail_rsn_cd, sbmt_dttm IS NOT NULL, lease_tkn, " +
            "round(extract(epoch FROM next_run_dttm - now()))::bigint FROM bcm_trf_m WHERE trf_id = '$id'",
    ).single().replace(" t ", " true ").replace(" f ", " false ")

    private fun rows(sql: String) = LedgerTestData.rows(sql)

    private fun one(sql: String): String? = rows(sql).single().takeUnless { it == "null" }

    private companion object {
        const val TO = "0x00000000000000000000000000000000000000a1"
        val BLOCKED = """{"error":{"status":412,"message":"Blocked by policy"}}""".toByteArray()
    }
}
