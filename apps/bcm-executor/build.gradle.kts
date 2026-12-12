plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 송금을 제출하고 추적한다(서명 권한·송금 벤더 호출은 이 앱만). 웹 서버 없음
dependencies {
    "implementation"(project(":common"))
    "implementation"(project(":transfer"))
    "implementation"(project(":provider-transfer"))
    "implementation"("org.springframework.boot:spring-boot-starter")
    "implementation"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.kotlin.reflect)
    "runtimeOnly"(libs.postgresql)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
    "testImplementation"(testFixtures(project(":common")))
    "testImplementation"(testFixtures(project(":ledger")))
}
