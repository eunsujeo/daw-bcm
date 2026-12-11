package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.ledger.store.LedgerStore
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.jdbc.core.simple.JdbcClient

/** 앱이 `@Import`로 가져오는 ledger 설정. */
@Configuration(proxyBeanMethods = false)
class LedgerConfiguration {
    @Bean
    internal fun ledgerStore(jdbc: JdbcClient): LedgerStore = LedgerStore(jdbc)

    @Bean
    internal fun postLedger(store: LedgerStore): PostLedger = PostLedger(store)

    @Bean
    internal fun addressBalances(store: LedgerStore): AddressBalances = AddressBalances(store)

    @Bean
    internal fun poolBalances(store: LedgerStore): PoolBalances = PoolBalances(store)
}
