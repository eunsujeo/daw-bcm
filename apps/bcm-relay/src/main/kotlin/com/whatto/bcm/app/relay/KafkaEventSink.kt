package com.whatto.bcm.app.relay

import com.whatto.bcm.common.port.EventSink
import org.apache.kafka.clients.producer.ProducerConfig
import org.springframework.beans.factory.annotation.Value
import org.springframework.kafka.core.KafkaTemplate
import org.springframework.stereotype.Component
import java.time.Duration
import java.util.concurrent.TimeUnit

/**
 * BCTX 이벤트를 토픽 `<env>.bcm.bctx-events.v1`에 보낸다(키 bcTxId, 값은 저장한 JSONB 본문을 글로 바꾼 것 — asyncapi.yaml).
 * 보내기 하나는 [timeout] 안에 성공·실패로 끝난다 — 프로듀서가 기다리는 시간(`max.block.ms` + `delivery.timeout.ms`)이
 * 그 안이어야 실패로 끝난 레코드가 버퍼에 남아 다른 relay가 다시 보낸 뒤에 뒤늦게 나가지 않는다(기동 때 검사).
 */
@Component
class KafkaEventSink(
    private val kafka: KafkaTemplate<String, String>,
    @Value("\${bcm.event-env}") env: String,
    @Value("\${bcm.event-send-timeout}") private val timeout: Duration,
) : EventSink {
    val topic = "$env.bcm.bctx-events.v1"

    init {
        require(env.isNotBlank()) { "bcm.event-env가 비었다" }
        val producer = kafka.producerFactory.configurationProperties
        val waits = millis(producer, ProducerConfig.MAX_BLOCK_MS_CONFIG, DEFAULT_MAX_BLOCK_MS) +
            millis(producer, ProducerConfig.DELIVERY_TIMEOUT_MS_CONFIG, DEFAULT_DELIVERY_TIMEOUT_MS)
        require(waits <= timeout.toMillis()) {
            "프로듀서 max.block.ms + delivery.timeout.ms(${waits}ms)가 bcm.event-send-timeout($timeout)보다 길다"
        }
    }

    override fun send(key: String, value: String) {
        kafka.send(topic, key, value).get(timeout.toMillis(), TimeUnit.MILLISECONDS)
    }

    private fun millis(config: Map<String, Any>, key: String, default: Long): Long =
        config[key]?.toString()?.toLong() ?: default

    private companion object {
        // Kafka 프로듀서 기본값(설정하지 않으면)
        const val DEFAULT_MAX_BLOCK_MS = 60_000L
        const val DEFAULT_DELIVERY_TIMEOUT_MS = 120_000L
    }
}
