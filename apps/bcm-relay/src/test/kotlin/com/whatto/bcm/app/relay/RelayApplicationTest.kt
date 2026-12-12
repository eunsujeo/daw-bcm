package com.whatto.bcm.app.relay

import com.whatto.bcm.common.testing.RoleSql
import com.whatto.bcm.common.testing.RoleSql.asRole
import com.whatto.bcm.common.testing.RoleSql.text
import com.whatto.bcm.common.testing.TestDatabase
import org.apache.kafka.clients.admin.AdminClient
import org.apache.kafka.clients.admin.NewTopic
import org.apache.kafka.clients.consumer.ConsumerConfig
import org.apache.kafka.clients.consumer.KafkaConsumer
import org.apache.kafka.common.serialization.StringDeserializer
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.context.annotation.Import
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import org.testcontainers.kafka.KafkaContainer
import java.nio.file.Files
import java.nio.file.Path
import java.time.Duration

/** bcm-relay가 relay 역할로 뜨고, 아웃박스 행을 토픽 `<env>.bcm.bctx-events.v1`에 BCTX 순번대로 보낸다(events.md 2절). */
@SpringBootTest
@Import(TestDatabase::class)
class RelayApplicationTest(@Autowired private val jdbc: JdbcClient) {
    @Test
    fun `relay 역할로 붙는다`() {
        assertThat(jdbc.sql("SELECT current_user").query(String::class.java).single()).isEqualTo("bcm_relay")
    }

    @Test
    fun `아웃박스 행을 키 bcTxId·값 본문 그대로 보내고 보낸 시각을 남긴다 — 같은 BCTX는 순번대로`() {
        RoleSql.owner("TRUNCATE bcm_evnt_otbx_l")
        // 한 문장으로 넣는다 — 발행 주기가 사이에 끼어 뒤 순번만 먼저 보이지 않게
        val rows = listOf("evt_k3" to 2, "evt_k1" to 1, "evt_k2" to 3).joinToString(", ") { (id, seq) ->
            "('$id', 'trf_k', $seq, '{\"eventId\": \"$id\", \"status\": \"S$seq\"}', now())"
        }
        RoleSql.owner(
            "INSERT INTO bcm_evnt_otbx_l (evnt_id, bctx_id, evnt_seq, evnt_body, frst_reg_dttm) VALUES $rows",
        )

        val received = consume(3)

        assertThat(received).containsExactly(
            """trf_k {"status": "S1", "eventId": "evt_k1"}""",
            """trf_k {"status": "S2", "eventId": "evt_k3"}""",
            """trf_k {"status": "S3", "eventId": "evt_k2"}""",
        )
        val published = {
            asRole("bcm") { it.text("SELECT count(*) FROM bcm_evnt_otbx_l WHERE pbls_dttm IS NOT NULL") }
        }
        val deadline = System.nanoTime() + Duration.ofSeconds(10).toNanos()
        while (published() != "3" && System.nanoTime() < deadline) Thread.sleep(100)
        assertThat(published()).isEqualTo("3")
    }

    private fun consume(count: Int): List<String> = KafkaConsumer<String, String>(
        mapOf(
            ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG to KAFKA.bootstrapServers,
            ConsumerConfig.GROUP_ID_CONFIG to "relay-test",
            ConsumerConfig.AUTO_OFFSET_RESET_CONFIG to "earliest",
            ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG to StringDeserializer::class.java,
            ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG to StringDeserializer::class.java,
        ),
    ).use { consumer ->
        consumer.subscribe(listOf(TOPIC))
        val out = mutableListOf<String>()
        val deadline = System.nanoTime() + Duration.ofSeconds(30).toNanos()
        while (out.size < count && System.nanoTime() < deadline) {
            consumer.poll(Duration.ofMillis(200)).forEach { out += "${it.key()} ${it.value()}" }
        }
        out
    }

    companion object {
        private const val TOPIC = "test.bcm.bctx-events.v1"

        // compose.yaml의 Kafka 이미지 — 토픽은 운영이 만들듯 시험이 먼저 만든다(BCM은 만들지 않음)
        private val KAFKA: KafkaContainer by lazy {
            val compose = Files.readString(Path.of(System.getProperty("bcm.repoRoot"), "compose.yaml"))
            val image = Regex("""image:\s*(apache/kafka:\S+)""").find(compose)?.groupValues?.get(1)
                ?: error("compose.yaml에 Kafka 이미지가 없다")
            KafkaContainer(image).also { kafka ->
                kafka.start()
                AdminClient.create(mapOf("bootstrap.servers" to kafka.bootstrapServers)).use {
                    it.createTopics(listOf(NewTopic(TOPIC, 1, 1.toShort()))).all().get()
                }
            }
        }

        @JvmStatic
        @DynamicPropertySource
        fun kafka(registry: DynamicPropertyRegistry) {
            registry.add("spring.kafka.bootstrap-servers") { KAFKA.bootstrapServers }
            registry.add("bcm.event-env") { "test" }
            registry.add("bcm.event-publish-interval") { "PT0.2S" }
        }
    }
}
