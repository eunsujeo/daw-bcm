package com.whatto.bcm.ledger.testing

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.common.usecase.Ids
import java.sql.Connection
import java.util.UUID

/** 원장 시험 자료 — 표 소유자로 계정 주소를 넣고, 원장 표를 읽고 비운다. */
object LedgerTestData {
    data class Address(val accountId: String, val network: String, val address: String)

    /** [purpose] 용도의 계정 하나와 그 계정의 [network] 주소 하나(재고·자원 행 포함). */
    fun address(network: String = "ETHEREUM_SEPOLIA", purpose: String = "CUSTOMER_DEPOSIT"): Address =
        TestDatabase.owner().use { c ->
            val type = if (purpose == "CUSTOMER_DEPOSIT") "CUSTOMER" else "BANK"
            val account = Ids.next("acc")
            val address =
                if (network.startsWith("SOLANA")) {
                    UUID.randomUUID().toString().replace("-", "").take(32) + "So1"
                } else {
                    "0x" + UUID.randomUUID().toString().replace("-", "") + "00000000"
                }
            c.exec(
                "INSERT INTO bcm_acnt_m (acnt_id, acnt_typ_cd, ext_acnt_id, acnt_pps_cd, frst_reg_dttm) " +
                    "VALUES ('$account', '$type', 'ref-${UUID.randomUUID()}', '$purpose', now())",
            )
            val round = c.long(
                "INSERT INTO bcm_stck_rnd_m (prvd_cd, frst_reg_dttm) VALUES ('local', now()) RETURNING rnd_no",
            )
            val stock = c.long(
                "INSERT INTO bcm_stck_m (prvd_cd, stck_stcd, rnd_no, rnd_seq, frst_reg_dttm, chng_dttm, rdy_dttm) " +
                    "VALUES ('local', 'ASSIGNED', $round, 0, now(), now(), now()) RETURNING stck_no",
            )
            val resource = c.long(
                "INSERT INTO bcm_acnt_rsrc_m (stck_no, rsrc_knd_cd, vndr_ref, frst_reg_dttm) " +
                    "VALUES ($stock, 'WALLET_KEY', 'key-${UUID.randomUUID()}', now()) RETURNING rsrc_id",
            )
            c.exec(
                "INSERT INTO bcm_ntwk_rsrc_m (stck_no, ntwk_cd, acnt_rsrc_id, vndr_ref, wllt_addr, frst_reg_dttm) " +
                    "VALUES ($stock, '$network', $resource, 'wa-${UUID.randomUUID()}', '$address', now())",
            )
            c.exec(
                "INSERT INTO bcm_acnt_addr_m (acnt_id, ntwk_cd, wllt_addr, stck_no, frst_reg_dttm) " +
                    "VALUES ('$account', '$network', '$address', $stock, now())",
            )
            Address(account, network, address)
        }

    /** 표 소유자로 잔고 행 하나를 넣는다(앱 역할로 쓰지 않는 조회 시험용). */
    fun balance(at: Address, symbol: String, amount: String) = TestDatabase.owner().use {
        it.exec(
            "INSERT INTO bcm_addr_bal_m (ntwk_cd, wllt_addr, tkn_smbl, bal_amt) " +
                "VALUES ('${at.network}', '${at.address}', '$symbol', $amount)",
        )
    }

    /** 원장 표 둘을 비운다(표 소유자 — 앱 역할은 지우지 못함). */
    fun clear() = TestDatabase.owner().use { it.exec("TRUNCATE bcm_addr_bal_l, bcm_addr_bal_m") }

    /** 표 소유자로 읽은 행들 — 칸마다 텍스트, 공백으로 이음. */
    fun rows(sql: String): List<String> = TestDatabase.owner().use { c ->
        c.createStatement().executeQuery(sql).use { rs ->
            val n = rs.metaData.columnCount
            buildList { while (rs.next()) add((1..n).joinToString(" ") { rs.getString(it) ?: "null" }) }
        }
    }

    private fun Connection.exec(sql: String) {
        createStatement().use { it.execute(sql) }
    }

    private fun Connection.long(sql: String): Long = createStatement().use { s ->
        s.executeQuery(sql).use { rs ->
            rs.next()
            rs.getLong(1)
        }
    }
}
