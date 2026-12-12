package com.whatto.bcm.app.api.web

import com.whatto.bcm.transfer.usecase.HaltChange
import com.whatto.bcm.transfer.usecase.HaltChangeResult
import com.whatto.bcm.transfer.usecase.TransferHalt
import com.whatto.bcm.transfer.usecase.TransferHalts
import jakarta.servlet.http.HttpServletRequest
import org.springframework.http.MediaType
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RestController

/** 송금 비상 정지 — openapi `GET·POST /admin/transfer-halt`(transfer.md 8절). */
@RestController
class HaltController(private val halts: TransferHalts) {
    @GetMapping("/admin/transfer-halt")
    fun get(request: HttpServletRequest): ApiBody<HaltView> =
        ApiBody(HaltView.of(halts.get()), Meta(RequestIdFilter.of(request)))

    @PostMapping("/admin/transfer-halt", consumes = [MediaType.APPLICATION_JSON_VALUE])
    fun change(@RequestBody body: ByteArray?, request: HttpServletRequest): ApiBody<HaltView> =
        when (val result = halts.change(JsonObjectBody.readHaltChange(body))) {
            is HaltChangeResult.Done -> ApiBody(HaltView.of(result.halt), Meta(RequestIdFilter.of(request)))
            is HaltChangeResult.Invalid -> throw ApiException.validationFailed(result.problems)
            HaltChangeResult.VersionChanged -> throw ApiException.haltVersionChanged()
        }
}

/** openapi `TransferHalt`. */
data class HaltView(
    val halted: Boolean,
    val version: Long,
    val lastChange: HaltChangeView?,
    val history: List<HaltChangeView>,
) {
    companion object {
        fun of(halt: TransferHalt) = HaltView(
            halt.halted,
            halt.version,
            halt.lastChange?.let(HaltChangeView::of),
            halt.history.map(HaltChangeView::of),
        )
    }
}

/** openapi `TransferHaltChange`. */
data class HaltChangeView(
    val version: Long,
    val halted: Boolean,
    val operator: String,
    val reason: String,
    val changedAt: String,
) {
    companion object {
        fun of(change: HaltChange) = HaltChangeView(
            change.version,
            change.halted,
            change.operator,
            change.reason,
            ApiTime.format(change.changedAt),
        )
    }
}
