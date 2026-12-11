package com.whatto.bcm.app.api.web

import com.whatto.bcm.account.usecase.Account
import com.whatto.bcm.account.usecase.AccountPurpose
import com.whatto.bcm.account.usecase.AccountPurposes
import com.whatto.bcm.account.usecase.BankAccountsResult
import com.whatto.bcm.account.usecase.CreateAccount
import com.whatto.bcm.account.usecase.CreateAccountResult
import com.whatto.bcm.account.usecase.FindAccounts
import jakarta.servlet.http.HttpServletRequest
import org.springframework.http.HttpStatus
import org.springframework.http.MediaType
import org.springframework.http.ResponseEntity
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.RestController

/** 고객 계정(공개 경로)과 은행 계정(운영 경로 `/admin/`) — openapi 계정·계정 운영. */
@RestController
class AccountController(private val createAccount: CreateAccount, private val findAccounts: FindAccounts) {
    // 본문은 nullable로만 받는다(빈 본문 → null → 400). required = false면 본문 없는 요청이 415 검사를 건너뛴다
    @PostMapping("/accounts", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun createCustomer(
        @RequestBody body: ByteArray?,
        request: HttpServletRequest,
    ): ResponseEntity<ApiBody<PublicAccount>> {
        val fields = JsonObjectBody.readStrings(body, listOf(EXTERNAL_ACCOUNT_ID))
        return created(createAccount.customer(fields.getValue(EXTERNAL_ACCOUNT_ID)), request, ::PublicAccount)
    }

    @GetMapping("/accounts/{accountId}")
    fun getCustomer(@PathVariable accountId: String, request: HttpServletRequest): ApiBody<PublicAccount> {
        val account = findAccounts.customer(accountId) ?: throw ApiException.accountNotFound()
        return ApiBody(PublicAccount(account), meta(request))
    }

    @PostMapping("/admin/accounts", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun createBank(@RequestBody body: ByteArray?, request: HttpServletRequest): ResponseEntity<ApiBody<Account>> {
        val fields = JsonObjectBody.readStrings(body, listOf(EXTERNAL_ACCOUNT_ID, PURPOSE))
        return created(createAccount.bank(fields.getValue(EXTERNAL_ACCOUNT_ID), fields.getValue(PURPOSE)), request) {
            it
        }
    }

    @GetMapping("/admin/accounts")
    fun listBank(
        @RequestParam(required = false) purpose: String?,
        request: HttpServletRequest,
    ): ApiBody<List<Account>> = when (val result = findAccounts.bank(purpose)) {
        is BankAccountsResult.Found -> ApiBody(result.accounts, meta(request))
        is BankAccountsResult.Invalid -> throw ApiException.validationFailed(result.problems)
    }

    @GetMapping("/admin/account-purposes")
    fun listPurposes(request: HttpServletRequest): ApiBody<List<AccountPurpose>> =
        ApiBody(AccountPurposes.bank, meta(request))

    private fun <T> created(
        result: CreateAccountResult,
        request: HttpServletRequest,
        view: (Account) -> T,
    ): ResponseEntity<ApiBody<T>> = when (result) {
        is CreateAccountResult.Created -> ResponseEntity.status(
            HttpStatus.CREATED,
        ).body(ApiBody(view(result.account), meta(request)))

        is CreateAccountResult.Existing -> ResponseEntity.ok(ApiBody(view(result.account), meta(request)))

        is CreateAccountResult.Invalid -> throw ApiException.validationFailed(result.problems)

        CreateAccountResult.PurposeMismatch -> throw ApiException.purposeMismatch()
    }

    private fun meta(request: HttpServletRequest) = Meta(RequestIdFilter.of(request))

    /** 공개 경로의 고객 계정 — 종류·용도는 싣지 않는다(openapi `PublicAccount`). */
    data class PublicAccount(val accountId: String, val externalAccountId: String) {
        constructor(account: Account) : this(account.accountId, account.externalAccountId)
    }

    private companion object {
        const val EXTERNAL_ACCOUNT_ID = "externalAccountId"
        const val PURPOSE = "purpose"
    }
}
