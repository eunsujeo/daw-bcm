package com.whatto.bcm.common.usecase

import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test

class IdsTest {
    @Test
    fun `openapi AccountId 꼴이고 겹치지 않는다`() {
        val ids = List(10_000) { Ids.next("acc") }

        assertThat(ids).allMatch { Regex("^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$").matches(it) }
        assertThat(ids.toSet()).hasSize(ids.size)
    }

    @Test
    fun `시각이 늦으면 문자열 순서도 뒤다`() {
        val earlier = Ids.next("acc", nowMillis = 1_765_400_000_000)
        val later = Ids.next("acc", nowMillis = 1_765_400_000_001)

        assertThat(earlier).isLessThan(later)
        // 앞 10글자(3 + 9×5 = 48비트)가 시각 — 같은 시각이면 같다
        assertThat(Ids.next("acc", nowMillis = 1_765_400_000_000).take(14)).isEqualTo(earlier.take(14))
    }
}
