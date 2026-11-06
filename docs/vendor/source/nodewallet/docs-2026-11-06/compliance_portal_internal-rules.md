> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 내부 거래 통제

> `flow_type=transfer` 규칙 관리 — 테넌트 내부 지갑 간 이동의 빈도 및 승인 단계 제어.

## 페이지 위치

**경로**: `/compliance/rules?flow=transfer` · **데이터**: `policy_rules WHERE flow_type='transfer'`

내부 이체(Transfer)는 **체인 트랜잭션이 아닙니다**. 동일 테넌트 내의 두 지갑 사이에서 자금이 이동하는 원장 상의 사건이며, 체인에 나가는 대신 엔클레이브의 `verify_and_authorize` 영수증이 [감사 로그 Layer 1](https://docs.nodeinfra.com/security/ops/audit-logs.md) 에 기록됩니다.

따라서 내부 이체에서 `address_list` (외부 주소 차단 명단) 같은 규칙은 의미가 없습니다 — 모든 대상이 내부 지갑이기 때문입니다.

## 적합한 규칙

| 규칙 | 사용 사례 |
| - | - |
| [`global_halt`](https://docs.nodeinfra.com/compliance/rules/global-halt) | 내부 이체 일시 정지 (서비스 점검, 사고 대응) |
| [`per_tx_amount_limit`](https://docs.nodeinfra.com/compliance/rules/per-tx-amount-limit) | 단일 내부 이체 금액 상한 (실수 방지) |
| [`daily_withdrawal_limit`](https://docs.nodeinfra.com/compliance/rules/daily-withdrawal-limit) | 내부 이체에도 일일 누적 한도 적용 가능 |
| [`velocity_limit`](https://docs.nodeinfra.com/compliance/rules/velocity-limit) | 고빈도 내부 이체 차단 (FDS) |
| [`velocity_window`](https://docs.nodeinfra.com/compliance/rules/velocity-window) | 짧은 시간 내 다수 내부 이체 차단 |
| [`approval_tier`](https://docs.nodeinfra.com/compliance/rules/approval-tier) | 일정 금액 이상 내부 이체 시 수동 승인 |
| [`time_window`](https://docs.nodeinfra.com/compliance/rules/time-window) | 영업시간 외 내부 이체 차단 |
| [`expression`](https://docs.nodeinfra.com/compliance/rules/expression) | `wallet_id ∈ 핫월렛 묶음` 같은 커스텀 |

## 부적합한 규칙

| 규칙 | 이유 |
| - | - |
| `address_list` (denylist) | 모든 대상이 내부 주소이므로 외부 제재 리스트와 무관 |
| `address_cooldown` | 내부 지갑은 "신규 주소" 개념이 없음 (테넌트가 직접 생성) |

이 두 규칙도 등록은 가능하지만 평가 의미가 거의 없습니다. `address_list` 를 화이트리스트 모드로 쓰면 "허용된 hot wallet 으로만 이동" 같은 패턴은 가능하지만, 같은 패턴은 `expression` 으로 더 명확하게 표현됩니다.

## 권장 내부 규칙 세트

```mermaid actions=false theme={null}
flowchart TB
    classDef rule fill:#E3F2FD,stroke:#1976D2,color:#0D47A1

    R1["global_halt<br/>priority=10<br/>긴급 차단"]:::rule
    R2["per_tx_amount_limit<br/>priority=40<br/>건당 10억"]:::rule
    R3["velocity_window<br/>priority=60<br/>5분 내 10건 제한"]:::rule
    R4["expression<br/>priority=100<br/>hot→cold 방향만 허용"]:::rule

    R1 --> R2 --> R3 --> R4
```

## 옴니버스 ↔ 사용자 지갑

내부 이체의 가장 흔한 패턴은 다음 둘입니다.

1. **옴니버스 → 사용자 지갑** — 사용자가 출금 요청 시 옴니버스에서 임시 출금용 지갑으로 자금 이동 (이 경우 외부 출금은 별도 `flow_type=withdrawal` 결정)
2. **사용자 입금 지갑 → 옴니버스** — 입금 받은 자금을 옴니버스로 정리 (스윕). 단, 스윕은 체인 트랜잭션이므로 `flow_type=deposit` 또는 별도 처리.

내부 규칙은 위 첫 패턴 중심으로 설계하세요. 옴니버스에서 사용자 지갑으로의 이동은 운영자 의도가 직접 반영된 행위이므로 한도·빈도 통제가 의미 있습니다.

## 규칙 등록 폼

폼은 [입금 통제](https://docs.nodeinfra.com/compliance/portal/deposit-rules.md#액션-신규-규칙-등록) 와 동일하며, `flow_type` 만 `transfer` 로 자동 설정됩니다.

## 연관 페이지

> [card] [3-키 다중서명](https://docs.nodeinfra.com/security/architecture/multisig.md)
>
> 내부 이체는 `개시 키` + `승인 키` 만 사용 — 체인 서명 없음.

> [card] [결정 이력](https://docs.nodeinfra.com/compliance/portal/transactions.md)
>
> 내부 이체 결정 결과 (작업 컬럼이 "내부송금" 으로 표시).


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.