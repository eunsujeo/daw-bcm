package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.AccountStore
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.common.usecase.Ids

sealed interface CreateAccountResult {
    data class Created(val account: Account) : CreateAccountResult

    /** 같은 `externalAccountId`·같은 종류·용도 — 멱등 200. */
    data class Existing(val account: Account) : CreateAccountResult

    data class Invalid(val problems: List<FieldProblem>) : CreateAccountResult

    /** 같은 `externalAccountId`를 종류나 용도가 다른 계정이 쓴다 — 409 `PURPOSE_MISMATCH`, 아무것도 바꾸지 않음. */
    data object PurposeMismatch : CreateAccountResult
}

/** 계정 만들기(account.md 1.1·2.1절) — 벤더를 부르지 않는다. */
class CreateAccount internal constructor(private val store: AccountStore) {
    fun customer(externalAccountId: String): CreateAccountResult =
        create(externalAccountId, AccountTypes.CUSTOMER, AccountPurposes.CUSTOMER_DEPOSIT, emptyList())

    fun bank(externalAccountId: String, purpose: String): CreateAccountResult {
        val purposeProblems = if (AccountPurposes.isBank(purpose)) emptyList() else listOf(notBankPurpose("purpose"))
        return create(externalAccountId, AccountTypes.BANK, purpose, purposeProblems)
    }

    private fun create(
        externalAccountId: String,
        type: String,
        purpose: String,
        otherProblems: List<FieldProblem>,
    ): CreateAccountResult {
        val problems = externalAccountIdProblems(externalAccountId) + otherProblems
        if (problems.isNotEmpty()) return CreateAccountResult.Invalid(problems)

        val wanted = Account(Ids.next("acc"), type, externalAccountId, purpose)
        if (store.insertIfAbsent(wanted)) return CreateAccountResult.Created(wanted)
        // 같은 ref가 이미 있음 — UNIQUE (ext_acnt_id)가 동시 요청도 하나만 남긴다
        val existing =
            store.findByExternalAccountId(externalAccountId) ?: error("넣지 못했는데 같은 ref 계정이 없다: $externalAccountId")
        return if (existing.accountType == type && existing.purpose == purpose) {
            CreateAccountResult.Existing(existing)
        } else {
            CreateAccountResult.PurposeMismatch
        }
    }

    private fun externalAccountIdProblems(value: String): List<FieldProblem> {
        // NUL은 PostgreSQL이 거절하고 짝 없는 surrogate는 드라이버가 '?'로 바꿔 저장한다 — 둘 다 400으로
        val unstorable = value.codePoints().anyMatch {
            it == 0 ||
                it in Character.MIN_SURROGATE.code..Character.MAX_SURROGATE.code
        }
        if (unstorable) return listOf(FieldProblem(EXTERNAL_ACCOUNT_ID, UNSTORABLE_RULE))
        val length = value.codePointCount(0, value.length)
        val ok = length in 1..MAX_EXTERNAL_ACCOUNT_ID && value == value.trim()
        return if (ok) emptyList() else listOf(FieldProblem(EXTERNAL_ACCOUNT_ID, EXTERNAL_ACCOUNT_ID_RULE))
    }

    internal companion object {
        const val MAX_EXTERNAL_ACCOUNT_ID = 128
        const val EXTERNAL_ACCOUNT_ID = "externalAccountId"
        const val EXTERNAL_ACCOUNT_ID_RULE = "must be 1..128 characters without leading or trailing whitespace"
        const val UNSTORABLE_RULE = "must not contain NUL or unpaired surrogate characters"
    }
}

internal fun notBankPurpose(field: String) = FieldProblem(field, "must be a bank account purpose")

sealed interface BankAccountsResult {
    data class Found(val accounts: List<Account>) : BankAccountsResult

    data class Invalid(val problems: List<FieldProblem>) : BankAccountsResult
}

/** 계정 조회(account.md 4절) — 공개 경로는 고객 계정만, 운영 경로는 은행 계정만. */
class FindAccounts internal constructor(private val store: AccountStore) {
    /** 형식이 틀린 id·은행 계정 id는 없는 것과 같다(404). */
    fun customer(accountId: String): Account? {
        if (!ACCOUNT_ID.matches(accountId)) return null
        return store.findById(accountId)?.takeIf { it.accountType == AccountTypes.CUSTOMER }
    }

    /** 은행 계정 전부(계정 id 순), [purpose]가 있으면 그 용도만. */
    fun bank(purpose: String?): BankAccountsResult {
        if (purpose != null &&
            !AccountPurposes.isBank(purpose)
        ) {
            return BankAccountsResult.Invalid(listOf(notBankPurpose("purpose")))
        }
        return BankAccountsResult.Found(store.listBank(purpose))
    }

    private companion object {
        val ACCOUNT_ID = Regex("^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$")
    }
}
