package com.whatto.bcm.common.binding

import jakarta.persistence.Column
import jakarta.persistence.Entity
import jakarta.persistence.Id
import jakarta.persistence.Table
import org.hibernate.annotations.Immutable
import org.springframework.data.jpa.repository.JpaRepository
import org.springframework.jdbc.core.simple.JdbcClient
import java.time.Instant

/** 연결 환경 네 값(account.md 5.10절). */
internal data class ProviderBinding(
    val provider: String,
    val apiEnv: String,
    val tenantId: String,
    val networkMode: String,
)

internal interface ProviderBindings {
    /** 행이 없으면 처음 기록하고, 그 뒤 DB의 행을 읽어 돌려준다(동시에 처음 뜬 앱도 남은 한 행을 읽는다). */
    fun recordAndRead(binding: ProviderBinding): ProviderBinding
}

internal class DbProviderBindings(private val jdbc: JdbcClient, private val repository: ProviderBindingRepository) :
    ProviderBindings {
    override fun recordAndRead(binding: ProviderBinding): ProviderBinding {
        jdbc
            .sql(
                """
                INSERT INTO bcm_prvd_bndg_m (bndg_no, prvd_cd, api_env, vndr_tnnt_id, ntwk_mode_cd, frst_reg_dttm)
                VALUES (1, :provider, :apiEnv, :tenantId, :networkMode, now())
                ON CONFLICT (bndg_no) DO NOTHING
                """.trimIndent(),
            ).param("provider", binding.provider)
            .param("apiEnv", binding.apiEnv)
            .param("tenantId", binding.tenantId)
            .param("networkMode", binding.networkMode)
            .update()
        val row = repository.findById(BNDG_NO).orElseThrow()
        return ProviderBinding(row.prvdCd, row.apiEnv, row.vndrTnntId, row.ntwkModeCd)
    }

    private companion object {
        const val BNDG_NO: Short = 1
    }
}

// 이 앱은 읽기만 한다(lease 칼럼은 bcm-scheduler가 조건부 UPDATE로)
@Entity
@Immutable
@Table(name = "bcm_prvd_bndg_m")
internal class ProviderBindingEntity(
    @Id
    @Column(name = "bndg_no")
    val bndgNo: Short,
    @Column(name = "prvd_cd")
    val prvdCd: String,
    @Column(name = "api_env")
    val apiEnv: String,
    @Column(name = "vndr_tnnt_id")
    val vndrTnntId: String,
    @Column(name = "ntwk_mode_cd")
    val ntwkModeCd: String,
    @Column(name = "frst_reg_dttm")
    val frstRegDttm: Instant,
    @Column(name = "lease_tkn")
    val leaseTkn: String?,
    @Column(name = "lease_expr_dttm")
    val leaseExprDttm: Instant?,
)

internal interface ProviderBindingRepository : JpaRepository<ProviderBindingEntity, Short>
