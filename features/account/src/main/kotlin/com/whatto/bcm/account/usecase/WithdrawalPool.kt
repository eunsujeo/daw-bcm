package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.PoolStore
import org.springframework.transaction.support.TransactionSynchronizationManager

/** 출금 접수가 부르는 출금 Pool(account.md 2.1절, transfer.md 1절). 막힘·잔고는 부르는 쪽(transfer)이 거른다. */
class WithdrawalPool internal constructor(private val store: PoolStore) {
    /** 그 (네트워크, 자산)으로 출금할 Pool 주소들(벤더 지갑 있음), 주소 순. 비었으면 출금할 지갑 없음. */
    fun addresses(network: String, symbol: String): List<String> = store.addresses(network, symbol)

    /** 받는 주소가 그 네트워크의 BCM 주소(계정 주소, 재고 기본 주소)인지. [address]는 정규형. */
    fun isBcmAddress(network: String, address: String): Boolean = store.isBcmAddress(network, address)

    /**
     * [targets] 가운데 마지막 배정 시각이 가장 이른 주소 하나를 배정하고 돌려준다. 그사이 다른 접수가 배정했으면 null —
     * 충돌 행 잠금이 남으므로 부르는 쪽은 트랜잭션을 되돌리고 새 트랜잭션에서 다시 고른다. 송금 저장과 한 트랜잭션 안에서 부른다.
     */
    fun assign(network: String, targets: Collection<String>): String? {
        check(TransactionSynchronizationManager.isActualTransactionActive()) { "배정은 송금 저장과 한 트랜잭션 안에서" }
        require(targets.isNotEmpty()) { "배정할 주소가 없다" }
        val read = store.oldest(network, targets)
        return read.address.takeIf { store.assign(network, read) }
    }
}
