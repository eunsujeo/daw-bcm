package com.whatto.bcm.app.executor

import com.whatto.bcm.provider.transfer.dfns.DfnsTransferPort
import com.whatto.bcm.provider.transfer.local.LocalTransferPort
import com.whatto.bcm.transfer.port.TransferPort
import org.springframework.boot.context.properties.ConfigurationProperties
import org.springframework.boot.context.properties.EnableConfigurationProperties
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import java.time.Duration

/** 벤더 어댑터 설정 — 비밀 값(`bcm.dfns.*`)은 배포 환경 변수로만 넣는다(`BCM_DFNS_AUTH_TOKEN` 등, 커밋하지 않음). */
@ConfigurationProperties("bcm")
data class VendorProperties(
    val provider: String = "",
    val apiEnv: String = "",
    val vendorCallTimeout: Duration = Duration.ZERO,
    val dfns: Dfns = Dfns(),
) {
    data class Dfns(val authToken: String = "", val credentialId: String = "", val privateKey: String = "") {
        // 설정 객체가 로그·예외 글에 실려도 비밀 값이 나가지 않게
        override fun toString() = "Dfns(credentialId=$credentialId)"
    }
}

/** `bcm.provider`로 [TransferPort] 어댑터를 고른다(provider 모듈은 Spring에 의존하지 않음). */
@Configuration(proxyBeanMethods = false)
@EnableConfigurationProperties(VendorProperties::class)
class TransferPortConfiguration {
    @Bean
    fun transferPort(properties: VendorProperties): TransferPort = transferPortFor(properties)
}

// 연결 환경(bcm_prvd_bndg_m) 대조 전까지 local만 — 서명 권한 앱이 DB의 벤더 지갑 id를 다른 벤더 환경에 보내지 않게
internal fun transferPortFor(p: VendorProperties, accepted: Set<String> = setOf("local")): TransferPort {
    require(p.provider in accepted) { "연결 환경 대조 전에는 받지 않는 provider: ${p.provider} — 받는 값: $accepted" }
    return adapterFor(p)
}

private fun adapterFor(p: VendorProperties): TransferPort = when (p.provider) {
    "local" -> LocalTransferPort(p.apiEnv, p.vendorCallTimeout)

    "dfns" -> DfnsTransferPort.fromSecrets(
        p.apiEnv,
        p.dfns.authToken,
        p.dfns.credentialId,
        p.dfns.privateKey,
        p.vendorCallTimeout,
    )

    else -> throw IllegalArgumentException("벤더 어댑터가 없는 provider: ${p.provider}")
}
