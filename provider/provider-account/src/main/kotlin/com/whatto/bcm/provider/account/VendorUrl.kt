package com.whatto.bcm.provider.account

import java.net.URI

/** 벤더 API 주소(연결 환경의 api_env) — 호출을 적어 커밋한 뒤에 URL 오류로 멈추지 않게 어댑터를 만들 때 본다. */
internal fun requireHttpUrl(url: String): String {
    val uri = runCatching { URI(url) }.getOrNull()
    require(uri != null && uri.scheme in setOf("http", "https") && !uri.host.isNullOrEmpty()) {
        "벤더 API 주소는 http·https URL: $url"
    }
    return url
}
