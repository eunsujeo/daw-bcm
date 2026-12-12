package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.transfer.store.RecheckStore

/**
 * 입금 처리가 본 BCM 주소 사이 이동. 주소는 저장한 정규형(EVM 소문자, Solana 받은 그대로), [symbol]은 자산 기호.
 * [txHash]는 송금 벤더 응답과 같은 모양이라고 본다(바꾸지 않고 글자 그대로 비교 — 입금 단계 해석기 계약 시험에서 확인).
 */
data class InternalArrival(
    val network: String,
    val txHash: String,
    val from: String,
    val to: String,
    val symbol: String,
)

/** 내부 이동 도착 확인 결과 — [NOT_FOUND]면 입금 처리가 입금 쪽 보류 `INTERNAL_RECEIPT`를 남긴다(deposit.md 3.6절). */
enum class ArrivalResult { KNOWN, RECHECK_REQUESTED, NOT_FOUND }

/**
 * 입금 처리(`bcm-relay`)가 송금 쪽에 넘기는 일 둘(transfer.md 7절). 다음 실행 시각만 당기고 판정·입금은 하지 않는다.
 * 선점 중인 송금은 건드리지 않는다.
 */
class TransferRechecks internal constructor(private val store: RecheckStore) {
    /** 송금 재확인 요청 — 그 벤더 송금 id의 열린 송금을 곧 확인하게. 바꿨으면 true(없음·종결·선점 중이면 false). */
    fun recheck(vendorTransferId: String): Boolean = store.pullByVendorId(vendorTransferId) > 0

    /** 내부 이동 도착 확인 — txHash로 이미 아는 내부 이동이면 그대로, 열린 내부 이동이 있으면 재확인 요청, 없으면 없음. */
    fun internalArrival(arrival: InternalArrival): ArrivalResult {
        val seen = store.arrival(arrival.network, arrival.txHash, arrival.from, arrival.to, arrival.symbol)
        return when {
            seen.known -> ArrivalResult.KNOWN
            seen.found > 0 -> ArrivalResult.RECHECK_REQUESTED
            else -> ArrivalResult.NOT_FOUND
        }
    }
}
