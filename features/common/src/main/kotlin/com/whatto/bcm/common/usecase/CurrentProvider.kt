package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.setting.BcmSettings

/** 이 배포가 붙은 벤더(설정 `bcm.provider` — 기동 검사를 지난 값). */
class CurrentProvider internal constructor(settings: BcmSettings) {
    val code: String = settings.provider
}
