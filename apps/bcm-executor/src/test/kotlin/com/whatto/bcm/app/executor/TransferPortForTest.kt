package com.whatto.bcm.app.executor

import com.whatto.bcm.provider.transfer.local.LocalTransferPort
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import java.time.Duration

class TransferPortForTest {
    @Test
    fun `연결 환경 대조 전에는 local만 받는다 — dfns는 뜨지 않는다`() {
        val local = transferPortFor(VendorProperties("local", "http://127.0.0.1:9", Duration.ofSeconds(30)))

        assertThat(local).isInstanceOf(LocalTransferPort::class.java)
        assertThatThrownBy { transferPortFor(VendorProperties("dfns", "https://x", Duration.ofSeconds(30))) }
            .hasMessage("연결 환경 대조 전에는 받지 않는 provider: dfns — 받는 값: [local]")
    }

    @Test
    fun `받는 provider라도 어댑터가 없으면 뜨지 않는다`() {
        val p = VendorProperties("fireblocks", "https://x", Duration.ofSeconds(30))

        assertThatThrownBy { transferPortFor(p, setOf("fireblocks")) }
            .hasMessage("벤더 어댑터가 없는 provider: fireblocks")
    }
}
