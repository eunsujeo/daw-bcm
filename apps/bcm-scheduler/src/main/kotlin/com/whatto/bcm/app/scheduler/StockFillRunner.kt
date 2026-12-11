package com.whatto.bcm.app.scheduler

import com.whatto.bcm.common.usecase.FillLease
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component

/** 재고 채우기 한 주기(account.md 3.1절) — lease를 잡지 못하면 이번 주기는 끝. */
@Component
class StockFillRunner(private val lease: FillLease) {
    @Scheduled(initialDelayString = "\${bcm.fill-check-interval}", fixedDelayString = "\${bcm.fill-check-interval}")
    fun run() {
        val held = lease.tryAcquire() ?: return
        // 채우기 본체(세기·넣기·벤더 호출·반영)는 Dfns 어댑터·채우기 반영 단계에서 여기에 들어간다
        held.release()
    }
}
