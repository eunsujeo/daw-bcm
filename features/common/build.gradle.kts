// 여러 기능이 같이 쓰는 값(금액·주소·id), 자산 카탈로그·연결 환경, 공통 표(아웃박스·보류·웹훅 수신함). 기능 타입은 두지 않는다
plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.jetbrains.kotlin.plugin.jpa")
}

dependencies {
    // DB 코드(CommonConfiguration)를 쓰는 앱이 JPA starter를 갖는다 — 아직 DB를 쓰지 않는 앱은 common을 써도 DB 없이 뜬다
    "compileOnly"(libs.spring.boot.starter.data.jpa)
    "implementation"(libs.jackson.module.kotlin)
}
