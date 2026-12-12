package com.whatto.bcm.transfer.store

import com.whatto.bcm.common.testing.RoleDb
import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.usecase.Ids
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test

/** 실행기 쓰기 문장의 지킴 — 부르는 쪽이 먼저 거르는 경우에도 문장이 지킨다(앱 역할 bcm_executor). */
class ExecutorStoreTest {
    private val db = RoleDb("bcm_executor")
    private val store = ExecutorStore(db.jdbc)
    private lateinit var id: String

    @BeforeEach
    fun seed() {
        RoleSql.owner("TRUNCATE bcm_trf_rsp_l, bcm_trf_trns_l, bcm_trf_atmp_m, bcm_trf_leg_l, bcm_trf_m")
        val from = LedgerTestData.address(purpose = "BANK_WITHDRAWAL_POOL")
        id = Ids.next("trf")
        RoleSql.owner(
            "INSERT INTO bcm_trf_m (trf_id, trf_typ_cd, ext_tx_id, tid, ntwk_cd, src_addr, trf_stcd, sbmt_dttm, " +
                "lease_tkn, next_run_dttm, frst_reg_dttm, stts_chng_dttm) " +
                "VALUES ('$id', 'WITHDRAWAL', 'ext-$id', 'tid-$id', 'ETHEREUM_SEPOLIA', '${from.address}', 'BROADCAST', now(), 'mine', now(), now(), now())",
        )
        RoleSql.owner(
            "INSERT INTO bcm_trf_atmp_m (trf_id, atmp_no, req_body, vndr_trf_id, tx_hash, frst_reg_dttm) " +
                "VALUES ('$id', 1, 'x', 'vt', '0xaaa', now())",
        )
    }

    @AfterEach
    fun close() = db.close()

    @Test
    fun `이미 보류면 다시 보류하지 않는다 — 사유·시각·상태 기록 그대로`() {
        val first = db.tx.execute { store.hold(id, "mine", "UNJUDGEABLE_RESPONSE") }
        val heldAt = LedgerTestData.rows("SELECT held_dttm FROM bcm_trf_m")

        val second = db.tx.execute { store.hold(id, "mine", "MISSING_EVIDENCE") }

        assertThat(first to second).isEqualTo(1 to 0)
        assertThat(LedgerTestData.rows("SELECT hold_rsn_cd FROM bcm_trf_m")).containsExactly("UNJUDGEABLE_RESPONSE")
        assertThat(LedgerTestData.rows("SELECT held_dttm FROM bcm_trf_m")).isEqualTo(heldAt)
        assertThat(
            LedgerTestData.rows("SELECT hold_rsn_cd FROM bcm_trf_trns_l"),
        ).containsExactly("UNJUDGEABLE_RESPONSE")
    }

    @Test
    fun `시도의 해시는 처음 본 값만 쓴다`() {
        db.tx.execute { store.updateAttempt(id, "mine", "Confirmed", "0xbbb") }

        assertThat(
            LedgerTestData.rows("SELECT vndr_stcd, tx_hash FROM bcm_trf_atmp_m"),
        ).containsExactly("Confirmed 0xaaa")
    }
}
