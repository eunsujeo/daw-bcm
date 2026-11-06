> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 오류 처리 모범 사례

> 예외 계층 구조와 오류 코드별 처리 전략

## 기본 사용

SDK는 모든 오류를 타입별 예외로 변환합니다. `try-catch`로 처리하면 됩니다:

```java theme={null}
try {
    client.withdrawals().request(req);
} catch (NodewalletAuthException e) {
    // 인증/서명 오류 — 키 확인 필요
} catch (NodewalletApiException e) {
    // 서버 비즈니스 오류 — e.errorCode()로 원인 파악
} catch (NodewalletNetworkException e) {
    // 네트워크 오류 — 재시도 가능
}
```

아래는 예외 구조와 오류 코드별 상세 처리 전략입니다.

***

## 예외 계층 구조

```mermaid actions=false theme={null}
graph TD
    NE["NodewalletException<br/>(추상, RuntimeException)"]
    NAE["NodewalletApiException<br/>서버 4xx/5xx 응답"]
    NAUE["NodewalletAuthException<br/>인증/서명 오류 (401)"]
    NNE["NodewalletNetworkException<br/>연결 실패, 타임아웃"]

    NE --> NAE
    NE --> NNE
    NAE --> NAUE
```

## 오류 코드 분류

### 인증 오류 (재시도 불가 — 키 확인 필요)

| 코드 | HTTP | 설명 |
| - | - | - |
| `AUTH_MISSING` | 401 | 서명 헤더 누락 |
| `AUTH_INVALID` | 401 | 운영자 ID 무효 |
| `SIGNATURE_INVALID` | 401 | Ed25519 서명 검증 실패 |
| `SIGNATURE_EXPIRED` | 401 | 타임스탬프 만료 (60초 초과) |

### 비즈니스 오류 (재시도 불가 — 로직 확인 필요)

| 코드 | HTTP | 설명 |
| - | - | - |
| `INSUFFICIENT_BALANCE` | 400 | 잔액 부족 (`details`에 가용/요청 금액 포함) |
| `POLICY_DENIED` | 403 | 정책 엔진 거부 |
| `ACCOUNT_FROZEN` | 400 | 동결된 계정 |
| `SELF_TRANSFER` | 400 | 자기 자신에게 이체 시도 |
| `UNSUPPORTED_TOKEN` | 400 | 미지원 토큰 |
| `DUPLICATE_*` | 409 | 중복 요청 (멱등성 — 기존 결과 조회) |

### 시스템 오류 (재시도 가능)

| 코드 | HTTP | 설명 |
| - | - | - |
| `INTERNAL_ERROR` | 500 | 서버 내부 오류 |
| `SERVICE_UNAVAILABLE` | 503 | 일시적 서비스 불가 |
| `UPSTREAM_ERROR` | 502 | 업스트림(블록체인 노드) 오류 |

## 권장 처리 패턴

```java theme={null}
try {
    return client.withdrawals().request(req);

} catch (NodewalletAuthException e) {
    // 즉시 알림 — 운영팀 확인 필요
    alertService.critical("HSM 서명 오류: " + e.errorCode());
    throw e;

} catch (NodewalletApiException e) {
    switch (e.errorCode()) {
        case INSUFFICIENT_BALANCE, ACCOUNT_FROZEN, POLICY_DENIED -> {
            // 비즈니스 오류 — 로깅 후 사용자에게 안내
            log.warn("[{}] {}", e.errorCode(), e.getMessage());
            throw new BusinessException(e.getMessage());
        }
        case DUPLICATE_WITHDRAWAL -> {
            // 멱등성 — 기존 요청 성공으로 간주
            log.info("중복 출금 요청 (reference_id 기반 멱등성)");
            return client.withdrawals().get(existingId);
        }
        case SERVICE_UNAVAILABLE, UPSTREAM_ERROR -> {
            // 재시도 가능 — @Retryable 또는 큐에 재등록
            throw new RetryableException(e);
        }
        default -> {
            log.error("미처리 오류 [{}] requestId={}", e.errorCode(), e.requestId());
            throw e;
        }
    }

} catch (NodewalletNetworkException e) {
    // 네트워크 오류 — 재시도 가능
    log.warn("네트워크 오류: {}", e.getMessage());
    throw new RetryableException(e);
}
```

## 감사 로깅

금융 시스템에서는 모든 API 호출 결과를 로깅해야 합니다:

```java theme={null}
// 성공 로깅
log.info("API_CALL operator={} method={} path={} status=SUCCESS transferId={}",
    operatorId, "POST", "/v1/transfers", transfer.transferId());

// 실패 로깅 (requestId로 서버 측 로그와 연관)
log.error("API_CALL operator={} method={} path={} status=FAIL errorCode={} requestId={}",
    operatorId, "POST", "/v1/withdrawals", e.errorCode(), e.requestId());
```

> [!TIP]
>
> 서버 응답의 `requestId`를 항상 로깅하세요.
> 서버 측 로그와 매칭하여 end-to-end 추적이 가능합니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.