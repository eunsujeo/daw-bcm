package com.whatto.bcm.common.usecase

import java.security.SecureRandom

/** BCM id — `<접두어>_` + UUIDv7을 Crockford Base32 소문자 26자로(openapi `AccountId` 꼴). 시각 순으로 커진다. */
object Ids {
    private const val ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
    private val random = SecureRandom()

    fun next(prefix: String, nowMillis: Long = System.currentTimeMillis()): String =
        prefix + "_" + encode(uuidV7(nowMillis))

    private fun uuidV7(nowMillis: Long): Pair<Long, Long> {
        val msb = (nowMillis shl 16) or (0x7L shl 12) or (random.nextLong() and 0xFFFL)
        val lsb = (0x2L shl 62) or (random.nextLong() ushr 2)
        return msb to lsb
    }

    // 128비트를 앞에서부터 — 첫 글자는 남는 3비트라 0~7
    private fun encode(uuid: Pair<Long, Long>): String {
        val (msb, lsb) = uuid
        val out = StringBuilder(26)
        for (i in 0 until 26) {
            val shift = 125 - 5 * i
            out.append(ALPHABET[(bits(msb, lsb, shift) and 0x1F).toInt()])
        }
        return out.toString()
    }

    /** 128비트 값을 [shift]만큼 오른쪽으로 민 아래 5비트(shift 음수 없음 — 마지막 글자 shift 0). */
    private fun bits(msb: Long, lsb: Long, shift: Int): Long = when {
        shift >= 64 -> msb ushr (shift - 64)
        shift == 0 -> lsb
        shift > 59 -> (lsb ushr shift) or (msb shl (64 - shift))
        else -> lsb ushr shift
    }
}
