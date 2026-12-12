package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.TestDatabase
import org.springframework.boot.test.context.TestConfiguration

/** 실행기는 연결 환경을 읽기만 한다 — 기동 대조 전에 시험 DB에 행을 넣어 둔다(설정은 [TestDatabase.SETTINGS]와 같게). */
@TestConfiguration(proxyBeanMethods = false)
class RecordedBinding {
    init {
        TestDatabase.recordBinding()
    }
}
