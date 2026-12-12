package com.whatto.bcm.app.relay

import com.whatto.bcm.common.usecase.EventPublishConfiguration
import com.whatto.bcm.common.usecase.OutboxConfiguration
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Import
import org.springframework.scheduling.annotation.EnableScheduling

@SpringBootApplication
@EnableScheduling
@Import(OutboxConfiguration::class, EventPublishConfiguration::class)
class RelayApplication

fun main(args: Array<String>) {
    runApplication<RelayApplication>(*args)
}
