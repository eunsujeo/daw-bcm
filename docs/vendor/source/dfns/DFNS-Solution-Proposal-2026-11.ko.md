<!-- 한글 번역본: DFNS-Solution-Proposal-2026-11.md(원문 변환본)를 옮겼다. 원문과 다르면 원문이 맞다.
     번역만 했고 요약·해석·추가 설명은 넣지 않았다. 쪽 번호는 원문 변환본과 같은 PDF 쪽 번호다. 고객사 이름 가림은 원문 변환본과 같다.
     제품·기술 용어(Governance Engine, Validation Gate, Policy Engine, HSM, MPC, signer, control plane, runbook 등)는 원어를 살렸다. -->

<!-- Page 01 (표지) -->

[Customer] 솔루션 개요

# [Customer]를 위한 스테이블코인 수탁(custody)

은행 모바일 지갑을 위한 DFNS 인프라

<!-- Page 02 — 머리말: 목차 -->

[Customer] 솔루션 제안

## [Customer]의 요구사항에 대응하는 방법

[Customer] 모바일 앱 안의 스테이블코인 지갑, 은행이 소유하는 기록과 한국 내 호스팅.

**요구사항과 솔루션**

| | | 쪽 |
|---|---|---|
| 01 | [Customer]의 우선순위와 DFNS 적합성 — 스테이블코인 지갑, 옴니버스 수탁, 한국 내 호스팅 | 3–15, 23 |
| 02 | 플랫폼과 은행 연동 — API, 코어 원장 연동, 제품 기능 | 16–22, 24–39 |
| 03 | 배치와 운영 — 호스팅, 서명, 데이터 무결성, 애플리케이션 서비스 | 40–67 |

**통제와 확장**

| | | 쪽 |
|---|---|---|
| 04 | 조직과 분리 — 전용 은행 환경 안에서 분리된 통제 | 68–76 |
| 05 | 보안과 신뢰 — 제로 트러스트, 보증, 복구 | 77–82 |
| 06 | 제안하는 [Customer] 아키텍처 — 은행 호스팅 기본안과 전용 한국 클라우드 선택안 | 83–87 |

**제공과 증거**

| | | 쪽 |
|---|---|---|
| 07 | 상업 조건과 제공 — 고정 요금, 구축, 책임 | 88–92 |
| 08 | 고객 레퍼런스 — 비교 가능한 배치와 운영 모델 | 93–102 |

각 장 번호 아래 쪽 범위 표시

<!-- Page 03 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

우리의 이해 / [Customer] 지갑 서비스

## [Customer]의 스테이블코인 지갑 요구사항

기존 모바일 앱 안의 스테이블코인 서비스, 옴니버스 수탁과 전용 한국 인프라.

| 계정 우선순위 | 제안하는 서비스 모델 | DFNS 인프라 |
|---|---|---|
| 모바일 지갑 | [Customer]의 기존 뱅킹 앱 안에서 제공하는 수탁형 스테이블코인 서비스. | 은행 UI 뒤에서 동작하는 지갑·거래 API, 인증, 통제된 서명. |
| 옴니버스 수탁과 핫·콜드 대사(Recon) | 고객별 잔고는 은행 원장에 두는, 묶음(pooled) 온체인 지갑. | 지갑 관리, 핫/콜드 서명, 대사를 위한 거래 이벤트. |
| 한국 배치 | 완전 온프레미스 기본안. 전용 AWS Korea 또는 IDC | 은행이 보유하는 통제, 격리된 환경, 합의된 운영 책임. |

**운영 모델** [Customer]는 모바일 경험, 고객 원장, 유동성, mint / burn 업무 로직을 소유한다.

<!-- Page 04 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

우리의 이해

## [Customer]의 우선순위: 은행이 통제하는 스테이블코인 지갑

플랫폼과 비공개 운영 데이터를 한국에 호스팅하는 옴니버스 수탁 모델.

**한국 내 호스팅과 은행 통제**

**완전 온프레미스 기본안과 콜드 지갑**

**[Customer] 모바일 앱 안의 지갑 서비스**
스테이블코인 잔고, 송금, 수탁 업무 절차.

**은행이 소유하는 기록**
고객 권리(entitlement), 유동성, 대사.

**전용 한국 배치**
합의된 서명 통제, 운영, 복구.

<!-- Page 05 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

수탁 운영의 병목

## 수탁 비용이 커지는 곳

수탁 비용에는 지갑, 은행, 오프라인 환경 사이의 작업이 포함된다.

| 지갑만 있는 스택 | 단절된 콜드 운영 | 유연하지 않은 아키텍처 |
|---|---|---|
| 은행이 키 관리를 중심으로 서비스를 만들어야 한다. | 수작업 인계와 따로 남는 증거 기록. | 고정된 배치 선택지 또는 불분명한 비용 모델. |
| 연동 작업 증가 | 운영자 노력 증가 | 변경 비용 증가 |

<!-- Page 06 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

디지털 자산 전략

## 디지털 자산 수탁을 위한 세 가지 전략적 선택

| 구축(Build) | 구매(Buy) | 파트너(Partner) |
|---|---|---|
| 자체 개발 | 인가받은 수탁사 이용 | 기술 제공자 이용 |

<!-- Page 07 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

은행의 전략적 선택

## 수탁: 자체 구축, 외부 위탁, 또는 파트너

기술을 누가 소유하고 운영 부담을 누가 지는지 정한다.

**01 구축 — 자체 구축**

장점
- 설계와 보안의 완전한 통제

단점
- 길고 복잡한 구현
- 높은 엔지니어링·인력 비용
- 뒤처질 위험
- 단일(monolithic) 구축에 따른 노출 위험
- 인재 확보

**02 외부 위탁 — 수탁사 이용**

장점
- 빠른 출시 경로
- 내부 배치 노력 감소

단점
- 스택 소유권 없음, 전환 어려움
- 제공자가 로드맵과 요금을 통제
- 제공자 보안에 의존
- 규제 위험

**03 파트너 — 기술 파트너**

장점
- 유지보수되는 화이트 라벨 제품
- [Customer]가 보유하는 키와 승인
- 하이브리드 또는 완전 온프레미스
- 코어 뱅킹과 완전한 연동
- 출시 속도

단점
- 초기 연동 범위 산정

완전 온프레미스는 DFNS 호스팅 의존을 없앤다. 소프트웨어와 업데이트 파트너십은 남는다.

<!-- Page 08 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

[Customer] 솔루션 개요

## 기술 파트너십은 은행의 통제를 지킨다

DFNS는 플랫폼을 제공한다. [Customer]는 고객 관계와 수탁 운영 모델을 유지한다.

**수탁 수수료가 늘어나는 마진을 흡수한다**
자산이나 송금에 붙는 수수료는 [Customer]가 성장할수록 커진다. 은행은 고정된 소프트웨어 비용을 더 많은 사업에 나누는 대신 반복되는 마진을 내준다.

**새 상품이 수탁사의 로드맵에 달려 있다**
새 자산, 스테이킹 파트너, 승인 절차는 수탁사의 서비스에 맞아야 한다. [Customer]의 출시일이 다른 회사의 우선순위에 달려 있다.

**고객 출금이 다른 회사의 결정에 달려 있다**
수탁사는 출금을 멈추거나 공유 지갑을 제한할 수 있다. [Customer]는 고객 영향을 받지만 그 자산을 독자적으로 풀어 줄 수 없다.

**하나의 수탁 모델이 현지 요구사항을 못 맞출 수 있다**
키 위치, 콜드 보관, 승인 통제가 관할 지역에 맞지 않을 수 있다. [Customer]는 출시 전에 변경을 확보하거나 구성을 다시 설계해야 한다.

**이탈이 자산 이전 프로젝트가 된다**
새 주소, 송금, 언스테이킹/재스테이킹이 필요할 수 있다. 비용이 크고 혼란스러운 이탈은 가격이나 조건에 이의를 제기할 [Customer]의 능력을 떨어뜨린다.

**장애가 지원 단계를 하나 더 거친다**
[Customer]가 수탁사에 보고하면 수탁사가 기술 벤더에 올린다. 은행은 장애를 진단·해결하기 위해 인계 단계를 하나 더 기다린다.

DFNS는 플랫폼을 제공한다. [Customer]는 수탁 사업, 지갑 키, maker-checker, 상품 결정을 유지한다.

<!-- Page 09 (장 표지) — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

[Customer] 솔루션 개요

# 01 DFNS 소개

<!-- Page 10 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

요약

## 온체인 금융을 위한 코어 뱅킹 플랫폼

온체인 금융 전반의 계정, 자산, 통제, 증거를 위한 공용 플랫폼.

**우리는 누구인가**
온체인 코어 뱅킹. 블록체인 미들웨어. 전통 자산과 디지털 자산 사이의 오케스트레이션 층으로, 옛 레일을 만들고 새 레일을 설계한 사람들이 운영한다.

**무엇을 하는가**
온체인 업무 절차를 보유·이동·통제·증명하는 모듈의 묶음. 지갑부터 노드, 거래, 자금(treasury), 발행, 정책, 거버넌스, 워크플로, 인증, 인증서, 키, 로그까지.

**무엇이 다른가**
첫날 스타트업부터 [Reference customer]과 [Reference customer]까지, 수백 곳의 핀테크와 기관. 은행, 브로커, 결제 서비스, 자산운용사, 청산소, 공공 부문.

**누가 운영하는가**
프로그래밍 가능하고, 상호 운용되며, 모듈형이고, 보안과 확장성을 위해 만들어졌다. 우리 코드와 인증받은 암호 기술로 동작한다. 의도적으로 기술만 하므로 고객과 경쟁하지 않는다.

| $200B+ | $10B+ | 20M+ | 100+ | 0 | 99.997% |
|---|---|---|---|---|---|
| 보호 자산 | 월 거래량 | 지갑 | 연동 | 침해 사고 | 과거 가동률 |

<!-- Page 11 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성. 고객사 로고는 이름 대신 [Reference customer]로 적음 -->

고객 도입

## DFNS는 여러 시장 부문의 온체인 금융을 움직인다

은행, 결제 회사, 핀테크, 인프라 제공자가 DFNS 위에서 만든다.

| $200B+ | 1% | 500+ | 99.997% |
|---|---|---|---|
| 보호 중인 고객 자산 | 전 세계 스테이블코인 거래량 중 | 핀테크·기관 고객 | 2022년 이후 과거 가동률 |

| 은행 | 결제 | 핀테크 | 트레이딩 | 토큰화 | 인프라 |
|---|---|---|---|---|---|
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |

<!-- Page 12 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성. 고객사 로고·이름은 [Reference customer]로 적음 -->

고객 레퍼런스

## 일부 규제 대상 고객과 화이트 라벨 플랫폼

일부 레퍼런스의 배치 범위

범례: 완전 온프레미스 · 서명기(Signer) 온프레미스

**일부 은행 고객**

| 고객 | 배치 범위 |
|---|---|
| [Reference customer] | Signer를 온프레미스로 옮기는 중 |
| [Reference customer] | 완전 온프레미스 |
| [Reference customer] | 완전 온프레미스 |
| [Reference customer] | Signer를 온프레미스로 옮길 예정 |
| [Reference customer] | 완전 온프레미스 계획 |
| [Reference customer] | UAE 맞춤 배치 |

**일부 싱가포르 고객**

| 고객 | 배치 범위 |
|---|---|
| [Reference customer] | Signer를 온프레미스로 옮기는 중 |
| [Reference customer] | Signer를 온프레미스로 옮기는 중 |
| [Reference customer] | Signer 온프레미스 |
| [Reference customer] | Signer 온프레미스 |
| [Reference customer] | (배치 범위 표기 없음) |
| [Reference customer] | (배치 범위 표기 없음) |

**일부 화이트 라벨·재수탁(sub-custody) 고객**

| 고객 | 설명 | 역할 | 배치 범위 |
|---|---|---|---|
| [Reference customer] | DFNS가 메가뱅크를 위해 온프레미스로 배치 | DFNS가 구축·배치 | [Reference customer] 하드웨어용 전체 플랫폼 온프레미스 |
| [Reference customer] | [Reference customer] | DFNS가 구축·배치 | 한국 내 전체 플랫폼 온프레미스 |
| [Reference customer] | 일본 은행을 위한 재수탁 | DFNS가 배치 | 일본 내 오프라인 서명기 온프레미스와 API |

<!-- Page 13 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

규제 설계

## 은행이 이미 따르는 규칙에 맞춰 만들었다

운영 통제, 인프라, 증거가 기관의 규제 책임을 뒷받침한다.

**중요한 기준은 통제뿐이다**
수탁은 누가 소프트웨어를 쓰는지가 아니라 누가 자산을 옮길 수 있는지로 정해진다. 고객의 키가 모든 거래를 승인한다면, 그 아래의 인프라는 수탁자가 아니다.

**인프라는 금융 서비스가 아니다**
규제 대상 기관에 기술을 제공하는 것 자체는 규제 대상 활동이 아니다. MiCA에서, 고객 키를 결코 통제하지 않는 제공자는 가상자산 서비스의 정의 밖에 있다.

**집행이 거래 경로 안으로 들어왔다**
컴플라이언스는 더 이상 사후에 내는 보고서가 아니다. 제재 심사, 정책 한도, Travel Rule 데이터가 거래 서명 전에 실행되므로, 실행되면 안 되는 것은 실행되지 않는다.

**벤더도 감독 당국의 관심사다**
DORA는 기술 제공자를 규제 범위 안으로 끌어들인다. 은행은 의존하는 인프라로부터 이탈 권리, 감사 권리, 회복력 보장이 필요하다. 우리 것에는 이미 들어 있다.

지원 지역(BUILT TO ACCOMODATE)
- 미국 · 유럽연합 · 싱가포르 · 홍콩 · UAE · 브라질 · 일본 · 한국 · 호주

맞춘 규제(BUILT TO FIT)
- MiCAR · DORA · Travel Rule · CSDR · Genius Act · Clarity Act · FISMA

<!-- Page 14 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

제공 / 아시아

## APAC 구축과 지원

싱가포르의 전체 팀, 글로벌 전문성과 24/7 지원이 뒷받침

지역 거점

| 싱가포르 | 홍콩 | 일본 |
|---|---|---|
| 현지 전체 팀 | 사무소 | 개설 – 2027년 1분기 |

**싱가포르의 전체 팀**
현지 솔루션 설계, 구축, 연동 지원. 글로벌 리더십과 전문가에게 직접 연결.

**24/7 글로벌 지원**
시간대를 넘는 지원, 글로벌 엔지니어링 에스컬레이션이 뒷받침.

<!-- Page 15 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성. 사람 카드 아래 로고는 이전 소속 회사 로고 -->

팀과 투자자

## 금융 인프라를 운영해 본 사람들이 만들었다

금융기관, 기술 제공자, 암호학 연구에서 쌓은 경험.

| 이름 | 직책 | 카드 아래 로고 |
|---|---|---|
| Clarisse Hagège | CEO | Bank of America · Goldman Sachs · Crédit Agricole(CA 로고) |
| Christopher des Fontaines | CO-CEO | techstars · British Red Cross · Super Capital |
| Noah Cornwell | CTO | Gemini · MIK · Boston Technologies |
| Chris Sutton | CPO | mastercard · IBM · zerohash |
| Thibault de Murel | CISO | Google · Stellar · Ministère des Armées |
| Jared Klee | CRO | Bastion · Vouch · IBM |

팀 구성

| 엔지니어링 | 보안 | 솔루션 | 비즈니스 |
|---|---|---|---|
| 40% | 20% | 20% | 20% |

투자자(BACKED BY)
- Further Asset Management · Motive Partners · coinbase · SIG Susquehanna · White Star Capital · #Hashed · Semantic Ventures · bpifrance · Wintermute
- Zerohash · Google · Goldman Sachs · BlackRock · IBM
- Memo Bank · PayPal · Mastercard · Microsoft · AWS
- Thunes · Standard Chartered · Société Générale · Bank of America · Crédit Agricole
- Bitpanda · KKR · SoftBank · Gemini · Circle
- DFINITY · Stellar · Thales · HP · Galaxy

<!-- Page 16 (장 표지) — 머리말: 02 플랫폼과 은행 연동 -->

[Customer] 솔루션 개요

# 02 솔루션 개요

<!-- Page 17 — 머리말: 02 플랫폼과 은행 연동 -->

금융에는 새 코어가 필요하다

## DFNS는 온체인 금융을 위한 코어 뱅킹 플랫폼이다

코어 뱅킹 시스템이 주로 하는 일은 네 가지다. (1) 계정을 보유하고, (2) 자산을 옮기고, (3) 규칙을 집행하고, (4) 감사인에게 모든 것을 증명한다. DFNS는 블록체인과 토큰 중심 운영을 위해 다시 만든 그런 시스템이다. 모든 기능은 프로그래밍 가능하고, 하나의 컨트롤 플레인이 통제하며, 어디에나 배치할 수 있다. 첫날 스타트업부터 [Reference customer]와 [Reference customer]까지 500개 기관이 오늘 운영 환경에서 이를 쓴다.

**보유(Hold)**
모든 것은 계정에서 시작한다. 어떤 고객에게든 계정을 열고, 어떤 자산이든 보유하고, 누가 무엇을 소유하는지 확정 기록을 남긴다. 온체인에서 계정은 지갑이다.

**이동(Move)**
가치는 움직이기 위해 존재한다. 결제, 송금, 트레이딩, 결제(settlement), 대출, 자금. 모든 지시를 시간과 물량에 관계없이 완결(finality)까지 처리한다.

**통제(Control)**
규칙이 없으면 시스템도 없다. 누가, 어떤 계정에서, 어떤 한도 안에서, 누구의 승인으로 행동할 수 있는가. 가치가 움직인 뒤 재구성하는 것이 아니라 움직이기 전에 집행한다.

**증명(Prove)**
신뢰는 증거로 돌아간다. 모든 행위는 주체를 알 수 있고, 모든 잔고는 대사할 수 있으며, 모든 기록은 감사인·감독 당국·고객에게 바로 내놓을 수 있다.

그림(세 층, 위에서 아래로):
- 디지털 자산 생태계
- DFNS
- 고객의 기존 시스템

<!-- Page 18 — 머리말: 02 플랫폼과 은행 연동 -->

[Customer] 연동

## [Customer] 모바일 지갑 뒤의 수탁 계층

은행은 앱과 권위 있는 원장을 소유한다. DFNS는 지갑, 서명, 거래 인프라를 제공한다.

그림(왼쪽 → 가운데 → 오른쪽):

**[Customer] 시스템**
- 모바일 뱅킹 앱 — [Customer] 지갑 경험
- 코어 뱅킹과 원장 — 고객 잔고와 전기(posting)
- 신원과 위험 — KYC, 고객 통제, 사기
- 자금과 유동성 — 자금 조달, 상환, 보고

→ API + SDK →

**(DFNS)**
- Wallet-as-a-Service · Key Management · Node Management
- Transaction Management · Treasury Management · Tokenization Engine
- Policy Engine · Governance Engine · Workflows
- Authentication · Attestations · Audit Logs

→ 체인 서비스 →

**온체인 생태계**
- 스테이블코인 네트워크 — 승인된 자산과 체인
- 스테이블코인 발행사 — 은행이 승인한 연결
- 유동성 제공자 — [Customer]가 고른 제공자
- 노드 연결 — [Customer] 노드 또는 RPC

[Customer]는 고객 잔고와 유동성을 소유한다. DFNS는 통제된 온체인 거래를 실행한다.

<!-- Page 19 — 머리말: 02 플랫폼과 은행 연동 -->

[Customer] 연동

## DFNS는 온체인 금융을 만들기 위한 전체 API·솔루션 묶음을 제공한다

그림(층별 상자, 위에서 아래로. 상자 이름·항목은 원어 유지):

**인터페이스 층(Interface Layer)**
- User Interfaces — Web · Mobile · iFrame
- Programming Interfaces — REST · TypeScript · Go · Swift · Kotlin · Python · Java · Rust

**애플리케이션 층(Application Layer)**
- Authentication — WebAuthn · Passkeys · Encrypted Passwords · OIDC/SSO/SAML · Personal Access Tokens (PAT) · Social Login · IP Allowlisting
- Policy & Governance — Rules · Roles · Quorums · Limits · Allow Lists · Identity and Access Management (IAM) · Role-Based Access Controls (RBAC) · Verify-Then-Sign · Maker-Checker · Validation Gate
- Workflows & Automations — Approval Flows · Schedulers · Event-Driven Orchestration · Service Accounts · Agents · Conditions
- Wallet-as-a-Service — Multichain access · Balances · Adresses · Omnibus · Org or User-owned · Token Data · Import/Export · Segregated
- Transaction Management — Clear Signing · Batching · Fee Sponsors · ABI Decoding · Finality · Encrypted Tx · Nonce · Broadcast
- Treasury Management — Positions · Rebalancing · Sweeps · Notifications · Swaps · Yield Routing · Reconciliation · Portfolios
- Tokenization Engine — Token Issuance · Burning · Pausing · Token Lifecycle · Smart Contract Import · Minting · Clawback · Function Calling
- Third-Party Integrations — On/off ramps · Yield · Market Data · Tax & Accounting · Exchanges · Payments · Core Banking · Compliance
- Audit Log — Every Action Signed and Recorded · Tamper-Evident · Exportable · Regulator-Ready

**인프라 층(Infrastructure Layer)**
- Key Management — Multi-Party Computation (MPC) · CloudHSM · Offline Signers · Hardware Security Modules (HSM) · Trusted Execution Environment (TEE) · Crypto agility · IBM OSO
- Node Management — Bring Your Own Node (BYON) · Queuing · Indexing Engine · Internal RPC · Retries · Status Management · Mapping · Node Routing · Backup Providers · Idempotency
- Attestations — Key Location Proof · Confidential Computing Attestation (AWS Nitro, IBM HPVS, Google CC) · Certifications · Encryption
- Backup & Disaster Recovery — Active-Active Continuity · Multi-Layered Backup Recovery (Offline · Third-Party · Self-Hostable) · Geo-Redundancy · Code Escrow · Fund Escrow

<!-- Page 20 — 머리말: 02 플랫폼과 은행 연동 -->

API 우선 / 맞춤 애플리케이션

## 400개 이상의 API가 하나의 플랫폼에서 은행 소유 상품을 지원한다

[Customer]는 합의된 한국 배치 안에서 DFNS API 위에 모바일 지갑과 업무 로직을 만든다.

**400+ API 엔드포인트**
DFNS 대시보드는 고객 애플리케이션과 같은 API를 쓴다.

REST API와 SDK

그림(위에서 아래로):
- 수탁 지갑 — 옴니버스 지갑 운영
- 송금 — 입금·출금 흐름
- 은행 연동 — 원장·유동성 서비스
- ↓
- DFNS API 플랫폼 — 지갑과 키 관리 · 인가와 서명 · 거래와 이벤트 · 공용 보안 통제
- [Customer] 코어 뱅킹

**연동 범위** 모바일 앱, 고객 원장, 유동성 서비스, 컴플라이언스 통제를 DFNS API에 연결한다.

<!-- Page 21 — 머리말: 02 플랫폼과 은행 연동 -->

[Customer] / 지갑 운영 모델

## 스테이블코인 지갑 서비스를 위한 하나의 API 기반

은행은 고객 경험과 금융 기록을 통제한다. DFNS는 온체인 실행 계층을 제공한다.

| 고객 경험 | 지급 운영 | 은행 서비스 |
|---|---|---|
| 뱅킹 앱 안 | 옴니버스 지갑 | 유동성과 원장 |
| 잔고와 거래 내역<br>입금·출금 요청 | 은행 소유 서명 통제<br>핫·콜드 지갑 운영 | 고객 권리(entitlement)<br>mint / burn 업무 로직 |

공용 DFNS API 스택 / 400+ 엔드포인트
- 신원, 정책, 거버넌스
- 지갑과 키 관리
- 지갑·거래 워크플로
- 블록체인 접근, 이벤트, 감사

**배치 범위** 전용 한국 환경. 완전 온프레미스가 기본안이다;

<!-- Page 22 — 머리말: 02 플랫폼과 은행 연동 -->

코어 뱅킹 / 대사

## [Customer]는 옴니버스 지갑을 자사 뱅킹 원장과 대사한다

고객 권리는 은행 원장에 남는다. DFNS는 거래 상태와 감사 증거를 제공한다.

그림(왼쪽 → 오른쪽):
- 은행 기록 시스템 — 코어 뱅킹 원장 — 개별 고객 권리 · 회계 전기
- → 지시(Instruction) →
- DFNS — 통제된 지갑 실행 — 통제된 서명과 송금 · 이벤트와 감사 기록
- → 거래(Transaction) →
- 블록체인 — 블록체인 원장 — 묶음 온체인 보유분 · 컨펌과 완결
- (블록체인 → 은행 기록 시스템) 확정된 이벤트와 상태가 은행으로 돌아간다

| | | |
|---|---|---|
| 01 | 지시 연결 | 고객 기록, DFNS ID, 거래 해시 |
| 02 | 잔고 맞추기 | 고객 권리와 옴니버스 보유분 |
| 03 | 예외 처리 | 대기, 실패, 중복, reorg 이벤트 |

<!-- Page 23 — 머리말: 01 [Customer] 우선순위와 DFNS 적합성 -->

한국 / 통제 요구사항

## [Customer]의 한국 수탁 검토를 위한 통제

출시 전에 제안한 스테이블코인 서비스의 법적 범위와 운영 요구사항을 확인한다.

| 확인할 요구사항 | 제안하는 통제와 책임 |
|---|---|
| 사업 범위와 등록<br>적용되는 VASP 요구사항 | [Customer]가 허용된 서비스와 필요한 등록을 확인한다.<br>기술 제안은 규제 승인을 뜻하지 않는다. |
| 고객 자산 보호<br>분리와 콜드 보관 | 은행 자산과 고객 자산을 분리하고 고객 권리를 대사한다.<br>대상 VASP의 경우 콜드 지갑 규칙은 경제적 가치 기준 80% 이상이다. |
| 한국 내 호스팅<br>계정(Account) 요구사항 | 플랫폼, 비공개 데이터, 키 관리를 한국에 호스팅한다.<br>백업, 지원 접근, 국외 데이터 흐름의 범위를 정한다. |
| AML/CFT와 거버넌스<br>적용되는 의무 | 은행 KYC, 심사, Travel Rule 절차를 연결한다.<br>승인 정족수, 한도, 감사 가능한 거래 통제를 적용한다. |
| 운영과 회복력<br>서비스별 의무 | 보험 / 준비금 의무, 복구, 장애 처리 절차를 합의한다.<br>핫 / 콜드 운영을 시험하고 은행 검토용 증거를 보관한다. |

출처: FSC, 2024년 6월 25일; 가상자산업 감독규정 제6조. 적용 여부는 법률 검토가 필요하다.

<!-- Page 24 (장 표지) — 머리말: 02.1 플랫폼과 은행 연동 / 기능 -->

[Customer] 솔루션 개요

# 02.1 솔루션 상세

<!-- Page 25 — 머리말: 02.1 플랫폼과 은행 연동 / 기능. 이미지 쪽(pdftotext로 글자 안 나옴), 렌더한 이미지에서 옮김 -->

**Wallet-as-a-Service**

## 지갑은 새로운 은행 계좌다

**어떤 계정 구조든**
회사 소유 또는 사용자 소유, 옴니버스 또는 분리(segregated), B2C 또는 B2B, 어떤 자산 종류든. 고객 사업이 이미 자산을 보유하는 방식에 맞춘다.

**모든 체인, 하나의 모델**
100개 이상의 블록체인, EVM과 비EVM, 퍼블릭과 허가형. 그 모두에 걸친 하나의 지갑 모델.

**모든 수탁 모델**
HSM, CloudHSM, MPC, TEE 또는 다른 KMS 종류. 사용자용 Passkey, 생체 인식, PIN 코드. 누가 키를 보유할지 고객이 고른다.

**사람, 시스템, 에이전트**
사용자 운영, 서비스 운영, 또는 자율 에이전트. 모든 지갑 종류는 고객이 정한 한도 안에서 동작할 수 있다.

그림(코드 창 `wallet.create.ts`, 일부는 앞 창에 가려 잘림. 코드는 원문 그대로):

```
// Create a wallet

POST /v2/wallets
{
  "network":    "EthereumMainne
  "custody":    "org-controlle
  "signingKey": "MPC"
}

201 Created
{
  "id":       "wa_3f8b9c2e",
  "address":  "0x7a2f…c4E1",
  "status":   "Active"
}
  "kind":
"TransactionAmountLimit",
  "configuration": {
    "limit": 10000,
    "currency": "USD"
```

그림(화면 "Create a wallet", 화면 글자는 원어 유지):
- Wallet name: Treasury Wallet
- Network: Ethereum
- Add a tag · Add — Treasury · Org-controlled
- Advanced options
- External ID: 945394593459345
- Key Store: MPC - or-yanke-mars-6ulofamogg84s87v
- Cancel · Create

운영 사례(IN PRODUCTION)
- [Reference customer]는 1,000,000명 이상의 사용자를 위한 자기 수탁을 운영한다
- [Reference customer]는 기관 자금 온보딩을 위해 지갑을 내장한다
- [Reference customer]의 공식 예측 시장이 DFNS 위에서 동작한다

<!-- Page 26 — 머리말: 02.1 플랫폼과 은행 연동 / 기능. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Key Management**

## 어떤 키든 어디서나 운영한다

**분산되어 태어나고, 결코 하나로 합쳐지지 않는다**
MPC에서 키는 독립된 엔트로피로부터 분리된 조각(share)으로 만들어지며 어디에서도 조립되지 않는다. seed phrase도, master secret도 없다.

**모든 기술, 모든 곡선**
MPC, HSM, TEE, 오프라인을 한 구성 안에서 조합할 수 있다. 모든 곡선(ECDSA, EdDSA, Schnorr, STARK)과 파생(BIP 34, SLIP 10).

**직접 만드는 암호 기술**
우리의 오픈소스 MPC 구현(CGGMP24, FROST)은 동료 검토와 독립 감사를 거쳤다. 우리 프로토콜(KU25)은 특허 출원 중이다.

**신뢰 없이 하는 복구**
다층 백업, 오프라인 보관, 제3자 DR, PKCS#11을 통한 break-glass 내보내기. 고객의 키는 우리와의 계약보다 오래 남는다.

그림(코드 창 `KEY.GENERATE.TS`, 일부는 앞 창에 가려 잘림. 코드는 원문 그대로):

```
// Generate a key — sharded,

POST /v2/keys
{
  "scheme":  "ECDSA",
  "curve":   "secp256k1",
  "custody": "MPC"
}

201 Created
{
  "id":        "key_9f3c2e",
  "publicKey": "0x04a1…7d",
  "status":    "Active"
}
```

그림(화면 "key_9f3c…2e", ACTIVE, 화면 글자는 원어 유지):
- ECDSA · secp256k1 · non-exportable
- Share 01 — MPC NODE · CLOUD A
- Share 02 — MPC NODE · CLOUD B
- Share 03 — HSM · AIR-GAPPED
- distributed across 3 shares · Add

운영 사례(IN PRODUCTION)
- [Reference customer]은 DFNS 위에서 동작하며 자체 HSM과 VM을 같은 컨트롤 플레인에 연결한다

<!-- Page 27 — 머리말: 02.1 플랫폼과 은행 연동 / 기능. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Node Management**

## 모든 네트워크를 통제 아래에

**관리형 노드 군**
지원하는 모든 네트워크에 걸친 DFNS 운영 노드. 스마트 라우팅, 다중 제공자 중복, 자동 장애 조치(failover).

**자체 노드 사용(Bring your own node)**
우리 노드로 100개 이상의 네트워크를 쓸 수 있고, 통제·지연·규제상 필요하면 고객 노드를 쓴다.

**위에 얹은 인덱싱 엔진**
온체인 데이터를 실시간으로 매핑, 정규화, 직렬화, 중복 제거한다. 재시도, 큐잉, 라우팅, 멱등성이 들어 있다.

**검증된 무결성**
온체인 데이터를 그대로 믿지 않고 검증하고 교차 확인한다. 어느 한 제공자의 답도 사실로 받아들이지 않는다.

그림(코드 창, 일부는 앞 창에 가려 잘림. 코드는 원문 그대로):

```
// Register a node — or use the managed fleet

POST /v2/networks/nodes
{
  "network":  "EthereumM
  "kind":     "managed",
  "routing":  "multi-pro
}

201 Created
{
  "id":       "nod_7d1a4
  "latency":  "42ms",
  "status":   "Healthy"
}
```

그림(화면 "Node fleet", MULTI-REGION):

| NETWORK | PROVIDER | LATENCY | STATUS |
|---|---|---|---|
| Ethereum | Managed | 42ms | Healthy |
| Solana | Managed | 38ms | Healthy |
| Polygon | BYO | 51ms | Healthy |
| Arbitrum | Managed | 64ms | Healthy |

운영 사례(IN PRODUCTION)
- DFNS는 [Reference customer] Foundation과 [Reference customer]를 위해 [Reference customer] Chain의 노드 인프라를 운영한다. Digital Dirham 스테이블코인(DDSC)이 발행되는 네트워크다.

<!-- Page 28 — 머리말: 02.1 플랫폼과 은행 연동 / 기능. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Transaction Management**

## 의도(intent)에서 완결(finality)까지

**블록체인 숙련**
거래 형식 맞추기, nonce 관리, 수수료 추정, 토큰 표준을 체인별로 처리하고 하나의 일관된 API 뒤에 둔다.

**물량을 위해 만들었다**
실패율 ~0. 우리 API는 초당 1,000건 이상의 거래를 실행하고, nonce를 관리하고 수수료를 올리며(bump fees), 완결될 때까지 재전파한다.

**자동화 친화적**
서비스 계정이 범위가 제한된 자격 증명으로 거래를 시작하고, 여러 단계 거래는 예약 또는 이벤트 기반 워크플로가 될 수 있다.

**완결까지 추적**
서명, 전파, 결제(settlement)를 세 개의 별도 상태로 추적하며, 자동 재전파와 reorg 탐지를 한다.

그림(코드 창, 일부는 앞 창에 가려 잘림. 코드는 원문 그대로):

```
// Broadcast a transa

POST /v2/wallets/wa_3
{
  "to":    "0x9c4e…21
  "value": "1.5 ETH"
}

201 Created
{
  "id":    "tx_7b2d9c
  "state": "Broadcast
  "final": "Pending"
}
```

그림(화면 "tx_7b2d9c", Ethereum · 1.5 ETH → 0x9c4e…21aF, 화면 글자는 원어 유지):
- 단계: Initiated → Signed → Broadcast → Confirmed(4)
- DELIVERY: Signature, broadcast & settlement tracked as three separate states.
- From: Treasury wallet Base
- Search the Address Book
- Pay the fees with another wallet
- Make this a transfer Offer
- Treasury · Org-controlled
- Reset · Transfer

운영 사례(IN PRODUCTION)
- [Reference customer]는 DFNS 위에서 멀티체인 지급 흐름을 운영한다. 월 수십억 규모이며 실패율이 크게 줄었다.

<!-- Page 29 — 머리말: 02.1 플랫폼과 은행 연동 / 기능. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Treasury Management**

## 자금 관제탑

**하나의 컨트롤 플레인**
모든 지갑, 체인, 법인에 걸친 잔고, 포지션, 승인, 감사. 하나의 화면, 모든 자산, 실시간.

**기관처럼 통제한다**
모든 이동에 정족수, 정책, 한도, 허용 목록을 거는 하나의 컨트롤 플레인. 시작한 사람은 결코 승인자가 아니다.

**놀고 있는 자산을 굴린다**
한 화면에서 sweep, 재조정, 스왑, 스테이킹, 라우팅. 모든 이동은 정책 아래, 모든 거래 상대는 교체 가능.

**자체 시스템에서 장부를 마감한다**
월말 재작성이 아닌 연속 대사. ERP와 동기화하고, 감사인에게 서명된 기록을 건넨다.

그림(코드 창, 앞 창에 가려 앞부분만 보임. 코드는 원문 그대로): `// Move i…` · `POST /v2/…` · `"from":` · `"action…` · `"asset"` · `201 Creat…` · `"id":` · `"policy…` · `"status…`

그림(화면 "Assets Under Custody", 화면 글자는 원어 유지):
- 원그래프 가운데: $1,230,708.37 · 23%
- Asset by network
  - Bitcoin

    | Assets | Amount | Price |
    |---|---|---|
    | BTC | 102.345 BTC | $90,035 |
    | BTX | 12.222BTX | $90,035 |

  - Ethereum
  - USDC
  - Solana
  - Other

운영 사례(IN PRODUCTION)
- 기업 자금 부서는 DFNS를 자금 지갑 계층으로 써서 [Reference customer]를 통해 토큰화된 MMF에 접근한다(18개월에 $1B).

<!-- Page 30 — 머리말: 02.1 플랫폼과 은행 연동 / 기능. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Tokenization Engine**

## 지갑은 새로운 증권 계좌다

**어떤 표준이든, 어떤 체인이든**
감사받은 템플릿 또는 자체 컨트랙트. ERC-3643, SPL-22, CIP-56 등 100개 이상의 네트워크에 걸친 많은 컨트랙트 표준.

**주주 명부처럼 통제한다**
mint, burn, freeze, claw back, 송금 한도 같은 100개 이상의 토큰 수명 주기 통제를 각각의 정책 아래 둔다.

**보유자와 구매자에게 배포한다**
보유자를 위한 passkey 지갑을 내장하고, 거래소·구매자 네트워크에 상장한다. 한 플랫폼에서 자산을 발행하고 배치한다.

**토큰과 지급이 만나는 곳에서 결제한다**
쿠폰, 배당, 상환을 모든 보유자 지갑에 지급한다. 토큰 인도와 스테이블코인 결제를 짝지어 진정한 DvP를 한다.

그림(코드 창, 앞 창에 가려 앞부분만 보임. 코드는 원문 그대로): `POST /v2/to…` · `"standard…` · `"network"…` · `"supply"…` · `201 Created` · `"id":` · `"address"…` · `"status"…`

그림(화면 "USDC", ERC-3643, MULTI-REGION, 화면 글자는 원어 유지):
- 1,000,000 · held by 1,284 wallets
- Circulating 620K · Treasury 380K
- Mint · Burn · Freeze
- Back

운영 사례(IN PRODUCTION)
- [Reference customer]는 DFNS로 Canton에서 USDCx를 발행한다
- [Reference customer]는 DFNS로 BaFin 규제를 받는 EUR 스테이블코인을 발행한다.

<!-- Page 31 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽(pdftotext로 글자 안 나옴), 렌더한 그림에서 글자를 옮김 -->

**Workflows**

## Maker, checker, watcher

**일상 업무는 자동화하고, 예외는 올려 보낸다**
안전한 95%는 서비스 계정이 처리하고, 예외는 사람이 맡습니다. 확실하지 않으면 기권하고, 같은 그룹의 사람이 결정합니다.

**이벤트에서 동작으로**
온체인이나 플랫폼의 모든 변경은 서명된 webhook을 발생시키고, 모든 webhook은 workflow를 움직입니다. polling 없이, 놓치는 이벤트 없이.

**직무 분리, 강제됨**
정책이 요청자와 승인자를, 고객이 정한 quorum으로 분리합니다. 4-eyes 이상을 절차가 아니라 구조로 만듭니다.

**처음부터 끝까지 감사**
모든 동작, 승인, API 호출은 그것을 한 신원이 서명하고 기록됩니다. 서류 작업 없는 부인 방지.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `POST /v2/workflows` · `{` · `"trigger": "tran` · `"action": "requ` · `"quorum": "2-of` · `}` · `201 Created` · `{` · `"id": "wf_6c` · `"status": "Armed` · `}`
- wf_6c3e · ACTIVE
- transfer.created → signed webhook
- 1 Service account — 안전한 95%를 처리 — 자동으로.
- 2 Human approval — 2-of-3 quorum · 4-eyes · 요청자 ≠ 승인자.
- 3 Signed & logged — 모든 동작을 그 신원이 서명하고, 기록.
- Add

IN PRODUCTION — [Reference customer 로고] [Reference customer]는 여러 관할권에서 DFNS로 인가된 수탁을 운영하며, 모든 작업이 수작업 운영 없이 maker-checker 승인을 거칩니다.

<!-- Page 32 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Policy Engine**

## 모든 동작을 위한 control plane

**코드로 된 규칙**
금액, 속도(velocity), 목적지, allowlist, 요청자. 조합 가능한 기본 요소이며, 다른 인프라처럼 버전 관리되고 배포됩니다.

**확장되는 승인**
여러 그룹에 걸친 M-of-N quorum, 서비스 계정도 함께. 컴플라이언스 담당은 대시보드를 떠나지 않고 승인합니다.

**암호로 강제**
정책은 애플리케이션 계층이 아니라 서명 경로 안에서 실행됩니다. 우회 없음, 숨은 승인자 없음, DFNS조차도.

**컴플라이언스 내장**
Chainalysis, Global Ledger, Elliptic, Sumsub, Notabene 및 기타 KYT 출처를 일급 조건으로. 서명 전에 차단, 동결, 또는 상위로 올림.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `// Define a` · `POST /v2/pol` · `{` · `"rule":` · `"max":` · `"action":` · `}` · `201 Created` · `{` · `"id":` · `"status":` · `}`
- New Policy · ACTIVE
- 단계: 1. Activity · 2. Rules · 3. Action · 4. Filter · 5 Summary
- Name of the policy: Signature
- Select the kind of activity you want to protect by a policy(정책으로 보호할 활동 종류 선택):
  - Wallet Operation — Signature, Transfer
  - Incoming transaction — Wallet Operation
  - Assign or Modify permissions — Permission
  - Create or Modify a policy — Policies (선택됨)
- Next

IN PRODUCTION — [Reference customer 로고 4개] — 규제받는 수탁 기관들이 이를 쓰며, DFNS policy engine으로 인가 의무를 강제합니다.

<!-- Page 33 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Authentication**

## 모든 승인은 서명된다

**secure element 안의 키**
서명 키는 secure element 안에서 생성됩니다. DFNS는 공개 키와 서명만 받습니다. 보유한 적도, 본 적도 없습니다.

**설계부터 피싱 방지**
공개 키 WebAuthn: 훔칠 비밀번호나 공유 비밀이 없습니다. 모든 동작이 새 서명을 받으므로, 훔친 세션이나 토큰으로는 아무것도 서명되지 않습니다.

**서명자 부인 불가**
모든 동작에는 특정 사람과 기기에 묶인 서명이 붙습니다. 누가 무엇을 승인했는지가 신뢰에 기댄 기록이 아니라 증명됩니다.

**증명의 뿌리**
Governance Engine이 검증하고 Audit Logs가 기록할 수 있는, 암호로 서명된 사람의 동의. 다른 모듈은 이 서명 위에 만들어집니다.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `// Sign on device — We` · `POST /v2/auth/challeng` · `{` · `"action": "transfer.` · `"device": "passkey"` · `}` · `201 Created` · `{` · `"id": "ch_1d9` · `"signature": "0x3f…a` · `"status": "Verifi` · `}`
- Sign with your passkey(passkey로 서명)
- Passkey는 고객과 고객의 사용자가 DFNS 인증용으로 만들 수 있는 자격 증명 유형입니다
- MacBook Pro · Secure Enclave — signed 0x3f…a2
- Whitelisted Passkey - Domains (Relying Party ID): Dfns.co · Localhost · google.com
- New Passkey

IN PRODUCTION — [Reference customer 로고 2개] — (원문 "rus") 아프리카와 일본에서 수백만 사용자에 걸쳐 하드웨어 기반 강한 인증을 운영, 소비자 규모, 공유 비밀 없음.

<!-- Page 34 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Governance Engine**

## 증명할 수 있는 것만 서명한다

**블랙박스 신뢰 없음**
모든 중요 기록은 Merkle tree에 확정됩니다. 행 하나를 바꾸면 root가 깨지고, 데이터가 바뀌는 순간 신뢰가 실패합니다.

**기기에서 서명한 intent**
DFNS가 보유한 키·자격 증명은 0. intent는 사용자 자신의 기기에서 서명됩니다. 우리는 이를 위조, 재사용, 변경할 수 없습니다.

**고객이 운영하는 두 구성 요소**
Signer가 온체인 트랜잭션을 서명할 때 Governance Engine이 검증합니다. 고객이 둘 다 운영하며, 동기화할 것이 없고, DFNS가 보유한 키도 없습니다.

**TEE는 선택, 무결성은 내장**
증명은 하드웨어에 묶인 것이 아니라 암호적입니다. 원하면 enclave를 쓰고, 어느 쪽이든 무결성은 유지됩니다.

그림(코드 창과 화면):
- request.verify.ts
- `// Re-prove the chain before signing` · `POST /v2/requests/rq_8f2a/verify` · `200 OK` · `{` · `"request": "rq_8f2a",` · `"chain": "Verified",` · `"signer": "Cleared"` · `}`
- rq_8f2a — intent: transfer · 1.5 ETH → 0x9c4e…21aF — Verifying
- RE-PROVING THE ENTIRE CHAIN OF INTENT(intent의 전체 사슬을 다시 증명)
  - Intent signed on-device — passkey 서명 검증됨
  - Policy cleared — 모든 조건 통과
  - Quorum met — 2-of-3 승인 수집됨
  - Chain re-proven — Merkle root 온전
- Signer: Cleared — 이제 블록체인 signer가 서명할 수 있음 — 고객이 운영하는 두 구성 요소

IN PRODUCTION — [Reference customer 로고 3개] — 통제와 주권이 양보할 수 없는 조건인 시장에서 민감한 작업을 운영합니다.

<!-- Page 35 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Attestations**

## 감사인에게 건넬 수 있는 증명

**TEE attestation**
AWS Nitro, IBM HPVS 및 기타 VM이, 실행 중인 코드가 격리된 enclave 안에서 우리 manifest에 공개된 측정 코드임을 증명(attest)합니다.

**Know your key (KYK)**
키 자체를 노출하지 않고, 모든 키가 어디에 있고 어떤 통제가 그것을 묶는지(MPC key share, HSM, 또는 enclave) 증명합니다.

**Proof of reserves**
감사인, 규제 기관, 거래 상대방을 위한, 검증 가능한 특정 시점 자산 보유 증거.

**기술적 보증**
설정한 정책이 실제로 강제된다는 처음부터 끝까지의 기술적 보증. attestation은 그 보증의 하드웨어 뿌리입니다.

그림(코드 창과 화면):
- attestation.get.ts
- `// Prove the environment — measured code` · `GET /v2/attestations/enclave` · `200 OK` · `{` · `"enclave": "AWS Nitro",` · `"measure": "sha384:9f2c…",` · `"match": true` · `}`
- Attestation — att_9f2c — Verified
  - ENCLAVE: AWS Nitro
  - MEASUREMENT: sha384:9f2c…8d
  - MANIFEST: published & matched
  - KEY LOCATION: MPC share · never exposed
- Running code = configured code
- 하드웨어 신뢰 뿌리 · 감사인·규제 기관을 위한 특정 시점 증명

IN PRODUCTION — [Reference customer]은 confidential VM을 DFNS에 연결하며, attestation이 기관 자산을 지키는 환경이 승인된 환경임을 감사인이 검증할 수 있게 증명합니다.

<!-- Page 36 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Audit Logs**

## 모든 것의 변경 불가능한 기록

**독립적으로 검증 가능**
각 이벤트에는 그것을 승인한 WebAuthn 서명이 붙습니다. 감사인은 공개 키로 이를 다시 계산하며, 어떤 이벤트든 바꾸면 실패합니다.

**내보내기 가능, 규제 대응 준비**
검토용 CSV, 검증용 키 자료가 포함된 JSON. 예약된 내보내기가 SIEM, warehouse, GRC 도구로 들어가며 SOC2에 매핑됩니다.

**모든 동작, 모든 행위자**
누가, 무엇을, 언제, 그 뒤의 서명까지, 사용자와 서비스 계정 모두. 승인 때의 같은 passkey 서명이 기록됩니다.

**전체 자산에 걸쳐 통합**
체인, 지갑, 법인, 배치에 걸친 하나의 일관된 기록이며, 대사해야 할 조각이 아닙니다.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `// Export the record` · `GET /v2/logs?format=j` · `200 OK` · `{` · `"events": 1284,` · `"signed": true,` · `"export": "SOC2-map` · `}` · `"events": 1283,` · `"signed": true,` · `"export": "policy-s` · `}`
- Audit log — Search... — Filter — Create Role

| Role | Permissions | Action |
|---|---|---|
| ManagedFullAdminAccess | All | Policy set |
| Manager (Template) | Settings | Settings |
| Approver (Template) | Policies, Activity | Policy set |
| Auditor (Template) | View Only | Export |
| CustomRole | Custom | Export |

ESMA — MiCA 인가 EMT 발행자 17곳 중 4곳과 전체 MiCA CASP의 약 6%가 DFNS에서 운영됩니다(ESMA 등록부 기준 집계, 2026)

<!-- Page 37 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

ONE INTEGRATION, EVERY CHAIN

## 100개 이상의 블록체인. 하나의 API.

모든 네트워크가 일급 시민입니다. 트랜잭션 형식화, indexing, 정책 강제.
DFNS는 모든 서명 방식을 지원합니다. 새 체인은 분기가 아니라 몇 주 안에 들어옵니다.

| Primary Public Blockchains | Permissioned Blockchains | Secondary Public Blockchains |
|---|---|---|
| Arbitrum, Base, Bitcoin, Ethereum, Optimism, Polygon, Solana, Stellar, Tron 외 | Arc, Canton, Ripple, Rayls, Tempo, ADI, Plume, Besu, Codex 외 | Ton, Celo, Aptos, Sui, Cardano, Robinhood, Kaspa, Cosmos 외 |

<!-- Page 38 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

## 우리가 연동하고, 고객이 조율한다

하나의 마켓플레이스, 모든 분야에 걸친 100곳 이상의 제공자. 이미 쓰는 것과 다음에 고를 것을 연결하며, 모든 연결은 고객의 정책을 물려받습니다.

그림(분류별 제공자 로고와 이름):
- Payments: Bitso, Blindpay, Borderless, Brale, Bridge, Capa, Cobre, Damisa, Depasify, Ramp, Triple A, Trace Finance, Walapay, Yellow Card
- Swaps: Uniswap, Hyperliquid, Circle CCTP
- Staking & allocations: Aave, Colossus, EtherFi, Figment, Kiln, M0, Morpho, Spiko, Yield.xyz
- Smart contracts: Biconomy, WalletConnect, Zerodev
- Trading: Elwood, Talos, Trever, Wyden, Haruko, Semiliquid, BridgeportMQ
- Backups: Circuit, Coincover, Station70
- Compliance: Chainalysis, Elliptic, Global Ledger, NotaBene, Scorechain, Sumsub
- Exchanges: Binance, Coinbase, Kraken, Bitstamp
- Accounting: Bitwave, Cryptio
- Key hardware (HSMs): AWS CloudHSM, IBM, Securosys, Thales, Ultimaco, Yubico
- Market Data: Coingecko, Kaiko
- Tokenization: Apex, Bitbond, Circle Mint, Nomyx, Zoniqx
- Core Banking & Banking-as-a-Service: Mambu, Temenos, Thought Machine, Oracle
- Cloud: Thales Cloud, Google Cloud Platform, IBM Cloud, Microsoft Azure, AWS

<!-- Page 39 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

INFRASTRUCTURE IS ONLY AS USEFUL AS ITS REACH(인프라는 닿는 범위만큼만 쓸모 있다)

## 모든 유동성. 종속 없음

폐쇄 네트워크 쪽 주장은 유동성이 한 벤더의 클럽 안에 있다고 말합니다.
DFNS는 고객이 고른 모든 거래소, 거래 상대방, 결제망에 흐름 중간의 문지기 없이 연결해 줍니다.

**Payments**
Borderless, Bridge, Ramp, Yellow Card, Triple-A, Bitso, Blindpay, 모든 주요 송금 경로.
(로고: Bitso, Blindpay, Borderless, Bridge, Ramp, Yellow Card, Triple A)

**OTC & market makers**
Wintermute, Susquehanna, Hercle, Keyrock, DRW, Cumberland 및 API로 접근 가능한 기타 브로커.
(로고: Wintermute, Susquehanna, Hercle, Keyrock, DRW, Cumberland)

**Issuance**
스테이블코인 발행/상환(Circle, Tether, USDG, EUR-CV 및 다른 많은 스테이블코인).
(로고 4개, 이름 글자 없음)

**Exchanges**
Coinbase, Kraken, Binance, Bitstamp, 계정 연결, 매수/매도 확대는 로드맵에.
(로고: Kraken, Binance, Coinbase, Bitstamp)

**Peer-to-peer**
Uniswap, Hyperliquid, DEX swap과 DeFi 접근, 다른 모든 것처럼 정책 통제.
(로고: Hyperliquid, Uniswap)

**Cross-chain**
Circle CCTP, 체인 간 네이티브 USDC 이동, wrapped 자산 위험 없음.
(로고 5개, 이름 글자 없음)

<!-- Page 40 — 머리말: 03 DEPLOYMENT & OPERATIONS. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03 [Customer]를 위한 배치 선택지

<!-- Page 41 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

DEPLOYMENT MODELS

## [Customer]의 배치 후보

Full on-premises가 기준안입니다. Dedicated AWS Korea는 은행 승인을 조건으로 한 대안입니다.

| Shared SaaS | Dedicated AWS Korea | Full on-premises |
|---|---|---|
| 현재 요청 범위 밖 | 은행 검토용 대안 | [Customer] 기준안 |
| DFNS가 호스팅하는 공유 플랫폼은 [Customer] 제안 범위에 포함되지 않습니다. | 격리된 한국 리전 환경. | [Customer]가 애플리케이션, Governance Engine, signer를 한국에서 호스팅합니다. |
| 플랫폼 배치 참고용으로만 보여 줍니다. | 계정 소유자, 운영자, 지원 접근, 서명 위치를 합의합니다. | Private cloud 또는 범위를 따로 정한 은행 데이터센터. |

pilot 전에 배치를 고르십시오. Full on-premises로 시작할 수 있으며, 호스팅 우선 이전은 필요하지 않습니다.

<!-- Page 42 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

DEPLOYMENT OPTIONS

## 플랫폼 호스팅과 서명은 별개의 선택이다

Shared SaaS는 요청 범위 밖입니다. 후보 두 안 모두 합의된 한국 호스팅·운영 모델이 필요합니다.

그림(세 상자, 각 상자에서 CONTROL PLANE → SIGNING PLANE 화살표):
- Shared SaaS — CONTROL PLANE: DFNS platform → SIGNING PLANE: DFNS signing
- Dedicated AWS Korea — CONTROL PLANE: Isolated platform → SIGNING PLANE: [Customer] signing — 은행 통제 서명 · 은행 검토용 대안
- Full on-premises — CONTROL PLANE: [Customer] platform → SIGNING PLANE: [Customer] signing — 은행 통제 서명 · 한국 내 기준안

<!-- Page 43 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

PLATFORM OVERVIEW

## DFNS 기술 스택

애플리케이션 서비스, 거버넌스 무결성, 블록체인 서명.

| 계층 | |
|---|---|
| Application layer — 업무 서비스와 통제 | Wallets and Tokenization Engine<br>트랜잭션, API, 블록체인 연결<br>역할, 권한, 정책, 승인 workflow |
| Data Integrity Layer — 무결성·통제 계층 | Governance keys, Governance Engine & Validation Gate<br>서명된 intent, 자격 증명, 권한을 통제된 기록과 대조해 검증 |
| Signing Layer — 블록체인 서명 계층 | Key Management and Signer<br>블록체인 트랜잭션 서명에 HSM, MPC 또는 둘 다 |

<!-- Page 44 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

DEPLOYMENT / INFRASTRUCTURE

## 하드웨어, 클라우드, 호스팅 환경의 선택

HSM, 어떤 클라우드든, 또는 자체 데이터센터를 고르십시오. DFNS는 하드웨어와 호스팅 모두에 대한 통제권을 줍니다.

| | 제약된 배치 모델 — Cloud-only platforms | 제약된 배치 모델 — Hardware-bound platforms | DFNS — 고객의 인프라 선택 |
|---|---|---|---|
| 배치 위치 | 벤더 호스팅 클라우드 | 지정된 하드웨어에 묶인 인프라 | 어떤 클라우드든, 하이브리드 또는 자체 데이터센터 |
| 키 보호 방식 | 벤더가 지원하는 서명 스택 | 특정 HSM 벤더 또는 독자 어플라이언스 | 고객이 고른 HSM 하드웨어 & MPC 배치 |

클라우드 벤더나 HSM 벤더에 종속되지 않습니다. 하나의 DFNS API·통제 세트
[Customer]는 운영 인프라와 하드웨어를 자유롭게 고를 수 있습니다.

<!-- Page 45 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

PLATFORM MODULARITY

## 스택 전체에 걸친 배치 선택

승인된 한국 호스팅 모델, 운영자, 서명 기술을 고르십시오.

**01 Deployment**

| | Full on-premises | Dedicated Korea |
|---|---|---|
| Application layer | [Customer] 호스팅 | 격리된 한국 환경 |
| Data Integrity Layer | [Customer] 호스팅 | 한국 내 은행 통제 |
| Signer Layer | [Customer] 호스팅 | 합의된 한국 signer 구성 |

**02 Infrastructure** — 한국 위치와 은행 승인
- (AWS 로고) Private AWS Korea
- (Azure 로고) Azure: 별도 범위
- Bank data centre — 한국 / 범위를 정한 배치
- Other private — 대상: 별도 범위
- 호스팅 대상과 운영 책임은 범위 합의가 필요함

**03 Signing**
- MPC — 서명 알고리즘 — CGGMP 또는 KU25
- HSM — Hot과 air-gapped(일명 Cold) — (로고) securosys, THALES, IBM, yubico

<!-- Page 46 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03.1 Signing layer

<!-- Page 47 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING OPTIONS / OVERVIEW

## 하나의 DFNS 솔루션 안의 MPC와 HSM

MPC와 HSM은 함께 쓸 수 있습니다. signer 소유, 위치, hot / cold 운영을 각각 따로 고르십시오.

그림:
- DFNS wallet platform — MPC 지갑과 HSM 지갑을 나란히
- MPC — 분산 key share
  - SIGNER 호스팅과 운영
  - SaaS — DFNS가 모든 signer를 운영. Shared SaaS는 이 요청 범위 밖.
  - Hybrid — signer를 여러 운영자에 나눠, 합의된 한국 위치에.
  - On-premises — [Customer]가 자체 한국 환경에서 모든 signer를 운영.
- \+ HSM — 하드웨어로 보호되는 키
  - DEPLOYMENT: Cloud HSM · On-premises HSM
  - OPERATING MODE: Hot / connected 또는 Cold / offline (air-gapped)

<!-- Page 48 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / MPC

## [Customer]가 MPC signer의 실행 위치를 고른다

기준안은 signer를 [Customer]에 둡니다. 승인된 co-signing 구성은 별도의 설계 선택입니다.

**quorum 전체를 [Customer]에 — ON-PREMISES MPC**

그림: 모든 MPC shard가 [Customer] 안에 — P1 Share · P2 Share · P3 Share · P4 Share · P5 Share

**3-of-5 참고 구성 예**
다섯 share 모두 [Customer] 안에서 실행할 수 있습니다. DFNS는 share를 갖지 않습니다. 서명 프로토콜은 전체 개인 키를 절대 조립하지 않습니다.

**여러 운영자에 걸친 공유 quorum — CO-SIGNING**

그림: 선택형 co-signing 모델, 은행 승인 조건 — [Customer] 2 shares · DFNS 2 shares · Partner 1 share

**각 운영자의 share 수보다 높은 threshold**
2 / 2 / 1 share로 나눈 3-of-5는 서명에 둘 이상의 운영자가 필요합니다. 관리 분리가 필수입니다. 다른 threshold도 합의할 수 있습니다.

threshold와 운영자는 설계 선택입니다. 선택한 모든 위치는 한국 호스팅 요건을 충족해야 합니다.

<!-- Page 49 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / HSM

## 주요 하드웨어 제공자와 함께하는 HSM 서명

[Customer]가 하드웨어와 운영 절차를 고릅니다. DFNS는 연동과 운영 지원을 제공합니다.

그림(두 상자, 위에서 아래로):
- Connected signing — 자동화된 요청과 응답
  - DFNS platform
  - [Customer]가 운영하는 HSM driver
  - [Customer]가 통제하는 HSM
  - 요청과 서명은 합의된 연결 환경 안에 머뭅니다.
- Offline signing — 승인된 batch와 통제된 매체
  - DFNS platform
  - PHYSICAL AIR GAP
  - Offline signing workstation
  - [Customer]가 통제하는 HSM
  - 실시간 네트워크 연결이 gap을 건너지 않습니다.

Enterprise HSM 연동
PKCS#11 지원

<!-- Page 50 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / INSTITUTIONAL COLD WALLET

## [Customer]를 위한 오프라인 수탁 통제

[Customer]가 HSM과 cold wallet 정책을 고릅니다. DFNS는 합의된 오프라인 서명·복구 패키지를 제공합니다.

**하드웨어 무관**
지원되는 HSM 모델 중에서 고르십시오.
보안 인증, 알고리즘, 운영 절차는 설계 중에 확인합니다.

**제품화된 오프라인 지갑**
DFNS가 합의된 오프라인 서명 흐름, controller 소프트웨어, 운영 runbook을 공급합니다.
하드웨어와 연동 범위는 함께 확인합니다.
Fireblocks KeyLink: agent + HSM 연동 서비스.

**정책 통제 cold 서명**
정책 검사와 승인은 workflow 안에 남습니다.
Governance가 키 사용 전에 지원되는 서명된 intent와 신원 통제를 검증합니다.

**HSM 장애 대비 복구와 백업**
HSM 복제(replication), 복제(cloning), 백업 절차.
하드웨어에 묶인 wrapped key를 쓰는 stateless 설계.
HSM master-key 백업과 암호화된 키 데이터베이스로 복구합니다.

BANK ACCEPTANCE cold 보관 배분, 오프라인 의식(ceremony), 복구를 은행의 한국 통제 요건에 비추어 검증합니다.

<!-- Page 51 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / INSTITUTIONAL COLD WALLET

## [Customer]가 고른 HSM 위의 완전한 cold wallet

DFNS가 소프트웨어, 거버넌스 통제, 복구 절차를 공급합니다.

그림: DFNS OFFLINE SIGNING FOR [Customer]
- Policies · Approvals · Governance · Audit
- AIR GAP — 승인된 payload를 물리 매체로
- Offline signer + HSM — 승인을 검증한 뒤 서명
- (점선 화살표) HSM replica / backup — master wrapping key 보호
- 하드웨어에 묶인 이중 wrapped key를 암호화된 데이터베이스에 저장

**01 하드웨어 무관**
여러 HSM 벤더.
FIPS 140-2/-3 Level 3 선택지.

**02 유지 관리되는 HSM 연동**
DFNS가 합의된 controller, 배포 패키지, runbook을 공급합니다.

**03 HSM 장애 뒤 복구**
복제(replication), 복제(cloning), 백업으로 단일 HSM 장애 위험을 줄입니다.

HSM 모델, 한국 위치, 오프라인 절차, 복구 증거는 솔루션 설계 중에 확인하십시오.

<!-- Page 52 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

## air-gapped Cold signer를 건너는 서명 흐름

그림(세 칸 시퀀스: YOUR TEAM · ONLINE — OPERATOR / DFNS PLATFORM — PLATFORM / YOUR SITE · AIR-GAPPED — OFFLINE SIGNING UNIT, 가운데 AIR GAP):
1. 서명 batch 시작 (OPERATOR → PLATFORM)
2. 정책 평가 (PLATFORM)
3. 거버넌스 서명 (PLATFORM)
4. 승인된 payload 내려받기 (PLATFORM → OPERATOR)
5. SD 카드를 air gap 너머로 운반 (OPERATOR → OFFLINE SIGNING UNIT)
6. 거버넌스 검증 (OFFLINE SIGNING UNIT)
7. HSM에서 승인 & 서명 (OFFLINE SIGNING UNIT)
8. 응답 증명(attest) (OFFLINE SIGNING UNIT); SD 응답이 운영자에게 돌아옴
9. 올리기 · 검증 · broadcast (OPERATOR → PLATFORM)

DFNS platform: 정책 평가, 거버넌스 승인과 검증
고객 환경: 운영자, 오프라인 서명 장치, HSM
SD 카드 운반이 air gap을 건너는 유일한 통로입니다.

<!-- Page 53 — 머리말: [Customer] / PROPOSED CUSTODY CONTROL. 인쇄 쪽 번호 없음 -->

## 대사(reconciliation) 조건이 완충 유동성을 제한한다(reconciliation gates)

각 tranche는 서명된 대사 증명이 유효한 동안 양방향으로 남습니다.

그림(왼쪽에서 오른쪽):
- 은행 또는 승인된 증명자 — 주기마다 온체인에 서명된 명세 (Buffer tranches 위)
- Hot funds — 온라인 서명 · 운영 유동성 — 허용된 Treshhold(원문 철자)를 기준으로 일상 고객 흐름에 사용 가능
- (Hot funds ↔ Buffer tranches) 양방향
- Buffer tranches — tranche마다 온체인 상태와 마지막 대사
  - 유효한 증명 — 양방향 이동 허용
  - 대사 기한 놓침 — cold 목적지만 허용
- (Buffer tranches → Cold custody) cold만
- Cold custody — 지정 주소 · 키는 오프라인 보관 — 고객이 수탁 하드웨어를 운영

대사를 놓치면 tranche가 cold 목적지로 제한되어 쓸 수 있는 완충 유동성이 줄어듭니다.

<!-- Page 54 (인쇄 53) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03.2 Data integrity layer

<!-- Page 55 (인쇄 54) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

CUSTODY SECURITY

## 세 사고, 세 가지 수탁 실패 방식

트랜잭션 승인, 서명 권한, 키 생성의 실패에 대한 DFNS 분석.

| Bybit / Safe | Bitget | Coldcard |
|---|---|---|
| 2025년 2월 21일 | 2026년 9월 24일 | 2026년 7월 30일 / 최초 탈취 |
| 약 $1.5B | 약 $387.5M | 약 1,600 BTC |
| DFNS 분석상 ETH 탈취 | hot·warm 지갑 유출 | 8월 초까지 보고된 합계 |
| **승인 인터페이스 침해** | **위조된 지시, 유효한 서명** | **키 생성 시 약한 난수** |
| 악성 Safe 인터페이스 코드가 지갑 로직을 바꾸는 트랜잭션을 위장했습니다. 권한 있는 서명자가 이를 승인해 공격자에게 통제권을 넘겼습니다. | 공격자가 출금 서버를 장악하고 위험 통제 파라미터를 위조했습니다. 정상 서명 서비스가 이체를 서명했습니다. 키 탈취는 발견되지 않았습니다. | 펌웨어 빌드 오류로 seed 생성이 예측 가능한 소프트웨어 생성기로 연결됐습니다. 공격자는 피해자 기기에 접근하지 않고 키를 재구성했습니다. |

[Customer] 통제 초점: intent를 검증하고, 서명 권한을 독립적으로 확인하고, 키 생성을 감사합니다.

출처: DFNS — The Bybit / Safe Hack; The Bitget Hack; The Coldcard Hack. 링크와 단서는 발표자 노트에.

<!-- Page 56 (인쇄 55) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

SECURITY POSTURE

## 안전한 키도 악의적 지시에 서명할 수 있다

2026년에만 북한(DPRK) 연계로 의심되는 공격에서 $1B 이상이 탈취됐습니다.¹

**2025 공격 유형별 손실²**

그림(도넛 그래프, 가운데 76%):
- Infrastructure 76%
- Code exploit 12%
- Protocol attack 9%
- Unknown 2%
- Other 0.4%

인프라 공격으로 $2.2B 손실

**BITGET / 2026년 9월 24일³**

$388M 손실. 개인 키는 침해되지 않음.

그림: 탈취된 자격 증명 + 정책 무결성 부재 → 위조된 출금 → 지갑이 서명하고 이체

여러 사고에 걸쳐, 사회공학과 침해된 접근이 승인과 signer로 보내는 데이터를 오염시킬 수 있습니다.²
MPC / HSM은 키를 보호합니다. 무엇이 서명되는지, 정책이 바뀌었는지도 독립된 통제가 검증해야 합니다.

AI가 위험을 키운다 — 더 빨라진 피싱과 침입이 연결된 시스템에 대한 압박을 키웁니다.⁴ 온라인 노출을 줄이고 핵심 서명 인프라를 격리하십시오.

DFNS는 디지털 자산 보안과 zero-trust 모델에 관한 JFSA 연구에 참여합니다.

출처: ¹ Elliptic, 2026년 9월 25일. ² TRM 2026 보고서 / JFSA 초안(2025 데이터; 반올림). ³ Bitget, 2026년 9월 30일. ⁴ UK NCSC.

<!-- Page 57 (인쇄 56) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## 암호화와 백엔드 검사로는 부족한 이유

침해된 백엔드는 지갑 키가 안전한 상태에서도 정당한 접근을 악용할 수 있습니다.

| 1 백엔드 침해 | 2 신뢰된 입력 변경 | 3 서명 요청 |
|---|---|---|
| 애플리케이션 또는 특권 데이터베이스 접근을 얻습니다. | 자격 증명을 주입하거나 권한·정책 데이터를 조작합니다. | 지갑 키를 빼내지 않고 서명 요청을 제출합니다. |
| **데이터베이스 암호화** — 기밀성을 보호 | **인증된 정책** — 통제 설계를 평가 | **백엔드 검증** — 애플리케이션 안의 검사 |
| 정당한 애플리케이션 접근은 여전히 데이터를 읽고 바꿀 수 있습니다. | 인증은 각 실시간 요청이 규칙을 따랐음을 증명하지 않습니다. | 침해된 검증기는 검사를 우회하거나 거짓 "통과"를 돌려줄 수 있습니다. |

침해된 시스템이 준 "verified" 표시는 권한 부여의 독립된 증명이 아닙니다.

<!-- Page 58 (인쇄 57) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## 신원과 서명된 intent의 독립 검증

은행이 운영하는 Governance Engine이 서명 전에 지원되는 승인 증거를 검증합니다.

| 01 | 02 | 03 |
|---|---|---|
| **통제된 신원 검증** | **서명된 intent 검증** | **키 사용 승인** |
| 은행이 보유한 engine이 사용자·자격 증명 증명을 자신의 서명된 Merkle root와 대조합니다. | 서명된 API intent, 자격 증명, 권한을 통제된 기록과 대조합니다. | 서명은 지원되는 거버넌스 검사와 합의된 승인 흐름을 따릅니다. |

독립된 정책 / 승인 검증과 정확한 트랜잭션 해시 묶기는 로드맵에 남아 있습니다.

<!-- Page 59 (인쇄 58) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## 통제된 신원의 데이터 무결성

백엔드 정책은 규칙을 강제합니다. Governance Engine은 지원되는 신원, 권한, 서명된 intent 증거를 검증합니다.

그림(왼쪽에서 오른쪽):
- PLATFORM DATA
  - 사용자와 자격 증명
  - 권한과 서명된 API intent
  - 정책 / 트랜잭션 해시 검사: 로드맵
  - 공격 경로 — 데이터베이스에 신원을 주입하거나 자격 증명을 변경.
- (화살표) 증명 + 서명된 intent
- BANK-HELD ENGINE — 신뢰된 서명 root
  - DFNS Governance Signer로 통제된 신원과 암호 증명을 검증.
  - Merkle tree의 어떤 불일치도 거부.
- (화살표) Engine 서명
- SIGNER — HSM / MPC
  - 지갑 키를 쓰기 전에 engine의 서명을 검증.

<!-- Page 60 (인쇄 59) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## Merkle proof는 서명된 root에 대해 데이터를 검증한다

engine은 기록과 proof로 root를 다시 계산합니다. 불일치하면 작업을 거부합니다.

그림(Merkle 나무, 위에서 아래로):
- root — engine이 서명 · 신뢰된 기준점
- n0 · n1
- h0 · h1 · h2 · h3
- L1 · L2 · L3 · L4 · L5 · L6 · L7 · L8 (L3: 대상 leaf)
- 범례: root까지 다시 계산한 경로 · 제공된 inclusion proof · 나머지 나무는 필요 없음

경로를 따라간 형제 해시가 서명된 root를 다시 도출합니다. 불일치하면 작업을 거부합니다.

<!-- Page 61 (인쇄 60) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY. 본문 상자는 이미지(pdftotext로 제목만 나옴), 렌더한 그림에서 글자를 옮김 -->

PRE-TRANSACTION COMPLIANCE

## broadcast 전 트랜잭션 검사

검사와 validation gate는 트랜잭션이 되돌릴 수 없게 되기 전에 작동합니다.

**서명 전 검사**
Chainalysis, Elliptic, Sumsub, Global Ledger, 또는 Scorechain을 통한 AML/KYT를, 정산 뒤 조사가 아니라 서명 전에 평가합니다.

**Travel Rule 내장**
송금인·수취인 데이터를 이체 흐름의 일부로 Notabene 및 파트너를 통해 교환합니다.

**Validation gates**
고객 자체 시스템이나 제3자가 트랜잭션이 생기기 전에 거부할 수 있는 독립된 서명 전 검문점.

**암호 감사 기록**
모든 요청, 승인, 서명을 변조 확인이 가능한 기록으로 남깁니다; 내보내기 가능, 검증 가능, 규제 기관이 읽을 수 있음.

<!-- Page 62 (인쇄 61) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY. 본문 상자는 이미지, 렌더한 그림에서 글자를 옮김 -->

COMPLIANCE CONTROLS

## 트랜잭션이 서명되기 전의 컴플라이언스 통제

트랜잭션 수명 주기 안의 검사, Travel Rule 데이터, 감사 기록, 복원력.

**01 움직이면 안 되는 것을 멈춘다**
제재·사기 검사가 서명 전 정책 조건으로 실행됩니다. 표시되었거나 승인되지 않은 트랜잭션은 체인에 닿지 않습니다.
PROOF Policy engine · Governance engine · KYT screening

**02 흐름 안의 AML 데이터**
송금인·수취인 데이터가 Transfer of Funds Regulation 요건에 따라 payload 안에 담겨 이동합니다.
PROOF Travel Rule data screening

**03 감사인에게 증명을 건넨다**
모든 동작이 변조 확인 가능하고 내보낼 수 있는 로그에 기록되며, attestation은 설정한 정책이 실행되었음을 보여 줍니다. 스크린샷이 아닌, 인정되는 증거.
PROOF Audit Logs · Attestations · Exportable to your SIEM

**04 복원력과 이탈에 관한 DORA**
active-active 연속성, 지역 이중화, 규제 기관이 요구하는 곳에서는 데이터 자체 호스팅, 그리고 이탈이 내장되어 있어 단일 벤더에 묶이지 않습니다.
PROOF On-premise deployments · Code escrow · Backups & DRP

<!-- Page 63 (인쇄 62) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03.3 Application layer

<!-- Page 64 (인쇄 63) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

DEPLOYMENT OPTIONS

## 후보 애플리케이션 호스팅 두 안

Full on-premises가 기준안입니다. Dedicated AWS Korea는 검토용 대안입니다.

**Application Layer API 서비스(단순화)**

| Identity & access | Operations | Policy & blockchain | Events & interfaces |
|---|---|---|---|
| Authentication<br>Organizations & users<br>Admin<br>Data & Databases | Wallets, transfers & broadcast<br>Signer coordination<br>Tokenization, Yield 등 | Approval & compliance rules<br>Blockchain integrations<br>Indexing & finalization | Webhooks · market data<br>Metrics & audit visibility<br>User & operator dashboards |

**Dedicated AWS Korea**
격리된 한국 리전 배치.
플랫폼 운영자와 지원 모델을 합의합니다.
[Customer] 승인을 조건으로 한 대안.

**[Customer] 호스팅**
[Customer]의 한국 환경 안의 전체 플랫폼.
은행이 운영합니다. DFNS는 소프트웨어 업데이트를 공급합니다.
DFNS는 서명된 릴리스, 지원, Terraform + Helm 배포 도구를 공급합니다.

Shared SaaS는 계정 요청 범위 밖입니다. 한국 내 보관(residency)은 비공개 데이터, 백업, 합의된 지원 접근을 포함합니다.

출처: DFNS On-Premise Deployment Overview, v1.0 (2026년 9월), 01–03, 05, 09절.

<!-- Page 65 (인쇄 64) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

CUSTOMER-HOSTED DEPLOYMENT

## 제품화된, 반복 가능한 온프레미스 배치

문서화된 kit는 은행 소유 AWS 계정을 대상으로 합니다. 물리 데이터센터와 다른 클라우드는 범위를 정한 납품이 필요합니다.

| DFNS 방식 | 다른 솔루션: 과거에 실패한 방식 |
|---|---|
| **+ 바로 배포 가능** — 서명된 Docker 이미지, Helm chart, Terraform 배포 도구. | **- 과거의 소스 코드 fork 모델** — 고객이 소스 코드를 받아 자체 fork를 패키징·연동·배포해야 했습니다. |
| **+ 반복 가능한 배포** — 이미 여러 배치에서 쓰인 표준 패키지. | **- 배포와 유지 관리가 어려움** — 맞춤 변경이 유지 관리 일을 늘리고 배포를 깨뜨릴 위험이 있었으며 비쌉니다. |
| **+ 유지 관리되는 단일 제품** — 고객 fork 없음. DFNS가 버전 관리된 업데이트와 운영 runbook을 공급합니다. | **- 어려운 업그레이드와 비싼 지원** — 업데이트에 코드 병합, 충돌 해결, 회귀 시험이 필요했습니다. |

| 더 낮은 비용 | 더 빠른 출시 | 더 쉬운 업그레이드 |
|---|---|---|
| 맞춤 엔지니어링과 지속적 유지 관리가 적음. | 반복 가능한 배포 패키지를 재사용. | fork를 유지하지 않고 DFNS 릴리스를 적용. |

<!-- Page 66 (인쇄 65) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

구현

## 1단계: 온프레미스 구현 계획과 배치

은행이 호스팅하는 스테이블코인 지갑 파일럿의 범위와 인도 시기를 합의한다

| | | |
|---|---|---|
| 01 | 솔루션 설계 | 스테이블코인, 옴니버스 지갑, 한국 호스팅 범위 |
| 02 | 배치와 연동 | 모바일 앱, 은행 원장, 컴플라이언스·서명 연동 |
| 03 | 시험과 준비 | 대사, 보안, 복구, 운영자 인수 시험 |
| 04 | 운영 전환과 인계 | 운영 승인, 통제된 출시, 운영 인계 |

시기는 합의된 범위, 인프라 준비 상태, 인수 기준에 따른다.

<!-- Page 67 (인쇄 66) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

운영 / 온프레미스 플랫폼

## 2단계: DFNS는 소프트웨어를 유지보수한다. [Customer]는 플랫폼을 운영한다

[Customer]는 접근 권한과, 소프트웨어를 자체 운영 환경으로 올리는 일을 통제한다.

**DFNS**
릴리스, 배치 자료, runbook, 합의된 엔지니어링 지원.

**[Customer]**
운영 환경 접근, 인프라, 운영자, 모니터링, 연속성 절차.

<!-- 그림: 다섯 단계 흐름 -->
1. 01 수령 — 서명된 릴리스
2. 02 검증 — 무결성 검사
3. 03 시험 — [Customer] 스테이징
4. 04 승인 — 변경 통제
5. 05 반영 — 롤백 준비

<!-- Page 68 (인쇄 67) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

업무 연속성

## 3단계: 연속성, 복구, 종료

[Customer] 계약을 위한 제안 사항

| | |
|---|---|
| 지속 운영 | [Customer]가 문서화된 runbook과 업무 연속성 절차로 플랫폼을 운영한다. |
| 소스 코드 escrow | 계약으로 정한 공개 조건에 따라 소스 코드와 합의된 자료에 접근한다. |
| 복구 시험 | 플랫폼과 키 복구 자료를 백업한다. 복원과 서명을 예행 연습한다. |
| 종료와 정리 | 데이터 이동성, 지원되는 복구 자료, 합의된 전환 지원. |

범위, 공개 조건, 전환 조건은 [Customer]와 합의한다.

<!-- Page 69 (인쇄 68) — 머리말: 04 ORGANIZATIONS & SEGREGATION · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 04 [Customer] 안의 조직과 통제

<!-- Page 70 (인쇄 69) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

[Customer] / 멀티 테넌트 모델

## 전용 [Customer] 플랫폼 안의 분리된 통제

한국 호스팅 인프라와 옴니버스 수탁을 위한 예시 조직 모델.

| | |
|---|---|
| 하나의 은행 보안 기준 | [Customer]가 자체 전용 환경의 보안 기준을 정한다. 분리된 조직들이 같은 DFNS 플랫폼을 재사용할 수 있다. |
| 분리된 권한과 키 재료 | 운영 목적마다 사용자, 지갑, 정책, 승인을 설정한다. 고객 권리는 은행의 공식 원장에 둔다. |
| 분리된 운영 목적 | 리테일 수탁, 자금(treasury), 시험은 서로 다른 조직을 쓸 수 있다. 배분은 예시 설계 선택이며 [Customer]와 합의한다. |

논리 조직들은 은행 전용 애플리케이션 서비스를 함께 쓴다. 이는 공유 SaaS나 리테일 고객마다 별도 온체인 지갑을 뜻하지 않는다.

<!-- Page 71 (인쇄 70) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

테넌트와 조직 모델

## 하나의 은행 테넌트와 분리된 운영 조직들

전용 환경 안의 예시 배분. 최종 조직·키 모델은 설계 중에 합의한다.

<!-- 그림: 테넌트 아래 조직 네 개와 서명 호스트 -->
- TENANT: [Customer] — 상업적 묶음. 이 단계에는 지갑 키가 없다.
- ORGANIZATION 01 — 수탁 — 은행이 통제하는 옴니버스 지갑
- ORGANIZATION 02 — 자금 운영 — 은행 소유 자산
  - (01·02 공통) 한국 내 [Customer] signer 호스팅 — 조직마다 분리된 지갑 키 재료
  - (01에서 점선) 필요한 곳에 콜드 HSM
- ORGANIZATION 03 — B2B 고객 — B2B가 통제하는 운영
  - 콜드 signer 호스트 — [Customer] / 고객
- ORGANIZATION 04 — 시험 — 비운영 자산만
  - MPC signer 호스트 — 격리된 비운영 구성

조직은 통제를 분리한다. 고객 권리는 은행 원장에 남는다.

<!-- Page 72 (인쇄 71) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

테넌트와 조직 모델

## 테넌트와 조직 모델

| | |
|---|---|
| 테넌트 | 조직과 테넌트 사용자를 통제하는 최상위 기준. 조직을 만들고 지우며, 테넌트 수준에서 쓸 수 있는 조직 설정을 바꾼다. |
| 조직 | vault, 지갑, 사용자, 정책을 위한 분리된 환경. 조직끼리는 독립적이다. 사용자는 여러 조직에 초대되거나 완전히 분리되어 운영할 수 있다. |
| 권한 | 사용자가 할 수 있는 일에 대한 역할 기반 제한. |
| 정책 | 거래 요청을 통제하고 실행 전에 한도와 다중 서명 요건을 강제하는 규칙. 조직을 바꾸는 다른 행위도 보호할 수 있다. |

<!-- Page 73 (인쇄 72) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

테넌트와 조직 모델

## 조직마다 자체 규칙과 거버넌스를 가진다

분리된 사용자, 역할, 통제. 이 플랫폼 기능 그림에 나열된 연동이 모두 파일럿에 들어간다는 뜻은 아니다.

<!-- 그림: 조직 구성 요소 -->
- Users — AuthN / Credentials
- Roles — AuthZ / Permissions
- Policies — Rules / Validations
- Address Book
- Wallets — Vaults · Lock
- Transactions
- Indexer
- Webhooks
- Integrations: KYT Compliance · Staking · Travel Rules · Bridging/Gateway · BYOV · Exchange/OEMS · Market Data · OIDC · Stablecoin Yield · BYO Smart Contract · Payouts · Wallet Connect
- Key Management System (Key Store)

<!-- Page 74 (인쇄 76) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

멀티 테넌시 / 요약

## [Customer] 지갑 서비스를 위한 하나의 전용 플랫폼

공유 은행 인프라가 운영 수탁, 자금, 시험의 통제 분리를 지원한다.

<!-- 그림: 테넌트 하나와 세 가지 용도 -->
- TENANT: [Customer] — 공유 DFNS 플랫폼 하나 — API 스택과 애플리케이션 계층 · 은행 보안 기준
  - 스테이블코인 수탁·결제 운영 — 모바일 지갑, 옴니버스 보유분, 은행 원장 대사
  - 자금과 유동성 — 분리된 은행 자산, 자금 조달, mint / burn 업무 로직
  - 시험과 운영 준비 — 격리된 시험 자산, 복구 훈련, 인수 증거

**한국 호스팅 은행 환경 안의 분리된 통제**
조직마다 자체 사용자, 데이터, 정책, 지갑 키를 가진다.

<!-- Page 75 (인쇄 77) — 머리말: 05 SECURITY & TRUST · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 05 보안과 신뢰

<!-- Page 76 (인쇄 78) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다 -->

다층 방어

## 운영 모델 전반의 다층 방어

신원, 권한, 키, 복구에 대한 서로 다른 통제.

| | | |
|---|---|---|
| 신원 | 모든 사람 승인은 기기 secure element에 봉인된 키의 서명이며, 피싱에 강하고 부인할 수 없고 절대 반출되지 않는다. | 제거된 위험: 도난된 자격 증명 |
| 권한 | 모든 행위는 무엇이든 일어나기 전에 정책을 통과한다: 역할, 한도, 정족수, 직무 분리, 허용 목록, 검사. | 제거된 위험: 악의적 내부자 |
| 키 | 키는 결코 전부 노출되지 않는다. 클라우드에 걸친 MPC, 필요한 곳에 HSM과 TEE, 환경마다 나눈 자격 증명과 접근. | 제거된 위험: 침해된 서버 |
| 복구 | 다층 백업, 오프라인 복구, 제3자 재해 복구, 코드 escrow, break-glass 반출. | 제거된 위험: DFNS 자체에 대한 의존 |

<!-- Page 77 (인쇄 79) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다 -->

제로 트러스트

## 모든 권한 경계에 걸친 제로 트러스트

요청, 승인, 서명은 암호학적 증거를 지닌다.

| | |
|---|---|
| 모든 요청은 서명된다 | 세션 쿠키가 없다. passkey가 출발지에서 행위마다 서명하므로, 트래픽을 가로채도 공격자는 아무것도 얻지 못한다. |
| 모든 승인은 증명이다 | 정족수 결정은 암호학적 산출물로 확정되고 검증 가능하며, 관리자가 고칠 수 있는 DB 행이 아니다. |
| 어떤 키도 노출되지 않는다 | 키 재료는 조각으로 생성되어 계속 조각으로 남는다. 어떤 기계에서도 완전한 키가 존재해 훔칠 수 있는 순간은 없다. |
| 서명자는 아무도 믿지 않는다 | 서명 계층이 의도의 전체 사슬을 독립적으로 다시 검증한다. 애플리케이션 계층이 완전히 침해되어도 서명할 수 없다. |
| DFNS도 위협 모델 안에 있다 | 시스템은 우리가 고객 자산을 옮길 수 없도록 설계되었다. 우리 직원도 다른 모든 사람과 같은 시험대(gauntlet)를 거친다. |

THIBAULT DE LACHÈZE-MUREL, CISO, DFNS
"우리는 언젠가 우리가 믿는 누군가 — 직원, 벤더, 심지어 우리 자신 — 가 공격자가 될 것이라고 가정하고 DFNS를 만들었다. 모든 것은 그 가정에서 나온다."

<!-- Page 78 (인쇄 80) — 머리말: 05 SECURITY & TRUST. 이미지 쪽이라 pdftotext로 글자가 나오지 않아 렌더해 옮겼다 -->

최신 기술

## 우리는 암호를 직접 쓴다. 그리고 공개한다.

대부분의 벤더는 암호 기술을 라이선스로 들여오거나, 닫아 두고 블랙박스를 믿으라고 한다.
DFNS는 자체 연구소를 운영하고 그 결과를 공개한다. 기관 규모에서 믿을 만한 암호는 공개된 암호뿐이다.

| | |
|---|---|
| 자체 프로토콜 | DFNS가 만든 MPC 구현(CGGMP24, FROST), 오픈소스, 동료 검토, 독립 감사, 그리고 특허 출원 중인 프로토콜 작업(KU25). |
| 양자 내성, 지금 진행 중 | 양자 내성 threshold 서명에 대한 연구를 진행 중이며, 오늘 만든 키가 2031년의 암호 환경에서도 살아남도록 한다. |
| 제품만이 아니라 표준 | W3C(WebAuthn), NIST, LF Decentralized Trust, MPC Alliance의 기여자로서, 업계가 따르는 규칙을 함께 쓴다. |
| 모든 곡선, 모든 체인 | ECDSA, EdDSA, Schnorr, STARK — 어떤 체인도 구조적으로 닿지 못하는 일이 없게 하는 암호 민첩성. |

TEAM — Dr. Jonathan Katz, Dr. Nigel Smart, Dr. Antoine Urban, Dr. Chelsea Komlo, Denis Varlakov, Nikita Sorokovikov 외

<!-- Page 79 (인쇄 81) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다(로고는 글자로 적음) -->

보증

## 감사, 인증, 보험

인증, 독립 검토, 보험이 서로 보완하는 증거가 된다.

| | |
|---|---|
| 인증 | SOC 2 Type I & II · ISO 27001 · ISO 27017 · ISO 27018, MSECB·KPMG·Deloitte 감사. (로고: AICPA SOC, ISO 인증 마크 3개, KPMG, Deloitte., MSECB) |
| 감사·공개 | Halborn, Kudelski, Quarkslab, NCC Group, IBM의 지속적인 침투 시험과 검토. (로고: Kudelski Security, Quarkslab, nccgroup, IBM, Halborn) |
| 보험 | 범죄, 사이버, E&O에 걸친 연간 1,500만 달러 보장, Beazley와 Munich Re 인수. (로고: beazley, Munich RE) |

진행 중 — CCSS Level 3 · ISO 22301 · SOC 1 · ISAE 3000

<!-- Page 80 (인쇄 82) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다 -->

업무 연속성

## 설계부터 연속성, 복구, 종료

지역 단위 복원력, 복구, escrow, 지원되는 종료 방식.

| | |
|---|---|
| 한 지역이 장애 나면 | active-active 배치, 지리적 이중화, 여러 제공자 노드 장애 조치. 2022년부터 99.997%의 과거 가동률이 그 증거다. |
| 데이터를 잃으면 | 다층 백업과 복구: 오프라인 저장, 제3자 재해 복구, 고객이 통제하는 자체 호스팅 가능 백업. |
| DFNS가 사라지면 | DFNS가 파산할 경우 소프트웨어와 플랫폼 운영 자금을 확보할 수 있도록 선불 금융 escrow와 코드 escrow. |
| 떠나기로 하면 | 키 반출 또는 PKCS#11을 통한 break-glass. 키는 언제나 고객 것이었다. 떠나는 것은 협상이 아니라 절차다. |

규제 — EU의 MICA와 DORA 체계는 벤더 종료 계획을 법적 요건으로 만들었다. DFNS는 떠날 수 있도록 설계되었고, 바로 그 점이 맡기기에 안전한 이유다.

<!-- Page 81 (인쇄 83) — 머리말: 06 PROPOSED [Customer] ARCHITECTURE · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 06 [Customer] 제안 아키텍처

<!-- Page 82 (인쇄 86) — 머리말: 06 PROPOSED [Customer] ARCHITECTURE -->

기술 참조 / 전체 플랫폼

## [Customer]를 위한 전체 온프레미스 기준안

애플리케이션 서비스, 비공개 운영 데이터, 거버넌스, 서명이 은행의 한국 환경에서 돈다.

<!-- 그림: [Customer] ENVIRONMENT / KOREA 안의 구성(위 세 상자 → 제어 영역 → 아래 두 상자) -->
- [CUSTOMER] ENVIRONMENT / KOREA
  - [Customer] 애플리케이션 — 서명된 API 요청
  - [Customer] 운영자 — 비공개 관리 접근
  - [Customer] 연동 — 원장, 신원, SIEM, 노드
  - DFNS control plane — 인증, 지갑, 정책, 서명 조율, 체인 연동, 인덱싱, 이벤트
  - 플랫폼과 데이터 — PostgreSQL, Kafka, Redis, Vault 또는 AWS secrets
  - 서명 계층 — MPC 참여자 또는 HSM proxy와 driver

인프라, 플랫폼, 제품, 서명 범위는 승인된 한국 호스팅 대상에 맞춰 합의한다.

<!-- Page 83 (인쇄 87) — 머리말: 06 PROPOSED [Customer] ARCHITECTURE. 그림 쪽, 글자를 번호 순서대로 옮겼다(로고는 [Customer]) -->

<!-- 그림: 전체 구성 -->
- [Customer] · 전용 관리 테넌트 하나 — 예시 조직 · 은행 API, 웹 콘솔, SSO — (조직 표시) Treasury · Testing
- [CUSTOMER] ENVIRONMENT / KOREA — 전용 은행 환경 · 은행 보유 키 · DFNS 소프트웨어와 지원
  1. 선택형 연결 계층 · MPC — 토폴로지와 사이트는 합의
     - 은행 사이트 1 — TEE(Nitro 또는 TDX) 안의 MPC signer
     - 은행 사이트 2 — TEE 안의 MPC signer
  2. 거버넌스와 무결성 — 연결 서명 통제
     - Governance Engine — 통제 대상 데이터를 검증하고 신뢰 상태에 서명
     - Governance key store — 은행 보유 엔진 키, HSM 기반 참조
     - Validation Gate — 지갑 키 사용 전에 엔진 서명을 검증
     - 신원과 권한은 지금 · 정책 / 거래 해시 검사는 로드맵으로 남음
- 4. DEDICATED PLATFORM / KOREA — control plane · 합의된 은행 승인 운영자
  - 지갑, API, 웹 콘솔 — SSO와 역할 기반 접근
  - 인증, 권한, 정책 — 거버넌스 큐와 proxy
  - 인덱싱과 블록체인 노드 — 선택한 스테이블코인과 승인된 네트워크
  - 은행 서비스 연동 — 유동성과 mint / burn 업무 로직
  - 거래 내역 · 이벤트 · 감사 로그
- 물리적 에어갭 — 통제된 매체만 · 실시간 네트워크 세션 없음
  - 서명된 batch(아래로) · 서명 + attestation(위로) — 비활성 매체가 요청과 결과를 나른다
- 3. DFNS 에어갭 콜드 계층 — 은행 운영 · 은행 보유 키 — batch를 검증하고 오프라인으로 서명
  - 은행 콜드 사이트 1 — Linux 또는 macOS 워크스테이션 + HSM — Yubico · Thales · Securosys
  - 은행 콜드 사이트 2 — Linux 또는 macOS 워크스테이션 + HSM — Yubico · Thales · Securosys
- 범례: 은행 환경 · 은행 통제 / 전용 플랫폼 · 합의된 운영자 / (점선) 콜드 사이트, HSM 모델, 운영 범위는 확인 필요

<!-- 원문 그림의 "DEDICATED PLATFORM / KOREA" 뒤 번호 4는 원 번호 표시가 제목에 겹친 것이다(pdftotext 출력 "KOREA4"). -->

<!-- Page 84 (인쇄 88) — 머리말: 07 COMMERCIALS & DELIVERY · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 07 가격, 인도, 다음 단계

<!-- Page 85 (인쇄 89) — 머리말: 07 COMMERCIALS & DELIVERY -->

상업 조건 / 확인할 범위

## [Customer]를 위한 고정 연간 소프트웨어 요금

참고용 연간 소프트웨어 가격이며, 배치, 용량, 현재 상업 견적에 따라 달라진다.

[CUSTOMER] 상업 기준안

**연 250,000달러부터**
고정 연간 소프트웨어 가격.
AUM이나 basis-point 요금 없음.
선택한 배치 범위를 확인.

<!-- 그림: 선 그래프 -->
- 제목: 연간 소프트웨어 요금 / 예시 비교
- 가로축: 사용량 증가
- 오르는 선: Other Wallets
- 평평한 선: DFNS

인프라, HSM, 구현, 지원 범위, 제3자 비용은 최종 제안서에서 항목별로 적어야 한다.

<!-- Page 86 (인쇄 90) — 머리말: 07 COMMERCIALS & DELIVERY -->

다음 단계 / 공동 솔루션 설계

## [Customer] 아키텍처 검토와 가격을 위한 결정 사항

책임과 운영 인수 기준이 분명한 한국 호스팅 스테이블코인 지갑 범위를 확정한다.

| | |
|---|---|
| 배치 | 전체 온프레미스 또는 전용 AWS Korea를 확정. 데이터, 백업, 지원 접근 경계를 합의. |
| 서명과 통제 | MPC / HSM, 핫 / 콜드 배분, 키 소유를 합의. 승인, 복구, 오프라인 의식(ceremony)을 확정. |
| 수탁 연동 | 스테이블코인과 체인을 선택. 옴니버스 모델, 고객 원장, 유동성 흐름, 대사를 대응. |
| 운영과 상업 조건 | 파일럿 인수, 법적 범위, 필요한 승인을 확정. 소프트웨어, 인프라, 서비스, 지원을 항목별로. |

<!-- Page 87 (인쇄 91) — 머리말: 07 COMMERCIALS & DELIVERY -->

구현 / 인도 방식

## DFNS와 직접 또는 파트너를 통해 구현

[Customer]는 누가 인도를 이끌지 고를 수 있다. 두 방식 모두 DFNS가 플랫폼과 제품 지원을 제공한다.

**DFNS와 직접** ([Customer] — DFNS)
- DFNS가 합의된 구현을 이끈다
- 아키텍처, 배치, 연동
- 고객 팀과 함께 시험과 go-live

**DFNS 파트너와 함께** ([Customer] — Partner — DFNS)
- 파트너가 구현과 연동을 이끈다
- 맞춤 워크플로와 은행 시스템 연결
- DFNS는 기술·제품 전문성을 제공하고 공동 배치도 지원한다

**같은 DFNS 플랫폼과 지속적인 제품 지원**
소프트웨어 릴리스, 플랫폼 전문성, DFNS 엔지니어링 접근

<!-- Page 88 (인쇄 92) — 머리말: 07 COMMERCIALS & DELIVERY -->

공동 인도 / 제안 책임 · 예시

## 은행 소유, 구현, DFNS 제품 지원

모바일 지갑, 옴니버스 수탁, 한국 배치를 위한 인도 경로와 책임 표를 확정한다.

| | 설계 | 구축·연동 | 검증 | 운영 |
|---|---|---|---|---|
| [Customer] | 제품, 원장, 법적 범위 | 앱, 유동성, 은행 통제 | 인수와 go-live 승인 | 책임과 감독 |
| 구현 주관 | 솔루션·연동 설계 | 은행 어댑터와 배치 | 연동·대사 시험 | 합의된 플랫폼 운영 |
| DFNS | 플랫폼 아키텍처 | API, 소프트웨어, 엔지니어링 | 제품·복구 지원 | 릴리스와 제품 지원 |

첫 평가: 세 가지 인수 조건
1. 지갑 흐름 시험 완료
2. 옴니버스 보유분 대사 완료
3. 통제와 복구 인수

<!-- Page 89 (인쇄 93) — 머리말: 08 CLIENT REFERENCES · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 08 고객 사례

<!-- Page 90 (인쇄 94) — 머리말: 08 CLIENT REFERENCES. 고객사 로고는 [Reference customer]로 적었다 -->

고객 사례

## DFNS 인프라를 쓰는 주요 고객

은행, 결제, 엔터프라이즈 기술, 수탁에 걸친 배치 사례.

| 수탁사 | 은행 | 은행 | 엔터프라이즈 기술 | 네오뱅크 / 결제 제공자 | 은행 + 하위 수탁사 |
|---|---|---|---|---|---|
| [Reference customer] / [Reference customer] | 영국 Tier 1 은행 | 미국 Tier 1 은행 | [Reference customer] | [Reference customer] | [Reference customer] + 일본 메가뱅크 |
| 자체 구축 → DFNS 파트너 | 처음부터 파트너 | 파트너 전환 | 화이트 라벨 | 수탁사 전환 → DFNS 파트너 | 자체 구축 → DFNS 파트너 |

<!-- Page 91 (인쇄 95) — 머리말: 08 CLIENT REFERENCES -->

고객 사례 / 미국 Tier 1 은행

## 은행 전체에 하나의 디지털 자산 플랫폼

DFNS를 기술 제공자로 한 온프레미스 배치.

기술 제공자로서 DFNS와 파트너 · 온프레미스

**사용 사례**
은행의 모든 사업 부문과 부서를 위한 공유 디지털 자산 인프라.

**이 방식을 택한 이유**
공유 핵심 기술로 그룹 전체의 인프라 중복을 피하고 그룹 공통 보안 태세 하나를 유지한다.

**DFNS 지원 방식**
DFNS는 플랫폼, 거버넌스, MPC 서명을 제공한다. 은행은 자체 환경에서 스택을 운영하고 내부 팀에 공유 API로 접근을 준다.

**기술 스택** — 은행이 통제하는 private AWS, 온프레미스 배치
- 애플리케이션 / control plane — 공유 지갑 서비스, API, 워크플로
- Governance Engine — 거래 의도와 무결성 검증
- MPC 서명 — 비공개 서명 인프라 · AWS Nitro

핵심을 한 번 만든다. 사업 부문마다 재사용한다. 거버넌스와 서명은 은행이 통제한다.

<!-- Page 92 (인쇄 96) — 머리말: 08 CLIENT REFERENCES -->

고객 사례 / 영국 Tier 1 은행

## 두 사업 부문을 위한 하나의 핵심 플랫폼

DFNS를 기술 제공자로 한 온프레미스 배치.

기술 제공자로서 DFNS와 파트너 · 온프레미스

**사용 사례**
토큰 발행과 매수 / 매도 / 보유를 위한 하나의 플랫폼.

**이 방식을 택한 이유**
플랫폼, 거버넌스, 키 관리를 은행 인프라 안에 두면서 내부 지식과 기술 소유를 쌓는다.

**DFNS 지원 방식**
DFNS는 HSM 서명에 연결된 control plane과 Governance Engine을 공급한다. 은행 핵심 인프라 팀이 온프레미스에서 스택을 배치·운영한다.

**기술 스택** — 은행 소유 인프라
- 애플리케이션 / control plane — Private AWS · 공유 애플리케이션 서비스
- Governance Engine — 거래 의도와 무결성 검증
- HSM 서명 — 은행이 통제하는 키 관리와 서명

배치 하나가 은행 소유 인프라와 HSM 서명으로 두 사업 부문을 지원한다.

<!-- Page 93 (인쇄 97) — 머리말: 08 CLIENT REFERENCES -->

고객 사례

## [Reference customer]

DFNS 소프트웨어와 [Reference customer] 인프라를 결합한 온프레미스 화이트 라벨 배치.

DFNS 화이트 라벨 파트너 · DFNS 소프트웨어 + [Reference customer] 인프라 · 온프레미스

**사용 사례**
화이트 라벨 디지털 자산 플랫폼: DFNS 소프트웨어와 [Reference customer] 메인프레임 인프라.

**이 방식을 택한 이유**
[Reference customer] 인프라 위의 단일 제품으로 [Reference customer] 하드웨어 안에서 DFNS 디지털 자산 소프트웨어를 활용한다.

**DFNS 지원 방식**
DFNS는 SWIFT 연동을 포함해 [Reference customer]용 화이트 라벨 소프트웨어 플랫폼을 만들고 계속 개발한다.

**기술 스택** — [Reference customer] 메인프레임 인프라
- 100% DFNS 화이트 라벨 플랫폼 — DFNS가 만들고 계속 개발
- [Reference customer] 하드웨어 — 메인프레임 배치

[Reference customer]은 자체 인프라와 DFNS가 개발·발전시키는 화이트 라벨 소프트웨어 플랫폼을 결합한다.

<!-- Page 94 (인쇄 98) — 머리말: 08 CLIENT REFERENCES. 고객사 이름·로고는 [Reference customer]로 적었다 -->

고객 사례 · [Reference customer]

## [Reference customer]: 일본의 수탁과 하위 수탁

하이브리드 배치. Fireblocks와 자체 구축에서 독점 기술 파트너인 DFNS로 전환.

Fireblocks에서 DFNS로 전환 · 독점 기술 파트너 DFNS · 하이브리드

**사용 사례**
일본 메가뱅크를 위한 기업 수탁, 은행 하위 수탁, 발행.

**이 방식을 택한 이유**
자체 스택은 비용이 많이 들고, 곡선·체인 지원이 제한적이며, 확장되지 않았다.

**DFNS 지원 방식**
은행 현지 키는 일본에 배치되고 애플리케이션은 DFNS가 호스팅한다. [Reference customer]는 애플리케이션 계층을 일본에서 직접 호스팅할 계획이다.

**기술 스택** — [Reference customer] 테넌트 · 공유 애플리케이션
- 하이브리드: DFNS 호스팅 애플리케이션 — 이후: [Reference customer]가 호스팅·운영
  - 일본 은행 — 분리된 조직 — 은행 현지 키 계층 · 진정한 콜드 지갑
  - 향후 은행 조직 — 예시 확장 — 은행 현지 키 계층 · 진정한 콜드 지갑

진정한 콜드 지갑과 공유 애플리케이션 플랫폼 하나로 은행 하위 수탁과 발행을 확장한다.

<!-- Page 95 (인쇄 99) — 머리말: 08 CLIENT REFERENCES. 고객사 이름은 [Reference customer]로 적었다 -->

고객 사례

## 대규모 결제를 위한 모듈형 인프라

하이브리드 기술 파트너십. BitGo에서 DFNS로 전환.

BitGo에서 DFNS로 전환 · 기술 파트너십 · 하이브리드

**사용 사례**
모듈형 API를 통한 온체인 결제를 [Reference customer]의 Web2 엔진에 연동.

**이 방식을 택한 이유**
이전 수탁 제공자는 [Reference customer]의 홍콩 요구나 사용 사례 유연성을 맞추지 못했다. [Reference customer]는 제로 트러스트 보안 태세 안에서 현지 서명과 무결성 검사를 원했다.

**DFNS 지원 방식**
DFNS API가 Web2 백엔드에 연결된다. [Reference customer]가 Nitro 서명, 거버넌스, 검증을 현지에서 운영하고, DFNS가 control plane을 호스팅한다.

**기술 스택**
- DFNS 호스팅 control plane — 애플리케이션 호스팅을 자체로 옮길 선택지
- [Reference customer] 인프라
  - Governance Engine + Validation Gate — 현지 거래 검사와 데이터 무결성
  - MPC 서명 · AWS Nitro — [Reference customer] 통제 아래의 키와 서명

모듈형 API, 자체 라이선스, 서명과 거래 무결성의 직접 통제로 확장한다.

<!-- Page 96 (인쇄 100) — 머리말: 08 CLIENT REFERENCES. 고객사 이름·로고는 [Reference customer]로 적었다 -->

고객 사례 · [Reference customer]

## DFNS 플랫폼 위의 수탁과 재판매

하이브리드 기술 파트너십. Ripple에서 DFNS로 전환.

Ripple에서 DFNS로 전환 · 기술 파트너 · 하이브리드

**사용 사례**
수탁과 DFNS 재판매를 화이트 라벨 없이 [Reference customer] 자체 플랫폼에 연동.

**이 방식을 택한 이유**
맞춤 온프레미스 스택을 유지하려면 50명 이상으로 늘려야 했다. 그 운영 비용은 빠듯한 수탁 마진에 맞지 않았다.

**DFNS 지원 방식**
DFNS는 지갑 제품, 체인 연동, 지갑 애플리케이션 계층을 공급한다. [Reference customer]는 HSM을 온프레미스에서 운영한다.

**기술 스택**
- DFNS 호스팅 애플리케이션 계층 — control plane + 체인 연동 — [Reference customer] 엔진에 연동
- [Reference customer] 온프레미스
  - DFNS MPC — [Reference customer]가 운영
- 다음: 애플리케이션 계층을 온프레미스로 옮김

맞춤 플랫폼 유지에 드는 인력 부담 없이 수탁을 확장한다.

<!-- Page 97 (인쇄 101) — 머리말: 08 CLIENT REFERENCES. 고객사 이름은 [Reference customer]로 적었다 -->

이전과 상호 운용

## [Reference customer]: Metaco에서 점진적 이전

새 흐름에 DFNS를 더하고, 아키텍처가 검증되는 만큼 운영 물량을 옮긴다.

| | 01 초기 배치 | 02 병행 운영 | 03 목표 상태 |
|---|---|---|---|
| | Metaco가 유일한 플랫폼 | 새 흐름은 DFNS에서 시작 | DFNS가 주 플랫폼 |
| 운영 | [Reference customer] | [Reference customer] | [Reference customer] |
| Metaco | 흐름의 100% | 기존 흐름 | 잔여 / 정리 |
| DFNS | 배치 안 됨 | 새 체인 + 고객 | 주 플랫폼 |
| | 연동, runbook, 키 재료가 한 플랫폼에 몰린다. | 새 제품과 고객은 DFNS를 쓴다. 기존 Metaco 흐름은 그대로 둔다. | 운영 흐름을 하나씩 옮긴다. Metaco는 잔여 업무로 줄어든다. |

기존 스택 옆에 DFNS를 들인다. 한 번에 전환하지 않고 점진적으로 이전한다.

<!-- Page 98 (인쇄 102) — 머리말: 08 CLIENT REFERENCES. 이미지 쪽이라 pdftotext로 글자가 나오지 않아 렌더해 옮겼다. RUNNING ON DFNS 열의 고객사 로고는 [Reference customer]로 적었다 -->

사용 사례별

## 문제, 고객, 숫자

| 사용 사례 | 해결하는 문제 | DFNS 위에서 운영 | 증거 | 관점 |
|---|---|---|---|---|
| 대규모 스테이블코인 지급 | 글로벌 지급은 느리고 비싸다 | [Reference customer] | 전 세계 스테이블코인 물량의 약 1% | 더 빠르게 |
| 법정화폐 입출금 램프 | 암호자산 안팎으로 돈을 옮기기 | [Reference customer] | 글로벌 램프 운영 중 | 더 싸게 |
| 신흥시장 결제 레일 | 환거래 은행 공백 | [Reference customer] | Canton에서 Tradeweb과 거래 | 더 싸게 |
| 자기 수탁 리테일 뱅킹 | 리테일은 자기 키를 갖고 싶어 한다 | [Reference customer] | 사용자 1,000,000명 이상 | 더 포용적으로 |
| 디지털 자산 자산관리 플랫폼 | 자산관리 고객이 디지털 자산을 원한다 | [Reference customer] | 사용자 1,000,000명 이상 | 더 포용적으로 |
| 토큰화 MMF | 온체인 수익으로 투자자에게 닿기 | [Reference customer] | 2년 동안 20억 달러 이상 | 더 효율적으로 |
| 온체인 펀드 | 전통 펀드를 온체인으로 | [Reference customer] | Overnight Swap Fund(SAFO) 운영 중 | 더 효율적으로 |
| 토큰화 실물 자산 | 수익형 RWA 발행 | [Reference customer] | 2년 동안 21억 달러 | 더 효율적으로 |
| 토큰화 레포와 담보 | 느린 결제에 묶인 담보 | [Reference customer] | Canton에서 DTCC와 거래 | 더 효율적으로 |
| 여러 관할 은행 수탁 | 여러 규제 기관 아래 고객 응대 | [Reference customer] | EU, HK, UAE, SG 인가 | 더 효율적으로 |
| 주권 디지털 자산 플랫폼 | 주권 통제, 외국 SaaS 없음 | [Reference customer] | [Reference customer] 출시 | 더 효율적으로 |

<!-- Page 99 (인쇄 114) — 머리말: 09 VENDOR COMPARISON / WRAP-UP (뒤표지) -->

DFNS

# Onchain core banking

[Customer]를 위한 디지털 자산 인프라

dfns.co · contact@dfns.co
