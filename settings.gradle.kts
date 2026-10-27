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

include(":bcm-core", ":bcm-provider")

listOf("bcm-api", "bcm-webhook", "bcm-transfer", "bcm-deposit").forEach { app ->
    include(":$app")
    project(":$app").projectDir = file("apps/$app")
}
