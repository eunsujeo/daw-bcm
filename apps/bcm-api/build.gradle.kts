plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// DAW-CORE 요청을 받는다(내부망, IP 허용)
dependencies {
    "implementation"(project(":common"))
    "implementation"(project(":account"))
    "implementation"(project(":ledger"))
    "implementation"(project(":transfer"))
    "implementation"("org.springframework.boot:spring-boot-starter-webmvc")
    "implementation"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.kotlin.reflect)
    "runtimeOnly"(libs.postgresql)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
    "testImplementation"(testFixtures(project(":common")))
    "testImplementation"(testFixtures(project(":ledger")))
}
