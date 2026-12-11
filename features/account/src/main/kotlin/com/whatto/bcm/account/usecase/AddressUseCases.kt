package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.AddressStore
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.CurrentProvider
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.common.usecase.ListAssets
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate

/** 계정에 매핑된 조합 하나와 그 네트워크의 계정 주소. */
data class AccountAddress(val network: String, val symbol: String, val address: String)

sealed interface AddressResult {
    /** 이 계정에 매핑된 조합 전부, (network, symbol) 순. */
    data class Done(val accountId: String, val items: List<AccountAddress>) : AddressResult

    data class Invalid(val problems: List<FieldProblem>) : AddressResult

    data object AccountNotFound : AddressResult

    /** 자산 목록에 없는 조합의 `assets` 번째 전부. */
    data class AssetNotSupported(val indexes: List<Int>) : AddressResult

    /** 이 계정에서 뺀 조합의 `assets` 번째 전부. */
    data class MappingRemoved(val indexes: List<Int>) : AddressResult

    /** 계정 주소가 없고 연결할 `READY` 재고도 없음 — 503. */
    data object StockUnavailable : AddressResult
}

/**
 * 주소 발급(account.md 1.2·2.2절)과 매핑 빼기(1.3·2.3절). 계정 행 잠금부터 응답 읽기까지 한 트랜잭션이고,
 * 성공이 아니면 되돌린다. 벤더를 부르지 않는다.
 */
class AccountAddresses internal constructor(
    private val store: AddressStore,
    private val listAssets: ListAssets,
    private val provider: CurrentProvider,
    private val tx: TransactionTemplate,
) {
    private val log = LoggerFactory.getLogger(javaClass)

    fun issue(accountType: String, accountId: String, assets: List<AssetKey>, requestId: String): AddressResult {
        assetsProblems(assets)?.let { return it }
        if (!ACCOUNT_ID_FORMAT.matches(accountId)) return AddressResult.AccountNotFound
        val result = inTransaction {
            if (!store.lockAccount(accountId, accountType)) return@inTransaction AddressResult.AccountNotFound
            val listed = listedAssets()
            val notListed = assets.indices.filter { assets[it] !in listed }
            if (notListed.isNotEmpty()) return@inTransaction AddressResult.AssetNotSupported(notListed)
            val wanted = assets.toSet()
            val removed = store.unmapped(accountId, wanted)
            if (removed.isNotEmpty()) {
                return@inTransaction AddressResult.MappingRemoved(assets.indices.filter { assets[it] in removed })
            }
            if (!store.hasAddress(accountId) && !assignStock(accountId, listed)) {
                return@inTransaction AddressResult.StockUnavailable
            }
            store.map(accountId, wanted, requestId)
            AddressResult.Done(accountId, mapped(accountId, listed))
        }
        if (result == AddressResult.StockUnavailable) {
            log.warn("alert=ADDRESS_STOCK_UNAVAILABLE provider={} accountId={}", provider.code, accountId)
        }
        return result
    }

    fun remove(accountType: String, accountId: String, assets: List<AssetKey>, requestId: String): AddressResult {
        assetsProblems(assets)?.let { return it }
        if (!ACCOUNT_ID_FORMAT.matches(accountId)) return AddressResult.AccountNotFound
        return inTransaction {
            if (!store.lockAccount(accountId, accountType)) return@inTransaction AddressResult.AccountNotFound
            store.unmap(accountId, assets.toSet(), requestId)
            AddressResult.Done(accountId, mapped(accountId, listedAssets()))
        }
    }

    private fun listedAssets(): Set<AssetKey> = listAssets.list().map { it.key() }.toSet()

    /** 이 벤더의 `READY` 재고 가운데 public asset이 다 있는 것 하나를 이 계정에 연결(3.4절). 없으면 false. */
    private fun assignStock(accountId: String, listed: Set<AssetKey>): Boolean {
        val stockNo = store.lockReadyStock(provider.code, listed) ?: return false
        // 잠근 READY 재고라 0행이 될 수 없다 — 되면 전체를 되돌린다
        check(store.assignStock(stockNo)) { "잠근 재고 $stockNo 가 READY가 아니다" }
        check(store.insertAddressesFromStock(accountId, stockNo) > 0) { "재고 $stockNo 에 네트워크 주소가 없다" }
        return true
    }

    // 자산 목록에서 빠진 조합은 응답에서도 뺀다(openapi 발급·빼기 설명)
    private fun mapped(accountId: String, listed: Set<AssetKey>): List<AccountAddress> = store
        .mappedAddresses(accountId)
        .filter { AssetKey(it.network, it.symbol) in listed }
        .sortedWith(compareBy(AccountAddress::network, AccountAddress::symbol))

    private fun inTransaction(work: () -> AddressResult): AddressResult = tx.execute { status ->
        work().also { if (it !is AddressResult.Done) status.setRollbackOnly() }
    }!!

    private fun assetsProblems(assets: List<AssetKey>): AddressResult.Invalid? {
        val problems =
            if (assets.isEmpty()) {
                listOf(FieldProblem(ASSETS, "must have at least 1 item"))
            } else {
                assets.flatMapIndexed { i, key ->
                    listOfNotNull(
                        FieldProblem("$ASSETS[$i].network", NETWORK_RULE).takeUnless { NETWORK.matches(key.network) },
                        FieldProblem("$ASSETS[$i].symbol", SYMBOL_RULE).takeUnless { SYMBOL.matches(key.symbol) },
                    )
                }
            }
        return if (problems.isEmpty()) null else AddressResult.Invalid(problems)
    }

    private companion object {
        const val ASSETS = "assets"

        // openapi NetworkId·AssetSymbol
        val NETWORK = Regex("^[A-Z][A-Z0-9_]{1,63}$")
        val SYMBOL = Regex("^[A-Z][A-Z0-9]{1,15}$")
        const val NETWORK_RULE = "must match ^[A-Z][A-Z0-9_]{1,63}$"
        const val SYMBOL_RULE = "must match ^[A-Z][A-Z0-9]{1,15}$"
    }
}
