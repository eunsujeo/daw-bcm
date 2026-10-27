<!-- 한글 번역본: DFNS-Response-OnPrem-Build-Plan-v1.0.md(영문 원문 변환본)을 옮긴 것이다. 정본은 영문 변환본이며, 뜻이 다르게 읽히면 영문을 따른다.
     원문에 없는 설명·요약·해석은 넣지 않았다. 고객사명은 [고객사]로 적었다(영문 변환본의 [Customer]).
     제품명·API 경로·버전·약어(HSM, MPC, HD, IRSA, KMS 등)는 원문 표기를 그대로 두었다. 쪽 경계와 머리말·꼬리말은 영문 변환본과 같게 주석으로 표시했다. 번역 2026-09-29. -->

<!-- Page 01 -->

ONCHAIN CORE BANKING

벤더 회신 · V1.0 · 2026년 9월

# [고객사]의 온프렘 빌드 계획에 대한 DFNS 회신

BULK WALLETS · NITRO SIGNER · AWS SUBSTRATE · HSM KEYS · DISASTER RECOVERY · AIR-GAPPED COLD TIER

VALIDATION GATE · SECURITY AUDITS · REFERENCES · SUPPORT & SLAS · RELEASE CADENCE · CODE ESCROW

dfns.co — [고객사] Digital Asset Business Team 앞 · 기밀, NDA에 따라 공유

<!-- Page 02 — DFNS 회신 · [고객사] 온프렘 빌드 계획 · 소개 · 제품과 배포 -->

이 문서는 [고객사]가 공유한 빌드 계획에 대한 DFNS의 답변이다. 덱에서 제기한 미해결 질문에 답하고, 덱이 요청한 대로 계획 가운데 온프렘 제품과 맞지 않는 부분을 짚는다. 날짜와 수치는 [고객사]의 계획을 따랐으며 함께 조정할 수 있다.

## 01 제품과 배포

### 1.1 Bulk Create Wallets는 어느 온프렘 release에 포함되는가; bulk 배치가 HSM keystore를 대상으로 할 수 있는가, 아니면 HD 파생은 MPC 전용인가

Bulk Create Wallets는 표준 플랫폼 API이며 온프렘 제품에 포함되어 있다. application-tier 번들 2.0.10 이상이면 모두 들어 있으므로 [고객사]의 목표인 2.0.15는 문제없다. 다만 [고객사]의 수탁 모델에는 필요하지 않다. DFNS는 Bulk Create Wallets 엔드포인트를 제공하지만, 권장 방식은 wallet API로 MPC 또는 HSM keystore에 개별 키를 직접 만드는 것이고 bulk 엔드포인트는 선택 사항으로 둔다. HD 파생은 MPC 전용이 아니다. Thales HSM은 지금 HD 지갑을 지원하며, Securosys도 뒤따를 예정이다.

- 권장 모델, 개별 키. 개별 키는 wallet API로 직접 만든다. MPC와 HSM keystore 모두에서 동작한다. 이것이 수탁에 대한 DFNS의 권장 모델이며, Luna 위의 개별 키로 이루어진 [고객사]의 cold tier가 이미 쓰는 방식이다. 이 모델에는 bulk 엔드포인트가 필요 없다.
- bulk 엔드포인트, 선택 사항, 파생 키용. POST /wallets/bulk-create는 job handle과 함께 202를 돌려준다. 그다음 worker가 job을 청크 단위로 처리하고 progress 엔드포인트로 진행 상황을 보여 준다. HD 파생 키를 대량으로, master key당 최대 1,000,000개까지 EVM, Tron, Solana에서 만든다. [고객사]는 독립 키가 아니라 파생 키를 대량으로 만들 때만 이것을 쓰게 된다.
- HSM 경로의 HD. HD 파생은 MPC에 한정되지 않는다. Thales HSM은 지금 HD 지갑을 지원하고 Securosys 지원도 예정되어 있으므로, 파생 키도 HSM tier에 둘 수 있다. cold tier에는 DFNS가 여전히 개별 키를 권장한다.

### 1.2 Nitro Enclave signer(v2.22.0)는 지금 full on-premise kit에서 쓸 수 있는가, 그리고 L1 sizing에서 무엇이 바뀌는가

그렇다. Nitro Enclave MPC signer는 온프렘 제품에 있으며, signer v2.22.0은 Nitro Enclave를 지원한다. MPC 3-of-5 클러스터는 signer 노드 5개를 돌리며, Nitro를 쓰면 각 노드가 Nitro enclave 안에서 동작한다. 이것은 서명 계층(L4)의 선택이지만 아래와 같이 AWS(L1) 구성에도 영향을 준다. L3 애플리케이션 계층이나 L1 애플리케이션 노드 그룹은 바꾸지 않는다.

- sizing 변화, 서명 계층. Nitro는 애플리케이션 노드 그룹을 바꾸지 않는다. 서명 쪽에서는 enclave가 요구하므로 signer 노드 5개에 Nitro를 지원하는 EC2가 필요하다. 각 enclave는 호스트 인스턴스의 vCPU와 메모리 일부를 예약하므로, 인스턴스는 그만큼 여유를 두고 sizing한다. 서명 계층은 3-of-5 그룹에 맞춘 고정 크기이며 autoscale하지 않는다. Nitro signer 빌드는 기본이 arm64이며 호스트 아키텍처와 맞아야 한다.
- 그 밖의 AWS(L1) 자원. Nitro는 signer core key를 봉인하기 위해 PCR8 attestation으로 통제되는 AWS KMS 키와 Secrets Manager 항목도 쓴다. 이 봉인 때문에 Nitro에는 AWS-Native 비밀 백엔드가 필요하며, 이는 day-0 선택이다. [고객사]는 이미 AWS-Native를 계획하고 있으므로 선택이 서로 맞는다.
- Signer HA. 3-of-5 임계값이 주된 가용성 계층이며, Nitro는 이를 바꾸지 않는다. 5개 노드 중 아무 3개로 서명을 만들 수 있으므로, 일부 노드가 내려가도 클러스터는 계속 동작한다. 또한 5개 노드 각각이 인스턴스를 둘 이상 돌릴 수 있으므로 노드마다 이중화할 수 있다.

<!-- DFNS · 기밀, NDA에 따라 공유 · Page 02 / 06 -->

<!-- Page 03 — DFNS 회신 · [고객사] 온프렘 빌드 계획 · 제품과 배포 -->

### 1.3 AWS-Native의 IAM, KMS, Secrets Manager 자원은 어느 Terraform root가 만드는가

native 비밀 백엔드를 선택하면 L1 substrate root(10-substrate)가 그 AWS-Native 모듈로 만든다.

- 무엇을 만드는가. 서비스별 IAM 역할(IRSA), application-crypto KMS 키, 비어 있는 Secrets Manager 항목을 만든다. 이것들이 L1에 있으므로 그 위 계층을 다시 설치해도 키와 ARN이 그대로 남는다. L1은 L3에 ARN과 alias만 넘기고 자격 증명은 절대 넘기지 않으며, 그다음 L3가 항목을 채운다.
- 비밀과 인증서. AWS-Native 프로필에서는 서비스가 IRSA를 통해 Secrets Manager를 직접 읽는다. edge TLS는 Route 53과 ACM을 쓴다. mesh 인증서는 Istio가 처리한다.

### 1.4 HSM 경로: Thales Luna의 키 사전 생성 처리량, keystore 백업과 복구, v0.1.x driver의 운영 성숙도

사전 생성은 [고객사]가 이해한 대로 top-up 방식으로 동작한다. 처리량은 partition 단위로 측정한다. 복구 절차(restore ceremony)는 인도 항목이다. 계획에 인용된 v0.1.x 버전은 옛 세대다.

- 사전 생성. driver는 scheme별 목표 키 개수로 시작한다. 부족한 키만 만든다(top-up). 감싼(wrapped) 키 blob을 배치로 저장한 뒤 읽기 전용으로 제공한다. key ID는 고정되며, 키가 바닥나면 명확한 오류를 돌려준다. 사전 생성된 키는 개별 키이며, cold tier에 필요한 것이 바로 이것이다.
- 처리량. Thales Luna의 키 생성 속도는 partition과 하드웨어에 따라 다르므로, DFNS는 일반적인 수치를 주는 대신 인도 과정에서 [고객사]의 partition으로 직접 측정한다.
- 백업과 복구. 복구하려면 HSM root wrap key와 keystore 데이터베이스가 둘 다 필요하다. 어느 하나만으로는 충분하지 않다. HSM 자체 partition 백업이 키 자료를 보호하고, 표준 데이터베이스 백업이 keystore 데이터베이스를 보호한다. DFNS는 복구 절차(restore ceremony)를 인도 항목으로 제공한다.
- 운영 성숙도. 현재 driver 계열은 Thales Luna V1/SKS 지원, Luna의 on-token HD, persistent mode, HSM 경로의 validation gate, arm64 proxy, 여러 구성에 걸친 fault-injection 테스트를 더했다. partition 정책과 partition 유형(V0 또는 V1/SKS)은 day-0 HSM 설계 선택이며, DFNS와 함께 한 번 정한다.
- driver 두 개와 아키텍처. production에서는 driver 두 개가 HSM 쌍에 걸쳐 HSM root wrap key를 공유하고 pull 모델로 부하를 나눈다. driver는 amd64에서, 애플리케이션 계층은 arm64에서 동작한다. 이는 [고객사]의 계획과 맞는다.

<!-- DFNS · 기밀, NDA에 따라 공유 · Page 03 / 06 -->

<!-- Page 04 — DFNS 회신 · [고객사] 온프렘 빌드 계획 · 제품과 배포 · cold tier, 보증과 지원 -->

### 1.5 단일 리전 국가(서울만)에 권장하는 DR 형태; multi-region 현황

서울 같은 단일 AWS 리전에는 DFNS가 리전 안 multi-AZ 고가용성과 백업·복구를 기본으로 권장한다. DR은 선택지가 가장 많은 영역이며, DFNS는 국내 두 번째 위치(아래)를 포함해 알맞은 수준을 [고객사]와 함께 검토한다. 배포가 [고객사]의 자체 계정에서 돌기 때문에 최종 DR 구성은 [고객사]가 정한다.

- 리전 안 복원력. 3-AZ VPC, 3-broker Kafka 클러스터, multi-AZ 데이터베이스, 고정된 3-zone pod 분산. signer나 HSM 엔드포인트가 하나 내려가도 서명은 계속 동작한다.
- 백업. [고객사]는 세 가지를 백업해야 한다. 배포 구성; 플랫폼 데이터베이스와 그 키; signer 데이터베이스와 그 wrapping key. signer 복구에는 wrapping key와 데이터베이스가 함께 필요하며, 어느 하나만으로는 안 된다.
- 국내 두 번째 위치, cross-cloud. 국내 두 번째 위치로는 AWS 서울(4 AZ)을 부산의 단일 zone Azure 배포와 짝지을 수 있다. DFNS는 지금 플랫폼의 일부를 Azure에서 지원하며, Azure에서의 전체 배포 지원을 목표로 한다. 부산은 단일 zone이므로 DR 수준은 부산에 데이터를 백업하는 것부터 그곳에서 서비스를 돌려 전체 DR failover를 하는 것까지 선택 사항이다. DFNS와 [고객사]는 Phase-0 아키텍처 워크숍에서 DR runbook, RTO/RPO 목표와 함께 이 규모를 정한다.

## 02 cold tier, 보증과 지원

### 2.1 HSM 경로의 오프라인(air-gapped) cold tier 범위와 인도물, 그리고 정책 통제가 여기에 어떻게 적용되는가

HSM 경로의 오프라인(air-gapped) cold tier는 engagement마다 범위를 정하며, 이는 [고객사]가 요청한 Phase-0 scoping이다. DFNS는 전체 요구 사항을 파악하기 위해 [고객사]가 편한 시간에 Airgap 팀과의 별도 세션을 제안한다. DFNS는 여러 모델을 지원할 수 있으며, [고객사]가 선호하는 벤더인 Thales로, 또는 [고객사]가 관심이 있다면 Securosys나 Yubico 같은 다른 벤더로도 가능하다.

- offline-signer 모델. DFNS가 지원하는 모델 하나는 offline signer다. HSM에 연결된 air-gapped 컴퓨터나 워크스테이션에서 가벼운 애플리케이션이 돈다. 운영팀은 API에서 대기 중인 서명 요청을 SD 카드로 내보내, 카드를 오프라인 컴퓨터로 가져가 거기서 요청에 서명한다. 그다음 서명된 payload를 다시 가져와 API에 올리고, API는 이를 확인한 뒤 거래를 브로드캐스트한다. 오프라인 컴퓨터는 네트워크에 절대 연결되지 않는다. 이 모델의 인도물에는 offline signer 앱이 있으며, 이 앱은 Mac과 Linux에서 돌고 whitelisting, 직무 분리, 정책 기반 다중 운영자 서명 같은 추가 보안 기능을 제공한다. 필요하면 DFNS가 offline signer에 대한 추가 문서를 제공할 수 있다.
- 설계 적합성. [고객사]의 설계는 HD를 쓰는 MPC 위의 hot tier와 Luna 위의 개별 키로 이루어진 cold tier를 쓴다. 이는 DFNS가 제공하는 것과 맞는다. cold tier 키는 개별로 감싼(wrapped) keypair다. 백업은 데이터베이스 복사본과 Luna partition 백업이다. 같은 root wrap key를 가진 driver라면 어느 것이든 이 키를 제공할 수 있다. 네트워크에서 분리된 Luna를 대상으로 한 오프라인 서명을 지원한다.
- 지켜야 할 설계 포인트. cold tier에는 개별 키가 권장 모델이며, [고객사]의 설계는 이미 이를 쓴다. 키 자료를 저장소 사이에서 옮기는 것, 예를 들어 MPC hot tier에서 Luna cold tier로의 sweep은 제자리 이동이 아니라 별도의 export와 import 단계다. [고객사]는 hot에서 cold로의 sweep 설계에서 이를 계획해야 한다.
- 정책 적용 범위. cold tier 거래도 policy engine과 더 넓은 Governance Engine 보안 체계의 적용을 받는다. policy engine은 API 계층에서 돌기 때문에, 각 거래는 오프라인 서명을 위해 내보내지기 전에 거기서 생성되고 승인된다. 따라서 hot tier 거래와 같은 정책 통제가 cold tier 거래에도 적용된다.

<!-- DFNS · 기밀, NDA에 따라 공유 · Page 04 / 06 -->

<!-- Page 05 — DFNS 회신 · [고객사] 온프렘 빌드 계획 · cold tier, 보증과 지원 -->

### 2.2 온프렘의 validation gate: 지원 구성과 policy engine 승인과의 공존 방식

validation gate는 현재 release에서 표준 signer 설정으로 온프렘에서 완전히 지원된다. policy engine과 나란히 두 번째 독립 통제로 동작한다.

- 구성. gate는 설정으로 켠다. gate URL, 선택적인 HMAC secret, TLS 또는 mTLS 옵션이다. signers Helm chart와 인스턴스별 Terraform에 노출되어 있다. Nitro 경로에서는 gate URL이 enclave의 fail-closed egress allowlist에 들어 있다.
- 동작 의미. HTTP 200은 요청을 허용한다. 그 밖의 응답은 요청을 막으며, 연결 실패도 막는다. gate는 fail-closed이므로 200이 없으면 서명도 없다. 서명 전에 실행되며, MPC 경로에서는 키 export 전에도 실행된다. gate로 보내는 요청에는 거래 hash, key ID, 작업 종류, 공개 키, HD 경로와 자식 공개 키, 호출자 context가 들어 있다. gate는 현재 driver 계열부터 쓸 수 있으며 HSM 경로의 서명을 다룬다.
- policy engine과의 공존. validation gate는 signer에 있다. 플랫폼 policy engine과 User Action Signing은 그 앞, 상류에서 실행되며 둘 다 통과해야 한다. 플랫폼이 승인해도 [고객사]의 gate가 여전히 막을 수 있다. MPC hot tier에서 validation gate는 서명 영역(signing plane)에 대한 [고객사] 자신의 통제다. 종단 간 동작은 현재 플랫폼 release에 연결되어 있다.

### 2.3 MPC 프로토콜에 대한 외부 감사 보고서; 정책·한도 tamper-evidence의 로드맵 일정

DFNS는 제3자 감사 보고서와 침투 테스트 보고서를 due diligence portal에서 [고객사]와 공유한다. 또한 Governance Engine으로 플랫폼 안의 tamper-evidence를 제공한다.

- 감사 문서. MPC 프로토콜에 대한 것을 포함한 DFNS의 독립 보안 감사 보고서와 침투 테스트 보고서는 NDA에 따라 DFNS due diligence portal에서 [고객사]가 볼 수 있다.
- 현재의 tamper-evidence. Governance Engine은 [고객사]가 직접 운영하는 독립 변조 검사기다. 통제 대상 기록에 대해 조직별 Merkle tree를 유지하고, root에 서명하며, 서명 시점에 inclusion proof를 확인한다. 플랫폼의 나머지와 분리되어 스스로 무결성을 검증하므로, [고객사]는 중요 작업에서 플랫폼 자체 구성 요소를 신뢰하지 않아도 된다. 지금은 사용자와 credential을 다룬다.
- 로드맵. 한도와 quorum을 포함한 정책의 tamper-evidence는 Governance Engine이 제공하며, 2026년 말을 목표로 한다. 이는 사용자와 credential에 대해 이미 제공하는 범위를 넓히는 것이다.

### 2.4 control plane이 고객 계정에서 도는 production 레퍼런스, 그리고 레퍼런스 콜이 가능한가

DFNS에는 자체 호스팅 환경, 자체 클라우드 계정 안에서 DFNS 인프라를 운영하는 production 고객이 있다. 이 모델의 레퍼런스 고객에는 영국과 미국의 Tier 1 은행 등이 있다. DFNS는 고객의 동의 없이 고객 이름을 공유하지 않으므로, 레퍼런스 고객이 동의하면 모든 당사자가 편한 시간에 NDA에 따라 레퍼런스 콜을 마련한다.

<!-- DFNS · 기밀, NDA에 따라 공유 · Page 05 / 06 -->

<!-- Page 06 — DFNS 회신 · [고객사] 온프렘 빌드 계획 · 정정 사항과 소스 코드 escrow -->

## 03 빌드 계획 정정 사항

덱의 요청("온프렘 배포판에 해당하지 않는 것은 모두 짚어 달라")에 따라, 계획이나 계획이 인용한 문서가 인도되는 온프렘 제품과 맞지 않는 지점은 다음과 같다. 어느 것도 blocker는 아니다.

| 영역 | 정정 |
|---|---|
| Architecture 2/4, 비밀 저장소 | AWS-Native 프로필에서는 External Secrets Operator와 cert-manager를 지원하지 않는다. |
| Open Questions 1/2, HSM driver | 인용된 driver 버전 v0.1.43과 v0.1.46은 옛 세대다. HSM 경로의 validation gate는 driver 1.3.0에서 추가되었으며 이 버전들에는 없다. 현재 계열은 1.6.0이다. 인용을 실제로 인도될 release 계열로 고쳐야 한다. |
| 역할, 업무 분담 | DFNS는 Professional Services engagement의 일부로 배포 지원, 인수 테스트, DR 리허설, hypercare를 제공할 수 있다. 여기에는 공동 테스트 계획, 종단 간 검증, sandbox에서 production으로의 검증, 복구·재배포 훈련, 전면 도입 결정을 포함한 hypercare 기간, 인증서 교체·업그레이드·훈련 일정을 다루는 day-2 인계가 들어 있다. |

## 04 소스 코드 라이선스와 escrow

코드 escrow는 엔터프라이즈 고객을 위한 선택 add-on이며 고객마다 설정한다. 각 고객은 DFNS가 NCC와 맺은 기본 계약에 따라 DFNS 및 NCC Group Escrow Ltd와 3자 계약("Replicate+")을 맺는다. 예치물에는 소스 코드, 호스팅 환경의 축소 사본, 인프라 코드(Terraform, Docker와 머신 이미지, 설정), 데이터와 문서가 들어 있다. DFNS가 사업을 정리하면 코드가 공개된다.

<!-- DFNS · 기밀, NDA에 따라 공유 · Page 06 / 06 -->
