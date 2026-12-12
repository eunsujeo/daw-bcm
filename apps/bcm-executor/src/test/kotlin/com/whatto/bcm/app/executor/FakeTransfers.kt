package com.whatto.bcm.app.executor

import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorResponse
import java.time.Instant

/** 시험 벤더 — 요청 바이트는 벤더 요청 키·받는 곳·금액, 제출 결과는 [reply], 상태 확인 결과는 [status]. 찾기는 아직 부르지 않는다. */
class FakeTransfers : TransferPort {
    val submitted = mutableListOf<Pair<SendTarget, ByteArray>>()
    var beforeSubmitRecord: () -> Unit = {}
    var duringSubmit: () -> Unit = {}
    var reply: (SendTarget) -> SubmitReply = { created(it) }
    val statusAsked = mutableListOf<Pair<SendTarget, String>>()
    var duringStatus: () -> Unit = {}
    var status: (String) -> StatusReply = { pending() }

    fun reset() {
        submitted.clear()
        beforeSubmitRecord = {}
        duringSubmit = {}
        reply = { created(it) }
        statusAsked.clear()
        duringStatus = {}
        status = { pending() }
    }

    override fun request(target: SendTarget): ByteArray {
        beforeSubmitRecord()
        return """{"key":"${target.requestKey}","to":"${target.to}","amount":"${target.amount.toPlainString()}"}"""
            .toByteArray()
    }

    override fun submit(target: SendTarget, request: ByteArray): SubmitReply {
        submitted += target to request
        duringSubmit()
        return reply(target)
    }

    override fun status(target: SendTarget, vendorTransferId: String): StatusReply {
        statusAsked += target to vendorTransferId
        duringStatus()
        return status(vendorTransferId)
    }

    override fun find(target: SendTarget, request: ByteArray): FindReply = error("찾기는 아직 부르지 않는다")

    companion object {
        fun body(status: String) = VendorResponse(200, """{"status":"$status"}""".toByteArray())

        fun pending(status: String = "Pending", hash: String? = null, at: Instant? = null) =
            StatusReply.Pending(body(status), status, hash, at)

        fun created(target: SendTarget) = SubmitReply.Created(
            VendorResponse(200, """{"id":"vt-${target.requestKey}"}""".toByteArray()),
            "vt-${target.requestKey}",
            "Pending",
        )
    }
}
