package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.account.store.FillStore
import com.whatto.bcm.common.usecase.Composition
import com.whatto.bcm.common.usecase.CurrentProvider
import org.springframework.boot.context.properties.ConfigurationProperties
import org.springframework.boot.context.properties.EnableConfigurationProperties
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration

/** 채우기 설정 값(account.md 3.1절 설정·한도) — 범위는 기동 검사가 본다. */
@ConfigurationProperties("bcm")
internal data class FillProperties(
    val fillCheckInterval: Duration = Duration.ZERO,
    val fillTargetCount: Int = 0,
    val fillRoundMax: Int = 0,
    val fillStartPercent: Int = 0,
    val vendorCallTimeout: Duration = Duration.ZERO,
)

/** 재고 채우기 — `bcm-scheduler`만 `@Import`한다. [WalletPort]는 그 앱이 `bcm.provider`로 고른다. */
@Configuration(proxyBeanMethods = false)
@EnableConfigurationProperties(FillProperties::class)
class FillConfiguration {
    @Bean
    internal fun stockFill(
        jdbc: JdbcClient,
        wallets: WalletPort,
        properties: FillProperties,
        composition: Composition,
        provider: CurrentProvider,
        transactions: PlatformTransactionManager,
    ): StockFill = StockFill(
        FillStore(jdbc),
        wallets,
        FillSettings(properties.fillTargetCount, properties.fillRoundMax, properties.fillStartPercent),
        composition.keys,
        provider.code,
        TransactionTemplate(transactions),
    )

    @Bean
    internal fun fillStartupCheck(
        properties: FillProperties,
        composition: Composition,
        wallets: WalletPort,
    ): FillStartupCheck = FillStartupCheck(properties, composition.keys, wallets.bulkMaxCount, wallets::bulkJobs)
}
