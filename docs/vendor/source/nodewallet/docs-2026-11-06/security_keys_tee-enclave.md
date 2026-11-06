> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# SGX 서명 게이트

> 엔클레이브는 실행 키를 보유하지 않습니다. 개시·승인 서명을 검증하고 인가 영수증을 발급하는 키 없는 게이트입니다.

Intel SGX(Software Guard Extensions)는 CPU 수준에서 격리된 실행 영역을 제공합니다.
노드월렛의 **서명 인가 로직**은 SGX 엔클레이브 안에서만 실행되며, 호스트 OS나 하이퍼바이저가 침해되어도 엔클레이브 메모리는 보호됩니다.

**엔클레이브는 실행 키를 보유하지 않습니다.** 체인 트랜잭션 서명은 HSM 실행 파티션 안에서 이루어지며, 엔클레이브는 개시·승인 서명을 검증하고 인가 영수증을 발급하는 **키 없는 게이트**입니다. → [HSM](https://docs.nodeinfra.com/security/keys/hsm.md)

엔클레이브가 봉인(sealed blob)해 보유하는 마스터 시드는 엔클레이브 **자신의 키**(증명 키 · 체크포인트 키 · 앵커 키)만을 파생합니다. 이 키들은 자금을 움직이지 않으며, [감사 로그](https://docs.nodeinfra.com/security/ops/audit-logs.md)의 증거 체계를 구성합니다.

## 서명 경로

```mermaid actions=false theme={null}
graph LR
    classDef service fill:#F5F5F5,stroke:#BDBDBD,color:#212121
    classDef active fill:#424242,stroke:#212121,color:#fff

    REQ["서명 요청<br/>(개시 + 승인 서명)"]:::service
    ENC["SGX 엔클레이브<br/>(키 없는 게이트)"]:::service
    SEAL[("디스크<br/>sealed_blob")]:::service
    EXEC["Executor"]:::service
    HSM["HSM 실행 파티션<br/>주소별 비추출 키"]:::active

    REQ -->|"1 CBOR IPC"| ENC
    SEAL -.->|"2 언실 (EGETKEY)<br/>게이트 자신의 키"| ENC
    ENC -->|"3 인가 영수증"| EXEC
    EXEC -->|"4 PKCS#11 C_Sign"| HSM
    HSM -->|"5 서명된 tx"| OUT["체인 제출"]:::service
```

## 게이트 내부 흐름

엔클레이브는 인가 요청을 받으면 다음 순서로 동작합니다:

1. **요청 검증** — MRENCLAVE로 세션이 바인딩되어 있는지 확인
2. **개시 서명 검증** — `개시 키` 서명을 등록된 테넌트 공개키로 검증
3. **승인 서명 검증** — 같은 payload에 대한 `승인 키` co-sign을 검증
4. **바인딩 검증** — payload의 `tenant_id` · `nonce` · `protocol_version`이 등록 정보와 일치하는지 확인
5. **인가 영수증 발급** — `SHA256(payload_cbor)`에 엔클레이브 증명 키로 서명
6. **반환** — 인가 영수증만 호스트로 반환

이 6단계 어느 지점에서도 **엔클레이브는 실행 키를 다루지 않습니다.** 실제 체인 서명은 인가 영수증을 받은 Executor가 HSM 실행 파티션에 `C_Sign`을 호출해 수행합니다.

## DCAP 원격 증명

엔클레이브가 "진짜 노드월렛 엔클레이브"인지 검증하는 과정은 DCAP(Data Center Attestation Primitives)으로 수행됩니다.

```mermaid actions=false theme={null}
graph LR
    classDef service fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    VRF["Verifier<br/>:8082"]:::service
    ENC["SGX 엔클레이브"]:::service
    QE["Quoting Enclave"]:::service
    PCE["Provisioning Certification<br/>Enclave"]:::service
    PCCS["Intel PCCS<br/>(사내 캐시)"]:::service

    VRF -->|"1 증명 요청"| ENC
    ENC -->|"2 Report"| QE
    QE -.->|"3 Quote 서명"| PCE
    QE -->|"4 Quote"| VRF
    VRF -.->|"5 인증서 검증"| PCCS
```

검증되는 항목:

* **MRENCLAVE** — 엔클레이브 바이너리 해시
* **MRSIGNER** — 빌드 서명자 신원
* **ISVSVN** — 엔클레이브 버전
* **TCB 수준** — CPU 마이크로코드 최신성 (취약 CPU 차단)

## 호스트 침해 시나리오

공격자가 엔클레이브를 실행하는 호스트 OS를 완전히 장악한 경우에도:

* **훔칠 실행 키가 없음** — 실행 키는 엔클레이브가 아니라 HSM 안에 있으며 비추출로 생성됩니다. 엔클레이브 호스트를 장악해도 자금을 움직일 키는 얻을 수 없습니다.
* **메모리 추출 불가** — SGX EPC 메모리는 CPU 내부에서 암호화되어 RAM 덤프로 추출 불가
* **게이트 우회 불가** — `sealed_blob`은 MRENCLAVE에 봉인되어 있어 다른 이미지로 언실 불가 (EGETKEY가 거부). 위조 이미지는 인가 영수증을 발급할 수 없고, 영수증 없는 요청은 실행 파티션에 도달하지 않습니다.
* **재생 공격 불가** — 엔클레이브는 세션별 nonce를 발행하고, 요청에 포함된 nonce를 검증

## HSM의 역할 경계

| 시점 | HSM 필요 여부 | 용도 |
| - | - | - |
| 초기 프로비저닝 | 필요 | 엔클레이브 마스터 시드 생성 + RSA-OAEP 래핑 후 전달 (게이트 자신의 키용) |
| 지갑 주소 생성 | 필요 | 해당 주소의 실행 키를 실행 파티션 안에서 비추출로 생성 |
| **운영 중 서명** | **필수** | 매 체인 트랜잭션마다 실행 파티션에서 `C_Sign` |


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.