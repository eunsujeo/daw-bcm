package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.AccountEntity
import com.whatto.bcm.account.store.AccountRepository
import com.whatto.bcm.account.store.AccountStore
import com.whatto.bcm.account.store.AddressStore
import com.whatto.bcm.account.store.OwnerStore
import com.whatto.bcm.account.store.PoolStore
import com.whatto.bcm.common.usecase.CurrentProvider
import com.whatto.bcm.common.usecase.ListAssets
import org.springframework.boot.persistence.autoconfigure.EntityScan
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.context.annotation.Import
import org.springframework.data.jpa.repository.config.EnableJpaRepositories
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate

/** 앱이 `@Import`로 가져오는 account 설정. */
@Configuration(proxyBeanMethods = false)
@EnableJpaRepositories(basePackageClasses = [AccountRepository::class])
@EntityScan(basePackageClasses = [AccountEntity::class])
@Import(TransferAccountsConfiguration::class)
class AccountConfiguration {
    @Bean
    internal fun accountStore(jdbc: JdbcClient, repository: AccountRepository): AccountStore =
        AccountStore(jdbc, repository)

    @Bean
    internal fun createAccount(store: AccountStore): CreateAccount = CreateAccount(store)

    @Bean
    internal fun findAccounts(store: AccountStore): FindAccounts = FindAccounts(store)

    // 발급·빼기는 READ COMMITTED(PostgreSQL 기본) — 재고를 잠근 뒤 낸 문장이 직전 커밋을 본다(account.md 3.4절)
    @Bean
    internal fun accountAddresses(
        jdbc: JdbcClient,
        listAssets: ListAssets,
        provider: CurrentProvider,
        transactions: PlatformTransactionManager,
    ): AccountAddresses = AccountAddresses(AddressStore(jdbc), listAssets, provider, TransactionTemplate(transactions))

    @Bean
    internal fun withdrawalPool(jdbc: JdbcClient): WithdrawalPool = WithdrawalPool(PoolStore(jdbc))
}

/** 송금 쪽 계정 읽기만 — 계정 설정 전체를 쓰지 않는 앱(`bcm-executor`)도 `@Import`한다. */
@Configuration(proxyBeanMethods = false)
class TransferAccountsConfiguration {
    @Bean
    internal fun transferAccounts(jdbc: JdbcClient): TransferAccounts = TransferAccounts(OwnerStore(jdbc))
}
