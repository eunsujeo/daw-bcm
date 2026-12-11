package com.whatto.bcm.common.testing

import com.whatto.bcm.common.lease.DbFillLeaseStore
import com.whatto.bcm.common.usecase.FillLease
import org.springframework.jdbc.core.simple.JdbcClient
import java.time.Duration

/** 시계를 앞으로 돌릴 수 있는 채우기 lease — 만료 1분 전 경계 시험용. */
object LeaseClock {
    @Volatile
    var shift: Duration = Duration.ZERO

    fun lease(jdbc: JdbcClient): FillLease = FillLease(DbFillLeaseStore(jdbc)) { System.nanoTime() + shift.toNanos() }
}
