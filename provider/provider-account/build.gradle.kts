// account.port.WalletPort의 벤더 어댑터. Dfns SDK(submodule, composite build)는 이 모듈만 의존한다
dependencies {
    "api"(project(":account"))
    "implementation"("co.dfns:dfns-sdk-java")
    "implementation"(libs.jackson.module.kotlin)
}
