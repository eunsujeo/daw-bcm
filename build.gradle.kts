plugins {
    base
    alias(libs.plugins.kotlin.jvm) apply false
    alias(libs.plugins.kotlin.spring) apply false
    alias(libs.plugins.kotlin.jpa) apply false
    alias(libs.plugins.spring.boot) apply false
    alias(libs.plugins.ktlint)
}

allprojects {
    group = "com.whatto.bcm"
}

val springBootBom = libs.spring.boot.bom
val ktlintVersion: String = libs.versions.ktlint.engine.get()

// 루트의 build.gradle.kts·settings.gradle.kts도 형식 검사에 넣는다
ktlint {
    version.set(ktlintVersion)
}

subprojects {
    apply(plugin = "org.jetbrains.kotlin.jvm")
    apply(plugin = "org.jlleitschuh.gradle.ktlint")
    extensions.configure<org.jlleitschuh.gradle.ktlint.KtlintExtension> {
        version.set(ktlintVersion)
    }

    extensions.configure<org.jetbrains.kotlin.gradle.dsl.KotlinJvmProjectExtension> {
        jvmToolchain(25)
        compilerOptions {
            javaParameters.set(true)
            freeCompilerArgs.addAll("-Xjsr305=strict")
        }
    }

    dependencies {
        "implementation"(platform(springBootBom))
        "testImplementation"("org.junit.jupiter:junit-jupiter")
        "testImplementation"("org.assertj:assertj-core")
        "testRuntimeOnly"("org.junit.platform:junit-platform-launcher")
    }

    tasks.withType<Test> {
        useJUnitPlatform()
    }
}

// 시험 DB(common testFixtures의 TestDatabase)를 쓰는 모듈 — compose.yaml의 이미지 태그로 띄우고 sql/ddl을 적용한다, 바뀌면 다시 돈다
listOf(":bcm-api", ":bcm-executor", ":bcm-relay", ":bcm-scheduler", ":common", ":ledger", ":transfer").forEach { path ->
    project(path) {
        tasks.withType<Test> {
            inputs.files(rootProject.files("compose.yaml", "sql/ddl")).withPathSensitivity(PathSensitivity.RELATIVE)
            jvmArgumentProviders.add(RepoRoot(rootDir.absolutePath))
        }
    }
}

class RepoRoot(@get:Internal val root: String) : CommandLineArgumentProvider {
    override fun asArguments() = listOf("-Dbcm.repoRoot=$root")
}
