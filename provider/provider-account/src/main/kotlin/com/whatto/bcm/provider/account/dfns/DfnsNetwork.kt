package com.whatto.bcm.provider.account.dfns

/** 키 묶음 — 같은 묶음의 네트워크는 키 하나를 같이 쓴다(같은 주소, DFNS-WALLET-07). 값은 vendor-differences.md 2.10절. */
internal enum class DfnsKeyFamily(val jobKind: String, val keyKind: String, val nameTag: String) {
    EVM("EVM", "EVM_KEY", "evm"),
    SOLANA("SOLANA", "SOLANA_KEY", "sol"),
}

/**
 * BCM 네트워크 코드 ↔ Dfns 네트워크 이름. 묶음마다 앞에 둔 것이 bulk 네트워크다(vendor-differences.md 2.1절 — Ethereum).
 * provider-transfer도 쓴다.
 */
enum class DfnsNetwork(val code: String, val dfnsName: String, internal val family: DfnsKeyFamily) {
    ETHEREUM_SEPOLIA("ETHEREUM_SEPOLIA", "EthereumSepolia", DfnsKeyFamily.EVM),
    BASE_SEPOLIA("BASE_SEPOLIA", "BaseSepolia", DfnsKeyFamily.EVM),
    SOLANA_DEVNET("SOLANA_DEVNET", "SolanaDevnet", DfnsKeyFamily.SOLANA),
    ;

    companion object {
        private val byCode = entries.associateBy { it.code }
        private val byDfnsName = entries.associateBy { it.dfnsName }

        fun ofCode(code: String): DfnsNetwork =
            byCode[code] ?: throw IllegalArgumentException("Dfns 대응이 없는 네트워크: $code")

        fun ofDfnsName(name: String): DfnsNetwork? = byDfnsName[name]
    }
}
