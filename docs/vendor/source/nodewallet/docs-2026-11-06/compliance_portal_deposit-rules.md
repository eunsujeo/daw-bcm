> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 입금 통제

> `flow_type=deposit` 규칙 관리 — 비정상 입금 차단, VASP 화이트리스트, 첫 거래 쿨다운.

## 페이지 위치

**경로**: `/compliance/rules?flow=deposit` · **데이터**: `policy_rules WHERE flow_type='deposit'`

입금 트랜잭션은 이미 체인에 실행된 사건이므로 승인자가 입금 자체를 차단할 수는 **없습니다**. 입금 규칙은 입금이 발견된 후 **후속 스윕**의 정책 결정에 적용됩니다 — 입금 주소·금액·토큰 조합이 정책을 위반하면 스윕이 Held 또는 Deny 처리됩니다.

## 페이지 구성

```
┌────────────────────────────────────────────────────────────┐
│  입금 통제                                                  │
│  입금 거래에 적용되는 정책 규칙. 비정상 입금 차단·          │
│  고객별 첫 거래 쿨다운·VASP 화이트리스트 등.                │
├────────────────────────────────────────────────────────────┤
│  [규칙 종류 ▾] [활성 상태 ▾] [민트 ▾] [기간 ▾]             │
├────────────────────────────────────────────────────────────┤
│  ▼ 신규 규칙 등록 (폼)                                      │
├────────────────────────────────────────────────────────────┤
│  우선순위 │ 종류        │ 설정         │ 민트 │ 상태 │ ...  │
│  10       │ global_halt │ —            │  *   │ 활성 │      │
│  30       │ address_list│ allowlist ID │  *   │ 활성 │      │
│  ...                                                        │
└────────────────────────────────────────────────────────────┘
```

## 규칙 테이블 컬럼

| 컬럼 | 내용 |
| - | - |
| **우선순위** | 평가 순서 (낮을수록 먼저). 같은 priority 간 순서 보장 없음. |
| **종류** | 10종 중 하나. [규칙 레퍼런스](https://docs.nodeinfra.com/compliance/rules/global-halt.md) 참고. |
| **설정** | `config` JSON 의 사람 친화 요약 (예: "1 SOL / 1시간"). |
| **민트** | `*` (모든 토큰) 또는 특정 mint 주소·`NATIVE_SOL`. |
| **상태** | `활성` (녹색) / `비활성` (회색). |
| **생성 시각** | UTC → KST 변환 표시. |
| **생성자** | admin pubkey 의 첫 8자 (`a3f1b2c8`). hover 시 전체 pubkey. |
| **액션** | `편집` (비활성), `비활성화` / `재활성화`. |

## 권장 입금 규칙 세트

```mermaid actions=false theme={null}
flowchart TB
    classDef rule fill:#E3F2FD,stroke:#1976D2,color:#0D47A1
    classDef opt fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    R1["address_list (denylist)<br/>priority=20<br/>OFAC/UN 제재 명단"]:::rule
    R2["address_cooldown<br/>priority=60<br/>신규 주소 첫 24h 한도"]:::rule
    R3["per_tx_amount_limit<br/>priority=40<br/>이상치 단일 입금"]:::opt
    R4["expression<br/>priority=100<br/>특정 토큰만 허용"]:::opt
```

| 규칙 | 권장 priority | 사유 |
| - | - | - |
| [`address_list`](https://docs.nodeinfra.com/compliance/rules/address-list) (denylist) | 20 | 제재 명단 주소에서 들어온 입금은 무조건 차단해야 함 |
| [`address_cooldown`](https://docs.nodeinfra.com/compliance/rules/address-cooldown) | 60 | 신규 송금자(첫 거래)의 고액 입금은 쿨다운 |
| [`per_tx_amount_limit`](https://docs.nodeinfra.com/compliance/rules/per-tx-amount-limit) | 40 | 보고 임계치 초과 입금 분리 |
| [`expression`](https://docs.nodeinfra.com/compliance/rules/expression) | 100 | 화이트리스트 토큰만 허용 등 |

> **`global_halt` 의 입금 적용** — global\_halt 가 `flow_type=deposit` 으로 등록되면 **모든 입금된 자금의 스윕이 차단**됩니다. 이는 신규 입금 자체는 막지 않지만, 자금이 옴니버스 지갑으로 모이는 흐름을 일시정지하는 효과가 있습니다.

## 액션: 신규 규칙 등록

폼 상단의 3-컬럼 영역:

| 필드 | 내용 |
| - | - |
| **규칙 종류** | 10종 드롭다운. 선택 시 하단에 종류별 폼 필드가 펼쳐짐. |
| **대상 민트** | `*` (모든 토큰) 또는 `NATIVE_SOL` 또는 SPL mint 주소. |
| **우선순위** | 정수 (기본 0). [우선순위 설계 가이드](https://docs.nodeinfra.com/compliance/decision-lifecycle.md#우선순위-설계-가이드) 참고. |

규칙 종류를 선택하면 [규칙 레퍼런스](https://docs.nodeinfra.com/compliance/rules/global-halt.md) 의 config 필드가 폼에 펼쳐집니다.

**제출 동작**:

1. 콘솔이 폼 → JSON `{ flow_type: "deposit", rule_type, mint, priority, config }` 변환
2. Next.js Route Handler 가 console-api 로 중계 → WebAuthn 어설션 검증 후 승인자의 `POST /v1/admin/policies` 호출
3. 성공: 토스트 "✓ \[type] · \[id 앞 8자] 등록 완료" + 테이블 자동 새로고침
4. 실패: 토스트 "✗ \[error msg]" — 폼 값은 유지

## 액션: 비활성화 / 재활성화

**확인 다이얼로그** — 충돌 방지를 위해 항상 확인 단계 거침.

```
정책을 비활성화 하시겠습니까?
id: a3f1b2c8-1234-5678-9abc-def012345678
```

확인 시 `POST /v1/admin/policies/{id}/disable` 호출. DB 업데이트 후 hot reload 가 즉시 반영됩니다 (다음 평가부터 무시).

**비활성화는 삭제가 아님** — 행은 `policy_rules` 에 남아있고 변경은 `policy_change_log` 에 INSERT 됩니다. 감사 추적이 보존됩니다.

## 필터 (개발 중)

상단의 필터 바 (`규칙 종류`, `활성 상태`, `민트`, `기간`) 는 현재 플레이스홀더 상태입니다. 곧 활성화됩니다.

## 연관 페이지

> [card] [결정 이력](https://docs.nodeinfra.com/compliance/portal/transactions.md)
>
> 이 페이지에서 만든 규칙이 실제로 적용된 결과를 시간순으로 확인.

> [card] [활동 로그](https://docs.nodeinfra.com/compliance/portal/activity-log.md)
>
> 규칙 등록·변경 이력 — 누가, 언제, 무엇을, IP/UA 포함.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.