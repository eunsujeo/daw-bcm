package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.account.usecase.TransferAccounts
import com.whatto.bcm.account.usecase.WithdrawalPool
import com.whatto.bcm.common.usecase.ListAssets
import com.whatto.bcm.ledger.usecase.AddressBalances
import com.whatto.bcm.transfer.store.HaltStore
import com.whatto.bcm.transfer.store.TransferStore
import org.springframework.beans.factory.annotation.Value
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration

/** `bcm-api`가 `@Import`로 가져오는 송금 접수·조회·비상 정지 설정. */
@Configuration(proxyBeanMethods = false)
class TransferAcceptConfiguration {
    @Bean
    internal fun acceptWithdrawal(
        jdbc: JdbcClient,
        pool: WithdrawalPool,
        balances: AddressBalances,
        listAssets: ListAssets,
        transactions: PlatformTransactionManager,
        @Value("\${bcm.transfer-block-after}") blockAfter: Duration,
    ): AcceptWithdrawal {
        require(!blockAfter.isNegative && !blockAfter.isZero) { "bcm.transfer-block-after는 0보다 커야 한다: $blockAfter" }
        return AcceptWithdrawal(
            TransferStore(jdbc),
            pool,
            balances,
            listAssets,
            TransactionTemplate(transactions),
            blockAfter,
        )
    }

    @Bean
    internal fun acceptInternalTransfer(
        jdbc: JdbcClient,
        accounts: TransferAccounts,
        listAssets: ListAssets,
        transactions: PlatformTransactionManager,
    ): AcceptInternalTransfer =
        AcceptInternalTransfer(TransferStore(jdbc), accounts, listAssets, TransactionTemplate(transactions))

    @Bean
    internal fun findTransfers(jdbc: JdbcClient, accounts: TransferAccounts): FindTransfers =
        FindTransfers(TransferStore(jdbc), accounts)

    @Bean
    internal fun transferHalts(jdbc: JdbcClient, transactions: PlatformTransactionManager): TransferHalts =
        TransferHalts(HaltStore(jdbc), TransactionTemplate(transactions))
}
