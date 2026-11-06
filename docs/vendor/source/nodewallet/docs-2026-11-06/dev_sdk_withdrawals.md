> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 출금

> 집중 지갑에서 외부 주소로 자금 송금 — 요청·자동 승인·온체인 확인

출금(withdrawal)은 \*\*집중 지갑(omnibus)\*\*에서 외부 Solana 주소로 자금을 보내는 온체인 트랜잭션입니다.
한 출금 행은 그 출금의 온체인 트랜잭션과 **영구히 1:1**이며, 별도의 `withdrawal_tx` 리소스는 없습니다 — `WithdrawalDetail` 한 객체에 요청·승인·서명·브로드캐스트·확인 단계의 모든 사실이 평탄하게 담깁니다.

| 메서드 | HTTP | 설명 |
| - | - | - |
| `client.withdrawals().request(request)` | `POST /v1/withdrawals` | 출금 요청 (`reference_id` 필수) |
| `client.withdrawals().list(params)` | `GET /v1/withdrawals` | 커서 페이지네이션 |
| `client.withdrawals().listAll(params)` | `GET /v1/withdrawals` | 전체 페이지 자동 순회 |
| `client.withdrawals().get(withdrawalId)` | `GET /v1/withdrawals/{id}` | 출금 상세 조회 |

> [!NOTE]
>
> 모든 출금 승인은 **승인자(승인 키)** 서비스의 정책 엔진이 자동으로 결정합니다.
> 수동 승인 엔드포인트(`/v1/withdrawals/{id}/approve`)는 더 이상 제공되지 않으며,
> 정책상 보류된(`Held`) 출금은 coordinator의 출금 처리기가 주기적으로 승인자(승인 키)를
> polling하여 자동으로 `APPROVED` 또는 `FAILED`로 진행합니다.
> 이 때문에 `PENDING` 상태가 평소보다 길게 유지될 수 있습니다 (상한선: 승인자(승인 키) 측 TTL, 기본 24시간).

## 상태 흐름

`WithdrawalStatus`는 monotonic — 상태는 절대 되감기지 않습니다.
forward-compat용 `UNKNOWN` 변형이 있어, coordinator가 새 상태를 도입해도 역직렬화는 깨지지 않습니다.

```mermaid actions=false theme={null}
stateDiagram-v2
    [*] --> PENDING: request()
    PENDING --> APPROVED: 정책 자동 승인 (즉시 또는 후속 polling)
    APPROVED --> SIGNED: HSM 서명 완료 (TEE 게이트 검증 후)
    SIGNED --> BROADCAST: 노드 제출
    BROADCAST --> CONFIRMED: 온체인 확인
    PENDING --> FAILED: 정책 거부 또는 보류 TTL 만료
    APPROVED --> FAILED: 서명 실패
    SIGNED --> FAILED: 브로드캐스트 실패
    BROADCAST --> FAILED: 타임아웃 / revert
    CONFIRMED --> [*]
    FAILED --> [*]
```

각 상태에서 채워지는 nullable 필드는 `WithdrawalDetail`의 javadoc과 동일한 게이트를 따릅니다 — 예를 들어 `feeLamports`/`blockTime`은 `CONFIRMED` 도달 후에만 non-null입니다.

## 출금 요청

```java theme={null}
WithdrawalDetail withdrawal = client.withdrawals().request(
    WithdrawalRequest.builder()
        .walletId(walletId)
        .destination(SolanaAddress.of("7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgHkv"))
        .amount(500_000_000L)                             // 0.5 SOL
        .token("NATIVE_SOL")                              // 또는 "KRWC", mint
        .referenceId("withdrawal-2026-04-11-001")          // 멱등성 키 (필수)
        .memo("고객 출금 요청")
        .build());

System.out.println("출금 ID: " + withdrawal.withdrawalId());
System.out.println("상태: "    + withdrawal.status());     // → WithdrawalStatus.PENDING
```

## 자동 의식 서명 + 키 바인딩

출금 의식은 **dual-leg**입니다 — authority leg는 집중 지갑 권한 키로, gas leg는 가스대납 지갑 키로 서명합니다. 테넌트 클라이언트로 빌드한 경우 SDK가 다음을 자동 처리합니다:

1. `client.tenant().getOmnibusWallet()` + `getGasPayerWallet()`을 lazy 캐시로 1회만 조회.
2. 두 deposit address를 CBOR에 바인딩 — executor가 서명 직전 `(tenant_id, derivation_path)`로 HSM 키를 재조회해 등록된 공개키와 대조하므로, 잘못된 키로의 우회 서명을 막습니다.
3. token을 정규형(mint 또는 `NATIVE_SOL`)으로 canonicalise.
4. PKCS#11 키로 두 leg를 서명하고 `nonce_hex`/`timestamp`/`initiator_cbor_signature`/`gas_initiator_cbor_signature`를 채워 전송.

빌더에 `initiatorCborSignature(...)`를 미리 넣어두면 — 즉 사전 서명된 요청은 — 자동 서명 경로가 통째로 우회됩니다. HSM 오프로드 / 에어갭 승인 모듈의 출력을 그대로 던지는 흐름이 이쪽입니다.

## 보류된 출금의 자동 진행

승인자(승인 키) 정책 엔진이 즉시 자동 승인하지 않으면(`Held`), 출금은 `PENDING` 상태로 유지됩니다.
coordinator의 출금 처리기가 승인자(승인 키)를 주기적으로 polling하여 정책이 자동 승인 또는 거부 결정을 내릴 때까지 후속 진행을 대기합니다.
**SDK 사용자가 별도로 호출할 엔드포인트는 없으며**, `client.withdrawals().get()`으로 상태 변화를 관찰하면 됩니다.

`PENDING` 상한선은 승인자(승인 키) 측 TTL입니다(기본 24시간). TTL 만료 시 출금은 `FAILED`로 종결되며, 같은 의도로 재시도하려면 새 `reference_id`로 다시 요청해야 합니다 — 동일 `reference_id`로 재요청하면 멱등성 처리되어 기존 `FAILED` 행이 그대로 반환됩니다.

## 타입 기반 오류 처리

```java theme={null}
try {
    client.withdrawals().request(req);
} catch (NodewalletAuthException e) {
    // 서명 거부 — 키 갱신 / 시간 동기화 필요
    log.error("인증 실패 [{}]: {}", e.errorCode(), e.getMessage());

} catch (NodewalletApiException e) {
    switch (e.errorCode()) {
        case INSUFFICIENT_BALANCE -> {
            // e.details() = {"available": 100000000, "requested": 500000000}
            log.warn("잔액 부족: {}", e.details());
        }
        case POLICY_DENIED -> {
            // HTTP 403 — 정책 엔진이 즉시 거부 (금액·destination·시간대 등)
            // 보류(Held) 와 다름: Held는 PENDING으로 들어간 뒤 polling으로 결정됨
            log.warn("정책 위반으로 출금 즉시 거부");
        }
        case ACCOUNT_FROZEN -> log.warn("지갑 동결 — 운영자 확인 필요");
        case INVALID_ADDRESS -> log.error("destination 주소 형식 오류");
        case UNSUPPORTED_TOKEN -> log.error("지원하지 않는 token");
        case DUPLICATE_WITHDRAWAL, DUPLICATE_REQUEST -> {
            // 같은 reference_id로 이미 요청됨 — get()으로 기존 결과 조회
            log.info("중복 출금 요청 (멱등성 처리)");
        }
        default -> log.error("출금 실패 [{}]: {} (requestId={})",
            e.errorCode(), e.getMessage(), e.requestId());
    }
}
```

`ErrorCode.isAuthError()`는 `AUTH_MISSING`/`AUTH_INVALID`/`SIGNATURE_INVALID`/`SIGNATURE_EXPIRED`를 한 번에 분기할 때 유용합니다.

## 출금 상태 폴링

운영 환경에서는 폴링보다 **웹훅**을 권장합니다 — 다만 dev 환경 또는 fallback 경로에서는 다음 패턴을 쓸 수 있습니다.
보류된 출금은 승인자(승인 키) TTL(기본 24h)까지 `PENDING`을 유지할 수 있으므로 timeout을 충분히 잡거나 별도 비동기 큐로 따라가세요:

```java theme={null}
public WithdrawalDetail awaitConfirmation(UUID id, Duration timeout) {
    Instant deadline = Instant.now().plus(timeout);
    while (Instant.now().isBefore(deadline)) {
        WithdrawalDetail w = client.withdrawals().get(id);
        switch (w.status()) {
            case CONFIRMED, FAILED -> { return w; }
            default -> Thread.sleep(2_000);                   // PENDING / APPROVED / SIGNED / BROADCAST
        }
    }
    throw new TimeoutException("출금 확인 시간 초과: " + id);
}
```

`CONFIRMED` 도달 후엔 `txHash`, `feeLamports`, `signedAt`, `broadcastAt`, `confirmedAt`, `blockTime`이 모두 채워집니다 — 회계 보고에 그대로 사용할 수 있습니다.

> [!TIP]
>
> `referenceId`는 응답 객체에 보존됩니다 (`WithdrawalDetail#referenceId()`). 테넌트가 자체 발급한 요청 ID로 reconcile할 때 재조회 없이 매칭할 수 있도록 의도된 설계입니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.