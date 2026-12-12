package com.whatto.bcm.app.relay

import com.whatto.bcm.common.usecase.PublishEvents
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component

/** 이벤트 발행 한 주기(events.md 2절). */
@Component
class EventPublishRunner(private val publish: PublishEvents) {
    @Scheduled(fixedDelayString = "\${bcm.event-publish-interval}")
    fun run() = publish.run()
}
