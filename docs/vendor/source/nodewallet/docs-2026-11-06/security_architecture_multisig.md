> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 3-키 다중서명

> 3개의 독립된 서비스가 각자의 HSM 키로 서명해야 체인 트랜잭션이 나갑니다. 한 서비스가 탈취되어도 나머지 키가 거래를 막습니다.

노드월렛의 체인 트랜잭션은 **3개의 독립된 서비스가 각자 자신의 HSM 키로 서명**해야 체인에 나갑니다.
어느 하나라도 서명이 빠지면 트랜잭션은 거부됩니다.

3개 키는 **개시 → 승인 → 실행**의 3단계 역할 분담을 구현합니다:

* **`개시 키`** — 요청이 시작됐음을 증명. 금융사 Spring 백엔드가 Java SDK를 통해 서명하며, Withdraw · Transfer · Unsafe-send · Sweep 모든 작업의 개시 서명을 담당합니다.
* **`승인 키`** — 정책 엔진이 규칙 통과를 공동 서명으로 증명.
* **`실행 키`** — HSM 실행 파티션이 체인 트랜잭션에 실제 서명. 엔클레이브는 이 서명을 인가하는 게이트입니다.

| 단계 | 키 | 소유 서비스 | 역할 |
| - | - | - | - |
| **개시** | `개시 키` | 금융사 Spring 백엔드 + Java SDK | 모든 작업의 개시 서명 |
| **승인** | `승인 키` | 승인자 (정책 엔진) | 정책 통과 공동 서명 |
| **실행** | `실행 키` | HSM 실행 파티션 (SGX 게이트 인가 후 Executor가 호출) | 체인 트랜잭션 서명 |

엔클레이브가 발행하는 서명과 영수증은 [감사 로그](https://docs.nodeinfra.com/security/ops/audit-logs.md)의 **Layer 1**을 구성하여, 원장 변조를 통한 자금 탈취를 실시간으로 차단합니다.

## 서명 흐름

```mermaid actions=false theme={null}
graph LR
    classDef active fill:#424242,stroke:#212121,color:#fff
    classDef service fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    SDK["Spring 백엔드<br/>+ Java SDK"]:::service
    APP["승인자<br/>(정책 엔진)"]:::service
    ENC["SGX 엔클레이브<br/>(키 없는 게이트)"]:::service
    EXEC["Executor"]:::service

    KI["HSM<br/>개시 키"]:::active
    KA["HSM<br/>승인 키"]:::active
    KO["HSM<br/>실행 키"]:::active

    KI -.-> SDK
    KA -.-> APP
    KO -.-> EXEC

    SDK -->|"1 요청 서명"| APP
    APP -->|"2 정책 통과 + co-sign"| ENC
    ENC -->|"3 인가 영수증"| EXEC
    EXEC -->|"4 실행 키 서명"| CHAIN["체인 제출"]:::service
```

1. 금융사 Spring 백엔드가 Java SDK를 통해 `개시 키`로 요청을 서명하여 승인자에 전달
2. 승인자가 정책을 평가하고, 통과하면 `승인 키`로 co-sign
3. SGX 엔클레이브가 두 서명을 검증하고 인가 영수증을 발급 (실행 키는 다루지 않음)
4. Executor가 영수증을 받아 HSM 실행 파티션에 서명을 요청하고, HSM이 `실행 키`로 Ed25519(Solana) / ECDSA(EVM) 서명 후 체인 제출

## 작업별 차이

| 작업 | 체인 서명 | 설명 |
| - | :-: | - |
| **Withdraw · Unsafe-send · Sweep** | ✓ | 체인 트랜잭션. 3키 전부 사용. 개시 주체는 항상 Java SDK로, Sweep도 Withdraw와 동일한 서명 경로를 따릅니다. |
| **Transfer** | — | 내부 원장 이동. `개시 키` + `승인 키`만 서명하고, 체인 서명 대신 엔클레이브 `verify_and_authorize` 영수증이 [감사 로그 Layer 1](https://docs.nodeinfra.com/security/ops/audit-logs.md)에 기록됩니다. |
| **Deposit** | — | 관찰 경로. 체인 이벤트를 수집·검증하므로 서명 의식에 포함되지 않으며, 입금된 자금의 이동은 `Sweep`에서 3키 의식을 거칩니다. |

## 키 탈취 시나리오

| 탈취된 키 | 공격자가 할 수 있는 것 | 막히는 지점 |
| - | - | - |
| `개시 키`만 | 요청 위조 시도 | 승인자가 정책 위반으로 차단 → `승인 키` co-sign 없음 |
| `승인 키`만 | 정책 우회 시도 | 유효한 `개시 키` 서명 없이는 요청 자체가 도달하지 않음 |
| `실행 키`만 | 체인 서명 시도 | 개시 서명 없이는 서명 대상 요청 자체가 생성되지 않음 |
| HSM 전체 탈취 | 3개 키 추출 시도 | FIPS 140-3 Level 3 물리 방호 + `CKA_EXTRACTABLE=false` — 물리 탈취로도 키 추출 불가. 서명을 시키려면 SGX 게이트의 인가 영수증이 별도로 필요 — [HSM](https://docs.nodeinfra.com/security/keys/hsm.md) 참고 |
| SGX 호스트 탈취 | `실행 키` 서명 시도 | 엔클레이브에 실행 키가 없음. sealed blob은 MRENCLAVE에 봉인되어 위조 이미지는 인가 영수증을 발급할 수 없음 — [SGX 서명 게이트](https://docs.nodeinfra.com/security/keys/tee-enclave.md) 참고 |
| Executor 호스트 탈취 | HSM에 임의 서명 요청 | 엔클레이브 인가 영수증 없이는 요청이 성립하지 않고, 서명 직전 HSM 키를 재조회해 등록된 공개키와 대조하는 귀속 검증을 통과해야 함 |


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.