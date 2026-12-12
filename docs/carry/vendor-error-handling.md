# 송금 때 벤더 오류·실패 대응표 (main 기준, 2026-10-26 읽음)

> 옛 프로젝트 코드를 읽은 기록이다. 지금 규칙은 [transfer.md](../design/sequences/transfer.md)가 정본이고, 다음은 바뀌었다(2026-10-30): 사람이 닫는 경로 없음(보류도 벤더 재조회로 끝냄), 근거 없는 생성 거절은 결과 불명처럼 벤더 송금 조회, Dfns 결과 불명은 같은 벤더 요청 키로 다시 보내 조회(같은 요청에 409는 없음 — 2026-12-12), `closedBy` 없음. CORE 상태에 `FAILED`가 생겼다(2026-11-02): 아래 `FAILED`→`DROPPED`는 지금 내부 상태부터 나뉜다: 체인에 기록 없이 빠짐(`DROPPED_BY_CHAIN`)은 내부 `DROPPED`→`DROPPED`, 그 밖(사유 미분류 포함)은 내부 `FAILED`→`FAILED`(2026-11-02). 묶음 송금(2026-11-26): 결과 불명 복구(Dfns 재전송·조회·5분 재시도·보류 뒤 재조회)는 레그 하나인 송금만이고, 레그 둘 이상 묶음은 벤더 호출 없이 바로 보류한다. 바뀜(2026-12-12): 이동 둘 이상은 접수 때 400 `UNSUPPORTED_OPERATION`이라 송금은 늘 레그 하나다.

외부 송금·내부 이동 모두 같은 장치(TransferWorker → TransferPort → provider)를 탄다. 내부 이동만의 차이는 맨 끝 절.
원칙 셋: ① 근거가 있는 실패만 자동으로 `FAILED`(CORE에는 `DROPPED`) ② 나머지는 `HELD`(보류, 사람이 닫음) ③ 실패 뒤 BCM이 새로 보내지 않는다 — CORE가 새 키로 다시 요청(설계 6.2, U7).

용어: 내부 상태 → CORE 조회 `status`: `REQUESTED`·`SUBMITTED`→`REQUESTED`, `BROADCAST`→`BROADCAST`, `INCLUDED`→`CONFIRMED`, `FINALIZED`→`FINALIZED`, `FAILED`→`DROPPED`.
`HELD`는 `status`를 바꾸지 않고 `holdReason`·`heldAt`만 붙는다(이벤트 없음). 송금의 `failureReason`은 `DROPPED`일 때만 차고, 시도별 `failureReason`·`vendorReason`은 시도 조회에 따로 남는다.

## 1. 제출할 때 (벤더 생성 API 응답)

| 응답 | Fireblocks (createTransaction) | Dfns (Transfer Asset) | BCM 결과 |
|---|---|---|---|
| 2xx + 쓸 수 있는 id | `Created` | `Created`(externalId·지갑이 맞아야) | `SUBMITTED`(CORE `REQUESTED`), 이후 다시 읽기 |
| 2xx인데 id 없음·다른 요청의 응답 | `Unknown` | `Unknown` | 결과 불명 → 아래 복구 |
| 412 "Blocked by policy"(첫 제출) | 해당 없음 | `Rejected` + 근거(ADR-0045 결정 2) | **`FAILED`→`DROPPED`**, `POLICY_BLOCKED`, txHash null, 시각 = BCM 수신 DB 시각 |
| 그 밖 4xx (400·401·403·404·**409**·**429** 포함) | `Rejected`, 근거 없음 | `Rejected`, 근거 없음 | **`HELD`(`CREATE_REFUSED`)** — "만들지 않음" 허용 목록이 비어 있음 |
| 5xx·시간 초과·연결 끊김·응답 없음 | `Unknown` | `Unknown` | 결과 불명 → 다음 실행이 복구(다시 보내지 않음) |

결과 불명 복구(설계 6.2, ADR-0070 11절):

| 벤더 | 복구 방법 | 복구 결과 → BCM |
|---|---|---|
| Fireblocks | `externalTxId`로 조회(FB-IDEMP-02) | 조회됨 → 채택(`SUBMITTED`) · 404·다른 4xx·다른 externalTxId → 곧바로 `HELD`(`UNKNOWN_OUTCOME`) · 5xx·429·응답 없음 → 제출 기록부터 **5분 안**에서 5초부터 두 배씩(429면 Retry-After 이상, 5분 끝까지만) 재조회, 넘으면 `HELD`(`UNKNOWN_OUTCOME`) |
| Dfns 제출 | 저장한 요청을 같은 벤더 요청 키로 다시 보냄(DFNS-ANS-30·DFNS-ANS-31) — 상태 코드 대신 응답 칸(벤더 요청 키·네트워크·자산·지갑·받는 주소·금액)으로 대조(DFNS-SDK-06), 같은 요청에 409면 없음 | 맞는 하나 → 채택(`SUBMITTED`) · 다른 4xx·안 맞음 → `HELD`(`UNKNOWN_OUTCOME`) · 5xx·429·응답 없음 → Fireblocks와 같은 5분 재시도 뒤 `HELD`(`UNKNOWN_OUTCOME`) |
| Dfns 가속 | 벤더 키 없음 → 다시 보내지 않음 | `HELD`(`UNKNOWN_OUTCOME`) |

보내기 전 BCM 쪽 멈춤: 출발 지갑 없음 `SOURCE_WALLET_UNKNOWN`, 저장 원문과 다름 `STORED_REQUEST_DIFFERS`, 다른 release에서 준비 `PREPARED_IN_OTHER_RELEASE` — 모두 `HELD`.

## 2. 제출 뒤 벤더 상태별

### Fireblocks (FireblocksTransfer.outcome — FB-TX-16 상태 목록)

지금 구현은 Dfns와 로컬 벤더, Fireblocks는 벤더가 정해지면(사용자 2026-12-08). 이 절은 그때 참고한다 — [vendor-differences.md](vendor-differences.md) 4절.

| 벤더 상태 | 해석 | BCM 결과 | failureReason(시도) | 근거 |
|---|---|---|---|---|
| SUBMITTED·PENDING_*·QUEUED·BROADCASTING·CANCELLING | 진행 중 | 그대로(hash 보이면 `BROADCAST`) | — | FB-TX-16 |
| CONFIRMING + blockHash + 확인 수 ≥1 | 블록 포함 | `INCLUDED`(CORE `CONFIRMED`) | — | FB-TX-16·FB-TX-35 |
| COMPLETED | 확정 | `FINALIZED` | — | FB-TX-16·FB-TX-01 |
| FAILED + `DROPPED_BY_BLOCKCHAIN` | 자금 미이동 | **`FAILED`→`DROPPED`** (사슬에 열린 시도가 없을 때) | `DROPPED_BY_CHAIN` | FB-TX-12 |
| FAILED + **`INSUFFICIENT_FUNDS_FOR_FEE`(가스비 부족)** | 뜻 미등록 | **`HELD`(`UNREGISTERED_FAILURE`)** | `INSUFFICIENT_FUNDS`(표시만) | ADR-0046 결정 8(분류만), 직접 시험 O R5 |
| FAILED + 그 밖 하위 상태(토큰 잔고 부족·주소 문제·revert 등) | 뜻 미등록 | `HELD`(`UNREGISTERED_FAILURE`) | null | — |
| FAILED + 하위 상태 없음 | 증거 부족 | `HELD`(`MISSING_EVIDENCE`) | null | — |
| BLOCKED (TAP 차단) | 최종·자금 바로 풀림 | **`FAILED`→`DROPPED`** | `POLICY_BLOCKED` | FB-ANS-03 |
| REJECTED (TAP 거절·승인 거절) | 최종이나 자금 상태 미등록 | `HELD`(`FUNDS_STATE_UNKNOWN`) | null | FB-ANS-03(최종까지만) |
| CANCELLED | 최종, 자금 상태 미등록 | `HELD`(`FUNDS_STATE_UNKNOWN`) | null | FB-TX-16 |
| 목록 밖 상태·status 없음·다른 거래 응답·hash 형식 오류 | 판단 불가 | `HELD`(`UNJUDGEABLE_RESPONSE`) | — | — |

### Dfns (DfnsTransfer.outcome — DFNS-ANS-31·DFNS-TX-10 상태 목록)

| 벤더 상태 | 해석 | BCM 결과 | failureReason(시도) | 근거 |
|---|---|---|---|---|
| Pending·Executing·Broadcasted | 진행 중 | 그대로(hash 보이면 `BROADCAST`) | — | DFNS-TX-10 |
| Confirmed | 확정(Confirmation Delay 뒤) | `FINALIZED` | — | DFNS-ANS-32 |
| Failed, txHash 없음, reason "INTERNAL_ERROR: insufficient funds…" (**가스비 부족**) | 브로드캐스트 전 실패·자금 미이동 | **`FAILED`→`DROPPED`**(시각 = BCM 읽은 DB 시각) | `INSUFFICIENT_FUNDS` | DFNS-ANS-29, ADR-0046 결정 8, 직접 시험 O R5·P R6 |
| Failed, txHash 없음, 그 밖 reason | 브로드캐스트 전 실패·자금 미이동 | **`FAILED`→`DROPPED`** | **`VENDOR_FAILED`(뭉뚱그림)** | DFNS-ANS-29 |
| Failed, reason 없음 | 증거 부족 | `HELD`(`MISSING_EVIDENCE`) | — | — |
| Failed, reason "duplicate transaction…" | 다른 요청으로 자금 이동 가능 | 즉시 `HELD`(`DUPLICATE_TRANSACTION`) — 다른 시도가 열려 있어도 | null | DFNS-ANS-29 |
| Failed, txHash 있음(온체인 revert) | 대조 대기 → 보낸 지갑 이력 대조 | 출금 없음 → `FAILED`→`DROPPED`(`ONCHAIN_REVERTED`) · 출금 있음 → `HELD`(`REVERT_MOVEMENT_FOUND`)+경보 · 확정 시간 설정 없음 → `HELD`(`FUNDS_STATE_UNKNOWN`) · 미완료 → 기다림 | `ONCHAIN_REVERTED` | DFNS-ANS-29, DFNS-HIST-01·DFNS-HIST-03, ADR-0047 |
| Rejected, txHash 없음 (정책 거절) | 자금 미이동(실측 기반 결정) | `FAILED`→`DROPPED`(시각 = datePolicyResolved, 없으면 `HELD`(`MISSING_EVIDENCE`)) | `POLICY_REJECTED` + 결정 상세 | DFNS-TX-10·DFNS-TX-09·DFNS-TX-13·DFNS-POL-01, ADR-0045 결정 1 |
| Rejected, txHash 있음 | 실측과 다름 | `HELD`(`UNREGISTERED_FAILURE`) | null | — |
| 목록 밖 상태 등 | 판단 불가 | `HELD`(`UNJUDGEABLE_RESPONSE`) | — | — |

설정 `bcm.dfns.policy-refusal-as-failed`(기본 켬)를 끄면 412 → `CREATE_REFUSED`, Rejected → `UNREGISTERED_FAILURE` 보류로 돌아간다.

### 공통 (사슬·읽기)

| 경우 | BCM 결과 |
|---|---|
| 앞서 본 txHash와 다른 hash, 또는 실패 관찰에서 hash가 사라짐 | `HELD`(`TX_HASH_CHANGED`) |
| 벤더에 생겼는지 모를 때 저장한 요청과 지금 만든 요청이 다름(transfer.md 4절) | 다시 보내거나 찾지 않고 `HELD`(`REQUEST_CHANGED`) |
| 가속 시도만 실패·가속 생성 거절 | 송금 그대로, 원 시도를 계속 봄 |
| 원 시도가 DROPPED_BY_BLOCKCHAIN인데 가속 시도가 열려 있음 | 실패로 정하지 않고 기다림(가속이 이기면 원 시도가 이렇게 끝남) |
| 가속 hash를 대체 대조로 확인 못 함 | `HELD`(`REPLACEMENT_UNVERIFIED`) |
| Dfns 가속 뒤 설정 시간 안에 어느 쪽도 확정 아님 | `HELD`(`SPEED_UP_UNCONFIRMED`) |
| 자동 가속 수수료 상한 넘음 | `HELD`(`SPEED_UP_FEE_CAP`) |
| 다시 읽기 실패(5xx·404·429·응답 없음) | 판단 없이 다음 차례에 다시 읽음(Fireblocks 429는 헤더 대기). 보류로 가지 않음 |
| 끝난 송금에 반대 관찰(확정 뒤 실패 등) | 상태 그대로, 경보만 |

## 3. 재시도·가속·사람 처리 요약

| 결과 | CORE 이벤트 | 자동 재시도 | 사람 |
|---|---|---|---|
| `FAILED`(벤더·BCM 닫음) | `DROPPED` + failureReason | 없음 — CORE가 새 요청 | 불필요 |
| `HELD`(모든 사유) | 없음(status 유지, 조회로 holdReason) | 보류 확인 간격마다 다시 조회 — 등록된 확정·실패를 보면 반영하고 보류를 풂 | 사람이 닫는 경로 없음(사용자 2026-10-30), 벤더 쪽 시도가 없는 보류는 운영 설계에서 정함 |
| 결과 불명(복구 중) | 없음 | 조회만(Fireblocks 5분), 재전송은 절대 없음 | 실패 시 보류로 |
| 막힌 송금(BROADCAST 정체) | 가속 성공 시 `REPLACED` | 자동 가속은 **Fireblocks만, 기본 꺼짐**(ADR-0056). Dfns는 운영자 가속만 | 상한 넘으면 필요 |

## 4. 벤더별 차이 한눈에

| 항목 | Fireblocks | Dfns |
|---|---|---|
| 결과 불명 복구 | externalTxId 조회 + 5분 재조회 | 없음 → 즉시 보류 |
| 가스비 부족 | `HELD`(`UNREGISTERED_FAILURE`), 시도에만 INSUFFICIENT_FUNDS | 자동 `DROPPED`(`INSUFFICIENT_FUNDS`) |
| 정책 차단/거절 | BLOCKED → `DROPPED`, REJECTED → `HELD` | 412 → `DROPPED`, Rejected → `DROPPED` |
| 온체인 revert | 근거 없음 → 보류 | 지갑 이력 대조로 자동 판정 |
| 그 밖 실패 | 하위 상태별 보류(`UNREGISTERED_FAILURE`) | 자동 `DROPPED`(`VENDOR_FAILED`) |

## 5. 빈틈

1. **가스비 부족이 벤더마다 다르게 끝난다.** Fireblocks는 보류(벤더 종결 상태를 다시 조회해 끝냄). Dfns는 자동 `DROPPED`.
2. **가스비 부족과 토큰 잔고 부족이 구분되지 않는다.** 분류는 `INSUFFICIENT_FUNDS` 하나(뜻: "수수료 포함 잔액 부족"). Dfns 문구 "insufficient funds"는 가스 부족에서만 관찰됐고 토큰 잔고 부족 시험 기록은 찾지 못함 — 토큰 부족도 같은 문구면 구분 불가. Fireblocks 토큰 잔고 부족 하위 상태는 매핑이 없어 `UNREGISTERED_FAILURE`·분류 null. 송금 코드에서 BCM 자체 잔고 사전 검사는 찾지 못함.
3. **Dfns `VENDOR_FAILED` 뭉뚱그림** — txHash 없는 Failed의 가스 부족 외 모든 이유(서명 실패·주소 문제·abort 등)가 한 값. vendorReason(정제 문구)만 차이를 보여 줌.
4. **생성 4xx는 전부 보류** — 429(한도)·409(externalId 중복)·400(잘못된 주소·금액)도 `CREATE_REFUSED`. "만들지 않음" 허용 목록이 비어 있어 Dfns 412 말고는 자동 실패가 없음. 429는 특히 잦을 수 있어 사람 일이 늘 수 있음.
5. **Dfns 결과 불명은 복구 없이 바로 보류**(SDK 한계). 5분 재확인은 Fireblocks에만 적용.
6. **Fireblocks REJECTED·CANCELLED** — 최종이지만 자금 반환 근거가 등록 범위 밖이라 `HELD`(`FUNDS_STATE_UNKNOWN`), 분류 null.
7. **받는 주소 문제**는 전용 분류가 없다 — 생성 4xx면 `CREATE_REFUSED`, Fireblocks 하위 상태면 `UNREGISTERED_FAILURE`, Dfns면 `VENDOR_FAILED`. (API 접수 때 `DESTINATION_NOT_ALLOWED` 400, 콜드 비활성은 `DESTINATION_DEACTIVATED`로 별도.)
8. **다시 읽기 실패가 계속돼도 보류·경보로 가지 않는다**(코드상 다음 차례 재읽기만 — 장기 미응답 경보는 이번 범위에서 확인 못 함).
9. 문서 불일치(작음): 설계 6.3 "제출"은 `Idempotency-Key`를 싣는다고 쓰지만 코드·6.2는 싣지 않음(FB-IDEMP-01). 설계 6.5 분류표의 `DROPPED`는 코드 enum `DROPPED_BY_CHAIN`과 이름이 다름.

## 내부 이동만의 차이
- 받는 콜드 주소가 호출 전에 비활성 → 보내지 않고 `FAILED`→`DROPPED`(`DESTINATION_DEACTIVATED`, closedBy BCM).
- 받는 쪽 후보가 보류되면 송금도 `HELD`(`RECEIPT_HELD`). 벤더 오류 처리 자체는 외부 송금과 같다.

읽은 곳: core/bcm-domain …/transfer/FailureReason.kt·TransferRules.kt·RecoverRetry.kt, core/bcm-application …/transfer/TransferWorker.kt·TransferCalls.kt, adapters/bcm-provider …/fireblocks/transfer/FireblocksTransfer.kt·…/dfns/transfer/DfnsTransfer.kt, docs/design/m3-transfer.md 6.2~6.5, docs/api/openapi.yaml.
