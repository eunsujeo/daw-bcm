package com.whatto.bcm.app.relay

import org.apache.kafka.clients.producer.ProducerConfig
import org.apache.kafka.common.serialization.StringSerializer
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import org.springframework.kafka.core.DefaultKafkaProducerFactory
import org.springframework.kafka.core.KafkaTemplate
import java.time.Duration

/** 보내기 하나는 보내기 시간 한도 안에 끝난다(events.md 2절) — 프로듀서가 기다리는 시간 합을 기동 때 본다. */
class KafkaEventSinkTest {
    @Test
    fun `프로듀서가 기다리는 시간 합이 보내기 한도보다 길면 만들 수 없다 — Kafka 기본값(60초 + 120초)도`() {
        assertThatThrownBy { KafkaEventSink(template(emptyMap()), "test", Duration.ofSeconds(10)) }
            .isInstanceOf(IllegalArgumentException::class.java)
        assertThatThrownBy { KafkaEventSink(template(waits(3000, 8000)), "test", Duration.ofSeconds(10)) }
            .isInstanceOf(IllegalArgumentException::class.java)
        assertThatThrownBy { KafkaEventSink(template(waits(3000, 7000)), " ", Duration.ofSeconds(10)) }
            .isInstanceOf(IllegalArgumentException::class.java)
        assertThat(KafkaEventSink(template(waits(3000, 7000)), "test", Duration.ofSeconds(10)).topic)
            .isEqualTo("test.bcm.bctx-events.v1")
    }

    @Test
    fun `토픽이 없으면 보내기 한도 안에 실패로 끝난다`() {
        val sink = KafkaEventSink(template(waits(2000, 3000)), "missing", Duration.ofSeconds(5))

        val started = System.nanoTime()
        assertThatThrownBy { sink.send("trf_x", "{}") }.isNotNull()

        assertThat(Duration.ofNanos(System.nanoTime() - started)).isLessThan(Duration.ofSeconds(5))
    }

    private fun waits(maxBlock: Int, delivery: Int) = mapOf(
        ProducerConfig.MAX_BLOCK_MS_CONFIG to maxBlock,
        ProducerConfig.DELIVERY_TIMEOUT_MS_CONFIG to delivery,
        ProducerConfig.REQUEST_TIMEOUT_MS_CONFIG to minOf(delivery - 100, 30_000),
    )

    private fun template(extra: Map<String, Any>) = KafkaTemplate(
        DefaultKafkaProducerFactory<String, String>(
            mapOf<String, Any>(
                ProducerConfig.BOOTSTRAP_SERVERS_CONFIG to TestKafka.CONTAINER.bootstrapServers,
                ProducerConfig.KEY_SERIALIZER_CLASS_CONFIG to StringSerializer::class.java,
                ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG to StringSerializer::class.java,
            ) + extra,
        ),
    )
}
