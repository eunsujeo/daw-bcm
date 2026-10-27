plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 입금을 판단하고 주기 조회하고 이벤트를 발행한다(Kafka 발행은 이 앱만)
dependencies {
    "implementation"(project(":bcm-core"))
    "implementation"(project(":bcm-provider"))
    "implementation"("org.springframework.boot:spring-boot-starter")
    "implementation"(libs.kotlin.reflect)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
}
