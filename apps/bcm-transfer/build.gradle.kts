plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 송금을 제출·추적한다(벤더 서명 권한이 있는 유일한 앱)
dependencies {
    "implementation"(project(":bcm-core"))
    "implementation"(project(":bcm-provider"))
    "implementation"("org.springframework.boot:spring-boot-starter")
    "implementation"(libs.kotlin.reflect)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
}
