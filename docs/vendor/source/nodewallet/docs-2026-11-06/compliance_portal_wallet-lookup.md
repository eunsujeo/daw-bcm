> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 지갑 조회

> 주소·UUID 로 단일 지갑의 90일 활동 타임라인 + 정책 결정 이력.

## 페이지 위치

**경로**: `/compliance/wallet-lookup` · **데이터**: `walletdb.wallets` + `policy_decisions` 조인

특정 고객·지갑에 대한 KYC·AML 조회 요청이 들어왔을 때 사용하는 페이지입니다. 주소 또는 wallet UUID 를 입력하면 지갑의 메타데이터와 최근 30개 활동의 타임라인이 표시됩니다.

## 검색 인터페이스

```
┌──────────────────────────────────────────────────────────────────┐
│  지갑 조회                                                        │
│  Solana 주소 또는 wallet UUID 로 검색하세요.                     │
├──────────────────────────────────────────────────────────────────┤
│  [ 주소 또는 UUID 입력 .................. ] [ 조회 ]             │
└──────────────────────────────────────────────────────────────────┘
```

**입력 형식**:

| 형식 | 예시 |
| - | - |
| Solana 주소 (base58) | `8FE7p3R2qN1xzybapC8G4wEGGkZwyTDt1vJsK3MnA9bC` |
| Wallet UUID | `a3f1b2c8-1234-5678-9abc-def012345678` |

**북마크 가능** — 검색 결과는 `?address=...` 또는 `?id=...` 쿼리스트링으로 URL 에 반영됩니다. 동일 URL 을 다시 열면 같은 결과가 재현됩니다.

## 검색 결과 — 지갑 헤더 카드

지갑을 찾으면 상단에 헤더 카드가 표시됩니다.

| 필드 | 의미 |
| - | - |
| **레이블** | `wallets.label` 또는 fallback 으로 `4...4` 축약 주소 |
| **주소** | 전체 base58 + copy 버튼 |
| **체인** | Solana 만 지원 (`wallets.chain`) |
| **주 자산** | `wallets.primary_mint` ticker — 예: SOL, USDC |
| **잔액** | 현재 잔액 (`wallets.balance` + decimals 변환) |
| **90일 거래 수** | 최근 90일 입금·출금·내부송금 합산 |

## 타임라인 테이블

헤더 카드 아래에 최근 **30건의 활동**이 시간 역순으로 표시됩니다.

| 컬럼 | 내용 |
| - | - |
| **시각** | KST |
| **유형** | "입금" / "출금" / "내부송금" |
| **금액** | 단위 변환 적용 |
| **상대 주소** | 외부 주소(입금: 송금자 / 출금: 수신자) — `4...4` 축약 |
| **판정** | 정책 결정 결과 (자동 승인 / 보류 / 차단) |
| **거래 ID** | `request_id` 앞 8자 |

타임라인은 [결정 이력](https://docs.nodeinfra.com/compliance/portal/transactions.md) 의 행 중 해당 지갑에 관한 것만 추출한 뷰입니다.

## 비어있는 결과

| 상태 | 표시 |
| - | - |
| 검색어 없음 | "Solana 주소 또는 wallet UUID 를 입력하세요." |
| 매치 없음 | "일치하는 지갑을 찾지 못했습니다." |
| 매치 있고 활동 없음 | 헤더 카드 + "최근 90일 활동이 없습니다." |

## 사용 시나리오

```mermaid actions=false theme={null}
flowchart LR
    classDef event fill:#F5F5F5,stroke:#BDBDBD,color:#212121
    classDef action fill:#E3F2FD,stroke:#1976D2,color:#0D47A1

    E1[STR 보고 대상 고객 확인]:::event --> A1[지갑 조회 → 90일 활동 검토]:::action
    E2[차단된 출금에 대한 고객 문의]:::event --> A2[지갑 조회 → 차단 사유 확인]:::action
    E3[규제기관 자료 요청]:::event --> A3[지갑 조회 → URL 북마크 → CSV export]:::action
    E4[규칙 등록 전 dry-run 검토]:::event --> A4[지갑 조회 → 과거 활동에 신규 규칙 적용 시뮬레이션]:::action
```

## 권한

* **viewer** 이상이면 조회 가능 — 단, viewer 는 잔액·주소 일부를 마스킹 (`8FE7...A9bC` 정도까지만)
* **operator/admin** 은 전체 정보 + 정책 결정 사유 전체 텍스트 보기 가능

## CSV / Excel Export (개발 중)

타임라인의 Excel export 는 현재 비활성 버튼으로 표시되어 있습니다. 출시 시 컬럼 매핑은 다음을 따릅니다.

| 콘솔 컬럼 | DB 출처 |
| - | - |
| 시각 | `policy_decisions.decided_at` |
| 유형 | `policy_decisions.flow_type` |
| 금액 | `policy_decisions.amount` (raw units) |
| 상대 주소 | `policy_decisions.destination` 또는 `signing_events.source` |
| 판정 | `policy_decisions.verdict` |
| 사유 | `policy_decisions.triggered_rules` (JSONB 직렬화) |

## 연관 페이지

> [card] [결정 이력 (전체)](https://docs.nodeinfra.com/compliance/portal/transactions.md)
>
> 지갑별이 아닌 전체 결정 흐름.

> [card] [활동 로그](https://docs.nodeinfra.com/compliance/portal/activity-log.md)
>
> 이 페이지에서의 조회 행위도 활동 로그에 기록됩니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.