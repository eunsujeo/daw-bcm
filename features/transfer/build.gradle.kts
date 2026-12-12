// 출금·내부 이동 송금, 비상 정지
plugins {
    id("org.jetbrains.kotlin.plugin.spring")
}

dependencies {
    "api"(project(":ledger"))
    // DB 코드를 쓰는 앱이 JPA starter를 갖는다(common·account·ledger와 같음)
    "compileOnly"(libs.spring.boot.starter.data.jpa)
    "testImplementation"(testFixtures(project(":ledger")))
    "testImplementation"(libs.spring.boot.starter.data.jpa)
}
