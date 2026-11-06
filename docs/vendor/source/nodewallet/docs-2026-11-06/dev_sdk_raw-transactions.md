> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 원시 트랜잭션 (unsafe)

> 직접 빌드한 Solana 트랜잭션을 노드월렛 키로 서명·브로드캐스트

> [!WARNING]
>
> 이 API는 **이름 그대로 unsafe** — 노드월렛이 ledger·정책·멱등성 모델을 우회해 임의의 Solana 트랜잭션을 서명·브로드캐스트합니다.
> 서명 후엔 책임이 전적으로 호출자에게 넘어가며, 잘못된 트랜잭션은 회복할 수 없습니다.
> 일반적인 자금 이동은 **반드시** [내부 이체](https://docs.nodeinfra.com/dev/sdk/transfers.md), [출금](https://docs.nodeinfra.com/dev/sdk/withdrawals.md), [스윕](https://docs.nodeinfra.com/dev/sdk/sweeps.md)을 사용하세요.
> unsafe 경로는 SPL governance, 일회성 마이그레이션, 신상품 통합 같이 표준 흐름이 표현하지 못하는 시나리오 전용입니다.

`SendApi`는 호출자가 미리 직렬화한 Solana 트랜잭션 메시지를 받아 그대로 서명·전송합니다. 노드월렛의 ledger·잔액 검증·정책 엔진은 이 경로를 통과하지 않습니다 — 정책으로 강제하고 싶은 룰은 호출 전 호출자 측에서 검증해야 합니다.

| 메서드 | HTTP | 설명 |
| - | - | - |
| `client.sends().create(request)` | `POST /v1/unsafe-raw-transactions` | 원시 트랜잭션 서명·브로드캐스트 (`reference_id` 필수) |
| `client.sends().list(params)` | `GET /v1/unsafe-raw-transactions` | 커서 페이지네이션 |
| `client.sends().listAll(params)` | `GET /v1/unsafe-raw-transactions` | 전체 페이지 자동 순회 |
| `client.sends().get(rawTransactionId)` | `GET /v1/unsafe-raw-transactions/{id}` | 단건 조회 |

## 상태 흐름

`SendStatus`는 `QUEUED → SIGNED → BROADCAST → CONFIRMED`(또는 임의 단계에서 `FAILED`)로 진행됩니다. forward-compat용 `UNKNOWN` 변형 포함.

```mermaid actions=false theme={null}
stateDiagram-v2
    [*] --> QUEUED: create()
    QUEUED --> SIGNED: HSM 서명 (TEE 게이트 검증 후)
    SIGNED --> BROADCAST: 노드 제출
    BROADCAST --> CONFIRMED: 온체인 확인
    QUEUED --> FAILED
    SIGNED --> FAILED
    BROADCAST --> FAILED
    CONFIRMED --> [*]
    FAILED --> [*]
```

## 트랜잭션 빌드 → 서명·브로드캐스트

`transaction` 필드는 base64로 인코딩한 Solana 트랜잭션 메시지(미서명)입니다. `solanaj` 또는 자체 빌더로 생성한 후 그대로 넘기세요.

```java theme={null}
String txBase64 = buildTransactionMyself();           // 호출자가 빌드

CreateSendResponse response = client.sends().create(
    new CreateSendRequest(
        walletId,
        txBase64,
        "spl-governance-vote-2026-04-11"              // 멱등성 키 (필수)
    ));

System.out.println("raw_transaction_id: " + response.rawTransactionId());
System.out.println("상태: "               + response.status());        // → SendStatus.QUEUED
```

## 멱등성

`reference_id`는 **필수**입니다. 동일 키 재시도 시 기존 행이 반환되며, 이미 브로드캐스트된 트랜잭션이 두 번 제출되는 일은 발생하지 않습니다.

서명 시점에 `wallet_id`와 결합되므로 **(walletId, referenceId) 쌍이 결정적**이도록 만드세요 — 같은 의도 두 호출이 같은 키를 쓰도록 비즈니스 식별자를 포함시키는 것이 표준입니다.

## 단건 조회 / 폴링

```java theme={null}
SendDetail s = client.sends().get(response.rawTransactionId());
// s.status()        → QUEUED / SIGNED / BROADCAST / CONFIRMED / FAILED
// s.txHash()        → Solana 시그니처 (BROADCAST 이후)
// s.errorMessage()  → FAILED일 때만 채워짐
// s.signedAt() / broadcastAt() / confirmedAt() — lifecycle별 nullable
```

폴링 패턴은 [출금](https://docs.nodeinfra.com/dev/sdk/withdrawals.md)·[스윕](https://docs.nodeinfra.com/dev/sdk/sweeps.md)과 동일합니다 — `CONFIRMED`/`FAILED` 도달 시점까지 지수 백오프로 `get`을 호출하세요. 운영 환경에서는 웹훅을 권장합니다.

## 무엇을 검증해야 하는가

unsafe 경로를 쓰기로 했다면, 노드월렛이 더 이상 해주지 않는 검증을 호출자가 직접 책임집니다. 최소 체크리스트:

* **잔액·수수료** — 서명 대상 지갑에 충분한 SOL/토큰이 있는가? 가스대납 지갑이 fee를 부담할 수 있는가?
* **destination** — KYC/제재 대상은 아닌가? 자체 정책 엔진을 통과했는가?
* **메시지 구조** — 의도한 instruction만 포함하는가? 다른 권한이 끼워넣어지지 않았는가?
* **recent\_blockhash** — 만료 임박이면 빌드 시점부터 다시 — coordinator는 stale blockhash로 인한 실패를 감춰주지 않습니다.
* **멱등성 키 결정성** — UUID v4를 매번 생성하면 멱등성을 잃습니다.

이런 검증을 추상화한 정책 엔진이 필요하다면 [내부 이체](https://docs.nodeinfra.com/dev/sdk/transfers.md)·[출금](https://docs.nodeinfra.com/dev/sdk/withdrawals.md)이 그 자리이며, 표준 흐름으로 표현 가능한 모든 작업은 그쪽으로 보내야 합니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.