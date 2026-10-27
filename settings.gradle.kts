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
    "apps" to listOf("bcm-api", "bcm-webhook", "bcm-executor", "bcm-watcher"),
    // 기능 모듈은 기능 단계마다 더한다(docs/design/architecture.md)
    "features" to listOf("common"),
).forEach { (dir, modules) ->
    modules.forEach { module ->
        include(":$module")
        project(":$module").projectDir = file("$dir/$module")
    }
}

// 저장소 전체를 보는 빌드 검사(시험만)
include(":checks")
