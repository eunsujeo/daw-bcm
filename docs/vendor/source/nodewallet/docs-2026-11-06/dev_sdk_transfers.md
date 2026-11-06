> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 내부 이체

> 같은 테넌트 안 두 지갑 사이의 ledger-side 자금 이동

내부 이체(transfer)는 **온체인 트랜잭션을 만들지 않습니다**. 같은 테넌트 안의 두 지갑 — 사용자 지갑끼리, 사용자→집중, 집중→사용자 등 — 사이에서 ledger의 잔액 행만 옮깁니다.
외부 주소로 내보내는 출금은 [출금 가이드](https://docs.nodeinfra.com/dev/sdk/withdrawals.md)를, 사용자 입금을 집중 지갑으로 모으는 작업은 [스윕 가이드](https://docs.nodeinfra.com/dev/sdk/sweeps.md)를 참고하세요.

| 메서드 | HTTP | 설명 |
| - | - | - |
| `client.transfers().create(request)` | `POST /v1/transfers` | 내부 이체 생성 (`reference_id` 필수) |
| `client.transfers().list(params)` | `GET /v1/transfers` | 이체 커서 페이지네이션 |
| `client.transfers().listAll(params)` | `GET /v1/transfers` | 전체 페이지 자동 순회 |
| `client.transfers().get(transferId)` | `GET /v1/transfers/{id}` | 이체 상세 조회 |

## 상태 흐름

`TransferStatus`는 `PENDING`, `COMPLETED`, `FAILED`, 그리고 forward-compat용 `UNKNOWN`. 온체인 단계가 없으므로 `BROADCAST`/`CONFIRMED` 같은 중간 상태도 없습니다.

```mermaid actions=false theme={null}
stateDiagram-v2
    direction LR
    [*] --> PENDING: create()
    PENDING --> COMPLETED: ledger pair 게시 완료
    PENDING --> FAILED: 잔액 부족 / 정책 거부
    COMPLETED --> [*]
    FAILED --> [*]
```

## 기본 이체

```java theme={null}
TransferResponse transfer = client.transfers().create(
    TransferRequest.builder()
        .from(fromWalletId)
        .to(toWalletId)
        .amount(1_000_000_000L)                       // lamports (1 SOL)
        .token("NATIVE_SOL")                          // 또는 "KRWC", mint 주소
        .referenceId("settlement-2026-04-11-001")     // 멱등성 키 (필수)
        .memo("4월 정산")                              // 선택
        .build());

System.out.println("이체 ID: " + transfer.transferId());
System.out.println("상태: "    + transfer.status());  // → TransferStatus.PENDING
```

빌더의 `.token(String)` 오버로드는 SDK의 `TokenResolver`가 호출 시점에 정규형(mint 주소 또는 `NATIVE_SOL`)으로 canonicalise합니다. 운영 환경에서 심볼→민트 매핑을 유지보수하기 어렵다면 `.token(TokenId.parse(mint))`로 명시적으로 mint를 넘겨도 됩니다.

## 자동 의식 서명

테넌트 클라이언트로 빌드하면 SDK가 `nonce_hex`, `timestamp`, `initiator_cbor_signature`를 자동으로 채웁니다 — 빌더에 이 필드들을 넘기지 않으면 `TransferApiImpl.maybeAutoSign`이 정규화된 token으로 CBOR을 빌드한 뒤 PKCS#11 키로 서명합니다.

직접 서명하려면(예: HSM 오프로드, 에어갭 승인 워크플로) 빌더의 `.initiatorCborSignature(...)`에 사전 서명을 넣어 자동 서명을 건너뛸 수 있습니다.

## 멱등성 (Idempotency)

`reference_id`는 **필수**이며, 동일한 `reference_id`로 중복 요청 시 기존 결과가 그대로 반환됩니다.
네트워크 장애로 응답을 받지 못한 경우 동일한 `reference_id`로 안전하게 재시도할 수 있습니다.

```java theme={null}
TransferRequest req = TransferRequest.builder()
    .from(omnibusId)
    .to(employeeWalletId)
    .amount(amount)
    .token("KRWC")
    .referenceId("payroll-" + employeeId + "-" + yearMonth)
    .build();

try {
    return client.transfers().create(req);
} catch (NodewalletNetworkException e) {
    // 같은 reference_id로 안전 재시도 — 중복 이체 발생하지 않음
    return client.transfers().create(req);
}
```

> [!TIP]
>
> `reference_id`는 비즈니스 의미가 있는 결정적인 값을 사용하세요.
> 예: `payroll-{사번}-{년월}`, `settlement-{거래일}-{순번}`, `refund-{원거래ID}`.
> 결정적이지 않은 값(UUID v4 등)을 매번 새로 만들면 멱등성을 잃습니다.

## 오류 처리

내부 이체에서 자주 마주치는 `ErrorCode`:

```java theme={null}
try {
    client.transfers().create(req);
} catch (NodewalletApiException e) {
    switch (e.errorCode()) {
        case INSUFFICIENT_BALANCE -> {
            // e.details() = {"available": 100000000, "requested": 500000000}
            log.warn("잔액 부족: {}", e.details());
        }
        case SELF_TRANSFER -> {
            // from == to — 빌더에서 미리 검증하는 편이 좋음
            log.error("자기 자신 이체는 불가");
        }
        case ACCOUNT_FROZEN -> {
            // 송금/수금 어느 쪽이든 FROZEN이면 거부
            log.warn("동결된 지갑 — 운영자에 에스컬레이션");
        }
        case DUPLICATE_TRANSFER, DUPLICATE_REQUEST -> {
            // 동일 reference_id로 이미 처리됨 — get()으로 기존 결과 조회
            log.info("중복 요청 (멱등성 처리)");
        }
        case POLICY_DENIED -> log.warn("정책 위반: {}", e.getMessage());
        default -> log.error("이체 실패 [{}]: {} (requestId={})",
                e.errorCode(), e.getMessage(), e.requestId());
    }
}
```

## 이체 상태 조회

```java theme={null}
TransferResponse t = client.transfers().get(transferId);
// t.status() → PENDING / COMPLETED / FAILED
```

내부 이체는 ledger 게시가 동기적이므로 `COMPLETED`/`FAILED`가 보통 수십\~수백 ms 안에 결정됩니다. 폴링이 필요할 만큼 길어지는 흐름은 운영자 정책 검토 큐에 잡혔다는 신호 — 운영 콘솔에서 확인하세요.

## 이체 목록 조회

```java theme={null}
ListResponse<TransferResponse> page = client.transfers().list(
    ListParams.builder()
        .limit(50)
        .walletId(walletId)
        .build());
```

`walletId` 필터는 송금·수금 어느 쪽이든 매칭합니다 — 한 지갑 기준 거래 내역을 한 번에 보여주는 화면용입니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.