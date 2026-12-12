package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.transfer.port.FailureReason
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.VendorResponse
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import java.time.Instant

/** 상태 확인 판단(transfer.md 3.1·5절, vendor-error-handling.md 공통 표) — 해시 바뀜과 보류 중 판단. */
class PlanStatusTest {
    private val r = VendorResponse(200, null)
    private val at = Instant.parse("2026-12-12T01:02:03Z")
    private val changed = StatusPlan.Hold("TX_HASH_CHANGED")

    @Test
    fun `앞서 본 해시와 다른 진행 중·확정·실패·빠짐, 실패·빠짐에서 해시가 사라짐 — 보류`() {
        val replies = listOf(
            StatusReply.Pending(r, "Broadcasted", B, at),
            StatusReply.Finalized(r, "Confirmed", B, at),
            StatusReply.Failed(r, "Failed", FailureReason.VENDOR_FAILED, B, at),
            StatusReply.Failed(r, "Failed", FailureReason.VENDOR_FAILED, null, at),
            StatusReply.Dropped(r, "Dropped", B, at),
            StatusReply.Dropped(r, "Dropped", null, at),
        )

        assertThat(replies.map { planStatus("BROADCAST", false, A, it) }).allMatch { it == changed }
    }

    @Test
    fun `해시 바뀜으로 보류된 송금은 같은 다른 해시의 확정을 다시 봐도 그대로`() {
        val plan = planStatus("BROADCAST", true, A, StatusReply.Finalized(r, "Confirmed", B, at))

        assertThat(plan).isEqualTo(StatusPlan.Keep)
    }

    @Test
    fun `진행 중에서 해시가 사라지면 그대로(보류 아님)`() {
        assertThat(planStatus("BROADCAST", false, A, StatusReply.Pending(r, "Executing", null, null)))
            .isEqualTo(StatusPlan.Keep)
    }

    @Test
    fun `이미 BROADCAST면 같은 해시의 실패·확정에 BROADCAST를 다시 넣지 않는다`() {
        assertThat(planStatus("BROADCAST", false, A, StatusReply.Failed(r, "Failed", null, A, at)))
            .isEqualTo(StatusPlan.Advance("FAILED", listOf("FAILED"), A, at, null))
        assertThat(planStatus("BROADCAST", false, A, StatusReply.Finalized(r, "Confirmed", A, at)))
            .isEqualTo(StatusPlan.Advance("FINALIZED", listOf("CONFIRMED", "FINALIZED"), A, at, null))
    }

    private companion object {
        const val A = "0xaaa"
        const val B = "0xbbb"
    }
}
