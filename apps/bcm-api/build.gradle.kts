plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// DAW-CORE 요청을 받는다(내부망, IP 허용)
dependencies {
    "implementation"(project(":common"))
    "implementation"(project(":account"))
    "implementation"("org.springframework.boot:spring-boot-starter-webmvc")
    "implementation"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.kotlin.reflect)
    "runtimeOnly"(libs.postgresql)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
    "testImplementation"(libs.spring.boot.testcontainers)
    "testImplementation"(libs.testcontainers.postgresql)
}

// 시험 DB는 compose.yaml의 이미지 태그로 띄우고 sql/ddl을 적용한다 — 바뀌면 다시 돈다
tasks.withType<Test> {
    inputs.files(rootProject.files("compose.yaml", "sql/ddl")).withPathSensitivity(PathSensitivity.RELATIVE)
    jvmArgumentProviders.add(RepoRoot(rootDir.absolutePath))
}

class RepoRoot(@get:Internal val root: String) : CommandLineArgumentProvider {
    override fun asArguments() = listOf("-Dbcm.repoRoot=$root")
}
