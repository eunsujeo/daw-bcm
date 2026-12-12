package com.whatto.bcm.common.testing

import java.sql.Connection
import java.sql.SQLException

/** DDL 권한·제약 시험용 SQL 도우미 — 앱 역할로 붙어 문장을 돌리고 SQLSTATE를 본다. */
object RoleSql {
    const val DENIED = "42501"
    const val CHECK = "23514"
    const val FK = "23503"
    const val UNIQUE = "23505"
    const val NOT_NULL = "23502"

    /** 앱 역할로 붙은 연결(자동 커밋) — 앱의 `SET ROLE`과 같다. */
    fun <T> asRole(role: String, block: (Connection) -> T): T = TestDatabase.owner().use { c ->
        c.exec("SET ROLE $role")
        block(c)
    }

    /** 표 소유자로 문장 하나. */
    fun owner(sql: String) = TestDatabase.owner().use { it.exec(sql) }

    fun Connection.exec(sql: String) {
        createStatement().use { it.execute(sql) }
    }

    /** 바뀐 행 수. */
    fun Connection.update(sql: String): Int = createStatement().use { it.executeUpdate(sql) }

    /** 첫 행 첫 칸(행이 없으면 null). */
    fun Connection.text(sql: String): String? = createStatement().use { s ->
        s.executeQuery(sql).use { rs -> if (rs.next()) rs.getString(1) else null }
    }

    /** 문장을 돌려 오류면 SQLSTATE, 되면 null. */
    fun Connection.sqlState(sql: String): String? = try {
        exec(sql)
        null
    } catch (e: SQLException) {
        e.sqlState
    }
}
