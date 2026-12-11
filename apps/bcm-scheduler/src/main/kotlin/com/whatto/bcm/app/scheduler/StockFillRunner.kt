package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.usecase.StockFill
import com.whatto.bcm.common.usecase.FillLease
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component

/** 재고 채우기 한 주기(account.md 3.1절) — lease를 잡지 못하면 이번 주기는 끝. */
@Component
class StockFillRunner(private val lease: FillLease, private val fill: StockFill) {
    @Scheduled(initialDelayString = "\${bcm.fill-check-interval}", fixedDelayString = "\${bcm.fill-check-interval}")
    fun run() {
        val held = lease.tryAcquire() ?: return
        fill.run(held)
    }
}
