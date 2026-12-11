package com.whatto.bcm.common.setting

import com.whatto.bcm.common.usecase.AssetKey
import org.springframework.boot.context.properties.ConfigurationProperties

/** 배포 설정(환경 변수 `BCM_PROVIDER` 등). 빈 값은 기동 검사가 거절한다. */
@ConfigurationProperties("bcm")
internal data class BcmSettings(
    val provider: String = "",
    val apiEnv: String = "",
    val tenantId: String = "",
    val networkMode: String = "",
    // 설정 composition — 재고에 만들 (네트워크, 자산)
    val composition: List<AssetKey> = emptyList(),
)
