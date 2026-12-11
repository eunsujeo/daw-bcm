package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.account.port.BulkStartTarget
import com.whatto.bcm.account.port.BulkState
import com.whatto.bcm.account.port.CreateTarget
import com.whatto.bcm.account.port.VendorReply
import com.whatto.bcm.account.port.VendorResponse
import com.whatto.bcm.account.port.VendorWallet
import com.whatto.bcm.account.port.WalletPage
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
 * 재고 채우기 한 실행(account.md 3.1~3.5절, 5절 재고 채우기 ①~③) — 잡은 lease로 넣기·1단계·2단계·backfill·`READY`·public
 * asset을 하고 lease를 놓는다(429면 놓지 않고 대기).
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

    /**
     * 2단계 만들기 대상 하나(account.md 3.2절). [states]는 보내고 저장할 수 있는 재고 상태, [assets]는 지갑과 함께 넣을 설정
     * composition 자산(backfill — 3.5절).
     */
    private class Make(
        val stockNo: Long,
        val target: CreateTarget,
        val key: FillStore.KeyRow,
        val states: Set<String>,
        val assets: List<String>,
    )

    private inner class Run(private val held: FillLease.Held) {
        var interrupted = false

        fun fill() {
            if (store.pendingStocks(provider).isEmpty()) insertRound()
            store.pendingStocks(provider).map { it.round }.distinct().forEach(::firstStage)
            store.pendingStocks(provider).forEach(::secondStage)
            backfill()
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
            val stored = store.lastResponse(startCallId)
            val jobId = (stored?.let(wallets::readBulkStart) as? VendorReply.Done)?.value
            if (jobId == null) {
                // 보냈는지 모름 — 다시 보내지 않고 운영자 처리(account.md 3.1절 예외 표, vendor-differences.md 2.3절)
                return alert("BULK_START_UNKNOWN", "round=$round batch=${batch.batchId} stored=${stored?.httpStatus}")
            }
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
            val pages =
                readAllPages("BULK_LIST", "batch=${batch.batchId}") { wallets.bulkWalletsPage(jobId, it) } ?: return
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

        /**
         * 목록을 첫 페이지부터 끝까지(account.md 5.7절 목록 조회 규칙). 끝까지 못 읽으면 null — 읽은 것은 버리고 경보
         * `<[alertPrefix]>_…`.
         */
        private fun readAllPages(
            alertPrefix: String,
            what: String,
            page: (String?) -> VendorReply<WalletPage>,
        ): List<Pair<VendorResponse, List<VendorWallet>>>? {
            val pages = mutableListOf<Pair<VendorResponse, List<VendorWallet>>>()
            val tokens = mutableSetOf<String>()
            var token: String? = null
            do {
                if (!held.canStartVendorCall()) {
                    // 한 페이지도 못 읽었으면 앞 일이 길었던 것 — 목록이 긴 것과 가른다(account.md 5.11절)
                    if (pages.isNotEmpty()) alert("${alertPrefix}_UNFINISHED", "$what pages=${pages.size}")
                    throw Stop(End.HALTED)
                }
                when (val reply = page(token)) {
                    is VendorReply.Done -> {
                        pages += reply.response to reply.value.wallets
                        token = reply.value.nextPageToken
                        if (token != null && !tokens.add(token)) {
                            alert("${alertPrefix}_REPEATED_TOKEN", what)
                            return null
                        }
                    }

                    is VendorReply.RateLimited -> rateLimited(null, null, reply.retryAfterSeconds, false)

                    else -> {
                        alert("${alertPrefix}_FAILED", "$what ${describe(reply)}")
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
                // 버린 재고의 남은 네트워크는 보내지 않는다
                if (!make(Make(stock.stockNo, CreateTarget(key.ref, network), key, SECOND_STAGE, emptyList()))) return
            }
        }

        // backfill — 설정 composition에 있는데 READY·ASSIGNED 재고에 없는 조합(account.md 3.5절, vendor-differences.md 2.7절).
        // READY 재고에 빠진 public asset부터(재고 번호 순, 재고 하나씩), 그다음 나머지
        private fun backfill() {
            val dropped = mutableSetOf<Long>()
            val noKey = mutableMapOf<String, MutableSet<Long>>()
            try {
                store.backfillGaps(provider, composition)
                    .groupBy { Triple(it.publicFirst, it.stockNo, it.network) }
                    .forEach { (group, gaps) ->
                        val (_, stockNo, network) = group
                        if (stockNo in dropped) return@forEach
                        if (network in store.networks(stockNo)) {
                            if (!addAssets(stockNo, network, gaps.map { it.symbol })) dropped += stockNo
                            return@forEach
                        }
                        val key = keyFor(stockNo, network)
                        if (key == null) {
                            noKey.getOrPut(network) { mutableSetOf() } += stockNo
                            return@forEach
                        }
                        val assets = composition.filter { it.network == network }.map { it.symbol }
                        val make = Make(stockNo, CreateTarget(key.ref, network), key, BACKFILL, assets)
                        if (!make(make)) dropped += stockNo
                    }
            } finally {
                // 새 키 만들기는 account.md 5.14절 — 네트워크마다 한 줄(3.5절)
                noKey.forEach { (network, stocks) ->
                    alert("BACKFILL_NO_KEY", "network=$network stocks=${stocks.size} first=${stocks.min()}")
                }
            }
        }

        // 새 네트워크 지갑은 재고에 있는, 그 네트워크에 맞는 키로만(vendor-differences.md 2.7절)
        private fun keyFor(stockNo: Long, network: String): FillStore.KeyRow? {
            val kind = wallets.bulkJobs(setOf(network)).single().keyKind
            return store.keys(stockNo).firstOrNull { it.kind == kind }
        }

        // 지갑이 있는 네트워크는 벤더를 부르지 않고 자산 행만(vendor-differences.md 2.7절) — 넣기 전에 만료 1분 전 경계
        private fun addAssets(stockNo: Long, network: String, symbols: List<String>): Boolean {
            haltUnlessCanCall()
            return write {
                val status = store.lockStock(stockNo)
                if (status in BACKFILL) store.insertAssets(stockNo, network, symbols)
                status in BACKFILL
            }
        }

        /**
         * 대상 하나를 만든다. 앞서 lease를 잡았을 때의 결과 없는 call 기록은 새로 보내지 않고 먼저 닫고(account.md 3.2절), 닫은 뒤에도
         * 재고를 쓸 수 있고 자원이 없으면(`ASSIGNED` 재고 — 3.3절) 새로 보낸다. 재고를 이어 쓸 수 있으면 true.
         */
        private fun make(make: Make): Boolean {
            val open = store.openCreate(make.stockNo, make.target.network)
            val alive = open == null || closeOpen(make, open)
            if (!alive || make.target.network in store.networks(make.stockNo)) return alive
            return create(make)
        }

        /**
         * 결과 없는 `CREATE`를 저장된 응답 기록으로 닫는다(account.md 3.2절) — 완료 검사를 통과하면 `DONE`, 429면 `FAILED`·재고
         * 그대로·60초 대기, 응답이 없거나 그 밖이면 `FAILED`(`PENDING`·`READY` 재고는 버림). 재고를 이어 쓸 수 있으면 true.
         */
        private fun closeOpen(make: Make, callId: Long): Boolean {
            val stored = store.lastResponse(callId)
            log.info(
                "closing CREATE without result call={} stock={} stored={}",
                callId,
                make.stockNo,
                stored?.httpStatus,
            )
            return when (val reply = stored?.let { wallets.readCreate(make.target, it) }) {
                is VendorReply.Done -> {
                    var alive = false
                    reflect(callId, null) { alive = saveWallet(make, callId, reply.value) }
                    alive
                }

                is VendorReply.RateLimited -> rateLimited(callId, null, null, true)

                is VendorReply.AlreadyExists -> failCreate(make, callId, null, "stored already exists")

                is VendorReply.Failed -> failCreate(make, callId, null, "stored ${reply.reason}")

                is VendorReply.NotSent, null -> failCreate(make, callId, null, "no stored response")
            }
        }

        /** 재고를 이어 쓸 수 있으면 true. */
        private fun create(make: Make): Boolean {
            val request = wallets.createRequest(make.target)
            haltUnlessCanCall()
            // 새 호출은 그 재고의 그때 상태를 보고 적는다(account.md 3.2절)
            val callId = write {
                val sendable = store.lockStock(make.stockNo) in make.states
                if (sendable) store.insertCreateCall(make.stockNo, make.target.network, request) else null
            } ?: return false
            return when (val reply = sendRecorded("CREATE call=$callId") { wallets.create(make.target, request) }) {
                is VendorReply.Done -> {
                    var alive = false
                    reflect(callId, reply.response) { alive = saveWallet(make, callId, reply.value) }
                    alive
                }

                is VendorReply.RateLimited -> rateLimited(callId, reply.response, reply.retryAfterSeconds, true)

                is VendorReply.AlreadyExists -> alreadyExists(make, callId, reply.response)

                is VendorReply.Failed -> failCreate(make, callId, reply.response, reply.reason)

                is VendorReply.NotSent -> notSent(reply, callId, create = true)
            }
        }

        // '이미 있음' — `PENDING`·`READY` 재고는 조회 없이 버리고, `ASSIGNED` 재고만 이번 lease 동안 한 번 조회(account.md 3.2·3.3절).
        // 버리지 않고 이어 쓰는 것은 `ASSIGNED` 재고뿐이다
        private fun alreadyExists(make: Make, callId: Long, response: VendorResponse): Boolean {
            val alive = failCreate(make, callId, response, "already exists")
            if (alive) existFind(make, callId, response)
            return alive
        }

        /**
         * '이미 있음' 뒤 조회(account.md 3.3절) — 끝까지 읽은 뒤에만 한 트랜잭션에 `EXIST_FIND` 호출 행·페이지마다 응답 행과,
         * 저장하는 조건을 통과하면 자원을 넣는다. 못 찾으면 경보만 — 다음 lease 때 만들기부터.
         */
        private fun existFind(make: Make, createCallId: Long, alreadyExists: VendorResponse) {
            val network = make.target.network
            val what = "stock=${make.stockNo} network=$network"
            val pages =
                readAllPages("EXIST_FIND", what) { wallets.existFindPage(make.target, alreadyExists, it) } ?: return
            val candidates = pages
                .flatMap { it.second }
                .filter { it.keyRef == make.target.keyRef && it.network == network }
                .distinctBy { it.ref }
            val request = wallets.existFindRequest(make.target, alreadyExists)
            val problem = write {
                val callId = store.insertFindCall(make.stockNo, network, createCallId, request)
                pages.forEach { (response, _) ->
                    store.insertResponse(callId, response.httpStatus, response.body, held.token)
                }
                saveFound(make, candidates)
            }
            if (problem != null) alert("EXIST_FIND_UNMATCHED", "$what $problem")
        }

        // 저장하는 조건 — 후보 딱 하나, 주소가 그 재고의 같은 형식 주소와 같음, 5.5절 주소 검사(account.md 3.3절). 못 넣은 까닭
        private fun saveFound(make: Make, candidates: List<VendorWallet>): String? {
            val network = make.target.network
            val status = store.lockStock(make.stockNo)
            if (status != ASSIGNED) return "stock $status"
            val wallet = candidates.singleOrNull() ?: return "candidates=${candidates.size}"
            val address = wallet.address?.let { WalletAddress.normalize(network, it) }
                ?: return "address=${wallet.address}"
            val sameFormat = store.networkAddresses(make.stockNo)
                .filterKeys { WalletAddress.sameFormat(it, network) }
                .values
            return when {
                sameFormat.isEmpty() -> "no same-format address"

                sameFormat.any { it != address } -> "address differs"

                store.walletTaken(network, address, wallet.ref) -> "wallet taken"

                else -> {
                    addWallet(make, status, wallet.ref, address)
                    null
                }
            }
        }

        // 지갑·자산 행, ASSIGNED 재고면 그 계정의 계정 주소도(account.md 3.5절 — 재고 행 잠금 아래)
        private fun addWallet(make: Make, status: String, ref: String, address: String) {
            val network = make.target.network
            store.insertWallet(make.stockNo, network, make.key.resourceId, ref, address)
            store.insertAssets(make.stockNo, network, make.assets)
            if (status == ASSIGNED) store.insertAccountAddress(make.stockNo, network, address)
        }

        /**
         * 완료 검사 — 주소 형식, 다른 재고 주소·지갑 id와 안 겹침(account.md 3.2절·5.5절). 지갑과 그 네트워크의 [Make.assets]를
         * 넣는다. 재고를 이어 쓸 수 있으면 true.
         */
        private fun saveWallet(make: Make, callId: Long, wallet: VendorWallet): Boolean {
            val network = make.target.network
            val status = store.lockStock(make.stockNo)
            val address = wallet.address?.let { WalletAddress.normalize(network, it) }
            val problem = when {
                status !in make.states -> "stock $status"
                address == null -> "address=${wallet.address}"
                store.walletTaken(network, address, wallet.ref) -> "wallet taken"
                else -> null
            }
            if (problem == null) {
                addWallet(make, status, wallet.ref, address!!)
                store.closeCall(callId, DONE)
                return true
            }
            store.closeCall(callId, FAILED)
            val discarded = store.discard(make.stockNo)
            alert("CREATE_REJECTED", "stock=${make.stockNo} call=$callId $problem")
            return !discarded && status in make.states
        }

        /** `FAILED`로 닫고 `PENDING`·`READY` 재고는 버린다(account.md 3.2절). 재고를 이어 쓸 수 있으면 true. */
        private fun failCreate(make: Make, callId: Long, response: VendorResponse?, reason: String): Boolean {
            var alive = false
            reflect(callId, response) {
                val status = store.lockStock(make.stockNo)
                store.closeCall(callId, FAILED)
                alive = !store.discard(make.stockNo) && status in make.states
            }
            alert("CREATE_FAILED", "stock=${make.stockNo} call=$callId reason=$reason")
            return alive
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
        const val READY = "READY"
        const val ASSIGNED = "ASSIGNED"
        val SECOND_STAGE = setOf(PENDING)
        val BACKFILL = setOf(READY, ASSIGNED)
        const val BULK_START = "BULK_START"
        const val BULK_FIND = "BULK_FIND"
        const val DONE = "DONE"
        const val FAILED = "FAILED"
    }
}
