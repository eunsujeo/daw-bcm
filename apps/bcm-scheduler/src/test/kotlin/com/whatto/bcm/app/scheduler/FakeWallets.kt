package com.whatto.bcm.app.scheduler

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
import java.math.BigInteger
import java.util.ArrayDeque

/**
 * 메모리 벤더 — 보통은 늘 성공하고, 시험이 [startReplies]·[createReplies]·[statusReplies]·[pageReplies]에 넣은 응답을
 * 먼저 준다(값이 null이면 보통대로). 키 묶음은 로컬 벤더와 같다(EVM: Ethereum bulk·Base 만들기, Solana bulk).
 */
class FakeWallets : WalletPort {
    override val bulkMaxCount = 1000

    val startReplies = ArrayDeque<(BulkStartTarget) -> VendorReply<String>?>()
    val createReplies = ArrayDeque<(CreateTarget) -> VendorReply<VendorWallet>?>()
    val statusReplies = ArrayDeque<(String) -> VendorReply<BulkStatus>?>()
    val pageReplies = ArrayDeque<(String, String?) -> VendorReply<WalletPage>?>()
    val findReplies = ArrayDeque<(CreateTarget, String?) -> VendorReply<WalletPage>?>()

    /** '이미 있음' 뒤 조회가 돌려줄 지갑 — 거르지 않고 [pageSize]씩. */
    val listed = mutableListOf<VendorWallet>()

    /** 결과 목록에서 뺄 이름. */
    val hiddenNames = mutableSetOf<String>()

    /** job id마다 결과 목록 바꾸기(페이지로 나누기 전). */
    val listEdits = mutableMapOf<String, (MutableList<VendorWallet>) -> Unit>()

    /** 한 페이지 지갑 수 — 넘으면 다음 페이지. */
    var pageSize = 100

    val starts = mutableListOf<BulkStartTarget>()
    val creates = mutableListOf<CreateTarget>()
    val finds = mutableListOf<CreateTarget>()

    /** 조회가 받은 '이미 있음' 본문. */
    val findBodies = mutableListOf<String>()
    private val jobs = linkedMapOf<String, BulkStartTarget>()
    private var keys = 0

    fun reset() {
        listOf(startReplies, createReplies, statusReplies, pageReplies, findReplies).forEach { it.clear() }
        listed.clear()
        finds.clear()
        findBodies.clear()
        hiddenNames.clear()
        listEdits.clear()
        pageSize = 100
        starts.clear()
        creates.clear()
        jobs.clear()
    }

    override fun bulkJobs(networks: Set<String>): List<BulkJob> = buildList {
        // 어댑터처럼 키 종류마다 앞 네트워크가 bulk, 나머지는 같은 키로 만들기
        val evm = listOf("ETHEREUM_SEPOLIA", "BASE_SEPOLIA").filter { it in networks }
        if (evm.isNotEmpty()) add(BulkJob("EVM", "EVM_KEY", evm.first(), evm.drop(1), "evm"))
        if ("SOLANA_DEVNET" in networks) add(BulkJob("SOLANA", "SOLANA_KEY", "SOLANA_DEVNET", emptyList(), "sol"))
    }

    override fun bulkStartRequest(target: BulkStartTarget): ByteArray =
        """{"network":"${target.job.network}","count":${target.count},"name":"${target.namePrefix}"}""".toByteArray()

    override fun startBulk(target: BulkStartTarget, request: ByteArray): VendorReply<String> {
        starts += target
        startReplies.poll()?.invoke(target)?.let { return it }
        val id = "job-${jobs.size + 1}"
        jobs[id] = target
        return VendorReply.Done(ok("""{"id":"$id"}"""), id)
    }

    override fun readBulkStart(response: VendorResponse): VendorReply<String> {
        if (response.httpStatus == 429) return VendorReply.RateLimited(response, null)
        val id = Regex(""""id":"([^"]+)"""").find(String(response.body))?.groupValues?.get(1)
        return if (response.httpStatus == 200 && id != null) {
            VendorReply.Done(response, id)
        } else {
            VendorReply.Failed(response, "job id 없음")
        }
    }

    override fun bulkStatus(jobId: String): VendorReply<BulkStatus> {
        statusReplies.poll()?.invoke(jobId)?.let { return it }
        return VendorReply.Done(
            ok("""{"status":"Completed"}"""),
            BulkStatus(BulkState.COMPLETED, "mk-$jobId", "Completed"),
        )
    }

    override fun bulkWalletsRequest(jobId: String): ByteArray = "GET /wallets/bulk/$jobId/wallets".toByteArray()

    override fun bulkWalletsPage(jobId: String, pageToken: String?): VendorReply<WalletPage> {
        pageReplies.poll()?.invoke(jobId, pageToken)?.let { return it }
        val target = jobs.getValue(jobId)
        val all = (0 until target.count)
            .map { target.namePrefix + it }
            .filter { it !in hiddenNames }
            .map { name ->
                val key = "key-$jobId-${name.substringAfterLast('-')}"
                VendorWallet(
                    "wa-$jobId-${name.substringAfterLast('-')}",
                    key,
                    target.job.network,
                    address(target.job.network, key),
                    name,
                )
            }.toMutableList()
            .also { listEdits[jobId]?.invoke(it) }
        val from = pageToken?.toInt() ?: 0
        val next = (from + pageSize).takeIf { it < all.size }
        return VendorReply.Done(ok("""{"page":$from}"""), WalletPage(all.drop(from).take(pageSize), next?.toString()))
    }

    override fun createRequest(target: CreateTarget): ByteArray =
        """{"network":"${target.network}","signingKey":{"id":"${target.keyRef}"}}""".toByteArray()

    override fun create(target: CreateTarget, request: ByteArray): VendorReply<VendorWallet> {
        creates += target
        createReplies.poll()?.invoke(target)?.let { return it }
        return VendorReply.Done(ok("""{"id":"wa-${target.keyRef}-${target.network}"}"""), wallet(target))
    }

    /** 저장된 응답 — 200이면 [wallet](주소는 키마다 정해짐), 429면 한도 초과, 그 밖은 실패. */
    override fun readCreate(target: CreateTarget, response: VendorResponse): VendorReply<VendorWallet> =
        when (response.httpStatus) {
            200 -> VendorReply.Done(response, wallet(target))
            429 -> VendorReply.RateLimited(response, null)
            else -> VendorReply.Failed(response, "HTTP ${response.httpStatus}")
        }

    override fun existFindRequest(target: CreateTarget, alreadyExists: VendorResponse): ByteArray =
        "GET /wallets".toByteArray()

    override fun existFindPage(
        target: CreateTarget,
        alreadyExists: VendorResponse,
        pageToken: String?,
    ): VendorReply<WalletPage> {
        finds += target
        findBodies += String(alreadyExists.body)
        findReplies.poll()?.invoke(target, pageToken)?.let { return it }
        val from = pageToken?.toInt() ?: 0
        val next = (from + pageSize).takeIf { it < listed.size }
        return VendorReply.Done(
            ok("""{"find":$from}"""),
            WalletPage(listed.drop(from).take(pageSize), next?.toString()),
        )
    }

    fun wallet(target: CreateTarget, address: String? = address(target.network, target.keyRef)) =
        VendorWallet("wa-${target.keyRef}-${target.network}", target.keyRef, target.network, address, null)

    companion object {
        fun ok(body: String) = VendorResponse(200, body.toByteArray())

        /** 키마다 정해지는 주소 — EVM은 같은 키면 네트워크가 달라도 같다(대문자 섞음 — 저장은 소문자). */
        fun address(network: String, key: String): String {
            val digest = java.security.MessageDigest.getInstance("SHA-256").digest(key.toByteArray())
            return if (network.startsWith("SOLANA")) {
                base58(digest)
            } else {
                "0xAb" + BigInteger(1, digest).toString(16).padStart(64, '0').take(38)
            }
        }

        private fun base58(bytes: ByteArray): String {
            val alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
            var n = BigInteger(1, bytes)
            val out = StringBuilder()
            while (n.signum() > 0) {
                val (q, r) = n.divideAndRemainder(BigInteger.valueOf(58))
                out.append(alphabet[r.toInt()])
                n = q
            }
            bytes.takeWhile { it == 0.toByte() }.forEach { _ -> out.append('1') }
            return out.reverse().toString()
        }
    }
}
