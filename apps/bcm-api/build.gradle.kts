plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.springframework.boot")
}

// DAW-CORE 요청을 받는다(내부망, IP 허용)
dependencies {
    "implementation"(project(":bcm-core"))
    "implementation"(project(":bcm-provider"))
    "implementation"("org.springframework.boot:spring-boot-starter-webmvc")
    "implementation"(libs.kotlin.reflect)
    "testImplementation"("org.springframework.boot:spring-boot-starter-test")
}
