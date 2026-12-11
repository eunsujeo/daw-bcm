package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.setting.BcmSettings

/** 설정 composition — 재고에 만들 (네트워크, 자산)(account.md 3절, 기동 검사를 지난 값). */
class Composition internal constructor(settings: BcmSettings) {
    val keys: List<AssetKey> = settings.composition
}
