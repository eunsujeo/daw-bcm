// account.port.WalletPort의 벤더 어댑터. Dfns SDK(submodule, composite build)는 이 모듈만 의존한다
dependencies {
    "api"(project(":account"))
    "implementation"("co.dfns:dfns-sdk-java")
    "implementation"(libs.jackson.module.kotlin)
    // 어댑터 고르기(ProviderAccountConfiguration) — 쓰는 앱이 Spring Boot를 갖는다
    "compileOnly"("org.springframework.boot:spring-boot-autoconfigure")
    "testImplementation"("org.springframework.boot:spring-boot-autoconfigure")
}
