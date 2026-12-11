package com.whatto.bcm.account.usecase

import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test

class AccountPurposesTest {
    @Test
    fun `용도의 풀 — 고객 입금·옴니버스는 CUSTOMER, 운영 자금·출금 Pool은 BANK, 모르는 용도는 null`() {
        val pools = listOf("CUSTOMER_DEPOSIT", "CUSTOMER_OMNIBUS", "BANK_TREASURY", "BANK_WITHDRAWAL_POOL", "COMPANY")
            .map(AccountPurposes::poolOf)

        assertThat(pools).containsExactly("CUSTOMER", "CUSTOMER", "BANK", "BANK", null)
    }
}
