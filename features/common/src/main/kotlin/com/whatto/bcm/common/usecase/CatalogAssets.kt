package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.catalog.AssetCatalog
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration

/** 카탈로그의 자산 한 줄(자릿수·토큰 주소) — DB 없이, 공개 여부와 상관없이(이미 접수한 송금을 보낼 때). */
class CatalogAssets internal constructor(private val catalog: AssetCatalog) {
    fun get(key: AssetKey): Asset? = if (key in catalog) catalog.get(key) else null
}

/** 카탈로그만 쓰는 앱(`bcm-executor`)이 `@Import`로 가져온다 — common 설정 전체(연결 환경 표)를 쓰지 않는다. */
@Configuration(proxyBeanMethods = false)
class CatalogAssetsConfiguration {
    @Bean
    fun catalogAssets(): CatalogAssets = CatalogAssets(AssetCatalog.load())
}
