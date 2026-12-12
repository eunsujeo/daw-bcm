plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 입금을 판단하고 주기 조회하고 이벤트를 발행한다(Kafka 발행은 이 앱만)
dependencies {
    "implementation"(project(":common"))
    "implementation"("org.springframework.boot:spring-boot-starter")
    "implementation"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.spring.boot.starter.kafka)
    "implementation"(libs.kotlin.reflect)
    "runtimeOnly"(libs.postgresql)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
    "testImplementation"(testFixtures(project(":common")))
    "testImplementation"(libs.testcontainers.kafka)
}
