package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.AccountEntity
import com.whatto.bcm.account.store.AccountRepository
import com.whatto.bcm.account.store.AccountStore
import org.springframework.boot.persistence.autoconfigure.EntityScan
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.data.jpa.repository.config.EnableJpaRepositories
import org.springframework.jdbc.core.simple.JdbcClient

/** 앱이 `@Import`로 가져오는 account 설정. */
@Configuration(proxyBeanMethods = false)
@EnableJpaRepositories(basePackageClasses = [AccountRepository::class])
@EntityScan(basePackageClasses = [AccountEntity::class])
class AccountConfiguration {
    @Bean
    internal fun accountStore(jdbc: JdbcClient, repository: AccountRepository): AccountStore =
        AccountStore(jdbc, repository)

    @Bean
    internal fun createAccount(store: AccountStore): CreateAccount = CreateAccount(store)

    @Bean
    internal fun findAccounts(store: AccountStore): FindAccounts = FindAccounts(store)
}
