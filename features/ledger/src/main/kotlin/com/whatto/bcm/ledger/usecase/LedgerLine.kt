package com.whatto.bcm.ledger.usecase

import java.math.BigDecimal

/**
 * 원장 줄 하나 — 확정된 이동의 한 쪽(ledger.md 1절·4.2절). [amount]는 실제 값이고 부호는 사유가 정한다.
 * [bctxId]는 입금·송금 id(집금은 그 집금 송금의 id), [leg]는 그 행의 레그 차례(0부터).
 */
data class LedgerLine(
    val bctxId: String,
    val leg: Int,
    val reason: String,
    val network: String,
    val address: String,
    val symbol: String,
    val amount: BigDecimal,
)

/** 원장 사유(`rsn_cd`) — 값마다 증감 부호. */
object LedgerReasons {
    const val DEPOSIT_FINALIZED = "DEPOSIT_FINALIZED"
    const val TRANSFER_FINALIZED = "TRANSFER_FINALIZED"
    const val INTERNAL_FINALIZED_OUT = "INTERNAL_FINALIZED_OUT"
    const val INTERNAL_FINALIZED_IN = "INTERNAL_FINALIZED_IN"
    const val SWEEP_FINALIZED_OUT = "SWEEP_FINALIZED_OUT"
    const val SWEEP_FINALIZED_IN = "SWEEP_FINALIZED_IN"

    /** 사유 → 증감 부호(+1 들어옴, -1 나감). */
    internal val SIGN = mapOf(
        DEPOSIT_FINALIZED to 1,
        TRANSFER_FINALIZED to -1,
        INTERNAL_FINALIZED_OUT to -1,
        INTERNAL_FINALIZED_IN to 1,
        SWEEP_FINALIZED_OUT to -1,
        SWEEP_FINALIZED_IN to 1,
    )
}

/** 같은 (BCTX id, 레그, 사유)가 이미 있음 — 경보한 뒤 던진다. 부른 트랜잭션은 되돌려야 한다. */
class LedgerDuplicateException(line: LedgerLine, cause: Throwable) :
    RuntimeException("이미 반영된 원장 줄: ${line.bctxId} ${line.leg} ${line.reason}", cause)
