package com.whatto.bcm.account.usecase

import java.math.BigInteger

/** 재고 주소 형식(account.md 5.5절) — 맞으면 정규형(EVM 소문자), 아니면 null. 모르는 네트워크도 null. */
internal object WalletAddress {
    private val EVM = Regex("^0x[0-9a-fA-F]{40}$")
    private const val BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

    fun normalize(network: String, address: String): String? = when (family(network)) {
        Family.EVM -> address.takeIf(EVM::matches)?.lowercase()
        Family.SOLANA -> address.takeIf { decodedLength(it) == SOLANA_KEY_BYTES }
        null -> null
    }

    /** 두 네트워크의 주소 형식이 같은지 — '이미 있음' 뒤 조회의 주소 비교(account.md 3.3절). 모르는 네트워크면 false. */
    fun sameFormat(a: String, b: String): Boolean = family(a)?.let { it == family(b) } ?: false

    /** 주소 형식을 아는 네트워크인지 — 설정 composition 기동 검사. */
    fun supports(network: String): Boolean = family(network) != null

    private enum class Family { EVM, SOLANA }

    private fun family(network: String): Family? = when {
        network == "ETHEREUM" || network.startsWith("ETHEREUM_") -> Family.EVM
        network == "BASE" || network.startsWith("BASE_") -> Family.EVM
        network == "SOLANA" || network.startsWith("SOLANA_") -> Family.SOLANA
        else -> null
    }

    // base58 풀어 낸 바이트 수(앞의 '1'은 0바이트 하나씩). 모양이 틀리면 -1
    private fun decodedLength(text: String): Int {
        if (text.isEmpty() || text.length > MAX_BASE58_LENGTH) return -1
        var value = BigInteger.ZERO
        for (c in text) {
            val digit = BASE58.indexOf(c)
            if (digit < 0) return -1
            value = value.multiply(BigInteger.valueOf(58)).add(BigInteger.valueOf(digit.toLong()))
        }
        val leadingZeros = text.takeWhile { it == '1' }.length
        val body = if (value.signum() == 0) 0 else (value.bitLength() + 7) / 8
        return leadingZeros + body
    }

    private const val SOLANA_KEY_BYTES = 32
    private const val MAX_BASE58_LENGTH = 44
}
