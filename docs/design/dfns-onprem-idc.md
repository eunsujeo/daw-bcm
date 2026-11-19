# Dfns 온프렘 — 은행 데이터센터(IDC) 설치 정리 (2026-11-13)

- 구성도: [IDC판 Baseline 인프라](../vendor/diagrams/dfns-onprem-infra-baseline-idc.html)
- 구성도(11-06 확정 내용 반영): [IDC 인프라 구성도](../vendor/diagrams/dfns-onprem-infra-idc.html)
- 구성도: [IDC판 서명 영역 상세](../vendor/diagrams/dfns-onprem-signing-idc.html)
- 문의 원장: [onprem.md](../vendor/questions/onprem.md)
- 배포 모델 결정: [carry-decisions.md 7절](../carry/carry-decisions.md) — `DFNS_DEPLOYMENT_MODEL` 기본값 없음
- 배포 개요의 AWS 서비스(EKS·Aurora·MSK·ElastiCache·KMS·S3 등) 기준 내용은 IDC에 쓰지 않는다.

## 1. 전제와 범위

- 대상: Dfns 온프렘 Baseline 프로필, 은행 자체 데이터센터, AWS 없음.
- AWS와 무관하게 배포할 수 있다(DFNS-ANS-34).
- Dfns 제안 기준 구성: control plane, PostgreSQL·Kafka·Redis·Vault, 서명 계층(MPC 참여자 또는 HSM proxy·driver)(DFNS-PROP-01).
- Baseline 비밀 백엔드는 HashiCorp Vault다. day 0에 고정되고 이후 전환할 수 없다(DFNS-ONPREM-03).
- Baseline의 인증 방식(DFNS-ONPREM-19):
  - 비밀 저장 Vault KV, envelope 암호화 Vault Transit, PKI·mTLS Vault PKI
  - 서비스 인증 Vault Kubernetes auth, 비밀 전달 Vault Agent injector
  - Kafka SCRAM, PostgreSQL 비밀번호, Redis 비밀번호
- 이미지·서명 모델·데이터 모델은 AWS-Native와 같다(DFNS-ONPREM-03).
- Nitro Enclave signer: 쓸 수 없음(DFNS-ANS-08).
- 제안서 목표 그림의 은행 사이트 MPC signer는 TEE(Nitro 또는 TDX) 안에 있다. TDX signer는 다른 근거 없음 — 확인 필요(DFNS-PROP-02).
- AWS-Native 배포는 이 문서 범위 밖이다.

## 2. 누가 무엇을 준비하나

### 은행 준비

- 키트는 기반 인프라를 만들지 않는다(DFNS-ANS-35).
- Kubernetes 클러스터, PostgreSQL — 은행이 준비하고 키트에 외부 관리 구성 요소로 지정한다(DFNS-ANS-35).
- PostgreSQL 논리 DB 9개(DFNS-ONPREM-14).
- 앱 계층은 arm64 노드(DFNS-ONPREM-14), HSM driver는 amd64 호스트(DFNS-ONPREM-13).
- HSM driver 호스트: 데이터센터의 Linux·Windows 서버 또는 컨테이너 호스트, HSM 장비 옆(DFNS-HSM-06).
- HSM driver 신원 인증서: Dfns와 certificate signing ceremony로 발급(DFNS-HSM-06).
- HSM driver의 나가는 연결은 회사 HTTP proxy를 거칠 수 있다. HSM 영역으로 들어오는 방화벽은 열지 않는다(DFNS-HSM-03).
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
- 서명된 릴리스·지원·Terraform + Helm 배포 도구(DFNS-PROP-01).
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
- persistent는 키 DB가 없다. 백업은 HSM 벤더 백업 절차를 따른다(DFNS-HSM-04).
- sealed root key 백업은 HSM 벤더 도구로 만든다. keystore DB와 함께 있으면 호환 HSM 어느 것으로든 서명을 재개한다(DFNS-HSM-06).
- 같은 root key를 공유하는 driver·HSM은 active-active로 돌릴 수 있다(DFNS-HSM-06).
- 기존 키 import는 표준 절차가 아니다. 키는 HSM 안에서 만든다(DFNS-HSM-04).
- root key 교체: 목표 Q4 2026, 운영자 수동 절차. Thales Luna는 application-key 모드만, IBM은 card-led, YubiHSM 2·Thales Luna USB는 없음(DFNS-HSM-05).
- Schnorr(Taproot)·Stark·BLS 서명은 HSM 경로에서 안 된다(DFNS-HSM-05).
- HSM CLI(break-glass): Dfns 없이 운영자 키로 HSM에서 직접 서명, Dfns 쪽 통제를 모두 우회한다. Connected HSM만 지원, 다른 모델은 개별 계약(DFNS-HSM-03, DFNS-HSM-08).
- validation gate는 서명 영역 밖에 두고 signer·HSM driver가 서명 전에 부른다(DFNS-ANS-22, DFNS-HSM-08).
- 오프라인 모델(Offline Signer·Thales offline)에는 validation gate가 없다(DFNS-HSM-08).
- 에어갭 흐름의 Validation Tool: clear signing 위험을 줄이는 심층 방어 무결성 확인, 제안 단계·제공 상태 미확인, validation gate와 별개(DFNS-ANS-40).
- 에어갭 흐름의 거래 승인은 DFNS policy engine이 따로 맡는다(DFNS-ANS-40).
- validation gate 위치는 서명 전이다(DFNS-ANS-04, DFNS-HSM-08). 거래 서명 보안 흐름 그림의 '브로드캐스트 전' 배치는 다른 고객용 그림이다(DFNS-FLOW-01).
- 핫 서명(온라인 MPC·온라인 HSM) 공통 통제: DFNS 정책 강제, attested payload, Governance Engine(선택), validation gate(최종 바이트 수준 거래 검토)(DFNS-ANS-41).
- Governance Engine 지금 검증: governed identity(사용자·credential 증명을 서명된 Merkle root와 대조), signed API intent·credential·권한을 governed records와 대조. signer는 지갑 키 사용 전에 engine 서명을 확인한다(DFNS-PROP-02).
- Governance Engine roadmap: 독립된 정책·승인 검증, 정확한 거래 해시 binding(DFNS-PROP-02).
- Governance Engine 정책 검증: 목표: 정책·한도·quorum 2026년 말(DFNS-ANS-12). 다른 고객용 흐름 그림은 검증 항목에 rule validation을 넣는다(DFNS-FLOW-01).
- Governance Engine 정책 maker/checker
  - 워크숍 회신: 정책·사용자 maker/checker 무결성 검토용 선택 기능(DFNS-ANS-41).
  - roadmap 회신: 정책 tamper-evidence는 2026년 말 목표(DFNS-ANS-12).

### HSM 후보

| 후보 | 지원 목록 | 키 보관 | HSM 경로 HD | 오프라인 서명 |
|---|---|---|---|---|
| Thales Luna | 있음(DFNS-ONPREM-24, DFNS-HSM-02, DFNS-HSM-05) | sealed 또는 HSM-resident(DFNS-HSM-05) | 지금 지원(DFNS-HSM-01, DFNS-ANS-03) | 모델 E(Thales Luna USB·Linux 서버), PRODUCTION ROLL-OUT(DFNS-HSM-07) |
| Securosys Primus | 있음(온프렘 장비·CloudHSM, DFNS-ONPREM-24, DFNS-HSM-02, DFNS-HSM-05) | sealed만(DFNS-HSM-05) | 없음(DFNS-HSM-01). 목표: hsm-driver 다음 release, 개발 완료(DFNS-ANS-03, DFNS-ANS-36) | 에어갭 랙형(Securosys)·데스크톱형(MacOS + YubiHSM) 둘 다 지원(DFNS-ANS-42). SKA 모델 D의 true air gap 변형, DESIGNED·개별 계약(DFNS-HSM-07). HSM 소개서 모델 D true air gap과 SKA 승인자용 Offline Signer·Validation Tool 버전이 같은 것인지(DFNS-ANS-43) 확인 필요 |

- HSM 경로 HD는 Thales Luna·IBM EP11만(DFNS-HSM-01). IBM은 sealed master key 방식(DFNS-HSM-04).
- Thales Luna는 strict FIPS 모드 밖 partition이 필요하다(DFNS-HSM-05).
- Thales offline(모델 E): Dfns 랩 검증은 secp256k1만, Ed25519는 아직(DFNS-HSM-05, DFNS-HSM-07).
- Offline Signer(모델 C): MacBook + YubiHSM 2, early-access, 운영 fleet은 스테이션 최소 4대·관리자 YubiKey 4개(DFNS-HSM-07).
- Offline Signer(MacBook + YubiHSM) 이중 래핑(DFNS-ANS-38)
  - 자산 키 catalog는 HSM 밖에 암호화해 둔다.
  - 안쪽: YubiHSM이 fleet 래핑 키로 감싼다.
  - 바깥쪽: 인가된 Mac이 Secure Enclave 보호 fleet 자료에서 파생한 catalog 키로 감싼다.
  - 서명 때 Mac이 바깥을 벗기고 YubiHSM이 안쪽 키를 가져와 쓴 뒤 지운다.
  - Mac·YubiHSM 논리적 2-of-2.
- Offline Signer(MacBook + YubiHSM) HSM 활성화 조건(DFNS-ANS-39)
  - Macbook 로그인·Touch ID·운영용 YubiKey 모두 필요.
  - DFNS 증명(attested) batch만 처리.
  - 등록된 Mac만 fleet YubiHSM을 활성화한다.
  - 서명은 YubiHSM 2(FIPS 140-3) 안에서만.
  - 코드 서명·notarization·Gatekeeper·hardened runtime·Keychain으로 앱을 지킨다. 보호가 꺼지거나 바이너리가 변조되면 macOS가 실행을 거부한다.
  - Dfns는 앱이 비정상 종료되거나 다른 위반이 있어도 서명을 허용하지 않아야(fail closed) 한다고 설명한다.
  - M5·MIE로 HSM 자격 증명·세션 비밀을 보호한다. M5 MIE 지원은 Dfns 회신만, Apple 글은 A19만(APPLE-MIE-01).
- Offline Signer(MacBook + YubiHSM)는 단순 중계(proxy)가 아니라 서명에 꼭 거치는 통제(DFNS-ANS-43)
  - 페이로드를 인증한 뒤에만 Secure Element가 바깥 계층을 푼다.
  - 키는 YubiHSM에 상주하지 않는다.
  - Dfns는 SKA와 비슷한 서명 보류 장치라고 설명한다.
- 제안서 목표 그림의 콜드 계층: 은행 콜드 사이트 2곳, 각 Linux 또는 macOS 워크스테이션 + HSM(Yubico·Thales·Securosys), 확인 대상(DFNS-PROP-02).
- Utimaco u.trust GP: 목표 2027(DFNS-HSM-05).
- HSM 경로 Ed25519 파생은 hardened 전용(DFNS-HSM-01).
- Offline Signer 경로의 HD는 확인 전(DFNS-HSM-01).
  - YubiHSM은 객체 256개 제한(YUBICO-HSM-01), 네이티브 HD seed·자식 파생 없음(DFNS-ANS-38) — 키 catalog를 HSM 밖에 둔다.
  - Offline Signer가 HD 지갑을 지원하는지는 아직 답이 없다.
- IBM HPCS는 후보에서 뺀다(DFNS-HSM-01).
- Securosys SKA 키는 export할 수 없다(SECUROSYS-SKA-01).
- Securosys SKA(모델 D): DESIGNED(개별 계약), Transaction Security Broker가 승인을 HSM에 전달, 변형은 air-gapped approval·true air gap(DFNS-HSM-07). 목표: TSB·SKA 전체 지원 4분기 우선순위, 개발 중(DFNS-ANS-37).
- SKA만 쓰면 승인자는 거래가 아니라 해시를 blind signing한다. SKA 승인자에게 거래 바이트·뜻을 보여 주는 Offline Signer·Validation Tool 버전 개발 중(DFNS-ANS-43).

## 5. 체인 노드

- 노드 RPC 엔드포인트는 은행이 네트워크마다 제공한다(DFNS-ONPREM-02).
- 서명된 거래는 그 노드로 브로드캐스트된다(DFNS-ONPREM-02).
- 자체 노드 대신 외부 노드 제공자를 써도 된다(DFNS-ANS-33).
- 제안서 목표 그림은 인덱싱·블록체인 노드를 전용 플랫폼 안에 둔다(DFNS-PROP-02).
- 구성도의 노드: Ethereum·Base·Solana·Tron([구성도](../vendor/diagrams/dfns-onprem-infra-baseline-idc.html)).
- 노드 요구 조건은 DQ-23, 노드 장애 시 동작은 DQ-24 — 둘 다 미문의.

## 6. 설치·업그레이드 전달

- 업그레이드는 release마다 차분이 아닌 완전한 새 서명 번들로 온다(DFNS-ONPREM-08, DFNS-ONPREM-12).
- 번들은 풀기 전에 서명된 checksum 목록·release 공개키·cosign 공개키로 검증한다(DFNS-ONPREM-12).
- 이미지 채널은 pull-through·복제·오프라인 OCI tarball 중 하나다(DFNS-ONPREM-12).
- 릴리스 반영 순서: 서명된 릴리스 받기 → 무결성 검사 → 은행 스테이징 시험 → 변경 통제 승인 → 롤백 준비 뒤 반영(DFNS-PROP-01).
- 전달 경로·JFrog 접속 조건: DQ-34 미문의.

## 7. 이중화·DR·백업

- 복구 묶음:
  - MPC — Keyshares DB + signer 키(DFNS-ANS-24)
  - HSM sealed — keystore DB + root wrap key(DFNS-ANS-09)
  - HSM persistent — HSM partition의 HD master key, HSM 벤더 백업 절차(DFNS-HSM-04)
- HSM driver·HSM active-active: 같은 root key 공유(DFNS-HSM-06).
- 연속성 안: 소스 코드 escrow, 백업·복원·서명 예행 연습(DFNS-PROP-01).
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
| DQ-51 | Securosys Primus의 HSM 경로 HD·Solana·SKA·TSB — 남은 것: HD 저장 방식, SKA 승인 대기 서명 처리 | 회신 대기 |
| 새 질문 후보 | HSM 소개서 모델 D true air gap과 SKA 승인자용 Offline Signer·Validation Tool 버전이 같은 것인지(DFNS-HSM-07, DFNS-ANS-43) | 미문의 |
| 새 질문 후보 | 은행 사이트 MPC signer를 TDX TEE에서 돌릴 수 있는지 | 미문의 |

- 각 질문의 원문·회신: [onprem.md](../vendor/questions/onprem.md)
