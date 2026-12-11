// account.port.WalletPort의 벤더 어댑터. Dfns SDK(submodule, composite build)는 이 모듈만 의존한다
plugins {
    // 벤더 흉내 서버(FakeVendor)를 bcm-scheduler 시험도 쓴다
    `java-test-fixtures`
}

dependencies {
    "api"(project(":account"))
    "implementation"("co.dfns:dfns-sdk-java")
    "testFixturesImplementation"("co.dfns:dfns-sdk-java")
    "implementation"(libs.jackson.module.kotlin)
}
