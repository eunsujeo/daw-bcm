> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 컴플라이언스 아키텍처

> 코디네이터 ↔ 승인자 ↔ HSM ↔ 콘솔 ↔ 원장. 정책 결정이 어디서 나고 어디로 기록되는지.

## 한 장 요약

노드월렛의 컴플라이언스는 **3개의 독립 컴포넌트**로 구성됩니다. 정책은 콘솔에서 관리되고, 결정은 승인자에서 평가되며, 증거는 원장에 영구 기록됩니다.

```mermaid actions=false theme={null}
flowchart LR
    classDef ctl fill:#E3F2FD,stroke:#1976D2,color:#0D47A1
    classDef svc fill:#F5F5F5,stroke:#BDBDBD,color:#212121
    classDef store fill:#424242,stroke:#212121,color:#fff

    CONS["컴플라이언스 포털<br/>(Next.js 콘솔)"]:::ctl
    COORD["코디네이터"]:::svc
    APP["승인자<br/>(정책 엔진, :8091)"]:::svc
    HSM[("HSM<br/>(승인 키)")]:::store
    DB1[("approverdb<br/>policy_rules / policy_decisions")]:::store
    DB2[("auditdb<br/>signing_events")]:::store

    CONS -->|"정책 규칙 API<br/>(WebAuthn 어설션, console-api 경유)"| APP
    COORD -->|"POST /v1/evaluate<br/>(개시 키 서명 payload)"| APP
    APP <-->|"규칙 조회·결정 INSERT"| DB1
    APP -->|"PKCS#11 sign"| HSM
    APP -->|"approver_signature 반환"| COORD
    COORD -->|"signing_events INSERT<br/>(approver_decision_rationale 포함)"| DB2
    CONS -->|"결정 이력 조회"| DB1
    CONS -->|"감사 이벤트 조회"| DB2
```

| 컴포넌트 | 역할 | 소유자 |
| - | - | - |
| **컴플라이언스 포털** | 규칙 등록·전환, 결정/지갑 조회, 활동 로그 | 컴플라이언스 팀 (admin/operator/auditor) |
| **승인자(정책 엔진)** | 규칙 평가, HSM `승인 키` co-sign, Held 큐 관리 | 자동 (운영자 개입 없음) |
| **코디네이터** | 평가 컨텍스트 사전계산(잔액·일일누적), 승인자 호출 오케스트레이션 | 자동 |

## 평가 흐름 (출금 예시)

```mermaid actions=false theme={null}
sequenceDiagram
    autonumber
    participant SDK as Spring 백엔드<br/>+ Java SDK
    participant COORD as 코디네이터
    participant APP as 승인자
    participant DB as approverdb
    participant HSM as HSM
    participant ENC as SGX 게이트
    participant EHSM as 실행 HSM

    SDK->>COORD: POST /withdrawals<br/>(개시 키 서명)
    COORD->>COORD: EvaluationContext 사전계산<br/>(잔액·일일누적·건수)
    COORD->>APP: POST /v1/evaluate<br/>(payload + 사전계산값)
    APP->>DB: SELECT * FROM policy_rules<br/>WHERE is_active ORDER BY priority
    Note over APP: 활성 규칙 순차 평가<br/>(short-circuit on Deny)
    alt 모든 규칙 통과
        APP->>HSM: C_Sign (승인 키)
        APP->>DB: INSERT policy_decisions<br/>(verdict=PASS, chain_hash)
        APP-->>COORD: PolicyDecision::AutoApprove<br/>+ approver_signature
        COORD->>ENC: 엔클레이브 게이트 (개시·승인 서명 검증)
        ENC-->>COORD: 인가 영수증
        COORD->>EHSM: 실행 파티션 C_Sign → 체인 서명
    else 규칙 Deny
        APP->>DB: INSERT policy_decisions<br/>(verdict=REJECT, triggered_rules)
        APP-->>COORD: PolicyDecision::Deny<br/>(reason)
        COORD-->>SDK: 400 Bad Request
    else 규칙 Held
        APP->>DB: INSERT held_withdrawals<br/>(decision=HELD)
        APP-->>COORD: PolicyDecision::Held
        loop 재평가
            COORD->>APP: POST /v1/poll
            APP->>DB: 재평가 + UPDATE held_withdrawals
        end
    end
```

핵심 — **승인자는 ledger를 직접 조회하지 않습니다.** 잔액·일일누적 같은 상태값은 코디네이터가 미리 계산해 `EvaluationContext`로 전달합니다. 이 분리는 정책 엔진의 핫패스를 단순화하고, 잔액 일관성 보장 책임을 원장 트랜잭션 경계에 둡니다.

## 데이터 모델

### approverdb (정책·결정)

| 테이블 | 용도 | 변경 가능 |
| - | - | - |
| `policy_rules` | 활성 정책 규칙 정의 (10종) | ✓ admin 가능 (변경은 `policy_change_log` 에 기록) |
| `policy_decisions` | 모든 평가 결과의 해시 체인 | ✗ append-only (`prevent_mutation()` 트리거) |
| `held_deposits` / `held_withdrawals` | Held 큐 (재평가 대상) | 결정 컬럼 set-once, payload 컬럼 immutable |
| `velocity_windows` | `velocity_window` 규칙용 슬라이딩 윈도우 카운터 | append-only (INSERT-only 사용) |
| `address_first_use` | `address_cooldown` 규칙용 최초 사용 시각 | insert-only |
| `condition_sets` / `condition_set_items` | `address_list` · `expression` 규칙이 참조하는 주소 묶음 | ✓ admin 가능 |
| `policy_change_log` | 정책 변경 감사 로그 (CREATE/UPDATE/DELETE) | ✗ append-only |

### auditdb (서명 이벤트)

| 테이블 | 용도 |
| - | - |
| `signing_events` | 체인 서명 이벤트 + `approver_decision_rationale` (CBOR PolicyDecision) + 해시 체인 |
| `key_lifecycle` | 키 생성·로테이션·등록 이벤트 |
| `master_key_operations` | 마스터 KEK 프로비저닝 / TOFU 핀 / 컨피그 서명 증거 |

자세한 컬럼 정의와 해시 체인 구조는 [감사 로그](https://docs.nodeinfra.com/security/ops/audit-logs.md) 및 내부 cert 팩(Policy Audit Trail) 참고.

## 4-축 격리 안에서의 위치

승인자는 [보안 포털의 4-축 격리](https://docs.nodeinfra.com/security.md) 중 **서비스 격리**(축 1)와 **시간·증거 격리**(축 4) 두 축에 동시에 기여합니다.

* **서비스 격리** — `승인 키`는 `개시 키`·`실행 키`와 분리된 HSM 파티션에 격리됩니다. 승인자 호스트가 탈취되어도 PKCS#11 외부로 키 자체는 노출되지 않습니다.
* **시간·증거 격리** — 모든 결정은 `policy_decisions` 의 해시 체인에 기록되며, 후속 `signing_events` 행이 `approver_decision_rationale` 로 결정 CBOR을 재포함합니다. 즉 **결정 → 서명 사이가 사후 변조 불가능한 cross-DB 증거**로 묶입니다.

## Hot Reload

규칙 변경은 **재배포 없이 즉시 반영**됩니다.

1. 콘솔/Admin API가 `policy_rules` 에 INSERT/UPDATE → `policy_change_log` 트리거 발화
2. 승인자 `loader` 태스크가 변경을 감지 (`ArcSwap` 기반 핫리로드)
3. 다음 `/v1/evaluate` 호출부터 새 규칙 적용

핫리로드는 **활성 규칙 집합 전체를 원자적으로 교체**합니다. 평가 중인 요청이 절반은 옛 규칙, 절반은 새 규칙을 본다는 race는 발생하지 않습니다.

## 한계와 비책임

* **승인자는 잔액·재고를 보장하지 않음** — 잔액 부족 검출은 원장(coordinator + ledgerdb)의 책임입니다. 정책 엔진은 사전계산된 잔액을 **참고**할 뿐 권위 있는 상태로 보지 않습니다.
* **승인자는 체인 서명을 하지 않음** — `승인 키` co-sign 만 담당하고, 실제 Solana 트랜잭션 서명은 SGX 게이트 인가를 거쳐 \*\*HSM 실행 파티션의 `실행 키`\*\*가 수행합니다.
* **승인자는 입금을 차단할 수 없음** — 입금 트랜잭션은 이미 체인에 실행된 사건입니다. `flow_type=deposit` 규칙은 **입금 후 후속 스윕**의 정책 결정에 적용되며, 입금 자체는 체인 감시(chain-relay) → 입금 검증 단계에서 처리됩니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.