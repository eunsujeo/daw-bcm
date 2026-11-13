<!-- 한글 번역본: DFNS-HSM-Signing-Solutions-Overview-v1.2.md(원문 변환본)를 옮겼다. 원문과 다르면 원문이 맞다.
     번역만 했고 요약·해석·추가 설명은 넣지 않았다. 쪽 번호는 원문과 같은 꼬리말 인쇄 번호다. 제품·기술 용어(HSM, control plane, signing plane, sealed, PKCS#11, Validation Gate, Signing Integrity 등)는 원어를 살렸다. -->

<!-- Page 01 (표지) — 머리말: ONCHAIN CORE BANKING -->

BUSINESS ARCHITECTURE · V1.1 · 2026년 11월

# DFNS의 HSM 서명

솔루션 현황: 서명 모델, 지원 하드웨어, 키 보관 위치(key residency), 그리고 각 서명을 둘러싼 통제

개념 · 키 보관 위치 · 운영 방식 · 벤더 지원 · 모델별 상세

<!-- 표지 그림: 세 장비 그림과 그 아래 글자 -->
- ONLINE — 연결된 HSM
- ORCHESTRATED — 오프라인 파티션
- AIR-GAPPED — 휴대형 스테이션

| 작성 | 대상 | 등급 | 날짜 |
|---|---|---|---|
| DFNS Solutions Team | 업무·기술 의사 결정권자 | <!-- 기밀 표기 있음, 옮기지 않음 --> | 2026년 11월 3일 |

<!-- Page 02 -->

01 · 요약

## 하나의 플랫폼, 키를 보유하는 여러 방법

DFNS는 사용자·지갑·정책·승인을 보유하는 control plane과, 개인 키가 존재하는 유일한 곳인 signing plane을 분리합니다. HSM 제품에서 signing plane은 운영자가 소유하거나 임차한 하드웨어 보안 모듈(HSM) 위에서 동작합니다. DFNS는 그 키를 절대 보유하지 않으며 운영자 네트워크 안으로 절대 연결하지 않습니다.

이 문서의 모든 서명 모델 앞에는 같은 DFNS API, policy engine, 지갑 모델이 놓입니다. 모델마다 달라지는 것은 키가 어디에 있는지, 하드웨어가 인터넷에서 얼마나 떨어져 있는지, 서명 하나에 얼마의 시간이 허용되는지입니다. 그래서 한 조직 안에서 모델을 조합할 수 있습니다: 운영 흐름용 online HSM 옆에 준비금용 air-gapped 계층을 둡니다.

| | |
|---|---|
| 5 | 서명 모델, online HSM부터 완전 air-gapped까지 |
| 4 | online 서명을 지원하는 HSM 제품군: Securosys, Thales, IBM, AWS |
| 2 | 대부분의 네트워크를 덮는 서명 방식: secp256k1 ECDSA와 Ed25519 |
| 0 | 운영자 네트워크 안으로 필요한 인바운드 연결 |

### 서명 모델 한눈에 보기

| 모델 | 방식 | 하드웨어 | 주 용도 | 상태 |
|---|---|---|---|---|
| A · Connected HSM | Online | Securosys Primus, Thales Luna, IBM Crypto Express, AWS CloudHSM | 운영 지갑, 지급, 자금(treasury) 흐름 | AVAILABLE |
| B · IBM Offline Signing Orchestrator | Offline, orchestrated | Crypto Express를 갖춘 IBM LinuxONE | 대규모 콜드 준비금, 몇 분 안에 서명 | AVAILABLE |
| C · DFNS Offline Signer | Offline, airgapped 스테이션 | YubiHSM 2를 붙인 Apple MacBook | 데이터센터 HSM 없는 콜드 보관 | AVAILABLE |
| D · Securosys 하드웨어 강제 승인(SKA) | Online HSM, offline 승인자 | Smart Key Attributes를 쓰는 Securosys Primus | HSM 자체가 강제하는 정족수와 시간 잠금 | DESIGNED |
| E · Thales Luna offline signer | Offline, airgapped 서버 | Linux 호스트에 연결한 Thales Luna USB HSM | Thales 하드웨어에서의 air-gapped 서명 | PRODUCTION ROLL-OUT |

**모든 모델의 공통점**
키는 인증된 하드웨어 안에서 생성되며, 키를 보호하는 root key는 그 하드웨어를 절대 떠나지 않습니다.
모든 서명 요청은 먼저 DFNS policy engine을 거치며, 여기서 승인·정족수·금액 기준·주소 허용 목록이 적용됩니다.
운영자는 online HSM 경로에서 자체 거부권(Validation Gate)을 더하고, 요청이 바뀌지 않았다는 암호학적 증명(Signing Integrity)을 요구할 수 있습니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 02 / 14 -->

<!-- Page 03 -->

02 · 개념

## 두 개의 plane, 한 방향의 신뢰

DFNS 배치에는 두 plane이 있습니다. **control plane**은 DFNS 플랫폼입니다: API, 인증, 지갑, 정책, 승인, 트랜잭션 구성과 브로드캐스트. 메타데이터를 보유하며 개인 키는 절대 보유하지 않습니다. **signing plane**은 키가 만들어지고 쓰이는 곳입니다. HSM 제품에서 signing plane은 운영자 쪽, 운영자 자신의 HSM 옆에 있습니다.

<!-- 그림 1: 그림 속 글자를 영역별로 옮김. 점선 상자(optional)는 그림 설명에 따름 -->
- CONTROL PLANE (DFNS 호스팅)
  - API and dashboard — 사용자, 서비스 계정
  - Policy engine — 규칙, 승인, 정족수
  - Transactions — 구성, 브로드캐스트
  - HSM proxy — 작업을 driver로 전달
- outbound mTLS (HSM driver → HSM proxy)
- SIGNING PLANE (운영자 운영)
  - Validation Gate — 선택적 거부권 (점선)
  - Governance engine — 선택적 증명 (점선)
  - Key database — sealed 지갑 키
  - HSM driver — 수신 대기 포트 없음
  - PKCS#11 (HSM driver → HSM)
  - HSM — root key, 절대 내보내지 않음

그림 1. Connected HSM 구조. driver가 DFNS로 향하는 유일한 연결을 바깥 방향으로 엽니다. 점선 요소는 선택 사항입니다.

### signing 쪽의 DFNS 구성 요소 세 가지

**HSM PROXY**
DFNS 플랫폼과 함께 동작합니다. 서명·키 생성 작업을 알맞은 driver로 보내고, 정상 driver를 우선하며, driver 하나를 잃으면 다른 쪽으로 넘깁니다(failover).

**HSM DRIVER**
운영자 환경에서 HSM 옆에서 동작합니다. 벤더의 PKCS#11 또는 고유 인터페이스로 HSM과 통신하고, 상호 인증 TLS로 proxy에 바깥 방향으로 접속합니다. 수신 대기 포트를 열지 않습니다.

**HSM CLI**
운영자가 보관하는 break-glass 도구입니다. 플랫폼을 영구히 쓸 수 없게 되면 DFNS 없이 HSM에 직접 운영자의 키로 서명할 수 있습니다.

### control plane이 동작하는 곳

모든 HSM 모델에 두 가지 호스팅 방식이 적용됩니다. **hybrid** 방식에서는 DFNS가 control plane을 서비스로 운영하고 운영자가 HSM과 driver를 운영합니다. **full on-premise** 방식에서는 운영자가 DFNS on-premise kit으로 control plane까지 운영하며, 이 kit은 현재 운영자 자신의 AWS 계정용으로 제공되고 다른 환경은 개별 계약(engagement)으로 제공됩니다. DFNS는 DFNS가 호스팅하는 하드웨어에서의 HSM 서명은 제공하지 않습니다.

**바깥 방향 연결만**
driver가 모든 연결을 시작합니다. 회사 HTTP proxy를 거쳐 동작하며 운영자 네트워크 쪽으로 방화벽을 열 필요가 없어서, HSM 영역은 인바운드 트래픽에 닫힌 채로 유지됩니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 03 / 14 -->

<!-- Page 04 -->

03 · 키 보관 위치

## 계층마다 고르는 키 보관 위치

DFNS HSM 배치 모델은 운영자가 계층별·벤더별로 지갑 키를 어디에 둘지 정하게 합니다: root key로 봉인(sealed)해 HSM 밖에 두거나, HSM 파티션 안에 상주시키거나, 휴대형 오프라인 스테이션에 둡니다. 각 패턴은 root key를 인증된 하드웨어에 두며, 용량·백업·감사의 모양이 각각 달라서 한 조직이 여러 패턴을 나란히 운영할 수 있습니다.

<!-- 그림 2: 세 칸의 글자를 칸 순서대로 옮김 -->
- Sealed keys — 기본값, 모든 벤더
  - HSM — root key, 절대 내보내지 않음
  - wrapped (HSM → 운영자 데이터베이스)
  - Operator database — sealed 지갑 키
- HSM-resident HD master — Thales Luna
  - HSM partition — HD master key
  - 지갑 키는 HSM 안에서 파생
- Offline sealed keys — DFNS Offline Signer
  - YubiHSM 2 — wrap key
  - wrapped 후 다시 암호화 (YubiHSM 2 → MacBook)
  - MacBook — Secure Enclave 계층

그림 2. 세 가지 보관 패턴. 보라색 물체는 서명 하드웨어이며, 모든 패턴에서 root key를 보유합니다.

| 패턴 | 동작 방식 | 영향 |
|---|---|---|
| **Sealed keys** 기본값, 모든 벤더 | 각 지갑 키는 HSM 안에서 생성되고, 내보낼 수 없는 root key로 암호화("wrapped")된 상태로만 HSM을 떠납니다. 암호화된 blob은 운영자가 운영하는 데이터베이스에 저장됩니다. 서명할 때 HSM이 내부에서 키를 unwrap해 서명한 뒤 폐기합니다. | 지갑 수 제한 없음. root key를 가진 어느 HSM이든 서명할 수 있어 확장과 failover가 단순함. 복구에는 데이터베이스와 root key 백업이 둘 다 필요함. |
| **HSM-resident HD master** Thales Luna | 계층적 결정론(HD) master key가 HSM 파티션에 계속 머뭅니다. 지갑 키는 HSM 안에서 여기서 파생됩니다(secp256k1은 BIP-32, Ed25519는 SLIP-10). 암호화된 키 재료도 HSM을 떠나지 않습니다. | 키 데이터베이스 없음. master 하나가 많은 지갑을 맡을 수 있음. 백업은 벤더의 HSM 백업 절차에 의존함. |
| **Offline sealed keys** DFNS Offline Signer | 키는 YubiHSM 2에서 생성되어 장치의 wrap key로 wrapped된 채 내보내지고, 노트북 Secure Enclave가 가진 키로 한 번 더 암호화됩니다. 서명하는 동안에만 YubiHSM에 적재됩니다. | 두 계층에서 하드웨어에 묶임. 각 사이트는 자기 YubiHSM과 Mac 없이는 서명할 수 없음. 추가 사이트는 cloning ceremony로 wrap key를 받음. |

HSM을 통한 HD 파생은 IBM Crypto Express에서도 sealed master key 방식으로 쓸 수 있습니다. 기존 키를 HSM 경로로 가져오는(import) 일은 표준 절차로 제공하지 않습니다. 키는 하드웨어 안에서 만들어집니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 04 / 14 -->

<!-- Page 05 -->

04 · 운영 방식

## 몇 초부터 손으로 하는 서명까지

모델들은 서명 하드웨어가 네트워크에서 얼마나 떨어져 있는지, 그리고 그 결과 서명에 얼마나 걸리는지가 다릅니다. online 모델은 몇 초 안에 서명하며 운영 흐름에 맞습니다. offline 모델은 속도를 격리와 바꾸며 드물게 움직이는 준비금에 맞습니다. IBM OSO는 이들 가운데 특별합니다: 격리된 파티션들이 메모리 안에서 요청을 주고받으므로, air gap을 유지하면서도 몇 분 안에 서명합니다.

<!-- 그림 3: 세로축 "Isolation: network → air gap", 가로축 "Signing latency: seconds → days"(눈금 seconds · minutes · hours · days). 점은 아래(덜 격리)에서 위(더 격리) 순서로 옮김. D·E는 점선 원 -->
- A — Connected HSM (seconds)
- A+ — Hardened approvals (seconds와 minutes 사이)
- D — Securosys SKA (minutes와 hours 사이, 점선)
- B — IBM OSO (minutes)
- E — Thales offline (hours, 점선)
- C — Offline Signer (hours)

그림 3. 격리 대비 서명 지연. 오른쪽에 있는 모델일수록 승인과 서명 사이에 물리적 단계가 더해집니다.

| 방식 | 뜻 | 모델 |
|---|---|---|
| Online | driver가 HSM에 항상 닿을 수 있습니다. DFNS에서 승인된 요청은 승인 뒤 사람 단계 없이 몇 초 안에 서명됩니다. | A · Connected HSM |
| Online, hardened approvals | 같은 online 구조에 더 엄격한 사람 통제를 더합니다: 모든 승인자에게 하드웨어 보안 키(FIDO2, AAL3), DFNS 정책의 더 큰 정족수와 시간 지연. 흔히 "warm"이라 부릅니다. | A, 설정으로 |
| Online HSM, hardware-enforced quorum | 오프라인일 수 있는 승인자 정족수가 승인 토큰에 서명하기 전까지 HSM 자체가 서명을 거부하며, 시간 잠금을 강제할 수 있습니다. | D · Securosys SKA |
| Offline, orchestrated | 서명 하드웨어는 네트워크가 없는 IBM LinuxONE 장비 한 대의 파티션에 있습니다. orchestrator가 자체 정책에 따라 한 방향 메모리 내 링크로 요청을 옮깁니다. 손으로 옮기는 것이 없어 서명이 몇 분 안에 돌아옵니다. | B · IBM OSO |
| Offline, air-gapped station | 한 번도 연결되지 않는 전용 서명 스테이션입니다. 요청과 서명은 이동식 매체로 오가고, 운영자가 batch마다 직접 승인합니다. 가장 느린 방식이며 시간 단위로 잽니다. | C · Offline Signer<br>E · Thales offline |

DFNS 정책은 이 모든 단계보다 먼저 실행됩니다. offline 서명은 DFNS policy engine이 이미 승인하고 DFNS가 전송용으로 서명한 요청에 대해서만 만들 수 있습니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 05 / 14 -->

<!-- Page 06 -->

05 · 벤더 지원

## 지원 하드웨어와 각각이 할 수 있는 일

HSM driver는 다음 하드웨어 제품군을 지원합니다. 기능은 각 HSM이 제공하는 암호 메커니즘에 따라 달라서 벤더마다 다릅니다.

| HSM | SECP256K1 ECDSA | ED25519 | 보관 위치 | ROOT KEY 교체 | 상태 |
|---|---|---|---|---|---|
| **Securosys Primus** 어플라이언스 또는 CloudsHSM | Yes | Yes | Sealed | Q4 2026 | AVAILABLE |
| **Thales Luna** 네트워크 또는 PCIe HSM | Yes | Yes | Sealed 또는 HSM-resident | Q4 2026 application-key 모드만 | AVAILABLE |
| **IBM Crypto Express (EP11)** IBM Z와 LinuxONE | Yes | Yes | Sealed | Q4 2026 카드 주도(card-led) | AVAILABLE |
| **AWS CloudHSM** 운영자의 AWS 계정 | Yes | Q4 2026 non-FIPS 클러스터 | Sealed | Q4 2026 | AVAILABLE |
| **Yubico YubiHSM 2** Offline Signer 전용 | Yes | Yes | Offline sealed | No | AVAILABLE |
| **Utimaco** u.trust GP HSM | 2027 | 2027 | Sealed 또는 HSM-resident | 아직 없음 | 2027 |
| **Thales Luna USB** Offline, Linux 호스트(model E) | Yes DFNS 랩에서 | 아직 없음 | HSM-resident | No | PRODUCTION ROLL-OUT |

<!-- 표 범례 -->
- AVAILABLE — 출시되어 운영 환경에서 지원
- Q4 2026 — 만들어져 현재 release candidate에 포함, 2026년 4분기 예정
- 2027 — 개발 진행 중, 2027년 예정
- PRODUCTION ROLL-OUT — 운영 환경에 배포 중
- DESIGNED — 구조 확정, 개별 계약(engagement)으로 제공

### 표 읽는 법

- **서명 방식.** secp256k1 ECDSA는 Bitcoin, Ethereum과 EVM 네트워크, Tron과 비슷한 체인을 덮습니다. Ed25519는 Solana, Stellar, Aptos, Sui와 비슷한 체인을 덮습니다. Schnorr(Bitcoin Taproot), Stark, BLS 서명은 현재 어떤 HSM 모델에서도 쓸 수 없습니다.
- **Ed25519와 FIPS.** Ed25519는 일부 HSM이 FIPS 승인 모드에서 제한하는 메커니즘을 씁니다. AWS CloudHSM에서 Ed25519는 non-FIPS 클러스터가 필요합니다. Thales Luna에서는 사용 중인 wrapping 메커니즘 때문에 엄격한 FIPS 모드 밖의 파티션이 필요합니다.
- **Root key 교체**는 서명을 계속하면서 운영자가 root wrapping key를 바꾸게 해 줍니다. 운영자 절차이며 절대 자동이 아니고, 2026년 4분기 예정입니다.
- **Thales Luna Cloud HSM**과 위 제품군의 다른 호스팅 변형은 같은 통합을 쓰며 개별 계약마다 검증합니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 06 / 14 -->

<!-- Page 07 -->

06 · MODEL A

## online 서명용 Connected HSM

| 방식 | 하드웨어 | 서명 시간 | 상태 |
|---|---|---|---|
| Online | Securosys, Thales, IBM, AWS | 몇 초 | AVAILABLE |

Connected HSM은 HSM 제품의 기반이며 다른 모델이 확장하는 모델입니다. 운영자의 HSM이 root key를 보유합니다. 그 옆의 DFNS driver가 DFNS에서 작업을 받아 HSM에 생성 또는 서명을 요청하고, 공개 키와 서명을 돌려줍니다. 지갑·정책·트랜잭션 처리는 MPC 제품과 같아서, 애플리케이션과 승인자는 같은 API와 대시보드를 봅니다.

### 송금이 서명되는 과정

1. **요청.** 사용자 또는 서비스 계정이 DFNS API나 대시보드로 송금을 시작하며, 자기 자격 증명으로 요청에 서명합니다.
2. **정책.** DFNS policy engine이 요청을 평가하고 필요한 승인을 모읍니다.
3. **구성.** DFNS가 트랜잭션과 서명할 정확한 바이트를 만듭니다.
4. **선택적 확인.** driver는 HSM을 건드리기 전에 운영자의 Validation Gate를 호출하고 Signing Integrity 증명을 검증할 수 있습니다.
5. **서명.** HSM이 내부에서 sealed key를 unwrap해 서명합니다. driver는 바깥 방향 링크로 서명을 DFNS에 돌려줍니다.
6. **브로드캐스트.** DFNS가 서명된 트랜잭션을 조립해 브로드캐스트하고 컨펌을 추적합니다.

### 배치 형태

| 형태 | 설명 | 맞는 대상 |
|---|---|---|
| on-premise HSM 옆의 driver | driver는 운영자 데이터센터 안, 어플라이언스 옆의 Linux·Windows 서버나 컨테이너 호스트에서 동작합니다. driver의 신원 인증서는 DFNS와 함께하는 인증서 서명 ceremony로 발급됩니다. | Securosys Primus, Thales Luna, IBM LinuxONE |
| 클러스터 안의 driver, cloud HSM | driver는 운영자의 Kubernetes 클러스터에서 동작하고 벤더 클라이언트 라이브러리로 cloud HSM에 닿습니다. | Securosys CloudsHSM, AWS CloudHSM |
| Full on-premise | 운영자가 DFNS on-premise kit으로 control plane도 운영합니다. | 모든 구성 요소를 직접 호스팅하는 조직 |

### 가용성과 복구

같은 root key를 공유한다면 여러 driver와 HSM을 active-active로 운영할 수 있습니다. proxy는 비정상 driver를 피해 경로를 잡고, 필요하면 다른 HSM에서 키를 다시 시도합니다. 복구는 운영자가 보유한 두 가지에 의존합니다: 벤더 자체 도구로 만든 root key의 HSM 백업, 그리고 sealed key 데이터베이스. 둘이 있으면 호환되는 어느 HSM이든 서명을 재개할 수 있습니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 07 / 14 -->

<!-- Page 08 -->

07 · MODEL B

## 빠른 air-gapped 서명을 위한 IBM Offline Signing Orchestrator

| 방식 | 하드웨어 | 서명 시간 | 상태 |
|---|---|---|---|
| Offline, orchestrated | IBM LinuxONE, Crypto Express | 몇 분 | AVAILABLE |

IBM의 Offline Signing Orchestrator(OSO)는 air-gapped 서명을 자동화된 처리 속도로 끌어올립니다. IBM LinuxONE에서 동작하며, 서명 하드웨어는 네트워크가 없는 논리 파티션에 있습니다. 파티션끼리는 HyperSockets로만 데이터를 주고받습니다: 장비 안의 암호화된 메모리 내 링크이며, 각 링크는 한 방향으로만 트래픽을 나릅니다. 케이블·이동식 매체·사람 누구도 air gap 너머로 요청을 나르지 않습니다.

DFNS는 HSM driver의 두 역할로 OSO와 통합합니다: 연결된 파티션의 **forwarder**와, Crypto Express 카드를 가진 격리 파티션의 **executor**.

<!-- 그림 4: 왼쪽에서 오른쪽 순서로 옮김 -->
- DFNS (HOSTED)
  - HSM proxy — 비동기 작업
- outbound (DFNS forwarder → HSM proxy)
- OPERATOR · IBM LINUXONE (ONE MACHINE)
  - PARTITION 1 — 연결됨
    - DFNS forwarder — 작업 중계
  - PARTITION 2 — 네트워크 없음
    - IBM OSO — 정책, validators
  - PARTITION 3 — 네트워크 없음
    - DFNS executor
    - Crypto Express
  - 파티션은 HyperSockets로만 연결: 암호화된 메모리 내 채널, 각각 한 방향

그림 4. IBM OSO와 함께하는 DFNS. forwarder만 연결되어 있습니다. OSO와 executor는 네트워크 없는 파티션에서 동작합니다.

### 특성

- **air gap을 유지한 속도.** OSO는 OSO validators가 승인한 자체 정책에 따라, 수동 전달 없이 요청을 격리 파티션으로 내보냅니다. 서명은 몇 분 안에 돌아오며, 매체 기반 콜드 보관은 몇 시간이 걸립니다.
- **잠긴 파티션.** 각 구성 요소는 Secure Execution enclave인 IBM Hyper Protect Virtual Server에서 동작합니다. 암호화된 배치 계약(deployment contract)이 관리자와 IBM 자신도 설정을 읽거나 바꾸지 못하게 막습니다. 격리 파티션과 그 HSM은 서명 시간대 사이에 전원을 끌 수 있습니다.
- **격리 쪽의 무결성.** executor가 서명 전에 Signing Integrity 증명을 검증하므로, 전달 중 바뀐 요청은 air gap 뒤에서 거부됩니다.
- **키 보관 위치.** 키는 FIPS 140-2 Level 4 인증 HSM인 Crypto Express 카드의 master key로 봉인됩니다. OSO 경로의 HD 지갑은 2027년 예정입니다.

OSO는 IBM LinuxONE 인프라를 운영하거나 계획하는 운영자에게 맞습니다. 장비 한 대가 offline 파티션 옆에 online 계층(Crypto Express 위의 model A)을 함께 둘 수 있습니다. IBM은 DFNS 파트너이며 통합은 공동으로 제공됩니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 08 / 14 -->

<!-- Page 09 -->

08 · MODEL C

## MacBook과 YubiHSM 2 위의 DFNS Offline Signer

| 방식 | 하드웨어 | 서명 시간 | 상태 |
|---|---|---|---|
| Offline, air-gapped 스테이션 | Apple MacBook, YubiHSM 2, YubiKeys | batch당 몇 시간 | AVAILABLE |

Offline Signer는 네트워크에 절대 연결하지 않는 전용 Apple Silicon MacBook용 DFNS 애플리케이션입니다. 노트북에 꽂은 Yubico YubiHSM 2가 가진 키로 서명하며, 키는 노트북 Secure Enclave로 한 번 더 보호됩니다. 데이터센터 HSM 없이, 금고에 들어가는 하드웨어로 운영자에게 콜드 계층을 줍니다.

<!-- 그림 5: 왼쪽에서 오른쪽 순서로 옮김 -->
- DFNS (HOSTED)
  - Policy engine — 승인 수집됨
  - Request batch — 승인됨, DFNS 서명됨
- OPERATOR · ONLINE
  - Workstation — 내려받기, 올리기
  - 서명을 돌려보낸 뒤 브로드캐스트 (Workstation → DFNS)
- SD card (Workstation ↔ MacBook)
- OPERATOR · AIR GAP (NO NETWORK)
  - MacBook — Secure Enclave, Touch ID
  - YubiHSM 2 — 키
  - YubiKey — 운영자 터치

그림 5. Offline Signer 흐름. 요청과 서명은 SD 카드로 air gap을 건넙니다.

### 통제

- **전달 전에 승인.** DFNS policy engine이 승인하고 DFNS가 전송용으로 서명한 batch만 받습니다. 스테이션은 서명 전에 그 서명과 batch 무결성을 확인합니다.
- **사람이 있어야 함.** 각 batch는 스테이션에서 Touch ID와 운영자 YubiKey 터치로 승인됩니다.
- **통제되는 fleet.** 스테이션이나 관리자 추가 같은 fleet 변경에는 관리자 YubiKey 정족수(최소 2개)가 필요하며, 해시 체인 거버넌스 로그에 기록됩니다.
- **증명된 키.** secp256k1 키는 YubiHSM의 하드웨어 증명(attestation)을 가집니다. Ed25519 키는 같은 하드웨어에서 생성되지만 장치 펌웨어가 증명하지 않습니다.

### 일반적인 fleet

운영 fleet은 서로 다른 사이트에 걸쳐 복제된 스테이션을 최소 4대 쓰며, 각각 MacBook, YubiHSM 2 FIPS, 운영자 YubiKey를 갖추고, fleet용 관리자 YubiKey 4개를 더합니다. 스테이션은 체인에 무관합니다: DFNS가 준비한 정확한 바이트에 secp256k1 ECDSA 또는 Ed25519로 서명하며, EVM 네트워크와, 전달되는 동안 트랜잭션을 유효하게 유지하는 durable nonce를 쓰는 Solana에서 시험되었습니다.

Offline Signer는 early-access 프로그램으로 제공됩니다. 빌드는 운영자 자신의 하드웨어에 등록됩니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 09 / 14 -->

<!-- Page 10 -->

09 · MODEL D

## 하드웨어로 강제하는 정족수를 위한 Securosys Smart Key Attributes

| 방식 | 하드웨어 | 서명 시간 | 상태 |
|---|---|---|---|
| Online HSM, offline 승인자 | Securosys Primus, Transaction Security Broker | 몇 분에서 몇 시간 | DESIGNED |

model A부터 C까지는 승인 정족수를 DFNS policy engine이 강제합니다. Securosys Smart Key Attributes(SKA)는 HSM 자체 안에 독립된 두 번째 정족수를 더합니다: 각 키가 정책을 지니며, 그 요청에 대해 충분한 승인자가 승인에 서명하기 전까지 HSM은 키 사용을 거부합니다. 정책은 주변 소프트웨어가 아니라 HSM 펌웨어가 강제합니다.

<!-- 그림 6: 왼쪽에서 오른쪽 순서로 옮김 -->
- APPROVERS (OFFLINE KEYS)
  - Operator groups — 예: 5명 중 2명과 4명 중 2명
  - DFNS approval — 정책 결과
  - Break-glass group — 운영자가 보유 (점선)
- OPERATOR · HSM ZONE (OPERATOR-RUN)
  - Security Broker — TSB, 승인 중계
  - approvals (Security Broker → Securosys Primus)
  - HSM driver — 서명 요청
  - PKCS#11 (HSM driver → Securosys Primus)
  - Securosys Primus — 키 정책: 정족수, 시간 잠금

그림 6. SKA 승인 흐름. Transaction Security Broker가 승인을 중계합니다. HSM이 승인 하나하나를 모두 검증합니다.

### 정책이 동작하는 방식

- 각 키에는 사용·차단·차단 해제·정책 변경 규칙이 있습니다. 규칙은 그 안의 모든 승인자 그룹이 정족수에 이르면 충족됩니다. 예: 자금 담당 5명 중 2명과 리스크 담당 4명 중 2명.
- 승인자는 YubiKey 또는 Securosys Authorization App에 자기 키 쌍을 보유하고, HSM이 서명한 타임스탬프를 담은 승인 토큰에 서명합니다. 이로써 HSM이 강제하는 시간 잠금과 만료 구간이 가능합니다.
- DFNS 설계에서 DFNS는 승인자 그룹 하나입니다: 키에는 DFNS 정책 결과와 운영자 정족수가 둘 다 필요하며, 운영자가 보유한 break-glass 그룹이 있습니다.

### 두 가지 변형

| 변형 | 설명 | 장단점 |
|---|---|---|
| Air-gapped approval | HSM, broker, driver는 운영자 HSM 영역에서 online으로 유지됩니다. 승인자와 그 키만 offline입니다. | 시간 잠금 가능. 정족수 뒤 몇 분 안에 서명. |
| True air gap | HSM, broker, 승인자 모두 격리된 방에 있습니다. 요청은 이동식 매체로 건넙니다. | 가장 높은 격리. 시간 잠금 없고 운영이 더 느림. |

DFNS는 Securosys 플랫폼에서 하드웨어 키 승인자를 포함해 SKA 승인을 시험했습니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 10 / 14 -->

<!-- Page 11 -->

10 · MODEL E

## 운영에 들어가는 Thales Luna offline signer

| 방식 | 하드웨어 | 서명 시간 | 상태 |
|---|---|---|---|
| Offline, air-gapped 서버 | Thales Luna USB HSM, Linux 서버 | batch당 몇 시간 | PRODUCTION ROLL-OUT |

Model E는 Thales로 표준화한 운영자를 위해 Offline Signer 방식을 Thales 하드웨어로 넓힙니다. Thales는 macOS용 Luna 클라이언트를 제공하지 않으므로 스테이션은 노트북이 아니라 Linux 서버입니다. 이 설계는 signer를 confidential virtual machine(AMD SEV-SNP) 안에서 실행하며, HSM의 운영자 자격 증명을 그 장비에 봉인해 복사한 디스크나 변조된 호스트로는 HSM을 열 수 없게 합니다.

### DFNS 랩에서 검증한 것

- PKCS#11을 통한 Thales Luna USB HSM에서의 secp256k1 키 생성과 서명.
- confidential VM 안에 봉인한 HSM 자격 증명, 재부팅 뒤 복구.
- Thales 장치 인증서와 키별 증명(attestation) 체인.
- confidential VM 사이의 봉인된 재료 이전.

제품화, Ed25519 지원, 운영자 ceremony는 Offline Signer를 바탕으로 만듭니다. 시기는 개별 계약마다 운영자와 합의합니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 11 / 14 -->

<!-- Page 12 -->

11 · 통제

## 각 서명을 둘러싼 통제

하드웨어는 키를 보호합니다. 아래 통제는 키를 언제 써도 되는지를 정합니다. 통제는 겹겹이 쌓입니다: 켜진 모든 계층이 동의할 때만 서명이 이뤄집니다.

1. **DFNS policy engine**
   금액·목적지·자산·시간·시작자에 대한 규칙과 사용자 그룹별 승인 정족수. 모든 사용자·서비스 계정 요청은 작성자가 암호학적으로 서명하며, 승인자에게 하드웨어 보안 키 인증을 요구할 수 있습니다.
2. **Validation Gate**
   운영자가 운영하는 HTTP 엔드포인트. driver가 서명 전에 트랜잭션 세부 내용을 보냅니다. 명시적 승인이 아닌 응답은 모두 서명을 멈춥니다. 운영자가 DFNS와 독립적으로 자체 컴플라이언스·한도·스크리닝을 적용할 수 있게 해 줍니다.
3. **Signing Integrity와 Governance Engine**
   운영자가 운영하는 엔진으로, 사용자·자격 증명·권한의 자체 기록을 유지하고 승인된 요청마다 증명을 발급합니다. 강제를 켜면 driver는 유효한 증명 없는 요청을 모두 거부하므로, 침해된 control plane 혼자서는 서명을 얻을 수 없습니다.
4. **하드웨어 강제 정족수**
   Securosys SKA 정책은 HSM 자체가 승인자 서명과 시간 잠금을 요구하게 합니다(model D).

| 통제 | A · CONNECTED | B · OSO | C · OFFLINE | D · SKA | E · THALES |
|---|---|---|---|---|---|
| DFNS policy engine | Yes | Yes | Yes | Yes | Yes |
| Validation Gate | Yes | 개별 계약으로 | No | 설계상 | No |
| Signing Integrity 강제 | Yes | Yes | 2027 | 설계상 | DESIGNED |
| 하드웨어 강제 정족수 | No | OSO 정책 | 운영자 입회 | 설계상 | 운영자 입회 |
| DFNS 없는 break-glass 서명 | Yes | 개별 계약으로 | 개별 계약으로 | 개별 계약으로 | 개별 계약으로 |

HSM CLI를 쓰는 break-glass 서명은 설계상 DFNS 쪽 통제를 모두 우회합니다. DFNS를 더는 쓸 수 없는 상황을 위한 것이며, 운영자 자체 보관 절차 아래 보유합니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 12 / 14 -->

<!-- Page 13 -->

12 · 모델 고르기

## 요구 사항에 모델 맞추기

대부분의 기관은 두 모델을 조합합니다: 일상 흐름용 online 계층과 준비금용 offline 또는 hardware-quorum 계층. 아래 비교는 장단점을 요약하고 흔한 요구 사항을 어느 모델이 충족하는지 보여 줍니다. 대화형 버전에서는 요구 사항을 체크하면 충족하는 모델이 강조됩니다.

| | A · CONNECTED | B · OSO | C · OFFLINE | D · SKA | E · THALES |
|---|---|---|---|---|---|
| 격리 | HSM 영역, 바깥 방향만 | 네트워크 없는 파티션 | air-gapped 스테이션 | offline 승인자, 선택적 완전 air gap | air-gapped 서버 |
| 서명 지연 | 몇 초 | 몇 분 | batch당 몇 시간 | 몇 분에서 몇 시간 | batch당 몇 시간 |
| 처리량 | 높음, driver 수에 따라 확장 | 높음, 자동화 | 낮음, 스테이션당 | 중간 | 낮음, 스테이션당 |
| 서명 방식 | secp256k1, Ed25519 | secp256k1, Ed25519 | secp256k1, Ed25519 | secp256k1, Ed25519 | secp256k1 |
| 운영자 부담 | HSM 운영 | LinuxONE와 OSO 운영 | 스테이션의 물리적 보관 | HSM, broker, 승인자 운영 | 서버의 물리적 보관 |
| 하드웨어 | 기존 또는 신규 HSM | IBM LinuxONE | MacBook, YubiHSM 2 | Securosys Primus | Thales Luna USB, 서버 |
| 상태 | AVAILABLE | AVAILABLE | AVAILABLE | DESIGNED | PRODUCTION ROLL-OUT |
| **요구 사항 충족** | | | | | |
| air-gapped 서명 하드웨어 | No | Yes | Yes | 변형에 따라 | Yes |
| HSM이 강제하는 정족수 | No | No | No | Yes | No |
| 몇 초 안의 서명 | Yes | No | No | No | No |
| 몇 분 안의 서명 | Yes | Yes | No | Yes | No |
| 데이터센터 HSM 불필요 | No | No | Yes | No | Yes |

### 흔한 조합

- **한 벤더로 핫·콜드:** 운영에는 connected Securosys Primus, 준비금에는 SKA로 통제하는 키.
- **데이터센터 HSM과 휴대형 콜드 계층:** connected Thales Luna 또는 AWS CloudHSM, 준비금에는 Offline Signer 스테이션.
- **IBM 환경:** online 서명은 model A로 Crypto Express, 콜드 계층은 OSO.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 13 / 14 -->

<!-- Page 14 -->

13 · 참고

## 용어와 다음 단계

| | |
|---|---|
| Air gap | 서명 하드웨어를 모든 네트워크에서 물리적으로 분리함. 데이터는 통제된 매체나 ceremony로만 건넌다. |
| Control plane | DFNS 플랫폼: API, 인증, 지갑, 정책, 승인, 트랜잭션 구성과 브로드캐스트. 개인 키를 보유하지 않는다. |
| Driver | 운영자 HSM 옆에서 동작하며 DFNS로 바깥 방향 연결을 하는 DFNS 구성 요소. |
| HD wallet | 계층적 결정론 지갑: master key 하나에서 많은 키를 파생(BIP-32, SLIP-10). |
| HSM | 하드웨어 보안 모듈: 키를 드러내지 않고 생성·사용하는 인증된 하드웨어. |
| OSO | IBM Offline Signing Orchestrator. IBM LinuxONE 장비의 격리 파티션 사이에서 한 방향 메모리 내 링크로 서명 요청을 옮긴다. |
| PKCS#11 | 소프트웨어가 HSM을 쓰는 표준 프로그래밍 인터페이스. |
| Root key | HSM 밖에 저장되는 지갑 키를 암호화(wrap)하는, HSM 안의 내보낼 수 없는 키. |
| Sealed key | root key로 암호화해 HSM 밖에 저장한 지갑 키. HSM 안에서만 쓸 수 있다. |
| Signing Integrity | 운영자가 운영하는 엔진이 발급하는, 서명 요청이 승인되었고 바뀌지 않았다는 암호학적 증명. |
| SKA | Securosys Smart Key Attributes: 키에 붙어 HSM이 강제하는 승인 정책. |
| TSB | Securosys Transaction Security Broker. SKA 키의 승인을 모아 HSM으로 중계한다. |
| Validation Gate | HSM을 쓰기 전에 각 서명을 승인 또는 거부하는, 운영자가 운영하는 엔드포인트. |

### 다음 단계

1. **요구 사항 회의.** 운영자의 계층(운영, 준비금), 승인 구조, 체인, 기존 HSM 환경을 위 모델에 대응시킵니다.
2. **목표 구조.** DFNS가 선택한 모델의 배치 설계를 제공하며, 네트워크 영역·고가용성·복구 절차를 다룹니다.
3. **개념 검증(PoC).** DFNS 플랫폼의 시험 조직이 운영자의 하드웨어 또는 DFNS 랩의 동등한 하드웨어로 서명합니다.
4. **제공.** 인증서 ceremony, 키 생성 ceremony, 운영 절차서(runbook), 운영자 교육.

상태는 2026년 11월 3일 기준 DFNS 제품을 반영합니다. Q4 2026, 2027 같은 목표 시기는 계획상 표시입니다. 이것들과 랩 검증 또는 설계로 표시된 항목은 계약으로 합의하지 않는 한 약속이 아닙니다.

<!-- 꼬리말: DFNS · 2026년 11월 3일 · Page 14 / 14 -->
