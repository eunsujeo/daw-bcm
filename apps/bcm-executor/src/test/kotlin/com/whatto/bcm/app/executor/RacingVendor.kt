package com.whatto.bcm.app.executor

import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorResponse
import java.time.Instant
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.atomic.AtomicInteger

/**
 * 동시 시험용 벤더 — 벤더 호출마다 그 송금에 지금 들어와 있는 호출 수를 센다([overlaps]). 만들기는 [submitted]에 남기고,
 * 상태는 첫 확인 진행 중(해시 없음)·둘째 진행 중(해시 — 전파됨)·셋째부터 확정, 찾기는 만들어진 것이면 찾음·아니면 잠시 불가. 요청 만들기·벤더 호출은 종류마다 [slowEvery]번째를 늦춘다
 * (요청 만들기는 [slowRequestMillis], 벤더 호출은 [slowCallMillis]).
 */
class RacingVendor(
    private val slowEvery: Int = 0,
    private val slowStatusEvery: Int = slowEvery,
    private val slowCallMillis: Long = 0,
    private val slowRequestMillis: Long = 0,
) : TransferPort {
    val submitted = CopyOnWriteArrayList<String>()
    val overlaps = AtomicInteger()
    val finds = AtomicInteger()
    val slowRequests = AtomicInteger()
    private val calls = ConcurrentHashMap<String, AtomicInteger>()
    private val inFlight = ConcurrentHashMap<String, AtomicInteger>()
    private val asked = ConcurrentHashMap<String, AtomicInteger>()

    /** 송금(벤더 요청 키)마다 상태 확인 수. */
    fun statusCalls(): Map<String, Int> = asked.mapValues { it.value.get() }

    private fun <T> call(kind: String, target: SendTarget, body: () -> T): T {
        val now = inFlight.computeIfAbsent(target.requestKey) { AtomicInteger() }.incrementAndGet()
        if (now > 1) overlaps.incrementAndGet()
        try {
            pause(kind, 3, slowCallMillis)
            return body()
        } finally {
            inFlight.getValue(target.requestKey).decrementAndGet()
        }
    }

    // 요청 만들기(제출 기록 전)도 늦춰 — 고른 뒤·제출 기록 전에 선점을 잃는 경우가 생기게
    override fun request(target: SendTarget): ByteArray {
        if (pause("request", 0, slowRequestMillis)) slowRequests.incrementAndGet()
        return FakeTransfers.requestOf(target.requestKey, target.to, "x")
    }

    /** 종류(요청 만들기·제출·상태·찾기)마다 [slowEvery]번째(상태는 [slowStatusEvery]번째)를 늦춘다 — 제출도 늘 몇 번은 늦게. */
    private fun pause(kind: String, usual: Long, slowMillis: Long): Boolean {
        val every = if (kind == "status") slowStatusEvery else slowEvery
        val slow = every > 0 && calls.computeIfAbsent(kind) { AtomicInteger() }.incrementAndGet() % every == 0
        if (slow || usual > 0) Thread.sleep(if (slow) slowMillis else usual)
        return slow
    }

    override fun submit(target: SendTarget, request: ByteArray): SubmitReply = call("submit", target) {
        submitted += target.requestKey
        FakeTransfers.created(target)
    }

    override fun status(target: SendTarget, vendorTransferId: String): StatusReply = call("status", target) {
        val body = VendorResponse(200, """{"id":"$vendorTransferId"}""".toByteArray())
        val hash = "0xhash-${target.requestKey}"
        when (asked.computeIfAbsent(target.requestKey) { AtomicInteger() }.incrementAndGet()) {
            1 -> StatusReply.Pending(body, "Pending", null, null)
            2 -> StatusReply.Pending(body, "Broadcasted", hash, AT)
            else -> StatusReply.Finalized(body, "Confirmed", hash, AT)
        }
    }

    override fun find(target: SendTarget, request: ByteArray): FindReply = call("find", target) {
        finds.incrementAndGet()
        val id = "vt-${target.requestKey}"
        if (target.requestKey in submitted) {
            FindReply.Found(VendorResponse(200, """{"id":"$id"}""".toByteArray()), id, "Pending")
        } else {
            FindReply.Retry(null, null)
        }
    }

    private companion object {
        val AT: Instant = Instant.parse("2026-12-12T01:00:00Z")
    }
}
