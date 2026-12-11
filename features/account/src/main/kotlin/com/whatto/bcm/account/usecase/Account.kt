package com.whatto.bcm.account.usecase

/** 계정(account.md 5.1절). 만든 뒤 바뀌지 않는다. */
data class Account(val accountId: String, val accountType: String, val externalAccountId: String, val purpose: String)

/** 계정 용도 — BCM 코드가 정본(openapi `GET /admin/account-purposes`). */
data class AccountPurpose(
    val code: String,
    val displayName: String,
    val description: String,
    val accountTypes: List<String>,
    val pool: String,
    val addressRole: String,
    val issuesAddresses: Boolean,
)

/** 계정 id 형식 — `acc_` + Crockford Base32 26자(common `Ids`). 형식이 틀린 id는 없는 계정과 같다(404). */
internal val ACCOUNT_ID_FORMAT = Regex("^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$")

/** 계정 종류(`acnt_typ_cd`). */
object AccountTypes {
    const val CUSTOMER = "CUSTOMER"
    const val BANK = "BANK"
}

object AccountPurposes {
    const val CUSTOMER_DEPOSIT = "CUSTOMER_DEPOSIT"

    /** 은행 계정 용도, 정의 순서. 고객 계정은 늘 [CUSTOMER_DEPOSIT]라 목록에 없다. */
    val bank: List<AccountPurpose> =
        listOf(
            AccountPurpose(
                "CUSTOMER_OMNIBUS",
                "고객용 옴니버스",
                "고객 받는 주소의 집금처.",
                listOf(AccountTypes.BANK),
                "CUSTOMER",
                "OMNIBUS",
                true,
            ),
            AccountPurpose(
                "BANK_TREASURY",
                "은행 운영 자금",
                "은행 운영 자금 지갑.",
                listOf(AccountTypes.BANK),
                "BANK",
                "TREASURY",
                true,
            ),
            AccountPurpose(
                "BANK_WITHDRAWAL_POOL",
                "출금 Pool",
                "출금 Pool의 주소 하나 — 출금이 나가는 곳. 여러 개 만들 수 있고 BCM이 돌아가며 씁니다.",
                listOf(AccountTypes.BANK),
                "BANK",
                "WITHDRAWAL_POOL",
                true,
            ),
        )

    fun isBank(code: String): Boolean = bank.any { it.code == code }

    /** 용도의 풀(`CUSTOMER`·`BANK`) — 고객 계정 용도는 `CUSTOMER`, 모르는 용도는 null. */
    fun poolOf(code: String): String? =
        if (code == CUSTOMER_DEPOSIT) AccountTypes.CUSTOMER else bank.firstOrNull { it.code == code }?.pool
}
