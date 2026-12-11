package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.asset.PublicAssetStore
import com.whatto.bcm.common.catalog.AssetCatalog
import com.whatto.bcm.common.setting.BcmSettings

/** `GET /assets` — public asset 목록 가운데 설정 composition 안의 조합, 자릿수·토큰 주소는 카탈로그에서(common.md 2절). */
class ListAssets internal constructor(
    private val settings: BcmSettings,
    private val catalog: AssetCatalog,
    private val store: PublicAssetStore,
) {
    fun list(): List<Asset> {
        val composition = settings.composition.toSet()
        return store
            .keys()
            .filter { it in composition }
            .map(catalog::get)
            .sortedWith(compareBy(Asset::network, Asset::symbol))
    }
}
