package com.whatto.bcm.app.executor

import com.whatto.bcm.transfer.port.FindReply
import com.whatto.bcm.transfer.port.SendTarget
import com.whatto.bcm.transfer.port.StatusReply
import com.whatto.bcm.transfer.port.SubmitReply
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.port.VendorResponse

/** 시험 벤더 — 요청 바이트는 벤더 요청 키·받는 곳·금액, 제출 결과는 [reply]. 상태 확인·찾기는 아직 부르지 않는다. */
class FakeTransfers : TransferPort {
    val submitted = mutableListOf<Pair<SendTarget, ByteArray>>()
    var beforeSubmitRecord: () -> Unit = {}
    var duringSubmit: () -> Unit = {}
    var reply: (SendTarget) -> SubmitReply = { created(it) }

    fun reset() {
        submitted.clear()
        beforeSubmitRecord = {}
        duringSubmit = {}
        reply = { created(it) }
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

    override fun status(target: SendTarget, vendorTransferId: String): StatusReply = error("상태 확인은 아직 부르지 않는다")

    override fun find(target: SendTarget, request: ByteArray): FindReply = error("찾기는 아직 부르지 않는다")

    companion object {
        fun created(target: SendTarget) = SubmitReply.Created(
            VendorResponse(200, """{"id":"vt-${target.requestKey}"}""".toByteArray()),
            "vt-${target.requestKey}",
            "Pending",
        )
    }
}
