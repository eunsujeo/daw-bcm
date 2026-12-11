package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.lease.FillLeaseStore
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import java.time.Duration

class FillLeaseTest {
    /** 한 행의 lease를 흉내 낸다 — 만료는 보지 않는다(DB 쪽은 bcm-scheduler 시험). */
    private class OneLease : FillLeaseStore {
        var token: String? = null
        var heldSeconds: Long? = null

        override fun acquire(token: String) = (this.token == null).also { if (it) this.token = token }

        override fun lockMine(token: String) = this.token == token

        override fun release(token: String) = (this.token == token).also { if (it) this.token = null }

        override fun holdFor(token: String, seconds: Long) = (this.token == token).also {
            if (it) heldSeconds = seconds
        }
    }

    private var now = 0L
    private val store = OneLease()
    private val lease = FillLease(store) { now }

    @Test
    fun `잡은 뒤 4분(만료 1분 전)부터는 새 벤더 호출을 시작하지 않는다`() {
        val held = lease.tryAcquire()!!

        now = Duration.ofMinutes(4).toNanos() - 1
        val justBefore = held.canStartVendorCall()
        now = Duration.ofMinutes(4).toNanos()
        val atBoundary = held.canStartVendorCall()

        assertThat(justBefore).isTrue()
        assertThat(atBoundary).isFalse()
    }

    @Test
    fun `기다린 뒤에 보낼 호출은 기다린 만큼 앞당겨 본다`() {
        val held = lease.tryAcquire()!!

        now = Duration.ofMinutes(3).toNanos()
        val shortWait = held.canStartVendorCall(Duration.ofSeconds(59))
        val longWait = held.canStartVendorCall(Duration.ofSeconds(60))

        assertThat(shortWait).isTrue()
        assertThat(longWait).isFalse()
    }

    @Test
    fun `한도 초과 대기는 Retry-After를 모르면 60초`() {
        val held = lease.tryAcquire()!!

        held.holdForRetryAfter(null)
        val unknown = store.heldSeconds
        held.holdForRetryAfter(17)

        assertThat(unknown).isEqualTo(60)
        assertThat(store.heldSeconds).isEqualTo(17)
    }

    @Test
    fun `Retry-After가 1시간을 넘으면 1시간만 기다린다`() {
        val held = lease.tryAcquire()!!

        val waits = listOf(3600L, 3601L, Long.MAX_VALUE).map { FillLease.retryWait(it).seconds }
        held.holdForRetryAfter(Long.MAX_VALUE)

        assertThat(waits).containsExactly(3600, 3600, 3600)
        assertThat(store.heldSeconds).isEqualTo(3600)
    }
}
