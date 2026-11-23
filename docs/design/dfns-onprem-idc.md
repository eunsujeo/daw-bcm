# Dfns 온프렘 — 은행 데이터센터(IDC) 설치 정리 (2026-11-13)

- 구성도: [IDC 인프라 구성도](../vendor/diagrams/dfns-onprem-infra-idc.html)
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
- Keyshares DB — PostgreSQL이다(DFNS-ANS-25).
- PostgreSQL 논리 DB 9개(DFNS-ONPREM-14).
- 앱 계층은 arm64 노드(DFNS-ONPREM-14), HSM driver는 amd64 호스트(DFNS-ONPREM-13).
- HSM driver 호스트: 데이터센터의 Linux·Windows 서버 또는 컨테이너 호스트, HSM 장비 옆(DFNS-HSM-06).
- HSM driver 신원 인증서: Dfns와 certificate signing ceremony로 발급(DFNS-HSM-06).
- HSM driver의 나가는 연결은 회사 HTTP proxy를 거칠 수 있다. HSM 영역으로 들어오는 방화벽은 열지 않는다(DFNS-HSM-03).
- 체인 RPC 엔드포인트 — 활성 네트워크마다 하나 이상, 비밀 저장소에 둔다(DFNS-ONPREM-02, DFNS-ONPREM-15).
- 메일(SMTP 또는 SendGrid) — 필수(DFNS-ONPREM-15).
- 컨테이너 registry(DFNS-ONPREM-15).
- 관측 수집기(OTLP) — 선택(DFNS-ONPREM-15).
- OIDC·시세 API·captcha·Slack — 선택(DFNS-ONPREM-15).
- validation gate 서버 — 운영자 gate(DFNS-HSM-06), signer 설정에 gate URL(DFNS-ANS-04).
- Offline Signer 하드웨어와 키 — 고객이 보유(DFNS-OFFLINE-01).
- Vault 봉인 해제 방식 선택(3절).
- HSM 경로를 쓰면 HSM(partition·user·PIN), PKCS#11 클라이언트 설정, driver 호스트, keystore용 PostgreSQL, root wrap key 백업 방안([배포 개요](../vendor/source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.15).

### 키트(Dfns 전달)

- 서명된 버전별 release 번들 하나 — handbook과 runbook(Vault initialization, HSM ceremony, organization bootstrap, day-2 operations 등) 포함(DFNS-ONPREM-11).
- Helm umbrella release 하나에 약 20개 workload(DFNS-ONPREM-14).
- 키트는 플랫폼 독립적으로 설계됐다(DFNS-ANS-34).
- 서명된 릴리스·지원·Terraform + Helm 배포 도구(DFNS-PROP-01).
- 서명 계층 소프트웨어: MPC signer·delivery relay·hsm-proxy·hsm-driver(DFNS-PROP-01, DFNS-ONPREM-13). hsm-driver를 돌리는 호스트는 은행 준비(DFNS-HSM-06).
- Governance Engine(선택) — 은행이 호스팅(DFNS-PROP-01, DFNS-ONPREM-07).
- Offline Signer 앱(선택)(DFNS-OFFLINE-01).
- Kafka·Istio는 필수이고 바꾸거나 미룰 수 없다([배포 개요](../vendor/source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.18).

### 확인 필요

- Kafka·Redis·로드 밸런서·DNS·TLS 인증서·운영 접속 경로·외부 통신 출구·Terraform 상태 저장소를 키트에 외부 구성 요소로 지정할 수 있는지(escape hatch 범위).
- 배포 개요 p.18 "pointing the kit at a hand-built cluster is not a supported path"와 escape hatch의 관계.
- HSM driver 연결용 로드 밸런서를 IDC에서 무엇으로 두는지.
- IDC에서 Vault·Istio를 키트가 설치하는지. 서비스 메시·비밀 저장소를 설치하는 L2 단계는 AWS 기준 배포 흐름에 있다(DFNS-ONPREM-23).
- MPC 백업 저장 위치.

### 개발 중(Dfns가 개발 중·목표라고 한 것)

- Securosys TSB·SKA 전체 지원(hsm-driver): 9월 PoC 연동 완료, 전체 지원 개발 시작, 4분기 작업 우선순위, 회신에 release 일정 없음(DFNS-ANS-37). 소개서 상태는 모델 D DESIGNED(DFNS-HSM-03).
- Securosys·SKA·TSB를 쓰는 에어갭 Offline Signer 변형: 만드는 중, 승인자 키를 YubiKey에서 만드는 것 지원 예정(DFNS-ANS-37).
- SKA 승인자에게 거래 바이트·뜻을 보여 주는 Offline Signer·Validation Tool 버전: 만드는 중, release·날짜 없음(DFNS-ANS-43). 위 에어갭 변형(DFNS-ANS-37)과 같은 개발 대상인지는 자료에 없다.
- Securosys HD(hsm-driver): 시험·개발 완료, 목표: hsm-driver 다음 release(DFNS-ANS-36).
- HSM root key 교체: 목표: Q4 2026(HSM 서명 소개서 p.06 범례: 현재 release candidate에 있음), 운영자 수동 절차. Securosys·AWS CloudHSM, Thales Luna는 application-key 모드만, IBM EP11은 card-led, YubiHSM 2·Thales Luna USB는 지원 없음(DFNS-HSM-05).
- Utimaco u.trust GP: 목표: 2027(DFNS-HSM-05).
- IBM Offline Signing Orchestrator(모델 B) 경로의 HD 지갑: 2027 계획([HSM 서명 소개서](../vendor/source/dfns/DFNS-HSM-Signing-Solutions-Overview-v1.2.md) p.08).
- Offline Signer(모델 C) Signing Integrity enforcement(운영자가 돌리는 Governance Engine의 요청별 유효한 증명이 없으면 거부): 목표: 2027(DFNS-HSM-08). 지금은 Dfns 정책 엔진이 승인하고 Dfns가 전송용으로 서명한 batch만 받아 그 서명과 batch 무결성을 확인한다(DFNS-OFFLINE-01, [HSM 서명 소개서](../vendor/source/dfns/DFNS-HSM-Signing-Solutions-Overview-v1.2.md) p.09).
- Governance Engine 정책 tamper-evidence(한도·quorum 포함): 목표: 2026년 말(DFNS-ANS-12).
- Governance Engine 독립 정책·승인 검증, 정확한 거래 해시 binding: roadmap, 시기 없음, 대상 데이터·방식은 자료에 없음(DFNS-PROP-02).
- 개발 중으로 분류하지 않은 것:
  - Solana HD를 지갑 API로 쓰려면 제품 API 수정이 먼저 필요하다 — 선행 조건, 일정 미확인(DFNS-ANS-36).
  - 에어갭 Validation Tool: 제안, 제공 상태 미확인. SKA 승인자용 버전(DFNS-ANS-43)과 같은 구현인지는 자료에 없다(DFNS-ANS-40).
  - Thales Luna USB(모델 E): 본체는 PRODUCTION ROLL-OUT, 제품화·Ed25519·운영자 ceremony 시기는 개별 협의(DFNS-HSM-07, [HSM 서명 소개서](../vendor/source/dfns/DFNS-HSM-Signing-Solutions-Overview-v1.2.md) p.11). 서명 무결성 강제(Signing Integrity enforcement)는 DESIGNED(DFNS-HSM-08).
  - TDX signer: 제안서 그림에 나온 확인 항목 — 확인 필요(DFNS-PROP-02).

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
- root key 교체: 목표 Q4 2026(HSM 서명 소개서 p.06 범례: 현재 release candidate에 있음), 운영자 수동 절차. Securosys·AWS CloudHSM, Thales Luna는 application-key 모드만, IBM은 card-led, YubiHSM 2·Thales Luna USB는 없음, Utimaco는 아직(DFNS-HSM-05).
- Schnorr(Taproot)·Stark·BLS 서명은 HSM 경로에서 안 된다(DFNS-HSM-05).
- HSM CLI(break-glass): Dfns 없이 운영자 키로 HSM에서 직접 서명, Dfns 쪽 통제를 모두 우회한다. Connected HSM만 지원, 다른 모델은 개별 계약(DFNS-HSM-03, DFNS-HSM-08).
- validation gate는 서명 영역 밖에 두고 signer·HSM driver가 서명 전에 부른다(DFNS-ANS-22, DFNS-HSM-08).
- Offline Signer(모델 C)·Thales offline(모델 E)에는 validation gate가 없다. 연결형 HSM(A)은 지원, IBM OSO(B)는 개별 계약, Securosys SKA(D)는 설계상 적용(DFNS-HSM-08).
- 에어갭 흐름의 Validation Tool: clear signing 위험을 줄이는 심층 방어 무결성 확인, 제안 단계·제공 상태 미확인, validation gate와 별개(DFNS-ANS-40).
- 에어갭 흐름의 거래 승인은 DFNS policy engine이 따로 맡는다(DFNS-ANS-40).
- validation gate 위치는 서명 전이다(DFNS-ANS-04, DFNS-HSM-08). 거래 서명 보안 흐름 그림의 '브로드캐스트 전' 배치는 다른 고객용 그림이다(DFNS-FLOW-01).
- 핫 서명(온라인 MPC·온라인 HSM) 공통 통제: DFNS 정책 강제, attested payload, Governance Engine(선택), validation gate(최종 바이트 수준 거래 검토)(DFNS-ANS-41).
- Governance Engine 지금 검증: governed identity(사용자·credential 증명을 서명된 Merkle root와 대조), signed API intent·credential·권한을 governed records와 대조. signer는 지갑 키 사용 전에 engine 서명을 확인한다(DFNS-PROP-02).
- Governance Engine roadmap: 독립된 정책·승인 검증, 정확한 거래 해시 binding — 시기 없음(DFNS-PROP-02).
- Governance Engine 정책 tamper-evidence(정책·한도·quorum으로 넓힘): 목표: 2026년 말(DFNS-ANS-12). 다른 고객용 흐름 그림은 검증 항목에 rule validation을 넣는다(DFNS-FLOW-01).
- Governance Engine 정책 maker/checker
  - 워크숍 회신: 정책·사용자 maker/checker 무결성 검토용 선택 기능 — 제공 시점은 말하지 않았다(DFNS-ANS-41).
  - roadmap 회신: 정책 tamper-evidence는 2026년 말 목표(DFNS-ANS-12).

### HSM 후보

| 후보 | 지원 목록 | 키 보관 | HSM 경로 HD | 오프라인 서명 |
|---|---|---|---|---|
| Thales Luna | 있음(DFNS-ONPREM-24, DFNS-HSM-02, DFNS-HSM-05) | sealed 또는 HSM-resident(DFNS-HSM-05) | 지금 지원(DFNS-HSM-01, DFNS-ANS-03) | 모델 E(Thales Luna USB·Linux 서버), PRODUCTION ROLL-OUT(DFNS-HSM-07) |
| Securosys Primus | 있음(온프렘 장비·CloudHSM, DFNS-ONPREM-24, DFNS-HSM-02, DFNS-HSM-05) | sealed만(DFNS-HSM-05). SKA(모델 D)로 보호하는 키는 HSM에 남고 sealed 불가(DFNS-ANS-37) | 없음(DFNS-HSM-01). 목표: hsm-driver 다음 release, 개발 완료(DFNS-ANS-03, DFNS-ANS-36) | 워크숍 회신: 에어갭 랙형(Securosys)·데스크톱형 둘 다 지원, 랙형 제공 시기는 회신에 없음(DFNS-ANS-42). 소개서: SKA 모델 D의 true air gap 변형, DESIGNED·개별 계약(DFNS-HSM-07). 개발 중: SKA 승인자용 Offline Signer·Validation Tool 버전(DFNS-ANS-43), Securosys·SKA·TSB 에어갭 Offline Signer 변형(DFNS-ANS-37). 이 구성들이 서로 같은지는 확인 필요 |

- HSM 경로 HD는 Thales Luna·IBM EP11만(DFNS-HSM-01) — 연결형 경로 기준. IBM OSO(모델 B) 경로의 HD는 2027 계획(2절 '개발 중'). IBM은 sealed master key 방식(DFNS-HSM-04).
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
- Securosys SKA(모델 D): DESIGNED(개별 계약), Transaction Security Broker가 승인을 HSM에 전달, 변형은 air-gapped approval·true air gap(DFNS-HSM-07). TSB·SKA 전체 지원은 개발 중, 4분기 작업 우선순위, 회신에 release 일정 없음(DFNS-ANS-37).
- SKA만 쓰면 승인자는 거래가 아니라 해시를 blind signing한다. SKA 승인자에게 거래 바이트·뜻을 보여 주는 Offline Signer·Validation Tool 버전 개발 중(DFNS-ANS-43).

## 5. 체인 노드

- 노드 RPC 엔드포인트는 은행이 네트워크마다 제공한다(DFNS-ONPREM-02).
- 서명된 거래는 그 노드로 브로드캐스트된다(DFNS-ONPREM-02).
- 자체 노드 대신 외부 노드 제공자를 써도 된다(DFNS-ANS-33).
- 제안서 목표 그림은 인덱싱·블록체인 노드를 전용 플랫폼 안에 둔다(DFNS-PROP-02).
- 구성도의 노드: Ethereum·Base·Solana·Tron([구성도](../vendor/diagrams/dfns-onprem-infra-idc.html)).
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

## 9. 이전 IDC 구성도의 표 (2026-10-21 회신 기준)

이전 그림(Baseline 인프라 구성도 IDC판, 지금은 지움)에 있던 표를 그대로 옮겼다. 그 뒤에 확정된 내용은 1~8절과 [IDC 인프라 구성도](../vendor/diagrams/dfns-onprem-infra-idc.html)를 따른다.

### AWS판에서 바뀐 자리

| AWS판(Baseline) | IDC판 | 상태 |
|---|---|---|
| 고객 전용 AWS 계정 · 서울 리전 · VPC | 은행 데이터센터(IDC) 테두리 | AWS와 무관하게 배포 가능(Dfns 회신 2026-10-20(DQ-40)). 망 구역·서버 배치는 자료에 없음 |
| Amazon EKS | Kubernetes 클러스터 | 은행 준비, 키트에 외부 관리 구성 요소로 지정(Dfns 회신 2026-10-21(DQ-40)). 배포 개요(AWS 기준)는 손으로 만든 클러스터를 지원하지 않는다고 적음(p.18) — 지원 범위는 설치 협의에서 확인 |
| Aurora PostgreSQL | PostgreSQL(비밀번호 인증) | 은행 준비, 키트에 외부 관리 구성 요소로 지정(Dfns 회신 2026-10-21(DQ-40)). 인증 방식은 Baseline 열(DFNS-ONPREM-19) |
| Amazon MSK | Kafka(SCRAM) | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인. 인증 방식은 Baseline 열(DFNS-ONPREM-19) |
| ElastiCache | Redis(비밀번호 인증) | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인. 인증 방식은 Baseline 열(DFNS-ONPREM-19) |
| NLB(TLS 종료) | 로드 밸런서 | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인. TLS 종료 위치 미확인(AWS 참조: LB에서 종료, DFNS-ANS-19) |
| HSM driver 전용 NLB | 전용 로드 밸런서(TLS passthrough) | IDC에서 무엇으로 두는지 미확인 |
| Route 53 | DNS | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인 |
| ACM | TLS 인증서 | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인 |
| CloudFront + WAF(선택) | 캐시·웹 방화벽(선택) | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인 |
| Systems Manager(SSM bastion) | 운영 접속 경로 | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인. 배포 개요는 우리 VPN이나 내부 runner도 된다고 적음(p.12) |
| NAT gateway | 외부 통신 출구 | 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인. 구성 미확인 |
| Amazon S3(Terraform 상태·MPC 백업) | Terraform 상태 저장소 · MPC 백업(선택) | Terraform 상태 저장소는 은행 준비로 보임 — 키트에서 외부 지정이 되는지 설치 협의에서 확인. MPC 백업 저장 위치 미확인 |
| Vault AWS KMS auto-unseal | Vault 봉인 해제 — HSM · Transit · Shamir 중 은행 보안 지침대로 | Dfns 회신 2026-10-20(DQ-40). 방식별 세부 구성·초기화 절차 미확인 |
| AWS 비밀·권한 서비스(Secrets Manager · KMS · IAM) | 뺐다 | Baseline에서는 Vault KV · Vault Transit · Vault Kubernetes auth가 맡는다(DFNS-ONPREM-19). KMS의 auto-unseal 자리는 위 줄 |
| Nitro Enclave | 쓸 수 없음 | AWS 기능이라 AWS-Native 비밀 백엔드가 필요하다(DFNS-ANS-08) |
| AWS-Native 참조 배포 규모 표 | 넣지 않았다 | IDC 규모는 회신에 없음(AWS 참조 규모는 DFNS-ANS-28) |

- Dfns 회신(2026-10-21)은 키트가 기반 계층을 만들어 주지 않고, 외부에서 관리하는 구성 요소(Kubernetes·Postgres 등)를 지정하는 우회 방법이 있다고 했다. 그 밖의 구성 요소를 외부로 지정할 수 있는지와 지원 범위는 설치 협의에서 확인한다.

### 구성 요소 역할

| 구성 요소 | 역할 |
|---|---|
| Dfns (벤더) | 설치 묶음(서명된 버전별 release 번들 — handbook·runbook 포함)을 전달한다(DFNS-ONPREM-11). 번들에는 무결성 자료(서명된 checksum 목록·release 공개키·cosign 공개키)가 들어 있다. 컨테이너 이미지는 세 채널 중 하나로 받는다 — Dfns 제공 registry 자격 증명(pull-through), 우리 저장소로 복제(replication), 오프라인 OCI tarball을 제공 스크립트로 우리 registry에 넣기. 문서는 망이 분리된 운영 환경에 오프라인 방식을 권한다(DFNS-ONPREM-12). 새 버전을 JFrog Artifactory로 받는다는 것은 Slack 회신에만 있다(DQ-30 회신 2026-09-30, DFNS-ANS-13) — 세 채널 중 어느 것인지는 DQ-34로 물을 항목이다(아직 묻지 않음). 배포 뒤에는 Dfns 인프라에 런타임 의존이 없다(DFNS-ONPREM-01 — 문서는 AWS 계정 기준). |
| BCM | 수탁 지갑의 온체인 자산 이동을 한곳에서 처리하는 서비스. Java SDK로 Dfns API를 불러 지갑을 만들고 출금을 요청하며, 웹훅으로 입금·확정 알림을 받는다. Dfns API를 부를 때 쓰는 계정 토큰·서명 키와 웹훅 확인용 비밀값을 보관한다. |
| 은행 데이터센터(IDC) | 규제에 따라 AWS가 아니라 은행 자체 데이터센터에 설치하는 경우의 테두리. Dfns는 AWS와 무관하게 배포할 수 있고 Baseline 프로필 구성 요소는 받은 자료에 있다고 답했다(Dfns 회신 2026-10-20(DQ-40), 원문 "Yes you can deploy independent of AWS, you have the baseline profile components listed"). 망 구역·서버 배치·이중화 구성은 자료에 없어 그리지 않았다. |
| DNS | Dfns API 주소(도메인)를 관리한다. AWS판은 Route53 hosted zone이다(DFNS-ONPREM-20). 배포 개요(AWS 기준 문서)는 edge TLS에 실제 DNS 위임이 필요하고, edge TLS 없는 내부 전용 도메인도 지원하는 대안이라고 적는다(배포 개요 p.18). 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| TLS 인증서 | 밖에서 들어오는 HTTPS 연결에 쓰는 인증서. AWS판은 ACM TLS 인증서다(DFNS-ONPREM-20). 배포 개요(AWS 기준 문서)는 edge TLS의 인증서 확인에 실제 DNS 위임이 필요하다고 적는다(배포 개요 p.18). 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| 캐시·웹 방화벽 | (선택) 밖에서 오는 요청을 먼저 받아 캐시하고(CDN), 나쁜 요청을 걸러 낸다(웹 방화벽). AWS판은 CloudFront CDN과 WAF다(DFNS-ONPREM-20). 쓸지는 day 0 결정 항목이다(배포 개요 p.15). 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| HSM 경로 | 단독으로도, MPC와 함께도 쓸 수 있는 서명 방식이다(DFNS-ANS-22, DFNS-ANS-17). 지갑 키는 HSM(예: Thales Luna) 안에서 만들어지고, 감싼 형태로만 keystore DB에 저장된다(DFNS-ONPREM-18). HSM 옆의 연결 프로그램(hsm-driver)이 클러스터 안 hsm-proxy로 먼저 연결하므로 HSM 쪽으로 들어오는 연결이 필요 없다(DFNS-ONPREM-13). 복구에는 HSM의 root wrap key와 keystore DB가 둘 다 필요하다(DFNS-ANS-09). 배포 개요가 HSM 경로에서 우리가 준비한다고 적은 것은 HSM(partition·user·PIN), 벤더 PKCS#11 클라이언트 설정, driver 호스트, keystore DB용 PostgreSQL 인스턴스, root wrap key 백업 방안이다(배포 개요 p.15). AWS 참조 배포에서는 driver가 Istio ingress NLB와 별도인 전용 NLB(TLS passthrough)로 연결하며, 그 NLB는 driver의 egress IP로 제한할 수 있다(DFNS-ANS-19) — IDC에서 무엇으로 두는지는 미확인. |
| 로드 밸런서 | 밖에서 들어온 요청을 클러스터 입구(Istio ingress gateway)로 넘긴다. AWS 참조 배포 회신으로는 TLS가 NLB에서 끝나고, NLB에서 Istio gateway까지는 사설 서브넷 안의 평문 HTTP이며, 서비스 사이는 메시 안에서 mTLS로 통신한다. 기본은 인터넷 공개(internet-facing)이고 internal로 바꿀 수 있다(DFNS-ANS-19 — AWS 참조 배포 기준, IDC의 TLS 종료 위치와 배치는 미확인). AWS판은 NLB다. 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| 외부 통신 출구 | Dfns 배포 환경 밖으로 나가는 통신이 지나는 곳 — 메일, 컨테이너 이미지 받기(registry pull), 배포 환경 밖 노드 RPC. AWS 참조 배포에서는 NAT gateway 하나를 3개 가용 영역이 함께 쓰고, VPC 밖 통신이 모두 여기를 지난다(DFNS-ANS-19 — AWS 참조 배포 기준). IDC에서 무엇으로 두는지는 미확인. 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| Offline Signer | (선택) 서명 방식의 하나로, 네트워크 경로가 없다(AWS판 회신은 "AWS 계정 밖", DFNS-ANS-17 — IDC에서의 배치 위치는 자료에 없음). Dfns가 정책으로 승인한 요청을 거버넌스 서명과 함께 묶으면, 운영자가 SD 카드로 오프라인 서명 장치(데스크톱 Mac + YubiHSM 또는 랙 HSM Controller + 고객 HSM)에 옮기고 장치의 증명된 응답을 가져온다. 하드웨어와 키는 우리가 보유한다. 운영자가 가져온 서명 응답을 온라인에서 API로 플랫폼에 올리면 플랫폼이 검증·브로드캐스트한다 — batch 하나가 에어갭을 두 번 건넌다(DFNS-OFFLINE-01). MacBook + YubiHSM 2 형태는 자산 키를 이중 래핑해 HSM 밖 catalog에 둔다 — 안쪽은 YubiHSM fleet 래핑 키, 바깥쪽은 Mac Secure Enclave 보호 catalog 키, Mac·YubiHSM 논리적 2-of-2(DFNS-ANS-38). HSM 활성화에는 Macbook 로그인·Touch ID·운영용 YubiKey가 모두 필요하고 DFNS 증명 batch만 처리한다(DFNS-ANS-39). 앱은 코드 서명·notarization·Gatekeeper·hardened runtime·Keychain으로 지키고, 변조되면 macOS가 실행을 거부하고, Dfns는 비정상 종료·위반 때도 서명을 허용하지 않아야(fail closed) 한다고 설명한다(DFNS-ANS-39). M5·MIE로 HSM 자격 증명·세션 비밀을 보호한다 — M5 MIE 지원은 Dfns 회신만, Apple 글은 A19만(DFNS-ANS-39, APPLE-MIE-01). MacBook + YubiHSM 구성의 Offline Signer는 단순 proxy가 아니라 서명에 꼭 거치는 통제다 — 페이로드를 인증한 뒤에만 바깥 계층을 풀고, 키는 YubiHSM에 상주하지 않는다(DFNS-ANS-43). YubiHSM은 객체 256개 제한(YUBICO-HSM-01)·네이티브 HD seed 없음(DFNS-ANS-38)이라 키 catalog를 HSM 밖에 둔다. Offline Signer(모델 C)·Thales offline(모델 E)에는 validation gate가 없다 — 연결형 HSM(A)은 지원, IBM OSO(B)는 개별 계약, Securosys SKA(D)는 설계상 적용(DFNS-HSM-08). 별개로 에어갭 흐름의 Validation Tool(clear signing 위험 완화 심층 방어 무결성 확인)이 제안됐고 제공 상태는 미확인이다(DFNS-ANS-40). 워크숍 회신은 에어갭 랙형(Securosys)·데스크톱형(MacOS + YubiHSM) 둘 다 지원한다고 적는다(DFNS-ANS-42) — 랙형 제공 시기와, 팩트시트 랙형(DFNS-OFFLINE-02)·HSM 서명 소개서 모델 D true air gap(DFNS-HSM-07)과의 관계는 확인 필요. |
| Kubernetes 클러스터 | Dfns 서비스와 서명 계층이 컨테이너로 도는 곳. AWS판은 Amazon EKS다(DFNS-ONPREM-20). 배포 개요는 L1 위는 표준 Kubernetes이고 앱은 Helm 차트와 컨테이너 이미지로 온다고 적는다(배포 개요 p.05). 앱 계층 이미지는 arm64다(DFNS-ONPREM-14). hsm-driver는 보통 별도 amd64 호스트이고(DFNS-ONPREM-13), governance engine은 AWS판 회신으로는 amd64 노드가 필요하다(DFNS-ANS-19) — IDC에서 필요한 노드는 확인 필요. Baseline의 비밀 저장소 HashiCorp Vault도 이 클러스터 안에서 돈다(DFNS-ANS-19, DFNS-ONPREM-03). Kafka와 Istio는 필수이고 바꾸거나 미룰 수 없다(배포 개요 p.18). 준비 주체 — 은행이 준비한다. 키트는 기반 계층을 만들어 주지 않고, 외부에서 관리하는 기반 구성 요소를 지정하는 우회 방법(escape hatch)이 있으며 회신은 그 예로 Kubernetes·Postgres를 들었다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra", "escape hatch that allows to specify externally managed infrastructure components (kubernetes, Postgres, etc)"). 지원 범위는 설치 협의에서 확인. 배포 개요(AWS 기준 문서)는 Terraform 계층이 배포 경로이고, 차트만으로는 DB·토픽·비밀·DNS를 만들 수 없으며, 키트를 손으로 만든 클러스터에 붙이는 것은 지원하지 않는다고 적는다(배포 개요 p.18). 회신은 키트의 우회 방법(escape hatch)으로 외부 관리 구성 요소를 지정할 수 있다고 했다 — 지원 범위는 설치 협의에서 확인. |
| Istio ingress gateway | 클러스터로 들어오는 요청의 입구. 클러스터 안 서비스끼리는 서로 인증서를 확인하고 암호화해서 통신한다. 로드 밸런서에서 여기까지는 사설 서브넷 안의 평문 HTTP다(DFNS-ANS-19 — AWS 참조 배포 기준). Istio는 필수이고 바꿀 수 없다(배포 개요 p.18). |
| 인증 · 권한 | 인증과 조직·사용자 수명 주기(WebAuthn passkey 기반), 권한을 맡는다. |
| 지갑 · 전송 | 지갑 생성·관리, 전송(출금), 거래 전송(브로드캐스트)을 맡는다. |
| 서명 조정 | 서명 계층을 움직이는 서비스(signer coordination). |
| 정책(승인) | 출금 승인·컴플라이언스 규칙. 거래는 여기서 승인된 뒤에 서명으로 넘어간다. |
| 블록체인 연동 | 여러 체인의 거래 만들기, 수수료 계산, 네트워크 정보를 맡는다(blockchain integrations). 거래 브로드캐스트는 이 플랫폼 서비스가 한다(DFNS-ANS-22). |
| 블록체인 인덱싱 | 블록을 수집하고(block ingest) 거래를 확정한다(transaction finalization)(DFNS-ONPREM-05). 공개 문서 기준으로는 거래가 블록에 포함된 뒤 네트워크별 Confirmation Delay(Ethereum 12블록, Base 10블록)가 지나면 확정 이벤트가 나온다(DFNS-CONF-01 — 공개 문서 기준, 온프렘 release의 같은 동작은 회신으로 확인하지 않음). |
| 웹훅 | 입금·확정 같은 이벤트를 고객 시스템(BCM)으로 보내 준다. 서비스 사이의 이벤트는 Kafka로 주고받는다. |
| admin · aliases | admin과 aliases 서비스. 벤더 자료에는 이름만 있고 기능 설명은 없다. |
| 시세 · metrics | market data와 metrics 서비스. 벤더 자료에는 이름만 있다. 외부 시세 API 연동(수수료 추정·시세·스테이킹 데이터, 선택)은 외부 연동 칸에 따로 적었다(DFNS-ONPREM-15). |
| 대시보드 2개 | 사용자용(end-user)과 운영자용(staff·operator) 관리 화면. |
| 초기화 작업 2개 | DB 구조 반영(schema migration)과, 발급 키(issuer key)와 첫 운영 조직을 만드는 1회성 초기 설정(bootstrap). |
| governance engine | (선택) Dfns가 제공하는 위·변조 검증 구성 요소. 사용자·credential·권한 같은 통제 대상 데이터를 Merkle tree로 관리하고, 서명 요청마다 요청자의 신원·권한이 조작되지 않았다는 증명을 확인한 뒤에만 서명을 허락한다(DFNS-ONPREM-07). 정책·한도는 아직 다루지 않는다 — 정책·한도·quorum tamper-evidence는 2026년 말 목표(DFNS-ANS-12). 서명 영역 안에 있지 않다 — AWS판 회신으로는 proxy는 API 서비스 옆에서, engine 서버는 클러스터 안이나 HSM 옆에서 돌며, amd64 노드와 자체 로드 밸런서가 필요하다(DFNS-ANS-19). IDC에서 engine 서버 위치와 필요한 노드·로드 밸런서는 확인 필요. 지금 검증은 governed identity와 signed API intent·credential·권한, 독립된 정책·승인 검증과 정확한 거래 해시 binding은 roadmap, 시기 없음(제안서, DFNS-PROP-02). 다른 고객용 거래 서명 보안 흐름 그림은 검증 항목에 rule validation을 넣는다(DFNS-FLOW-01). 워크숍 회신은 정책·사용자 maker/checker 무결성 검토용 선택 기능으로 적고 제공 시점은 말하지 않았다(DFNS-ANS-41). |
| MPC signer | 개인 키를 조각으로 나눠 signer가 하나씩 갖는다. 기본은 signer 5개·3-of-5이고 다른 구성은 협의로 지원한다. signer는 relay에서 mTLS로 작업을 끌어간다(DFNS-ONPREM-13). 아무 3개로 서명한다(DFNS-ANS-08). signer는 서명만 플랫폼에 돌려주고, 우리 노드나 체인에 연결하지 않는다(DFNS-ANS-22). |
| delivery relay | signer들이 서명 작업을 가져가는 중계 서비스. signer는 밖에서 들어오는 연결을 받지 않고 relay에서 mTLS로 작업을 끌어간다. |
| Keyshares DB | MPC 키 조각을 담는 PostgreSQL DB로, MPC signer 클러스터 하나에 DB 하나다. signer마다 자기 DB 사용자로 접속하고 Row-level security로 자기 행만 본다. 담는 것은 키 조각, 키 메타데이터(공개 키·curve·threshold), presignature, 프로비저닝 상태다. 키 조각·presignature·상태는 signer가 암호화해 쓰고, 메타데이터는 암호화하지 않는다(DFNS-ANS-25). signer는 자기 키로 암호화하고 그 키는 비밀 저장소(Baseline은 Vault)에 있으며, 복구에는 DB와 이 키들이 함께 필요하다(DFNS-ANS-24). 개요 구성도(p.09)는 서명 영역 안에 그린다(DFNS-ONPREM-13). AWS 참조 배포에서는 별도 DB로, 서비스 DB들과 같은 Aurora PostgreSQL 16 클러스터에 올라간다(DFNS-ANS-28). IDC에서의 배치·버전은 미확인이다. |
| Nitro Enclave | 쓸 수 없음. Nitro Enclave는 AWS 기능으로, signer 키를 PCR8 증명에 묶인 AWS KMS 키와 Secrets Manager로 봉인하므로 AWS-Native 비밀 백엔드가 필요하다(DFNS-ANS-08). Baseline은 비밀 백엔드가 Vault이고 day 0 뒤에는 바꿀 수 없다(DFNS-ONPREM-03). |
| validation gate | (선택) 서명 직전의 관문. gate URL(선택 HMAC·TLS/mTLS)로 설정하며, HTTP 200만 허용하고 다른 응답이나 연결 실패는 막는다(fail-closed). platform policy engine과 User Action Signing이 그 앞에서 먼저 통과해야 한다. 켜면 서명하기 전에 실행되고, MPC 경로에서는 키를 밖으로 내보내는(export) 요청에도 실행된다(DFNS-ANS-04). HSM 모델별로 Offline Signer(C)·Thales offline(E)에는 없고, IBM OSO(B)는 개별 계약, Securosys SKA(D)는 설계상 적용이다(DFNS-HSM-08). 서명 영역 밖에 있고 signer와 HSM driver가 부른다(DFNS-ANS-22). 배치는 고객이 정한다. signer·driver가 실행되는 곳에서 닿아야 하고, 서명 영역 밖이 기본이다. gate를 켠 경로에서는 모든 서명이 gate를 기다리므로 gate 지연이 서명마다 더해지고 gate가 멈추면 서명도 멈춘다 — 같은 region·VPC(회신의 AWS 기준 표현)에 replica 2개 이상을 권한다. 인증은 고객 CA의 TLS·mTLS와 선택 공유 비밀값(signer가 요청 본문에 서명)이다(DFNS-ANS-27). 같은 회신의 Nitro 조건은 해당 없다(Nitro는 AWS-Native 필요, DFNS-ANS-08). 위치는 서명 전이다(DFNS-ANS-04, DFNS-HSM-08). 거래 서명 보안 흐름 그림의 브로드캐스트 전 배치는 다른 고객용 그림이다(DFNS-FLOW-01). 핫 서명에서는 최종 바이트 수준 거래 검토를 맡는다(DFNS-ANS-41). |
| hsm-proxy | HSM 경로일 때 클러스터 안에 두는 중계기. HSM 옆의 hsm-driver가 mTLS로 먼저 연결해 오고 proxy가 그 연결을 받는다. HSM 쪽으로 들어오는 연결이 필요 없다(DFNS-ONPREM-13). |
| HashiCorp Vault | Baseline의 비밀 백엔드로 배포 키트의 기본 프로필이다(release ≥ 1.929). 비밀 백엔드는 day 0에 고정되며 이후 전환할 수 없다(DFNS-ONPREM-03). Vault는 클러스터 안에서 돈다(DFNS-ANS-19). 역할 — 비밀 저장은 Vault KV, envelope 암호화는 Vault Transit, PKI·mTLS는 Vault PKI, 서비스 인증은 Vault Kubernetes auth(서비스마다 역할 하나), 클러스터로 비밀 전달은 Vault Agent injector다(DFNS-ONPREM-19). 서비스 비밀, 서비스별 transit 키, 서명 계층이 쓰는 PKI mount를 담는다(DFNS-ONPREM-21). 플랫폼 인증 발급 키(issuer key)는 Vault KV에(DFNS-ONPREM-22), 서명 계층 mTLS의 CA·중간 CA도 비밀 저장소에 있다(DFNS-ONPREM-17). signer가 Keyshares DB 데이터를 암호화하는 자기 키도 Vault에 있다(DFNS-ANS-24). Dfns는 플랫폼이 Vault를 서비스로 쓰며 봉인·봉인 해제 구성은 고객이 어떻게 배포하느냐에 달렸다고 답했다(Dfns 회신 2026-10-20(DQ-40), 원문 "the platform used vault as a service"). AWS판 문서는 Raft HA와 AWS KMS auto-unseal로 띄운다고 적는다(DFNS-ONPREM-20). 초기화 — 배포 06단계에서 vault operator init을 실행하고 recovery key와 첫 root token을 바로 우리가 보관하며, root token은 Pause 3에서 한 번 더 쓰고 폐기한다(DFNS-ONPREM-23). recovery key와 root token을 가진 쪽이 비밀 저장소를 통제한다(DFNS-ONPREM-22). 이 절차는 KMS auto-unseal을 적은 AWS 기준 문서의 것이라, 은행이 고른 봉인 해제 방식에서 받는 값과 절차가 같은지는 미확인. 번들 runbook에 Vault initialization이 있다(DFNS-ONPREM-11). 미확인 — 대상 release의 실제 구성값, IDC에서의 HA 구성, Vault 인스턴스 수·자원 규모. |
| Vault 봉인 해제(unseal) | Dfns 회신 2026-10-20(DQ-40): 봉인·봉인 해제 구성은 고객이 어떻게 배포하느냐에 달렸고, HSM·Transit·Shamir 봉인 해제를 은행 보안 지침에 따라 모두 쓸 수 있다(원문 "HSM/Transit/Shamir unseal can all be used dependent on the banks security guidelines"). AWS판의 AWS KMS auto-unseal(DFNS-ONPREM-20) 자리다. 미확인 — 방식별 세부 구성(어느 HSM이나 어느 Transit 대상을 쓰는지 등), 키트가 각 방식을 설정해 주는지, 초기화 때 받는 값. |
| PostgreSQL | 서비스마다 따로 쓰는 논리 DB 9개(인증, 지갑, 키 저장, 정책 등)(배포 개요 p.07). Baseline의 DB 인증은 PostgreSQL 비밀번호다(DFNS-ONPREM-19). AWS판은 관리형 PostgreSQL 클러스터(Aurora Serverless v2)다(DFNS-ONPREM-20). DB master 자격 증명은 우리 secrets manager에 두고 파일이나 상태에 넣지 않는다(배포 개요 p.15). 준비 주체 — 은행이 준비한다. 키트는 기반 계층을 만들어 주지 않고, 외부에서 관리하는 기반 구성 요소를 지정하는 우회 방법(escape hatch)이 있으며 회신은 그 예로 Kubernetes·Postgres를 들었다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra", "escape hatch that allows to specify externally managed infrastructure components (kubernetes, Postgres, etc)"). 지원 범위는 설치 협의에서 확인. |
| Kafka | 서비스끼리 이벤트를 주고받는 메시지 통로. 인덱서와 주기 작업이 여기서 이벤트를 받는다. 온프렘 이벤트 버스는 Kafka만 쓴다(DFNS-ONPREM-04). Baseline의 Kafka 인증은 SCRAM(비밀번호)이다(DFNS-ONPREM-19). AWS판은 관리형 Kafka(MSK)다(DFNS-ONPREM-20). 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| Redis | 자주 쓰는 데이터를 잠시 담아 두는 캐시. Baseline의 캐시 인증은 Redis 비밀번호다(DFNS-ONPREM-19). AWS판은 관리형 Redis(ElastiCache)다(DFNS-ONPREM-20). 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| 운영 접속 경로 | 운영자가 비공개 클러스터 endpoint에 닿는 길. AWS판은 SSM bastion이다(DFNS-ONPREM-20). 배포 개요(AWS 기준 문서)는 제공 SSM bastion 터널이 기본이고, 우리 VPN이나 내부 runner도 똑같이 된다고 적는다(배포 개요 p.12, 원문 "your own VPN or an in-VPC runner work equally"). 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| Terraform 상태 저장소 | 계층마다 따로 두는 Terraform 상태를 보관한다(DFNS-ONPREM-20). AWS판 문서는 버전 관리·KMS 암호화 S3 bucket 하나이고, 서명 계층 상태에는 전용 KMS 키를 권한다(DFNS-ONPREM-16). IDC에서 무엇에 두는지는 미확인. 준비 주체 — 은행 준비로 보인다. 키트는 기반 계층을 만들어 주지 않는다고 했다(Dfns 회신 2026-10-21(DQ-40), 원문 "it would not provision the infra"). 외부 관리 구성 요소 지정(escape hatch)의 예로 회신이 이름을 든 것은 Kubernetes·Postgres뿐이고 나머지는 "etc"라, 이 구성 요소를 키트에서 외부로 지정할 수 있는지는 설치 협의에서 확인. |
| MPC 백업 | (선택) MPC를 쓸 때 고를 수 있는 우리 보관 암호화 백업. 키 조각을 우리가 가진 공개키로 한 번 더 암호화해 버전 관리 저장소(AWS판 문서는 S3 bucket)에 쓰며, 이 백업으로는 Dfns 없이 복구할 수 있다(DFNS-ONPREM-16). IDC에서의 저장 위치는 미확인. |
| 컨테이너 저장소 | Dfns 이미지를 두는 우리 컨테이너 저장소(registry). 이미지 받는 방식은 세 채널 중 하나다 — 제공 스크립트로 오프라인 OCI tarball 넣기, 우리 저장소로 복제(replication), Dfns 제공 registry 자격 증명으로 받기(pull-through). 문서는 망이 분리된 운영 환경에 오프라인 방식을 권한다(DFNS-ONPREM-12). |
| Ethereum Sepolia 노드 | Dfns가 블록을 읽고 서명된 거래를 보내는 Ethereum 노드. 실행 프로그램과 합의 프로그램을 함께 돌려야 한다. |
| Base Sepolia 노드 | Base 네트워크 노드. Base는 Ethereum 위에서 도는 네트워크라서 Ethereum(Sepolia) 노드 주소도 함께 쓴다. |
| Solana Devnet 노드 | Dfns가 블록을 읽고 서명된 거래를 보내는 Solana 노드. |
| Tron Nile 노드 | Dfns가 블록을 읽고 서명된 거래를 보내는 Tron 노드. |
| 메일 | 가입·복구·로그인 메일을 보낸다. 사실상 필수이며, 우리 메일 릴레이(STARTTLS·TLS)나 SendGrid를 쓴다. 메일이 준비되기 전에 온보딩하는 비상 절차가 문서화되어 있다(DFNS-ONPREM-15). |
| 관측 수집기 | Dfns 서비스는 JSON 로그와 OTLP 트레이스를 내보내고, Prometheus·Grafana는 들어 있지 않다(DFNS-ONPREM-15). 신호별로는 trace와 metric을 OTLP로 우리 수집기에 보내고, 로그는 컨테이너 stdout으로 나간다(DFNS-ANS-19). |
| OIDC | (선택) 우리 인증 시스템(IdP)으로 로그인하게 한다. OIDC를 강제한 조직은 가입 메일 없이 온보딩한다. 배포 단계에서 넣는 값이 아니라, 배포 뒤 대시보드의 조직 설정으로 켠다(DFNS-ANS-18). |
| 시세 API · captcha · Slack | (선택) 수수료 추정·시세·스테이킹 데이터 API, 로그인 보호용 captcha(reCAPTCHA), 운영 알림용 Slack. |

- 근거: AWS와 무관한 배포·Vault 봉인 해제 방식·키트의 플랫폼 독립은 Dfns 회신 2026-10-20(DQ-40, DFNS-ANS-34), 키트가 기반 계층을 만들지 않고 외부 관리 구성 요소를 지정하는 우회 방법이 있다는 것은 Dfns 회신 2026-10-21(DQ-40, DFNS-ANS-35)(원문은 docs/vendor/questions/send/dfns-followup-2026-10-20.en.md). AWS판 기반 계층 구성(L1·L2)은 DFNS-ONPREM-20, Baseline 열의 대응(Vault KV·Transit·Kubernetes auth·Agent injector·PKI, Kafka SCRAM·PostgreSQL·Redis 비밀번호)은 DFNS-ONPREM-19, Vault가 담는 것은 DFNS-ONPREM-21·DFNS-ONPREM-22·DFNS-ONPREM-17, Vault 초기화는 DFNS-ONPREM-23·DFNS-ONPREM-11, 비밀 백엔드 고정은 DFNS-ONPREM-03. 근거 ID가 없는 문장(표준 Kubernetes p.05, 논리 DB 9개 p.07, 운영 접속 p.12, 고객 준비 항목 p.15, 범위 제한 p.18)은 배포 개요 원문 쪽으로 적었다. 앱 계층·서명 계층·노드·외부 연동의 근거는 AWS판 Baseline 그림([dfns-onprem-infra-baseline.html](../vendor/diagrams/dfns-onprem-infra-baseline.html))과 같다. 서명 영역은 따로 그린 [서명 영역 상세 IDC판](../vendor/diagrams/dfns-onprem-signing-idc.html)에서 자세히 본다.
