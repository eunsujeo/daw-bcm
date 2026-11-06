> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 빠른 시작

> 5분 안에 노드월렛 API와 연동하기

## 1단계: Gradle 의존성 추가

```kotlin build.gradle.kts theme={null}
dependencies {
    implementation("com.nodeinfra:nodewallet-sdk:0.1.0")
}
```

## 2단계: SoftHSM2 설정 (개발 환경)

```bash theme={null}
# SoftHSM2 토큰 초기화 및 개발용 키 생성
./sdk/scripts/setup-softhsm.sh
export NW_HSM_PIN=1234
```

## 3단계: 클라이언트 생성

```java theme={null}
NodewalletClient client = NodewalletClient.builder()
    .baseUrl("http://localhost:8090")
    .tenantId(UUID.fromString("feb25b82-d7d5-d222-d88d-fa80b2de7c1c"))
    .signer(Pkcs11Ed25519Signer.open(new Pkcs11Config(
        "SoftHSM2", "/usr/lib/softhsm/libsofthsm2.so",
        0, null, "1234".toCharArray(), "nodewallet-signing-key")))
    .build();
```

## 4단계: 첫 API 호출

```java theme={null}
WalletResponse wallet = client.wallets().create(
    new CreateWalletRequest("test-wallet", Chain.SOLANA));

System.out.println("지갑 ID: " + wallet.walletId());
System.out.println("입금 주소: " + wallet.depositAddress());
```

모든 API 요청에 Ed25519 서명이 자동으로 첨부됩니다.

> [!TIP]
>
> Spring Boot를 사용하는 경우 [스프링 연동](https://docs.nodeinfra.com/dev/spring/setup.md)을 참고하세요.
> `NodewalletClient`가 자동 생성되어 `@Autowired`로 주입됩니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.