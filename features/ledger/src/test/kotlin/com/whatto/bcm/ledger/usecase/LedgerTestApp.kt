package com.whatto.bcm.ledger.usecase

import org.springframework.boot.SpringBootConfiguration
import org.springframework.boot.autoconfigure.EnableAutoConfiguration
import org.springframework.context.annotation.Import

/** 원장 usecase만 띄우는 시험 앱 — 역할은 시험 resources의 application.yaml(bcm_executor). */
@SpringBootConfiguration
@EnableAutoConfiguration
@Import(LedgerConfiguration::class)
class LedgerTestApp
