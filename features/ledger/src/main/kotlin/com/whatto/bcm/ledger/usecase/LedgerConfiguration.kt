package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.ledger.store.BalanceEntity
import com.whatto.bcm.ledger.store.BalanceRepository
import com.whatto.bcm.ledger.store.LedgerStore
import org.springframework.boot.persistence.autoconfigure.EntityScan
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.data.jpa.repository.config.EnableJpaRepositories
import org.springframework.jdbc.core.simple.JdbcClient

/** 앱이 `@Import`로 가져오는 ledger 설정. */
@Configuration(proxyBeanMethods = false)
@EnableJpaRepositories(basePackageClasses = [BalanceRepository::class])
@EntityScan(basePackageClasses = [BalanceEntity::class])
class LedgerConfiguration {
    @Bean
    internal fun ledgerStore(jdbc: JdbcClient, balances: BalanceRepository): LedgerStore = LedgerStore(jdbc, balances)

    @Bean
    internal fun postLedger(store: LedgerStore): PostLedger = PostLedger(store)

    @Bean
    internal fun addressBalances(store: LedgerStore): AddressBalances = AddressBalances(store)
}
