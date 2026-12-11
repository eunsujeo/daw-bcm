package com.whatto.bcm.app.scheduler

import com.whatto.bcm.account.usecase.FillConfiguration
import com.whatto.bcm.account.usecase.FillStartupCheck
import com.whatto.bcm.common.usecase.CommonConfiguration
import com.whatto.bcm.common.usecase.FillLeaseConfiguration
import com.whatto.bcm.common.usecase.StartupCheck
import org.springframework.beans.factory.SmartInitializingSingleton
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.scheduling.annotation.EnableScheduling

@SpringBootApplication
@EnableScheduling
@Import(
    CommonConfiguration::class,
    FillLeaseConfiguration::class,
    FillConfiguration::class,
    WalletPortConfiguration::class,
)
class SchedulerApplication {
    // 채우기를 시작하기 전에 검사한다 — 어긋나면 뜨지 않는다
    @Bean
    fun startupCheckRunner(check: StartupCheck, fillCheck: FillStartupCheck) = SmartInitializingSingleton {
        check.run()
        fillCheck.run()
    }
}

fun main(args: Array<String>) {
    runApplication<SchedulerApplication>(*args)
}
