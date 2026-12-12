package com.whatto.bcm.common.port

/** 이벤트를 밖(Kafka)으로 보내는 곳 — `bcm-relay`가 구현한다. 확인을 받으면 돌아오고, 실패·시간 초과면 던진다. */
interface EventSink {
    fun send(key: String, value: String)
}
