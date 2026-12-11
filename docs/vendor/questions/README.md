# 벤더 문의사항 (Dfns · Fireblocks)

> 기준일 2026-09-28 · 대상 네트워크 Ethereum·Base(테스트넷 포함) — MVP 범위.
> 새 설계(daw-bcm)와 두 벤더의 공식 문서·SDK 조사(2026-09-28), 벤더 제공 온프렘 자료(`docs/vendor/source/dfns/`), Codex 리뷰 결과만을 근거로 작성했다.
> 질문 ID(DQ-xx, FQ-xx)는 ADR·설계 문서가 참조하므로 바꾸지 않는다. 삭제한 번호는 재사용하지 않는다.
> 용어: Dfns 온프렘 배포·구성도에서 Baseline 비밀 백엔드 문맥의 "Vault"는 HashiCorp Vault다(DFNS-ONPREM-03). Dfns의 수탁 리소스 Vault(DFNS-VAULT-01)는 BCM이 쓰지 않으며(ADR-0014), 우리가 받은 온프렘 자료에서는 그 설명이 확인되지 않는다. Fireblocks의 "vault 계정"(FB-VAULT-01)은 또 다른 개념이다.

## 주제별 문서

| 주제 | 문서 | Dfns | Fireblocks | P0 |
|---|---|---|---|---|
| 확정(finality)·reorg | [finality.md](finality.md) | DQ-03, DQ-15, DQ-19, DQ-20, DQ-41 | FQ-06, FQ-13 | 5 |
| 제출·멱등·실패 복구 | [submission.md](submission.md) | DQ-04, DQ-05, DQ-13, DQ-18 | FQ-07, FQ-12 | 5 |
| 지갑·주소 생성 | [wallet.md](wallet.md) | DQ-17, DQ-33, DQ-43, DQ-47, DQ-50 | FQ-14, FQ-16, FQ-17, FQ-18, FQ-19 | 6 |
| 웹훅·이력 대사 | [webhooks.md](webhooks.md) | DQ-07, DQ-09, DQ-14, DQ-16, DQ-29, DQ-38, DQ-39, DQ-44 | FQ-02, FQ-04, FQ-15, FQ-20, FQ-21, FQ-22, FQ-23, FQ-24 | 4 |
| SDK | [sdk.md](sdk.md) | DQ-01, DQ-02 | FQ-01, FQ-03 | 0 |
| Dfns 온프렘(AWS-Native)·자체 노드 | [onprem.md](onprem.md) | DQ-10, DQ-21, DQ-22, DQ-23, DQ-24, DQ-25, DQ-26, DQ-27, DQ-28, DQ-30, DQ-31, DQ-32, DQ-34, DQ-35, DQ-36, DQ-37, DQ-40, DQ-51 | — | 5 |
| 배포·운영 | [operations.md](operations.md) | DQ-11, DQ-12, DQ-48, DQ-49 | FQ-05, FQ-11, FQ-34 | 1 |
| 후속(M5): 정책·서명·가스 | [m5-policy.md](m5-policy.md) | DQ-42, DQ-45 | FQ-08, FQ-09, FQ-10, FQ-25, FQ-26, FQ-27, FQ-28, FQ-29, FQ-30, FQ-31 | 0 |

합계 Dfns 48건, Fireblocks 32건, P0 26건. 1차 운영 대상이 Dfns 온프렘이므로(ADR-0007) Dfns P0와 온프렘 문의를 먼저 보낸다.

**직접 시험 먼저(2026-10-06 사용자 결정)**: API로 관찰할 수 있는 동작은 벤더에 묻기 전에 impl 계약 테스트로 확인한다(실행은 사용자 지시). 관찰은 지금 동작일 뿐 보장이 아니므로, 보장·정책·일정은 계속 벤더 답이 필요하다. Fireblocks 미문의 질문 가운데 시험 대상은 FQ-06·FQ-12·FQ-14·FQ-17(남은 것) — FQ-07은 종결(2026-10-22 사용자 결정, 거래 생성에 `Idempotency-Key`를 쓰지 않음 — [submission.md](submission.md) FQ-07)·FQ-18이다. 시험은 고른 조건에서 받은 응답만 확인하고, 공식 제약·우선순위·보장은 질문마다 벤더 답이 필요한 항목으로 남는다 — 각 질문의 "직접 시험" 줄에 시험 항목과 벤더 답이 필요한 항목을 나눠 적었다. 나머지(FQ-01·02·03·05·08·09·10·11·13·15·16·19와, 2026-10-11에 더한 FQ-20~23)는 보장·정책·일정이거나 실패 상황을 일부러 만들기 어려워 벤더 답이 필요하다. FQ-04는 공개 문서로 답이 나와 묻지 않는다(webhooks.md). 관찰을 설계 근거로 쓰려면 비밀을 뺀 요청·응답, 시각, 환경, 조건을 남기고 사용자 승인 뒤 evidence로 등록한다. 그 전에는 설계·자동화 근거로 쓰지 않는다.

**담당자 전달용 묶음**: [send/dfns-2026-09-28.md](send/dfns-2026-09-28.md) · 영문 [send/dfns-2026-09-28.en.md](send/dfns-2026-09-28.en.md) — Dfns 33건(P0 17·P1 12·P2 4)의 문안과 출처 링크만 모음. 내부 근거 ID는 뺐다. 원본을 고치면 묶음도 다시 만든다.
묶음은 **카테고리 순**이고, 카테고리 안에서는 소분류·업무 흐름 순이다. 제목에 `[P0]`~`[P2]`를 붙인다.

| 카테고리 | 소분류 → 질문 순서 |
|---|---|
| 1. 인프라·배포 (10) | 자체 노드 DQ-32·23·24 → DR DQ-31 → 배포·설정 DQ-30·26·25·28·34·35 |
| 2. API 동작 (18) | 공통 전제 DQ-10 → 지갑 DQ-17·33 → 제출·멱등·실패 DQ-13·05·04·18 → 확정·reorg DQ-03·19·15·20 → 웹훅·이력 DQ-16·09·29·07·14 → 부가 기능 DQ-27·11 |
| 3. SDK·release (5) | release·API 명세 DQ-21 → Java SDK DQ-22·01·12·02 |

걸치는 항목: DQ-12는 Signer(SDK)와 rate limit(인프라)을 함께 묻지만 SDK에, DQ-10은 온프렘 질문이지만 API 동작이 같은지를 묻으므로 API에, DQ-28은 웹훅이지만 온프렘 설정값을 묻으므로 인프라에 둔다.

**1차 질문(Slack)**: [send/dfns-first-contact.md](send/dfns-first-contact.md) · 영문 [send/dfns-first-contact.en.md](send/dfns-first-contact.en.md) — 인사 본 메시지 + 스레드 답글로 환경·도구 4건(질문 ID 5개): DQ-21+DQ-10(공개 문서와 온프렘의 차이) → DQ-01(Java SDK, 주 언어 Kotlin) → DQ-32(노드 준비 전 진행) → DQ-30(handbook·runbook 사전 열람, AWS-Native·Baseline). **설계 후속**: [send/dfns-followup-design.md](send/dfns-followup-design.md) · 영문 [send/dfns-followup-design.en.md](send/dfns-followup-design.en.md) — 환경·도구 회신 뒤 같은 스레드에 5건: DQ-13(`externalId` 유일 범위) → DQ-05(`externalId`로 조회) → DQ-19(출금 확정) → DQ-15(reorg) → DQ-04(`Failed`). Slack 문안은 첫 대화용으로 어조를 다듬어 문장이 정본과 다르고, 정본 일부는 2단계로 미뤘다(검토본 상단 메모). 나머지 21건은 기술 담당자가 연결되면 전체 묶음으로 보내며, 전체 묶음에는 "1차 질문"·"설계 후속" 표시를 붙인다. 모든 묶음은 주제별 파일에서 다시 만든다.

**설계 후속 2**: [send/dfns-followup-design-2.md](send/dfns-followup-design-2.md) · 영문 [send/dfns-followup-design-2.en.md](send/dfns-followup-design-2.en.md) — 2026-09-30 보냄. API 동작 회신 스레드에 3건: DQ-17·DQ-33(지갑 생성 복구) → DQ-16(웹훅 서명 대상) → DQ-29(누락 이벤트 복구).

**신규 지갑 벤더 질의**: 먼저 [send/new-vendor-rfi-2026-10-14.md](send/new-vendor-rfi-2026-10-14.md)(필수 조건 24문항, 원문과 달라진 점 [send/new-vendor-rfi-2026-10-14-changes.txt](send/new-vendor-rfi-2026-10-14-changes.txt)) → 후보가 추려지면 후속 [send/new-vendor-tech-followup-2026-10-14.md](send/new-vendor-tech-followup-2026-10-14.md)(연동·운영 세부 34문항, 먼저 보낸 질의와 겹치지 않게). 둘 다 아직 보내지 않음. Dfns·Fireblocks가 아닌 신규 벤더(은행 자체 설치형)용이고 질문 ID(DQ·FQ) 체계 밖이다. 같은 이름의 .txt는 발송용 본문 사본.

**규모 문의(예산 산정)**: [send/dfns-sizing-2026-09-30.md](send/dfns-sizing-2026-09-30.md) · 영문 [send/dfns-sizing-2026-09-30.en.md](send/dfns-sizing-2026-09-30.en.md) — 아직 보내지 않음(예산 질문은 나중에). 환경·도구 스레드에 1건: DQ-35(참조 배포 자원 목록·부하 기준·월 비용·개발 환경 최소 구성, HSM 경로 규모).

**답장 1·2(2026-09-30 회신에)**: [send/dfns-followup-2026-09-30.md](send/dfns-followup-2026-09-30.md) · 영문 [send/dfns-followup-2026-09-30.en.md](send/dfns-followup-2026-09-30.en.md) — 2026-09-30 보냄. 단, 답장 1의 3번(DQ-34)은 보내지 않았다(2026-10-01 정정). 답장 1(환경·도구 스레드): DQ-32 로컬 노드 사유 설명(더 묻지 않음) → DQ-30 업그레이드 전환 중 동작 → DQ-34 새 버전 받는 경로. 답장 2(API 동작 스레드): 감사 인사.

**구성도 검토 요청**: [send/dfns-diagram-review-2026-09-30.md](send/dfns-diagram-review-2026-09-30.md) · 영문 [send/dfns-diagram-review-2026-09-30.en.md](send/dfns-diagram-review-2026-09-30.en.md) — 2026-09-30 보냄. 인프라 구성도·배포 절차도 벤더용 영문 PNG([../diagrams/confluence/](../diagrams/confluence/README.md), 내부 근거 ID 제외·보안 표시)를 스레드에 붙여 틀리거나 빠진 곳을 확인 요청.

**구성도 재검수 요청**: [send/dfns-diagram-rereview-2026-10-01.md](send/dfns-diagram-rereview-2026-10-01.md) · 영문 [send/dfns-diagram-rereview-2026-10-01.en.md](send/dfns-diagram-rereview-2026-10-01.en.md) — 2026-10-01 보냄(지난 검토 스레드 답글, 답글 1·2 모두). 검토 회신을 반영한 인프라 구성도·배포 절차도와 새 서명 영역 상세(벤더용 영문 PNG 세 장)를 지난 검토 스레드에 붙여 다시 확인 요청. 질문은 Keyshares DB 스펙 한 줄뿐이다(2026-10-01 사용자 — 배치는 우리 설계에 영향이 없어 묻지 않고, 스펙만 묻는다).

**구성도 재검수 회신(2026-10-02)**: [dfns-diagram-rereview-2026-10.md](dfns-diagram-rereview-2026-10.md) — 고칠 곳 6건(인프라 3·배포 2·서명 상세 1)과 Keyshares DB 스펙 답. 근거 등록(DFNS-ANS-22·DFNS-ANS-23·DFNS-ANS-24·DFNS-ANS-25) 뒤 세 구성도에 반영했다(2026-10-02).

**Offline Signer 배치 형태 회신(2026-10-02)**: [dfns-offline-signer-2026-10.md](dfns-offline-signer-2026-10.md) — cold wallet은 Mac M5 + Yubico USB 또는 Linux + Thales(둘 다 FIPS 140-3), 비용·하드닝이 다름. DFNS-ANS-26 등록 완료, Offline Signer 그림의 배치 형태 칸과 요약 표에 반영(2026-10-02).

**고친 구성도·validation gate 배치·대략 규모(2026-10-02)**: [send/dfns-followup-2026-10-02-gate.md](send/dfns-followup-2026-10-02-gate.md) · 영문 [send/dfns-followup-2026-10-02-gate.en.md](send/dfns-followup-2026-10-02-gate.en.md) — 2026-10-02 보냄(재검수 회신 스레드 답글 1·2 모두). 재검수 회신 스레드에 답글로, 고친 그림 세 장과 짧은 질문 두 개: gate를 어디에 둘지 우리가 정하는지, 예산용 대략 규모(Keyshares DB PostgreSQL, EKS 노드·MSK·Aurora·ElastiCache). 자세한 규모 질문(DQ-35)은 그대로 둔다.

**validation gate 배치·대략 규모 회신(2026-10-06)**: [dfns-gate-sizing-2026-10.md](dfns-gate-sizing-2026-10.md) — 고친 구성도 세 장은 회신에 추가 수정 언급 없음 — 사용자 확인으로 통과 정리. gate 배치는 고객이 정한다(조건: signer·driver에서 닿을 것, 서명 경로라 지연·장애가 서명에 영향, 같은 region·VPC에 replica 2개 이상 권장, TLS·mTLS와 선택 공유 비밀값, Nitro는 signer 시작 전 설정). 참조 배포 기본 규모(EKS·서명 계층·Nitro·HSM 노드, Aurora·MSK·ElastiCache·기타). DFNS-ANS-27·DFNS-ANS-28 등록 완료(2026-10-06).

**체인 사건 식별 되묻기(DQ-09, 2026-10-01)**: [send/dfns-followup-2026-10-01.md](send/dfns-followup-2026-10-01.md) · 영문 [send/dfns-followup-2026-10-01.en.md](send/dfns-followup-2026-10-01.en.md) — 보내지 않기로 함(2026-10-01) — SaaS 입금 1건에서 ERC-20 `index`가 체인의 log index와 같아 묻지 않는다(webhooks.md DQ-09, 관찰 한계는 그곳에 적음). DQ-17·DQ-33은 묻지 않는다(지금 설계로 안전 — 목록에서 못 찾으면 다시 만들고, 키 하나에 네트워크마다 지갑 하나라 중복이 생기지 않는다. ADR-0027, 2026-10-08 전에는 '못 찾으면 보류'였다).
  - 이전 계획(역사 메모): 2026-10-01 사용자 결정으로 DQ-09(EVM 웹훅의 index가 항상 오는지, 같은 거래의 같은 금액 이동을 구별하는 필드) 한 건만 보내려 했으나, 입금 관찰 뒤 보내지 않기로 바꿨다.

**감사 답장(2026-10-01)**: [send/dfns-thanks-2026-10-01.md](send/dfns-thanks-2026-10-01.md) · 영문 [send/dfns-thanks-2026-10-01.en.md](send/dfns-thanks-2026-10-01.en.md) — 답장 1·2·3 모두 2026-10-01 보냄. 구성도 검토 회신, 업그레이드 동작 답, 설계 후속 2 답에 각각 감사(설계 후속 2에는 테스트로 확인한 뒤 이어서 묻겠다고 알림). (웹훅 중복 id 되묻기는 보내지 않기로 했다.)

**웹훅 중복 id 되묻기**: [send/dfns-followup-webhook-id.md](send/dfns-followup-webhook-id.md) · 영문 [send/dfns-followup-webhook-id.en.md](send/dfns-followup-webhook-id.en.md) — 보내지 않음(2026-10-01 결정, 설계에 영향 없는 확인 질문 — 워크숍 후보). 업그레이드 답 스레드에 2건(문서로 이해한 것과 우리 방식을 밝히고 확인받는 형식): DQ-07(data 안의 대상 값으로 중복을 거르는 방식이 맞는지, pod 인계 재전송 때 Webhook Event ID 유지) → DQ-28(재시도가 끝난 이벤트를 Wallet History로 되찾는 방식이 온프렘에서도 맞는지).

**Slack 답장**: [send/dfns-reply-runbook-2026-09-29.md](send/dfns-reply-runbook-2026-09-29.md) · 영문 [send/dfns-reply-runbook-2026-09-29.en.md](send/dfns-reply-runbook-2026-09-29.en.md) — DQ-30 runbook 중간 회신(계약·evaluation agreement 전 공유 제한)에 대한 답장: 일부(목차·가린 발췌)로 충분하다고 답하고 발췌 주제 2개(업그레이드, DR)를 요청.

**AA 질문(2026-11-03, DQ-45·DQ-48·DQ-49)**: [send/dfns-aa-2026-11-03.md](send/dfns-aa-2026-11-03.md) · 영문 [send/dfns-aa-2026-11-03.en.md](send/dfns-aa-2026-11-03.en.md) — 보냄(2026-11-05, DQ-45·DQ-48·DQ-49 문의함). DQ-45 회신(2026-11-05), DQ-48 회신(2026-11-05, gas station 업체·연결 방식 후속 대기), DQ-49 회신(2026-11-06). 서비스 계정을 정책 승인자로, Dfns가 가스를 내고 청구하는 방식, Fee Sponsor 위임 계약(공식 주소·변경 알림·멈춤 장치). DQ-43은 보류(고객 주소는 AA로 만들지 않음), DQ-44·DQ-47은 4337 시험 때 다시, DQ-50은 묻지 않음(감시 전 입금은 추적 안 됨, 2026-11-05). 온프렘 지원과 SaaS 시험으로 확인한 동작은 묻지 않는다.

**HSM 경로 Securosys 질문(2026-11-05, DQ-51)**: 문서 없음, 보낸 원문·번역은 [onprem.md](onprem.md) DQ-51 — 보냄(2026-11-05, AA 질문과 같은 대화에 이어). 회신 받음(2026-11-08, DFNS-ANS-36·DFNS-ANS-37): Securosys HD는 개발 완료·hsm-driver 다음 release(secp256k1·Ed25519), Solana는 hardened 파생·지갑 API 수정 필요, TSB·SKA는 9월 PoC·4분기 개발, SKA 키는 sealed 불가, Vault는 검토 안 함 — 쓰임새·핫/콜드·HD 시험 일정을 되물음. 우리 답 보냄(2026-11-08): HD 시험 일정은 아직 없음·문서 요청, SKA는 핫·콜드 둘 다 검토(키 관리 작업은 둘 다 SKA 승인, 서명 사람 승인은 콜드만) — Dfns 회신 대기(문서). 워크숍 후속 회신(2026-11-16)으로 SKA·에어갭 일부 답, 시기는 묻지 않음(사용자 11-16). Securosys HD 계획·곡선·저장 방식, HSM Ed25519 hardened 전용과 `deriveFrom`(Solana), SKA 키 생성·사용·sealed·승인 대기, TSB를 Vault 또는 driver에 HSM proxy로.

**Dfns 워크숍 후속 회신(2026-11-16)**: [send/dfns-workshop-2026-11-16.md](send/dfns-workshop-2026-11-16.md) · 영문 [send/dfns-workshop-2026-11-16.en.md](send/dfns-workshop-2026-11-16.en.md) — 사용자 휴가 중 우리 쪽 다른 담당자가 진행한 워크숍의 정리 글과 Dfns Slack 회신(DFNS-ANS-38 ~ DFNS-ANS-43). Offline Signer 이중 래핑·HSM 활성화 조건, Validation Tool, 핫 서명 공통 통제, 에어갭 랙형·데스크톱형, SKA blind signing과 승인자용 버전 개발. DQ-51에 일부 반영.

**ECDSA pre-signature 문의(2026-10-06, DQ-36)**: [send/dfns-presignature-2026-10-06.md](send/dfns-presignature-2026-10-06.md) · 영문 [send/dfns-presignature-2026-10-06.en.md](send/dfns-presignature-2026-10-06.en.md) — 보류(M3 설계 때 판단, 2026-10-06 사용자 결정), 보내지 않음. 온프렘 기본 사용 여부·validation gate를 켰을 때 서명 지연·키 재사용(signingKey.id) 키에서 사용 가능 여부 세 가지.

**직접 시험 기록 — 계정 추상화(2026-11-02)**: [aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md) — Fireblocks 테스트넷·Dfns SaaS sandbox, Ethereum Sepolia·Base Sepolia, USDC·시험 토큰. 두 벤더 키 모두 4337 스마트 계정 주인으로 두 이동을 한 userOp로 실행했고 하나가 실패하면 둘 다 안 움직였다(Fireblocks는 정책이 허용한 `TYPED_MESSAGE` EIP-712로만, `RAW`는 정책에 막힘). 7702는 이번 시험에서 Dfns 실행만 확인했고(대납 `UserOperations`·type 4 `authorizationList`), Fireblocks는 Gasless 설정이 없어(1455) 실행 여부를 확인하지 못했다. 1회 관찰이다. Dfns는 주소 감시로 스마트 계정 잔고·이력·웹훅이 보였다. 근거 ID 없음(등록 전).

**직접 시험 기록 — 계정 추상화 2(2026-11-03)**: [aa-direct-test-2026-11-03.md](aa-direct-test-2026-11-03.md) — Fireblocks 테스트넷·Dfns SaaS sandbox, Base Sepolia, USDC. Safe + Safe4337Module(EntryPoint v0.7)에서 EIP-712 서명만으로, 같은 주소의 주인을 Dfns 키에서 Fireblocks 키로 바꿨고 옛 주인 서명은 거절됐다. 한 계정에서 nonce 키가 다른 userOp를 동시에 내면 모두 실행됐고, 같은 키 다음 순번을 동시에 내면 거절됐다. 스마트 계정이 보낸 입금의 보낸 주소는 두 벤더 모두 스마트 계정(Fireblocks `source.type`은 `UNKNOWN`)이었다. 1회 관찰이다. 근거 ID 없음(등록 전).

**직접 시험 기록 — 계정 추상화 3, Dfns 서명 정책(2026-11-03)**: [aa-policy-direct-test-2026-11-03.md](aa-policy-direct-test-2026-11-03.md) — Dfns SaaS sandbox. 시험 지갑에만 건 `Wallets:Sign` 정책(Block)에서 SafeOp `Eip712` 서명은 금액 한도·받는 주소 허용 목록 규칙 모두 금액·주소와 관계없이 막혔다("Cannot evaluate the amount on a signature request."·"Recipient address cannot be inferred from a signature request."). 같은 정책에서 Transfer API 송금은 한도 아래·허용 주소면 나갔고 한도 위·허용 밖이면 막혔다. 승인 대기는 서비스 계정 승인자를 둘 수 없어 보지 않았다. Fireblocks는 문서만 봤다. 1회 관찰이다. 근거 ID 없음(등록 전).

**직접 시험 기록 — 계정 추상화 4, Dfns 주소 감시 웹훅 전달 시점(2026-11-03)**: [aa-watch-direct-test-2026-11-03.md](aa-watch-direct-test-2026-11-03.md) — Dfns SaaS sandbox, Base Sepolia, USDC. 스마트 계정에서 주소 감시 주소와 Dfns 지갑으로 같은 블록에 보낸 입금 3회에서, 주소 감시·지갑 웹훅 모두 사건 시각은 블록 뒤 약 3~4초, 보낸 시각은 블록 뒤 20~50초였고 우리 수신은 보낸 뒤 1초 안이었다. 주소 감시 이력에는 블록 시각만 있다. 3회 관찰이다. 근거 ID 없음(등록 전).

**직접 시험 기록 — Fireblocks 공용 Co-Signer 콜백 등록과 SafeOp 서명(2026-11-03)**: [cosigner-direct-test-2026-11-03.md](cosigner-direct-test-2026-11-03.md) — Fireblocks 테스트넷 workspace. 공용 Co-Signer 콜백은 콘솔에서 등록을 요청할 수 있고 적용에는 workspace owner 승인이 필요했다. 승인 전 SafeOp `TYPED_MESSAGE`는 `COMPLETED`(콜백을 거치지 않았다는 것은 추론, 콜백 서버 기록 미확인). 등록하려던 콜백 서버의 로컬 요청 검증키 파일이 공용 Co-Signer 키와 달라 적용 전에 멈췄다. 같은 SafeOp를 다시 요청하면 정책의 서명자를 바꾼 뒤에도 앞 서명이 그대로 돌아왔다(서명 캐시, FQ-30 일부 답). 서명자를 콜백이 걸린 다른 API user로 바꾼 새 메시지는 `AUTHORIZATION_FAILED`(사용자 관찰: 콜백 서버 미배포로 보임, 원인은 추론). 콜백 서버 배포 뒤 새 메시지에서는 콜백 본문에 SafeOp EIP-712 전체(`callData` 포함)가 요청과 같게 왔고 서명할 해시 칸은 없었다(FQ-28 답, FQ-29 일부 답). Fireblocks가 붙인 정책 칸은 `dst` = 토큰 컨트랙트, `amount` = uint256 최대였다. 그 요청도 `AUTHORIZATION_FAILED` — 콜백 서버의 DB 저장 실패 뒤 `requestId` 없는 `REJECT` 응답(사용자 로그 확인, 무효 응답 처리는 추론). 콜백 서버를 고친 뒤에는 콜백 승인 → 서명 `COMPLETED`, 서명은 SafeOp digest에 대해 시험 vault 주소로 복원됐다. `REJECT`·`RETRY`(FQ-31)는 보지 못했다. 1회 관찰이다. 근거 ID 없음(등록 전).

**직접 시험 기록 — Dfns 정책과 거래 서명·컨트랙트 호출(2026-11-03)**: [tx-policy-direct-test-2026-11-03.md](tx-policy-direct-test-2026-11-03.md) — Dfns SaaS sandbox, Base Sepolia·Ethereum Sepolia. 받는 주소 허용 목록·자산 단위 금액 한도(Block)에서 거래 서명(`kind` `Transaction`)은 늘 막혔고, Broadcast는 단순 ETH 송금만 받는 주소를 읽고 토큰 `transfer` 직접 호출·Safe `execTransaction`은 늘 막혔다. Transfer API는 규칙대로 갈렸다. 1회 관찰이다. 근거 ID 없음(등록 전).

**직접 시험 기록 — 계정 추상화 5, Safe 가드·모듈 가드(2026-11-03)**: [aa-guard-direct-test-2026-11-03.md](aa-guard-direct-test-2026-11-03.md) — Base Sepolia, Safe4337Module v0.3.0, 시험 전용 가드 컨트랙트. Safe v1.4.1 거래 가드는 주인 `execTransaction`을 막았지만(시뮬레이션) userOp는 막지 못했다. Safe v1.5.0 모듈 가드는 userOp의 받는 주소·한도를 걸렀고(번들러 추정에서 거절, 그대로 내면 userOp 실패·가스만 씀), userOp로 규칙을 떼는 것도 막았다. 주인 `execTransaction`으로 떼는 것은 막지 않았다(시뮬레이션). Fireblocks Co-Signer 콜백 시험은 정책 서명자 지정·콜백 서버 때문에 시작 전에 막혔다(FQ-28~31 미문의). 1회 관찰이다. 근거 ID 없음(등록 전).

**직접 시험 기록 — 한 거래 안 여러 토큰 이동의 웹훅·조회와 순서 칸(2026-11-04)**: [batch-tx-events-direct-test-2026-11-04.md](batch-tx-events-direct-test-2026-11-04.md) — Dfns SaaS sandbox·Fireblocks 테스트넷, Base Sepolia, USDC·미등록 시험 토큰. Safe userOp 하나(이동 8건)와 벤더 지갑의 Multicall3 묶음에서, Dfns는 이동마다 이력 줄·웹훅 하나(`index` = logIndex, 받은 차례·목록 차례는 logIndex 차례 아님), Fireblocks는 바깥에서 들어온 USDC 이동마다 들어온 거래 하나(미등록 토큰은 기록 없음)(`blockchainIndex` = logIndex, 목록은 역순)였다. Fireblocks vault가 `CONTRACT_CALL`로 보낸 묶음은 거래 하나의 `networkRecords`로만 나오고 순번 칸이 없었다. 근거 ID 등록 전.

**직접 시험 기록 — 보내는 일반 송금의 logIndex·블록 번호 칸(2026-11-04)**: [outgoing-index-direct-test-2026-11-04.md](outgoing-index-direct-test-2026-11-04.md) — Dfns SaaS sandbox·Fireblocks 테스트넷, Base Sepolia, USDC. Fireblocks 송금 거래는 `COMPLETED`부터 `blockchainIndex`·`blockInfo.blockHeight`가 있었고(이번 logIndex는 모두 0), vault끼리 송금은 조회·저장본에 송금 거래 하나만 보였다. Dfns 송금 조회·`wallet.transfer.*` 웹훅에는 logIndex·블록 칸이 없고, 지갑 이력·`wallet.blockchainevent.detected`에는 보낸 쪽·받는 쪽 모두 `index`·`blockNumber`가 있었다. 근거: DFNS-TX-25(Dfns 쪽), Fireblocks 쪽은 등록 전.

**직접 시험 기록 — KRWK·USDC의 ERC-3009·ERC-2612 함수와 EIP-712 도메인(2026-11-06)**: [token-auth-direct-test-2026-11-06.md](token-auth-direct-test-2026-11-06.md) — 읽기만(Ethereum Sepolia·Base Sepolia 테스트넷 컨트랙트). USDC는 3009·2612 선택자와 읽기 함수가 있고 도메인 "USDC"·"2", KRWK는 2612 `permit` 선택자와 읽기 함수만 있고 3009 선택자는 없으며 도메인 version은 "1"(name은 네트워크마다 다름). 송금 함수 실행은 확인 전. 근거 ID 등록 전.

**집금·대납 방법 조사와 시험 계획(2026-11-06)**: [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md)(벤더 기능 관점 조사, 직접 시험 S1~S11 목록), [sweep-tests-plan-2026-11-06.md](sweep-tests-plan-2026-11-06.md)(단계 목록).

**직접 시험 기록 — ERC-3009 집금의 벤더 기록(2026-11-06)**: [sweep-3009-direct-test-2026-11-06.md](sweep-3009-direct-test-2026-11-06.md) — Dfns SaaS sandbox·Fireblocks 테스트넷, Ethereum Sepolia, USDC. 입금 지갑 `Eip712` 서명을 바깥 relayer·같은 org relayer(Multicall3 묶음, 한 건 실패)가 제출하면 Dfns는 입금 지갑 `Out`·옴니버스 `In`이 이동마다(`index` = logIndex) 나오고 송금 기록은 없음. Fireblocks 입금 vault의 `TYPED_MESSAGE`는 공용 정책에 막혀 멈춤(바꿀 규칙만 적음). 같은 workspace vault가 낸 묶음은 바깥 주소에서 옴니버스 vault로 온 이동도 들어온 거래가 없고 `networkRecords`의 `UNKNOWN` 출발만(보낸 주소·logIndex 없음). 근거 ID 등록 전.

**직접 시험 기록 — ERC-2612 permit 집금의 벤더 기록(2026-11-06)**: [sweep-permit-direct-test-2026-11-06.md](sweep-permit-direct-test-2026-11-06.md) — Dfns SaaS sandbox, Ethereum Sepolia. USDC는 `permit`·`transferFrom` 두 거래로 집금됨, KRWK는 `permit` 실행만 확인(집금은 시험 안 함). Dfns 이동 이력·`detected` 웹훅엔 `transferFrom` 이동만 3009와 같은 모양으로 나오고, `permit`은 Dfns relayer로 낸 경우 그 거래 기록·`wallet.transaction.*`만 남음. Fireblocks는 입금 vault 서명 정책 막힘으로 하지 않음. 근거 ID 등록 전.

**직접 시험 기록 — relayer만 벤더 대납으로 3009 집금 제출(2026-11-06)**: [sweep-relayer-sponsor-direct-test-2026-11-06.md](sweep-relayer-sponsor-direct-test-2026-11-06.md) — Dfns SaaS sandbox·Fireblocks 테스트넷, Ethereum Sepolia. ETH 0인 relayer가 Dfns `UserOperations` + `feeSponsorId`, Fireblocks `useGasless` `CONTRACT_CALL`(Multicall3)로 입금 지갑 3009 둘을 제출해 성공. 위임은 relayer만, 입금 지갑 코드는 `0x` 그대로. Fireblocks는 같은 txHash로 relay vault 거래가 따로 생기고 이동은 그 거래 `networkRecords`에만. 근거 ID 등록 전.

**직접 시험 기록 — 집금 서명 정책(Dfns 지갑 태그)과 Fireblocks Gas Station(2026-11-06)**: [sweep-policy-gasstation-direct-test-2026-11-06.md](sweep-policy-gasstation-direct-test-2026-11-06.md) — Dfns SaaS sandbox·Fireblocks 테스트넷, Ethereum Sepolia. Dfns `Wallets:Sign` 정책을 `walletTags`로 걸면 태그 단 입금 지갑의 `Eip712` 서명만 막히고 `policy.triggered` 웹훅에 EIP-712 전체가 옴, 서비스 계정 승인자는 꺼져 있음. Fireblocks `autoFuel` vault에 입금되면 충전 거래가 생기나 공용 정책에 막힘(바꾸지 않음), Message parameters·Co-Signer 검사는 시작 전 멈춤. 근거 DFNS-POL-02·FB-TX-56(직접 시험).

**직접 시험 기록 — Fireblocks 집금 다시 하기(공용 정책 규칙 게시 뒤, 2026-11-06)**: [sweep-fb-rerun-direct-test-2026-11-06.md](sweep-fb-rerun-direct-test-2026-11-06.md) — Fireblocks 테스트넷, Ethereum Sepolia, USDC·KRWK. 입금 vault `TYPED_MESSAGE`(3009·permit) 서명이 통과했고, 입금 vault 쪽 출금 거래는 생기지 않음(출발 목록엔 서명만, 잔고는 맞음). 바깥 relayer가 내면 옴니버스에 `source` `UNKNOWN`·`sourceAddress` = 입금 vault 주소인 들어온 거래, 같은 workspace vault relayer면 그 거래 `networkRecords`에 입금 vault 출발 줄과 `UNKNOWN` 도착 줄이 따로. Gas Station 충전 뒤 일반 `TRANSFER` 집금 됨. Message parameters는 정책 응답으로 알 수 없음. 근거 FB-TX-47·FB-TX-48·FB-TX-56(직접 시험).

**직접 시험 기록 — Fireblocks Co-Signer 콜백으로 입금 vault 3009 서명 거르기(S6, 2026-11-06)**: [sweep-fb-cosigner-direct-test-2026-11-06.md](sweep-fb-cosigner-direct-test-2026-11-06.md) — Fireblocks 테스트넷, Ethereum Sepolia, USDC. 공용 `TYPED_MESSAGE` 규칙의 서명자를 Co-Signer API user로 바꾸자 콜백이 3009 받는 주소로 판단했다 — 옴니버스면 APPROVE → 서명 `COMPLETED`·집금, 아니면 REJECT → `CANCELLED` / `REJECTED_BY_USER`. 콜백 본문엔 EIP-712 원문, Fireblocks가 푼 3009 내용(`trustedEnrichment`), 걸린 규칙(`capturedRuleV2`)이 온다. USDC·KRWK `Permit`도 spender·금액·토큰으로 풀었고, 3009 함수가 없는 KRWK 도메인의 3009 모양 서명에도 3009 `messageType`이 왔다. 1회 관찰, 근거 FB-COSIGN-04·FB-COSIGN-05.

**직접 시험 기록 — Simple7702Account 위임 Dfns 지갑의 EntryPoint v0.8 userOp(2026-11-06)**: [aa-7702-userop-direct-test-2026-11-06.md](aa-7702-userop-direct-test-2026-11-06.md) — Dfns SaaS sandbox, Ethereum Sepolia, USDC. initCode 없이 `executeBatch` 두 이동이 한 userOp로 실행됐고(서명은 Dfns `Eip712`·`Hash` 둘 다 됨), 잔고 초과 묶음은 success false로 전체 되돌림. 공개 번들러는 가스 한도를 모자라게 잡아 실패해 직접 `handleOps`로 냄. Dfns엔 체인 이동이 이력·웹훅으로 남고 지갑 거래 목록은 비어 있음. 1회 관찰, 근거 등록 전.

**직접 시험 기록 — Dfns 승인 정책으로 입금 지갑 집금 서명 거르기(2026-11-06)**: [sweep-dfns-approval-direct-test-2026-11-06.md](sweep-dfns-approval-direct-test-2026-11-06.md) — Dfns SaaS sandbox, Ethereum Sepolia, USDC·KRWK. 지갑 태그 `RequestApproval` 정책에 3009·permit `Eip712` 서명이 승인 대기로 걸렸고, 사람 승인 → `Signed`, 거절 → `Rejected`. 승인 객체·웹훅엔 EIP-712 원문만 있고 풀어 둔 칸은 없다. 서비스 계정 승인자는 Dfns가 켠 뒤 원문을 읽어 자동 승인·거절이 됐다(시작자 승인은 `initiatorCanApprove` true일 때만). 1회 관찰, 요청·승인 계정을 나눠도 됐다(승인 전용 계정은 읽기·결정만, 사람이 대시보드에서 만듦). 근거 DFNS-POL-03·DFNS-POL-04·DFNS-POL-05·DFNS-POL-06·DFNS-POL-07·DFNS-AUTH-02.

**조사 기록 — 운영 스테이블 코인 집금 호환 검증 소스 확인(2026-11-06)**: [token-sweep-compat-source-check-2026-11-06.md](token-sweep-compat-source-check-2026-11-06.md) — USDC·RLUSD·USDT·JPYC 메인넷, Sourcify 검증 소스(온체인 호출 아님). USDC·JPYC는 3009·2612 둘 다, RLUSD는 2612만, USDT는 둘 다 없음. 근거 등록 전.

**직접 시험 기록 — nonce 배정(2026-10-27)**: [nonce-direct-test-2026-10-27.md](nonce-direct-test-2026-10-27.md) — Fireblocks 테스트넷·Dfns SaaS sandbox, USDC 0.01. 두 벤더 모두 동시 제출에 nonce를 빈칸 없이 붙이고(순서는 요청 순서와 다름), 앞 거래가 막혀도 뒤 거래를 바로 전파해 함께 막히며, 전파 전 실패는 nonce를 쓰지 않았다. Dfns의 txHash 있는 Failed가 revert가 아니라 같은 nonce 거래에 밀려난 경우가 있었다(DQ-04 회신과 다름). 취소: Dfns Cancel은 동작해 뒤 전송도 함께 풀렸고, Fireblocks drop은 API·콘솔 모두 INVALID_FEE로 실패(FQ-27 문의 2026-10-27 보냄). FB-TX-41·FB-TX-42·FB-TX-43·FB-TX-44·DFNS-TX-20·DFNS-TX-21·DFNS-TX-22·DFNS-TX-23·DFNS-TX-24로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).

**직접 시험 기록 — Dfns HD 지갑(2026-10-28)**: [dfns-hd-direct-test-2026-10-28.md](dfns-hd-direct-test-2026-10-28.md) — Dfns SaaS sandbox, EthereumSepolia. 마스터 키에서 경로마다 다른 지갑이 파생되고, 이미 쓴 경로는 네트워크·동시 여부와 관계없이 400 "duplicate derivation path"로 하나만 성공했다(거절 응답에 기존 지갑 없음). 경로를 생략하면 Dfns가 겹치지 않게 정했고, 파생 지갑 송금은 보통 지갑과 같았다(생성 시간 차이 안 보임). DFNS-WALLET-14·DFNS-WALLET-15·DFNS-WALLET-16으로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).

**직접 시험 기록 — Dfns bulk·키 재사용 지갑 생성 응답 모양(2026-12-11)**: [dfns-f1-fill-direct-test-2026-12-11.md](dfns-f1-fill-direct-test-2026-12-11.md) — Dfns SaaS sandbox, EthereumSepolia·BaseSepolia·SolanaDevnet. bulk 시작 본문은 `networks` 목록이어야 했고(`network` 문자열은 서명 요청 init에서 400 "path not found"), 시작 응답은 200 `Pending`이었다. job 지갑 목록은 마지막 쪽에 `nextPageToken` 칸이 없고 limit 최대 2000이었다. 같은 키·같은 네트워크 지갑 재생성은 400 `error`{message "key already used for network", details keyId·network·walletId}였다. 서명 단계 포함 429는 없었다. 1회 관찰이다. DFNS-WALLET-28·DFNS-WALLET-29·DFNS-WALLET-30으로 등록(kind direct-test).

**Dfns 직접 시험 기록 — 키·지갑 생성 시간 분해(2026-10-09)**: [dfns-direct-test-2026-10-09-create-timing.md](dfns-direct-test-2026-10-09-create-timing.md) — SaaS sandbox 5회. 키 생성 4구간 합 중앙 1.9초·지갑 2.0초, 5회 합계 기준 본 요청 비중 키 약 45%·지갑 약 36%이고 나머지는 대부분 사용자 액션 서명 두 왕복(init·action), 로컬 서명은 수십 ms. DFNS-KEY-04(T1)·DFNS-WALLET-13(T2)으로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).

**직접 시험 기록 — 첫 발급 요청 완료(2026-10-09)**: [first-request-direct-test-2026-10-09.md](first-request-direct-test-2026-10-09.md) — Fireblocks 테스트넷·Dfns SaaS sandbox, 요청 한도 30초, 새 계정 네트워크 1·2개 각 5회. 20회 모두 첫 요청에 주소, 최대 약 5.9초, 재전송·조회 없음. FB-VAULT-13(R1, 보조 R2·T1~T3)·DFNS-WALLET-12(R3, 보조 R4·T4~T6)으로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).

**Fireblocks 직접 시험 기록 — 묶음 F(2026-10-09)**: [fb-direct-test-2026-10-09-f.md](fb-direct-test-2026-10-09-f.md) — vault 사이 USDC 0.01 3회, 목적지 vault로 거른 거래 목록(30분 88차례)에 출발 거래가 같은 id로 나오고 그 목록에 다른 id 거래는 보이지 않음(주소로 보낸 묶음 D와 목적지 쪽 목록 모습이 다름, 원인은 알 수 없음). 웹훅 순서(FQ-04)는 수신 DB를 조회하지 못해 관찰 없음. FB-TX-09(R1, 보조 C2·C4)·FB-TX-11(R3 — blockchainIndex = 영수증 Transfer logIndex 3/3, 보조 C3·C5)으로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).

**Fireblocks 직접 시험 기록 — KRWK 자산(2026-10-07)**: [fb-direct-test-2026-10-07-krwk.md](fb-direct-test-2026-10-07-krwk.md) — 읽기 전용(US 테스트넷 workspace, 묶음 A와 같은 절차). 두 네트워크 모두 KRWK 컨트랙트 자산이 정확히 1건(decimals 18, scope LOCAL). 근거 FB-ASSET-06(직접 시험).

**Fireblocks 직접 시험 기록 — FQ-17(2026-10-07)**: [fb-direct-test-2026-10-07-fq17.md](fb-direct-test-2026-10-07-fq17.md) — 묶음 D(US 테스트넷 workspace). 네이티브 자산 wallet만 있는 vault로 보낸 USDC가 목적지 vault로 거른 거래 목록에 나옴(출발 거래와 다른 id, source.type UNKNOWN), USDC 자산 조회도 잔액 0.01. FB-TX-08(R1, 보조 C2·C3·C4)·FB-VAULT-12(R2, 보조 C2·R3)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).

**Fireblocks 직접 시험 기록 — FQ-06·FQ-07·FQ-12(2026-10-07)**: [fb-direct-test-2026-10-07-fq06-07-12.md](fb-direct-test-2026-10-07-fq06-07-12.md) — 묶음 C(US 테스트넷 workspace, 거래 생성). 확정 수는 Ethereum Sepolia COMPLETED 때 3·Base Sepolia 1, 같은 멱등 키는 externalTxId가 달라도 첫 응답 재생, 같은 externalTxId는 새 키로도 400(1438, FAILED 거래 값 포함), 256자는 HTTP 500 결과 불명. FB-TX-05(R1, 보조 R2·R3·R4)·FB-TX-06(R7, 보조 R8·R9·R11)·FB-TX-07(R10)·FB-IDEMP-05(R5, 보조 R6)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).

**Fireblocks 직접 시험 기록 — FQ-14(2026-10-06)**: [fb-direct-test-2026-10-06-fq14.md](fb-direct-test-2026-10-06-fq14.md) — 묶음 B(US 테스트넷 workspace, vault 6개·자산 wallet 4개 생성). name·customerRefId는 중복을 막지 않음, 생성 직후 목록에 바로 안 보임(첫 보임 조회 구간 R5 +1384~+1968ms·R2 +2822~+3142ms; 실제 반영 시각은 미측정), 같은 키 다른 본문은 첫 응답 재생, 숨김 vault도 목록에 나옴, 한 vault의 네이티브·USDC 주소가 두 네트워크 모두 같음. FB-VAULT-09(R1, 보조 R7)·FB-VAULT-10(R2, 보조 R5)·FB-VAULT-11(R6)·FB-IDEMP-04(R3, 보조 R4·R7)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).

**Fireblocks 직접 시험 기록 — FQ-18(2026-10-06)**: [fb-direct-test-2026-10-06-fq18.md](fb-direct-test-2026-10-06-fq18.md) — 묶음 A(읽기 전용, US 테스트넷 workspace). Ethereum Sepolia USDC는 USDC_ETH_TEST5_0GER, Base Sepolia는 USDC_BASECHAIN_ETH_TEST5_8SH8, 각 1건. workspace마다 같은지·여러 건일 때 규칙은 미확정. FB-ASSET-05(R1, 보조 R2·C1~C4 행)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).

**Dfns 직접 시험 기록 — Call Function(2026-10-07)**: [dfns-direct-test-2026-10-07-call-function.md](dfns-direct-test-2026-10-07-call-function.md) — 카탈로그 컨트랙트 `decimals()`·`symbol()` 읽기(SaaS sandbox, 읽기만, 온프렘 미확인). raw 응답은 JSON 문자열(`"6"`·`"18"`), 고정 SDK `callFunction`은 Map 해석 실패, 코드가 없을 것으로 본 후보 주소는 HTTP 500(실제 코드 유무 미확인). 근거 DFNS-NET-03(직접 시험). 사용자 결정: 이 API로 자산 확인을 넣지 않는다(자산이 정해져 있음).

**Dfns 직접 시험 기록(2026-10-06)**: [dfns-direct-test-2026-10-06.md](dfns-direct-test-2026-10-06.md) — ADR-0016 계정 키 시험(SaaS sandbox, 온프렘 미확인). Create Key 재전송은 키가 하나 더 생기고 name은 유일하지 않음, 같은 키·같은 네트워크 지갑 재생성은 HTTP 400(SDK가 제공한 오류 코드 없음, 원 오류 본문 미확인), 같은 키·다른 EVM 네트워크는 같은 주소로 생성. DFNS-KEY-03(T3, 보조 T1·T2)·DFNS-WALLET-11(T4, 보조 T5·T6)으로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).

**다른 경로의 Dfns 질문·회신 기록**: [dfns-deck-2026-09.md](dfns-deck-2026-09.md) — 다른 담당자가 보낸 제품·배포·cold tier 질문과 회신 원문, 우리 문의와의 대응표. DQ-31은 이 회신을 계기로 추가했다.

**용어**: 조직 = Dfns Organization(`orgId`) — 지갑·사용자·정책·서비스 계정을 담는 최상위 단위이며 고객마다 격리된다([Organizations](https://docs.dfns.co/core-concepts/organizations)). 문안에는 "Organization(`orgId`)"로 적는다.

## 우선순위

| 등급 | 기준 |
|---|---|
| P0 | 답에 따라 MVP 설계가 바뀌거나, 답이 없으면 해당 경로의 자동 재시도·확정을 막고 보류해야 하는 항목 |
| P1 | 구현 방식이나 운영 절차에 영향을 주는 항목 |
| P2 | M5 이후 기능, 비용·일정 확인 |

## 작성·반영 규칙

- 각 질문은 **담당자에게 그대로 보낼 문안**(인용 블록), **출처**(질문의 근거가 된 공식 문서·벤더 제공 자료 링크), **답에 따라 바뀌는 것**(영향)을 함께 적는다.
- 발송본 배경에서 **답변마다 적용 배포 모델(SaaS·AWS-Native 온프렘·Baseline 온프렘(은행 IDC 포함))과 platform release를 적어 달라고** 요청한다 — 온프렘 게이트는 release를 명시한 회신만 인정한다(ADR-0007). 개별 질문에 "온프렘에서도 같습니까"를 반복하지 않는다.
- 공식 문서로 확인한 사실은 질문에 넣지 않고 근거 URL로 적는다. 사실은 [../evidence.yaml](../evidence.yaml)이 정본이다.
- **고객사명을 쓰지 않는다.** 회사명·약칭(영문·국문 모두)을 문서·파일명·커밋 메시지에 적지 않고 "우리"로 쓴다(벤더에게 보내는 문안과 질문 문장은 "저희"). 벤더 원문을 옮길 때는 `[Customer]`로 바꾸고, 바꿨다는 사실을 파일 머리에 밝힌다.
- **벤더가 준 원본 파일(PDF 등, `docs/vendor/source/`)은 커밋하지 않는다.** 필요하면 원문 문장을 그대로 옮긴 마크다운 변환본만 커밋한다 — 요약·번역·해석 없이, 원문과 단어 단위로 대조해 확인하고, 원본을 커밋하지 않았다는 사실과 변환 방식을 파일 머리에 적는다. 문서의 링크는 변환본을 가리킨다.
- **`evidence.yaml`에 등록되지 않은 evidence ID를 쓰지 않는다.** "등록 제안"이라고 적어도 빌드(`EvidenceRegistryTest`)가 깨진다. 새 근거는 문서에 URL·쪽 번호만 적고, ID는 등록안으로 구현 세션에 제안한다. 커밋 전에 문의 폴더의 ID 참조가 모두 등록돼 있는지 확인한다.
- **evidence ID는 줄이지 않고 하나씩 전부 적는다.** 범위 기호(`~`)로 묶거나 두 번째부터 뒷번호만 적으면(`·02`) 빌드(`EvidenceRegistryTest` 축약 금지)가 깨진다. `DFNS-ANS-01·DFNS-ANS-02·DFNS-ANS-03`처럼 쓴다.
- 회신을 받으면: ① `evidence.yaml`에 `kind: vendor-answer`로 기록 ② 해당 질문의 상태를 `회신`으로 바꾸고 요지·날짜를 적는다
  ③ 영향 받는 ADR·설계를 갱신한다.

## 상태 값

`미문의` · `문의함(날짜)` · `회신(날짜)` · `종결` — 2026-10-01 현재 DQ-04·DQ-05·DQ-13·DQ-15·DQ-19·DQ-21·DQ-30 `회신`, DQ-10·DQ-01·DQ-32 `회신(일부)`, DQ-03·DQ-18·DQ-25 `관련 회신 있음`, DQ-16 `회신(2026-10-01)`, DQ-17·DQ-29·DQ-33 `회신(2026-10-01, 일부)`(근거 DFNS-ANS-14·DFNS-ANS-15·DFNS-ANS-16), 나머지 `미문의`. 2026-11-05 DQ-45·DQ-48·DQ-49 `문의함`, 같은 날 DQ-48 `회신 받음(2026-11-05), 후속 대기`(제3자 gas station 추천, Tron은 기본 대납·일반 AA 없음, 업체·연결 방식·Tron 방법 후속 답 대기). 2026-11-05 FQ-34 등록(`미문의`, FQ-32·FQ-33은 미등록 질문 안이 쓰는 번호)

## 공식 문서로 답이 확인돼 뺀 항목

| ID (삭제·축소) | 확인된 답 | 근거 |
|---|---|---|
| DQ-06 | 같은 `externalId`·같은 URL·같은 본문 재제출은 상태와 무관하게 200 + 기존 엔티티 | [Dfns Idempotency](https://docs.dfns.co/api-reference/idempotency) (DFNS-IDEMP-01) |
| DQ-07 일부 | 재시도 24시간 동안 최초 시도 포함 총 5회(재시도 최대 4회), 순서 미보장, 전달마다 새 `id`·`deliveryAttempt`, `retryOf`는 있으면 이전 실패 이벤트, 수동 재전송 없음(`retryOf`의 항상 포함·root 여부는 DQ-07로 남김) | [Webhook Events](https://docs.dfns.co/api-reference/webhook-events) (DFNS-WH-04·DFNS-WH-05) |
| DQ-08 | early detection(`Included`)은 입금 전용. 공개 표에서 Ethereum·Base 칸은 비어 있고(뜻은 미확인) SaaS 직접 시험에서도 오지 않음, 온프렘은 설정 가능하다는 회신(DQ-38). 온프렘 차이는 DQ-28 | [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits), [Supported Networks](https://docs.dfns.co/networks) (DFNS-CONF-03) |
| DQ-14 일부 | 웹훅 이벤트 기록 31일 보관, `deliveryFailed=true`로 실패 건 조회 | [Webhook Events](https://docs.dfns.co/api-reference/webhook-events) (DFNS-WH-05) |
| DQ-10 일부 | 배포 모델 간 API는 동일, 온프렘 백엔드는 Baseline(Vault)·AWS-Native(Secrets Manager·KMS·IAM) 두 가지 | [Deployment Models](https://docs.dfns.co/advanced/deployment-models) (DFNS-DEPLOY-01), 온프렘 자료 (DFNS-ONPREM-03) |
| DQ-11 일부 | Fee Sponsor는 EVM(ERC-20 포함)·Solana(SPL 포함) 지원, 테스트넷 표에 `EthereumSepolia`·`BaseSepolia`(Ethereum Sepolia 직접 시험 2026-11-04) | [Fee Sponsor on EVM](https://dfns.co/article/fee-sponsor-on-evm) (DFNS-FEE-01), [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) |
| DQ-05 전제 | 출금 시 출발 `walletId`는 알고 있으므로 "walletId 없이" 조건은 뺐다. List Transfers는 `walletId` 범위이고 쿼리는 `limit`·`paginationToken`뿐(`externalId` 필터 없음) — 필터·정렬·일관성만 남김 | [List Transfers](https://docs.dfns.co/api-reference/wallets/list-transfers) (OpenAPI 2.0.112) |
| DQ-13 일부 | `externalId`는 1~50자, 다른 지갑에 같은 값이면 409(유일 범위가 지갑보다 넓음), 최종 상태 이후 영구히 묶임. API 색인에 전송 삭제 엔드포인트가 없어 "삭제 후 재사용"은 뺐다. read-after-write는 DQ-05로 옮김 | [Transfer Asset](https://docs.dfns.co/api-reference/wallets/transfer-asset), [Idempotency](https://docs.dfns.co/api-reference/idempotency) |
| DQ-12 일부 | rate limit은 Organization 단위 분당 요청 수, 요금제별 quota, 초과 시 429 + `Retry-After`(SaaS 기준) — 온프렘 설정값만 남김 | [Rate Limits](https://docs.dfns.co/api-reference/rate-limits) |
| FQ-02 일부 | Java SDK에 웹훅 검증 헬퍼 없음, Webhooks v1은 2026-06-15 deprecated | [java-sdk](https://github.com/fireblocks/java-sdk), [v2 migration](https://developers.fireblocks.com/reference/webhook-v2-migration-guide) |
