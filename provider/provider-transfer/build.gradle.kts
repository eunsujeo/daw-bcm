// transfer.port.TransferPort의 벤더 어댑터
dependencies {
    "api"(project(":transfer"))
    "implementation"(libs.jackson.module.kotlin)
    // 벤더 흉내 서버(FakeVendor)
    "testImplementation"(testFixtures(project(":provider-account")))
}
