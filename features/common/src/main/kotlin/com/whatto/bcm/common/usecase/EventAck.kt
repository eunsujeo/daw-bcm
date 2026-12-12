package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration
import java.time.Instant

/** 이벤트 처리 확인(events.md 3절) — `bcm-api`. 벤더를 부르지 않는다. */
class AckEvent internal constructor(private val store: OutboxStore, private val tx: TransactionTemplate) {
    /** 처음 확인이면 지금, 이미 확인됐으면 처음 확인 시각. 이벤트가 없으면 null. */
    fun ack(eventId: String, requestId: String): Instant? = tx.execute {
        store.ack(eventId, requestId)
        store.ackedAt(eventId)
    }
}

/** 확인 없는 이벤트 점검(events.md 4절) — `bcm-relay`. 읽기만 하고 경보만 한다(다시 보내지 않음). */
class OverdueEventCheck internal constructor(private val store: OutboxStore, private val deadline: Duration) {
    fun run() {
        val overdue = store.overdue(deadline) ?: return
        log.warn("alert=EVENT_ACK_OVERDUE count={} oldestEventId={}", overdue.count, overdue.oldestEventId)
    }

    private companion object {
        private val log = LoggerFactory.getLogger(OverdueEventCheck::class.java)
    }
}
