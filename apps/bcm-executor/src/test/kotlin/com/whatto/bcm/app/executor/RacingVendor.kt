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
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

/**
 * 동시 시험용 벤더 — 벤더 호출마다 그 송금에 지금 들어와 있는 호출 수를 센다([overlaps]). 만들기는 [submitted]에 남기고,
 * 상태는 첫 확인 진행 중(해시 없음)·둘째 진행 중(해시 — 전파됨)·셋째부터 확정, 찾기는 만들어진 것이면 찾음·아니면 잠시 불가.
 *
 * [slowEvery]가 0보다 크면 종류마다 그 번째를 늦춘다 — 선점을 잃는 경우를 시간이 아니라 순서로 만든다.
 * - 요청 만들기(고른 뒤·제출 기록 전): 다른 실행기가 같은 송금의 요청을 만들 때까지(상한 [waitMillis]).
 * - 제출: 다른 실행기가 같은 송금을 찾을 때까지(상한 [waitMillis]).
 * - 상태 확인: [slowStatusEvery]번째마다 [slowStatusMillis].
 */
class RacingVendor(
    private val slowEvery: Int = 0,
    private val slowStatusEvery: Int = slowEvery,
    private val slowStatusMillis: Long = 0,
    private val waitMillis: Long = 0,
) : TransferPort {
    override val findResends = true
    val submitted = CopyOnWriteArrayList<String>()
    val overlaps = AtomicInteger()
    val finds = AtomicInteger()
    val requests = AtomicInteger()
    private val calls = ConcurrentHashMap<String, AtomicInteger>()
    private val inFlight = ConcurrentHashMap<String, AtomicInteger>()
    private val asked = ConcurrentHashMap<String, AtomicInteger>()
    private val arrived = ConcurrentHashMap<String, CountDownLatch>()

    /** 송금(벤더 요청 키)마다 상태 확인 수. */
    fun statusCalls(): Map<String, Int> = asked.mapValues { it.value.get() }

    private fun <T> call(kind: String, target: SendTarget, body: () -> T): T {
        val now = inFlight.computeIfAbsent(target.requestKey) { AtomicInteger() }.incrementAndGet()
        if (now > 1) overlaps.incrementAndGet()
        try {
            when {
                kind == "submit" && slow(kind, slowEvery) -> awaitOther("find", target)
                kind == "status" && slow(kind, slowStatusEvery) -> Thread.sleep(slowStatusMillis)
                else -> Thread.sleep(3)
            }
            return body()
        } finally {
            inFlight.getValue(target.requestKey).decrementAndGet()
        }
    }

    override fun request(target: SendTarget): ByteArray {
        requests.incrementAndGet()
        if (slow("request", slowEvery)) awaitOther("request", target) else signal("request", target)
        return FakeTransfers.requestOf(target.requestKey, target.to, "x")
    }

    private fun slow(kind: String, every: Int) =
        every > 0 && calls.computeIfAbsent(kind) { AtomicInteger() }.incrementAndGet() % every == 0

    private fun latch(kind: String, target: SendTarget) =
        arrived.computeIfAbsent("$kind:${target.requestKey}") { CountDownLatch(1) }

    private fun signal(kind: String, target: SendTarget) = latch(kind, target).countDown()

    private fun awaitOther(kind: String, target: SendTarget) {
        latch(kind, target).await(waitMillis, TimeUnit.MILLISECONDS)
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
        signal("find", target)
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
