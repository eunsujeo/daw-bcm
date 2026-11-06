> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 테넌트 격리

> 테넌트별 개시 키와 SPKI-hash 바인딩으로 테넌트 간 자금 흐름을 구조적으로 차단합니다.

노드월렛은 단일 배포 안에 **다수의 테넌트**(계열사 · 부서 · 상품군 등)를 격리 운영하도록 설계되었습니다. 한 테넌트의 키가 탈취되어도 다른 테넌트의 자금은 영향받지 않으며, 공용 서비스(승인자 · SGX 게이트 · 실행 HSM 파티션 · 원장 DB)를 사용하면서도 **3개 키를 모두 테넌트별로 분리**하여 테넌트 경계를 구조적으로 강제합니다.

## 테넌트별 3-키 세트

각 테넌트는 고유한 `개시 키` · `승인 키` · `실행 키`를 보유합니다. 승인자 · SGX 게이트 · 실행 파티션은 공용이지만 **키 세트는 테넌트별로 완전히 분리**되며, 승인자는 payload의 `tenant_id`로 해당 테넌트의 `승인 키`를 선택해 co-sign합니다. `실행 키`는 Executor가 `(tenant_id, 지갑 경로)`에서 결정되는 `CKA_ID`로 HSM 키 객체를 지목하므로, 테넌트 식별자가 키 선택에 구조적으로 포함됩니다.

> [!NOTE]
>
> 현재 실행 키는 **단일 공용 실행 파티션** 안에서 테넌트별로 분리된 키 객체로 관리됩니다. 테넌트마다 독립된 실행 파티션을 배치하는 구성은 배포 설정 변경만으로 가능하며, 더 강한 격리가 필요한 고객에게 권장합니다. → [다중 HSM 배치](https://docs.nodeinfra.com/security/keys/hsm.md#다중-hsm-배치-권장)

```mermaid actions=false theme={null}
flowchart LR
    classDef tenant fill:#F5F5F5,stroke:#BDBDBD,color:#212121
    classDef gate fill:#424242,stroke:#212121,color:#fff
    classDef service fill:#E3F2FD,stroke:#1976D2,color:#0D47A1

    TA[테넌트 A]:::tenant -->|"개시 키 A 서명"| APP
    TB[테넌트 B]:::tenant -->|"개시 키 B 서명"| APP
    TC[테넌트 C]:::tenant -->|"개시 키 C 서명"| APP

    APP["승인자<br/>(테넌트별 승인 키)"]:::service -->|"승인 키 X co-sign"| ENC
    ENC["SGX 엔클레이브<br/>(키 없는 게이트)"]:::service -->|"인가 영수증"| HSM
    HSM["HSM 실행 파티션<br/>(테넌트별 실행 키)"]:::service -->|"실행 키 X 서명"| CHAIN[체인]:::tenant
```

## SPKI-hash 바인딩

테넌트 등록(`register_enclave`) 시점에 엔클레이브가 해당 테넌트 공개키의 **SPKI-hash**와 **blob\_hash**를 원장에 기록합니다. 매 서명 요청마다 이 해시와 대조하여 **다른 테넌트 키로 서명된 요청은 구조적으로 거부**됩니다. 원장은 append-only이므로 등록 이후 해시를 변조하면 [감사 로그 Layer 1](https://docs.nodeinfra.com/security/ops/audit-logs.md)에서 즉시 탐지됩니다.

## payload `tenant_id` 검증

모든 서명 payload(`SigningPayload v1`)는 `tenant_id` · `nonce` · `protocol_version` 필드를 포함합니다. 승인자와 엔클레이브는 payload의 `tenant_id`로 해당 테넌트의 `승인 키` · `실행 키`를 조회해 서명하며, `tenant_id`가 등록된 테넌트의 개시 키 공개키와 일치하지 않으면 요청을 거부합니다. **테넌트 경계는 3개 키 모두에서 교차 검증**됩니다.

## 한 테넌트가 탈취되어도

| 탈취 시나리오 | 다른 테넌트 영향 | 막히는 지점 |
| - | - | - |
| 테넌트 A의 `개시 키` 탈취 | 없음 | 테넌트 B의 payload는 테넌트 A 키로 서명 불가 — SPKI 바인딩이 거부 |
| 테넌트 A의 `승인 키` 또는 `실행 키` 탈취 | 없음 | 키 자체가 테넌트별이라 다른 테넌트 서명에 사용 불가 |
| 테넌트 A의 운영자 키 탈취 | 없음 | 테넌트 A 내에서도 `승인 키` co-sign 필수 — [서비스 격리](https://docs.nodeinfra.com/security/architecture/multisig.md)가 중첩 방어 |
| 테넌트 A의 정책 우회 시도 | 없음 | 승인자가 테넌트별 정책으로 판단, 다른 테넌트 정책에 영향 없음 |
| 공용 서비스(승인자 · 엔클레이브 · Executor) 호스트 탈취 | 없음 | 3개 키 모두 HSM 내부 비추출 — 호스트를 잡아도 키는 나오지 않고, 서명에는 SGX 게이트의 인가 영수증이 별도로 필요 — [HSM](https://docs.nodeinfra.com/security/keys/hsm.md) · [SGX 서명 게이트](https://docs.nodeinfra.com/security/keys/tee-enclave.md) 참고 |

관련: [3-키 다중서명](https://docs.nodeinfra.com/security/architecture/multisig.md) · [신뢰 경계](https://docs.nodeinfra.com/security/architecture/trust-boundaries.md)


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.