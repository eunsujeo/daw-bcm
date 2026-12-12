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
 * 상태는 두 번째 확인부터 확정, 찾기는 만들어진 것이면 찾음·아니면 잠시 불가. 요청 만들기·벤더 호출 [slowEvery]번째마다 늦춘다
 * (요청 만들기는 [slowRequestMillis], 벤더 호출은 [slowCallMillis]).
 */
class RacingVendor(
    private val slowEvery: Int = 0,
    private val slowCallMillis: Long = 0,
    private val slowRequestMillis: Long = 0,
) : TransferPort {
    val submitted = CopyOnWriteArrayList<String>()
    val overlaps = AtomicInteger()
    val finds = AtomicInteger()
    private val calls = AtomicInteger()
    private val inFlight = ConcurrentHashMap<String, AtomicInteger>()
    private val asked = ConcurrentHashMap<String, AtomicInteger>()

    private fun <T> call(target: SendTarget, body: () -> T): T {
        val now = inFlight.computeIfAbsent(target.requestKey) { AtomicInteger() }.incrementAndGet()
        if (now > 1) overlaps.incrementAndGet()
        try {
            pause(3, slowCallMillis)
            return body()
        } finally {
            inFlight.getValue(target.requestKey).decrementAndGet()
        }
    }

    // 요청 만들기(제출 기록 전)도 늦춰 — 고른 뒤·제출 기록 전에 선점을 잃는 경우가 생기게
    override fun request(target: SendTarget): ByteArray {
        pause(0, slowRequestMillis)
        return FakeTransfers.requestOf(target.requestKey, target.to, "x")
    }

    private fun pause(usual: Long, slowMillis: Long) {
        val slow = slowEvery > 0 && calls.incrementAndGet() % slowEvery == 0
        if (slow || usual > 0) Thread.sleep(if (slow) slowMillis else usual)
    }

    override fun submit(target: SendTarget, request: ByteArray): SubmitReply = call(target) {
        submitted += target.requestKey
        FakeTransfers.created(target)
    }

    override fun status(target: SendTarget, vendorTransferId: String): StatusReply = call(target) {
        val body = VendorResponse(200, """{"id":"$vendorTransferId"}""".toByteArray())
        if (asked.computeIfAbsent(target.requestKey) { AtomicInteger() }.incrementAndGet() < 2) {
            StatusReply.Pending(body, "Pending", null, null)
        } else {
            StatusReply.Finalized(body, "Confirmed", "0xhash-${target.requestKey}", AT)
        }
    }

    override fun find(target: SendTarget, request: ByteArray): FindReply = call(target) {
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
