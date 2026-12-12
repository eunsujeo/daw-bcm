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
 * 실행기 여럿이 같은 송금들을 동시에 돌려도 송금마다 벤더 제출 한 번, 한 송금의 벤더 호출은 겹치지 않고, 이벤트는 상태마다
 * 하나, 끝에 잔고 = 내역 합(transfer.md 3·4·5절). 확인 간격을 아주 짧게 해 선점이 계속 겹치게 한다.
 */
@SpringBootTest(
    properties = [
        "bcm.provider=local", "bcm.api-env=http://localhost:18080", "bcm.transfer-run-interval=PT1H",
        "bcm.transfer-status-interval=PT0.001S",
    ],
)
@Import(TestDatabase::class, RecordedBinding::class, MoneySafetyTest.Vendor::class)
class MoneySafetyTest(@Autowired private val process: ProcessTransfers, @Autowired private val vendor: RacingVendor) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        fun racingVendor() = RacingVendor()

        @Bean
        @Primary
        fun racingTransferPort(vendor: RacingVendor): TransferPort = vendor
    }

    @Test
    fun `실행기 여덟이 출금 스물·내부 이동 열을 함께 돌려도 송금마다 한 번 제출, 겹친 호출 없음, 잔고 = 내역 합`() {
        val run = RacingRun()

        run.run(process)

        assertThat(run.open()).isZero()
        assertThat(vendor.submitted).hasSize(run.ids.size).doesNotHaveDuplicates()
        assertThat(vendor.overlaps.get()).isZero()
        assertThat(vendor.finds.get()).isZero()
        assertThat(LedgerTestData.rows("SELECT DISTINCT trf_stcd FROM bcm_trf_m")).containsExactly("FINALIZED")
        assertThat(LedgerTestData.rows("SELECT count(*), count(DISTINCT trf_id) FROM bcm_trf_atmp_m"))
            .containsExactly("${run.ids.size} ${run.ids.size}")
        assertThat(run.eventOrders()).hasSize(run.ids.size).containsOnly("BROADCAST,CONFIRMED,FINALIZED")
        assertThat(run.balances()).isEqualTo(run.lineSums())
            .containsEntry(run.pool.address, "60")
            .containsEntry(run.omnibus.address, "20")
    }
}
