package com.whatto.bcm.transfer.usecase

/** 송금 종류(`trf_typ_cd`, 응답·이벤트의 `type`) — transfer.md 10.1절. */
object TransferTypes {
    const val WITHDRAWAL = "WITHDRAWAL"
    const val INTERNAL_TRANSFER = "INTERNAL_TRANSFER"
}
