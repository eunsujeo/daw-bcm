package com.whatto.bcm.ledger

import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.ledger.testing.LedgerTestData
import org.assertj.core.api.Assertions.assertThat
import org.assertj.core.api.Assertions.assertThatThrownBy
import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import java.sql.Connection
import java.sql.SQLException

/** 원장 표 DDL(sql/ddl/03_ledger.sql)의 키·FK·권한·금액 타입 — ledger.md 4.1·4.2절. */
class LedgerDdlTest {
    private lateinit var address: LedgerTestData.Address

    @BeforeEach
    fun seed() {
        LedgerTestData.clear()
        address = LedgerTestData.address()
    }

    @Test
    fun `executor·relay는 잔고를 넣고 더하고 내역을 넣는다 — 내역 읽기·바꾸기·지우기와 잔고 지우기·키 바꾸기는 거절`() {
        for (role in listOf("bcm_executor", "bcm_relay")) {
            LedgerTestData.clear()
            as_(role) { c ->
                val after = c.text(add(10))
                val again = c.text(add(5))
                c.exec(line("dep_ddl", 0, "DEPOSIT_FINALIZED", "15"))

                assertThat(after).describedAs(role).isEqualTo("10")
                assertThat(again).describedAs(role).isEqualTo("15")
                listOf(
                    "SELECT * FROM bcm_addr_bal_l",
                    "UPDATE bcm_addr_bal_l SET dlt_amt = 0",
                    "DELETE FROM bcm_addr_bal_l",
                    "DELETE FROM bcm_addr_bal_m",
                    "UPDATE bcm_addr_bal_m SET ntwk_cd = 'BASE_SEPOLIA'",
                    "UPDATE bcm_addr_bal_m SET wllt_addr = 'x'",
                    "UPDATE bcm_addr_bal_m SET tkn_smbl = 'KRWK'",
                ).forEach { assertThat(c.sqlState(it)).describedAs("$role: $it").isEqualTo(DENIED) }
            }
        }
    }

    @Test
    fun `api는 잔고 읽기만, scheduler는 원장 표 권한이 없다`() {
        as_("bcm_api") { c ->
            assertThat(c.sqlState("SELECT bal_amt FROM bcm_addr_bal_m")).isNull()
            assertThat(c.sqlState("INSERT INTO bcm_addr_bal_m VALUES (${key()}, 1)")).isEqualTo(DENIED)
            assertThat(c.sqlState("UPDATE bcm_addr_bal_m SET bal_amt = 0")).isEqualTo(DENIED)
            assertThat(c.sqlState("DELETE FROM bcm_addr_bal_m")).isEqualTo(DENIED)
            assertThat(c.sqlState("SELECT * FROM bcm_addr_bal_l")).isEqualTo(DENIED)
            assertThat(c.sqlState(line("dep_api", 0, "DEPOSIT_FINALIZED", "1"))).isEqualTo(DENIED)
        }
        as_("bcm_scheduler") { c ->
            assertThat(c.sqlState("SELECT bal_amt FROM bcm_addr_bal_m")).isEqualTo(DENIED)
            assertThat(c.sqlState("SELECT * FROM bcm_addr_bal_l")).isEqualTo(DENIED)
            assertThat(c.sqlState(line("dep_sch", 0, "DEPOSIT_FINALIZED", "1"))).isEqualTo(DENIED)
        }
    }

    @Test
    fun `계정 주소가 아닌 잔고·잔고 행이 없는 내역·같은 (BCTX id, 레그, 사유)는 거절`() {
        as_("bcm_executor") { c ->
            val outside = "'${address.network}', '0x00000000000000000000000000000000000000ff', 'USDC'"
            assertThat(c.sqlState("INSERT INTO bcm_addr_bal_m VALUES ($outside, 1)")).isEqualTo(FK)
            // 같은 주소 문자열이라도 다른 네트워크면 계정 주소가 아니다
            assertThat(
                c.sqlState("INSERT INTO bcm_addr_bal_m VALUES ('BASE_SEPOLIA', '${address.address}', 'USDC', 1)"),
            )
                .isEqualTo(FK)
            assertThat(c.sqlState(line("dep_nobal", 0, "DEPOSIT_FINALIZED", "1"))).isEqualTo(FK)

            c.exec("INSERT INTO bcm_addr_bal_m VALUES (${key()}, 0)")
            c.exec(line("trf_pk", 0, "INTERNAL_FINALIZED_OUT", "-1"))
            c.exec(line("trf_pk", 0, "INTERNAL_FINALIZED_IN", "1"))
            assertThat(c.sqlState(line("trf_pk", 0, "INTERNAL_FINALIZED_IN", "1"))).isEqualTo(UNIQUE)
        }
    }

    @Test
    fun `금액은 넣은 실제 값 그대로 — 소수 자리·음수·큰 값`() {
        val values = listOf("10.5", "11.00", "-3", "0.000001", "123456789012345678.123456789012345678")
        as_("bcm_relay") { c ->
            c.exec("INSERT INTO bcm_addr_bal_m VALUES (${key()}, 0)")
            values.forEachIndexed { i, v -> c.exec(line("dep_num$i", 0, "DEPOSIT_FINALIZED", v)) }
        }

        val stored = LedgerTestData.rows("SELECT dlt_amt FROM bcm_addr_bal_l ORDER BY bctx_id")
        val sum = LedgerTestData.rows("SELECT sum(dlt_amt) FROM bcm_addr_bal_l").single()

        assertThat(stored).containsExactlyElementsOf(values)
        assertThat(sum).isEqualTo("123456789012345696.623457789012345678")
    }

    /** 원장 쓰기의 잔고 더하기와 같은 꼴 — 없으면 넣고 있으면 더한다. */
    private fun add(amount: Int) =
        "INSERT INTO bcm_addr_bal_m (ntwk_cd, wllt_addr, tkn_smbl, bal_amt) VALUES (${key()}, $amount) " +
            "ON CONFLICT (ntwk_cd, wllt_addr, tkn_smbl) DO UPDATE SET bal_amt = bcm_addr_bal_m.bal_amt + $amount " +
            "RETURNING bal_amt"

    private fun key() = "'${address.network}', '${address.address}', 'USDC'"

    private fun line(bctx: String, leg: Int, reason: String, amount: String) =
        "INSERT INTO bcm_addr_bal_l (bctx_id, leg_no, rsn_cd, ntwk_cd, wllt_addr, tkn_smbl, dlt_amt, frst_reg_dttm) " +
            "VALUES ('$bctx', $leg, '$reason', ${key()}, $amount, now())"

    /** 앱 역할로 붙은 연결(자동 커밋) — 앱의 `SET ROLE`과 같다. */
    private fun as_(role: String, block: (Connection) -> Unit) = TestDatabase.owner().use { c ->
        c.exec("SET ROLE $role")
        block(c)
    }

    private fun Connection.exec(sql: String) {
        createStatement().use { it.execute(sql) }
    }

    private fun Connection.text(sql: String): String = createStatement().use { s ->
        s.executeQuery(sql).use { rs ->
            rs.next()
            rs.getString(1)
        }
    }

    /** 문장을 돌려 오류면 SQLSTATE, 되면 null. */
    private fun Connection.sqlState(sql: String): String? = try {
        exec(sql)
        null
    } catch (e: SQLException) {
        e.sqlState
    }

    private companion object {
        const val DENIED = "42501"
        const val FK = "23503"
        const val UNIQUE = "23505"
    }
}
