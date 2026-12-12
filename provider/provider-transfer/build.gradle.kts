// transfer.port.TransferPort의 벤더 어댑터. Dfns 호출(서명·인증)·네트워크 대응은 provider-account 것을 쓴다
dependencies {
    "api"(project(":transfer"))
    "implementation"(project(":provider-account"))
    "implementation"(libs.jackson.module.kotlin)
    // 벤더 흉내 서버(FakeVendor)
    "testImplementation"(testFixtures(project(":provider-account")))
}
