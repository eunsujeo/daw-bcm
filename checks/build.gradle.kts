// 저장소 전체를 보는 빌드 검사(시험만). 앱 코드는 이 모듈을 쓰지 않는다
dependencies {
    "testImplementation"("org.yaml:snakeyaml")
}

// 시험이 읽는 파일(EvidenceIdTest.TEXT와 같은 확장자, API 문서 생성기) — 바뀌면 다시 돈다. 절대 경로는 작업 트리마다 달라 캐시 키에서 뺀다
val repoFiles =
    rootProject.fileTree(rootDir) {
        listOf("kt", "kts", "md", "yaml", "yml", "toml", "sql", "html", "txt", "sh", "json", "properties")
            .forEach { include("**/*.$it") }
        exclude("**/build/**", "**/.gradle/**", ".git/**", "**/.kotlin/**", "**/.idea/**")
        include("docs/api/tools/render_api_html.py")
    }

tasks.withType<Test> {
    inputs.files(repoFiles).withPathSensitivity(PathSensitivity.RELATIVE).withPropertyName("repoFiles")
    jvmArgumentProviders.add(RepoRoot(rootDir.absolutePath))
}

class RepoRoot(@get:Internal val root: String) : CommandLineArgumentProvider {
    override fun asArguments() = listOf("-Dbcm.repoRoot=$root")
}
