# Dfns 온프렘 — 은행 데이터센터(IDC) 설치 정리 (2026-11-06)

- 구성도: [IDC판 Baseline 인프라](../vendor/diagrams/dfns-onprem-infra-baseline-idc.html)
- 구성도(11-06 확정 내용 반영): [IDC 인프라 구성도](../vendor/diagrams/dfns-onprem-infra-idc.html)
- 문의 원장: [onprem.md](../vendor/questions/onprem.md)
- 배포 모델 결정: [carry-decisions.md 7절](../carry/carry-decisions.md) — `DFNS_DEPLOYMENT_MODEL` 기본값 없음
- 배포 개요의 AWS 서비스(EKS·Aurora·MSK·ElastiCache·KMS·S3 등) 기준 내용은 IDC에 쓰지 않는다.

## 1. 전제와 범위

- 대상: Dfns 온프렘 Baseline 프로필, 은행 자체 데이터센터, AWS 없음.
- AWS와 무관하게 배포할 수 있다(DFNS-ANS-34).
- Baseline 비밀 백엔드는 HashiCorp Vault다. day 0에 고정되고 이후 전환할 수 없다(DFNS-ONPREM-03).
- Baseline의 인증 방식(DFNS-ONPREM-19):
  - 비밀 저장 Vault KV, envelope 암호화 Vault Transit, PKI·mTLS Vault PKI
  - 서비스 인증 Vault Kubernetes auth, 비밀 전달 Vault Agent injector
  - Kafka SCRAM, PostgreSQL 비밀번호, Redis 비밀번호
- 이미지·서명 모델·데이터 모델은 AWS-Native와 같다(DFNS-ONPREM-03).
- Nitro Enclave signer: 쓸 수 없음(DFNS-ANS-08).
- AWS-Native 배포는 이 문서 범위 밖이다.

## 2. 누가 무엇을 준비하나

### 은행 준비

- 키트는 기반 인프라를 만들지 않는다(DFNS-ANS-35).
- Kubernetes 클러스터, PostgreSQL — 은행이 준비하고 키트에 외부 관리 구성 요소로 지정한다(DFNS-ANS-35).
- PostgreSQL 논리 DB 9개(DFNS-ONPREM-14).
- 앱 계층은 arm64 노드(DFNS-ONPREM-14), HSM driver는 amd64 호스트(DFNS-ONPREM-13).
- 체인 RPC 엔드포인트 — 활성 네트워크마다 하나 이상, 비밀 저장소에 둔다(DFNS-ONPREM-02, DFNS-ONPREM-15).
- 메일(SMTP 또는 SendGrid) — 필수(DFNS-ONPREM-15).
- 컨테이너 registry(DFNS-ONPREM-15).
- 관측 수집기(OTLP) — 선택(DFNS-ONPREM-15).
- Vault 봉인 해제 방식 선택(3절).
- HSM 경로를 쓰면 HSM(partition·user·PIN), PKCS#11 클라이언트 설정, driver 호스트, keystore용 PostgreSQL, root wrap key 백업 방안([배포 개요](../vendor/source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.15).

### 키트(Dfns 전달)

- 서명된 버전별 release 번들 하나 — handbook과 runbook(Vault initialization, HSM ceremony, organization bootstrap, day-2 operations 등) 포함(DFNS-ONPREM-11).
- Helm umbrella release 하나에 약 20개 workload(DFNS-ONPREM-14).
- 키트는 플랫폼 독립적으로 설계됐다(DFNS-ANS-34).
- Kafka·Istio는 필수이고 바꾸거나 미룰 수 없다([배포 개요](../vendor/source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.18).

### 확인 필요

- Kafka·Redis·로드 밸런서·DNS·TLS 인증서·운영 접속 경로·외부 통신 출구·Terraform 상태 저장소를 키트에 외부 구성 요소로 지정할 수 있는지(escape hatch 범위).
- 배포 개요 p.18 "pointing the kit at a hand-built cluster is not a supported path"와 escape hatch의 관계.
- HSM driver 연결용 로드 밸런서를 IDC에서 무엇으로 두는지.
- MPC 백업 저장 위치.

## 3. 비밀 저장소·Vault 봉인 해제

- Vault가 담는 것:
  - 서비스 비밀, 서비스별 transit 키, 서명 계층 PKI mount(DFNS-ONPREM-21)
  - 플랫폼 인증 발급 키(Ed25519) — auth 서비스만 읽는다(DFNS-ONPREM-22)
  - 서명 계층 mTLS CA·중간 CA(DFNS-ONPREM-17)
  - signer가 Keyshares DB를 암호화하는 키(DFNS-ANS-24)
- 봉인 해제는 HSM·Transit·Shamir 중 은행 보안 지침대로 고른다(DFNS-ANS-34).
- 봉인·봉인 해제 구성은 은행이 정한다(DFNS-ANS-34).
- 초기화 runbook은 번들에 든다(DFNS-ONPREM-11).
- 확인 필요:
  - 고른 방식별 세부 구성(어느 HSM·어느 Transit 대상)
  - 키트가 각 방식을 설정하는지
  - 방식별 초기화 때 받는 값과 복구 절차

## 4. 서명 계층(MPC·HSM)과 HSM 후보

### MPC

- signer 5개·3-of-5 기본, 다른 구성은 협의(DFNS-ONPREM-13).
- signer는 relay에서 mTLS로 작업을 가져간다. 서명 영역은 들어오는 연결을 받지 않는다(DFNS-ONPREM-13).
- signer는 서명만 플랫폼에 돌려주고 노드·체인에 연결하지 않는다(DFNS-ANS-22).
- 키 조각은 Keyshares DB에 signer 키로 암호화해 둔다. 복구에는 DB와 그 키가 함께 필요하다(DFNS-ANS-24).

### HSM

- MPC와 한 배포에서 함께 돌 수 있다(DFNS-ANS-17, DFNS-ANS-22).
- 지갑 비밀키는 HSM 안에서 만든다. secp256k1·Ed25519 모두(DFNS-ONPREM-18).
- 저장 방식 sealed(기본): root wrap key로 감싼 blob만 keystore DB에 둔다(DFNS-ONPREM-18, DFNS-HSM-01).
- 저장 방식 persistent: HD 전용, HD master key를 HSM partition에 둔다(DFNS-HSM-01).
- hsm-driver가 클러스터 안 hsm-proxy로 mTLS 연결을 먼저 연다. HSM 쪽으로 들어오는 연결은 없다(DFNS-ONPREM-13).
- sealed 복구에는 root wrap key와 keystore DB가 둘 다 필요하다. restore ceremony는 인도 항목이다(DFNS-ANS-09).
- persistent는 HSM partition의 HD master key도 보존·백업 대상이다. 백업·복원 절차는 벤더 확인 전(DFNS-HSM-01).
- validation gate는 서명 영역 밖에 두고 signer·HSM driver가 부른다(DFNS-ANS-22).

### HSM 후보

| 후보 | 지원 목록 | HSM 경로 HD | Offline Signer 랙 연동 |
|---|---|---|---|
| Thales Luna | 있음(DFNS-ONPREM-24, DFNS-HSM-02) | 지금 지원(DFNS-HSM-01, DFNS-ANS-03) | 범위 안(DFNS-OFFLINE-02) |
| Securosys Primus | 있음(온프렘 장비·CloudHSM, DFNS-ONPREM-24, DFNS-HSM-02) | 없음, 예정만(DFNS-HSM-01, DFNS-ANS-03) — 시기·driver release는 [DQ-51](../vendor/questions/onprem.md) 회신 대기 | 범위 안(DFNS-OFFLINE-02) |

- HSM 경로 HD는 Thales Luna·IBM EP11만(DFNS-HSM-01).
- HSM 경로 Ed25519 파생은 hardened 전용(DFNS-HSM-01).
- Offline Signer 경로의 HD는 확인 전(DFNS-HSM-01).
- IBM HPCS는 후보에서 뺀다(DFNS-HSM-01).
- Securosys SKA 키는 export할 수 없다(SECUROSYS-SKA-01).
- Securosys의 SKA·TSB 사용 가능 여부는 DQ-51 회신 대기.

## 5. 체인 노드

- 노드 RPC 엔드포인트는 은행이 네트워크마다 제공한다(DFNS-ONPREM-02).
- 서명된 거래는 그 노드로 브로드캐스트된다(DFNS-ONPREM-02).
- 자체 노드 대신 외부 노드 제공자를 써도 된다(DFNS-ANS-33).
- 구성도의 노드: Ethereum·Base·Solana·Tron([구성도](../vendor/diagrams/dfns-onprem-infra-baseline-idc.html)).
- 노드 요구 조건은 DQ-23, 노드 장애 시 동작은 DQ-24 — 둘 다 미문의.

## 6. 설치·업그레이드 전달

- 업그레이드는 release마다 차분이 아닌 완전한 새 서명 번들로 온다(DFNS-ONPREM-08, DFNS-ONPREM-12).
- 번들은 풀기 전에 서명된 checksum 목록·release 공개키·cosign 공개키로 검증한다(DFNS-ONPREM-12).
- 이미지 채널은 pull-through·복제·오프라인 OCI tarball 중 하나다(DFNS-ONPREM-12).
- 전달 경로·JFrog 접속 조건: DQ-34 미문의.

## 7. 이중화·DR·백업

- 복구 묶음:
  - MPC — Keyshares DB + signer 키(DFNS-ANS-24)
  - HSM sealed — keystore DB + root wrap key(DFNS-ANS-09)
  - HSM persistent — HSM partition의 HD master key 포함, 절차는 벤더 확인 전(DFNS-HSM-01)
- IDC의 이중화·DR 구성, 전환 뒤 멱등·인덱서·split-brain: DQ-31 미문의.

## 8. 남은 질문

| 질문 | 내용 | 상태 |
|---|---|---|
| DQ-40 남은 부분 | escape hatch로 지정할 수 있는 구성 요소의 범위 | 설치 협의에서 확인 |
| DQ-40 남은 부분 | IDC에서 TLS가 끝나는 위치 | 설치 협의에서 확인 |
| DQ-40 남은 부분 | IDC 규모 | 설치 협의에서 확인 |
| DQ-23 | 노드 요구 조건 | 미문의 |
| DQ-24 | 노드 장애 시 동작 | 미문의 |
| DQ-25 | 온프렘 Confirmation Delay를 누가 바꾸는지 — 10-19 회신(고객 설정)과 10-21 회신(플랫폼 네트워크별 설정)이 다르다 | 충돌 |
| DQ-28 | 온프렘 웹훅 운영 특성 | 미문의 |
| DQ-31 | DR 전환 시 상태 연속성 | 미문의 |
| DQ-34 | 새 버전 전달 경로·오프라인 전달 | 미문의 |
| DQ-51 | Securosys Primus의 HSM 경로 HD·Solana·SKA·TSB | 회신 대기 |

- 각 질문의 원문·회신: [onprem.md](../vendor/questions/onprem.md)
