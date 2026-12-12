pluginManagement {
    repositories {
        gradlePluginPortal()
        mavenCentral()
    }
}

plugins {
    // JDK 25 toolchain 자동 내려받기
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}

dependencyResolutionManagement {
    repositories {
        mavenCentral()
    }
}

rootProject.name = "daw-bcm"

// 폴더 없이 이름으로 부른다(:common:test)
mapOf(
    "apps" to listOf("bcm-api", "bcm-webhook", "bcm-executor", "bcm-relay", "bcm-scheduler"),
    // 기능 모듈은 기능 단계마다 더한다(docs/design/architecture.md)
    "features" to listOf("common", "account", "ledger", "transfer"),
    // 벤더 어댑터 — SDK는 이 안에만
    "provider" to listOf("provider-account", "provider-transfer"),
).forEach { (dir, modules) ->
    modules.forEach { module ->
        include(":$module")
        project(":$module").projectDir = file("$dir/$module")
    }
}

// 저장소 전체를 보는 빌드 검사(시험만)
include(":checks")

// Dfns Java SDK(github.com/dfns/dfns-sdk-java — git submodule, 버전은 submodule 커밋). Maven Central 등록 전이라 소스 빌드(composite build),
// 등록되면 Central 좌표(co.dfns:dfns-sdk-java)를 카탈로그에 넣고 이 줄과 submodule을 지운다. provider 모듈만 의존한다.
// 저장소를 처음 받으면 `git submodule update --init`(또는 `git clone --recurse-submodules`)을 먼저 한다.
val dfnsSdk = file("vendor-sdk/dfns-sdk-java")
if (!dfnsSdk.resolve("settings.gradle").isFile) {
    throw GradleException("Dfns SDK submodule이 비었다(${dfnsSdk.path}) — `git submodule update --init` 먼저")
}
includeBuild(dfnsSdk)
