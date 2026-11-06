> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 스윕

> 사용자 지갑의 누적 입금을 집중 지갑으로 의식 서명하여 일괄 이동

스윕은 사용자 지갑(USER)에 누적된 `CREDITED`-but-unswept 입금을 \*\*집중 지갑(omnibus)\*\*으로 옮기는 단일 Solana 트랜잭션입니다.
SDK의 의식 단위는 **입금이 아니라 지갑** — 한 지갑이 가진 모든 미스윕 입금이 한 번의 의식·한 번의 batch 행·한 번의 온체인 전송으로 묶입니다.

| 메서드 | HTTP | 설명 |
| - | - | - |
| `client.sweeps().sweepWallet(walletId)` | `POST /v1/sweeps` | 한 지갑을 즉시 스윕 |
| `client.sweeps().sweepWallet(walletId, clientRequestId)` | `POST /v1/sweeps` | 멱등성 키와 함께 스윕 |
| `client.sweeps().sweepWallets(List<UUID>)` | `POST /v1/sweeps` | 여러 지갑을 한 HTTP로 일괄 |
| `client.sweeps().get(batchId)` | `GET /v1/sweep-batches/{id}` | batch 단건 조회 (체인 진행 폴링) |
| `client.sweeps().list(params)` | `GET /v1/sweep-batches` | batch 커서 페이지네이션 |
| `client.sweeps().listAll(params)` | `GET /v1/sweep-batches` | 전체 페이지 자동 순회 |

> [!NOTE]
>
> 스윕 의식은 **테넌트 principal**만 시작할 수 있습니다.
> `adminId(...)`로 빌드한 admin 클라이언트가 `sweepWallet`을 호출하면 `IllegalStateException`이 즉시 발생합니다.

## 의식 흐름

`sweepWallet`은 다음을 한 번에 수행합니다:

1. `GET /v1/wallets/{id}/unswept-amount` — 해당 지갑의 미스윕 합계와 token을 가져옴.
2. 합계가 0이면 HTTP를 보내지 않고 즉시 `REJECTED` + `WALLET_NO_UNSWEPT`로 단락.
3. 집중·가스대납 주소를 lazy 캐시에서 조회 (테넌트당 1회).
4. 위 5개 값(walletId, depositAddress, amount, canonical token, omnibus, gasPayer)을 바인딩한 **dual-leg CBOR**(authority leg + gas leg)을 PKCS#11 키로 서명.
5. `POST /v1/sweeps`로 전송. coordinator가 `sweep_batches` 행을 `PENDING`으로 적재하면 즉시 `ACCEPTED`로 응답.

```mermaid actions=false theme={null}
stateDiagram-v2
    direction LR
    [*] --> PENDING: POST /v1/sweeps
    PENDING --> BROADCAST: HSM 서명 + 노드 제출
    BROADCAST --> CONFIRMED: 온체인 확인
    BROADCAST --> PENDING: stale 회복 (재서명)
    BROADCAST --> FAILED: 타임아웃 / revert
    BROADCAST --> EXPIRED: blockhash 만료
    CONFIRMED --> [*]
    FAILED --> [*]
    EXPIRED --> [*]
```

`SweepBatchStatus`는 `PENDING`, `BROADCAST`, `CONFIRMED`, `FAILED`, `EXPIRED`, 그리고 forward-compat용 `UNKNOWN` 변형을 가집니다.

## 단일 지갑 스윕

```java theme={null}
SweepResult result = client.sweeps().sweepWallet(walletId);

switch (result.status()) {
    case ACCEPTED -> {
        // batch_id, deposit_count, amount 채워짐 — 이후 폴링 핸들
        System.out.printf("batch=%s deposits=%d amount=%d%n",
            result.batchId(), result.depositCount(), result.amount());
    }
    case REJECTED -> {
        SweepError err = result.error();
        log.warn("스윕 거부 [{}]: {}", err.code(), err.message());
    }
    case UNKNOWN -> log.warn("알 수 없는 결과 상태 — SDK 갱신 필요");
}
```

## 멱등성 (`clientRequestId`)

`clientRequestId`는 테넌트 범위에서 unique한 키입니다. coordinator가 walletId와 결합해 `sweep_batches.client_request_id`를 채우므로, **동일한 키 + 동일한 walletId** 재시도는 기존 batch를 그대로 반환합니다.

```java theme={null}
// 지갑별로 결정적인 키 — 운영 잡이 재실행돼도 중복 batch가 만들어지지 않음
String reqId = "nightly-sweep-" + LocalDate.now() + "-" + walletId;
SweepResult r = client.sweeps().sweepWallet(walletId, reqId);
```

키 없이 호출(`sweepWallet(walletId)` 단일 인자)하는 경우 coordinator가 매번 새 batch를 시도합니다. 동일 지갑에서 진행 중인 batch가 있으면 `ALREADY_IN_FLIGHT`로 거부됩니다.

## 일괄 스윕

여러 지갑을 한 HTTP 호출로 처리합니다. 각 지갑은 **자신만의 dual-leg CBOR**로 서명되며, 결과는 입력 순서대로 슬롯에 매핑됩니다.

```java theme={null}
List<UUID> walletIds = activeUserWallets();   // 예: 200개

SweepBatchResponse response = client.sweeps().sweepWallets(walletIds);

for (int i = 0; i < walletIds.size(); i++) {
    SweepResult r = response.results().get(i);
    if (r.status() == SweepResultStatus.ACCEPTED) {
        recordPendingBatch(r.batchId(), r.depositCount(), r.amount());
    } else {
        recordRejection(walletIds.get(i), r.error().code(), r.error().message());
    }
}
```

미스윕 잔액이 0인 지갑은 SDK가 HTTP에 포함시키지 않고 슬롯에 `REJECTED` + `WALLET_NO_UNSWEPT`를 채워 반환합니다 — 200개 지갑 중 30개만 실제 미스윕이 있다면 1번의 HTTP 호출로 30개 batch만 만들어지고, 나머지 170개는 SDK 측 단락 응답으로 회신됩니다.

## 안정적인 오류 코드

`SweepResult.error().code()`는 문자열이지만 다음 값들은 안정 계약입니다 — 자동 재시도/트리아지 분기에 직접 사용할 수 있습니다:

| 코드 | 의미 | 권장 처리 |
| - | - | - |
| `WALLET_NO_UNSWEPT` | 서명 시점에 미스윕 입금 0 (혹은 병렬 스윕에 졌음) | 무시. 다음 주기에 재시도 |
| `MANIFEST_STALE` | 서명한 amount가 coordinator가 본 합계와 다름 (타이밍 race) | 미스윕 합계 재조회 후 재서명 |
| `AUTHORITY_POLICY_DENIED_OR_REQUIRES_APPROVAL` | authority leg에 승인자 공동서명 미달 | 정책 콘솔에서 승인 후 재시도 |
| `WALLET_NO_DEPOSIT_ADDRESS` | 지갑에 deposit address가 매핑되지 않음 (운영 이슈) | 운영자에 에스컬레이션 |
| `ALREADY_IN_FLIGHT` | 같은 지갑에 진행 중인 batch가 있음 | `clientRequestId`를 사용하거나 polling으로 종결 대기 |

## 체인 진행 폴링

`SweepResult.batchId()`를 핸들로 사용해 batch row를 폴링합니다. `ACCEPTED` 직후엔 timestamp 필드가 모두 `null`이고, lifecycle이 진행될수록 채워집니다.

```java theme={null}
public SweepBatchDetail awaitConfirmation(UUID batchId, Duration timeout) {
    Instant deadline = Instant.now().plus(timeout);
    while (Instant.now().isBefore(deadline)) {
        SweepBatchDetail b = client.sweeps().get(batchId);
        switch (b.status()) {
            case CONFIRMED, FAILED, EXPIRED -> { return b; }
            default -> Thread.sleep(2_000);
        }
    }
    throw new TimeoutException("스윕 확인 시간 초과: " + batchId);
}
```

`SweepBatchDetail`은 batch 단위 회계에 필요한 필드를 모두 노출합니다:

* `batchId`, `tenantId`, `status`
* `txHash` — Solana 시그니처 (`BROADCAST` 이후)
* `feeLamports` — 실제 지불된 fee (`CONFIRMED` 이후)
* `priorityFeeMicrolamports` — authorise-time에 캡처된 priority fee (항상 존재, primitive `long`)
* `authorizedAt`, `broadcastAt`, `confirmedAt`, `blockTime`

> [!TIP]
>
> 운영 환경에선 폴링보다 **웹훅**을 권장합니다. batch 상태 전이 시 노드월렛이 등록된 URL로 통지를 보냅니다. 폴링은 dev 환경 또는 fallback 경로에서만 사용하세요.

## 일괄 조회

```java theme={null}
ListResponse<SweepBatchDetail> page = client.sweeps().list(
    ListParams.builder()
        .limit(100)
        .status(SweepBatchStatus.CONFIRMED)
        .build());
```

`status` 필터로 좁히지 않으면 `PENDING`/`BROADCAST` 등 모든 lifecycle 단계가 섞여 들어옵니다. 회계 보고서엔 `CONFIRMED`만, 운영 대시보드엔 `PENDING` + `BROADCAST`만 — 식으로 쿼리를 분리하는 편이 안전합니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.