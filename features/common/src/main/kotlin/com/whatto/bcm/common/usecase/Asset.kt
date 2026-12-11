package com.whatto.bcm.common.usecase

/** 공통 키 (네트워크, 자산 기호) — DAW-CORE와 같은 키. */
data class AssetKey(val network: String, val symbol: String)

/** 카탈로그의 고객 대상 자산 한 줄. `contract`는 정규형(EVM 소문자, Solana base58 그대로). */
data class Asset(val network: String, val symbol: String, val decimals: Int, val contract: String) {
    fun key(): AssetKey = AssetKey(network, symbol)
}
