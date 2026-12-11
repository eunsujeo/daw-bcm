plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 계정 지갑 재고 채우기(벤더 호출은 이 앱만 — account.md 3절). 웹 서버 없음
dependencies {
    "implementation"(project(":common"))
    "implementation"(project(":account"))
    "implementation"(project(":provider-account"))
    "implementation"("org.springframework.boot:spring-boot-starter")
    "implementation"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.kotlin.reflect)
    "runtimeOnly"(libs.postgresql)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
    "testImplementation"(testFixtures(project(":common")))
    "testImplementation"(testFixtures(project(":provider-account")))
    "testImplementation"("co.dfns:dfns-sdk-java")
}
