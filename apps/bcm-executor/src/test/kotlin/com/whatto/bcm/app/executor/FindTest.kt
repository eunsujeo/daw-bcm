package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorResponse
import com.whatto.bcm.transfer.usecase.ProcessTransfers
import org.assertj.core.api.Assertions.assertThat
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

/** 벤더에 생겼는지 모름 — 벤더 송금 찾기(transfer.md 6절). 실제 DB, 시험 벤더. 제출 기록 있고 벤더 id 없는 송금부터. */
@SpringBootTest(
    properties = ["bcm.provider=local", "bcm.api-env=http://localhost:18080", "bcm.transfer-run-interval=PT1H"],
)
@Import(TestDatabase::class, RecordedBinding::class, FindTest.Vendor::class)
@ExtendWith(OutputCaptureExtension::class)
class FindTest(@Autowired private val process: ProcessTransfers, @Autowired private val vendor: FakeTransfers) {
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
        vendor.reset()
        pool = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
    }

    @Test
    fun `찾음 — 저장한 요청 그대로 찾아 채택(SUBMITTED·벤더 id), 응답 기록 FIND, 확인 간격 뒤`() {
        val id = unknown()
        vendor.find = { FindReply.Found(body(200), "vt-found", "Pending") }

        process.runOnce()

        val (target, request) = vendor.findAsked.single()
        assertThat(target.requestKey).isEqualTo("$id-a1")
        assertThat(String(request)).isEqualTo(String(stored(id)))
        assertThat(vendor.submitted).isEmpty()
        assertThat(state(id)).isEqualTo("SUBMITTED null 30")
        assertThat(rows("SELECT vndr_trf_id, vndr_stcd FROM bcm_trf_atmp_m")).containsExactly("vt-found Pending")
        assertThat(rows("SELECT rsp_knd_cd, http_status FROM bcm_trf_rsp_l")).containsExactly("FIND 200")
        assertThat(rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l")).containsExactly("SUBMITTED null")
    }

    @Test
    fun `보류(UNKNOWN_OUTCOME) 중에도 보류 확인 간격마다 찾고, 찾으면 보류를 푼다`() {
        val id = unknown()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'UNKNOWN_OUTCOME', held_dttm = now()")
        vendor.find = { FindReply.Found(body(200), "vt-found", "Pending") }

        process.runOnce()

        assertThat(state(id)).isEqualTo("SUBMITTED null 30")
        assertThat(one("SELECT held_dttm FROM bcm_trf_m")).isNull()
    }

    @Test
    fun `정지 중에는 다시 보내는 찾기를 하지 않고 그대로(확인 간격 뒤, 보류면 보류 간격 뒤), 정지를 풀면 찾는다`() {
        val open = unknown()
        val held = unknown()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'UNKNOWN_OUTCOME', held_dttm = now() WHERE trf_id = '$held'")
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true")
        vendor.find = { FindReply.Found(body(200), "vt-${it.requestKey}", "Pending") }

        process.runOnce()
        process.runOnce()
        val whileHalted = listOf(state(open), state(held))
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = false")
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()
        process.runOnce()

        assertThat(whileHalted).containsExactly("REQUESTED null 30", "REQUESTED UNKNOWN_OUTCOME 600")
        assertThat(vendor.findAsked.map { it.first.requestKey }).containsExactlyInAnyOrder("$open-a1", "$held-a1")
        assertThat(listOf(state(open), state(held))).containsOnly("SUBMITTED null 30")
    }

    @Test
    fun `찾기가 순수 조회인 벤더는 정지 중에도 찾는다`() {
        val id = unknown()
        RoleSql.owner("UPDATE bcm_trf_hlt_m SET hlt_yn = true")
        vendor.findResends = false
        vendor.find = { FindReply.Found(body(200), "vt-found", "Pending") }

        process.runOnce()

        assertThat(vendor.findAsked).hasSize(1)
        assertThat(state(id)).isEqualTo("SUBMITTED null 30")
    }

    @Test
    fun `없음 — 보류(UNKNOWN_OUTCOME)·경보, 보류 확인 간격 뒤, 다시 없어도 보류 그대로`(output: CapturedOutput) {
        val id = unknown()
        vendor.find = { FindReply.NotFound(body(409)) }

        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        process.runOnce()

        assertThat(vendor.findAsked).hasSize(2)
        assertThat(state(id)).isEqualTo("REQUESTED UNKNOWN_OUTCOME 600")
        assertThat(
            rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l"),
        ).containsExactly("REQUESTED UNKNOWN_OUTCOME")
        assertThat(rows("SELECT rsp_knd_cd, http_status FROM bcm_trf_rsp_l")).containsExactly("FIND 409", "FIND 409")
        assertThat(output).containsOnlyOnce("alert=TRANSFER_HELD bcTxId=$id holdReason=UNKNOWN_OUTCOME")
    }

    @Test
    fun `잠시 불가 — 제출 기록부터 지난 시간만큼 기다림(5초부터 두 배씩, Retry-After가 더 길면 그만큼), 응답 없으면 기록 없음`() {
        val early = unknown(since = "1 second")
        val later = unknown(since = "40 seconds")
        val throttled = unknown(since = "10 seconds")
        vendor.find = {
            when (it.requestKey) {
                "$early-a1" -> FindReply.Retry(null, null)
                "$later-a1" -> FindReply.Retry(body(503), null)
                else -> FindReply.Retry(body(429), 90)
            }
        }

        repeat(3) { process.runOnce() }

        assertThat(state(early)).isEqualTo("REQUESTED null 5")
        assertThat(state(later)).isEqualTo("REQUESTED null 40")
        assertThat(state(throttled)).isEqualTo("REQUESTED null 90")
        assertThat(rows("SELECT http_status FROM bcm_trf_rsp_l ORDER BY http_status")).containsExactly("429", "503")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
    }

    @Test
    fun `잠시 불가의 기다림은 창의 남은 시간까지 — Retry-After가 길어도, 지난 시간이 창 바로 앞이어도`() {
        val throttled = unknown(since = "1 minute")
        val nearEnd = unknown(since = "4 minutes 50 seconds")
        vendor.find = {
            if (it.requestKey == "$throttled-a1") FindReply.Retry(body(429), 3600) else FindReply.Retry(null, null)
        }

        repeat(2) { process.runOnce() }

        assertThat(state(throttled)).isEqualTo("REQUESTED null 240")
        assertThat(state(nearEnd)).isEqualTo("REQUESTED null 10")
    }

    @Test
    fun `잠시 불가가 이어지면 기다림이 지난 시간만큼 — 두 배씩`() {
        val id = unknown(since = "5 seconds")

        process.runOnce()
        val first = state(id)
        RoleSql.owner("UPDATE bcm_trf_m SET sbmt_dttm = now() - interval '10 seconds', next_run_dttm = now()")
        process.runOnce()

        assertThat(first).isEqualTo("REQUESTED null 5")
        assertThat(state(id)).isEqualTo("REQUESTED null 10")
    }

    @Test
    fun `잠시 불가가 제출 기록부터 5분을 넘으면 보류, 보류 중 잠시 불가는 보류 그대로`() {
        val expired = unknown(since = "5 minutes 1 second")
        val held = unknown()
        RoleSql.owner("UPDATE bcm_trf_m SET hold_rsn_cd = 'UNKNOWN_OUTCOME', held_dttm = now() WHERE trf_id = '$held'")
        vendor.find = { FindReply.Retry(body(503), null) }

        process.runOnce()
        process.runOnce()

        assertThat(state(expired)).isEqualTo("REQUESTED UNKNOWN_OUTCOME 600")
        assertThat(state(held)).isEqualTo("REQUESTED UNKNOWN_OUTCOME 600")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).containsExactly(expired)
    }

    @Test
    fun `저장한 요청과 지금 만든 요청이 다르면 찾지 않고 보류(REQUEST_CHANGED)`(output: CapturedOutput) {
        val id = unknown()
        RoleSql.owner("UPDATE bcm_trf_atmp_m SET req_body = convert_to('{\"key\":\"other\"}', 'UTF8')")

        process.runOnce()

        assertThat(vendor.findAsked + vendor.submitted).isEmpty()
        assertThat(state(id)).isEqualTo("REQUESTED REQUEST_CHANGED 600")
        assertThat(output).contains("alert=TRANSFER_HELD bcTxId=$id holdReason=REQUEST_CHANGED")
    }

    @Test
    fun `찾는 중 선점을 잃으면 채택하지 않는다 — 응답 기록만 남는다`() {
        val id = unknown()
        vendor.duringFind = { RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'other'") }
        vendor.find = { FindReply.Found(body(200), "vt-found", "Pending") }

        process.runOnce()

        assertThat(state(id)).startsWith("REQUESTED null ")
        assertThat(rows("SELECT vndr_trf_id FROM bcm_trf_atmp_m")).containsExactly("null")
        assertThat(rows("SELECT rsp_knd_cd FROM bcm_trf_rsp_l")).containsExactly("FIND")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
    }

    @Test
    fun `요청이 달라 보류된 송금도 요청이 다시 같아지면 찾고, 찾으면 보류를 푼다`() {
        val id = unknown()
        val request = String(stored(id))
        RoleSql.owner("UPDATE bcm_trf_atmp_m SET req_body = convert_to('{\"key\":\"other\"}', 'UTF8')")
        process.runOnce()
        RoleSql.owner("UPDATE bcm_trf_atmp_m SET req_body = convert_to('$request', 'UTF8')")
        RoleSql.owner("UPDATE bcm_trf_m SET next_run_dttm = now()")
        vendor.find = { FindReply.Found(body(200), "vt-found", "Pending") }

        process.runOnce()

        assertThat(state(id)).isEqualTo("SUBMITTED null 30")
        assertThat(rows("SELECT trf_stcd, hold_rsn_cd FROM bcm_trf_trns_l ORDER BY trns_id"))
            .containsExactly("REQUESTED REQUEST_CHANGED", "SUBMITTED null")
    }

    @Test
    fun `찾는 중 선점을 잃으면 없음·5분 넘음이어도 보류하지 않는다`() {
        val notFound = unknown()
        val expired = unknown(since = "6 minutes")
        vendor.duringFind = { RoleSql.owner("UPDATE bcm_trf_m SET lease_tkn = 'other' WHERE lease_tkn IS NOT NULL") }
        vendor.find = {
            if (it.requestKey == "$notFound-a1") FindReply.NotFound(body(404)) else FindReply.Retry(body(503), null)
        }

        repeat(2) { process.runOnce() }

        assertThat(state(notFound)).startsWith("REQUESTED null ")
        assertThat(state(expired)).startsWith("REQUESTED null ")
        assertThat(rows("SELECT trf_id FROM bcm_trf_trns_l")).isEmpty()
    }

    @Test
    fun `제출 때 근거 있는 실패(412)를 받고 반영하지 못해 남은 행 — 찾기는 412를 없음으로 보아 보류`() {
        val id = unknown()
        RoleSql.owner(
            "INSERT INTO bcm_trf_rsp_l (trf_id, atmp_no, rsp_knd_cd, http_status, rsp_body, rcv_dttm) " +
                "VALUES ('$id', 1, 'SUBMIT', 412, convert_to('{\"error\":{\"message\":\"Blocked by policy\"}}', 'UTF8'), now())",
        )
        vendor.find = { FindReply.NotFound(body(412)) }

        process.runOnce()

        assertThat(state(id)).isEqualTo("REQUESTED UNKNOWN_OUTCOME 600")
        assertThat(rows("SELECT rsp_knd_cd, http_status FROM bcm_trf_rsp_l ORDER BY rsp_id"))
            .containsExactly("SUBMIT 412", "FIND 412")
        assertThat(rows("SELECT evnt_id FROM bcm_evnt_otbx_l")).isEmpty()
    }

    /** 제출 기록이 [since] 전이고 벤더 id가 없는 송금 — 시도의 요청은 시험 벤더가 만드는 바이트 그대로. */
    private fun unknown(
        type: String = "WITHDRAWAL",
        to: List<String> = listOf(TO),
        since: String = "0 seconds",
    ): String {
        val id = Ids.next("trf")
        val ext = "ext-${Ids.next("x")}"
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, sbmt_dttm, " +
                "next_run_dttm, frst_reg_dttm, stts_chng_dttm) VALUES ('$id', '$type', '$ext', 'tid-$ext', " +
                "'ETHEREUM_SEPOLIA', '${pool.address}', 'REQUESTED', now() - interval '$since', now(), now(), now())",
        )
        to.forEachIndexed { i, address ->
            RoleSql.owner(
                "INSERT INTO bcm_trf_leg_l (trf_id, leg_no, tkn_smbl, amt, rcv_addr) " +
                    "VALUES ('$id', $i, 'USDC', 1, '$address')",
            )
        }
        val request = String(FakeTransfers.requestOf("$id-a1", to.first(), "1"))
        RoleSql.owner(
            "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, frst_reg_dttm) " +
                "VALUES ('$id', 1, convert_to('$request', 'UTF8'), now())",
        )
        return id
    }

    private fun stored(id: String): ByteArray =
        rows("SELECT convert_from(req_body, 'UTF8') FROM bcm_trf_atmp_m WHERE trf_id = '$id'").single().toByteArray()

    /** 상태 · 보류 사유 · 다음 실행까지 초 — 선점 토큰이 남아 있으면 덧붙인다. */
    private fun state(id: String): String = rows(
        "SELECT trf_stcd, hold_rsn_cd, round(extract(epoch FROM next_run_dttm - now()))::bigint, lease_tkn " +
            "FROM bcm_trf_m WHERE trf_id = '$id'",
    ).single().removeSuffix(" null")

    private fun rows(sql: String) = LedgerTestData.rows(sql)

    private fun one(sql: String): String? = rows(sql).single().takeUnless { it == "null" }

    private fun body(status: Int) = VendorResponse(status, """{"status":$status}""".toByteArray())

    private companion object {
        const val TO = "0x00000000000000000000000000000000000000a1"
    }
}
