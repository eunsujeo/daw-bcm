// 계정·주소·계정 지갑 재고
plugins {
    id("org.jetbrains.kotlin.plugin.spring")
    id("org.jetbrains.kotlin.plugin.jpa")
}

dependencies {
    "api"(project(":common"))
    // DB 코드를 쓰는 앱이 JPA starter를 갖는다(common과 같음)
    "compileOnly"(libs.spring.boot.starter.data.jpa)
}
