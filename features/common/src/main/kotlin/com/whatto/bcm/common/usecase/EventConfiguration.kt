package com.whatto.bcm.common.usecase

import com.whatto.bcm.common.event.OutboxStore
import com.whatto.bcm.common.port.EventSink
import org.springframework.beans.factory.annotation.Value
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Configuration
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration

/** 아웃박스 쓰기 — 상태를 바꾸는 앱(`bcm-executor`·`bcm-relay`)이 `@Import`한다. */
@Configuration(proxyBeanMethods = false)
class OutboxConfiguration {
    @Bean
    internal fun outbox(jdbc: JdbcClient): Outbox = Outbox(OutboxStore(jdbc))
}

/** 이벤트 발행·확인 없는 이벤트 점검 — `bcm-relay`만 `@Import`하고 [EventSink]를 준다. */
@Configuration(proxyBeanMethods = false)
class EventPublishConfiguration {
    @Bean
    internal fun publishEvents(
        jdbc: JdbcClient,
        sink: EventSink,
        @Value("\${bcm.event-publish-batch}") batch: Int,
        @Value("\${bcm.event-publish-lease}") lease: Duration,
        @Value("\${bcm.event-send-timeout}") sendTimeout: Duration,
    ): PublishEvents = PublishEvents(OutboxStore(jdbc), sink, batch, lease, sendTimeout)

    @Bean
    internal fun overdueEventCheck(
        jdbc: JdbcClient,
        @Value("\${bcm.event-ack-deadline}") deadline: Duration,
    ): OverdueEventCheck = OverdueEventCheck(OutboxStore(jdbc), deadline)
}

/** 이벤트 처리 확인 — `bcm-api`만 `@Import`한다(처리 확인 칼럼 UPDATE 권한은 그 앱 역할만). */
@Configuration(proxyBeanMethods = false)
class EventAckConfiguration {
    @Bean
    internal fun ackEvent(jdbc: JdbcClient, transactions: PlatformTransactionManager): AckEvent =
        AckEvent(OutboxStore(jdbc), TransactionTemplate(transactions))
}
