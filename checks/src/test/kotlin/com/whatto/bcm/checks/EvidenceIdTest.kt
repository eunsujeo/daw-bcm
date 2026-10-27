package com.whatto.bcm.checks

import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.yaml.snakeyaml.Yaml
import java.io.File

/** 벤더 근거 ID는 docs/vendor/evidence.yaml에 등록된 것만, 줄이지 않고 쓴다. */
class EvidenceIdTest {
    private val root = File(System.getProperty("bcm.repoRoot") ?: error("bcm.repoRoot not set"))

    @Suppress("UNCHECKED_CAST")
    private val entries: List<Map<String, Any?>> =
        Yaml().load<List<Map<String, Any?>>>(File(root, "docs/vendor/evidence.yaml").readText())

    private val registered = entries.map { it["id"].toString() }.toSet()

    @Test
    fun `every entry has id, claim, source, checked and ids are unique`() {
        val missing =
            entries.flatMap { e ->
                listOf("id", "claim", "source", "checked").filter { e[it] == null }.map { "${e["id"]}: $it 없음" }
            }
        val duplicated = entries.groupBy { it["id"] }.filterValues { it.size > 1 }.keys
        assertThat(missing).describedAs("evidence.yaml 항목에 필수 칸이 없다").isEmpty()
        assertThat(duplicated).describedAs("evidence.yaml에 같은 id가 둘 이상").isEmpty()
    }

    @Test
    fun `every evidence id in the repository is registered`() {
        val unknown =
            scanned().flatMap { f ->
                ID.findAll(f.readText()).map { it.value }.filter { it !in registered }.map { "${rel(f)}: $it" }
            }
        assertThat(unknown)
            .describedAs("등록되지 않은 근거 ID — evidence.yaml에 등록하거나 지운다. 새 ID는 등록 제안부터")
            .isEmpty()
    }

    @Test
    fun `evidence ids are written in full`() {
        val shortened = scanned().flatMap { f -> SHORTHAND.findAll(f.readText()).map { "${rel(f)}: ${it.value}" } }
        assertThat(shortened).describedAs("근거 ID를 줄여 쓰지 않는다 — 예: DFNS-WH-04·DFNS-WH-05").isEmpty()
    }

    private fun scanned() = root
        .walkTopDown()
        .onEnter { it.name !in SKIP_DIRS }
        .filter { it.isFile && it.extension in TEXT }
        .toList()

    private fun rel(f: File) = f.relativeTo(root).invariantSeparatorsPath

    private companion object {
        // 대문자 접두 + 대문자 조각 하나 이상 + 두 자리 번호. 문의 번호(DQ-40) 같은 조각 없는 번호는 걸리지 않는다
        val ID = Regex("""\b[A-Z][A-Z0-9]*(?:-[A-Z]+)+-\d{2}\b""")
        val SHORTHAND = Regex("""\b[A-Z][A-Z0-9]*(?:-[A-Z]+)+-\d{2}(?:[·/,~][0-9]{2}\b)+""")
        val SKIP_DIRS = setOf("build", ".gradle", ".git", ".kotlin", ".idea")
        val TEXT = setOf("kt", "kts", "md", "yaml", "yml", "toml", "sql", "html", "txt", "sh", "json", "properties")
    }
}
