package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.TransferAccounts
import com.whatto.bcm.common.usecase.CatalogAssets
import com.whatto.bcm.common.usecase.Outbox
import com.whatto.bcm.ledger.usecase.AddressBalances
import com.whatto.bcm.ledger.usecase.PostLedger
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.store.ExecutorStore
import com.whatto.bcm.transfer.store.TransferStore
import org.springframework.beans.factory.annotation.Value
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration

/** `bcm-executor`가 `@Import`로 가져오는 송금 처리 설정 — 앱이 [TransferPort]를 준다. */
@Configuration(proxyBeanMethods = false)
class TransferExecutorConfiguration {
    @Bean
    internal fun executorTiming(
        @Value("\${bcm.transfer-lease}") lease: Duration,
        @Value("\${bcm.transfer-status-interval}") statusInterval: Duration,
        @Value("\${bcm.transfer-balance-interval}") balanceInterval: Duration,
        @Value("\${bcm.transfer-hold-interval}") holdInterval: Duration,
        @Value("\${bcm.transfer-unknown-backoff}") unknownBackoff: Duration,
        @Value("\${bcm.transfer-unknown-window}") unknownWindow: Duration,
        @Value("\${bcm.vendor-call-timeout}") callTimeout: Duration,
    ): ExecutorTiming {
        listOf(
            lease,
            statusInterval,
            balanceInterval,
            holdInterval,
            unknownBackoff,
            unknownWindow,
            callTimeout,
        ).forEach {
            require(!it.isNegative && !it.isZero) { "송금 실행 시간 설정은 0보다 커야 한다: $it" }
        }
        // 벤더 호출이 선점 만료 안에 끝나야 결과를 반영할 수 있다(transfer.md 3절)
        require(callTimeout < lease) { "bcm.vendor-call-timeout($callTimeout)은 bcm.transfer-lease($lease)보다 짧아야 한다" }
        return ExecutorTiming(lease, statusInterval, balanceInterval, holdInterval, unknownBackoff, unknownWindow)
    }

    @Bean
    internal fun processTransfers(
        jdbc: JdbcClient,
        port: TransferPort,
        assets: CatalogAssets,
        balances: AddressBalances,
        accounts: TransferAccounts,
        outbox: Outbox,
        ledger: PostLedger,
        transactions: PlatformTransactionManager,
        timing: ExecutorTiming,
    ): ProcessTransfers {
        val store = ExecutorStore(jdbc)
        val tx = TransactionTemplate(transactions)
        val events = TransferEvents(TransferStore(jdbc), accounts, outbox)
        return ProcessTransfers(
            store,
            port,
            assets,
            balances,
            events,
            StatusCheck(store, port, events, ledger, tx, timing),
            tx,
            timing,
        )
    }
}
