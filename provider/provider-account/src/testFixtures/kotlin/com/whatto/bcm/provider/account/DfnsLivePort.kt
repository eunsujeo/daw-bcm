package com.whatto.bcm.provider.account

import co.dfns.sdk.auth.KeySigner
import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.provider.account.dfns.DfnsWalletPort
import java.nio.file.Files
import java.nio.file.Path
import java.time.Duration
import java.util.Base64

/** 실호출 시험용 Dfns 어댑터 — sandbox 서비스 계정 자격 증명은 RSA PKCS#8 PEM이다(운영 `fromSecrets`는 Ed25519만). */
fun dfnsLivePort(
    baseUrl: String,
    authToken: String,
    credentialId: String,
    rsaPemPath: Path,
    callTimeout: Duration,
): WalletPort {
    val pem = Files.readString(rsaPemPath)
    val der = Base64.getMimeDecoder().decode(pem.lines().filterNot { it.startsWith("-----") }.joinToString(""))
    return DfnsWalletPort(baseUrl, authToken, KeySigner.fromRsaPrivateKey(credentialId, der), callTimeout)
}
