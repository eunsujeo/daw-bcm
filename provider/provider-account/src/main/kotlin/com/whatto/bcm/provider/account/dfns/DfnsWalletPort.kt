package com.whatto.bcm.provider.account.dfns

import co.dfns.sdk.auth.KeySigner
import co.dfns.sdk.auth.Signer
import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.account.port.BulkStartTarget
import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.BulkStatus
import com.whatto.bcm.account.port.CreateTarget
import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.VendorWallet
import com.whatto.bcm.account.port.WalletPage
import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.provider.account.dfns.DfnsHttp.Outcome
import tools.jackson.core.JacksonException
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import java.net.URLEncoder
import java.time.Duration
import java.util.Base64

/** Dfns 재고 채우기 호출(vendor-differences.md 2절 Dfns 열). [baseUrl]은 연결 환경의 `api_env`(Dfns API host). */
class DfnsWalletPort internal constructor(private val http: DfnsHttp) : WalletPort {
    internal constructor(baseUrl: String, authToken: String, signer: Signer, callTimeout: Duration) :
        this(DfnsHttp(baseUrl, authToken, signer, callTimeout))

    private val mapper = JsonMapper.builder().build()

    // count 1~1,000,000(DFNS-WALLET-06), 온프렘 master key당 파생 키 1,000,000(DFNS-ANS-01)
    override val bulkMaxCount = 1_000_000

    override fun bulkJobs(networks: Set<String>): List<BulkJob> {
        val targets = networks.map(DfnsNetwork::ofCode).toSet()
        return DfnsNetwork.entries
            .filter { it in targets }
            .groupBy { it.family }
            .map { (family, members) ->
                BulkJob(
                    family.jobKind,
                    family.keyKind,
                    members.first().code,
                    members.drop(1).map { it.code },
                    family.nameTag,
                )
            }
    }

    // DFNS-WALLET-06: networks 목록(여기선 하나)·count·name(이름 접두어, 94자까지), 멱등 키 없음.
    // 관찰 DFNS-WALLET-28 — sandbox도 networks 목록만 받음(network 문자열은 거절)
    override fun bulkStartRequest(target: BulkStartTarget): ByteArray {
        require(target.count in 1..bulkMaxCount) { "bulk count 범위 밖: ${target.count}" }
        require(target.namePrefix.length in 1..NAME_PREFIX_MAX) { "이름 접두어 길이 범위 밖: ${target.namePrefix}" }
        return mapper.writeValueAsBytes(
            linkedMapOf(
                "networks" to listOf(DfnsNetwork.ofCode(target.job.network).dfnsName),
                "count" to target.count,
                "name" to target.namePrefix,
            ),
        )
    }

    override fun startBulk(target: BulkStartTarget, request: ByteArray): VendorReply<String> {
        requireSame(request, bulkStartRequest(target))
        // 시작 응답 코드는 200·202가 기록마다 엇갈려(DFNS-WALLET-06 note·DFNS-ANS-01) 2xx를 모두 받는다
        return bulkStartReply(http.postSigned(BULK_PATH, request))
    }

    override fun readBulkStart(response: VendorResponse): VendorReply<String> = bulkStartReply(stored(response))

    private fun bulkStartReply(outcome: Outcome): VendorReply<String> = reply(outcome) { body ->
        val id = body.text("id") ?: bad("job id 없음")
        if (!PATH_ID.matches(id)) bad("job id 모양: $id")
        id
    }

    override fun bulkStatus(jobId: String): VendorReply<BulkStatus> {
        requireJobId(jobId)
        return reply(http.get("$BULK_PATH/$jobId")) { body ->
            val status = body.text("status") ?: bad("job 상태 없음")
            // DFNS-WALLET-06: Pending·InProgress·Completed·PartiallyCompleted·Failed와 masterKeyId
            val state =
                when (status) {
                    "Pending", "InProgress" -> BulkState.RUNNING
                    "Completed" -> BulkState.COMPLETED
                    "PartiallyCompleted", "Failed" -> BulkState.INCOMPLETE
                    else -> BulkState.UNKNOWN
                }
            BulkStatus(state, body.text("masterKeyId"), status)
        }
    }

    // 경로 인자까지가 요청(vendor-differences.md 2.10절 — DFNS-WALLET-06)
    override fun bulkWalletsRequest(jobId: String): ByteArray {
        requireJobId(jobId)
        return "GET ${walletsPath(jobId)}".toByteArray(Charsets.UTF_8)
    }

    override fun bulkWalletsPage(jobId: String, pageToken: String?): VendorReply<WalletPage> {
        requireJobId(jobId)
        val query = pageToken?.let { "?paginationToken=" + URLEncoder.encode(it, Charsets.UTF_8) } ?: ""
        return reply(http.get(walletsPath(jobId) + query)) { body ->
            val items = body.get("items")?.takeIf { it.isArray } ?: bad("items 없음")
            WalletPage(items.values().map { wallet(it) ?: bad("지갑 항목을 읽지 못함") }, body.nextPageToken())
        }
    }

    override fun createRequest(target: CreateTarget): ByteArray {
        require(target.keyRef.isNotBlank()) { "키 id가 비었다" }
        return mapper.writeValueAsBytes(
            linkedMapOf(
                "network" to DfnsNetwork.ofCode(target.network).dfnsName,
                "signingKey" to linkedMapOf("id" to target.keyRef),
            ),
        )
    }

    override fun create(target: CreateTarget, request: ByteArray): VendorReply<VendorWallet> {
        requireSame(request, createRequest(target))
        return createReply(target, http.postSigned(WALLETS_PATH, request))
    }

    override fun readCreate(target: CreateTarget, response: VendorResponse): VendorReply<VendorWallet> =
        createReply(target, stored(response))

    // 지갑 하나 조회 GET /wallets/{walletId}(DFNS-WALLET-31, 서명 없음) — 지갑 id는 '이미 있음' 본문(walletIdOf)
    override fun existFindRequest(target: CreateTarget, alreadyExists: VendorResponse): ByteArray =
        "GET $WALLETS_PATH/${requireNotNull(walletIdOf(alreadyExists)) { "walletId 없음" }}".toByteArray(Charsets.UTF_8)

    // 한 쪽뿐 — 모르는 네트워크 지갑이면 후보 없음(vendor-differences.md 2.6절)
    override fun existFindPage(
        target: CreateTarget,
        alreadyExists: VendorResponse,
        pageToken: String?,
    ): VendorReply<WalletPage> {
        require(pageToken == null) { "지갑 하나 조회에는 다음 쪽이 없다" }
        val id = walletIdOf(alreadyExists) ?: return VendorReply.Failed(null, "'이미 있음' 본문에 walletId 없음")
        return reply(http.get("$WALLETS_PATH/$id")) { body ->
            val known = body.text("network")?.let(DfnsNetwork::ofDfnsName) != null
            WalletPage(if (known) listOf(wallet(body) ?: bad("지갑을 읽지 못함")) else emptyList(), null)
        }
    }

    private fun createReply(target: CreateTarget, outcome: Outcome): VendorReply<VendorWallet> {
        // 키 하나에 네트워크마다 지갑 하나(DFNS-WALLET-07) — 그 거절 400만 '이미 있음'(vendor-differences.md 2.5절)
        if (outcome is Outcome.Received && outcome.status == 400 && keyUsed(target, outcome.body)) {
            return VendorReply.AlreadyExists(VendorResponse(outcome.status, outcome.body))
        }
        return reply(outcome) { body ->
            // DFNS-WALLET-10: 지갑 id·network·signingKey.id는 늘 있고 address는 없을 수 있다
            val wallet = wallet(body) ?: bad("지갑을 읽지 못함")
            when {
                wallet.network != target.network -> bad("network가 요청과 다름: ${wallet.network}")
                wallet.keyRef != target.keyRef -> bad("signingKey.id가 요청과 다름: ${wallet.keyRef}")
                wallet.address == null -> bad("주소 없음")
                else -> wallet
            }
        }
    }

    /** 2xx면 [read]가 값을 만든다. [read]가 [bad]로 멈추면 응답 이상(Failed). */
    private fun <T> reply(outcome: Outcome, read: (JsonNode) -> T): VendorReply<T> = when (outcome) {
        is Outcome.NoResponse -> VendorReply.Failed(null, outcome.reason)

        is Outcome.NotSent ->
            VendorReply.NotSent(outcome.reason, outcome.rateLimit != null, outcome.rateLimit?.let(::retryAfterSeconds))

        is Outcome.Received -> {
            val response = VendorResponse(outcome.status, outcome.body)
            when {
                outcome.status == 429 -> rateLimited(outcome)

                outcome.status !in 200..299 -> VendorReply.Failed(response, "HTTP ${outcome.status}")

                else -> {
                    try {
                        val body = tree(outcome.body)?.takeIf { it.isObject } ?: bad("본문을 읽지 못함")
                        VendorReply.Done(response, read(body))
                    } catch (e: BadResponse) {
                        VendorReply.Failed(response, e.reason)
                    }
                }
            }
        }
    }

    // 응답 기록에는 헤더가 없다
    private fun stored(response: VendorResponse) = Outcome.Received(response.httpStatus, response.body, null)

    private fun rateLimited(received: Outcome.Received) =
        VendorReply.RateLimited(VendorResponse(received.status, received.body), retryAfterSeconds(received))

    // Retry-After는 초로 읽은 그대로(0 포함) — 상한은 lease 대기 쪽. 읽지 못하면 null(부르는 쪽이 60초 — account.md 3.2절)
    private fun retryAfterSeconds(received: Outcome.Received): Long? =
        received.retryAfter?.trim()?.toLongOrNull()?.takeIf { it >= 0 }

    private fun wallet(node: JsonNode): VendorWallet? {
        val id = node.text("id") ?: return null
        val network = node.text("network")?.let(DfnsNetwork::ofDfnsName) ?: return null
        val keyRef = node.get("signingKey")?.text("id") ?: return null
        return VendorWallet(id, keyRef, network.code, node.text("address"), node.text("name"))
    }

    // 관찰 DFNS-WALLET-29 — sandbox 본문 {"error":{"message":"key already used for network","details":{keyId,network,…}}}
    private fun keyUsed(target: CreateTarget, body: ByteArray): Boolean {
        val error = tree(body)?.get("error") ?: return false
        val details = error.get("details") ?: return false
        return error.text("message") == KEY_USED &&
            details.text("keyId") == target.keyRef &&
            details.text("network") == DfnsNetwork.ofCode(target.network).dfnsName
    }

    // 관찰 DFNS-WALLET-29 — 같은 본문 details.walletId가 먼저 만든 지갑. 경로에 넣을 수 있는 모양만
    private fun walletIdOf(alreadyExists: VendorResponse): String? =
        tree(alreadyExists.body)?.get("error")?.get("details")?.text("walletId")?.takeIf { PATH_ID.matches(it) }

    private fun tree(bytes: ByteArray): JsonNode? = try {
        mapper.readTree(bytes)
    } catch (_: JacksonException) {
        null
    }

    // 칸 없음·null만 마지막 쪽 — 모양이 다르면 끝까지 읽었다고 볼 수 없다
    private fun JsonNode.nextPageToken(): String? {
        val token = get("nextPageToken")?.takeUnless { it.isNull } ?: return null
        return token.takeIf { it.isString }?.stringValue()?.takeIf { it.isNotBlank() } ?: bad("nextPageToken 모양")
    }

    private fun JsonNode.text(field: String): String? = get(field)?.takeIf {
        it.isString
    }?.stringValue()?.takeIf { it.isNotBlank() }

    private class BadResponse(val reason: String) : RuntimeException(reason, null, false, false)

    private fun bad(reason: String): Nothing = throw BadResponse(reason)

    private fun requireSame(request: ByteArray, expected: ByteArray) =
        require(request.contentEquals(expected)) { "다른 대상을 위해 준비한 요청" }

    private fun requireJobId(jobId: String) = require(PATH_ID.matches(jobId)) { "job id 모양: $jobId" }

    private fun walletsPath(jobId: String) = "$BULK_PATH/$jobId/wallets"

    companion object {
        /**
         * 배포 비밀 값으로 만든다 — 서비스 계정 토큰, 자격 증명 id, Ed25519 개인 키(base64 32바이트).
         * 온프렘 키 종류를 확인할 때까지 Ed25519만(사용자 2026-12-11), sandbox RSA 자격 증명은 시험 전용.
         */
        fun fromSecrets(
            baseUrl: String,
            authToken: String,
            credentialId: String,
            privateKeyBase64: String,
            callTimeout: Duration,
        ): DfnsWalletPort {
            require(authToken.isNotBlank() && credentialId.isNotBlank()) { "Dfns 토큰·자격 증명 id 설정이 비었다" }
            val key = runCatching { Base64.getDecoder().decode(privateKeyBase64.trim()) }.getOrNull()
            require(key != null && key.size == ED25519_KEY_BYTES) { "Dfns 개인 키는 base64 32바이트" }
            return DfnsWalletPort(baseUrl, authToken, KeySigner.fromEd25519PrivateKey(credentialId, key), callTimeout)
        }

        private const val ED25519_KEY_BYTES = 32
        private const val BULK_PATH = "/wallets/bulk-create"
        private const val WALLETS_PATH = "/wallets"
        private const val NAME_PREFIX_MAX = 94
        private const val KEY_USED = "key already used for network"

        // 경로에 넣으므로 경로를 바꿀 글자는 받지 않는다. 길이는 bcm_stck_bat_m.vndr_job_id·bcm_ntwk_rsrc_m.vndr_ref
        private val PATH_ID = Regex("^[A-Za-z0-9_-]{1,128}$")
    }
}
