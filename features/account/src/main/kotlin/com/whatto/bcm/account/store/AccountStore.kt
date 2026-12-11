package com.whatto.bcm.account.store

import com.whatto.bcm.account.usecase.Account
import jakarta.persistence.Column
import jakarta.persistence.Entity
import jakarta.persistence.Id
import jakarta.persistence.Table
import org.hibernate.annotations.Immutable
import org.springframework.data.jpa.repository.JpaRepository
import org.springframework.jdbc.core.simple.JdbcClient
import java.sql.ResultSet

/** 계정 표(`bcm_acnt_m`, account.md 5.1절). 넣기는 멱등 INSERT, id로 읽기는 JPA. */
internal class AccountStore(private val jdbc: JdbcClient, private val repository: AccountRepository) {
    /** 같은 ref가 없으면 넣고 true, 있으면 건너뛰고 false. */
    fun insertIfAbsent(account: Account): Boolean = jdbc
        .sql(
            """
                INSERT INTO bcm_acnt_m (acnt_id, acnt_typ_cd, ext_acnt_id, acnt_pps_cd, frst_reg_dttm)
                VALUES (:accountId, :accountType, :externalAccountId, :purpose, now())
                ON CONFLICT (ext_acnt_id) DO NOTHING
            """.trimIndent(),
        ).param("accountId", account.accountId)
        .param("accountType", account.accountType)
        .param("externalAccountId", account.externalAccountId)
        .param("purpose", account.purpose)
        .update() == 1

    fun findByExternalAccountId(externalAccountId: String): Account? = jdbc
        .sql("$SELECT WHERE ext_acnt_id = :externalAccountId")
        .param("externalAccountId", externalAccountId)
        .query(::row)
        .optional()
        .orElse(null)

    fun findById(accountId: String): Account? =
        repository.findById(accountId).map { Account(it.acntId, it.acntTypCd, it.extAcntId, it.acntPpsCd) }.orElse(null)

    fun listBank(purpose: String?): List<Account> = jdbc
        .sql(
            "$SELECT WHERE acnt_typ_cd = 'BANK' " +
                "AND (CAST(:purpose AS VARCHAR) IS NULL OR acnt_pps_cd = :purpose) ORDER BY acnt_id",
        )
        .param("purpose", purpose)
        .query(::row)
        .list()

    private fun row(rs: ResultSet, @Suppress("UNUSED_PARAMETER") rowNum: Int) = Account(
        rs.getString("account_id"),
        rs.getString("account_type"),
        rs.getString("external_account_id"),
        rs.getString("purpose"),
    )

    private companion object {
        const val SELECT =
            "SELECT acnt_id AS account_id, acnt_typ_cd AS account_type, ext_acnt_id AS external_account_id, " +
                "acnt_pps_cd AS purpose FROM bcm_acnt_m"
    }
}

@Entity
@Immutable
@Table(name = "bcm_acnt_m")
internal class AccountEntity(
    @Id
    @Column(name = "acnt_id")
    val acntId: String,
    @Column(name = "acnt_typ_cd")
    val acntTypCd: String,
    @Column(name = "ext_acnt_id")
    val extAcntId: String,
    @Column(name = "acnt_pps_cd")
    val acntPpsCd: String,
)

internal interface AccountRepository : JpaRepository<AccountEntity, String>
