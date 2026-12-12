package com.whatto.bcm.app.executor

import com.whatto.bcm.provider.transfer.local.LocalTransferPort
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.Test
import java.time.Duration

class TransferPortForTest {
    @Test
    fun `provider로 어댑터를 고르고, 어댑터가 없는 provider면 뜨지 않는다`() {
        val local = transferPortFor(VendorProperties("local", "http://127.0.0.1:9", Duration.ofSeconds(30)))

        assertThat(local).isInstanceOf(LocalTransferPort::class.java)
        assertThatThrownBy { transferPortFor(VendorProperties("fireblocks", "https://x", Duration.ofSeconds(30))) }
            .hasMessage("벤더 어댑터가 없는 provider: fireblocks")
    }
}
