> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# Actuator 모니터링

> HealthIndicator, Micrometer 메트릭, Prometheus 연동

## HSM 연결 상태 확인

```java theme={null}
@Component
public class HsmHealthIndicator implements HealthIndicator {

    private final Ed25519Signer signer;

    @Override
    public Health health() {
        try {
            byte[] sig = signer.sign("healthcheck".getBytes());
            if (sig.length == 64) {
                return Health.up()
                    .withDetail("signer", signer.getClass().getSimpleName())
                    .withDetail("publicKey", signer.publicKeyHex().substring(0, 16) + "...")
                    .build();
            }
            return Health.down().withDetail("reason", "invalid signature length").build();
        } catch (Exception e) {
            return Health.down(e).build();
        }
    }
}
```

```bash theme={null}
# 확인
curl http://localhost:8080/actuator/health
# {"status":"UP","components":{"hsm":{"status":"UP","details":{"signer":"Pkcs11Ed25519Signer",...}}}}
```

## Micrometer 메트릭

```java theme={null}
@Component
public class NodewalletMetrics {

    private final MeterRegistry registry;
    private final Timer signTimer;
    private final Counter apiCallCounter;
    private final Counter apiErrorCounter;

    public NodewalletMetrics(MeterRegistry registry) {
        this.registry = registry;
        this.signTimer = Timer.builder("nodewallet.sign.duration")
            .description("Ed25519 signing latency")
            .register(registry);
        this.apiCallCounter = Counter.builder("nodewallet.api.calls")
            .description("Total API calls")
            .register(registry);
        this.apiErrorCounter = Counter.builder("nodewallet.api.errors")
            .description("Failed API calls")
            .register(registry);
    }

    public void recordSign(Duration duration) {
        signTimer.record(duration);
    }

    public void recordApiCall(boolean success) {
        apiCallCounter.increment();
        if (!success) apiErrorCounter.increment();
    }
}
```

## @Timed 어노테이션

```java theme={null}
@Service
public class WalletService {

    @Timed(value = "nodewallet.wallet.create", description = "Wallet creation time")
    public WalletResponse createWallet(String label) {
        return client.wallets().create(new CreateWalletRequest(label, Chain.SOLANA));
    }
}
```

## 의존성

```kotlin build.gradle.kts theme={null}
dependencies {
    implementation("org.springframework.boot:spring-boot-starter-actuator")
    implementation("io.micrometer:micrometer-registry-prometheus")
}
```

## Prometheus 설정

```yaml application.yml theme={null}
management:
  endpoints:
    web:
      exposure:
        include: health,prometheus,info
  endpoint:
    health:
      show-details: authorized
  metrics:
    tags:
      application: nodewallet-integration
```

## 알림 규칙 (Prometheus)

```yaml theme={null}
groups:
  - name: nodewallet
    rules:
      - alert: HsmSigningLatencyHigh
        expr: rate(nodewallet_sign_duration_seconds_sum[5m]) / rate(nodewallet_sign_duration_seconds_count[5m]) > 0.1
        for: 5m
        annotations:
          summary: "HSM 서명 지연 100ms 초과"

      - alert: ApiErrorRateHigh
        expr: rate(nodewallet_api_errors_total[5m]) / rate(nodewallet_api_calls_total[5m]) > 0.01
        for: 5m
        annotations:
          summary: "API 오류율 1% 초과"

      - alert: HsmDown
        expr: up{job="nodewallet"} == 0 or absent(nodewallet_sign_duration_seconds_count)
        for: 1m
        annotations:
          summary: "HSM 연결 실패"
```


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.