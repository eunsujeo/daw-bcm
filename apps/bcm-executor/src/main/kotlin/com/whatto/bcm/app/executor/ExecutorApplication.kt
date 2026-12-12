package com.whatto.bcm.app.executor

import com.whatto.bcm.account.usecase.TransferAccountsConfiguration
import com.whatto.bcm.common.usecase.CatalogAssetsConfiguration
import com.whatto.bcm.common.usecase.OutboxConfiguration
import com.whatto.bcm.ledger.usecase.LedgerConfiguration
import com.whatto.bcm.transfer.usecase.TransferExecutorConfiguration
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Import
import org.springframework.scheduling.annotation.EnableScheduling

@SpringBootApplication
@EnableScheduling
@Import(
    CatalogAssetsConfiguration::class,
    OutboxConfiguration::class,
    LedgerConfiguration::class,
    TransferAccountsConfiguration::class,
    TransferExecutorConfiguration::class,
    TransferPortConfiguration::class,
)
class ExecutorApplication

fun main(args: Array<String>) {
    runApplication<ExecutorApplication>(*args)
}
