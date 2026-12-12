package com.whatto.bcm.transfer.usecase

/** 송금 종류(`trf_typ_cd`, transfer.md 10.1절) — 앱이 검사한다(DB CHECK 없음). */
object TransferTypes {
    const val WITHDRAWAL = "WITHDRAWAL"
    const val INTERNAL_TRANSFER = "INTERNAL_TRANSFER"
}

/** 송금 내부 상태(`trf_stcd`, transfer.md 10.1절). */
object TransferStatuses {
    const val REQUESTED = "REQUESTED"
    const val SUBMITTED = "SUBMITTED"
    const val BROADCAST = "BROADCAST"
    const val INCLUDED = "INCLUDED"
    const val FINALIZED = "FINALIZED"
    const val FAILED = "FAILED"
    const val DROPPED = "DROPPED"

    /** 종결 — 늘지 않는다(DDL의 CHECK·부분 인덱스와 같은 셋). */
    val TERMINAL = setOf(FINALIZED, FAILED, DROPPED)
}
