# 기록 — 다른 담당자의 Dfns 질문과 회신 (제품·배포·cold tier)

> 2026-09-29 사용자에게서 전달받음. 원 발송일은 전달받지 못했다. Slack 짧은 회신에 이어 같은 날 서면 회신(PDF)이 왔다(아래).
> BCM 연동 문의(DQ-xx)와 별도 경로로 나간 질문이다. 질문 ID를 붙이지 않고, 우리 문의와의 대응만 적는다.
> Slack 짧은 회신은 일정·선택지 안내였다. 같은 날 온 서면 회신(아래)의 벤더 동작 사실은 `evidence.yaml`에 DFNS-ANS-01·DFNS-ANS-02·DFNS-ANS-03·DFNS-ANS-04·DFNS-ANS-05·DFNS-ANS-06·DFNS-ANS-07·DFNS-ANS-08·DFNS-ANS-09·DFNS-ANS-10·DFNS-ANS-11·DFNS-ANS-12(vendor-answer)로 등록됐다.

## 질문 원문 (발표 자료 "Open questions 2 / 2 — Questions for Dfns")

### Product and deployment

- Which on-premise release includes the Bulk Create Wallets endpoint? Can a bulk batch target an HSM keystore, or is HD derivation MPC-only?
- Is the Nitro Enclave signer deployment (v2.22.0) available in the full on-premise kit today, and what does it change in L1 sizing?
- Which Terraform root creates the AWS-Native IAM, KMS, and Secrets Manager resources?
- HSM path: key pre-generation throughput on Thales Luna, keystore backup and restore procedure, and the operational maturity you would attach to the v0.1.x driver
- Recommended DR shape for a single-region country (Seoul only); status of multi-region

### Cold tier, assurance, and support

- Scope and deliverables for an offline (air-gapped) cold tier on the HSM path, and how policy controls extend to it
- Validation gate on premise: supported configuration and how it coexists with policy-engine approvals
- External audit reports for the MPC protocols; roadmap dates for policy and limit tamper-evidence
- Production references where the control plane runs in the customer's account, and whether a reference call is possible
- Support coverage in KST, escalation path, release and advisory cadence, and how channel-partner access isolation is guaranteed

### Next steps (자료 원문)

> we will send a consolidated requirements note in October 2026 that includes these questions · a written response by mid-November lets us finish Phase 0 and the decision sheet in December · contract discussions would then start in January 2027 · dates in this deck are our planning baseline and will be revised together

## Dfns 회신 원문

> We'll cover all of the questions, the one that you have some optionality on is DR and how you want to handle DR. We do support Azure for some parts of the platform which does have a single zone deployment in Busan that can be paired with AWS Seoul 4 AZ. It's worth exploring the level of DR you would want, although it's a single AZ we could look at data backup or the ability to run services in a full DR scenario.
>
> For the cold tier architecture we should have a dedicated session with our Airgap team when you are fully available so we can understand the full requirements. There are many options and models we can support with Thales being your preferred vendor or other vendors if you're interested.

요지:
- 모든 질문에 답하겠다고 했다. 선택지가 있는 것은 DR뿐이다.
- 플랫폼 **일부**를 Azure에서 돌릴 수 있고, Azure 부산(단일 zone)을 AWS 서울(4 AZ)과 짝지을 수 있다. DR 수준(데이터 백업만, 또는 서비스 전체 DR)을 함께 정하자고 한다.
- cold tier는 Airgap 팀과 별도 세션을 연다. HSM은 Thales 외 다른 벤더도 가능하다.
- 서면 회신은 2026년 11월 중순, 계약 논의는 2027년 1월 시작이 계획 기준이다.

## 우리 문의(DQ-xx)와의 대응

| 다른 담당자 질문 | 우리 문의 | 관계 |
|---|---|---|
| Bulk Create Wallets 포함 release, HSM keystore 대상 가능 여부, HD의 MPC 전용 여부 | [DQ-17](wallet.md)(지갑 생성 응답 유실 시 복구), [DQ-21](onprem.md)(release별 명세) | 일부 겹침. 대량 생성 API가 있으면 DQ-17의 복구 방식이 바뀔 수 있다. HSM 경로의 HD는 온프렘 개요 자료(DFNS-ONPREM-09)가 쓸 수 없다고 했지만 서면 회신은 Thales HSM이 지원한다고 한다 — 회신(DFNS-ANS-03)·공개 변경 기록(DFNS-HSM-01)을 채택(DFNS-ONPREM-09는 개요의 기술로 고쳐 2026-11-06 conflict 해소) |
| Nitro Enclave signer, L1 sizing | — | 인프라 범위. BCM 문의 없음 |
| AWS-Native IAM·KMS·Secrets Manager를 만드는 Terraform root | [DQ-30](onprem.md) ①②(AWS-Native 배포 절차·비밀 관리) | 거의 같은 질문 |
| HSM(Thales Luna) 키 사전 생성·백업·복구, 드라이버 성숙도 | — | 지갑 키 계층. BCM 서비스 계정 키(DQ-12)와는 다른 키 |
| 단일 리전 국가의 DR 구성, 멀티 리전 | [DQ-31](onprem.md)(DR 전환 시 상태 연속성) | 이 회신을 계기로 추가. 우리 질문은 전환 뒤 멱등·웹훅·인덱서·서명의 연속성 |
| air-gapped cold tier와 정책 적용 | — | 후속(M5 이후) 범위 |
| validation gate와 policy-engine 승인의 공존 | [DQ-26](onprem.md)(governance engine 영향) | 일부 겹침 |
| MPC 감사 보고서, 정책·한도 tamper-evidence 로드맵 | [DQ-26](onprem.md) 로드맵 부분 | 일부 겹침 |
| 고객 계정에서 control plane을 운영하는 레퍼런스 | — | 계약 범위 |
| KST 지원, escalation, release·advisory 주기, 채널 파트너 접근 격리 | [DQ-21](onprem.md)(changelog) | release 주기 부분만 겹침 |

## 서면 회신 (2026-09-29, PDF 6쪽)

> [Dfns 서면 회신 v1.0](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) · [한글 번역본](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.ko.md) — 원본 PDF(6쪽, "Confidential, shared under NDA")를 원문 그대로 옮긴 마크다운이다. PDF는 저장소에 커밋하지 않는다. 덱 질문 10개에 답하고, 덱이 요청한 대로 온프렘 제품과 맞지 않는 계획 항목을 정정했다. 쪽 번호는 꼬리말의 인쇄 번호다.

| 질문 | 회신 요지 | 쪽 |
|---|---|---|
| Bulk Create Wallets·HSM·HD (DFNS-ANS-01·DFNS-ANS-02·DFNS-ANS-03) | 표준 API로 온프렘에 포함, application-tier 번들 **2.0.10 이상**(우리 목표 2.0.15는 해당). 다만 **권장은 wallet API로 키를 하나씩 만드는 것**(MPC·HSM 모두)이고 bulk는 선택. bulk는 `POST /wallets/bulk-create` → 202 + job, HD 파생 키를 master key당 최대 1,000,000개(EVM·Tron·Solana). HD는 MPC 전용이 아니며 Thales HSM이 지금 지원, Securosys는 예정 | p.02 |
| Nitro Enclave signer (DFNS-ANS-08) | 온프렘 제품에 포함(signer v2.22.0). 3-of-5의 서명 노드 5개가 각자 enclave에서 동작 — 애플리케이션 노드 그룹은 그대로, 서명 계층에 Nitro 가능 EC2 필요(arm64 기본). PCR8 attestation 기반 KMS 키와 Secrets Manager로 봉인하므로 **AWS-Native 백엔드가 필요** | p.02 |
| AWS-Native IAM·KMS·Secrets Manager의 Terraform root (DFNS-ANS-07·DFNS-ANS-06) | L1 substrate root(`10-substrate`)의 AWS-Native 모듈이 IRSA 역할·KMS 키·빈 Secrets Manager 항목을 만든다. L1은 ARN만 넘기고 L3가 값을 채운다. edge TLS는 Route 53·ACM, mesh 인증서는 Istio | p.03 |
| HSM(Thales Luna) 운영 (DFNS-ANS-09·DFNS-ANS-05) | 키 사전 생성은 top-up 방식(부족분만 생성, key ID 고정). 처리량은 인도 때 우리 partition에서 측정. 복구에는 HSM root wrap key와 keystore DB가 **둘 다** 필요, restore ceremony는 인도 항목. 덱이 인용한 driver v0.1.x는 옛 세대(현재 1.6.0) | p.03 |
| 서울 단일 리전 DR (DFNS-ANS-10) | 기본 권장은 **리전 안 multi-AZ 고가용성 + 백업·복구**. 백업 대상은 배포 설정, 플랫폼 DB와 키, signer DB와 wrapping key. 국내 두 번째 위치는 AWS 서울 + Azure 부산(단일 zone), 수준은 데이터 백업부터 전체 DR까지 선택. **DR runbook과 RTO/RPO는 Phase-0 아키텍처 워크숍에서** 함께 정함. 최종 DR 구성은 우리가 고름 | p.04 |
| air-gapped cold tier (DFNS-ANS-11) | engagement별 scoping, Airgap 팀 세션 제안. offline signer 모델(SD 카드로 서명 요청을 옮겨 오프라인 서명 후 업로드) 지원. MPC hot → Luna cold 이동은 **export·import 단계**(제자리 이동 아님) — sweep 설계에 반영 필요. cold tier 거래도 API 층의 policy engine을 거친다 | p.04 |
| validation gate (DFNS-ANS-04) | 온프렘 표준 signer 설정으로 지원(gate URL, 선택 HMAC, TLS·mTLS). HTTP 200만 허용하고 그 외·연결 실패는 차단(fail-closed), 서명 전에 실행. policy engine·User Action Signing 뒤에 오는 독립 통제 | p.05 |
| 감사 보고서·tamper-evidence (tamper-evidence는 DFNS-ANS-12) | 감사·침투 테스트 보고서는 NDA 하 due diligence portal에서 제공. Governance Engine은 지금 사용자·credential만 다루고, **정책(한도·quorum) tamper-evidence는 2026년 말 목표** | p.05 |
| 레퍼런스 | 고객 계정에서 운영하는 production 고객 있음(영미 Tier 1 은행 등). 이름은 동의 후 NDA 하 레퍼런스 콜 | p.05 |

**정정 사항(p.06)** — 모두 blocker는 아니라고 함.
- AWS-Native 프로필에서는 **External Secrets Operator와 cert-manager를 지원하지 않는다.** Dfns 배포 백엔드 자료(Deployment Backends v1.0 p.02·p.03)의 서술과 충돌한다 — 회신(DFNS-ANS-06)을 채택했고 DFNS-ONPREM-10은 conflict로 표시됐다.
- HSM driver는 v0.1.43·v0.1.46이 아니라 현재 1.6.0 계열. HSM 경로의 validation gate는 driver 1.3.0부터(DFNS-ANS-05).
- Professional Services로 배포 지원·인수 테스트·DR 리허설·hypercare·day-2 인계를 제공할 수 있다.

**소스 코드 escrow(p.06)**: 선택 add-on. NCC Group Escrow와 3자 계약(Replicate+), Dfns가 사업을 접으면 공개.

### BCM 문의에 주는 영향

| 우리 질문 | 영향 |
|---|---|
| DQ-17·DQ-33 지갑 생성 | Dfns 권장이 "지갑을 하나씩 생성"이라 BCM 설계(Dfns 지갑을 하나씩 만들고 응답 유실은 조회로 복구)와 맞다. bulk API는 쓰지 않는다 — 생성 경계 질문은 그대로 유효 |
| DQ-21 release 명세 | 온프렘 버전이 "application-tier bundle 2.0.x"(목표 2.0.15)로 불린다. 개요 문서의 platform release(≥ 1.935)와의 관계, 공개 OpenAPI(2.0.112)와의 대응은 DQ-21에서 계속 묻는다 |
| DQ-26 governance engine | 로드맵 부분(정책 검증 시점)은 "2026년 말 목표"로 답이 왔다. 서명 흐름 변화·엔진 장애 영향은 남음 |
| DQ-30 AWS-Native 배포 | Terraform root는 답이 왔다. ESO·cert-manager 미지원은 비밀 주입 방식이 문서와 다르다는 뜻이라 ② (서비스 계정·웹훅 secret 관리)가 더 중요해졌다 |
| DQ-31 DR | 기본 권장(multi-AZ + 백업)과 "DR runbook·RTO/RPO는 Phase-0 워크숍"이 왔다. 우리 질문(전환 뒤 멱등·웹훅·인덱서·split-brain)은 워크숍 안건으로 넘기면 된다 |

## 후속

- 10월 "consolidated requirements note"에 우리 발송본([send/dfns-2026-09-28.md](send/dfns-2026-09-28.md))을 함께 넣을지, 발송 시점을 맞출지 그 담당자와 정한다. 같은 주제(DQ-21·DQ-26·DQ-30)가 두 경로로 가지 않게 한다.
- "플랫폼 일부를 Azure에서" 돌린다는 범위가 ADR-0007(AWS-Native 단일 전제)에 영향이 있는지 확인이 필요하다 — DQ-31 회신과 함께 본다.
