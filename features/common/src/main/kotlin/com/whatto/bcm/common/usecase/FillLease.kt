package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.lease.FillLeaseStore
import java.time.Duration
import java.util.UUID

/**
 * 재고 채우기 lease(account.md 3.1·5.10절) — 배포 하나에 하나, `bcm-scheduler`만 쓴다.
 * [ticks]는 단조 시계(나노초) — 시험에서 바꾼다.
 */
class FillLease internal constructor(
    private val store: FillLeaseStore,
    private val ticks: () -> Long = System::nanoTime,
) {
    /** 잡았으면 이번 실행의 [Held], 다른 실행자가 쥐고 있으면 null. */
    fun tryAcquire(): Held? {
        // 잡기 문장을 보내기 전 시각에서 잰다 — DB 만료 시각보다 늘 앞이다
        val started = ticks()
        val token = UUID.randomUUID().toString()
        return if (store.acquire(token)) Held(token, started) else null
    }

    inner class Held internal constructor(val token: String, private val started: Long) {
        /** 만료 1분 전(잡은 뒤 4분)까지만 새 벤더 호출을 시작한다. [after]만큼 기다린 뒤에도 그 안인지 본다. */
        fun canStartVendorCall(after: Duration = Duration.ZERO): Boolean =
            ticks() + after.toNanos() - started < VENDOR_CALL_WINDOW.toNanos()

        /** 아직 내 lease면 행을 잠그고 true — 기록·반영 트랜잭션의 첫 문장. false면 그 트랜잭션을 되돌린다. */
        fun lockIfMine(): Boolean = store.lockMine(token)

        /** 일반 해제. takeover됐으면 아무것도 바꾸지 않고 false. */
        fun release(): Boolean = store.release(token)

        /** 한도 초과(429) — 놓지 않고 [retryWait] 뒤까지 아무도 잡지 못하게. */
        fun holdForRetryAfter(retryAfterSeconds: Long?): Boolean =
            store.holdFor(token, retryWait(retryAfterSeconds).seconds)
    }

    companion object {
        private val VENDOR_CALL_WINDOW: Duration = Duration.ofMinutes(4)

        // 벤더 문서의 한도 창(account.md 3.2절)
        private const val DEFAULT_RETRY_AFTER_SECONDS = 60L

        // 벤더가 준 값이 아주 커도 채우기가 오래 멈추지 않게(account.md 3.2절)
        private const val MAX_RETRY_AFTER_SECONDS = 3600L

        /** 한도 초과 대기 — `Retry-After` 초, 모르면 60초, 1시간을 넘으면 1시간(account.md 3.2절). */
        fun retryWait(retryAfterSeconds: Long?): Duration = Duration.ofSeconds(
            (retryAfterSeconds ?: DEFAULT_RETRY_AFTER_SECONDS).coerceIn(0, MAX_RETRY_AFTER_SECONDS),
        )
    }
}
