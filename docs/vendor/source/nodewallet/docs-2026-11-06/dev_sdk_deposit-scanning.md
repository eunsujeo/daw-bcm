> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 입금 조회

> 커서 기반 페이지네이션으로 입금 내역 스캔

`DepositApi`는 **읽기 전용**입니다. 스윕(자금 이동)은 더 이상 입금 단위 작업이 아니라 지갑 단위의 의식이며, [`client.sweeps()`](https://docs.nodeinfra.com/dev/sdk/sweeps)에서 다룹니다. AML 보류는 **승인자(승인 키)** 서비스의 정책 엔진이 자동으로 결정·해소하므로 SDK에 노출되는 수동 hold/release 흐름은 없습니다.

| 메서드 | HTTP | 설명 |
| - | - | - |
| `client.deposits().list(params)` | `GET /v1/deposits` | 입금 커서 페이지네이션 |
| `client.deposits().listAll(params)` | `GET /v1/deposits` | 전체 페이지 자동 순회 |
| `client.deposits().get(depositId)` | `GET /v1/deposits/{id}` | 입금 상세 조회 |

## 상태

`DepositStatus`는 입금 자체의 장부 상태만 표현합니다. 스윕 진행 상태는 의도적으로 노출하지 않습니다 — `client.sweeps().get(batchId)`로 직접 조회하세요.

| 값 | 의미 |
| - | - |
| `PENDING` | 체인에서 감지했으나 아직 사용자 계정에 크레딧되지 않음. 승인자(승인 키) 정책 엔진의 결정 대기 — 즉시 통과되거나, 보류된(`Held`) 동안 polling을 통해 후속 진행됩니다. |
| `CREDITED` | 크레딧 완료. ledger의 deposit-pair 게시 완료. 스윕 가능. |
| `FAILED` | 정책 거부 또는 보류 TTL 만료로 영구 거부. 크레딧이 발생하지 않으며 보상 ledger 항목도 없음. |
| `UNKNOWN` | forward-compat 폴백. coordinator가 새 상태를 도입하면 역직렬화 실패 대신 이 값으로 매핑됩니다. |

```mermaid actions=false theme={null}
stateDiagram-v2
    direction LR
    [*] --> PENDING: 온체인 감지
    PENDING --> CREDITED: 정책 자동 승인 (즉시 또는 후속 polling)
    PENDING --> FAILED: 정책 거부 / 보류 TTL 만료
    CREDITED --> [*]
    FAILED --> [*]
```

> [!NOTE]
>
> 보류된 입금은 출금과 마찬가지로 **`PENDING` 상태로 유지**되며, 승인자(승인 키) 서비스가 polling 루프에서 자동으로 `CREDITED` 또는 `FAILED`로 전이시킵니다. SDK 사용자가 호출할 수동 release 엔드포인트는 없으며, `client.deposits().get()`으로 상태 변화를 관찰하면 됩니다. `PENDING` 상한선은 승인자(승인 키) 측 TTL(기본 24시간)입니다.

## 입금 목록 조회

```java theme={null}
ListResponse<DepositDetail> page = client.deposits().list(
    ListParams.builder()
        .limit(50)
        .status(DepositStatus.CREDITED)
        .build());

for (DepositDetail d : page.items()) {
    System.out.printf("%s  amount=%d token=%s%n",
        d.depositId(), d.amount(), d.token().value());
}
```

## 전체 입금 내역 순회

`listAll()`은 페이지를 자동으로 따라갑니다 — 재처리 잡이나 야간 정합 검증에 적합합니다.

```java theme={null}
for (DepositDetail d : client.deposits().listAll(
        ListParams.builder().status(DepositStatus.CREDITED).build())) {
    reconcile(d);
}
```

### 수동 페이지네이션 (상세 제어)

페이지 단위로 직접 제어해야 하는 경우 — 예: 한 페이지마다 트랜잭션 커밋:

```java theme={null}
ListParams params = ListParams.builder()
    .limit(100)
    .status(DepositStatus.CREDITED)
    .build();

while (true) {
    ListResponse<DepositDetail> page = client.deposits().list(params);
    page.items().forEach(this::reconcile);
    if (!page.hasMore()) break;
    params = ListParams.builder()
        .limit(100)
        .status(DepositStatus.CREDITED)
        .cursor(page.cursor())
        .build();
}
```

## 입금 상세 조회

```java theme={null}
DepositDetail d = client.deposits().get(depositId);
// d.status()         → DepositStatus.{PENDING, CREDITED, FAILED}
// d.txHash()         → 온체인 inbound 트랜잭션 시그니처(Solana base58) — 테넌트가 자체 RPC와 대조할 때 사용
// d.senderAddress()  → 발신자 주소 (null 가능 — 일부 SPL 경로는 발신자가 익명)
// d.depositAddress() → 입금 받은 사용자 지갑 주소 (= wallet.depositAddress())
```

> [!TIP]
>
> `DepositDetail`에는 스윕 링크가 없습니다. 어느 입금이 어느 sweep batch에 묶였는지 추적하려면 [스윕](https://docs.nodeinfra.com/dev/sdk/sweeps.md) 페이지의 `client.sweeps().listAll()`로 batch 측에서 시간 범위로 매칭하세요. 이 비대칭은 N:1 batched sweep 모델에서 per-deposit 가스 회계가 의미를 잃기 때문에 의도적으로 둔 것입니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.