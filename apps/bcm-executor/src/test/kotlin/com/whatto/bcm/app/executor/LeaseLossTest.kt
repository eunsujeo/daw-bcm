package com.whatto.bcm.app.executor

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.ledger.testing.LedgerTestData
import com.whatto.bcm.transfer.port.TransferPort
import com.whatto.bcm.transfer.usecase.ProcessTransfers
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.context.TestConfiguration
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.context.annotation.Primary

/**
 * 벤더 호출 중 선점이 만료돼 다른 실행기가 같은 송금을 고르는 경우가 섞여도 — 벤더에 새로 만들기는 송금마다 한 번, 이벤트는
 * 상태마다 하나, 잔고 = 내역 합(transfer.md 3·4·6절). 선점을 짧게 하고 벤더 호출 몇에 그보다 길게 늦춘다.
 */
@SpringBootTest(
    properties = [
        "bcm.provider=local", "bcm.api-env=http://localhost:18080", "bcm.transfer-run-interval=PT1H",
        "bcm.transfer-lease=PT0.02S", "bcm.vendor-call-timeout=PT0.01S", "bcm.transfer-status-interval=PT0.001S",
        "bcm.transfer-unknown-backoff=PT0.001S", "bcm.transfer-hold-interval=PT0.001S",
    ],
)
@Import(TestDatabase::class, RecordedBinding::class, LeaseLossTest.Vendor::class)
class LeaseLossTest(@Autowired private val process: ProcessTransfers, @Autowired private val vendor: RacingVendor) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        fun racingVendor() = RacingVendor(slowEvery = 4, slowCallMillis = 60, slowRequestMillis = 500)

        @Bean
        @Primary
        fun racingTransferPort(vendor: RacingVendor): TransferPort = vendor
    }

    @Test
    fun `벤더 호출 중 선점을 잃어도 송금마다 한 번 만들고, 이벤트·원장은 한 번씩`() {
        val run = RacingRun()

        run.run(process)

        assertThat(run.open()).isZero()
        assertThat(vendor.overlaps.get() + vendor.finds.get()).describedAs("선점을 잃은 경우가 있었다").isPositive()
        assertThat(vendor.submitted).hasSize(run.ids.size).doesNotHaveDuplicates()
        assertThat(LedgerTestData.rows("SELECT DISTINCT trf_stcd || ' ' || coalesce(hold_rsn_cd, '-') FROM bcm_trf_m"))
            .containsExactly("FINALIZED -")
        assertThat(LedgerTestData.rows("SELECT count(*), count(DISTINCT trf_id) FROM bcm_trf_atmp_m"))
            .containsExactly("${run.ids.size} ${run.ids.size}")
        assertThat(run.eventOrders()).hasSize(run.ids.size).containsOnly("BROADCAST,CONFIRMED,FINALIZED")
        assertThat(run.balances()).isEqualTo(run.lineSums())
            .containsEntry(run.pool.address, "60")
            .containsEntry(run.omnibus.address, "20")
    }
}
