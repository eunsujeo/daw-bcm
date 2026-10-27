# 입금 AML 스크리닝·동결 — 나중에 켤 때 지금 구조로 대응되는가 (2026-10-26, main 기준, 읽기만)

## 1. 사실

### Fireblocks (AML·Travel Rule 모두 추가 구매, CSM 문의)
| 항목 | 내용 | 출처 |
|---|---|---|
| 검사 시점 | 들어온 거래가 **첫 컨펌을 받은 뒤** 스크리닝 정책 → 제공자(Chainalysis·Elliptic, 하나만) | support `AML-Transaction-Screening-Monitoring`(waas-wiki 사본 p.4) |
| 결과 기다리는 동안 | 스크리닝 대상 입금은 결과가 오거나 Inbound delay(기본 30초, Chainalysis V2는 10분, 최대 7일)가 지날 때까지 "pending 상태로 잠김" — 거래 status `PENDING_AML_SCREENING` | `AML-Advanced-Configuration-settings` p.3, statuses 문서 · FB-TX-16 |
| 결과별 조치 | Accept(바로 쓸 수 있음) / Reject(입금은 받는 지갑에서 **동결**, Admin 해제 전 못 씀) / Alert(통과+경보) | `AML-Post-Screening-Policy` p.5 |
| 동결 표시 | status `REJECTED` + subStatus `AUTO_FREEZE`(스크리닝 정책) · `FROZEN_MANUALLY`(콘솔·API 수동) · `REJECTED_AML_SCREENING`(제공자 고위험). 셋 다 "Admin이 해제할 때까지 못 씀" | developers `reference/sub-statuses` REJECTED 절 — **근거 미등록**(FB-TX-12는 같은 문서의 DROPPED만) |
| 끝인가 | 들어온 REJECTED는 최종이 아니라 보류 — 해제로 결과가 바뀜. 동결·해제 변화는 웹훅을 일으키고 `GET /v1/transactions/{txId}`에 반영 | FB-TX-01, FB-TX-16, FB-ANS-03 |
| 기한 넘김·장애 | Skip on failure 기본 켬 → 결과 없이 기한이 지나면 **그냥 통과**(입금 완료). 뒤늦은 결과는 스크리닝 상태만 바뀌고 거래 status는 안 바뀜. 끄면 실패 시 동결(`FAILED_AML_SCREENING`은 FAILED 하위 상태) | Advanced settings p.2~3, sub-statuses |
| 확정 뒤 동결 | 통과한 뒤에도 **API로 수동 동결 가능**("funds manually frozen via the API can only be unfrozen by using the API"). 이미 쓰거나 내부 이동한 자금은 동결 불가 | Advanced settings p.3 |
| API | `POST /v1/transactions/{txId}/freeze`·`/unfreeze`(Admin·Non-Signing Admin, 응답 `success`만) | java-sdk v34.0.0 `TransactionsApi` — 근거 미등록 |
| 해제 뒤 status | **미확인** (COMPLETED로 가는지, subStatus 무엇인지 문서에 없음) | — |
| 잔고 | vault 자산에 `frozen`("The cumulative frozen balance") 칸 — 체인 잔고에는 있고 available에서 빠지는 것으로 보임(정확한 계산식 미확인) | FB-VAULT-06(필드 목록만) |
| 거래 응답 | `amlScreeningResult`·`complianceResults`(status: COMPLETED·PENDING·BYPASSED·FAILED·FROZEN) | java-sdk v34.0.0 모델 — 근거 미등록 |
| Travel Rule | 같은 구조(Screening Policy → Post-Screening). 입금 Reject·Freeze = 동결 + Admin 해제. 검사 순서 OFAC → AML → Travel Rule | waas-wiki `vendors/fireblocks/compliance.md` |

### Dfns
| 항목 | 내용 | 출처 |
|---|---|---|
| 일반 지갑 | 입금 스크리닝은 정책 `Wallets:IncomingTransaction` + 규칙 `ChainalysisTransactionScreening` + 동작 `NoAction`만 — "already on-chain… cannot block". 결과는 `policy.triggered` 웹훅으로 **알림만, 동결 없음** | [Policies API](https://docs.dfns.co/api-reference/policies), [Chainalysis](https://docs.dfns.co/integrations/aml-kyt/chainalysis) |
| Vaults(새 제품) | 들어온 자금이 `QuarantinedBalance`에 먼저 들어가고, KYT 통과면 자동 해제·불리하면 계속 보류. 수동 해제는 quorum 승인 | [Dfns Vaults 글 2026-07-08](https://dfns.co/article/vaults) — 해제 API·웹훅 칸·온프렘 제공 여부 **미확인** |
| 등록 근거 | 없음(DFNS-POL-01은 송금 승인 정책) | — |

## 2. 지금 BCM이 실제로 하는 일 (Fireblocks에서 켜졌다고 가정)
| 들어오는 것 | 지금 처리 (`FireblocksWebhookDecoder.kt` 136~160행) | 결과 |
|---|---|---|
| `CONFIRMING` | SEEN | `CONFIRMED`("입금중") 이벤트 |
| `PENDING_AML_SCREENING` | `PRE_CHAIN` — 관찰 없음 | 아무 일 없음(안전) |
| `REJECTED`(동결 셋 포함) | "status is not decided" → 입력째 `UNPARSABLE` 보류(시험으로 고정: 디코더 시험 385행) | 입금은 `CONFIRMED`에 멈춤, `FINALIZED`·원장 반영 없음. 열린 입금 경보(ADR-0040)가 뒤에 울림. 보류 목록엔 입력 단계 보류라 `txHash`·`network`가 null |
| 해제 뒤 `COMPLETED`(추정) | FINAL | 입금이 보류된 게 아니라 자동 `FINALIZED`·원장 + |
| `FINALIZED` 뒤 수동 동결 → `REJECTED` | 입력 `UNPARSABLE` 보류만, 입금과 안 이어짐 | 원장엔 이미 +, 벤더는 못 씀 — **유일한 실제 틈** |
| Dfns `policy.triggered` | 구독 안 함. 구독하면 "kind is not …" → `UNPARSABLE` | 지금은 무관 |

→ 판단 불가를 보류로 두는 원칙 덕에 **확정 전 동결은 이미 안전**(되돌림 없음 약속과도 충돌 안 함). 약한 곳은 ① 사유가 `UNPARSABLE`이라 CORE·운영자가 동결인지 모름 ② 확정 뒤 동결.

## 3. 켤 때 끼울 자리
| 자리 | 바꿀 것 | 규모 |
|---|---|---|
| 능력 | `ProviderDescriptor`에 `inboundScreening`(입금을 벤더가 동결할 수 있나) — Fireblocks true, Dfns false(지갑은 알림만), fake true. 켜기는 설정(예: `bcm.deposit.screening-enabled`)이 따로 — ADR-0070 3절 `autoSpeedUp`와 같은 모양. 설명자 공통 계약 시험 3개가 강제 | 설명자 1 + 구현 3 + 계약 시험 1 |
| 신호 | `ChainSignal`에 동결(예: `FROZEN`) 추가, 디코더가 `REJECTED`+동결 subStatus 셋만 그 신호로(다른 REJECTED는 지금처럼 보류) | 도메인 1 + 디코더 3(fake 포함) + 시험 |
| 규칙 | `DepositRules`: `CONFIRMED`+동결 → 입금 보류 `SCREENING_HELD`(가칭). `FINALIZED`+동결 → `REVERSED_AFTER_FINAL`과 같은 방식의 확정 뒤 보류(전이·이벤트·원장 없음 + 경보) | 규칙 1 + 시험 |
| 해제 | 지금 보류된 입금은 다음 신호를 막음(`existing.held` → AlreadyHeld). 해제 뒤 자동 `FINALIZED`를 원하면 "동결 보류만 FINAL이 오면 풀고 진행" 규칙 필요. 아니면 사람이 보류를 풀어 진행 | 규칙·보류 해제 서비스 1~2 |
| DB | `hold_rsn_cd` 값 목록에 새 사유(배포 전이라 제자리 수정 가능) | DDL 1 |
| 계약 | 이벤트 변화 없음(동결 입금은 `CONFIRMED`에 머묾). 보류 목록 `GET /admin/holds`의 사유 코드 설명 1줄 + 예시 | openapi 1 + 생성본·계약 고정 |
| 대사 | 동결 금액은 체인 잔고엔 있고 BCM 원장엔 없음 → 일일 마감 비교 불일치가 남. 불일치 설명에 동결 보류를 잇거나 그대로 사람 확인 | 대사 쪽 확인 필요 |
| 동결·해제 조작 | BCM 밖(벤더 콘솔·정책)에 두는 것을 추천 — 업무 판단은 CORE·정책 쪽(BCM은 기록만). BCM API로 하려면 새 `@ProviderPort` 포트 + 세 provider 구현 + 계약 시험 필요 | 지금은 안 함 |

추정 규모: 운영 코드 약 10~12파일, 시험 8~10파일, 문서·DDL 4~5파일. 다른 기능(송금·계정) 영향 없음 — 입금 규칙·디코더·설명자 안에서 끝남.

## 4. 유연성 판정
- **유연함.** 벤더 해석(디코더) → 중립 신호 → 규칙 → 보류의 층이 이미 나뉘어 있고, 능력 + 설정 켜기 방식(ADR-0069·0070)과 세 provider 강제 시험이 그대로 쓰임.
- 새 상태 없이 된다: 동결 = `CONFIRMED` + 보류 사유, 해제 = `FINALIZED`. CORE 약속 다섯 상태 그대로.
- 남는 결정: **영구 거절(끝내 해제 안 함)** 의 끝. 체인은 확정이라 `DROPPED`는 뜻이 틀림. 보류로 계속 두거나(추천 — CORE가 보류 목록으로 봄), CORE와 새 종결을 약속해야 함. 반환 송금은 업무 판단이라 CORE 요청으로.
- **확정 뒤 동결**은 ADR-0064(확정은 끝)과 정면으로 맞부딪힘 → 기술보다 운영 규칙으로 막는 게 맞음: Skip on failure 끄기 또는 Inbound delay를 충분히, 확정 뒤 수동 동결 금지. 그래도 오면 확정 뒤 보류·경보.

## 지금 할 것 (작게, 원하면)
| 할 것 | 이유 |
|---|---|
| 이 검토를 설계 문서 남은 질문 한 줄로 남김(동결 = 지금은 `UNPARSABLE` 보류, 켤 때 3절) | 잊지 않게. 코드 변경 없음 |
| (선택) 근거 등록안 제안: sub-statuses REJECTED 절, AML 입금 흐름·Inbound delay, freeze/unfreeze API | 켤 때 디코더 주석에 달 ID. 등록은 사용자 승인 |
| 코드는 지금 바꾸지 않음 | 지금도 판단 불가 → 보류로 안전, 시험으로 고정됨. 사유만 바꾸는 건 근거 등록이 먼저 |

## 나중에 할 것 (쓰기로 정하면)
- 3절 전부(능력·신호·규칙·DDL·보류 목록 설명), 해제 뒤 자동 진행 여부 결정, 대사 불일치 설명, 확정 뒤 동결 운영 규칙 ADR.
- Dfns: 지갑은 동결 없음 → `inboundScreening=false`로 충분. Vaults로 옮길지·온프렘 제공 여부는 별도 검토.
- CORE와: "입금중이 오래 + 보류 사유 `SCREENING_HELD`"를 동결로 읽기, 영구 거절의 끝(보류 유지 vs 새 종결), 동결 중 원장 미반영.

## 직접 시험 후보 (API로 보이는 것)
- 테스트넷 입금 하나를 `freeze` → status·subStatus·웹훅·vault `frozen`/`available`, `unfreeze` → 해제 뒤 status·subStatus(지금 미확인). AML 구매 없이 API 동결이 되는지도 함께.
- `COMPLETED` 뒤 `freeze`가 되는지와 그때의 웹훅 — 확정 뒤 동결 틈 확인.

## 벤더에 물을 것 (정책·보장만)
- Fireblocks: Skip on failure를 끄면 스크리닝 대상 입금은 결과가 날 때까지 `COMPLETED`가 되지 않는다고 보장하나. AML·Travel Rule 기능이 테스트넷 workspace에서 쓸 수 있나(가격·계약 포함).
- Dfns: Vaults 격리(QuarantinedBalance)가 온프렘 release에 오는가, 일정, 지갑에도 입금 격리가 생길 계획이 있는가.
