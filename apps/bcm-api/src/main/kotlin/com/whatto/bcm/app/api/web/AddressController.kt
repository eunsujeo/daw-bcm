package com.whatto.bcm.app.api.web

import com.whatto.bcm.account.usecase.AccountAddress
import com.whatto.bcm.account.usecase.AccountAddresses
import com.whatto.bcm.account.usecase.AccountTypes
import com.whatto.bcm.account.usecase.AddressPageResult
import com.whatto.bcm.account.usecase.AddressQuery
import com.whatto.bcm.account.usecase.AddressResult
import jakarta.servlet.http.HttpServletRequest
import org.springframework.beans.factory.annotation.Value
import org.springframework.http.MediaType
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.RestController

/** 주소 발급·매핑 빼기·조회 — 고객 계정(공개 경로)과 은행 계정(운영 경로 `/admin/`), openapi 주소 발급·은행 계정 주소 운영. */
@RestController
class AddressController(
    private val addresses: AccountAddresses,
    @Value("\${bcm.issue-retry-after-seconds}") private val retryAfterSeconds: Int,
) {
    init {
        require(retryAfterSeconds >= 1) { "bcm.issue-retry-after-seconds는 1 이상이어야 한다: $retryAfterSeconds" }
    }

    // 본문은 nullable로 받는다(AccountController와 같음 — 빈 본문은 400, 본문 없는 요청도 415 검사를 거친다)
    @PostMapping("/accounts/{accountId}/addresses", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun issueCustomer(@PathVariable accountId: String, @RequestBody body: ByteArray?, request: HttpServletRequest) =
        reply(request) { addresses.issue(AccountTypes.CUSTOMER, accountId, JsonObjectBody.readAssets(body), it) }

    @PostMapping("/accounts/{accountId}/addresses/remove", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun removeCustomer(@PathVariable accountId: String, @RequestBody body: ByteArray?, request: HttpServletRequest) =
        reply(request) { addresses.remove(AccountTypes.CUSTOMER, accountId, JsonObjectBody.readAssets(body), it) }

    @PostMapping("/admin/accounts/{accountId}/addresses", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun issueBank(@PathVariable accountId: String, @RequestBody body: ByteArray?, request: HttpServletRequest) =
        reply(request) { addresses.issue(AccountTypes.BANK, accountId, JsonObjectBody.readAssets(body), it) }

    @PostMapping("/admin/accounts/{accountId}/addresses/remove", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun removeBank(@PathVariable accountId: String, @RequestBody body: ByteArray?, request: HttpServletRequest) =
        reply(request) { addresses.remove(AccountTypes.BANK, accountId, JsonObjectBody.readAssets(body), it) }

    // 쿼리는 문자열로 받아 형식은 usecase가 본다 — 같은 이름이 둘이면 쉼표로 이어져 형식 400
    @GetMapping("/accounts/{accountId}/addresses")
    fun listCustomer(
        @PathVariable accountId: String,
        @RequestParam(required = false) network: String?,
        @RequestParam(required = false) symbol: String?,
        @RequestParam(required = false) limit: String?,
        @RequestParam(required = false) order: String?,
        @RequestParam(required = false) cursor: String?,
        request: HttpServletRequest,
    ) = page(
        request,
        addresses.list(AccountTypes.CUSTOMER, accountId, AddressQuery(network, symbol, limit, order, cursor)),
    )

    @GetMapping("/admin/accounts/{accountId}/addresses")
    fun listBank(
        @PathVariable accountId: String,
        @RequestParam(required = false) network: String?,
        @RequestParam(required = false) symbol: String?,
        @RequestParam(required = false) limit: String?,
        @RequestParam(required = false) order: String?,
        @RequestParam(required = false) cursor: String?,
        request: HttpServletRequest,
    ) = page(request, addresses.list(AccountTypes.BANK, accountId, AddressQuery(network, symbol, limit, order, cursor)))

    private fun page(request: HttpServletRequest, result: AddressPageResult): PageBody<AccountAddress> = when (result) {
        is AddressPageResult.Found -> PageBody(
            result.items,
            Pagination(result.nextCursor, result.nextCursor != null),
            Meta(RequestIdFilter.of(request)),
        )

        is AddressPageResult.Invalid -> throw ApiException.validationFailed(result.problems)

        AddressPageResult.AccountNotFound -> throw ApiException.accountNotFound()
    }

    private fun reply(request: HttpServletRequest, call: (String) -> AddressResult): ApiBody<Issued> {
        val requestId = RequestIdFilter.of(request)
        return when (val result = call(requestId)) {
            is AddressResult.Done -> ApiBody(Issued(result.accountId, result.items), Meta(requestId))
            is AddressResult.Invalid -> throw ApiException.validationFailed(result.problems)
            AddressResult.AccountNotFound -> throw ApiException.accountNotFound()
            is AddressResult.AssetNotSupported -> throw ApiException.assetNotSupported(result.indexes)
            is AddressResult.MappingRemoved -> throw ApiException.mappingRemoved(result.indexes)
            AddressResult.StockUnavailable -> throw ApiException.addressStockUnavailable(retryAfterSeconds)
        }
    }

    /** openapi `IssueResult`. */
    data class Issued(val accountId: String, val items: List<AccountAddress>)
}
