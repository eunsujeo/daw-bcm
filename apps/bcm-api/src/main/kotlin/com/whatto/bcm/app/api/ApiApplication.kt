package com.whatto.bcm.app.api

import com.whatto.bcm.account.usecase.AccountConfiguration
import com.whatto.bcm.common.usecase.CommonConfiguration
import com.whatto.bcm.common.usecase.EventAckConfiguration
import com.whatto.bcm.common.usecase.StartupCheck
import com.whatto.bcm.ledger.usecase.LedgerConfiguration
import com.whatto.bcm.transfer.usecase.TransferAcceptConfiguration
import org.springframework.beans.factory.SmartInitializingSingleton
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import

@SpringBootApplication
@Import(
    CommonConfiguration::class,
    AccountConfiguration::class,
    LedgerConfiguration::class,
    EventAckConfiguration::class,
    TransferAcceptConfiguration::class,
)
class ApiApplication {
    // 웹 서버가 요청을 받기 전에 검사한다 — 어긋나면 뜨지 않는다
    @Bean
    fun startupCheckRunner(check: StartupCheck) = SmartInitializingSingleton { check.run() }
}

fun main(args: Array<String>) {
    runApplication<ApiApplication>(*args)
}
