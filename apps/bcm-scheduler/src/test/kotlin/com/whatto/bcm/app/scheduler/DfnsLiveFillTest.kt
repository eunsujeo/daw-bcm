package com.whatto.bcm.app.scheduler

import co.dfns.sdk.auth.KeySigner
import com.whatto.bcm.account.port.WalletPort
import com.whatto.bcm.common.testing.TestDatabase
import com.whatto.bcm.provider.account.dfns.DfnsWalletPort
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.context.TestConfiguration
import org.springframework.context.annotation.Bean
import org.springframework.context.annotation.Import
import org.springframework.context.annotation.Primary
import org.springframework.test.context.DynamicPropertyRegistry
import org.springframework.test.context.DynamicPropertySource
import java.nio.file.Files
import java.nio.file.Path
import java.time.Duration
import java.util.Base64

/**
 * Dfns sandbox 실호출로 한 라운드(재고 2)를 `READY`까지 — 사용자 지시 때만 돈다(`BCM_DFNS_LIVE_OUT`).
 * Dfns 기동은 아직 거절이라 설정은 `local`로 띄우고 어댑터만 바꿔 끼운다. 비밀 값은 환경 변수로만 받는다.
 */
@SpringBootTest
@Import(TestDatabase::class, DfnsLiveFillTest.Vendor::class)
@EnabledIfEnvironmentVariable(named = "BCM_DFNS_LIVE_OUT", matches = ".+")
class DfnsLiveFillTest(@Autowired private val runner: StockFillRunner) {
    @TestConfiguration(proxyBeanMethods = false)
    class Vendor {
        @Bean
        @Primary
        fun liveWalletPort(): WalletPort {
            val env = System.getenv()
            val pem = Files.readString(Path.of(env.getValue("BCM_DFNS_LIVE_KEY_PATH")))
            val der = Base64.getMimeDecoder().decode(pem.lines().filterNot { it.startsWith("-----") }.joinToString(""))
            // sandbox 서비스 계정 자격 증명은 RSA(PKCS#8)
            val signer = KeySigner.fromRsaPrivateKey(env.getValue("BCM_DFNS_LIVE_CREDENTIAL_ID"), der)
            return DfnsWalletPort(
                env.getValue("BCM_DFNS_LIVE_BASE_URL"),
                env.getValue("BCM_DFNS_LIVE_AUTH_TOKEN"),
                signer,
                Duration.ofSeconds(30),
            )
        }
    }

    @Test
    fun `Dfns sandbox — bulk 둘·목록·Base 만들기로 READY`() {
        Db.emptyFill()
        val deadline = System.nanoTime() + Duration.ofMinutes(10).toNanos()
        do {
            runner.run()
            if (Db.count("SELECT count(*) FROM bcm_stck_m WHERE stck_stcd <> 'READY'") == 0L &&
                Db.count("SELECT count(*) FROM bcm_stck_m") > 0
            ) {
                break
            }
            Thread.sleep(5_000)
        } while (System.nanoTime() < deadline)
        dump(Path.of(System.getenv("BCM_DFNS_LIVE_OUT")))
        assertThat(Db.strings("SELECT stck_stcd FROM bcm_stck_m")).containsOnly("READY").hasSize(2)
    }

    // 원 응답·표 상태를 저장소 밖에 남긴다
    private fun dump(out: Path) {
        Files.createDirectories(out)
        val tables =
            mapOf(
                "calls" to
                    """
                    SELECT json_agg(json_build_object('call_id', call_id, 'kind', call_knd_cd, 'network', ntwk_cd,
                      'stck_no', stck_no, 'bat_id', bat_id, 'request', convert_from(req_body, 'UTF8'),
                      'req_dttm', req_dttm, 'result', rslt_dvcd) ORDER BY call_id)::jsonb FROM bcm_vndr_call_l
                    """.trimIndent(),
                "responses" to
                    """
                    SELECT json_agg(json_build_object('rsp_id', rsp_id, 'call_id', call_id, 'http_status', http_status,
                      'body', convert_from(rsp_body, 'UTF8'), 'rcv_dttm', rcv_dttm) ORDER BY rsp_id)::jsonb
                    FROM bcm_vndr_rsp_l
                    """.trimIndent(),
                "stocks" to "SELECT json_agg(t ORDER BY stck_no)::jsonb FROM bcm_stck_m t",
                "batches" to "SELECT json_agg(t ORDER BY bat_id)::jsonb FROM bcm_stck_bat_m t",
                "account_resources" to "SELECT json_agg(t)::jsonb FROM bcm_acnt_rsrc_m t",
                "network_resources" to "SELECT json_agg(t)::jsonb FROM bcm_ntwk_rsrc_m t",
                "public_assets" to "SELECT json_agg(t)::jsonb FROM bcm_pblc_ast_m t",
            )
        tables.forEach { (name, sql) ->
            val json = Db.strings("SELECT jsonb_pretty(coalesce(($sql)::jsonb, '[]'))").single()
            Files.writeString(out.resolve("$name.json"), json)
        }
    }

    companion object {
        @JvmStatic
        @DynamicPropertySource
        fun settings(registry: DynamicPropertyRegistry) {
            Db.fillSettings(registry)
            // 호출 양 최소 — 재고 2(bulk 네트워크마다 count 2, Base 만들기 2)
            registry.add("bcm.fill-target-count") { "2" }
            registry.add("bcm.fill-round-max") { "2" }
            registry.add("bcm.fill-start-percent") { "30" }
        }
    }
}
