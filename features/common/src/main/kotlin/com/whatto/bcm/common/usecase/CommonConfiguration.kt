package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.asset.PublicAssetStore
import com.whatto.bcm.common.binding.DbProviderBindings
import com.whatto.bcm.common.binding.ProviderBindingEntity
import com.whatto.bcm.common.binding.ProviderBindingRepository
import com.whatto.bcm.common.catalog.AssetCatalog
import com.whatto.bcm.common.setting.BcmSettings
import org.springframework.boot.context.properties.EnableConfigurationProperties
import org.springframework.boot.persistence.autoconfigure.EntityScan
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.data.jpa.repository.config.EnableJpaRepositories
import org.springframework.jdbc.core.simple.JdbcClient

/** 앱이 `@Import`로 가져오는 common 설정. */
@Configuration(proxyBeanMethods = false)
@EnableConfigurationProperties(BcmSettings::class)
@EnableJpaRepositories(basePackageClasses = [ProviderBindingRepository::class])
@EntityScan(basePackageClasses = [ProviderBindingEntity::class])
class CommonConfiguration {
    @Bean
    internal fun assetCatalog(): AssetCatalog = AssetCatalog.load()

    @Bean
    internal fun startupCheck(
        settings: BcmSettings,
        catalog: AssetCatalog,
        jdbc: JdbcClient,
        repository: ProviderBindingRepository,
    ): StartupCheck = StartupCheck(settings, catalog, DbProviderBindings(jdbc, repository))

    @Bean
    internal fun listAssets(settings: BcmSettings, catalog: AssetCatalog, jdbc: JdbcClient): ListAssets =
        ListAssets(settings, catalog, PublicAssetStore(jdbc))

    @Bean
    internal fun currentProvider(settings: BcmSettings): CurrentProvider = CurrentProvider(settings)

    @Bean
    internal fun composition(settings: BcmSettings): Composition = Composition(settings)
}
