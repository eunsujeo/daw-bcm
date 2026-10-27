plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// 벤더 웹훅을 받는다(인터넷에 열림 — 받아서 DB에 넣기만)
dependencies {
    "implementation"(project(":bcm-core"))
    "implementation"(project(":bcm-provider"))
    "implementation"("org.springframework.boot:spring-boot-starter-webmvc")
    "implementation"(libs.kotlin.reflect)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
}
