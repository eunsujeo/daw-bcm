> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 출금 통제

> `flow_type=withdrawal` 규칙 관리 — 한도, 이중승인, OFAC, 영업시간 제한.

## 페이지 위치

**경로**: `/compliance/rules?flow=withdrawal` · **데이터**: `policy_rules WHERE flow_type='withdrawal'`

출금은 컴플라이언스의 **가장 중요한 통제 지점**입니다. 체인 서명이 발생하기 직전이므로, 이 단계에서 차단하면 자금 유출을 원천 봉쇄할 수 있습니다.

## 권장 출금 규칙 세트

은행·PG·증권사 등 업권별로 우선순위와 한도값은 다르지만, 다음 6개 규칙 조합이 가장 일반적입니다.

```mermaid actions=false theme={null}
flowchart TB
    classDef incident fill:#FFE0B2,stroke:#F57C00,color:#212121
    classDef static fill:#E3F2FD,stroke:#1976D2,color:#0D47A1
    classDef limit fill:#F5F5F5,stroke:#BDBDBD,color:#212121
    classDef manual fill:#E1BEE7,stroke:#7B1FA2,color:#212121

    R1["global_halt<br/>priority=10<br/>사고 대응"]:::incident
    R2["address_list (denylist)<br/>priority=20<br/>OFAC/UN 제재"]:::static
    R3["time_window<br/>priority=30<br/>영업시간 (09~18 KST)"]:::static
    R4["daily_withdrawal_limit<br/>priority=40<br/>일 한도 1억"]:::limit
    R5["per_tx_amount_limit<br/>priority=50<br/>건당 1천만원"]:::limit
    R6["approval_tier<br/>priority=80<br/>천만원 초과 = SINGLE_APPROVE"]:::manual

    R1 --> R2 --> R3 --> R4 --> R5 --> R6
```

| 규칙 | 권장 priority | 효과 |
| - | - | - |
| [`global_halt`](https://docs.nodeinfra.com/compliance/rules/global-halt) | 10 | 사고 발생 시 한 번에 출금 정지 (`is_active=true` 토글로 발화·해제) |
| [`address_list`](https://docs.nodeinfra.com/compliance/rules/address-list) denylist | 20 | OFAC SDN · UN consolidated list 주소 차단 |
| [`time_window`](https://docs.nodeinfra.com/compliance/rules/time-window) | 30 | 영업시간 외 출금 차단 (예: 09:00 \~ 18:00 KST) |
| [`daily_withdrawal_limit`](https://docs.nodeinfra.com/compliance/rules/daily-withdrawal-limit) | 40 | 지갑당 일일 누적 한도 |
| [`per_tx_amount_limit`](https://docs.nodeinfra.com/compliance/rules/per-tx-amount-limit) | 50 | 건당 금액 상한 |
| [`approval_tier`](https://docs.nodeinfra.com/compliance/rules/approval-tier) | 80 | 일정 금액 초과 시 수동 승인 |

> **고객 등급 차등** — 단일 한도값 대신 고객 tier 별로 다른 한도를 적용하려면 [`expression`](https://docs.nodeinfra.com/compliance/rules/expression) 으로 `wallet_id ∈ tier_A_wallets` 조건 분기를 사용하거나, 한도 규칙을 mint·wallet 조합별로 여러 행 등록하세요.

## 출금 결정 흐름

```mermaid actions=false theme={null}
sequenceDiagram
    autonumber
    participant SDK as Spring + Java SDK
    participant COORD as 코디네이터
    participant APP as 승인자
    participant ENC as SGX 게이트
    participant EHSM as 실행 HSM

    SDK->>COORD: POST /withdrawals (개시 키 서명)
    COORD->>COORD: 잔액·일일누적 사전계산
    COORD->>APP: POST /v1/evaluate
    APP->>APP: priority 오름차순 평가
    alt 모든 통과
        APP->>APP: HSM 승인 키 co-sign
        APP-->>COORD: AutoApprove + approver_sig
        COORD->>ENC: CBOR IPC (개시·승인 서명 검증)
        ENC-->>COORD: 인가 영수증
        COORD->>EHSM: PKCS#11 C_Sign (실행 키)
        EHSM-->>COORD: 체인 서명
        COORD-->>SDK: 202 Accepted
    else Deny
        APP-->>COORD: Deny(reason)
        COORD-->>SDK: 400 Bad Request
    else Held (approval_tier 등)
        APP-->>COORD: Held
        COORD->>COORD: 백오프 폴링 시작
    end
```

## 규칙 작성 시 주의사항

### 한도값 단위

**`amount` 단위는 lamports** 입니다 (1 SOL = 1,000,000,000 lamports). SPL 토큰은 토큰별 decimals 를 따릅니다 — USDC 는 6 decimals 이므로 100 USDC = 100,000,000 단위.

폼에 직접 입력할 때 lamports/raw units 값을 입력해야 합니다. 토큰별 변환표는 [규칙 레퍼런스 — 단위 표기](https://docs.nodeinfra.com/compliance/rules/per-tx-amount-limit.md) 참고.

### `mint` 와일드카드

* `mint = "*"` — 모든 토큰에 적용
* `mint = "NATIVE_SOL"` — 네이티브 SOL 만
* `mint = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"` — 특정 SPL 토큰만 (USDC 예시)

`*` 와일드카드는 `WalletPolicy` 정책의 전용 식별자입니다. 자세한 의미는 [`WalletPolicy.mint`](https://github.com/nodeinfra/nodewallet/blob/master/services/CLAUDE.md) 의 allowlisted exception 참고.

### Held 의 의미

`approval_tier` 가 `SINGLE_APPROVE` 또는 `QUORUM_2_OF_3` 로 설정된 구간에 해당하는 출금은 **자동 거부되지 않고 보류**됩니다. 코디네이터가 24시간까지 폴링하며 재평가합니다 — 그 사이 운영자가 규칙을 수정하거나 한도를 조정하면 Held 가 해소됩니다. 자세한 동작은 [결정 라이프사이클 — Held](https://docs.nodeinfra.com/compliance/decision-lifecycle.md#held-자동-결정-보류) 참고.

## 시뮬레이션 (개발 중)

새 규칙을 등록하기 전에 과거 거래에 대해 dry-run 으로 영향을 확인하는 시뮬레이터가 준비 중입니다. 출시 전까지는 다음 절차를 권장합니다.

1. 신규 규칙을 비활성 상태(`is_active: false`)로 등록
2. SQL 로 직접 dry-run: `policy_decisions` 에 대해 신규 규칙의 평가 결과를 별도 계산
3. 영향 확인 후 콘솔에서 재활성화

## 연관 페이지

> [card] [결정 이력](https://docs.nodeinfra.com/compliance/portal/transactions.md)
>
> 출금 결정 결과를 시간순 + 거부 사유별로 확인.

> [card] [규칙 레퍼런스](https://docs.nodeinfra.com/compliance/rules/global-halt.md)
>
> 10종 규칙의 config 스키마와 평가 로직 상세.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.