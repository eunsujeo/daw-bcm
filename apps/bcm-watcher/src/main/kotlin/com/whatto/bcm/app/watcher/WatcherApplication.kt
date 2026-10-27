package com.whatto.bcm.app.watcher

import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication

@SpringBootApplication
class WatcherApplication

fun main(args: Array<String>) {
    runApplication<WatcherApplication>(*args)
}
