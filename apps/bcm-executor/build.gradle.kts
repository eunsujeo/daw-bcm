plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 벤더에 무언가를 만드는 유일한 앱 — 주소 발급(지갑·주소 만들기)과 송금 제출·추적(서명 권한)
dependencies {
    "implementation"(project(":common"))
    "implementation"("org.springframework.boot:spring-boot-starter")
    "implementation"(libs.kotlin.reflect)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
}
