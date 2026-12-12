package com.whatto.bcm.transfer.usecase

import com.whatto.bcm.common.usecase.FieldProblem
import com.whatto.bcm.transfer.store.HaltStore
import com.whatto.bcm.transfer.store.StoredHalt
import org.springframework.transaction.support.TransactionTemplate
import java.time.Instant

/** 정지 상태(openapi `TransferHalt`). [lastChange]는 처음 상태(버전 1)면 null. */
data class TransferHalt(
    val halted: Boolean,
    val version: Long,
    val lastChange: HaltChange?,
    val history: List<HaltChange>,
)

data class HaltChange(
    val version: Long,
    val halted: Boolean,
    val operator: String,
    val reason: String,
    val changedAt: Instant,
)

/** 정지 바꾸기 요청(openapi `ChangeTransferHaltRequest`). */
data class HaltChangeRequest(val halted: Boolean, val operator: String, val reason: String, val version: Long)

sealed interface HaltChangeResult {
    /** 바꿨거나 이미 그 값 — 지금 상태. */
    data class Done(val halt: TransferHalt) : HaltChangeResult

    data class Invalid(val problems: List<FieldProblem>) : HaltChangeResult

    data object VersionChanged : HaltChangeResult
}

/** 송금 비상 정지 읽기·켜기·끄기(transfer.md 8절). */
class TransferHalts internal constructor(private val store: HaltStore, private val tx: TransactionTemplate) {
    fun get(): TransferHalt = view(store.read(HISTORY))

    fun change(request: HaltChangeRequest): HaltChangeResult {
        val problems = problems(request)
        if (problems.isNotEmpty()) return HaltChangeResult.Invalid(problems)
        return checkNotNull(
            tx.execute {
                val changed = store.change(request.halted, request.version)
                if (changed != null) store.record(changed, request.halted, request.operator, request.reason)
                val now = store.read(HISTORY)
                // 0행이면 다시 읽어 — 버전이 다르면 409, 같으면 이미 그 값
                if (changed == null && now.version != request.version) {
                    HaltChangeResult.VersionChanged
                } else {
                    HaltChangeResult.Done(view(now))
                }
            },
        )
    }

    private fun problems(request: HaltChangeRequest) = listOfNotNull(
        FieldProblem("operator", "must be 1 to 64 characters without ASCII whitespace")
            .takeUnless { TransferRules.tid(request.operator) == null },
        FieldProblem("reason", "must be 1 to 500 characters")
            .takeUnless { request.reason.codePointCount(0, request.reason.length) in 1..MAX_REASON },
        FieldProblem("version", "must be at least 1").takeUnless { request.version >= 1 },
    )

    private fun view(stored: StoredHalt): TransferHalt {
        val history = stored.history.map { HaltChange(it.version, it.halted, it.operator, it.reason, it.changedAt) }
        return TransferHalt(stored.halted, stored.version, history.firstOrNull(), history)
    }

    private companion object {
        const val HISTORY = 20
        const val MAX_REASON = 500
    }
}
