package com.whatto.bcm.ledger.usecase

import org.springframework.boot.SpringBootConfiguration
import org.springframework.boot.autoconfigure.EnableAutoConfiguration
import org.springframework.context.annotation.Import

/** 원장 usecase만 띄우는 시험 앱 — 확정 기능(bcm-executor)의 역할로 붙는다([EXECUTOR_ROLE]). */
@SpringBootConfiguration
@EnableAutoConfiguration
@Import(LedgerConfiguration::class)
class LedgerTestApp {
    companion object {
        const val EXECUTOR_ROLE =
            "spring.datasource.hikari.connection-init-sql=SET TIME ZONE 'UTC'; SET ROLE bcm_executor"
    }
}
