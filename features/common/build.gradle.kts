// 여러 기능이 같이 쓰는 값(금액·주소·id), 자산 카탈로그·연결 환경, 공통 표(아웃박스·보류·웹훅 수신함). 기능 타입은 두지 않는다
plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.jetbrains.kotlin.plugin.jpa")
    // DB를 쓰는 앱들이 같은 시험 DB(TestDatabase)를 쓴다
    `java-test-fixtures`
}

dependencies {
    // DB 코드(CommonConfiguration)를 쓰는 앱이 JPA starter를 갖는다 — 아직 DB를 쓰지 않는 앱은 common을 써도 DB 없이 뜬다
    "compileOnly"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.jackson.module.kotlin)
    "testFixturesImplementation"(platform(libs.spring.boot.bom))
    // 시계를 바꾼 lease(LeaseClock)가 JdbcClient를 받는다 — 쓰는 앱이 JPA starter를 갖는다
    "testFixturesCompileOnly"(libs.spring.boot.starter.data.jpa)
    "testFixturesApi"("org.springframework.boot:spring-boot-starter-test")
    "testFixturesApi"(libs.spring.boot.testcontainers)
    "testFixturesApi"(libs.testcontainers.postgresql)
    "testFixturesRuntimeOnly"(libs.postgresql)
    // 아웃박스·발행 시험이 앱 역할 연결로 usecase를 직접 만든다
    "testImplementation"(libs.spring.boot.starter.data.jpa)
}
