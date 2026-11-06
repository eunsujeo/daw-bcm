> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 통합 테스트

> Testcontainers, SoftHSM2 Docker, @SpringBootTest

## 테스트 전략

| 단계 | 도구 | 범위 |
| - | - | - |
| 단위 테스트 | JUnit + Mockito | SDK 클래스 개별 테스트 |
| 통합 테스트 | @SpringBootTest + SoftHSM2 | PKCS#11 서명 + API 호출 |
| E2E 테스트 | Docker Compose | 전체 스택 (노드월렛 + DB + Solana) |

## SoftHSM2 Docker 이미지

```dockerfile theme={null}
FROM ubuntu:22.04
RUN apt-get update && apt-get install -y softhsm2 openssl
# 또는 Botan 백엔드로 직접 빌드한 SoftHSM2 사용
COPY libsofthsm2.so /usr/lib/softhsm/
ENV SOFTHSM2_CONF=/etc/softhsm2.conf
RUN mkdir -p /var/lib/softhsm/tokens && \
    echo "directories.tokendir = /var/lib/softhsm/tokens" > /etc/softhsm2.conf
```

## Testcontainers 설정

```kotlin build.gradle.kts theme={null}
dependencies {
    testImplementation("org.testcontainers:testcontainers:1.20.4")
    testImplementation("org.testcontainers:junit-jupiter:1.20.4")
}
```

```java theme={null}
@SpringBootTest
@Testcontainers
class WalletIntegrationTest {

    @Container
    static GenericContainer<?> softHsm = new GenericContainer<>("nodeinfra/softhsm2-botan:latest")
        .withExposedPorts(2345)
        .withEnv("PIN", "1234")
        .withCommand("init-and-serve");

    @DynamicPropertySource
    static void configureProperties(DynamicPropertyRegistry registry) {
        registry.add("nodewallet.signing.pkcs11.library", () -> "/usr/lib/softhsm/libsofthsm2.so");
        registry.add("nodewallet.signing.pkcs11.slot", () -> 0);
        registry.add("nodewallet.signing.pkcs11.key-label", () -> "test-key");
    }

    @Autowired
    private NodewalletClient client;

    @Test
    void createWalletAndCheckBalance() {
        var wallet = client.wallets().create(new CreateWalletRequest("test", Chain.SOLANA));
        assertThat(wallet.walletId()).isNotNull();

        var balance = client.wallets().getBalance(wallet.walletId());
        assertThat(balance.balances()).isNotNull();
    }
}
```

## Docker Compose E2E 테스트

E2E 테스트는 노드월렛 저장소의 개발 스택(`services/compose.dev.yml`)을 그대로 띄워 실행합니다. 단일 이미지 형태의 테스트용 compose 파일은 제공되지 않습니다.

```bash theme={null}
just devmode-up              # 백엔드 스택 기동
just devmode-create-tenant   # 테넌트 생성 (.dev-tenant.env 기록)
```

```java theme={null}
@SpringBootTest
@ActiveProfiles("test")
class E2ETest {

    // 개발 스택 기동 후 테스트
    @Test
    void fullWithdrawalFlow() {
        var wallet = client.wallets().create(new CreateWalletRequest("e2e-test", Chain.SOLANA));
        // ... 입금 대기, 출금 요청, 승인, 확인
    }
}
```

## 테스트 프로파일

```yaml application-test.yml theme={null}
nodewallet:
  base-url: http://localhost:8090
  operator-id: feb25b82-d7d5-d222-d88d-fa80b2de7c1c
  mode: dev
  signing:
    pkcs11:
      library: /usr/lib/softhsm/libsofthsm2.so
      slot: 0
      key-label: test-key
```

## 테스트 격리

각 테스트 클래스마다 독립적인 SoftHSM2 토큰을 생성합니다:

```java theme={null}
@BeforeAll
static void initToken() {
    // softhsm2-util로 테스트 전용 토큰 초기화
    // 고유한 레이블: "test-" + ProcessHandle.current().pid()
}

@AfterAll
static void cleanupToken() {
    // softhsm2-util --delete-token
}
```

## CI/CD 파이프라인 (GitHub Actions)

```yaml .github/workflows/integration-test.yml theme={null}
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          java-version: '25'
          distribution: 'temurin'

      - name: Install SoftHSM2
        run: sudo apt-get install -y softhsm2

      - name: Initialize test token
        run: ./sdk/scripts/setup-softhsm.sh

      - name: Run tests
        env:
          NW_HSM_PIN: "1234"
          SOFTHSM2_CONF: /etc/softhsm2.conf
        run: cd sdk && ./gradlew build pkcs11Test
```

> [!NOTE]
>
> CI에서 SoftHSM2를 사용할 때 Ubuntu 패키지의 SoftHSM2는 OpenSSL 백엔드로 빌드되어 있어
> Ed25519를 지원하지 않을 수 있습니다. Botan 백엔드로 빌드한 SoftHSM2를 Docker 이미지로
> 준비하거나, 직접 빌드하는 CI 단계를 추가하세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.