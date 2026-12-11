// 주소별 잔고·원장 내역(확정만), 풀 잔고
plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.jetbrains.kotlin.plugin.jpa")
    // 원장 표를 쓰는 앱 시험이 같은 시험 자료(계정 주소)를 쓴다
    `java-test-fixtures`
}

dependencies {
    "api"(project(":account"))
    // DB 코드를 쓰는 앱이 JPA starter를 갖는다(common·account와 같음)
    "compileOnly"(libs.spring.boot.starter.data.jpa)
    "testFixturesImplementation"(platform(libs.spring.boot.bom))
    "testFixturesApi"(testFixtures(project(":common")))
    "testImplementation"(libs.spring.boot.starter.data.jpa)
}
