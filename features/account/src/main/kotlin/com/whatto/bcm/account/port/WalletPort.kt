package com.whatto.bcm.account.port

/**
 * 재고 채우기의 벤더 호출(account.md 3.1~3.3절) — `provider-account`가 구현한다.
 * 적어 두는 호출은 요청 바이트를 먼저 받아 커밋한 뒤 그 바이트로 보낸다. 벤더마다 다른 모양은 vendor-differences.md 2절.
 */
interface WalletPort {
    /** bulk 한 번에 만들 수 있는 최대 수 — 라운드 최대 수의 기동 검사(account.md 3.1절 설정·한도). */
    val bulkMaxCount: Int

    /** 설정 composition의 네트워크로 1단계 job들을 정한다(vendor-differences.md 2.1·2.10절). 모르는 네트워크면 예외. */
    fun bulkJobs(networks: Set<String>): List<BulkJob>

    /** `BULK_START` 요청 바이트 — 같은 값이면 늘 같은 바이트. */
    fun bulkStartRequest(target: BulkStartTarget): ByteArray

    /** 저장한 요청을 보낸다. 값은 job id. 다른 대상을 위해 준비한 요청이면 보내지 않고 예외. */
    fun startBulk(target: BulkStartTarget, request: ByteArray): VendorReply<String>

    /**
     * 저장된 `BULK_START` 응답 기록을 [startBulk]와 같이 읽는다(account.md 3.1절 — lease를 잃은 실행자가 받은 job id).
     * 응답 기록에는 `Retry-After`가 없어 429면 null.
     */
    fun readBulkStart(response: VendorResponse): VendorReply<String>

    /** job 상태(기록하지 않는 조회). */
    fun bulkStatus(jobId: String): VendorReply<BulkStatus>

    /** `BULK_FIND` 호출 행의 요청 바이트(첫 페이지 요청). */
    fun bulkWalletsRequest(jobId: String): ByteArray

    /** job 지갑 목록 한 페이지. [pageToken]이 null이면 첫 페이지. */
    fun bulkWalletsPage(jobId: String, pageToken: String?): VendorReply<WalletPage>

    /** 2단계 `CREATE` 요청 바이트 — 같은 값이면 늘 같은 바이트. */
    fun createRequest(target: CreateTarget): ByteArray

    /** 저장한 요청을 보낸다. 완료 검사의 벤더 몫까지 본 값만 [VendorReply.Done]. 다른 대상의 요청이면 보내지 않고 예외. */
    fun create(target: CreateTarget, request: ByteArray): VendorReply<VendorWallet>

    /** 저장된 `CREATE` 응답 기록을 [create]와 같이 읽는다(account.md 3.2절 결과 없는 call 기록). 429면 `Retry-After` null. */
    fun readCreate(target: CreateTarget, response: VendorResponse): VendorReply<VendorWallet>

    /** '이미 있음' 뒤 조회 `EXIST_FIND` 호출 행의 요청 바이트(첫 페이지 요청, account.md 3.3절). */
    fun existFindRequest(target: CreateTarget, alreadyExists: VendorResponse): ByteArray

    /**
     * [target]을 찾는 조회 한 페이지 — [pageToken]이 null이면 첫 페이지, [alreadyExists]는 그 대상이 받은 '이미 있음' 응답.
     * 조회 범위(지갑 하나·목록)는 벤더마다 다르고(vendor-differences.md 2.6절) 키·네트워크로 거르는 것은 부르는 쪽이다.
     */
    fun existFindPage(target: CreateTarget, alreadyExists: VendorResponse, pageToken: String?): VendorReply<WalletPage>
}

/**
 * 1단계 job 하나. [kind]는 `bcm_stck_bat_m.bat_knd_cd`, [keyKind]는 만든 키의 `bcm_acnt_rsrc_m.rsrc_knd_cd`,
 * [network]는 bulk로 만드는 지갑의 네트워크, [keyReuseNetworks]는 그 키로 2단계에서 만드는 네트워크,
 * [nameTag]는 이름 접두어 `bcm-r{rnd_no}-{nameTag}-`의 칸(vendor-differences.md 2.10절).
 */
data class BulkJob(
    val kind: String,
    val keyKind: String,
    val network: String,
    val keyReuseNetworks: List<String>,
    val nameTag: String,
)

data class BulkStartTarget(val job: BulkJob, val count: Int, val namePrefix: String)

/** [keyRef]는 키 자원의 벤더 id(`bcm_acnt_rsrc_m.vndr_ref`), [network]는 만들 지갑의 네트워크. */
data class CreateTarget(val keyRef: String, val network: String)

data class BulkStatus(val state: BulkState, val masterKeyRef: String?, val vendorStatus: String)

enum class BulkState {
    /** 아직 도는 중 — 다음 주기에 다시 본다. */
    RUNNING,

    /** 정상 완료 — 지갑 목록을 읽는다. */
    COMPLETED,

    /** 실패·부분 완료로 끝남 — 만들어진 것만 맞추고 경보(vendor-differences.md 2.3절). */
    INCOMPLETE,

    /** 모르는 상태 — 판단하지 않고 경보. */
    UNKNOWN,
}

data class WalletPage(val wallets: List<VendorWallet>, val nextPageToken: String?)

/** 벤더가 돌려준 지갑. [address]·[name]은 벤더가 늘 주지는 않는다 — 판단은 부르는 쪽. 벤더 상태 칸은 싣지 않는다. */
data class VendorWallet(
    val ref: String,
    val keyRef: String,
    val network: String,
    val address: String?,
    val name: String?,
)

/** 받은 응답 원문 — 응답 기록(`bcm_vndr_rsp_l`)에 그대로 남긴다. */
class VendorResponse(val httpStatus: Int, val body: ByteArray)

sealed interface VendorReply<out T> {
    data class Done<T>(val response: VendorResponse, val value: T) : VendorReply<T>

    /** 한도 초과(429). [retryAfterSeconds]는 모르면 null(account.md 3.2절 — 60초). */
    data class RateLimited(val response: VendorResponse, val retryAfterSeconds: Long?) : VendorReply<Nothing>

    /** 같은 대상이 이미 있어 거절(vendor-differences.md 2.5절) — `CREATE`에만. */
    data class AlreadyExists(val response: VendorResponse) : VendorReply<Nothing>

    /** 그 밖 — 거절·응답 이상·완료 검사 실패. [response]가 null이면 보냈는지 모르고 응답도 없다. */
    data class Failed(val response: VendorResponse?, val reason: String) : VendorReply<Nothing>

    /**
     * 요청을 보내지 않은 것이 확실하다(벤더 인증 단계에서 멈춤·보내기 전 시간 초과) — 응답 기록에 남길 원문이 없고,
     * 같은 요청을 다시 보내도 벤더 쪽에 둘이 생기지 않는다. [rateLimited]면 인증 단계의 한도 초과(429)라
     * [retryAfterSeconds](모르면 null)만큼 기다린다.
     */
    data class NotSent(val reason: String, val rateLimited: Boolean, val retryAfterSeconds: Long?) :
        VendorReply<Nothing>
}
