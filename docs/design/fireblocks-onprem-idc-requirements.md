# Fireblocks 온프렘 — 은행 데이터센터(IDC) 설치 필수 요구사항 (초안, 2026-11-13)

## 1. 범위와 기본 조건

- 범위는 지갑 운영에 필요한 기능이다.
  - 지갑·주소 생성
  - 거래·메시지 서명
  - 정책·승인
  - 거래 제출·상태 추적
  - 웹훅
- 위 기능 전부가 IDC 안에서 돈다.
- 서명만 IDC에 두는 구성(Key Link, 온프렘 Co-Signer처럼 Fireblocks 클라우드에 연결하는 형태)은 이 요구를 채우지 못한다.
- 운영 중 Fireblocks 클라우드에 연결하지 않는다. 복구에도 Fireblocks 클라우드가 필요 없다.
- 밖으로 나가는 연결은 은행이 지정한 체인 노드 RPC(5절)뿐이다.
- 라이선스 확인·telemetry용 외부 통신도 없다.
- 특정 제품에 묶이지 않고 IDC 범용 제품과 호환한다(일반 Kubernetes·VM, 범용 DB·메시지 큐·캐시, PKCS#11 HSM, 사내 secret store, 사내 모니터링).
- 퍼블릭 클라우드(AWS 등)와 그 전용 서비스(KMS·Nitro·클라우드 SGX 등)를 쓰지 않는다.

## 2. 준비 나누기

### 은행이 준비

- Kubernetes 클러스터
- DB·메시지 큐·캐시(범용 제품, 예: PostgreSQL·Kafka·Redis)
- 컨테이너 registry(OCI 호환)
- 메일(필요하면)
- 로그·지표 수집기
- HSM(PKCS#11로 secp256k1·Ed25519 서명을 지원하는 제품, partition·사용자·PIN, PKCS#11 client)
- 체인 노드 RPC 엔드포인트

### Fireblocks가 전달

- 서명된 버전별 release 번들
- 설치·초기화·HSM ceremony·운영 runbook
- 배포 묶음(Helm 등)
- 위 은행 준비물을 external component로 지정해 쓰는 방법
- 필요한 서버 수·사양

## 3. secret store·unseal

- 서비스 비밀·암호화 키는 사내 secret store에 둔다(예: Vault).
- unseal 방식은 은행이 고른다(예: HSM·Transit·Shamir).
- 방식별 초기화·복구 절차를 runbook으로 받는다.

## 4. 서명·키

- 은행 HSM으로 서명한다. 특정 HSM 제품에 묶이지 않고, PKCS#11로 secp256k1·Ed25519 서명을 지원하는 HSM이면 쓸 수 있어야 한다(예: Thales Luna, Securosys Primus).
- 키는 HSM 밖에서 평문으로 존재하지 않는다.
- secp256k1(EVM·Tron)과 Ed25519(Solana)를 모두 지원한다.
- HD(마스터 키 하나에서 주소 파생)를 HSM에서 지원한다.
- 키 저장 방식은 HSM 안에 두기와 HSM 안 키로 감싸 DB에 두기 중 은행이 고른다.
- 방식별 백업 대상을 문서로 받는다.
- 서명 영역으로 들어오는 연결이 없다(서명 쪽이 먼저 연결을 연다).

## 5. 체인 노드

- 은행이 네트워크마다 노드 RPC 엔드포인트를 지정한다(은행 노드 또는 외부 노드 제공자).
- 서명된 거래는 그 노드로 보낸다.
- 대상 체인은 Ethereum·Base·Solana·Tron이고, 다른 체인으로 늘릴 수 있어야 한다.
- 노드 요구 조건과 노드 장애 때 동작을 문서로 받는다.

## 6. 설치·업그레이드

- 설치·업그레이드를 오프라인 번들로 받는다. 업그레이드도 버전마다 완전한 새 번들이다.
- 번들은 풀기 전에 서명·checksum으로 검증한다.
- 컨테이너 이미지는 오프라인 파일로 받아 사내 registry에 넣는다.

## 7. 이중화·DR·백업

- 무엇을 백업해야 복구되는지 문서로 받는다.
- DR 전환 때:
  - 전환 전에 받은 요청의 중복 방지가 유지된다.
  - 잃을 수 있는 기록(요청·서명·제출·웹훅)을 문서로 받는다.
  - 웹훅이 빠지거나 다시 오는지 문서로 받는다.
  - 두 사이트가 동시에 서명·제출하지 않는다.
  - API 주소·인증 정보가 그대로다.

## 8. 운영

- 로그·지표를 사내 수집기로 보낸다.

## 9. 고객 쪽 설치 방식의 클라우드 구성 요소와 IDC 대체 예

| Fireblocks 방식 | 지금 쓰는 클라우드 구성 요소 | IDC 대체 예 |
|---|---|---|
| API Co-Signer(AWS Nitro) | Nitro를 쓰는 EC2 | 사내 Kubernetes·VM |
| API Co-Signer(AWS Nitro) | KMS Customer Managed Key(MPC 키 조각 보호) | PKCS#11 HSM(예: Thales Luna·Securosys Primus) |
| API Co-Signer(AWS Nitro) | S3 bucket(Co-Signer 영구 저장) | 사내 object storage(S3 호환 등) |
| API Co-Signer(AWS Nitro) | IAM role | 사내 secret store(예: Vault)·사내 접근 관리 |
| API Co-Signer(Google Cloud Confidential Space) | Confidential Space VM(workload container) | 사내 Kubernetes·VM |
| API Co-Signer(Google Cloud Confidential Space) | Cloud KMS Customer Managed Key | PKCS#11 HSM(예: Thales Luna·Securosys Primus) |
| API Co-Signer(Google Cloud Confidential Space) | bucket | 사내 object storage(S3 호환 등) |
| API Co-Signer(Google Cloud Confidential Space) | IAM role·Workload Identity Pool provider | 사내 secret store(예: Vault)·사내 접근 관리 |
| API Co-Signer(Google Cloud Confidential Space) | Cloud Logging | 사내 모니터링 |
| API Co-Signer(SGX) | Azure·IBM Cloud·Alibaba Cloud의 SGX 서버 | 사내 Kubernetes·VM과 PKCS#11 HSM |
| API Co-Signer 설치(SGX) | Fireblocks S3·GitLab registry·Docker·PyPI·Intel 저장소에서 내려받기 | 사내 registry·사내 파일 저장소에 오프라인 반입 |
| Hosted MPC | SGX Co-Signer 셋(클라우드 또는 온프렘) | 사내 Kubernetes·VM과 PKCS#11 HSM |
| Key Link | 클라우드 HSM 또는 다른 키 관리 시스템 | PKCS#11 HSM(예: Thales Luna·Securosys Primus) |
| Key Link | Fireblocks 쪽 서명 요청 큐(Agent가 받아 감) | 범용 메시지 큐(예: Kafka) |
| Business Continuity Module | Fireblocks가 서명한 TLS 인증서 | 사내 인증서 발급 |
| Fireblocks 클라우드 | 정책·거래 처리·API·웹훅 | IDC 안 Fireblocks 구성 요소로 옮김 |
