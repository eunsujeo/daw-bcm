package com.whatto.bcm.provider.account.local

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
import com.whatto.bcm.provider.account.requireHttpUrl
import tools.jackson.core.JacksonException
import tools.jackson.databind.JsonNode
import tools.jackson.databind.json.JsonMapper
import java.net.URI
import java.net.URLEncoder
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration
import java.util.concurrent.ExecutionException
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

/**
 * 로컬 벤더(개발 전용, architecture.md 로컬 벤더) 재고 채우기 호출. API 모양의 정본은 로컬 벤더 저장소 README.
 * [baseUrl]은 연결 환경의 `api_env`. 인증·SDK 없이 HTTP만.
 */
class LocalWalletPort(baseUrl: String, private val callTimeout: Duration) : WalletPort {
    private val base = requireHttpUrl(baseUrl).trimEnd('/')
    private val client = HttpClient.newBuilder().connectTimeout(callTimeout).build()
    private val mapper = JsonMapper.builder().build()

    override val bulkMaxCount = 1000

    // 키 묶음마다 앞에 둔 네트워크가 bulk, 나머지는 같은 키로 만들기(Dfns와 같은 값 — vendor-differences.md 2.10절)
    override fun bulkJobs(networks: Set<String>): List<BulkJob> {
        networks.forEach(::requireNetwork)
        return LocalNetwork.entries
            .filter { it.name in networks }
            .groupBy { it.family }
            .map { (family, members) ->
                BulkJob(
                    family.jobKind,
                    family.keyKind,
                    members.first().name,
                    members.drop(1).map { it.name },
                    family.nameTag,
                )
            }
    }

    override fun bulkStartRequest(target: BulkStartTarget): ByteArray {
        require(target.count in 1..bulkMaxCount) { "bulk count 범위 밖: ${target.count}" }
        require(NAME_PREFIX.matches(target.namePrefix)) { "이름 접두어 모양: ${target.namePrefix}" }
        requireNetwork(target.job.network)
        return mapper.writeValueAsBytes(
            linkedMapOf("network" to target.job.network, "count" to target.count, "name" to target.namePrefix),
        )
    }

    override fun startBulk(target: BulkStartTarget, request: ByteArray): VendorReply<String> {
        requireSame(request, bulkStartRequest(target))
        return bulkStartReply(send("POST", BULK_PATH, request))
    }

    override fun readBulkStart(response: VendorResponse): VendorReply<String> = bulkStartReply(stored(response))

    private fun bulkStartReply(outcome: Outcome): VendorReply<String> = reply(outcome) { body ->
        body.text("id")?.takeIf(JOB_ID::matches) ?: bad("job id 없음·모양")
    }

    override fun bulkStatus(jobId: String): VendorReply<BulkStatus> {
        requireJobId(jobId)
        return reply(send("GET", "$BULK_PATH/$jobId", null)) { body ->
            val status = body.text("status") ?: bad("job 상태 없음")
            // 로컬 벤더 bulk는 받는 즉시 끝난다 — Completed 밖은 모르는 상태
            val state = if (status == "Completed") BulkState.COMPLETED else BulkState.UNKNOWN
            BulkStatus(state, body.text("masterKeyId"), status)
        }
    }

    override fun bulkWalletsRequest(jobId: String): ByteArray {
        requireJobId(jobId)
        return "GET ${walletsPath(jobId)}".toByteArray(Charsets.UTF_8)
    }

    override fun bulkWalletsPage(jobId: String, pageToken: String?): VendorReply<WalletPage> {
        requireJobId(jobId)
        val query = pageToken?.let { "?pageToken=" + URLEncoder.encode(it, Charsets.UTF_8) } ?: ""
        return reply(send("GET", walletsPath(jobId) + query, null)) { body ->
            val items = body.get("items")?.takeIf { it.isArray } ?: bad("items 없음")
            WalletPage(items.values().map { wallet(it) ?: bad("지갑 항목을 읽지 못함") }, body.nextPageToken())
        }
    }

    override fun createRequest(target: CreateTarget): ByteArray {
        require(target.keyRef.isNotBlank()) { "키 id가 비었다" }
        requireNetwork(target.network)
        return mapper.writeValueAsBytes(
            linkedMapOf("network" to target.network, "signingKey" to linkedMapOf("id" to target.keyRef)),
        )
    }

    override fun create(target: CreateTarget, request: ByteArray): VendorReply<VendorWallet> {
        requireSame(request, createRequest(target))
        return createReply(target, send("POST", WALLETS_PATH, request))
    }

    override fun readCreate(target: CreateTarget, response: VendorResponse): VendorReply<VendorWallet> =
        createReply(target, stored(response))

    // 409에 지갑 id가 없어 지갑 전체 목록(로컬 벤더 README) — 거르는 것은 부르는 쪽
    override fun existFindRequest(target: CreateTarget, alreadyExists: VendorResponse): ByteArray =
        "GET $WALLETS_PATH".toByteArray(Charsets.UTF_8)

    override fun existFindPage(
        target: CreateTarget,
        alreadyExists: VendorResponse,
        pageToken: String?,
    ): VendorReply<WalletPage> {
        val query = pageToken?.let { "?pageToken=" + URLEncoder.encode(it, Charsets.UTF_8) } ?: ""
        return reply(send("GET", WALLETS_PATH + query, null)) { body ->
            val items = body.get("items")?.takeIf { it.isArray } ?: bad("items 없음")
            WalletPage(items.values().map { wallet(it) ?: bad("지갑 항목을 읽지 못함") }, body.nextPageToken())
        }
    }

    private fun createReply(target: CreateTarget, outcome: Outcome): VendorReply<VendorWallet> {
        // 키 하나에 네트워크마다 지갑 하나 — 이미 있으면 409 WalletExists(로컬 벤더 README)
        if (outcome is Outcome.Received && outcome.status == 409 && errorCode(outcome.body) == "WalletExists") {
            return VendorReply.AlreadyExists(VendorResponse(outcome.status, outcome.body))
        }
        return reply(outcome) { body ->
            val wallet = wallet(body) ?: bad("지갑을 읽지 못함")
            when {
                wallet.network != target.network -> bad("network가 요청과 다름: ${wallet.network}")
                wallet.keyRef != target.keyRef -> bad("signingKey.id가 요청과 다름: ${wallet.keyRef}")
                wallet.address == null -> bad("주소 없음")
                else -> wallet
            }
        }
    }

    private sealed interface Outcome {
        class Received(val status: Int, val body: ByteArray, val retryAfter: String?) : Outcome

        /** 보냈는지 모르고 응답도 없다. */
        class NoResponse(val reason: String) : Outcome
    }

    // 응답 본문까지 [callTimeout] 안에 — lease 만료 1분 전 규칙(account.md 3.1절 설정·한도)
    private fun send(method: String, pathAndQuery: String, body: ByteArray?): Outcome {
        val request = HttpRequest
            .newBuilder(URI.create(base + pathAndQuery))
            .method(
                method,
                body?.let { HttpRequest.BodyPublishers.ofByteArray(it) } ?: HttpRequest.BodyPublishers.noBody(),
            )
            .header("Content-Type", "application/json")
            .build()
        val future = client.sendAsync(request, HttpResponse.BodyHandlers.ofByteArray())
        return try {
            val response = future.get(callTimeout.toNanos(), TimeUnit.NANOSECONDS)
            Outcome.Received(
                response.statusCode(),
                response.body(),
                response.headers().firstValue("Retry-After").orElse(null),
            )
        } catch (_: TimeoutException) {
            Outcome.NoResponse("시간 초과")
        } catch (e: ExecutionException) {
            Outcome.NoResponse("${e.cause?.javaClass?.simpleName}: ${e.cause?.message}")
        } catch (e: InterruptedException) {
            Thread.currentThread().interrupt()
            throw e
        } finally {
            if (!future.isDone) future.cancel(true)
        }
    }

    // 응답 기록에는 헤더가 없다
    private fun stored(response: VendorResponse) = Outcome.Received(response.httpStatus, response.body, null)

    /** 2xx면 [read]가 값을 만든다. [read]가 [bad]로 멈추면 응답 이상(Failed). */
    private fun <T> reply(outcome: Outcome, read: (JsonNode) -> T): VendorReply<T> = when (outcome) {
        is Outcome.NoResponse -> VendorReply.Failed(null, outcome.reason)

        is Outcome.Received -> {
            val response = VendorResponse(outcome.status, outcome.body)
            when {
                // Retry-After는 초로 읽은 그대로(0 포함), 읽지 못하면 null(부르는 쪽이 60초 — account.md 3.2절)
                outcome.status == 429 ->
                    VendorReply.RateLimited(response, outcome.retryAfter?.trim()?.toLongOrNull()?.takeIf { it >= 0 })

                outcome.status !in 200..299 -> VendorReply.Failed(response, "HTTP ${outcome.status}")

                else -> try {
                    val body = tree(outcome.body)?.takeIf { it.isObject } ?: bad("본문을 읽지 못함")
                    VendorReply.Done(response, read(body))
                } catch (e: BadResponse) {
                    VendorReply.Failed(response, e.reason)
                }
            }
        }
    }

    private fun wallet(node: JsonNode): VendorWallet? {
        val id = node.text("id") ?: return null
        val network = node.text("network")?.takeIf(::known) ?: return null
        val keyRef = node.get("signingKey")?.text("id") ?: return null
        return VendorWallet(id, keyRef, network, node.text("address"), node.text("name"))
    }

    private fun errorCode(body: ByteArray): String? = tree(body)?.text("error")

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

    private fun JsonNode.text(field: String): String? =
        get(field)?.takeIf { it.isString }?.stringValue()?.takeIf { it.isNotBlank() }

    private class BadResponse(val reason: String) : RuntimeException(reason, null, false, false)

    private fun bad(reason: String): Nothing = throw BadResponse(reason)

    private fun requireSame(request: ByteArray, expected: ByteArray) =
        require(request.contentEquals(expected)) { "다른 대상을 위해 준비한 요청" }

    private fun known(network: String) = LocalNetwork.entries.any { it.name == network }

    private fun requireNetwork(network: String) = require(known(network)) { "로컬 벤더 대응이 없는 네트워크: $network" }

    private fun requireJobId(jobId: String) = require(JOB_ID.matches(jobId)) { "job id 모양: $jobId" }

    private fun walletsPath(jobId: String) = "$BULK_PATH/$jobId/wallets"

    private companion object {
        const val BULK_PATH = "/wallets/bulk"
        const val WALLETS_PATH = "/wallets"

        // 로컬 벤더 README: count 1~1000, 접두어 1~64자 공백·제어 문자 없음
        val NAME_PREFIX = Regex("^[\\x21-\\x7e]{1,64}$")

        // 경로에 넣으므로 경로를 바꿀 글자는 받지 않는다. 길이는 bcm_stck_bat_m.vndr_job_id
        val JOB_ID = Regex("^[A-Za-z0-9_-]{1,128}$")
    }
}

/** 키 묶음 — 같은 묶음의 네트워크는 키 하나를 같이 쓴다(같은 주소). */
internal enum class LocalKeyFamily(val jobKind: String, val keyKind: String, val nameTag: String) {
    EVM("EVM", "EVM_KEY", "evm"),
    SOLANA("SOLANA", "SOLANA_KEY", "sol"),
}

/** 로컬 벤더가 받는 네트워크 — BCM 네트워크 코드 그대로. 묶음마다 앞에 둔 것이 bulk 네트워크다. */
internal enum class LocalNetwork(val family: LocalKeyFamily) {
    ETHEREUM_SEPOLIA(LocalKeyFamily.EVM),
    BASE_SEPOLIA(LocalKeyFamily.EVM),
    SOLANA_DEVNET(LocalKeyFamily.SOLANA),
}
