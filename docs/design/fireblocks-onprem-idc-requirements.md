# Fireblocks IDC 온프렘 제안 — 필수 요구사항 (초안, 2026-11-13)

- 목적: Fireblocks에 은행 데이터센터(IDC) 안에 두는 온프렘 구성을 제안할 때, 꼭 되어야 하는 것을 정리한다.
- 근거:
  - 등록된 근거는 ID로 적는다([evidence.yaml](../vendor/evidence.yaml)).
  - Fireblocks 공개 문서는 문서 이름으로 적는다. 이전 조사 사본은 waas-wiki에 있다.
  - Fireblocks CSM 회신과 우리 직접 시험 기록도 근거로 쓴다.
- 같은 축의 Dfns 정리: [dfns-onprem-idc.md](dfns-onprem-idc.md), 문의 원장 [onprem.md](../vendor/questions/onprem.md).
- 이름 구분: Fireblocks의 "Business Continuity Module"은 이 문서에서 **연속성 모듈**로 적는다. "BCM"은 우리 서비스(daw-bcm)만 가리킨다.

## 전제(사용자 결정)

- 사유: 규제. 규제 사유가 많고 절차가 복잡해진다. 특정 은행이 아니라 일반적인 대비다.
- 범위: Fireblocks 플랫폼 전체가 아니라 **BCM이 쓰는 기능만** IDC에 둔다. 3절 기능 목록이 곧 제안 범위이고, 안 쓰는 기능은 넣지 않는다.
- Fireblocks 클라우드 사용 불가: 서명·정책·거래 처리·API·웹훅 어느 것도 Fireblocks 클라우드에 의존하지 않는다.
- Key Link·온프렘 Co-Signer 형태는 요구를 못 채운다. 서명만 고객 쪽이고 정책·거래 처리·제출·웹훅은 Fireblocks 클라우드이며, 고객 쪽 에이전트가 클라우드에 접속하는 구조이기 때문이다.
- 단 "은행 HSM으로 서명하고 키 재료는 HSM 밖으로 나가지 않는다"는 필수 요구로 유지한다. 요구 = HSM 서명 + BCM이 쓰는 기능 전부 IDC 안.
- 배포도 Dfns 온프렘과 같게 외부 의존이 없다. 설치·업그레이드는 오프라인이고, 라이선스 확인·텔레메트리용 외부 통신도 없다.
- AWS 등 퍼블릭 클라우드 사용 불가. IDC 제품과 호환해야 한다(일반 Kubernetes·VM, 범용 DB·메시지 큐, 은행 HSM, 사내 비밀 저장소, 사내 모니터링). 특정 클라우드 서비스(KMS·Nitro·클라우드 SGX 등)를 전제하지 않는다.

## 결론

- 지금 Fireblocks 구조에서 Fireblocks 클라우드에 있는 것(문서 "Fireblocks cloud architecture"):
  - API gateway·웹 콘솔·거래 관리(Transaction Manager)
  - 정책(Policy Service·TAP)·MPC 조정·Co-Signer 엔진
  - 블록체인 노드
- DR 서비스는 확장 비밀키(xprv·fprv)를 재구성한다. 오프라인 에어갭 기계에 보관하고 평소 쓰지 말라고 한다. 이 복구에 클라우드가 필요한지는 문서에 없다.
- 고객 쪽에 둘 수 있는 것과, 전제를 채우지 못하는 까닭:
  - API Co-Signer(온프렘 SGX 서버): 키 조각 하나를 갖고 Fireblocks 클라우드와 함께 서명한다(FB-COSIGN-02). 설치·운영에 Fireblocks 도메인으로 나가는 연결이 필요하다(문서 "Install SGX On-prem API Co-signer"). 정책·거래 처리·제출(노드)·웹훅은 Fireblocks 클라우드에 있다(문서 "Fireblocks cloud architecture"). → 서명만 고객 쪽이고 고객 쪽이 클라우드에 접속하는 구조라 요구를 못 채운다.
  - Hosted MPC: Co-Signer 셋을 모두 고객 환경에 두고 Fireblocks는 키 조각을 갖지 않는다(문서 "Hosted MPC Overview"). 연속성 모듈이 "SaaS가 멈췄을 때" 서명을 잇는 별도 제품이므로(문서 "Business Continuity Module"), 평소 거래 처리는 Fireblocks 클라우드를 쓴다. → 전제를 못 채운다.
  - Key Link: 서명 키를 고객 HSM에 두고, Agent가 Fireblocks 엔드포인트로 나가는 연결을 연다(CSM 회신 2026-08-28). 정책·거래 처리·제출·웹훅은 위와 같이 Fireblocks 클라우드다. → 서명만 고객 쪽이고 Agent가 클라우드에 접속하는 구조라 요구를 못 채운다. HSM으로 서명하는 방식 자체는 2절 요구와 맞는다.
  - 연속성 모듈: Hosted MPC 고객 전용이다. 클라우드가 멈췄을 때 고객 쪽 스택(자체 API·aggregator·Redis·오프라인 서명 콘솔)으로 서명만 잇는다(문서 "Business Continuity Module"). 정책·웹훅·노드 연결을 고객 쪽에서 하는지는 문서에 없다.
- 읽은 문서에서 찾지 못한 것: BCM이 쓰는 기능(서명·정책·거래 처리·API·웹훅·노드 연결)을 Fireblocks 클라우드 없이 고객 IDC에서 돌리는 제품.
- 그래서 제안의 핵심 요구:
  1. 은행 HSM으로 서명하고, 키 재료는 HSM 밖으로 나가지 않는다. HD 구조는 유지한다.
  2. BCM이 쓰는 기능 전부(정책·거래 처리·제출·API·웹훅)를 IDC 안에서 돌리고, Fireblocks 클라우드와 퍼블릭 클라우드에 의존하지 않는다.
  3. SaaS와 같은 API·웹훅·SDK를 쓴다. BCM의 Fireblocks 어댑터를 그대로 쓴다.
  4. 은행 자체 노드에 연결한다.
  5. 설치·업그레이드는 오프라인으로 받고, 운영 중 외부 통신이 없다.
  6. 기반 계층은 IDC 범용 제품으로 꾸린다(2-1절).

## 1. 배치 범위

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| BCM이 쓰는 기능의 서명·정책 엔진·거래 처리·API·웹훅이 모두 IDC 안에 있어야 한다. | 클라우드에 있다(Azure 핵심·SGX, AWS gateway·노드, GCP 캐시 — 문서 "Fireblocks cloud architecture"). 고객 쪽은 Co-Signer·Key Link Agent·연속성 모듈뿐이다. | 거래 처리·정책이 밖에 있으면 키를 IDC에 둬도 송금 판단과 기록이 IDC 밖에서 이루어진다. |
| 운영 중 IDC 밖으로 나가는 연결이 없다(라이선스 확인·텔레메트리 포함). 필요한 내부 통신 목록·방향을 문서로 받는다. | 온프렘 Co-Signer는 설치·운영에 Fireblocks 도메인·AWS S3·GitLab registry·Docker·PyPI·Intel 저장소로 나가는 443·5000 포트가 필요하다(문서 "Install SGX On-prem API Co-signer"). Key Link Agent는 Fireblocks 엔드포인트로 나가는 연결이 필요하다(CSM 회신). | 은행 망 분리에서 허용할 연결을 정해야 한다. |
| 체인 노드로 가는 연결만 예외로 두고, 그 목적지는 은행이 정한다. | 노드는 Fireblocks 클라우드에 있다(같은 문서). | 4절. |

## 2. 키

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 은행 HSM으로 서명하고, 키 재료는 HSM 밖으로 나가지 않는다. | Hosted MPC면 키 조각 셋이 모두 고객 환경에 있다(문서 "Hosted MPC Overview"). 기본 SaaS MPC는 두 조각이 Fireblocks 클라우드 Co-Signer에 있다(FB-COSIGN-02). Key Link는 키가 고객 HSM 안에만 있다(CSM 회신). | 은행이 키를 통제해야 한다. |
| 은행 HSM과 연동한다(PKCS#11, secp256k1·Ed25519). | Key Link는 HSM 종류를 정하지 않는다. 서명 알고리즘은 ECDSA secp256k1·EdDSA ed25519이고 PKCS#11로 연결한다. 고객 서버는 Fireblocks가 공개한 인터페이스·참고 코드로 고객이 만들거나, 운영자 콘솔이 든 패키지 서버 KeyLink Flow를 쓴다(CSM 회신). IDC에서 KeyLink Flow를 쓸 수 있는지는 모른다. | EVM과 Solana(Ed25519)를 함께 써야 한다. |
| 백업·복구를 은행이 통제한다. 복구에 Fireblocks 클라우드가 필요 없다. | Hosted MPC 백업 키트는 조각 셋(모바일 조각 1 + Guard Co-Signer 조각 2)과 에어갭 기계 두 대로 만든다(문서 "Hosted MPC Backup and Recovery"). Key Link는 HSM 자체 기능으로 백업한다(CSM 회신). Fireblocks DR 서비스는 확장 비밀키(xprv·fprv)를 재구성하며 평소 쓰지 말라고 한다(문서 "Fireblocks cloud architecture"). | 복구 경로가 밖에 있으면 키 통제가 완결되지 않는다. |
| HD 구조(마스터 키 하나에서 주소 파생)를 유지한다. | 워크스페이스는 BIP32 HD 구조다(FB-COSIGN-02). vault 주소의 BIP44 경로를 API로 읽는다(FB-VAULT-07, FB-VAULT-19). Key Link·Hosted MPC에서 같은 HD 구조인지는 읽은 문서에 없다. | 입금 주소를 미리 대량으로 만들고, 키 관리 부담을 줄인다. |

## 2-1. 기반 계층 — IDC 범용 제품

- Dfns IDC 정리([dfns-onprem-idc.md](dfns-onprem-idc.md) 2절 "은행 준비")와 같은 축이다.

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 실행 환경은 일반 Kubernetes 또는 VM이다. | 연속성 모듈은 Docker·Docker Compose(선택 Kubernetes), VM RAM 16GB(문서 "Business Continuity Module"). Key Link Agent는 Docker(CSM 회신). 플랫폼 전체의 실행 환경은 문서에 없다. | 은행 IDC 표준 장비에 올린다. |
| DB·메시지 큐·캐시는 은행이 고른 범용 제품을 쓴다. | SaaS는 Console·모바일 앱 캐싱 DB로 GCP Firebase를, Shell Services에 메시지 큐를 쓴다(문서 "Fireblocks cloud architecture"). 연속성 모듈은 Redis 6.2 이상(클러스터 아님)을 쓴다(문서 "Business Continuity Module"). BCM이 쓰는 기능에 필요한 DB·큐·캐시를 IDC 범용 제품으로 바꾸는 지원 구성은 문서에 없다. | 은행이 운영·감사하는 제품만 쓴다. |
| 키는 은행 HSM(PKCS#11 등), 비밀은 사내 비밀 저장소에 둔다. | Key Link는 PKCS#11 HSM에 연결한다(CSM 회신). 서비스 비밀 저장 방식은 문서에 없다. | 키·비밀 통제를 은행 안에 둔다. |
| 특정 클라우드 서비스(KMS·Nitro·클라우드 SGX 등)를 전제하지 않는다. | Co-Signer 설치 안내는 클라우드별(AWS Nitro·GCP·Azure·IBM·Alibaba)과 온프렘 SGX 서버(SGX 지원 Intel CPU, BIOS 설정)로 나뉜다(문서 "Install SGX On-prem API Co-signer" 등). | 퍼블릭 클라우드를 쓰지 않는다. 온프렘 SGX 서버를 은행 장비로 들일 수 있는지는 은행이 따로 정한다. |
| 로그·지표는 사내 모니터링으로 보낸다. | 8절. | 은행 관제. |

## 3. 기능 동등 — BCM이 쓰는 기능(= 제안 범위)

- 필수 요구: 온프렘에서 SaaS와 같은 API·웹훅·SDK가 동작해야 한다. BCM의 Fireblocks 어댑터를 바꾸지 않는다.
- 지금 상태: 아래 기능은 SaaS 테스트넷 workspace에서 쓰거나 시험했다. 온프렘에서 같은지는 문서가 없다.
- 이유: 벤더 두 곳(Dfns·Fireblocks)을 같은 API·이벤트로 지원하는 구조가 기능 하나라도 다르면 깨진다.

| BCM이 쓰는 기능 | 근거(SaaS) |
|---|---|
| vault 계정·자산 wallet·주소 만들기 | FB-VAULT-01, FB-VAULT-22 |
| 입금 주소 미리 만들기(bulk 계정 job, 명세상 beta) | FB-VAULT-08, FB-VAULT-14, FB-VAULT-17 |
| 사용자 정의 토큰 등록·입금·송금 | FB-ASSET-07, [시험 기록](../vendor/questions/fireblocks-custom-asset-direct-test-2026-11-04.md) |
| 송금 생성의 중복 방지(`externalTxId`) | FB-IDEMP-01 |
| 가속(RBF, `replaceTxByHash`) — 나중 범위(지금 BCM은 가속하지 않음, 송금 이벤트 `REPLACED` 칸만 둠) | FB-TX-22, FB-ANS-06 |
| 거래 상태·하위 상태·reorg 때 동작 | FB-ANS-01, FB-ANS-02, FB-ANS-03 |
| 웹훅 v2(JWKS 서명)·재시도·재전송 | FB-WH-01, FB-WH-03, FB-WH-04 |
| 정책 + Co-Signer 콜백 승인·거절, 여러 Co-Signer | FB-COSIGN-03, FB-COSIGN-04, FB-COSIGN-05 |
| EIP-712 서명(`TYPED_MESSAGE`) — 3009·permit 집금 | FB-COSIGN-04 |
| Gas Station 자동 충전 | 처음엔 충전 거래가 workspace 정책에 막힘([시험 기록](../vendor/questions/sweep-policy-gasstation-direct-test-2026-11-06.md)), 규칙을 넣은 뒤 충전·집금 성공([재시험 기록](../vendor/questions/sweep-fb-rerun-direct-test-2026-11-06.md)) |
| Gasless(EIP-7702 대납) | [시험 기록](../vendor/questions/fireblocks-gasless-7702-direct-test-2026-11-05.md) |
| Tron·Solana 계정·자산 | FB-VAULT-16, FB-VAULT-20 |
| 조회 한도(workspace 단위 60초 카운터) | FB-ANS-05 |
| Java SDK와 API 환경(base path) | FB-SDK-01, FB-SDK-03 |

## 4. 체인 노드

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 은행이 운영하거나 고른 노드에 연결한다(체인마다 엔드포인트 지정). | 노드는 Fireblocks 클라우드에 있다(문서 "Fireblocks cloud architecture"). 고객 노드 연결은 읽은 문서에 없다. | 서명된 거래를 IDC 밖 Fireblocks 노드로 보내면 1절과 맞지 않는다. |
| 노드 장애·지연 때 동작(재시도, 상태 표시, 다른 노드로 바꾸기)을 문서로 받는다. | 읽은 문서에 없다. | 송금 상태를 잘못 확정하지 않아야 한다. |
| 대상 체인: EVM(Ethereum·Base) 먼저, Tron·Solana. | SaaS에선 네 체인 계정을 만들었다(FB-VAULT-20). | 지원 범위를 정한다. |

## 5. 정책·승인

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 서명 전 정책 판단과 콜백이 IDC 안에서 돈다. | 정책 서비스는 클라우드에 있다(문서 "Fireblocks cloud architecture"). Co-Signer 콜백은 고객 쪽 서버를 부르고, 원문과 Fireblocks가 풀어 둔 값이 온다(FB-COSIGN-04, FB-COSIGN-05). | 승인 판단을 은행 안에서 해야 한다. |
| 정책 변경·사용자·Co-Signer 추가 같은 관리 작업은 여러 사람이 승인한다. | 정책을 바꾸려면 Owner와 Admin Quorum이 승인한다(문서 "Configuring Multiple API Co-signers in High Availability"). | 관리 작업 한 사람 통제를 막는다. |

## 6. 설치·업그레이드

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 설치·업그레이드 묶음을 오프라인으로 받는다. 라이선스 확인도 오프라인이다. | 온프렘 Co-Signer 설치 스크립트는 Fireblocks·AWS·GitLab·Docker·PyPI에서 내려받는다(문서 "Install SGX On-prem API Co-signer"). 오프라인 전달은 읽은 문서에 없다. | IDC가 인터넷에 연결되지 않을 수 있다. |
| release별 API 명세와 바뀐 점 공지를 받고, 업그레이드 시점은 은행이 정한다. | SDK는 짧은 주기로 major 버전을 낸다(FB-SDK-02). 온프렘 release 주기는 읽은 문서에 없다. | 어댑터 시험·배포 일정을 맞춘다. |
| 하드웨어 요구를 문서로 받는다. | 온프렘 Co-Signer: SGX 지원 Intel CPU, 4코어 이상, RAM 16GB, 저장 128GB, EPC 2GB, Ubuntu 22.04·24.04(같은 문서). 연속성 모듈: VM RAM 16GB, Docker(문서 "Business Continuity Module"). Key Link Agent: Linux·Docker, RAM 8GB, 암호화 SSD 100GB(CSM 회신). | 은행 IDC 장비 조달. |

## 7. 이중화·DR·백업

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 서명 구성 요소를 이중화한다(한 대가 멈춰도 서명). | API Co-Signer는 active-active가 되고, 문서 예시는 클라우드 2대 + 온프렘 passive 1대다(FB-COSIGN-03). 연속성 모듈은 active-active·active-passive를 지원한다(문서 "Business Continuity Module"). Key Link는 active/passive를 권하고 HA 자동화는 없다. 못 보낸 서명 요청은 Fireblocks 쪽 큐에 7일까지 남는다(CSM 회신). | 송금이 멈추지 않아야 한다. |
| DR 전환 때 진행 중 거래·nonce 상태가 이어진다. | 읽은 문서에 없다. | 전환 뒤 nonce가 어긋나면 송금이 막히거나 두 번 나갈 수 있다. |
| 백업 대상·주기·복구 절차를 은행이 운영할 수 있게 문서로 받는다. | API Co-Signer 서버·데이터 백업은 권하고 장비 교체·DR에 쓸 수 있다고 한다(문서 "Configuring Multiple API Co-signers in High Availability"). 정책·거래 기록 등 플랫폼 전체 백업의 범위·주기·절차는 읽은 문서에 없다. | IDC 장애 복구. |

## 8. 운영·감사

| 필수 요구 | 지금 Fireblocks 구조 | 왜 |
|---|---|---|
| 로그·지표를 은행 수집기로 내보낸다. | 읽은 문서에 없다. | 은행 관제와 장애 대응. |
| 관리 작업·승인·서명 기록을 감사용으로 남기고 내보낸다. | 읽은 문서에 없다. | 감사 대응. |
| 연속성 모듈·Co-Signer 통신은 TLS와 고객 서명 인증서로 한다. | 연속성 모듈은 고객 서명 인증서 TLS와 서명된 JWT를 쓴다. Fireblocks가 서명한 TLS 인증서도 요구한다(문서 "Business Continuity Module"). | 인증서 발급 주체를 정한다. |

## 9. 남은 질문(Fireblocks에)

1. 3절 기능(서명·정책·거래 처리·API·웹훅·노드 연결)을 Fireblocks 클라우드·퍼블릭 클라우드 없이 고객 IDC에서 돌리는 제품이 있는가? 없으면 고객 IDC에 둘 수 있는 제품(Hosted MPC·연속성 모듈·Key Link 등)마다 운영 중 Fireblocks 클라우드에 기대는 범위는 무엇인가?
2. 라이선스 확인·텔레메트리 등 운영 중 외부 통신 없이 동작하는가?
3. 그 구성에서 3절 기능이 SaaS와 같은 API·웹훅으로 동작하는가? 다르면 목록을 달라.
4. 고객 노드 연결을 지원하는가(체인별 엔드포인트, 장애 시 동작)?
5. Key Link·Hosted MPC에서 HD(BIP32) 파생 주소와 bulk 주소 만들기를 지원하는가?
6. 오프라인 설치·업그레이드 묶음과 release별 API 명세를 제공하는가? 묶음의 무결성은 어떻게 검증하는가?
7. DR 전환 때 진행 중 거래·nonce 상태가 어떻게 이어지는가?
8. 로그·지표·감사 기록을 고객 시스템으로 내보내는 방법은?
9. 라이선스·가격·지원 범위(Key Link는 별도 유료이고 구현 지원 패키지는 따로 견적 — CSM 회신. 온프렘 전체는?).
10. 규제 요구는 은행 규제 담당에게 따로 확인한다. Fireblocks에는 확인된 요구만 묻는다.
