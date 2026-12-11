package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.store.AddressStore
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.CurrentProvider
import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.common.usecase.ListAssets
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.util.Base64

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

/** 주소 조회 쿼리 — 받은 그대로(형식 확인은 [AccountAddresses.list]). */
data class AddressQuery(
    val network: String? = null,
    val symbol: String? = null,
    val limit: String? = null,
    val order: String? = null,
    val cursor: String? = null,
)

sealed interface AddressPageResult {
    /** [nextCursor]가 null이면 마지막 페이지. */
    data class Found(val items: List<AccountAddress>, val nextCursor: String?) : AddressPageResult

    data class Invalid(val problems: List<FieldProblem>) : AddressPageResult

    data object AccountNotFound : AddressPageResult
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

    /** 주소 조회(account.md 4절) — 쿼리 형식이 계정 확인보다 먼저, (network, symbol) 순, 커서는 마지막 줄의 조합. */
    fun list(accountType: String, accountId: String, query: AddressQuery): AddressPageResult {
        val problems = mutableListOf<FieldProblem>()
        if (unlike(query.network, NETWORK)) problems += FieldProblem(NETWORK_FIELD, NETWORK_RULE)
        if (unlike(query.symbol, SYMBOL)) problems += FieldProblem(SYMBOL_FIELD, SYMBOL_RULE)
        val limit = if (query.limit == null) DEFAULT_LIMIT else query.limit.toIntOrNull()?.takeIf { it in 1..MAX_LIMIT }
        if (limit == null) problems += FieldProblem(LIMIT, LIMIT_RULE)
        val order = query.order ?: ASC
        if (order != ASC && order != DESC) problems += FieldProblem(ORDER, ORDER_RULE)
        val scope = listOf(CURSOR_SCOPE, accountType, accountId, query.network.orEmpty(), query.symbol.orEmpty(), order)
            .joinToString("|")
        // 다른 칸이 틀렸으면 커서는 형식만 본다(맞는 커서를 틀렸다고 하지 않게)
        val after = query.cursor?.let { decodeCursor(it, scope.takeIf { problems.isEmpty() }) }
        if (query.cursor != null && after == null) problems += FieldProblem(CURSOR, CURSOR_RULE)
        if (problems.isNotEmpty() || limit == null) return AddressPageResult.Invalid(problems)
        if (!ACCOUNT_ID_FORMAT.matches(accountId) || !store.accountExists(accountId, accountType)) {
            return AddressPageResult.AccountNotFound
        }

        // 매핑은 자산 목록 크기를 넘지 않아 한 번에 읽고 여기서 자른다
        val ascending = mapped(accountId, listedAssets())
            .filter {
                (query.network == null || it.network == query.network) &&
                    (query.symbol == null || it.symbol == query.symbol)
            }
        val sorted = if (order == DESC) ascending.asReversed() else ascending
        val sign = if (order == DESC) -1 else 1
        val rest = if (after == null) sorted else sorted.filter { sign * KEY_ORDER.compare(it.key(), after) > 0 }
        val page = rest.take(limit)
        val next = if (rest.size > limit) encodeCursor(scope, page.last().key()) else null
        return AddressPageResult.Found(page, next)
    }

    private fun unlike(value: String?, rule: Regex) = value != null && !rule.matches(value)

    private fun AccountAddress.key() = AssetKey(network, symbol)

    private fun encodeCursor(scope: String, last: AssetKey): String = Base64.getUrlEncoder().withoutPadding()
        .encodeToString(listOf(CURSOR_VERSION, scope, last.network, last.symbol).joinToString("\n").toByteArray())

    /** 같은 경로·계정·조건·방향([scope] — null이면 보지 않음)에서 낸 커서면 마지막 줄의 조합, 아니면 null. */
    private fun decodeCursor(cursor: String, scope: String?): AssetKey? {
        val text = try {
            String(Base64.getUrlDecoder().decode(cursor))
        } catch (_: IllegalArgumentException) {
            return null
        }
        val lines = text.split("\n")
        val ok = lines.size == 4 && lines[0] == CURSOR_VERSION && (scope == null || lines[1] == scope) &&
            NETWORK.matches(lines[2]) && SYMBOL.matches(lines[3])
        return if (ok) AssetKey(lines[2], lines[3]) else null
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
        const val NETWORK_FIELD = "network"
        const val SYMBOL_FIELD = "symbol"
        const val LIMIT = "limit"
        const val ORDER = "order"
        const val ASC = "asc"
        const val DESC = "desc"

        // openapi PageLimit
        const val DEFAULT_LIMIT = 200
        const val MAX_LIMIT = 500
        const val LIMIT_RULE = "must be an integer from 1 to 500"
        const val ORDER_RULE = "must be asc or desc"

        // 커서 = 형식 번호·묶인 조건(경로는 계정 종류로 가른다)·마지막 조합
        const val CURSOR = "cursor"
        const val CURSOR_VERSION = "1"
        const val CURSOR_SCOPE = "addresses"
        const val CURSOR_RULE = "must be nextCursor of a previous response with the same path, filters and order"
        val KEY_ORDER = compareBy(AssetKey::network, AssetKey::symbol)

        // openapi NetworkId·AssetSymbol
        val NETWORK = Regex("^[A-Z][A-Z0-9_]{1,63}$")
        val SYMBOL = Regex("^[A-Z][A-Z0-9]{1,15}$")
        const val NETWORK_RULE = "must match ^[A-Z][A-Z0-9_]{1,63}$"
        const val SYMBOL_RULE = "must match ^[A-Z][A-Z0-9]{1,15}$"
    }
}
