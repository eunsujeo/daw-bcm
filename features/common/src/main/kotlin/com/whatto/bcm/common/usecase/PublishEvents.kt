package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import com.whatto.bcm.common.port.EventSink
import org.slf4j.LoggerFactory
import java.time.Duration
import java.util.UUID

/**
 * 이벤트 발행 한 주기(events.md 2절) — `bcm-relay`만 쓴다(발행 작업 행·보낸 시각 UPDATE 권한은 그 앱 역할만).
 * BCTX마다 안 보낸 가장 앞 순번 하나씩 보낸다. 보낸 시각을 남기기 전에 멈추면 다음 주기에 같은 행을 다시 보낸다(받는 쪽은 eventId로 거름).
 * [ticks]는 단조 시계(나노초) — 시험에서 바꾼다.
 */
class PublishEvents internal constructor(
    private val store: OutboxStore,
    private val sink: EventSink,
    private val batch: Int,
    private val lease: Duration,
    private val sendTimeout: Duration,
    private val ticks: () -> Long = System::nanoTime,
) {
    init {
        require(batch > 0) { "한 번에 고르는 수는 1 이상" }
        // 보내는 중에 lease가 끝나면 다른 실행자가 같은 행을 함께 보낸다
        require(sendTimeout < lease) { "보내기 시간 한도($sendTimeout)는 발행 lease($lease)보다 짧아야 한다" }
    }

    fun run() {
        // 잡기 문장을 보내기 전 시각에서 잰다 — DB 만료 시각보다 늘 앞이다
        val started = ticks()
        val token = UUID.randomUUID().toString()
        if (!store.acquire(token, lease.toMillis())) return
        try {
            for (event in store.unsent(batch)) {
                if (ticks() - started + sendTimeout.toNanos() >= lease.toNanos()) break
                try {
                    sink.send(event.bctxId, event.body)
                } catch (e: Exception) {
                    // Kafka가 받지 못하면 이번 주기는 끝 — 다음 주기에 그 행부터 다시
                    log.warn("alert=EVENT_PUBLISH_FAILED eventId={} bctxId={}", event.eventId, event.bctxId, e)
                    break
                }
                if (!store.markPublished(event.eventId, token)) break
            }
        } finally {
            store.release(token)
        }
    }

    private companion object {
        private val log = LoggerFactory.getLogger(PublishEvents::class.java)
    }
}
