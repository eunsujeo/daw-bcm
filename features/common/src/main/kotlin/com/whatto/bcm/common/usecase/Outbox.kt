package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import org.springframework.transaction.support.TransactionSynchronizationManager
import tools.jackson.databind.json.JsonMapper

/**
 * 아웃박스에 쓰기(events.md 1절) — 상태를 바꾸는 트랜잭션 안에서 부른다(송금 `bcm-executor`·입금 `bcm-relay`).
 * 순번은 그 BCTX의 마지막 순번 다음이다. 부르는 쪽이 그 BCTX 행을 잠근 채라 겹치지 않고, 겹치면 UNIQUE 오류로 되돌린다.
 */
class Outbox internal constructor(private val store: OutboxStore) {
    private val json = JsonMapper.builder().build()

    /** [bodies]를 이 순서로 넣는다. 본문에 `eventId`를 넣고(JSONB라 칸 순서는 남지 않음) 넣은 이벤트 id들을 돌려준다. */
    fun append(bctxId: String, bodies: List<Map<String, Any?>>): List<String> {
        check(TransactionSynchronizationManager.isActualTransactionActive()) { "아웃박스 쓰기는 상태를 바꾸는 트랜잭션 안에서만" }
        require(bodies.isNotEmpty()) { "이벤트가 없다" }
        val last = store.lastSeq(bctxId)
        return bodies.mapIndexed { i, body ->
            require("eventId" !in body) { "eventId는 아웃박스가 붙인다" }
            val id = Ids.next("evt")
            store.insert(id, bctxId, last + i + 1, json.writeValueAsString(mapOf("eventId" to id) + body))
            id
        }
    }
}
