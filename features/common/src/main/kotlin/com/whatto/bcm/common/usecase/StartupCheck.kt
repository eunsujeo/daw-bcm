package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.binding.ProviderBinding
import com.whatto.bcm.common.binding.ProviderBindings
import com.whatto.bcm.common.catalog.AssetCatalog
import com.whatto.bcm.common.setting.BcmSettings

class StartupRefusedException(message: String) : RuntimeException(message)

/**
 * 기동 검사(common.md 1절) — 어긋나면 [StartupRefusedException]으로 뜨지 않는다.
 * 카탈로그 검사는 [AssetCatalog]를 만들 때 끝난다.
 */
class StartupCheck internal constructor(
    private val settings: BcmSettings,
    private val catalog: AssetCatalog,
    private val bindings: ProviderBindings,
) {
    fun run() {
        val s = settings
        // 환경별 자산을 읽는 벤더(Dfns 등)는 환경별 자산 검사를 더할 때까지 받지 않는다(progress.md '남은 것 — Dfns로 기동')
        refuseIf(s.provider !in SUPPORTED_PROVIDERS) { "모르는 provider '${s.provider}' — 받는 값: $SUPPORTED_PROVIDERS" }
        refuseIf(s.networkMode !in NETWORK_MODES) { "모르는 네트워크 모드 '${s.networkMode}' — 받는 값: $NETWORK_MODES" }
        // 연결 환경을 기록하기 전에 거절한다
        refuseIf(s.provider == LOCAL && s.networkMode == MAINNET) { "로컬 벤더는 mainnet으로 뜨지 않는다" }
        refuseIf(s.apiEnv.isBlank() || s.tenantId.isBlank()) { "API 환경·테넌트 id 설정이 비었다" }

        val wanted = ProviderBinding(s.provider, s.apiEnv, s.tenantId, s.networkMode)
        val recorded = bindings.recordAndRead(wanted)
        refuseIf(recorded != wanted) { "연결 환경이 DB에 기록된 것과 다르다 — DB $recorded, 설정 $wanted" }

        refuseIf(s.composition.isEmpty()) { "설정 composition이 0개다" }
        val duplicated = s.composition.groupBy { it }.filterValues { it.size > 1 }.keys
        refuseIf(duplicated.isNotEmpty()) { "설정 composition에 같은 조합이 여러 번 있다: $duplicated" }
        val outside = s.composition.filterNot { it in catalog }
        refuseIf(outside.isNotEmpty()) { "설정 composition이 고객 대상 카탈로그 밖이다: $outside" }
    }

    private inline fun refuseIf(refused: Boolean, message: () -> String) {
        if (refused) throw StartupRefusedException(message())
    }

    private companion object {
        const val LOCAL = "local"
        const val MAINNET = "mainnet"
        val SUPPORTED_PROVIDERS = setOf(LOCAL)
        val NETWORK_MODES = setOf("testnet", MAINNET)
    }
}
