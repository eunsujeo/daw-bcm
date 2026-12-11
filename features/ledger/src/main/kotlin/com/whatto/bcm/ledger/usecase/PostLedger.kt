package com.whatto.bcm.ledger.usecase

import com.whatto.bcm.ledger.store.BalanceKey
import com.whatto.bcm.ledger.store.LedgerStore
import org.slf4j.LoggerFactory
import org.springframework.dao.DuplicateKeyException
import org.springframework.transaction.support.TransactionSynchronization
import org.springframework.transaction.support.TransactionSynchronizationManager
import java.math.BigDecimal

/**
 * 원장 쓰기(ledger.md 1절) — 잔고를 바꾸는 유일한 곳. 확정 기능이 자기 트랜잭션 끝에 한 번 부른다(상태 바꾸기·아웃박스 뒤).
 * 금액 자릿수는 접수·입금 해석에서 이미 검사했다고 본다.
 */
class PostLedger internal constructor(private val store: LedgerStore) {
    /**
     * [lines]를 키마다 합쳐 키 순서로 잔고에 더하고 내역을 넣는다.
     * 같은 (BCTX id, 레그, 사유)가 있으면 경보 후 [LedgerDuplicateException].
     */
    fun post(lines: List<LedgerLine>) {
        check(TransactionSynchronizationManager.isActualTransactionActive()) { "원장 쓰기는 확정 트랜잭션 안에서만" }
        require(lines.isNotEmpty()) { "원장 줄이 없다" }
        lines.forEach(::validate)

        // 같은 키를 한 문장에 두 번 넣지 않는다 — ON CONFLICT DO UPDATE는 같은 행을 두 번 바꾸지 못한다
        val deltas = lines.groupBy { BalanceKey(it.network, it.address, it.symbol) }
            .mapValues { (_, same) -> same.fold(BigDecimal.ZERO) { sum, line -> sum + line.amount } }
            .toSortedMap()
        val negative = deltas
            .map { (key, delta) -> key to store.addBalance(key, delta) }
            .filter { (_, balance) -> balance.signum() < 0 }
        lines.forEach { line ->
            try {
                store.insertLine(line)
            } catch (e: DuplicateKeyException) {
                log.error("alert=LEDGER_DUPLICATE bctxId={} leg={} reason={}", line.bctxId, line.leg, line.reason)
                throw LedgerDuplicateException(line, e)
            }
        }
        if (negative.isNotEmpty()) alertAfterCommit(negative)
    }

    private fun validate(line: LedgerLine) {
        val sign = LedgerReasons.SIGN[line.reason]
        require(sign != null) { "모르는 원장 사유: ${line.reason}" }
        require(line.amount.signum() == sign) { "사유와 부호가 맞지 않다: ${line.reason} ${line.amount}" }
        require(line.leg >= 0) { "레그는 0부터: ${line.leg}" }
    }

    // 음수 잔고는 막지 않는다 — 이미 일어난 체인 확정이라 기록하고, 커밋된 것만 알린다
    private fun alertAfterCommit(negative: List<Pair<BalanceKey, BigDecimal>>) {
        TransactionSynchronizationManager.registerSynchronization(
            object : TransactionSynchronization {
                override fun afterCommit() = negative.forEach { (key, balance) ->
                    log.warn(
                        "alert=LEDGER_NEGATIVE_BALANCE network={} address={} symbol={} balance={}",
                        key.ntwkCd,
                        key.wlltAddr,
                        key.tknSmbl,
                        balance.toPlainString(),
                    )
                }
            },
        )
    }

    private companion object {
        val log = LoggerFactory.getLogger(PostLedger::class.java)
    }
}
