package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.binding.ProviderBindingEntity
import com.whatto.bcm.common.binding.ProviderBindingRepository
import org.springframework.boot.persistence.autoconfigure.EntityScan
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.data.jpa.repository.config.EnableJpaRepositories

/**
 * 연결 환경을 쓰지 않고 읽기만 하는 앱(`bcm-executor`)의 기동 대조 — 설정의 provider·API 환경이 DB에 기록된 것과
 * 같아야 뜬다(account.md 5.10절). 행이 없으면(기록하는 앱이 아직 안 뜸) 거절한다.
 */
class BindingCheck internal constructor(private val repository: ProviderBindingRepository) {
    fun run(provider: String, apiEnv: String) {
        val row = repository.findById(BNDG_NO).orElse(null)
            ?: throw StartupRefusedException("연결 환경이 DB에 없다 — bcm-api나 bcm-scheduler가 먼저 기록한다")
        if (row.prvdCd != provider || row.apiEnv != apiEnv) {
            throw StartupRefusedException(
                "연결 환경이 DB에 기록된 것과 다르다 — DB (${row.prvdCd}, ${row.apiEnv}), 설정 ($provider, $apiEnv)",
            )
        }
    }

    private companion object {
        const val BNDG_NO: Short = 1
    }
}

/** 연결 환경을 읽기만 하는 앱이 `@Import`로 가져오는 설정. */
@Configuration(proxyBeanMethods = false)
@EnableJpaRepositories(basePackageClasses = [ProviderBindingRepository::class])
@EntityScan(basePackageClasses = [ProviderBindingEntity::class])
class BindingCheckConfiguration {
    @Bean
    internal fun bindingCheck(repository: ProviderBindingRepository): BindingCheck = BindingCheck(repository)
}
