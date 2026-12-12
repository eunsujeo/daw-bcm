package com.whatto.bcm.app.relay

import org.apache.kafka.clients.admin.AdminClient
import org.apache.kafka.clients.admin.NewTopic
import org.testcontainers.kafka.KafkaContainer
import java.nio.file.Files
import java.nio.file.Path

/** 시험 Kafka — compose.yaml의 이미지, 토픽 자동 생성 끔(compose와 같음). 토픽은 운영이 만들듯 시험이 만든다. */
object TestKafka {
    const val TOPIC = "test.bcm.bctx-events.v1"

    val CONTAINER: KafkaContainer by lazy {
        val compose = Files.readString(Path.of(System.getProperty("bcm.repoRoot"), "compose.yaml"))
        val image = Regex("""image:\s*(apache/kafka:\S+)""").find(compose)?.groupValues?.get(1)
            ?: error("compose.yaml에 Kafka 이미지가 없다")
        KafkaContainer(image).withEnv("KAFKA_AUTO_CREATE_TOPICS_ENABLE", "false").also { kafka ->
            kafka.start()
            AdminClient.create(mapOf("bootstrap.servers" to kafka.bootstrapServers)).use {
                it.createTopics(listOf(NewTopic(TOPIC, 1, 1.toShort()))).all().get()
            }
        }
    }
}
