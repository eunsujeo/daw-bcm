package com.whatto.bcm.app.relay

import com.whatto.bcm.common.usecase.OverdueEventCheck
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component

/** 확인 없는 이벤트 점검 한 주기(events.md 4절). */
@Component
class OverdueEventRunner(private val check: OverdueEventCheck) {
    @Scheduled(fixedDelayString = "\${bcm.event-ack-check-interval}")
    fun run() = check.run()
}
