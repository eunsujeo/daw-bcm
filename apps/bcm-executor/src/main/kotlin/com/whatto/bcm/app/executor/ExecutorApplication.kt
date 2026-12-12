package com.whatto.bcm.app.executor

import com.whatto.bcm.account.usecase.TransferAccountsConfiguration
import com.whatto.bcm.common.usecase.BindingCheck
import com.whatto.bcm.common.usecase.BindingCheckConfiguration
import com.whatto.bcm.common.usecase.CatalogAssetsConfiguration
import com.whatto.bcm.common.usecase.OutboxConfiguration
import com.whatto.bcm.ledger.usecase.LedgerConfiguration
import com.whatto.bcm.transfer.usecase.TransferExecutorConfiguration
import org.springframework.beans.factory.SmartInitializingSingleton
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.scheduling.annotation.EnableScheduling

@SpringBootApplication
@EnableScheduling
@Import(
    BindingCheckConfiguration::class,
    CatalogAssetsConfiguration::class,
    OutboxConfiguration::class,
    LedgerConfiguration::class,
    TransferAccountsConfiguration::class,
    TransferExecutorConfiguration::class,
    TransferPortConfiguration::class,
)
class ExecutorApplication {
    // 송금을 처리하기 전에 연결 환경을 대조한다 — 어긋나면 뜨지 않는다
    @Bean
    fun bindingCheckRunner(check: BindingCheck, vendor: VendorProperties) =
        SmartInitializingSingleton { check.run(vendor.provider, vendor.apiEnv) }
}

fun main(args: Array<String>) {
    runApplication<ExecutorApplication>(*args)
}
