package com.whatto.bcm.app.relay

import com.whatto.bcm.common.port.EventSink
import org.springframework.beans.factory.annotation.Value
import org.springframework.kafka.core.KafkaTemplate
import org.springframework.stereotype.Component
import java.time.Duration
import java.util.concurrent.TimeUnit

/** BCTX 이벤트를 토픽 `<env>.bcm.bctx-events.v1`에 보낸다(키 bcTxId, 값 본문 그대로 — asyncapi.yaml). */
@Component
class KafkaEventSink(
    private val kafka: KafkaTemplate<String, String>,
    @Value("\${bcm.event-env}") env: String,
    @Value("\${bcm.event-send-timeout}") private val timeout: Duration,
) : EventSink {
    val topic = "$env.bcm.bctx-events.v1"

    init {
        require(env.isNotBlank()) { "bcm.event-env가 비었다" }
    }

    override fun send(key: String, value: String) {
        kafka.send(topic, key, value).get(timeout.toMillis(), TimeUnit.MILLISECONDS)
    }
}
