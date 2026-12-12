package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.OwnerStore

/** 계정의 그 네트워크 주소 — 벤더 지갑(서명 자원)이 없으면 보낼 수 없다. */
data class NetworkWallet(val address: String, val hasVendorWallet: Boolean)

/** 주소의 계정과 그 풀(`CUSTOMER`·`BANK` — 계정 용도에서 정함). */
data class AddressOwner(val accountId: String, val purpose: String) {
    val pool: String get() = AccountPurposes.poolOf(purpose) ?: error("풀을 모르는 계정 용도: $purpose")
}

/** 송금 접수·조회가 읽는 계정 쪽 사실(transfer.md 2절·9절). 계정 매핑은 접수 때만 본다. */
class TransferAccounts internal constructor(private val store: OwnerStore) {
    /** 계정의 그 네트워크 주소. 형식이 틀린 id·없는 계정·주소 없음은 null. */
    fun wallet(accountId: String, network: String): NetworkWallet? =
        if (ACCOUNT_ID_FORMAT.matches(accountId)) store.wallet(accountId, network) else null

    fun mappedSymbols(accountId: String, network: String): Set<String> = store.mappedSymbols(accountId, network)

    /** 주소들(정규형)의 계정 — 계정 주소가 아니면 빠진다. */
    fun owners(network: String, addresses: Collection<String>): Map<String, AddressOwner> =
        if (addresses.isEmpty()) emptyMap() else store.owners(network, addresses)
}
