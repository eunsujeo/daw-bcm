# 문의 — Dfns 온프렘 · 자체 노드

> 목적: 1차 운영 대상인 Dfns full on-premise(Enterprise AWS-Native 백엔드)와 자체 노드 구성에서, 공개 문서(SaaS 기준)와 달라지는 점을 확인한다.
> 관련: [ADR-0007](../../adr/0007-initial-target-dfns-onprem.md), [architecture.md 4.10](../../design/architecture.md)

## 확인된 사실 (벤더 제공 자료 `docs/vendor/source/dfns/`)

| 사실 | 근거 |
|---|---|
| 플랫폼 전체가 고객 AWS 계정에서 돌고, 운영 중 Dfns 인프라에 의존하지 않는다 | DFNS-ONPREM-01 (On-Premise Overview p.03) |
| 체인 RPC 엔드포인트는 고객이 네트워크마다 제공하고, 서명된 거래는 고객 노드로 브로드캐스트된다 | DFNS-ONPREM-02 (p.13·14·16) |
| AWS-Native = Secrets Manager·KMS·IAM, Vault 없음, release ≥ 1.935, 명시적 설정으로 켬(기본값은 Baseline=Vault). 비밀 백엔드는 day 0에 고정 | DFNS-ONPREM-03·DFNS-ONPREM-10 (Deployment Backends p.02·03) — DFNS-ONPREM-10의 ESO·cert-manager 서술은 서면 회신과 충돌해 conflict이며, AWS-Native 도구는 회신(DFNS-ANS-06)을 채택 |
| 웹훅은 내장 서비스, 이벤트 버스는 Kafka만 사용 | DFNS-ONPREM-04 (p.16) |
| blockchain indexing 서비스가 block ingest와 transaction finalization을 맡는다 | DFNS-ONPREM-05 (p.07) |
| 사용자 액션 서명은 정확한 경로 + 본문 SHA-256에 묶인다. governance engine은 정책을 아직 다루지 않는다 | DFNS-ONPREM-06·DFNS-ONPREM-07 (governance slides) |
| SDK는 `baseUrl`로 API 주소를 바꿀 수 있다 | DFNS-SDK-04 |

## 문의

### DQ-10 (P0) 온프렘에서 SaaS와 다른 기능 · 상태: 회신(2026-09-30, 일반 답)

> 공개 문서(docs.dfns.co)의 아래 동작이 AWS-Native 온프렘에서도 같습니까? 다르면 온프렘 값을 알려주십시오.
> ① 확정: Confirmation Delay(Ethereum 12 · Base 10)와 온체인 이동 이벤트 `Confirmed`의 의미(Delay 경과 후 발행, settlement)
> ② 멱등: `externalId` 동작(같은 URL·본문 200, 다른 본문 409)
> ③ 이벤트 필드: 웹훅 이벤트 본문이 Wallet History 스키마와 같은지(`txHash`·`blockNumber`·`direction`·`index` 등)

- 출처: [Deployment Models](https://docs.dfns.co/advanced/deployment-models) · [Supported Networks](https://docs.dfns.co/networks) · [Idempotency](https://docs.dfns.co/api-reference/idempotency) · [Get Wallet History](https://docs.dfns.co/api-reference/wallets/get-wallet-history)
- 영향: 자동 확정·재제출·중복 제거의 근거를 온프렘에 그대로 적용할 수 있는지. 다르면 온프렘 전용 근거로 바꾼다.
- 회신: 2026-09-30 Slack — SaaS와 온프렘은 모두 같게 동작하고, 최신 기능만 배포를 업데이트하기 전까지 없다고 한다. 일반 답이라 ①~③(확정·멱등·이벤트 필드)을 release를 밝혀 확인한 것은 아니다 — 온프렘 게이트(ADR-0007)에 쓰려면 대상 release를 명시한 확인이나 실측이 더 필요하다.
- 결정(2026-10-11 사용자 — SaaS 먼저): 온프렘은 세팅이 오래 걸리므로 BCM은 Dfns SaaS 동작에 맞춰 개발하고, 온프렘과는 연동 시험으로 확인한다. 근거는 위 회신과 이 사용자 판단이다(release를 밝힌 벤더 확인은 아니다 — 위험 수용). 이 결정으로 DQ-16(서명)·DQ-09(레그 번호)·DQ-37(release) 관문을 연다. DQ-29(이력 빠짐없음)는 이 결정과 별개라 Dfns 이력 대사는 계속 보류한다.

### DQ-28 (P1) 온프렘 웹훅 운영 특성 · 상태: 미문의

> AWS-Native 온프렘의 웹훅 재시도(공개 문서: 24시간 동안 최초 시도 포함 총 5회), 순서 미보장, 이벤트 기록 보관 기간(31일), `deliveryFailed` 조회,
> early detection 지원 여부가 SaaS와 같습니까? 재시도 횟수·보관 기간을 설정할 수 있습니까?

- 출처: [Webhook Events](https://docs.dfns.co/api-reference/webhook-events) · [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits) · [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.16
- 영향: 백필 주기와 보관 기간 설계. 설계가 이미 누락·중복·역순을 처리하므로 자동 확정을 막는 항목은 아니다.
- 관련: 업그레이드 답(DFNS-ANS-20)의 dead-letter queue와 문서의 재시도 소진(deliveryFailed·nextAttemptDate 없음) 관계, 온프렘 재처리·보관은 묻지 않기로 했다(2026-10-01 사용자 결정 — 놓친 웹훅의 복구 범위와 조건은 [webhooks.md](webhooks.md) DQ-07 기록: 온체인 이동은 Wallet History 대사로 후보를 찾고 그 밖의 사건은 엔티티 조회로 복구, 식별이 부족하면 DQ-09에 따라 보류, DQ-29 확인 전까지 자동 반영하지 않음). 필요하면 온프렘 운영 워크숍에서 확인한다.

### DQ-27 (P2) 온프렘의 전송 가속·취소 · 상태: 미문의

> AWS-Native 온프렘에서도 Speed Up Transfer·Cancel Transfer(EVM)를 쓸 수 있습니까? 필요한 설정이나 라이선스가 있습니까?

- 출처: [Speed Up Transfer](https://docs.dfns.co/api-reference/wallets/speed-up-transfer) · [Cancel Transfer](https://docs.dfns.co/api-reference/wallets/cancel-transfer)
- 영향: 정체 거래 처리(후속)와 DQ-18의 `txHash` 교체 전제. Fee Sponsor는 DQ-11로 모았다.
- 근거(자동 가속 판단 입력, 2026-10-16 등록 — ADR-0056): DFNS-FEE-02(Estimate Fees — slow·standard·fast 단가 wei, Eip1559 응답), DFNS-TX-16(Get Transfer `fee`·`details` — `details`의 EVM 모양은 문서가 정하지 않아 시험으로 확인). 둘 다 SaaS 공개 문서 기준이라 온프렘 release에서 같은지는 이 질문과 연동 시험으로 확인한다.
- 직접 시험 근거(T12, SaaS sandbox, 2026-10-16 등록): DFNS-TX-17(전송 `details`의 가스 값이 체인 거래와 같음), DFNS-TX-18(정상 전송도 블록 뒤 Confirmed 표시가 약 72~78초 늦음). SaaS 관찰이라 온프렘 release에서 같은지는 이 질문과 연동 시험으로 확인한다.
- 직접 시험 근거(T13, SaaS sandbox, 2026-10-17 등록): DFNS-TX-19(원 전송이 블록에 들어간 뒤 보낸 Speed Up은 생성 응답부터 Failed — "transaction is already confirmed on chain"·"nonce too low"). 실제 가속 거래의 단가·gas 한도는 관찰하지 못했다. SaaS 관찰이라 온프렘 release에서 같은지는 이 질문과 연동 시험으로 확인한다.

### DQ-21 (P0) release별 API 명세 · 상태: 회신(2026-09-30)

> 온프렘에 배포할 release(AWS-Native ≥ 1.935)의 OpenAPI 명세와 변경 이력(changelog)은 어떻게 받습니까?
> 공개 문서가 어느 release를 기준으로 쓰였는지 알 수 있습니까?
> 배포 자료의 release 번호(AWS-Native ≥ 1.935)와 귀사 회신의 application-tier bundle 번호(2.0.x, 목표 2.0.15)는 어떤 관계입니까? 2.0.15에 해당하는 platform release와 공개 OpenAPI 버전은 무엇입니까?

- 출처: [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.07·p.11·p.17 · [Deployment Backends (Baseline vs AWS Native) v1.0](../source/dfns/DFNS-Deployment-Backends-v1.0.md) p.02
- 영향: 어댑터·계약 테스트를 대상 release 명세에 맞춘다. release 업그레이드 때 BCM이 무엇을 다시 검증할지 정한다.
- 회신: 2026-09-30 Slack — 공개 문서는 최신 버전 기준이고, 버전은 [platform changelog](https://docs.dfns.co/changelog/platform)에서 확인한다. 버전별 OpenAPI와 Postman collection도 같은 페이지에서 받는다. 확인한 것(2026-09-30): 버전은 한 줄로 이어진다(… 1.941.0 → 1.952.0 → 1.968.0 → 1.1006.1 → 1.1018.3 → 2.0.15 → 2.0.54 → 2.0.80 → 2.0.112). 그래서 배포 자료의 "release ≥ 1.935"와 서면 회신의 "번들 2.0.15"는 같은 번호 체계다. 1.935와 2.0.15 사이의 v1.1018.3에 "Breaking Change" 표시가 있다. OpenAPI 2.0.15 파일도 받을 수 있다. 명세·번호 체계 질문은 답이 나왔다.
- 관련 회신: 2026-09-29 서면 회신이 온프렘 버전을 "application-tier bundle 2.0.x"(Bulk Create Wallets는 2.0.10 이상, 목표 2.0.15)로 부른다(DFNS-ANS-01, [서면 회신](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) p.02). platform release(≥ 1.935)·공개 OpenAPI(2.0.112)와의 관계는 미확인 — 번호 체계 질문을 문안에 추가했다(2단계).

### DQ-22 (P1) SDK를 온프렘 API에 쓰는 방법 · 상태: 미문의

> Java SDK의 `baseUrl`을 온프렘 API(`api.<사내 도메인>`)로 바꾸는 것 외에 필요한 설정이 있습니까(app id, origin, relying party 등)?
> 서비스 계정 생성과 서명 키 등록 절차는 온프렘에서 같습니까?

- 출처: [dfns-sdk-java](https://github.com/dfns/dfns-sdk-java)
- 영향: `bcm-provider`의 `provider.dfns` 설정 항목. SDK와 release의 호환 기준은 DQ-01 ③으로 옮겼다.

### DQ-23 (P0) 자체 노드 요구사항 · 상태: 미문의

> Ethereum·Base 노드에 요구되는 조건은 무엇입니까? (실행 클라이언트 종류, full/archive, trace·debug API, WebSocket 필요 여부)
> 네트워크당 여러 RPC 엔드포인트를 등록해 이중화·failover할 수 있습니까? 인덱서가 노드의 `finalized`·`safe` 태그를 사용합니까?

- 출처: [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.07·p.13·p.14·p.16
- 영향: 노드 구성과 용량 산정. 노드 품질이 곧 확정·입금 감지의 품질이다.

### DQ-24 (P0) 노드 장애 시 동작 · 상태: 미문의

> 노드가 멈추거나 뒤처지면 인덱싱·웹훅·브로드캐스트는 어떻게 됩니까? 복구 후 밀린 블록을 다시 처리해 누락 없이 웹훅을 보냅니까?
> 노드가 잘못된 체인(포크)을 따라가면 Dfns가 감지합니까?

- 출처: [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.07·p.16
- 영향: BCM의 열린 거래 폴링·경보(M4)와 누락 백필 설계. 누락이 없다고 보장되지 않으면 BCM 쪽 재조회가 필요하다.

### DQ-25 (P1) 온프렘 Confirmation Delay 설정 · 상태: 회신(2026-10-21 — 플랫폼 네트워크별 설정, 어느 네트워크인지 되물음 — 10-19 답과 다름)

> 온프렘에서 Confirmation Delay는 release에 고정된 값입니까, 고객이 설정하는 값입니까? 설정할 수 있다면 네트워크별로 공개 문서 값보다 늘릴 수 있습니까?
> 값을 바꾸면 이미 인덱싱 중인 거래에는 어떻게 적용됩니까?

- 출처: [Supported Networks](https://docs.dfns.co/networks)
- 2026-10-16 회신(DQ-38 답)은 이 질문에 답하지 않았다 — 계속 기다림. 같은 날 후속 문의는 조기 감지만 물었다(이 질문은 다시 묻지 않음, 사용자 결정).
- 2026-10-17: Dfns가 "Ethereum은 12블록(3분 미만)에서 확인"이라고만 답해, 같은 날 온프렘에서 Delay를 직접 늘릴 수 있는지를 다시 물었다(사용자 보냄 — [send/dfns-12block-followup-2026-10-17.md](send/dfns-12block-followup-2026-10-17.md)).
- 2026-10-19 회신: "For on prem we can discuss custom finality set ups. Yes for on-prem it's fully configurable, along with early detection." — 온프렘에서는 고객이 설정할 수 있다(맞춤 확정 설정은 Dfns와 상의). 공개 문서 값보다 늘릴 수 있는지는 '맞춤 확정 설정'으로 답한 것으로 읽되, 정확한 설정 방법·범위와 이미 인덱싱 중인 거래에 적용되는 방식은 답이 없다 — 온프렘 설치 문서(handbook)·연동 시험에서 확인한다.
- 송금 쪽 남은 확인(2026-10-20, ADR-0064 3.1·4.1 — 새로 묻지 않고 온프렘 설치 문서·연동 시험에서 확인): 10-19 답은 입금(들어온 거래) 문맥이다. 늘린 확정 설정이 나가는 송금·가속(대체) 거래의 Confirmed에도 적용되는지, 조기 감지가 나가는 거래에도 오는지(→ 2026-10-21 회신으로 답됨: `transfer.included`는 들어온 거래에만 — DQ-38), 설정을 바꿀 때 진행 중인 거래와 업그레이드 뒤에도 값이 유지되는지는 미확인이다.
- 2026-10-21 회신(Slack, 사용자 전달): "The delay is a per-network setting in the platform only, so on-prem deployments won't change anything right now. Which network are you looking at updating?" — Delay는 플랫폼의 네트워크별 설정이고 온프렘이라고 지금 바뀌는 것은 없으며, 어느 네트워크를 바꾸려는지 물었다. **2026-10-19 "on-prem은 fully configurable" 답과 다르다** — 고객이 온프렘에서 직접 바꾸는 값이 아니라 Dfns가 네트워크별로 바꾸는 값으로 읽힌다(확인 필요). ADR-0064 결정(확정 기준을 체인 최종 확정까지)의 Dfns 쪽 실현은 이 질문에 답해 Dfns가 바꿔 주는지에 달렸다. 원문: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md).
- 보낸 답(2026-10-21, 사용자): 주로 Ethereum·Base 메인넷을 보고 있으나 값은 아직 정하지 않았고 정하면 다시 연락한다, 테스트넷은 그대로(시험에서는 빠른 확정 — 사용자 결정 2026-10-21). 문안: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md). 남은 일: 메인넷 확정 기준 값 결정(Ethereum — Fireblocks 권장 60확인 참고, Base — 기준 없음) 뒤 Dfns에 알린다. 그 전까지 Dfns 메인넷 Delay는 지금 공개 값(Ethereum 12·Base 10블록)이고, ADR-0064의 "확정 기준을 최종 확정까지"는 Dfns 쪽에서 아직 이뤄지지 않았다.
- 영향: ADR-0005 확정 깊이를 우리가 정할 수 있는지(DQ-03과 함께).
- 관련 회신: 2026-09-30 Slack(설계 후속 회신) DQ-15 답에서 — Confirmation Delay는 네트워크별 설정이고 높이는 것을 Dfns와 상의할 수 있다(고객이 직접 설정하는지, 이미 인덱싱 중인 거래에 어떻게 적용되는지는 답이 없다).
- 문안(2026-10-11): [send/dfns-early-detection-2026-10-11.md](send/dfns-early-detection-2026-10-11.md) 3번에 함께 묻는다(DQ-38과 한 메시지), 보내지 않음.
- 문안(2026-10-13): [send/dfns-combined-2026-10-13.md](send/dfns-combined-2026-10-13.md) 2번 — 보내지 않음.

### DQ-26 (P1) governance engine 도입 영향 · 상태: 미문의

> governance engine을 켜면 서비스 계정의 API 서명 흐름이 바뀝니까? 엔진 장애 시 어떤 요청이 막힙니까(거래 서명만, 또는 지갑 생성 등 모든 변경)?

- 출처: [Governance engine slides](../source/dfns/DFNS-Governance-Engine-Slides.md) p.01·p.02 · [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.08
- 영향: 출금 경로의 가용성과 장애 대응, 정책 통제를 BCM이 보완해야 하는지.
- 관련 회신: 2026-09-29 다른 담당자 질문에 대한 서면 회신 — 정책(한도·quorum) tamper-evidence는 Governance Engine으로 2026년 말 목표, 지금은 사용자·credential만([서면 회신](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) p.05). 로드맵은 DFNS-ANS-12. 로드맵 질문은 답이 와서 문안에서 뺐다. 서명 흐름 변화·엔진 장애 영향은 미회신.

### DQ-30 (P1) AWS-Native 배포와 BCM 연동 · 상태: 회신(2026-09-30)

> Enterprise AWS-Native 백엔드로 배포할 계획입니다.
> ① 온프렘 개요 문서에 따르면 배포 번들에 deployment handbook과 주제별 runbook(day-0 walkthrough, connectivity, DNS delegation, Vault initialization, HSM ceremony, organization bootstrap, day-2 operations, diagnostics, sizing 등)이 들어 있고, 그중 Vault 초기화 등은 Baseline 기준입니다.
>   백엔드는 AWS-Native를 1순위로 보지만 Baseline도 함께 검토하고 있습니다. 두 백엔드(AWS-Native·Baseline)의 handbook·runbook 일체와 AWS-Native self-evaluation checklist를 미리 열람할 수 있습니까? DR 전환, 노드 엔드포인트 교체, 웹훅 secret 교체를 다루는 runbook도 있습니까?
> ② AWS-Native에서 서비스 계정 토큰 발급·서명 키 등록, 웹훅 secret 관리가 Baseline과 다릅니까?
> ③ 목표로 하는 application-tier 번들 2.0.15가 AWS-Native에서 권장·검증된 조합입니까? (번호 체계는 DQ-21에서 여쭙니다.)

- 출처: [Deployment Backends (Baseline vs AWS Native) v1.0](../source/dfns/DFNS-Deployment-Backends-v1.0.md) p.02·p.03 · [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.02·p.11·p.15·p.17
- 영향: 배포 준비와 BCM 쪽 비밀 관리 방식. Baseline은 대안이고 비밀 백엔드는 day 0에 고정되므로(ADR-0007, DFNS-ONPREM-03) 두 백엔드의 절차를 배포 전에 비교해야 한다. runbook을 미리 받으면 BCM 운영 절차(DR 전환 DQ-31, 노드 교체 DQ-32 ②, 웹훅 secret 교체 DQ-14)를 Dfns 절차에 맞춰 설계할 수 있다. 근거: DFNS-ONPREM-03·DFNS-ONPREM-10(conflict — AWS-Native 도구는 회신 DFNS-ANS-06을 채택)·DFNS-ANS-07, 번들 구성은 DFNS-ONPREM-11.
- 회신: 2026-09-29 중간 회신(Slack) — runbook에는 Dfns IP가 많아 보통 계약 또는 evaluation agreement 체결 뒤에만 공유한다. 그 전에 줄 수 있는 것을 내부 확인 중이며, 일부(가린 발췌본·목차)로 충분한지 되물음. ②③(AWS-Native 비밀 관리 차이, 권장 release)은 아직 묻지 않음. 서면 공유 정책이라 evidence 등록 대상은 아니다(BCM 동작 근거 아님). 답장: 일부(목차, 업그레이드·DR 발췌)로 충분하다고 답함([send/dfns-reply-runbook-2026-09-29.md](send/dfns-reply-runbook-2026-09-29.md)).
- 회신: 2026-09-30 Slack — runbook은 계약 전에 공유하지 않는다(재확인). 요청한 두 주제는 글로 답했다. 업그레이드: 새 버전은 JFrog Artifactory로 받아 업데이트하며, 배포 중에 멈춤이 없다 — 제자리 배포로 새 버전 pod를 띄운 뒤 트래픽을 그쪽으로 돌린다(DFNS-ANS-13). DR·failover: 배포마다 따로 설계하며, 단순 백업 복원부터 여러 가용 영역을 늘 함께 돌리는 방식까지 있다.
- 관련 회신: 2026-09-29 서면 회신 — AWS-Native IAM·KMS·Secrets Manager는 L1 `10-substrate` root가 만든다. **AWS-Native에서는 External Secrets Operator·cert-manager를 지원하지 않는다**(배포 백엔드 자료 p.02·p.03과 충돌 — 회신 DFNS-ANS-06을 채택, DFNS-ONPREM-10은 conflict). Nitro signer는 AWS-Native가 필요(DFNS-ANS-07·DFNS-ANS-08, [서면 회신](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) p.02·p.03·p.06).
- 후속 문의: 2026-09-30 — 업그레이드 전환 중 동작(웹훅 중복·누락, 처리 중 전송, DB 구조가 바뀌는 버전의 동시 동작)을 되물었다([send/dfns-followup-2026-09-30.md](send/dfns-followup-2026-09-30.md) 답장 1의 2번).
- 후속 회신: 2026-10-01 Slack(다른 Dfns 담당자, 환경·도구 스레드) — 업그레이드는 안전하고 잃는 것이 없으며, 최악은 새 pod가 뜨는 동안의 짧은 지연이라고 한다. 웹훅: Kafka(내구성 있는 메시지 큐) 기반 at-least-once 전달이다. 전달됐거나 재시도 경로로 안전하게 넘어간 뒤에만 완료로 표시하므로, 전달 중 pod가 종료되면 다른 pod가 다시 집어 가고 빠지지 않는다. 대신 그 넘김 구간에서 같은 웹훅이 두 번 이상 올 수 있어, 수신 처리를 멱등하게 하고 event id로 중복을 걸러라고 권한다. 계속 실패하는 전달은 backoff 재시도 뒤 dead-letter queue에 남아 보이고, 조용히 버려지지 않는다. 전송: 상태는 ACID Postgres에 있고 저장되는 단계(pending → signing → broadcasting → confirmed)로 진행한다. 전송 도중 pod가 바뀌면 재시도 장치가 다른 pod에서 마지막 저장 상태부터 이어 간다. 단계마다 멱등이라 이미 만든 서명은 다시 만들지 않고, 브로드캐스트 뒤에는 체인·DB에서 transaction hash를 확인해 같은 거래를 두 번 브로드캐스트하거나 두 번 확정하지 않는다. 최악은 완료 전 짧은 지연이다. DB 구조 변경: migration은 이전 버전과 호환되게(expand/contract) 작성해 겹치는 동안 이전 버전도 새 구조에서 바르게 돈다. migration은 새 앱 버전 배포 전에 성공해야 하는 관문 단계로 돌고, 실패하면 반쯤 바뀐 상태로 두지 않고 배포를 중단한다. 드물게 완전히 호환되지 않으면 이전 pod가 교체될 때까지 잠깐 오류가 나지만 그 작업은 자동 재시도되므로, 결과는 데이터 손실이 아니라 짧은 지연이다. 남은 것: 오프라인 묶음 전달(DQ-34). 이 답은 release·배포 모델을 명시하지 않았고, "잃는 것이 없다"는 벤더 설명이지 우리가 검증한 보장이 아니다 — BCM은 웹훅 중복 수신·전송 상태 지연을 전제로 설계한다. 근거: DFNS-ANS-20.

### DQ-31 (P0) DR 전환 시 상태 연속성 · 상태: 미문의

> 서울 AWS를 주 사이트로 두고 DR을 구성하려 합니다(귀사가 제시한 Azure 부산 단일 zone과의 조합 또는 다른 구성). 아래는 Phase-0 아키텍처 워크숍에서 함께 다루고 싶은 안건입니다.
> ① DR로 전환(failover)한 뒤에도 전환 전에 받은 `externalId`의 멱등이 유지됩니까? 전환 직전에 접수된 전송을 같은 원문으로 재제출하면 기존 엔티티(200)가 돌아옵니까, 새 전송이 만들어질 수 있습니까?
> ② 전환 때 잃을 수 있는 기록(전송 요청·서명·브로드캐스트 기록·웹훅 이벤트 기록)은 복제 방식에 따라 어떻게 달라집니까? (RPO·RTO 목표는 워크숍에서 함께 정하는 것으로 이해했습니다.)
> ③ 전환 뒤 인덱서는 어느 블록부터 다시 처리합니까? 이미 보낸 웹훅이 다시 오거나, 보내지 못한 웹훅이 빠질 수 있습니까?
> ④ 서명 계층(MPC key share·HSM)은 DR 사이트에서 어떻게 복구됩니까? 전환 중 두 사이트가 동시에 서명·브로드캐스트하지 않는다는(split-brain 방지) 보장이 있습니까?
> ⑤ 전환 뒤 API 주소·`orgId`·webhook secret·서비스 계정 토큰이 그대로 유지됩니까?

- 출처: Dfns 답변(다른 담당자 경유, [dfns-deck-2026-09.md](dfns-deck-2026-09.md)) · [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.03
- 영향: 전환 뒤 재제출이 새 전송을 만들거나 두 사이트가 함께 브로드캐스트하면 이중 송금이 된다. 회신 전에는 DR 전환 뒤 미확정 전송을 자동으로 재제출하지 않고 보류해야 한다(설계 반영 제안). 전환 뒤 API 주소·`orgId`가 바뀌면 원천(`bcm_provider_origin`)이 달라지므로 ADR-0007의 원천 규칙에도 영향이 있다.
- 관련 회신: 2026-09-29 서면 회신 — 기본 권장은 리전 안 multi-AZ + 백업·복구, 국내 두 번째 위치는 AWS 서울 + Azure 부산(단일 zone). DR runbook과 RTO/RPO는 Phase-0 아키텍처 워크숍에서 정함(DFNS-ANS-10, [서면 회신](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) p.04). ①~⑤는 미회신 — 문안을 워크숍 안건으로 고치고 ②에서 RPO·RTO 수치 요청을 뺐다.

### DQ-32 (P1) 노드 준비 전 연동 진행 방법 · 상태: 회신(2026-09-30, 일부) · 후속: 외부 노드 제공자 사용 가능(사용자 전달 2026-10-26)

> 저희 인프라에 노드를 구축하는 데 시간이 걸려, 단계별로 진행하려 합니다.
> ① 개발·검증 단계에서는 저희가 직접 띄운 로컬 테스트넷 노드(Sepolia, 그리고 Sepolia를 L1으로 쓰는 Base Sepolia)를 연결해도 됩니까?
> ② (①이 가능할 때) 나중에 운영 노드로 엔드포인트를 바꿀 때의 절차와, 이미 인덱싱된 데이터에 미치는 영향은 무엇입니까?

- 출처: [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.13·p.14·p.16 · [Supported Networks](https://docs.dfns.co/networks) · [Nodes and clients](https://ethereum.org/en/developers/docs/nodes-and-clients/) · [Run a Base Node](https://docs.base.org/base-chain/node-operators/run-a-base-node)
- 영향: 노드 구축 일정과 연동 착수 시점. ①이 가능하면 운영 노드 구축 전에 온프렘 연동을 시작한다. 로컬 노드도 Ethereum은 실행·합의 클라이언트 두 개, Base는 op-stack 노드 + L1(Sepolia) RPC가 필요하다(ethereum.org, docs.base.org). ②는 ① 회신 뒤에 묻는다(1차 Slack에서 뺌). 노드가 갖춰야 할 RPC 조건(full/archive, trace·debug, WebSocket)은 DQ-23.
- 회신: 2026-09-30 Slack — Chainstack 같은 노드 제공자에게 노드를 맡기는 방법을 제안했다. 우리가 직접 띄운 로컬 테스트넷 노드를 연결해도 되는지에는 직접 답하지 않았다.
- 답장: 2026-09-30 — 더 묻지 않고, 규제 때문에 외부 노드 제공자를 쓰기 어려워 로컬 노드를 물었다는 사유만 알렸다([send/dfns-followup-2026-09-30.md](send/dfns-followup-2026-09-30.md)). anvil 같은 로컬 개발 체인은 지원 네트워크 목록에 없다(목록에 없는 네트워크는 Support에 요청하라는 안내 — [Supported Networks](https://docs.dfns.co/networks)). 로컬 개발 체인을 지원하는지는 회신에 없다.
- 후속 회신(사용자 전달 2026-10-26): Dfns가 Slack으로 **외부 노드 제공자(자체 운영이 아닌 노드 솔루션)를 써도 문제없다**고 답했다. 원문·회신 날짜·노드 요구 조건(DQ-23)·장애 시 동작(DQ-24)은 저장소에 없다. 근거: DFNS-ANS-33(사용자 전달 요지로 등록, 사용자 승인 2026-10-26 — 설계 근거로만).

### DQ-34 (P1) 새 버전 받는 경로와 오프라인 전달 · 상태: 미문의

> 온프렘 개요 문서는 이미지를 받는 길을 세 가지(Dfns 저장소에서 받기 pull-through, 저희 저장소로 복제, 오프라인 OCI tarball을 저희 저장소에 넣기)로 설명하고, 망이 분리된 운영 환경에는 오프라인을 권합니다. 업그레이드 회신에서는 새 버전을 JFrog Artifactory로 받는다고 하셨습니다.
> ~~① 업그레이드 때도 오프라인 방식을 쓸 수 있습니까? 설치 묶음(Terraform·Helm·이미지 목록)도 같은 방식으로 받습니까?~~ (내림, 2026-09-30 — 원문 p.11이 "Upgrades arrive the same way. Each release is a complete new bundle"로 이미 답함)
> ② 오프라인 묶음은 어떤 경로로 전달됩니까(JFrog에서 내려받기, 다른 전달 방식)?
> ③ JFrog Artifactory에서 받는 경우 접속 주소(도메인)·포트, 고정 IP 여부, 인증 방식(계정·토큰, IP 허용 목록)은 무엇입니까?

- 출처: [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.03(Runtime independence)·p.11(Image distribution, Integrity material)·p.16(Container registry) — DFNS-ONPREM-12, 런타임 비의존은 DFNS-ONPREM-01
- 영향: 업그레이드 절차와 망 구성. 새 버전은 경영망에서 누군가 받아 운영 환경으로 옮길 것으로 본다(2026-09-30 사용자). 경영망에서 JFrog Artifactory에 접속할 수 있는지는 사내 확인이 필요하고, ③이 그 확인에 쓰인다. 원문(p.11)에 따르면 업그레이드도 설치와 같은 방식으로 오며(release마다 완전한 새 번들), 번들에는 서명된 checksum 목록·release 공개키·이미지별 cosign 공개키가 들어 있다 (DFNS-ONPREM-12). 남은 질문은 원문이 답하지 않은 ②(오프라인 묶음의 실제 전달 경로)와 ③(JFrog 주소·포트·고정 IP·인증)이다.
- 기록 정정(2026-10-01 사용자): 답장 1([send/dfns-followup-2026-09-30.md](send/dfns-followup-2026-09-30.md))을 보낼 때 3번(DQ-34)은 보내지 않았다. 앞서 "문의함(2026-09-30)"으로 잘못 적었다.
- 시점(2026-10-01 사용자 결정): 지금 묻지 않고 계약·인도 단계에서 확인한다. 저장소 주소·접속 계정 같은 정보는 보통 인도 과정에서 받는다. 경영망에서 접속할 수 있는지는 우리가 사내에서 확인할 일이라, 지금은 일반 절차부터 확인한다(경영망에서 외부 벤더 저장소로 HTTPS 접속을 허용받는 절차, 큰 파일을 운영망으로 옮기는 절차). 구체 주소·포트는 받는 대로 넣는다.

### DQ-35 (P1) 예산 산정용 인프라 규모 · 상태: 대략 규모 회신(2026-10-06), 상세·버전 미문의

> 대략 수치만 먼저 묻는다(2026-10-02 사용자): 재검수 회신이 다른 스펙이 필요하면 알려 달라고 해서(K5), Keyshares DB PostgreSQL과 참조 배포 주요 자원(EKS 노드·MSK·Aurora·ElastiCache)의 대략 규모를 [send/dfns-followup-2026-10-02-gate.md](send/dfns-followup-2026-10-02-gate.md) 2번으로 물었다(2026-10-02 보냄). 아래 자세한 질문은 그대로 둔다.
> 회신(2026-10-06): 참조 배포 기본값 — EKS 앱·MPC 서명 계층 노드, Nitro·HSM 선택 시 노드, Aurora(Keyshares DB 포함 공유 클러스터)·MSK·ElastiCache·기타 자원 → [dfns-gate-sizing-2026-10.md](dfns-gate-sizing-2026-10.md) S1~S9. DFNS-ANS-28 등록 완료(2026-10-06). 회신에 있는 것: MSK 브로커당 저장소 100 GB(1,000 GB까지 자동 확장), ElastiCache 데이터 1 GB 상한, Aurora ACU 범위. 회신에 없는 것: Aurora 저장 용량, 부하 기준 수치(②), 월 비용(③), 개발 환경 최소 구성(④), HSM 장비·partition과 driver 노드 사양·대수(⑤).
> (역사 메모) 처음 기록: "근거 등록 전. 회신에 없는 것: PostgreSQL 외 스토리지 용량, …" — 106차 리뷰로 받은 저장소 항목과 구분했다.

> 예산을 잡으려고 AWS-Native 배포의 AWS 자원 규모를 알고 싶습니다. 온프렘 개요 문서에서 참조 배포가 on-demand vCPU 약 32개(arm64 노드 그룹)이고 Aurora Serverless v2·MSK·ElastiCache를 쓴다는 것은 확인했습니다.
> ① 참조 배포의 자원 목록을 알 수 있습니까? EKS 앱 노드의 인스턴스 종류·대수, signer 노드 5대의 인스턴스 종류(Nitro Enclave를 켰을 때와 껐을 때), Aurora Serverless v2의 ACU 범위와 스토리지, MSK 브로커 종류·개수·스토리지, ElastiCache 노드 종류·개수입니다.
> ② 참조 배포는 어느 정도 부하(지갑 수, 하루 거래량)를 기준으로 한 것입니까? 부하가 늘면 어느 자원부터 늘려야 합니까?
> ③ 참조 배포의 대략적인 월 AWS 비용이나, 비슷한 배포 사례의 범위를 알려 주실 수 있습니까?
> ④ 개발·검증 환경은 운영보다 작게 구성할 수 있습니까? 가능하다면 최소 구성은 무엇입니까?
> ⑤ HSM 경로(cold tier로 Thales Luna를 검토 중)를 함께 쓸 때의 규모도 알고 싶습니다.
>   HSM: 운영에 필요한 대수(문서의 HSM 쌍)와 partition 수(백업 포함), 개발·검증 환경에도 HSM이 필요한지.
>   driver: hsm-driver를 돌릴 amd64 호스트의 권장 사양과 대수(운영 2대), 두는 위치(HSM 옆, 클러스터·VPC 밖)에 따른 조건.
>   keystore: keystore PostgreSQL의 권장 규모.
>   연결: HSM을 우리 데이터센터에 둘 경우 driver와 클러스터 사이 연결(전용선·VPN)에 필요한 대역폭·지연 조건.
>   플랫폼: AWS CloudHSM도 Thales Luna와 같은 수준으로 지원·검증됩니까? 규모나 비용을 비교할 정보가 있습니까?

- 출처: [On-Premise Deployment Overview v1.0](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.05(L1 substrate — Aurora Serverless v2·MSK·ElastiCache)·p.07(논리 DB 9개, arm64 이미지)·p.15(What you provide — vCPU 약 32개·arm64, HSM 경로는 amd64 추가, day-0 계산 모델 결정)·p.18(sizing은 솔루션 엔지니어 문의)·p.08(HSM — hsm-proxy·hsm-driver, amd64 별도 호스트, 클러스터·VPC 밖 가능, 지원 플랫폼 Securosys·Thales Luna·AWS CloudHSM·IBM)·p.10(root wrap key와 keystore DB가 함께 있어야 복구, HSM partition 백업·DB 백업 둘 다 필요)·p.13(10단계 인증서 절차·root wrap key 백업) · [서면 회신](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) p.02(1.2 Nitro signer sizing, DFNS-ANS-08)·p.03(1.4 HSM — 운영은 HSM 쌍에 driver 2개, partition 종류·정책은 day-0 결정, 키 생성 처리량은 인도 때 partition에서 측정, 복구 절차는 인도 항목, DFNS-ANS-09)
- 영향: 예산 산정. sizing runbook은 계약 전에 공유되지 않아(DQ-30 회신) 참조 배포 기준 수치가 필요하다. HSM 경로는 선택이지만 cold tier로 검토 중이라(다른 담당자의 설계, [dfns-deck-2026-09.md](dfns-deck-2026-09.md)) 비용 항목을 따로 잡는다 — HSM 장비(쌍)·partition(백업 포함), amd64 driver 호스트 2대, keystore PostgreSQL과 그 백업, 데이터센터–AWS 연결(HSM을 AWS 밖에 둘 때). 키 생성 처리량은 인도 때 측정하므로(서면 회신 1.4) 예산 단계에서는 장비 대수 기준으로 잡는다. CloudFront+WAF도 선택 항목이다. Dfns 라이선스 비용은 이 질문 범위 밖이다.

### DQ-36 (P2) ECDSA pre-signature 사용 조건 · 상태: 보류(M3 설계 때 판단, 2026-10-06 사용자 결정), 미발송

> 보류 이유(2026-10-06 사용자): pre-signature와 validation gate를 먼저 이해한 뒤에 묻는다. 서명이 없는 M1에는 당장 필요하지 않다. 문안은 그대로 둔다.

> 온프렘 MPC signer에서 ECDSA pre-signature는 기본으로 켜져 있습니까? 끄거나 켤 수 있습니까?
> validation gate를 켜면 모든 ECDSA 서명이 pre-signature 없이 처리됩니까? 그때 서명 지연은 어느 정도 늘어납니까?
> 키 하나로 여러 EVM 네트워크 지갑을 만들어(signingKey.id) 쓰면 그 키에서도 pre-signature를 쓸 수 있습니까?

- 출처: DFNS-SIGNER-01(MPC signer v2.16.3부터 ECDSA pre-signature는 HD 파생·raw signing에 못 씀, pre-signature는 서명 시간 단축용, validation gate를 켜면 pre-signature 요청은 거절 — "the signer cannot provide the key's identity to your handler for those requests") · DFNS-ANS-27(gate는 모든 서명이 기다린다) · DFNS-ANS-25(Keyshares DB에 presignature 저장)
- 영향: 서명 지연과 validation gate 도입 판단. BCM은 계정마다 키 하나를 여러 EVM 네트워크 지갑에 같이 쓴다(ADR-0016) — 문서는 HD 파생·raw signing만 제외하고 키 재사용은 말하지 않는다. 온프렘 signer release에 v2.16.3 변경이 들어 있는지도 모른다(DFNS-SIGNER-01 note).
- 문안: [send/dfns-presignature-2026-10-06.md](send/dfns-presignature-2026-10-06.md) · 영문 [send/dfns-presignature-2026-10-06.en.md](send/dfns-presignature-2026-10-06.en.md)

### DQ-37 (P1) 온프렘 release가 바뀔 때 웹훅 본문·서명 · 상태: 미문의 — 나중에 문의(2026-10-11, 지금은 벤더 문의 어려움)

> 온프렘 release를 올리면 지갑 웹훅(`wallet.blockchainevent.detected` 등)의 본문 형식과 `X-DFNS-WEBHOOK-SIGNATURE` 서명 방식이 바뀔 수 있습니까? 바뀐다면 release 노트로 미리 알려 줍니까? 업그레이드 도중 옛 release와 새 release가 만든 웹훅이 섞여 올 수 있습니까?

- 출처: [Webhooks](https://docs.dfns.co/guides/developers/webhooks) · [Webhook events](https://docs.dfns.co/api-reference/webhook-events)
- 영향: ADR-0034 — 웹훅 앱은 수신 당시 release를 진단용으로만 남기고, 해석이 release와 무관하다는 근거가 있을 때만 자동 처리한다. 이 답이 없으면 Dfns 온프렘 웹훅은 release를 가로질러 자동 처리하지 않는다(지금은 서명 관문으로 이미 보류).
- 지금 아는 것: 서명 대상은 회신 DFNS-ANS-15(SaaS·온프렘 구분 없음), SaaS 실측은 DFNS-WH-08(kind direct-test). release 사이의 같음은 어디에도 없다. 운영 특성(재시도·보관)은 DQ-28.
- 결정(2026-10-11 사용자 — SaaS 먼저): 온프렘은 세팅이 오래 걸리므로 BCM은 Dfns SaaS 동작에 맞춰 개발하고, 온프렘과는 연동 시험으로 확인한다. 근거는 DQ-10 회신(2026-09-30 — SaaS와 온프렘은 같게 동작, 최신 기능만 배포 업데이트 전까지 없음)과 이 사용자 판단이다(release를 밝힌 벤더 확인은 아니다 — 위험 수용). 그래서 release 사이에 웹훅 본문·서명이 같다고 보고 Dfns release 관문을 연다(ADR-0034 결정 6의 '해석이 release와 무관하다는 근거'로 DQ-10 회신과 이 결정을 쓴다). 새 release를 올릴 때마다 연동 시험으로 확인한다. 질문 자체는 나중에 문의로 남긴다.

### DQ-40 (P1) 은행 데이터센터(IDC) 설치 — Baseline · 상태: 회신(2026-10-21 — 기반 계층은 은행 준비, 키트의 외부 구성 요소 지정)

> 규제에 따라 AWS가 아니라 은행 자체 데이터센터에만 설치할 수 있는 경우가 있다. Baseline 프로필을 AWS 밖(은행 IDC)에서 돌릴 수 있는가? 된다면 AWS KMS 없이 Vault 잠금을 어떻게 푸는가(예: HSM)? 배포 키트(Terraform·Helm)가 AWS 밖을 지원하는가, 기반 계층을 우리가 만들어야 하는가?

- 배경(사용자 2026-10-19): 배치는 규제에 따라 AWS와 은행 IDC 둘 다 고려한다 — 은행은 IDC로만 설치할 수 있는 경우가 있다.
- 자료가 말하는 것: Baseline과 Enterprise AWS-Native의 차이는 비밀 관리 방식(Vault 대 Secrets Manager·KMS·IAM)이고 이미지·서명 모델·데이터 모델은 같다([Deployment Backends](../source/dfns/DFNS-Deployment-Backends-v1.0.md) p.02·p.03). 설치 위치 칸은 AWS-Native만 "고객 AWS 계정 안"이고 Baseline은 "단일 테넌트"만 적는다. 반면 [배포 개요](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md)는 전체 플랫폼이 고객 AWS 계정 안에서 돈다고 적고, L1 기반(VPC·EKS·Aurora·MSK·ElastiCache)과 Vault auto-unseal(AWS KMS)도 AWS를 쓴다(p.05).
- 사용자 전달(2026-10-19): Dfns에서 Baseline을 AWS 밖에서 돌릴 수 있고 IDC도 가능하다는 답을 받았다. 회신 원문은 저장소에 없다(사용자 전달로만 기록, 근거 등록 안 함).
- 남은 것: AWS KMS 없이 Vault 잠금 해제 방법, 배포 키트의 AWS 밖 지원(또는 기반 계층을 직접 만드는지). 문안: [send/dfns-idc-2026-10-19.md](send/dfns-idc-2026-10-19.md) · 영문 [send/dfns-idc-2026-10-19.en.md](send/dfns-idc-2026-10-19.en.md) — 당시 준비 문안(사용자 승인), 보내지 않고 2026-10-20 문안으로 바꿈(아래).
- 보냄(2026-10-20, 사용자 — DQ-38 후속과 한 메시지): 위 문안에 IDC 설치 가능 여부를 다시 묻는 질문을 더해(앞서 받은 답은 원문이 없어서) 보냈다. 문안: [send/dfns-followup-2026-10-20.md](send/dfns-followup-2026-10-20.md) · 영문 [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md). 2026-10-19 문안은 보내지 않았다.
- 회신(2026-10-20 Slack): AWS와 무관하게 배포할 수 있다("Yes you can deploy independent of AWS, you have the baseline profile components listed"). Vault 봉인 해제는 고객의 배포 방식에 달렸고 HSM·Transit·Shamir 모두 은행 보안 지침에 따라 쓸 수 있다. 제공하는 api-platform 키트는 플랫폼 독립적으로 설계됐다("designed to be platform independent"). 원문: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md). 근거: DFNS-ANS-34(사용자 결정 2026-11-06 등록).
- 남는 확인(회신이 말하지 않은 것): 키트가 플랫폼 독립이라는 말이 기반 계층(Kubernetes·PostgreSQL·Kafka·Redis)을 키트가 만들어 주는지, 은행이 준비하는지까지 뜻하는지는 답에 없다 — 구성 자료(Baseline 구성 요소)와 설치 협의에서 확인한다.
  함께 확인할 것: 기존 Kubernetes 클러스터를 다시 쓸 수 있는지와 지원되는 구축 경로(배포 개요 p.18은 손으로 만든 클러스터에 키트를 붙이는 것은 지원하지 않고 Terraform 계층이 배포 경로라고 적는데, 회신은 키트가 플랫폼 독립이라고 함), 고른 봉인 해제 방식의 초기화·복구 절차, IDC에서 TLS가 끝나는 위치, IDC 규모(AWS 참조 규모만 있음).
- 후속 문의(2026-10-20, 사용자 보냄 — 같은 스레드): 배포 개요 p.18의 "손으로 만든 클러스터 미지원"과 회신의 "키트는 플랫폼 독립"이 어긋나, 은행 데이터센터에서 키트가 기반 계층(Kubernetes·PostgreSQL·Kafka·Redis)까지 만드는지, 은행이 이미 운영하는 기반 위에 설치할 수 있는지를 물었다(처음엔 클러스터만 물었다가 같은 날 Slack에서 고침). 문안: [send/dfns-followup-2026-10-20.md](send/dfns-followup-2026-10-20.md) · 영문 [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md).
- 회신(2026-10-21 Slack, 사용자 전달): 키트는 기반 계층을 만들어 주지 않는다("it would not provision the infra"). 키트에 외부에서 관리하는 기반 구성 요소(Kubernetes·Postgres 등)를 지정하는 우회 방법이 있다("the platform kit has an escape hatch that allows to specify externally managed infrastructure components"). 자세한 것은 Dfns 다른 담당자가 돕는다고 했다. 그래서: 은행 IDC에서는 Kubernetes·PostgreSQL·Kafka·Redis 등 기반 계층을 은행이 준비하고, 키트는 그 위에 Dfns 플랫폼을 올린다. 배포 개요 p.18의 "손으로 만든 클러스터 미지원"과의 관계(우회 방법의 지원 범위)와 Kafka·Redis·로드 밸런서·DNS·인증서까지 지정할 수 있는지는 설치 협의에서 확인. 원문: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md). 근거: DFNS-ANS-35(사용자 결정 2026-11-06 등록).
- 영향: ADR-0007 배치 전제(AWS·IDC 둘 다 — 2026-10-19 바뀜), Dfns 온프렘 Baseline 구성도(AWS판은 AWS 서비스 위). IDC판 구성도: [../diagrams/dfns-onprem-infra-idc.html](../diagrams/dfns-onprem-infra-idc.html), 옛 IDC판 그림의 표는 [IDC 정리 9절](../../design/dfns-onprem-idc.md) — 기반 계층은 은행 준비로 표시(Kubernetes·PostgreSQL은 키트에 외부 관리 구성 요소로 지정, 나머지는 키트에서 외부 지정이 되는지 확인 필요).

### DQ-51 (P1) HSM 경로 Securosys Primus — HD·Solana·SKA·TSB · 상태: 회신 받음(2026-11-08), 우리 답 보냄(2026-11-08), 워크숍 후속 회신(2026-11-16, SKA·에어갭 일부), Dfns 회신 대기(문서)

> Securosys Primus를 HSM으로 쓸 때 ① HSM 경로 HD(SLIP-10)는 언제·어느 driver release로 오는가, secp256k1·Ed25519 둘 다인가, sealed·persistent 중 어느 저장 방식인가 ② HSM의 Ed25519 파생은 hardened 전용인데 지갑 API `deriveFrom`은 hardened 경로를 받지 않는다 — HSM 경로에서 Solana HD 지갑은 어떻게 만드는가 ③ driver가 Securosys SKA 키(HSM이 강제하는 승인 정책이 걸린 키)를 만들고 쓸 수 있는가, export가 안 되는 SKA 키가 sealed 저장과 함께 되는가, SKA 승인을 기다리는 서명은 어떻게 다루는가 ④ HD·SKA가 안 되면 PKCS#11 대신 Securosys TSB(REST)를 HashiCorp Vault 또는 driver에 붙여 HSM proxy로 쓸 수 있는가, 지금 되는가 계획인가.

- 보냄(2026-11-05, 사용자 — Dfns AA 질문과 같은 대화에 이어 보냄, 인사 없음).
- 보낸 원문:

  > We also have a few questions about the HSM path with Securosys Primus for our on-premise build.
  >
  > Your docs list Securosys Primus as a validated HSM, and your HSM driver changelog (1.4.2) says HD wallets (BIP-32 / SLIP-0010) are supported on Thales Luna and IBM EP11. Your written response from September 29 said Securosys support for HD would follow. Could you tell us when HD on Securosys Primus is planned and in which driver release? We would also like to know whether it will cover both secp256k1 and Ed25519, and whether it will use sealed or persistent key storage. We ask because we are considering HD keys on the HSM tier and need to know whether Securosys can be our HSM for that.
  >
  > The changelog says Ed25519 derivation on the HSM is hardened-only, while the wallet API does not accept hardened paths in deriveFrom. How would we create HD wallets for Solana on the HSM path? We ask because Solana is in our plan.
  >
  > Can the HSM driver create and use Securosys Smart Key Attributes (SKA) keys, meaning keys with an approval policy enforced by the HSM? Securosys documents that SKA keys cannot be exported, so we would like to know whether this works with the sealed key storage mode, and how the driver handles a signature that waits for SKA approval. We ask because we are looking at hardware-enforced approval for some keys.
  >
  > If HD or SKA on Securosys is not supported, could we use Securosys Transaction Security Broker (TSB) instead of PKCS#11? For example, we would subscribe to a TSB license and connect TSB to HashiCorp Vault or directly to the HSM driver, and use it through the HSM proxy. Is this possible today, or is it planned? We ask because TSB already offers SLIP-10 derivation and SKA approval workflows over its REST API.
  >
  > Thank you.

- 그대로 옮긴 번역:

  > 우리 온프레미스 구축을 위해 Securosys Primus를 쓰는 HSM 경로에 대해서도 몇 가지 질문이 있습니다.
  >
  > 귀사 문서는 Securosys Primus를 검증된 HSM으로 나열하고 있고, 귀사 HSM driver 변경 기록(1.4.2)은 HD 지갑(BIP-32 / SLIP-0010)이 Thales Luna와 IBM EP11에서 지원된다고 말합니다. 9월 29일 귀사 서면 회신은 HD에 대한 Securosys 지원이 뒤따를 것이라고 했습니다. Securosys Primus에서의 HD가 언제, 어느 driver release로 계획되어 있는지 알려 주실 수 있을까요? 또한 그것이 secp256k1과 Ed25519 둘 다를 다룰지, 그리고 sealed 또는 persistent 키 저장 중 어느 것을 쓸지도 알고 싶습니다. 우리가 HSM tier에서 HD 키를 고려하고 있어서, Securosys가 그 용도의 우리 HSM이 될 수 있는지 알아야 하기 때문에 묻습니다.
  >
  > 변경 기록은 HSM에서의 Ed25519 파생이 hardened 전용이라고 말하는데, 지갑 API는 deriveFrom에서 hardened 경로를 받지 않습니다. HSM 경로에서 Solana용 HD 지갑은 어떻게 만들게 되나요? Solana가 우리 계획에 있어서 묻습니다.
  >
  > HSM driver가 Securosys Smart Key Attributes(SKA) 키, 즉 HSM이 강제하는 승인 정책이 걸린 키를 만들고 쓸 수 있나요? Securosys는 SKA 키를 export할 수 없다고 문서화하고 있으므로, 이것이 sealed 키 저장 모드와 함께 동작하는지, 그리고 driver가 SKA 승인을 기다리는 서명을 어떻게 다루는지 알고 싶습니다. 일부 키에 하드웨어가 강제하는 승인을 검토하고 있어서 묻습니다.
  >
  > Securosys에서 HD나 SKA가 지원되지 않는다면, PKCS#11 대신 Securosys Transaction Security Broker(TSB)를 쓸 수 있을까요? 예를 들어 우리가 TSB 라이선스를 구독하고 TSB를 HashiCorp Vault 또는 HSM driver에 직접 연결해, HSM proxy를 통해 쓰는 것입니다. 이것이 지금 가능한가요, 아니면 계획되어 있나요? TSB가 이미 REST API로 SLIP-10 파생과 SKA 승인 워크플로를 제공하기 때문에 묻습니다.
  >
  > 감사합니다.

- 조사 결과(2026-11-05 조회, 공식 문서만 — 2026-11-06 근거 등록: 지원 HSM 목록 DFNS-ONPREM-24·DFNS-HSM-02, HSM 경로 HD·Ed25519 hardened·persistent DFNS-HSM-01, SKA export 불가 SECUROSYS-SKA-01):
  - Securosys Primus는 지원 HSM 목록에 있다(온프렘 장비·CloudHSM, ECDSA·EdDSA). [HSM 배포 모델](https://docs.dfns.co/advanced/deployment-models/hsm) Supported HSMs 표 — "| Securosys Primus (including CloudHSM) | ✅ | ✅ |". [플랫폼 변경 기록](https://docs.dfns.co/changelog/platform) v1.780.6(2026-04-20 주) — "Securosys Primus is now a validated HSM option for the HSM deployment model." 받은 자료 [온프렘 개요](../source/dfns/DFNS-On-Premise-Deployment-Overview-v1.0.md) p.08에도 있고, Offline Signer 연동 범위에도 있다(DFNS-OFFLINE-02).
  - HSM 경로 HD는 Thales Luna·IBM EP11만이다. [HSM driver 변경 기록](https://docs.dfns.co/changelog/hsm-driver) v1.4.2(2026-08-03 주) — "HD wallets (BIP-32 / SLIP-0010): ... Supported on Thales Luna (V0 and V1) and IBM EP11. Ed25519 derivation is hardened-only." / "Persistent drivers are HD-only". 최신 v1.5.4(2026-09-28 주)까지 Securosys HD 언급 없음.
  - 2026-09-29 서면 회신(DFNS-ANS-03): "Thales HSMs support HD wallets today, and Securosys will follow."
  - 지갑 API `deriveFrom`은 hardened 경로를 받지 않는다(DFNS-WALLET-05, sandbox 시험 DFNS-WALLET-14·DFNS-WALLET-20). HSM 경로에서 Solana HD를 어떤 경로로 만드는지는 문서에 없다.
  - SKA는 Dfns 공식 문서에 없다(홍보 글 [Securosys HSM Integration](https://dfns.co/article/securosys-hsm-integration), 2026-04-16, 에서 Securosys 기능으로 소개만). Securosys [export 문서](https://docs.securosys.com/primus-hsm/concepts_api/export)(2026-10-12) — "SKA keys can not be exported." [SKA 정책](https://docs.securosys.com/ska/Concepts/authorization_policy)(2026-11-02) — "Keys not configured with SKA during creation cannot be modified later to use SKA." [HSM runbook](https://docs.dfns.co/advanced/deployment-models/hsm-runbook)의 기본 `sealed`는 키를 감싸 DB에 둔다.
  - 추론: export가 안 되는 SKA 키는 sealed 저장에 못 들어가고, persistent는 HD 전용인데 Securosys HD가 없어, 지금 문서로는 Dfns + Securosys에서 SKA를 쓸 길이 보이지 않는다.
  - driver는 HSM에 PKCS#11로 붙고(IBM EP11만 고유 방식), 백엔드는 runbook `--vendor` 목록(`ibm-hpcs`·`ibm-ep11`·`thales-app-aes-key`·`thales-master-key`·`securosys`·`aws-cloudhsm`)뿐이다. [HSM 배포 모델](https://docs.dfns.co/advanced/deployment-models/hsm) — "It polls the API for key generation and signing requests, and translates them into PKCS#11 commands." REST(TSB) 백엔드 문서는 없다.
  - Dfns 온프렘의 HashiCorp Vault는 비밀 저장소다(온프렘 개요 p.07 — "It holds service secrets, per-service transit or KMS keys, and, with Vault, the PKI mounts used by the signing tier."). driver 변경 기록 v1.4.2 — "HashiCorp Vault secrets retriever added."(PIN 등 읽기용).
  - Securosys [TSB](https://docs.securosys.com/tsb/overview)(2026-10-12)는 JCE로 HSM에 붙고 REST를 내놓으며 SKA 승인 워크플로 엔진을 겸한다. [TSB 키 파생](https://docs.securosys.com/tsb/Tutorials/Blockchain/wallet_key_derivation)(2026-11-02)은 SLIP-10 파생을 REST로 한다.
  - 추론: TSB를 Vault나 driver에 붙이려면 Dfns가 새 백엔드를 만들어야 하는 일로 보인다. 그런 길·계획은 문서에 없다.
  - SaaS sandbox로 시험할 것은 없다(HSM 배포 모델은 조직에 따로 켜야 함).
- 메모: 온프렘 개요 p.18 "Hierarchical-deterministic (HD) wallets are not currently available on the HSM signing path."(DFNS-ONPREM-09)와 다르다 — 8월 driver 변경 기록(DFNS-HSM-01)과 9-29 회신(DFNS-ANS-03)을 채택한다.
- 영향: Dfns HD는 나중 일(키 관리 부담 줄이기, 지금 구현 안 함) — HSM을 Securosys로 고르면 HSM 경로 HD가 되는지가 이 답에 달렸다. Tron·Solana는 반드시 고려하므로 Ed25519 HD(Solana)가 HSM 경로에서 되는지가 필요하다. SKA·TSB는 하드웨어가 강제하는 승인을 쓸 수 있는지 판단할 때 쓴다.
- Dfns 회신(2026-11-08, AA 질문과 같은 대화, 근거 등록: HD·Solana DFNS-ANS-36, TSB·SKA DFNS-ANS-37) — 원문:

  > Thank you for reaching out regarding Securosys support; we have PKCS#11 support already in the driver as well as wrapped keys but we have multiple threads of active work on Securosys that are relevant to your questions above.
  >
  > First, our Securosys HD support is tested and development complete. It will be in the next release of hsm-driver. HD will cover both secp256k1 and Ed25519. We should be able to furnish documentation shortly given your interest. The driver will support HD wallets for Solana via hardened derivation; you correctly point out that our product APIs will need updates before this is available through the wallet API. Please advise on any testing timelines on your side for this HD support.
  >
  > Second, we completed a proof of concept integration for Securosys TSB and SKA support in September and have begun development on full support in hsm-driver. To use this you would need as you describe: first, to acquire a license for the TSB and second to generate one or many SKA keys to serve as per message request approvers. This is a solid model for reducing single points of failure in an HSM deployment and we have recommended it to multiple customers.
  >
  > Regarding SKA and exportability: SKA-protected keys must remain on the HSM; they cannot use sealed storage, this is a Securosys limitation but in the case of HD derivation the internal storage constraint is mostly solved through use of dynamic derivation instead of sealed storage. We have not looked specifically into HashiCorp Vault as a signing integration or SKA approver. Our planned integration connects hsm-driver directly to TSB through the existing HSM proxy flow.
  >
  > To advise you directly, it would help to understand your use case and which operations you want SKAs to authorize. We have live deployments of hsm-driver with Securosys in an online server setup and we are currently building an Offline Signer variant for air-gapped transaction processing using Securosys, SKA approvals and TSB. In the air-gapped variant we will support generation of the approver keys on YubiKeys.  Would you be looking for SKA usage in online (hot) wallets, air-gapped (cold) wallets or both?
  >
  > The TSB and SKA work is under active development and a committed priority for us in Q4; please do advise on the setups you are interested in and we can come back with clearer timeline expectations.

- 그대로 옮긴 번역:

  > Securosys 지원에 관해 연락 주셔서 감사합니다. 우리는 driver에 PKCS#11 지원과 wrapped 키를 이미 갖추고 있지만, 위 질문들과 관련된 Securosys 작업을 여러 갈래로 활발히 진행하고 있습니다.
  >
  > 첫째, 우리의 Securosys HD 지원은 시험을 마쳤고 개발이 완료됐습니다. hsm-driver의 다음 release에 들어갑니다. HD는 secp256k1과 Ed25519 둘 다를 다룹니다. 귀사의 관심을 고려해 곧 문서를 드릴 수 있을 것입니다. driver는 hardened 파생으로 Solana HD 지갑을 지원합니다. 귀사가 정확히 지적했듯, 이것이 지갑 API로 쓸 수 있게 되기 전에 우리 제품 API의 수정이 필요합니다. 이 HD 지원에 대한 귀사 쪽 시험 일정이 있으면 알려 주십시오.
  >
  > 둘째, 우리는 9월에 Securosys TSB와 SKA 지원의 개념 증명(PoC) 연동을 마쳤고 hsm-driver에서 전체 지원 개발을 시작했습니다. 이것을 쓰려면 귀사가 설명한 대로 첫째, TSB 라이선스를 취득하고 둘째, 메시지 요청마다의 승인자 역할을 할 SKA 키를 하나 또는 여러 개 생성해야 합니다. 이것은 HSM 배포에서 단일 장애 지점을 줄이는 견고한 모델이며 우리는 여러 고객에게 이를 권했습니다.
  >
  > SKA와 export 가능성에 관해: SKA로 보호되는 키는 HSM 안에 남아 있어야 합니다. 그 키는 sealed 저장을 쓸 수 없습니다. 이것은 Securosys의 제약이지만, HD 파생의 경우에는 sealed 저장 대신 동적 파생을 써서 내부 저장 제약이 대부분 해결됩니다. 우리는 HashiCorp Vault를 서명 연동이나 SKA 승인자로 특별히 검토하지 않았습니다. 우리가 계획한 연동은 기존 HSM proxy 흐름을 통해 hsm-driver를 TSB에 직접 연결합니다.
  >
  > 직접 조언드리려면 귀사의 쓰임새와 SKA로 승인하고 싶은 작업이 무엇인지 이해하는 것이 도움이 됩니다. 우리는 온라인 서버 구성에서 Securosys와 함께 hsm-driver를 실제 운영하는 배포들이 있고, 지금 Securosys, SKA 승인, TSB를 써서 에어갭 거래 처리를 위한 Offline Signer 변형을 만들고 있습니다. 에어갭 변형에서는 승인자 키를 YubiKey에서 생성하는 것을 지원할 예정입니다. 귀사는 SKA를 온라인(핫) 지갑, 에어갭(콜드) 지갑, 또는 둘 다에서 쓰려 하십니까?
  >
  > TSB와 SKA 작업은 활발히 개발 중이고 우리에게 4분기에 약속된 우선순위입니다. 관심 있는 구성을 알려 주시면 더 분명한 일정 예상을 드리겠습니다.

- 질문별 답
  - ① HD: 시험·개발 완료, hsm-driver 다음 release에 들어감. secp256k1·Ed25519 둘 다. 문서는 곧 줄 수 있음. 저장 방식은 sealed 대신 동적 파생(③의 문장)이라 했고, sealed·persistent 중 무엇인지 그대로 답하지는 않았다.
  - ② Solana: driver는 hardened 파생으로 Solana HD를 지원. 지갑 API로 쓰려면 Dfns 제품 API 수정이 먼저 필요(시기는 말하지 않음).
  - ③ SKA: 9월 TSB·SKA PoC 연동 완료, hsm-driver 전체 지원 개발 중(4분기 우선순위). SKA 키는 HSM 안에 남아야 하고 sealed 저장을 쓸 수 없음(Securosys 제약). 쓰려면 TSB 라이선스 + 메시지 요청마다 승인자 역할의 SKA 키. 승인 대기 서명을 어떻게 다루는지는 답하지 않았다.
  - ④ TSB: Vault는 서명 연동·SKA 승인자로 검토하지 않음. 계획은 기존 HSM proxy 흐름으로 hsm-driver ↔ TSB 직접 연결. 지금은 개발 중(전체 지원 전).
- 조사 때 '추론' 두 줄이 회신으로 어떻게 됐나
  - "SKA 키는 sealed 저장에 못 들어가 Dfns + Securosys에서 SKA를 쓸 길이 안 보인다": sealed 불가는 맞음. HD는 sealed 대신 동적 파생으로 대부분 해결된다고 했고, SKA는 TSB 연동으로 개발 중.
  - "TSB를 Vault나 driver에 붙이려면 Dfns가 새 백엔드를 만들어야 한다": Vault 쪽은 검토 안 함. driver ↔ TSB를 HSM proxy 흐름으로 개발 중(9월 PoC, 4분기).
- 회신이 되물은 것(당시 — 우리 답은 아래 2026-11-08 답장)
  - 쓰임새와 SKA로 승인할 작업.
  - SKA를 온라인(핫)·에어갭(콜드)·둘 다 중 어디에 쓰려 하는지.
  - Securosys HD 지원의 우리 쪽 시험 일정.
- 그 밖에 회신이 알려 준 것: Securosys와 hsm-driver를 온라인 서버 구성으로 실제 운영하는 배포가 있음. Securosys·SKA·TSB를 쓰는 에어갭 Offline Signer 변형을 만드는 중이고, 거기서 승인자 키를 YubiKey에서 만드는 것을 지원할 예정.
- 우리 답 보냄(2026-11-08, 같은 대화) — 보낸 원문:

  > Thank you for the detailed update.
  >
  > On HD support, we do not have a testing timeline yet because our on-premise HSM setup is still under review. We will let you know once we have one. We would appreciate the documentation when it is ready.
  >
  > On SKA, nothing is decided yet, and we are looking at several cases. We are considering SKA for both online (hot) and air-gapped (cold) wallets. For example, key management operations such as blocking, unblocking, and policy changes would need SKA approval in both, while signing would need human approval only in cold wallets.
  >
  > Thank you.

- 그대로 옮긴 번역:

  > 자세한 진행 상황을 알려 주셔서 감사합니다.
  >
  > HD 지원은 우리 온프레미스 HSM 구성이 아직 검토 중이라 시험 일정이 아직 없습니다. 일정이 생기면 알려 드리겠습니다. 문서가 준비되면 받아 볼 수 있으면 좋겠습니다.
  >
  > SKA는 아직 정해진 것이 없고, 여러 경우를 살펴보고 있습니다. 우리는 SKA를 온라인(핫)과 에어갭(콜드) 지갑 둘 다에 쓰는 것을 검토하고 있습니다. 예를 들어 잠금, 해제, 정책 변경 같은 키 관리 작업은 둘 다에서 SKA 승인이 필요하고, 서명은 콜드 지갑에서만 사람 승인이 필요한 식입니다.
  >
  > 감사합니다.

- 메모: 아직 답 없는 것(HD 저장 방식 직접 답, SKA 승인 대기 서명 처리)은 남은 질문으로 둔다.
- 워크숍 후속 회신(2026-11-16, 사용자 휴가 중 다른 담당자가 진행한 워크숍 다음 날 Slack 회신): 원문·번역 [send/dfns-workshop-2026-11-16.en.md](send/dfns-workshop-2026-11-16.en.md) · [send/dfns-workshop-2026-11-16.md](send/dfns-workshop-2026-11-16.md)
  - 에어갭은 랙형(Securosys Primus)·데스크톱형(MacOS + YubiHSM) 둘 다 지원(DFNS-ANS-42).
  - SKA만 쓰면 승인자는 해시를 blind signing한다. SKA 승인자에게 거래 바이트·뜻을 보여 주는 Offline Signer·Validation Tool 버전 개발 중(DFNS-ANS-43).
  - 아직 답 없는 것: HSM 소개서 모델 D true air gap과 SKA 승인자용 Offline Signer·Validation Tool 버전이 같은 것인지. 위 HD 저장 방식·SKA 승인 대기 서명 처리도 그대로 남는다.
  - 시기는 묻지 않는다 — Dfns가 목표·개발 중을 이미 말한 항목(사용자 11-16).
