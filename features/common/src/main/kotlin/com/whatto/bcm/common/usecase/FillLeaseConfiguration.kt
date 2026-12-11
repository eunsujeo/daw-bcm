package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.lease.DbFillLeaseStore
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.jdbc.core.simple.JdbcClient

/** 채우기 lease — `bcm-scheduler`만 `@Import`한다(lease 칼럼 UPDATE 권한은 그 앱 역할만). */
@Configuration(proxyBeanMethods = false)
class FillLeaseConfiguration {
    @Bean
    internal fun fillLease(jdbc: JdbcClient): FillLease = FillLease(DbFillLeaseStore(jdbc))
}
