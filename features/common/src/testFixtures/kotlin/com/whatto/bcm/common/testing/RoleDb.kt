package com.whatto.bcm.common.testing

import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.jdbc.datasource.DataSourceTransactionManager
import org.springframework.jdbc.datasource.SingleConnectionDataSource
import org.springframework.transaction.support.TransactionTemplate

/** 앱 역할로 붙은 연결 하나 — Spring 앱 없이 usecase를 만드는 시험용(한 스레드). 다 쓰면 [close]. */
class RoleDb(role: String) : AutoCloseable {
    private val source = SingleConnectionDataSource(
        TestDatabase.owner().also { c ->
            c.createStatement().use { it.execute("SET TIME ZONE 'UTC'; SET ROLE $role") }
        },
        true,
    )
    val jdbc: JdbcClient = JdbcClient.create(source)
    val tx = TransactionTemplate(DataSourceTransactionManager(source))

    override fun close() = source.destroy()
}
