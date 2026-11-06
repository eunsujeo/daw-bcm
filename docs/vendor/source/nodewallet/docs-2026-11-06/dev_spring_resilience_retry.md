> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# Spring 장애 복구

> @Retryable과 Circuit Breaker를 활용한 운영 안정성

## 일시적 장애 재시도

네트워크 오류(타임아웃, 연결 실패)는 자동 재시도로 복구할 수 있습니다:

```java theme={null}
@Service
public class TransferService {

    private final NodewalletClient client;

    public TransferService(NodewalletClient client) {
        this.client = client;
    }

    @Retryable(
        retryFor = NodewalletNetworkException.class,
        maxAttempts = 3,
        backoff = @Backoff(delay = 1000, multiplier = 2)
    )
    public TransferResponse transfer(TransferRequest request) {
        return client.transfers().create(request);
    }

    @Recover
    public TransferResponse transferFallback(NodewalletNetworkException e,
                                              TransferRequest request) {
        log.error("이체 재시도 실패 (referenceId={}): {}",
            request.referenceId(), e.getMessage());
        throw e;  // 또는 대체 로직
    }
}
```

> [!WARNING]
>
> `NodewalletApiException`(4xx/5xx)은 재시도하면 안 됩니다.
> `INSUFFICIENT_BALANCE`, `POLICY_DENIED` 등은 재시도해도 결과가 같습니다.
> 오직 `NodewalletNetworkException`만 재시도 대상입니다.

## Spring Retry 의존성 추가

```kotlin build.gradle.kts theme={null}
dependencies {
    implementation("org.springframework.retry:spring-retry")
    implementation("org.springframework:spring-aspects")
}
```

```java theme={null}
@SpringBootApplication
@EnableRetry
public class MyApplication { }
```

## 비동기 이체 (CompletableFuture)

```java theme={null}
@Async
public CompletableFuture<TransferResponse> transferAsync(TransferRequest request) {
    return CompletableFuture.completedFuture(
        client.transfers().create(request));
}
```

## 배치 이체

여러 이체를 병렬로 처리하고 결과를 수집합니다:

```java theme={null}
public List<TransferResponse> batchTransfer(List<TransferRequest> requests) {
    var futures = requests.stream()
        .map(req -> CompletableFuture.supplyAsync(
            () -> client.transfers().create(req)))
        .toList();

    return futures.stream()
        .map(CompletableFuture::join)
        .toList();
}
```

> [!NOTE]
>
> 배치 이체 시 각 요청에 고유한 `reference_id`를 부여하세요.
> 일부 실패 시 성공한 이체만 확인하고, 실패한 이체는 재시도할 수 있습니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.