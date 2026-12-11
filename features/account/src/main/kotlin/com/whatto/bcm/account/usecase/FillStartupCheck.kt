package com.whatto.bcm.account.usecase

import com.whatto.bcm.account.port.BulkJob
import com.whatto.bcm.common.usecase.AssetKey
import com.whatto.bcm.common.usecase.StartupRefusedException
import java.time.Duration

/** 채우기 설정 기동 검사(account.md 3.1절 설정·한도) — `bcm-scheduler`만. 어긋나면 [StartupRefusedException]으로 뜨지 않는다. */
class FillStartupCheck internal constructor(
    private val p: FillProperties,
    private val composition: List<AssetKey>,
    private val bulkMaxCount: Int,
    private val bulkJobs: (Set<String>) -> List<BulkJob>,
) {
    fun run() {
        refuseIf(!p.fillCheckInterval.isPositive) { "채우기 확인 간격은 0보다 커야 한다: ${p.fillCheckInterval}" }
        refuseIf(p.fillTargetCount < 1) { "채우기 목표 수는 1 이상: ${p.fillTargetCount}" }
        refuseIf(p.fillRoundMax !in 1..bulkMaxCount) {
            "라운드 최대 수는 1 이상·벤더 bulk 상한 $bulkMaxCount 이하: ${p.fillRoundMax}"
        }
        refuseIf(p.fillStartPercent !in START_PERCENT) { "채우기 시작 비율은 $START_PERCENT%: ${p.fillStartPercent}" }
        // lease 만료 1분 전 규칙 — 진행 중 호출이 만료 전에 끝나게
        refuseIf(!p.vendorCallTimeout.isPositive || p.vendorCallTimeout >= ONE_MINUTE) {
            "벤더 호출 timeout은 0보다 크고 1분 미만: ${p.vendorCallTimeout}"
        }
        val unknown = composition.map { it.network }.distinct().filterNot(WalletAddress::supports)
        refuseIf(unknown.isNotEmpty()) { "주소 형식을 모르는 네트워크가 설정 composition에 있다: $unknown" }
        // 어댑터가 모르는 네트워크는 기동 뒤 채우기마다 실패하므로 여기서 거절
        val notMapped = runCatching { bulkJobs(composition.map { it.network }.toSet()) }.exceptionOrNull()
        refuseIf(notMapped != null) {
            "벤더 어댑터가 모르는 네트워크가 설정 composition에 있다: ${notMapped?.let { it.message ?: it.toString() }}"
        }
    }

    private inline fun refuseIf(refused: Boolean, message: () -> String) {
        if (refused) throw StartupRefusedException(message())
    }

    private companion object {
        val START_PERCENT = 10..30
        val ONE_MINUTE: Duration = Duration.ofMinutes(1)
    }
}
