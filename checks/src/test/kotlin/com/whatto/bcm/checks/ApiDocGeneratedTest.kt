package com.whatto.bcm.checks

import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import java.io.File
import java.nio.file.Files

/** API 문서 생성본은 명세로 생성기를 돌린 결과와 같아야 한다. 생성기가 멈추면(명세 문법·검사) 빌드도 멈춘다. */
class ApiDocGeneratedTest {
    private val root = File(System.getProperty("bcm.repoRoot") ?: error("bcm.repoRoot not set"))

    @Test
    fun `generated api docs match the specs`() {
        val out = Files.createTempDirectory("api-doc").toFile()
        try {
            val proc =
                ProcessBuilder("python3", "docs/api/tools/render_api_html.py", SHOW, "--out=${out.absolutePath}")
                    .directory(root)
                    .redirectErrorStream(true)
                    .start()
            val log = proc.inputStream.bufferedReader().readText()
            assertThat(
                proc.waitFor(),
            ).describedAs("API 문서 생성기가 멈췄다 — 명세 오류이거나 Python 3·PyYAML이 없다(docs/api/tools/README.md)\n$log").isZero()
            val stale = GENERATED.filter { (made, repo) ->
                !File(out, made).readBytes().contentEquals(File(root, repo).readBytes())
            }
            assertThat(stale).describedAs("생성본이 명세와 다르다 — 생성기로 다시 만들어 함께 커밋한다").isEmpty()
        } finally {
            out.deleteRecursively()
        }
    }

    private companion object {
        // docs/api/tools/README.md의 '지금 생성본' 명령과 같게
        const val SHOW = "--show=account,deposit,ledger,transfer,event"

        // 생성기 --out 폴더의 이름 → 저장소 경로(첫 화면은 llms-full.txt 전문을 담는다)
        val GENERATED =
            listOf("index.html", "flows.html", "api.md", "llms.txt", "llms-full.txt").map { it to "docs/api/$it" } +
                ("share-index.html" to "docs/share/index.html")
    }
}
