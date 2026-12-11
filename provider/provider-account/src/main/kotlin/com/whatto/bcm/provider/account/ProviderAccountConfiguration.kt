package com.whatto.bcm.provider.account

import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.provider.account.local.LocalWalletPort
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import java.time.Duration

/** 앱이 `@Import`로 가져오는 벤더 어댑터 — 설정 `bcm.provider`의 벤더 하나만 빈이 된다. */
@Configuration(proxyBeanMethods = false)
class ProviderAccountConfiguration {
    // 개발 전용 로컬 벤더 — base URL은 연결 환경의 api_env(bcm.api-env)
    @Bean
    @ConditionalOnProperty(name = ["bcm.provider"], havingValue = "local")
    fun localWalletPort(
        @Value("\${bcm.api-env}") baseUrl: String,
        @Value("\${bcm.vendor-call-timeout}") callTimeout: Duration,
    ): WalletPort = LocalWalletPort(baseUrl, callTimeout)
}
