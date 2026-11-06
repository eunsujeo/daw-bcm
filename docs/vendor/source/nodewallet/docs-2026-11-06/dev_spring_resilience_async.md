> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 비동기 처리

> @Async와 CompletableFuture를 활용한 논블로킹 이체

## 가상 스레드 설정 (JDK 25 + Spring Boot 4.0)

Spring Boot 4.0에서는 가상 스레드를 활성화하면 `@Async` 작업이 자동으로 가상 스레드에서 실행됩니다:

```yaml application.yml theme={null}
spring:
  threads:
    virtual:
      enabled: true
```

```java theme={null}
@Configuration
@EnableAsync
public class AsyncConfig {
    // 별도 TaskExecutor 설정 불필요 — 가상 스레드가 자동 사용됨
}
```

> [!NOTE]
>
> 가상 스레드는 플랫폼 스레드와 달리 풀 크기 제한이 없습니다.
> HSM 세션 동시성은 SDK 내부의 `synchronized` 블록이 제어합니다.

## 비동기 이체

```java theme={null}
@Service
public class AsyncTransferService {

    private final NodewalletClient client;

    @Async("nodewalletExecutor")
    public CompletableFuture<TransferResponse> transferAsync(TransferRequest request) {
        TransferResponse response = client.transfers().create(request);
        return CompletableFuture.completedFuture(response);
    }
}
```

## 배치 병렬 이체

```java theme={null}
public List<TransferResponse> batchTransfer(List<TransferRequest> requests) {
    var futures = requests.stream()
        .map(req -> CompletableFuture.supplyAsync(
            () -> client.transfers().create(req), nodewalletExecutor))
        .toList();

    return futures.stream()
        .map(f -> {
            try {
                return f.get(30, TimeUnit.SECONDS);
            } catch (Exception e) {
                log.error("이체 실패: {}", e.getMessage());
                return null;
            }
        })
        .filter(Objects::nonNull)
        .toList();
}
```

## 이벤트 기반 입금 처리

```java theme={null}
// 커스텀 이벤트 정의
public record DepositDetectedEvent(UUID depositId, UUID walletId, long amount, String token) {}

// 이벤트 발행 (웹훅 수신 시)
@Service
public class WebhookProcessor {
    @Autowired private ApplicationEventPublisher publisher;

    public void handleDepositCredited(WebhookEvent event) {
        publisher.publishEvent(new DepositDetectedEvent(
            event.depositId(), event.walletId(), event.amount(), event.token()));
    }
}

// 이벤트 리스너
@Component
public class DepositEventHandler {

    @EventListener
    @Async("nodewalletExecutor")
    public void onDeposit(DepositDetectedEvent event) {
        log.info("입금 감지: walletId={}, amount={}", event.walletId(), event.amount());
        // 내부 원장 반영, 고객 알림 등
    }
}
```

## 출금 상태 비동기 폴링

```java theme={null}
@Async("nodewalletExecutor")
public CompletableFuture<WithdrawalDetail> pollWithdrawal(UUID withdrawalId) {
    for (int i = 0; i < 60; i++) {
        var wd = client.withdrawals().get(withdrawalId);
        if (wd.status() == WithdrawalStatus.CONFIRMED || wd.status() == WithdrawalStatus.FAILED) {
            return CompletableFuture.completedFuture(wd);
        }
        Thread.sleep(2000);
    }
    throw new TimeoutException("출금 확인 시간 초과");
}
```

> [!TIP]
>
> 폴링보다 **웹훅**을 권장합니다.
> 폴링은 API 호출 비용이 발생하고, 웹훅은 이벤트 발생 시 즉시 알림을 받습니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.