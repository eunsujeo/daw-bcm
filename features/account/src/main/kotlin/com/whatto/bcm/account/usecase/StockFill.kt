package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.account.port.BulkStartTarget
import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.CreateTarget
import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.VendorWallet
import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.account.store.FillStore
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.FillLease
import org.slf4j.LoggerFactory
import org.springframework.transaction.support.TransactionTemplate
import java.time.Duration

/** 채우기 설정(account.md 3.1절 설정·한도). 범위 검사는 기동 검사가 한다. */
data class FillSettings(val targetCount: Int, val roundMax: Int, val startPercent: Int)

/**
 * 재고 채우기 한 실행(account.md 3.1·3.2절, 5절 재고 채우기 ①~③) — 잡은 lease로 넣기·1단계·2단계·`READY`·public asset을 하고
 * lease를 놓는다(429면 놓지 않고 대기). backfill(3.5절)은 하지 않는다.
 */
class StockFill internal constructor(
    private val store: FillStore,
    private val wallets: WalletPort,
    private val settings: FillSettings,
    private val composition: List<AssetKey>,
    private val provider: String,
    private val tx: TransactionTemplate,
    private val sleep: (Duration) -> Unit = { Thread.sleep(it) },
) {
    private val log = LoggerFactory.getLogger(StockFill::class.java)

    fun run(held: FillLease.Held) {
        val run = Run(held)
        val end = try {
            run.fill()
            End.DONE
        } catch (stop: Stop) {
            stop.end
        } catch (e: Exception) {
            // 어댑터는 표시를 다시 세우고 던진다 — 마무리 전에 지운다
            if (Thread.interrupted() || e is InterruptedException) run.interrupted = true
            log.error("alert=FILL_ERROR provider={}", provider, e)
            End.HALTED
        }
        try {
            if (end == End.LEASE_LOST) return
            // 끊긴 실행도 벤더 호출 없는 마무리는 한다(account.md 3.1절)
            if (!finish(held)) return
            if (end != End.RATE_LIMITED) held.release()
        } finally {
            // 기록을 다 쓴 뒤에 인터럽트를 되살린다 — 먼저 살리면 연결을 얻지 못한다
            if (run.interrupted) Thread.currentThread().interrupt()
        }
    }

    private enum class End { DONE, HALTED, RATE_LIMITED, LEASE_LOST }

    private class Stop(val end: End) : RuntimeException(null, null, false, false)

    private inner class Run(private val held: FillLease.Held) {
        var interrupted = false

        fun fill() {
            if (store.pendingStocks(provider).isEmpty()) insertRound()
            store.pendingStocks(provider).map { it.round }.distinct().forEach(::firstStage)
            store.pendingStocks(provider).forEach(::secondStage)
        }

        // ① 모자란 수 세기·넣기 — 기준 이하이거나 이어 채우기일 때(account.md 3.1절 '언제 채우나')
        private fun insertRound() {
            val ready = store.readyCount(provider)
            if (ready >= settings.targetCount) return
            val belowStart = ready * 100L <= settings.targetCount.toLong() * settings.startPercent
            val continuing = (store.lastRoundSize(provider) ?: 0) >= settings.roundMax
            if (!belowStart && !continuing) return
            val count = minOf(settings.targetCount - ready, settings.roundMax)
            if (count <= 0) return
            val jobs = wallets.bulkJobs(composition.map { it.network }.toSet())
            write {
                val round = store.insertRound(provider, count, composition)
                jobs.forEach { store.insertBatch(round, it.kind, "bcm-r$round-${it.nameTag}-") }
            }
        }

        // ② 1단계 — job마다 시작·상태·결과 받아 적기(account.md 3.1절, vendor-differences.md 2.2·2.3절)
        private fun firstStage(round: Long) {
            val jobs = wallets.bulkJobs(store.roundNetworks(round)).associateBy { it.kind }
            for (batch in store.batches(round)) {
                val job = jobs[batch.kind]
                if (job == null) {
                    alert("BULK_JOB_UNKNOWN_KIND", "round=$round batch=${batch.batchId} kind=${batch.kind}")
                    continue
                }
                val start = store.bulkStartCall(batch.batchId)
                when {
                    start == null -> startBulk(round, batch, job)

                    batch.jobId == null -> resumeJob(round, batch, job, start.callId)

                    !store.hasBulkFind(batch.batchId) -> collect(round, batch, job, batch.jobId, start.callId)

                    // 결과를 읽었는데 1단계 자원이 빠진 재고 — 남은 동안 새 라운드가 막히니 주기마다 알린다(account.md 3.1절)
                    else -> store.stocksWithoutKey(round, job.keyKind).takeIf { it.isNotEmpty() }?.let {
                        alert("BULK_RESULT_UNMATCHED", "batch=${batch.batchId} stocks=$it")
                    }
                }
            }
        }

        private fun startBulk(round: Long, batch: FillStore.BatchRow, job: BulkJob) {
            val target = BulkStartTarget(job, store.roundStocks(round).size, batch.namePrefix)
            val request = wallets.bulkStartRequest(target)
            haltUnlessCanCall()
            val callId = write { store.insertBulkCall(BULK_START, batch.batchId, null, request) }
            when (val reply = sendRecorded("BULK_START call=$callId") { wallets.startBulk(target, request) }) {
                is VendorReply.Done -> reflect(callId, reply.response) { store.setJobId(batch.batchId, reply.value) }

                is VendorReply.RateLimited -> rateLimited(callId, reply.response, reply.retryAfterSeconds, false)

                is VendorReply.AlreadyExists -> {
                    reflect(callId, reply.response) {}
                    alert("BULK_START_FAILED", "call=$callId status=${reply.response.httpStatus}")
                }

                is VendorReply.Failed -> {
                    reflect(callId, reply.response) {}
                    alert("BULK_START_FAILED", "call=$callId reason=${reply.reason}")
                }

                // 결과 칸이 없어 결과 없는 call 기록으로 남는다 — 다음 실행은 job id 없음 줄(account.md 3.1절 '보내지 않음')
                is VendorReply.NotSent -> notSent(reply, callId, create = false)
            }
        }

        // 같은 호출의 응답 기록에 job id가 있으면 이어 쓴다 — lease를 잃은 실행자가 받은 응답 등(account.md 3.1절 예외 표)
        private fun resumeJob(round: Long, batch: FillStore.BatchRow, job: BulkJob, startCallId: Long) {
            val jobIds = store.responses(startCallId)
                .mapNotNull { (wallets.readBulkStart(it) as? VendorReply.Done)?.value }
                .distinct()
            if (jobIds.size != 1) {
                // 보냈는지 모름 — 다시 보내지 않고 운영자 처리(account.md 3.1절 예외 표, vendor-differences.md 2.3절)
                return alert("BULK_START_UNKNOWN", "round=$round batch=${batch.batchId} jobIds=${jobIds.size}")
            }
            val jobId = jobIds.single()
            if (!write { store.setJobId(batch.batchId, jobId) }) return
            log.info("job id from stored response batch={} call={} job={}", batch.batchId, startCallId, jobId)
            collect(round, batch, job, jobId, startCallId)
        }

        private fun collect(round: Long, batch: FillStore.BatchRow, job: BulkJob, jobId: String, startCallId: Long) {
            haltUnlessCanCall()
            val status = when (val reply = wallets.bulkStatus(jobId)) {
                is VendorReply.Done -> reply.value
                is VendorReply.RateLimited -> rateLimited(null, null, reply.retryAfterSeconds, false)
                else -> return alert("BULK_STATUS_FAILED", "batch=${batch.batchId} ${describe(reply)}")
            }
            when (status.state) {
                BulkState.RUNNING -> return

                BulkState.UNKNOWN ->
                    return alert("BULK_JOB_UNKNOWN", "batch=${batch.batchId} status=${status.vendorStatus}")

                BulkState.INCOMPLETE -> alert(
                    "BULK_JOB_INCOMPLETE",
                    "batch=${batch.batchId} status=${status.vendorStatus}",
                )

                BulkState.COMPLETED -> {}
            }
            val pages = readAllPages(batch.batchId, jobId) ?: return
            val found = pages.flatMap { it.second }
            val request = wallets.bulkWalletsRequest(jobId)
            write {
                val callId = store.insertBulkCall(BULK_FIND, batch.batchId, startCallId, request)
                pages.forEach { (response, _) ->
                    store.insertResponse(callId, response.httpStatus, response.body, held.token)
                }
                status.masterKeyRef?.let { store.setMasterKey(batch.batchId, it) }
                reconcile(round, batch, job, found)
            }
        }

        /** 목록을 첫 페이지부터 끝까지(account.md 5.7절 목록 조회 규칙). 끝까지 못 읽으면 null — 읽은 것은 버린다. */
        private fun readAllPages(batchId: Long, jobId: String): List<Pair<VendorResponse, List<VendorWallet>>>? {
            val pages = mutableListOf<Pair<VendorResponse, List<VendorWallet>>>()
            val tokens = mutableSetOf<String>()
            var token: String? = null
            do {
                if (!held.canStartVendorCall()) {
                    // 한 페이지도 못 읽었으면 앞 일이 길었던 것 — 목록이 긴 것과 가른다(account.md 5.11절)
                    if (pages.isNotEmpty()) alert("BULK_LIST_UNFINISHED", "batch=$batchId pages=${pages.size}")
                    throw Stop(End.HALTED)
                }
                when (val reply = wallets.bulkWalletsPage(jobId, token)) {
                    is VendorReply.Done -> {
                        pages += reply.response to reply.value.wallets
                        token = reply.value.nextPageToken
                        if (token != null && !tokens.add(token)) {
                            alert("BULK_LIST_REPEATED_TOKEN", "batch=$batchId")
                            return null
                        }
                    }

                    is VendorReply.RateLimited -> rateLimited(null, null, reply.retryAfterSeconds, false)

                    else -> {
                        alert("BULK_LIST_FAILED", "batch=$batchId ${describe(reply)}")
                        return null
                    }
                }
            } while (token != null)
            return pages
        }

        // 예상 이름 전체와 대조해 PENDING 재고에만 반영(account.md 3.1절 '1단계 결과 맞추기', 5.5절 주소 충돌)
        private fun reconcile(round: Long, batch: FillStore.BatchRow, job: BulkJob, found: List<VendorWallet>) {
            val byName = found.filter { it.name != null }.groupBy { it.name!! }
            for (stock in store.lockRoundStocks(round)) {
                if (stock.status != PENDING) continue
                val name = batch.namePrefix + stock.seq
                val candidates = byName[name].orEmpty().distinctBy { it.ref }
                if (candidates.size != 1) {
                    val code = if (candidates.isEmpty()) "BULK_RESULT_MISSING" else "BULK_RESULT_DUPLICATE"
                    alert(code, "batch=${batch.batchId} stock=${stock.stockNo} name=$name")
                    continue
                }
                val wallet = candidates.single()
                val address = wallet.address?.let { WalletAddress.normalize(job.network, it) }
                val problem = when {
                    wallet.network != job.network -> "network=${wallet.network}"
                    address == null -> "address=${wallet.address}"
                    store.keyRefTaken(wallet.keyRef) -> "key taken"
                    store.walletTaken(job.network, address, wallet.ref) -> "wallet taken"
                    else -> null
                }
                if (problem != null) {
                    alert("BULK_RESULT_REJECTED", "batch=${batch.batchId} stock=${stock.stockNo} $problem")
                    continue
                }
                val keyId = store.insertKey(stock.stockNo, job.keyKind, wallet.keyRef)
                store.insertWallet(stock.stockNo, job.network, keyId, wallet.ref, address!!)
            }
        }

        // ② 2단계 — 1단계 자원이 다 있는 재고의 빠진 네트워크 지갑(account.md 3.2절, vendor-differences.md 2.1·2.4절)
        private fun secondStage(stock: FillStore.StockRow) {
            val networks = store.compositionNetworks(stock.stockNo)
            val jobs = wallets.bulkJobs(networks)
            val keys = store.keys(stock.stockNo).associateBy { it.kind }
            val made = store.networks(stock.stockNo)
            if (!jobs.all { it.keyKind in keys && it.network in made }) return
            for (network in (networks - made).sorted()) {
                val job = jobs.firstOrNull { network in it.keyReuseNetworks } ?: continue
                val key = keys.getValue(job.keyKind)
                val target = CreateTarget(key.ref, network)
                // 앞서 lease를 잡았을 때의 결과 없는 call 기록은 새로 보내지 않고 먼저 닫는다(account.md 3.2절)
                val open = store.openCreate(stock.stockNo, network)
                val made = if (open !=
                    null
                ) {
                    closeOpen(stock.stockNo, open, target, key)
                } else {
                    create(stock.stockNo, target, key)
                }
                // 버린 재고의 남은 네트워크는 보내지 않는다
                if (!made) return
            }
        }

        /**
         * 결과 없는 `CREATE`를 저장된 응답 기록으로 닫는다(account.md 3.2절) — 완료 검사를 통과하면 `DONE`, 429면 `FAILED`·재고
         * 그대로·60초 대기, 응답이 없거나 그 밖이면 `FAILED`·버림. 재고가 아직 `PENDING`이면 true.
         */
        private fun closeOpen(stockNo: Long, callId: Long, target: CreateTarget, key: FillStore.KeyRow): Boolean {
            val stored = store.responses(callId).lastOrNull()
            log.info("closing CREATE without result call={} stock={} stored={}", callId, stockNo, stored?.httpStatus)
            return when (val reply = stored?.let { wallets.readCreate(target, it) }) {
                is VendorReply.Done -> {
                    var kept = false
                    reflect(callId, null) { kept = saveWallet(stockNo, callId, target, key, reply.value) }
                    kept
                }

                is VendorReply.RateLimited -> rateLimited(callId, null, null, true)

                is VendorReply.AlreadyExists -> failCreate(stockNo, callId, null, "stored already exists")

                is VendorReply.Failed -> failCreate(stockNo, callId, null, "stored ${reply.reason}")

                is VendorReply.NotSent, null -> failCreate(stockNo, callId, null, "no stored response")
            }
        }

        /** 재고가 아직 `PENDING`이면 true. */
        private fun create(stockNo: Long, target: CreateTarget, key: FillStore.KeyRow): Boolean {
            val request = wallets.createRequest(target)
            haltUnlessCanCall()
            // 새 호출은 그 재고의 그때 상태를 보고 적는다(account.md 3.2절)
            val callId = write {
                val pending = store.lockStock(stockNo) == PENDING
                if (pending) store.insertCreateCall(stockNo, target.network, request) else null
            } ?: return false
            return when (val reply = sendRecorded("CREATE call=$callId") { wallets.create(target, request) }) {
                is VendorReply.Done -> {
                    var kept = false
                    reflect(callId, reply.response) { kept = saveWallet(stockNo, callId, target, key, reply.value) }
                    kept
                }

                is VendorReply.RateLimited -> rateLimited(callId, reply.response, reply.retryAfterSeconds, true)

                is VendorReply.AlreadyExists -> failCreate(stockNo, callId, reply.response, "already exists")

                is VendorReply.Failed -> failCreate(stockNo, callId, reply.response, reply.reason)

                is VendorReply.NotSent -> notSent(reply, callId, create = true)
            }
        }

        // 완료 검사 — 주소 형식, 다른 재고 주소·지갑 id와 안 겹침(account.md 3.2절·5.5절). 지갑을 넣었으면 true
        private fun saveWallet(
            stockNo: Long,
            callId: Long,
            target: CreateTarget,
            key: FillStore.KeyRow,
            wallet: VendorWallet,
        ): Boolean {
            val status = store.lockStock(stockNo)
            val address = wallet.address?.let { WalletAddress.normalize(target.network, it) }
            val problem = when {
                status != PENDING -> "stock $status"
                address == null -> "address=${wallet.address}"
                store.walletTaken(target.network, address, wallet.ref) -> "wallet taken"
                else -> null
            }
            if (problem == null) {
                store.insertWallet(stockNo, target.network, key.resourceId, wallet.ref, address!!)
                store.closeCall(callId, DONE)
                return true
            }
            store.closeCall(callId, FAILED)
            store.discard(stockNo)
            alert("CREATE_REJECTED", "stock=$stockNo call=$callId $problem")
            return false
        }

        private fun failCreate(stockNo: Long, callId: Long, response: VendorResponse?, reason: String): Boolean {
            reflect(callId, response) {
                store.lockStock(stockNo)
                store.closeCall(callId, FAILED)
                store.discard(stockNo)
            }
            alert("CREATE_FAILED", "stock=$stockNo call=$callId reason=$reason")
            return false
        }

        /**
         * 적어 둔 호출을 보낸다. '보내지 않음'이면 같은 call 기록으로 한 번 더 — 인증 단계 429면 기다린 뒤, 다시 보내기 직전에
         * 만료 1분 전 경계를 본다(account.md 3.1절 '보내지 않음').
         */
        private fun <T> sendRecorded(what: String, send: () -> VendorReply<T>): VendorReply<T> {
            val first = send()
            if (first !is VendorReply.NotSent) return first
            log.info("vendor not sent, retrying once {} reason={}", what, first.reason)
            val wait = if (first.rateLimited) FillLease.retryWait(first.retryAfterSeconds) else Duration.ZERO
            if (!held.canStartVendorCall(wait)) return first
            if (!wait.isZero) {
                try {
                    sleep(wait)
                } catch (_: InterruptedException) {
                    // 종료 중 — 보내지 않은 것이 확실하니 '끝내 못 보냄'으로 닫는다(인터럽트는 run 끝에서 되살린다)
                    interrupted = true
                    return first
                }
            }
            return send()
        }

        /**
         * 끝내 보내지 못함 — 남은 벤더 호출을 멈춘다. [create]면 그 `CREATE`를 `FAILED`로 닫는다(재고 그대로 — 다음 lease 때
         * 새 요청). 마지막이 인증 단계 429면 놓지 않고 대기(account.md 3.1절 '보내지 않음').
         */
        private fun notSent(reply: VendorReply.NotSent, callId: Long, create: Boolean): Nothing {
            alert("VENDOR_NOT_SENT", "call=$callId reason=${reply.reason}")
            write {
                if (create) store.closeCall(callId, FAILED)
                if (reply.rateLimited) held.holdForRetryAfter(reply.retryAfterSeconds)
            }
            throw Stop(if (reply.rateLimited) End.RATE_LIMITED else End.HALTED)
        }

        /** 한도 초과 — 응답 기록·`CREATE` 결과와 같은 트랜잭션에서 lease 만료를 뒤로(account.md 3.2절·5.10절). */
        private fun rateLimited(
            callId: Long?,
            response: VendorResponse?,
            retryAfterSeconds: Long?,
            create: Boolean,
        ): Nothing {
            reflect(callId, response) {
                if (create && callId != null) store.closeCall(callId, FAILED)
                held.holdForRetryAfter(retryAfterSeconds)
            }
            throw Stop(End.RATE_LIMITED)
        }

        private fun haltUnlessCanCall() {
            if (!held.canStartVendorCall()) throw Stop(End.HALTED)
        }

        /** 내 lease일 때만 쓴다 — 아니면 되돌리고 이번 실행을 끝낸다. */
        private fun <T> write(block: () -> T): T {
            var mine = false
            val value = tx.execute { status ->
                mine = held.lockIfMine()
                if (mine) block() else status.setRollbackOnly().let { null }
            }
            if (!mine) throw Stop(End.LEASE_LOST)
            @Suppress("UNCHECKED_CAST")
            return value as T
        }

        /**
         * 응답 반영 — 내 lease가 아니거나 반영이 깨지면 되돌리고 응답 기록만 따로 남긴 뒤 끝낸다(account.md 3.1절 응답 기록,
         * 3.2절 예외 표).
         */
        private fun reflect(callId: Long?, response: VendorResponse?, block: () -> Unit) {
            try {
                write {
                    if (callId != null && response != null) {
                        store.insertResponse(callId, response.httpStatus, response.body, held.token)
                    }
                    block()
                }
            } catch (stop: Stop) {
                if (stop.end == End.LEASE_LOST) keepResponse(callId, response)
                throw stop
            } catch (e: Exception) {
                runCatching { keepResponse(callId, response) }.onFailure(e::addSuppressed)
                throw e
            }
        }

        private fun keepResponse(callId: Long?, response: VendorResponse?) {
            if (callId == null || response == null) return
            tx.executeWithoutResult { store.insertResponse(callId, response.httpStatus, response.body, held.token) }
        }
    }

    // ③ 마무리 — READY로 바꾸기·public asset으로 올리기(account.md 3.1절·5.8절). 내 lease가 아니면 false.
    private fun finish(held: FillLease.Held): Boolean {
        val ready = tx.execute { status ->
            if (held.lockIfMine()) store.markReady(provider) else status.setRollbackOnly().let { null }
        } ?: return false
        val opened = tx.execute { status ->
            if (held.lockIfMine()) {
                store.openPublicAssets(provider, composition)
            } else {
                status.setRollbackOnly().let {
                    null
                }
            }
        } ?: return false
        if (ready > 0 || opened.isNotEmpty()) log.info("fill finished ready={} opened={}", ready, opened)
        return true
    }

    private fun describe(reply: VendorReply<*>): String = when (reply) {
        is VendorReply.Failed -> "failed status=${reply.response?.httpStatus} reason=${reply.reason}"
        is VendorReply.NotSent -> "not sent reason=${reply.reason}"
        else -> reply.javaClass.simpleName
    }

    private fun alert(code: String, detail: String) {
        log.warn("alert={} provider={} {}", code, provider, detail)
    }

    private companion object {
        const val PENDING = "PENDING"
        const val BULK_START = "BULK_START"
        const val BULK_FIND = "BULK_FIND"
        const val DONE = "DONE"
        const val FAILED = "FAILED"
    }
}
