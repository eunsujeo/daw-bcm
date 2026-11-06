> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 위협 모델

> STRIDE 기반 위협 분류와 방어 매핑. 내부자 · 네트워크 · 하드웨어 공격 시나리오별 대응.

노드월렛은 **STRIDE** 프레임워크로 위협을 분류하고, 각 위협을 어느 계층·어느 키가 막는지 명확히 매핑합니다.
이 문서는 외부 감사 대비 자료이자 내부 보안 리뷰의 기준입니다.

## STRIDE 매트릭스

| 분류 | 공격 예시 | 방어 |
| - | - | - |
| **Spoofing** (사칭) | 운영자 요청 위조 | API 키 Ed25519 서명 + 60초 timestamp ([인증](https://docs.nodeinfra.com/dev/authentication.md)) |
| | 내부 서비스 사칭 | mTLS (Layer 2-5) |
| | 엔클레이브 사칭 | DCAP 원격 증명 + MRENCLAVE 검증 |
| **Tampering** (변조) | 요청 페이로드 변조 | 서명에 메서드·경로·본문 해시 포함 |
| | 원장 변조 | append-only + 해시 체인 (Layer 3) → [감사 로그](https://docs.nodeinfra.com/security/ops/audit-logs.md) |
| | 엔클레이브 로직 교체 | 위조 이미지는 MRENCLAVE 불일치로 `sealed_blob` 언실 실패 → 인가 영수증 발급 불가 → 실행 파티션이 서명하지 않음 |
| **Repudiation** (부인) | 거래 부인 | append-only 감사 + TEE 서명 영수증 |
| **Information Disclosure** | 네트워크 도청 | TLS 1.3 종단 암호화 |
| | 디스크 탈취 | 서명 키는 디스크에 존재하지 않음 (전부 HSM 내부) + SGX 메모리 암호화 |
| | 로그 유출 | 민감 필드 마스킹 + 감사 로그 별도 DB |
| **Denial of Service** | 요청 폭주 | Layer 1 rate limit + 승인자 `global_halt` 규칙 |
| | 체인 네트워크 혼잡 | priority fee 전략 + 제출 재시도 |
| **Elevation of Privilege** | 단일 서비스 탈취로 서명 시도 | 3-키 다중서명 → [multisig](https://docs.nodeinfra.com/security/architecture/multisig.md) |
| | HSM 우회 시도 | FIPS 140-3 Level 3 물리 방호 |

## 공격자 유형별 시나리오

### 내부자 위협

**시나리오 1**: 운영자가 무단 출금을 시도합니다.

* 금액 티어별 다중 승인 (`approval_tier`) 요구 → 단일 운영자로는 고액 거래 불가
* append-only 감사 로그 + TEE 서명 영수증으로 모든 행위 추적
* 정기 키 로테이션과 M-of-N 세레머니로 단독 권한 누적 방지

**시나리오 2**: DB 쓰기 권한을 가진 내부자가 가짜 원장 엔트리로 자금을 탈취하려 시도합니다.

* [감사 로그 Layer 1](https://docs.nodeinfra.com/security/ops/audit-logs.md) (작업별 TEE 영수증 + 외래 키 제약 + 정합성 체크)이 영수증 없는 가짜 엔트리를 실시간 탐지
* 작업 레코드 없이 원장 엔트리 단독 생성은 외래 키 제약으로 **구조적으로 불가능**
* 해시 체인 체크포인트 (Layer 2)는 사후 변조 탐지를 담당 — 실시간 방어는 Layer 1의 역할

관련: [키 로테이션](https://docs.nodeinfra.com/security/keys/rotation.md) · [감사 로그](https://docs.nodeinfra.com/security/ops/audit-logs.md) · [승인자](https://docs.nodeinfra.com/compliance.md)

### 네트워크 침해

**시나리오**: 공격자가 DMZ의 Coordinator :8084를 탈취합니다.

* Coordinator :8084는 **DB 접근 권한이 없음** → 원장 직접 조작 불가
* 내부망 Coordinator :8090으로 접근하려면 **mTLS 인증서 필요** → DMZ 서비스 키만으로는 불가
* 승인자의 정책 검증을 우회할 수 없음 → `승인 키` 공동 서명 없이는 서명 서비스에 도달 불가

관련: [망분리](https://docs.nodeinfra.com/security/architecture/network-segregation.md) · [신뢰 경계](https://docs.nodeinfra.com/security/architecture/trust-boundaries.md)

### 하드웨어 공격

**시나리오**: 물리적 접근이 가능한 공격자가 서버를 탈취하여 HSM에서 키를 추출하려고 시도합니다.

* Thales Luna / YubiHSM **FIPS 140-3 Level 3 tamper-responsive** — 물리 변조 감지 시 키 즉시 제로화
* 3개 서명 키 모두 HSM 내부에서 `CKA_EXTRACTABLE=false`로 생성되어, 평문으로 외부에 노출된 적이 없음
* 자금을 움직이는 `실행 키`는 tamper-responsive 경계 안에 있어, 물리 변조 시도 자체가 키 제로화를 촉발
* SGX 엔클레이브의 실링 키는 CPU 플랫폼에 바인딩되어 있어 다른 하드웨어로 이동 시 복호화 불가 (게이트 자신의 증명 키에 해당)

관련: [HSM](https://docs.nodeinfra.com/security/keys/hsm.md) · [SGX 서명 게이트](https://docs.nodeinfra.com/security/keys/tee-enclave.md)


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.