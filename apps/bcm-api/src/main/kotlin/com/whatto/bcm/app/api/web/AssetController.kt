package com.whatto.bcm.app.api.web

import com.whatto.bcm.common.usecase.Asset
import com.whatto.bcm.common.usecase.ListAssets
import jakarta.servlet.http.HttpServletRequest
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

@RestController
class AssetController(private val listAssets: ListAssets) {
    @GetMapping("/assets")
    fun list(request: HttpServletRequest): ApiBody<List<Asset>> =
        ApiBody(listAssets.list(), Meta(RequestIdFilter.of(request)))
}
