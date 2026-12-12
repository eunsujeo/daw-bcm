package com.whatto.bcm.app.executor

import com.whatto.bcm.transfer.usecase.ProcessTransfers
import com.whatto.bcm.transfer.usecase.TransferProcessException
import org.slf4j.LoggerFactory
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component

/** 송금 처리 한 주기 — 고를 것이 없을 때까지 하나씩(transfer.md 3절). */
@Component
class TransferRunner(private val process: ProcessTransfers) {
    private val log = LoggerFactory.getLogger(javaClass)

    @Scheduled(fixedDelayString = "\${bcm.transfer-run-interval}", initialDelayString = "\${bcm.transfer-run-interval}")
    fun run() {
        try {
            while (process.runOnce()) Unit
        } catch (e: TransferProcessException) {
            // 그 송금은 선점 만료 뒤 다시 고른다
            log.error("alert=TRANSFER_PROCESS_ERROR bcTxId={}", e.bcTxId, e.cause)
        } catch (e: Exception) {
            log.error("alert=TRANSFER_PROCESS_ERROR", e)
        }
    }
}
