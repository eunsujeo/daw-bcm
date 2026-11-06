> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 신뢰 경계

> DMZ · 격리 구역 · 서명 서비스 · TEE — 경계마다 다른 인증 수단이 필요합니다.

노드월렛의 출금 요청은 하나의 매끄러운 흐름처럼 보이지만, 실제로는 **여러 신뢰 경계**를 통과합니다.
각 경계는 서로 다른 인증 수단과 검증 로직을 적용하며, 이전 경계의 신뢰를 그대로 이어받지 않습니다.
서명에 쓰이는 3개 키는 모두 HSM 내부에 비추출로 상주하며, **서로 다른 파티션**(또는 서로 다른 HSM)으로 분리되어 각각 독립된 트러스트 도메인을 이룹니다.

## 경계 구조

```mermaid actions=false theme={null}
graph LR
    classDef active fill:#424242,stroke:#212121,color:#fff
    classDef service fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    subgraph Client[클라이언트]
        SDK["Spring 백엔드<br/>+ Java SDK"]:::service
        KC["HSM<br/>개시 키"]:::active
    end

    subgraph Core[격리 구역 — 내부망]
        APP["승인자<br/>(정책 엔진)"]:::service
        KA["HSM<br/>승인 키"]:::active
    end

    subgraph TEE_s[TEE · SGX — 키 없는 게이트]
        ENC["SGX 엔클레이브"]:::service
    end

    subgraph Exec[실행 구역 — 내부망]
        EXEC["Executor"]:::service
        KO["HSM<br/>실행 키"]:::active
    end

    KC -.-> SDK
    KA -.-> APP
    KO -.-> EXEC

    SDK -->|"TLS 1.3 + API 키 서명"| APP
    APP -->|"CBOR IPC + DCAP"| ENC
    ENC -->|"인가 영수증"| EXEC
```

## 경계별 인증

| 경계 | 통과 방법 | 검증 내용 |
| - | - | - |
| 클라이언트 → 격리 구역 | TLS 1.3 + API 키 서명 (Ed25519, 60초 timestamp) + mTLS | 요청이 등록된 운영자에게서 왔고 변조되지 않았으며 정책을 통과함 |
| 격리 구역 → TEE | CBOR IPC (stdin/stdout) + DCAP 원격 증명 | MRENCLAVE가 일치하는 엔클레이브 이미지만 통과 |
| TEE 게이트 → 실행 HSM | PKCS#11 세션 (실행 파티션 전용 PIN) + 서명 직전 키 귀속 검증 | 인가 영수증이 있는 요청만, 그리고 등록된 공개키와 일치하는 키 객체로만 서명 |

## 키별 보관 위치

| 키 | 보관 위치 | 접근 방식 |
| - | - | - |
| `개시 키` | HSM 파티션 | 금융사 Spring 백엔드 + Java SDK가 PKCS#11로 호출 |
| `승인 키` | HSM 파티션 | 승인자가 PKCS#11로 호출 |
| `실행 키` | HSM 실행 파티션 (주소별 비추출 키) | Executor가 매 서명마다 PKCS#11로 호출 — 엔클레이브 인가 영수증 필수 |

## 한 경계를 뚫어도

* **클라이언트만 뚫리면** — 승인자의 `승인 키` 공동 서명이 없으면 엔클레이브가 요청 자체를 거부. → [다중서명](https://docs.nodeinfra.com/security/architecture/multisig.md)
* **격리 구역까지 뚫려도** — 엔클레이브는 CBOR IPC로만 통신하며, MRENCLAVE가 일치하는 이미지만 서명을 수행할 수 있음. DCAP 원격 증명을 거치지 않은 세션은 거부.
* **엔클레이브 호스트가 뚫리면** — 엔클레이브에는 실행 키가 없어 훔칠 자금 서명 키가 존재하지 않음. SGX EPC 메모리는 CPU 내부 암호화로 RAM 덤프 불가하고, `sealed_blob`은 MRENCLAVE에 봉인되어 위조 이미지는 인가 영수증을 발급할 수 없음.
* **HSM 자체가 탈취되면** — FIPS 140-3 Level 3 물리 방호와 `CKA_EXTRACTABLE=false`로 키 추출 불가. 물리 변조 시도는 tamper-responsive 동작으로 키 제로화를 촉발. 서명 가용성은 벤더 표준 HA 그룹(복수 멤버 + 자동 failover)으로 확보합니다. → [HSM](https://docs.nodeinfra.com/security/keys/hsm.md#가용성과-백업)


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.