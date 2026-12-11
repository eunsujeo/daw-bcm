package com.whatto.bcm.common.testing

import org.springframework.boot.test.context.TestConfiguration
import org.springframework.boot.testcontainers.service.connection.ServiceConnection
import org.springframework.context.annotation.Bean
import org.testcontainers.postgresql.PostgreSQLContainer
import org.testcontainers.utility.DockerImageName
import org.testcontainers.utility.MountableFile
import java.nio.file.Files
import java.nio.file.Path
import java.sql.Connection
import java.sql.DriverManager

/** 시험 DB — compose.yaml의 이미지 태그로 띄우고 sql/ddl을 initdb로 적용한다. 앱은 표 소유자로 붙은 뒤 앱 역할로(`SET ROLE`). */
@TestConfiguration(proxyBeanMethods = false)
class TestDatabase {
    @Bean
    @ServiceConnection
    fun postgres(): PostgreSQLContainer = CONTAINER

    companion object {
        private const val OWNER = "bcm"
        private const val PASSWORD = "bcm-test"

        val CONTAINER: PostgreSQLContainer by lazy {
            val root = Path.of(System.getProperty("bcm.repoRoot"))
            val image =
                Regex(
                    """image:\s*(postgres:\S+)""",
                ).find(Files.readString(root.resolve("compose.yaml")))?.groupValues?.get(1)
                    ?: error("compose.yaml에 postgres 이미지가 없다")
            val container =
                PostgreSQLContainer(DockerImageName.parse(image))
                    .withDatabaseName("bcm")
                    .withUsername(OWNER)
                    .withPassword(PASSWORD)
            Files.list(root.resolve("sql/ddl")).use { files ->
                files.filter { it.toString().endsWith(".sql") }.forEach {
                    container.withCopyFileToContainer(
                        MountableFile.forHostPath(it),
                        "/docker-entrypoint-initdb.d/${it.fileName}",
                    )
                }
            }
            container.also { it.start() }
        }

        /** 시험 자료를 넣는 표 소유자 연결(앱 역할 권한 밖). */
        fun owner(): Connection = DriverManager.getConnection(CONTAINER.jdbcUrl, OWNER, PASSWORD)

        /** [SETTINGS]의 연결 환경 행을 표 소유자로 넣는다(이미 있으면 그대로). */
        fun recordBinding() {
            val s = SETTINGS
            owner().use { c ->
                c
                    .prepareStatement(
                        """
                        INSERT INTO bcm_prvd_bndg_m (bndg_no, prvd_cd, api_env, vndr_tnnt_id, ntwk_mode_cd, frst_reg_dttm)
                        VALUES (1, ?, ?, ?, ?, now()) ON CONFLICT DO NOTHING
                        """.trimIndent(),
                    ).apply {
                        setString(1, s.getValue("bcm.provider"))
                        setString(2, s.getValue("bcm.api-env"))
                        setString(3, s.getValue("bcm.tenant-id"))
                        setString(4, s.getValue("bcm.network-mode"))
                    }.executeUpdate()
            }
        }

        /** 이 시험 DB로 앱을 띄울 명령줄 인자 — [SETTINGS]에 [overrides]를 덮는다. */
        fun startArgs(overrides: Map<String, String>): Array<String> = (
            SETTINGS + overrides +
                mapOf(
                    "spring.datasource.url" to CONTAINER.jdbcUrl,
                    "spring.datasource.username" to CONTAINER.username,
                    "spring.datasource.password" to CONTAINER.password,
                )
            ).map { (k, v) -> "--$k=$v" }
            .toTypedArray()

        /** 시험이 함께 쓰는 배포 설정 — 연결 환경 행은 DB에 하나뿐이라 값이 같아야 한다. */
        val SETTINGS =
            mapOf(
                "bcm.provider" to "local",
                "bcm.api-env" to "http://localhost:18080",
                "bcm.tenant-id" to "local-test-01",
                "bcm.network-mode" to "testnet",
                "bcm.composition[0].network" to "ETHEREUM_SEPOLIA",
                "bcm.composition[0].symbol" to "USDC",
                "bcm.composition[1].network" to "SOLANA_DEVNET",
                "bcm.composition[1].symbol" to "USDC",
            )
    }
}
