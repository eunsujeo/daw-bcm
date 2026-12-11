package com.whatto.bcm.common.catalog

import com.whatto.bcm.common.usecase.Asset
import com.whatto.bcm.common.usecase.AssetKey
import tools.jackson.databind.DeserializationFeature
import tools.jackson.databind.MapperFeature
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.KotlinModule
import tools.jackson.module.kotlin.readValue

/** 저장소의 고객 대상 자산 카탈로그(`bcm/asset-catalog.json`). 만들 때 검사하고, 틀리면 앱이 뜨지 않는다. */
internal class AssetCatalog private constructor(assets: List<Asset>) {
    private val byKey = assets.associateBy { it.key() }

    operator fun contains(key: AssetKey): Boolean = key in byKey

    fun get(key: AssetKey): Asset = byKey[key] ?: error("카탈로그에 없는 조합: $key")

    private class File(val assets: List<Asset>)

    companion object {
        private const val RESOURCE = "bcm/asset-catalog.json"

        // openapi NetworkId·AssetSymbol과 같은 모양
        private val NETWORK = Regex("^[A-Z][A-Z0-9_]{1,63}$")
        private val SYMBOL = Regex("^[A-Z][A-Z0-9]{1,15}$")
        private val EVM_CONTRACT = Regex("^0x[0-9a-f]{40}$")
        private val BASE58_CONTRACT = Regex("^[1-9A-HJ-NP-Za-km-z]{32,44}$")

        private val mapper =
            JsonMapper
                .builder()
                .addModule(KotlinModule.Builder().build())
                .enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                // 자릿수에 "6"·6.9가 조용히 6이 되지 않게
                .disable(MapperFeature.ALLOW_COERCION_OF_SCALARS)
                .disable(DeserializationFeature.ACCEPT_FLOAT_AS_INT)
                .build()

        fun load(): AssetCatalog {
            val text =
                AssetCatalog::class.java.classLoader
                    .getResourceAsStream(RESOURCE)
                    ?.use { String(it.readAllBytes(), Charsets.UTF_8) }
                    ?: error("카탈로그 파일이 없다: $RESOURCE")
            return parse(text)
        }

        fun parse(json: String): AssetCatalog {
            val assets = mapper.readValue<File>(json).assets
            val problems =
                buildList {
                    if (assets.isEmpty()) add("자산이 0개")
                    assets.forEach { a ->
                        if (!NETWORK.matches(a.network)) add("네트워크 코드 모양: ${a.key()}")
                        if (!SYMBOL.matches(a.symbol)) add("자산 기호 모양: ${a.key()}")
                        if (a.decimals < 0) add("자릿수가 음수: ${a.key()}")
                        // EVM은 소문자 정규형, 그 밖(Solana mint)은 base58
                        if (!EVM_CONTRACT.matches(a.contract) && !BASE58_CONTRACT.matches(a.contract)) {
                            add("토큰 주소 모양: ${a.key()} ${a.contract}")
                        }
                    }
                    assets.groupBy { it.key() }.filterValues { it.size > 1 }.keys.forEach { add("같은 조합이 여러 번: $it") }
                }
            check(problems.isEmpty()) { "자산 카탈로그가 틀렸다 — ${problems.joinToString("; ")}" }
            return AssetCatalog(assets)
        }
    }
}
