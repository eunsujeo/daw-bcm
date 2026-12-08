# Fireblocks로 바꿀 때 할 일

지금은 Dfns(온프렘)만 설계·구현·시험한다(사용자 2026-12-08, [carry-decisions.md](carry-decisions.md) 7절).
Fireblocks로 바꾸거나 더할 때 아래 줄을 설계·구현·시험에 넣는다.
- 벤더 포트는 벤더 중립으로 두고, 벤더 공통 계약 시험([provider-contract-scenarios.md](provider-contract-scenarios.md))을 fireblocks도 통과해야 한다.
- 근거 ID는 [evidence.yaml](../vendor/evidence.yaml)에 있다. Fireblocks 직접 시험 기록은 [fb-direct-tests.md](../design/fb-direct-tests.md)와 `docs/vendor/questions/`에 있다.
- 줄은 옮겨 올 때의 문장을 그대로 두었다. 지금 설계(account.md 등)와 다른 말이 있으면 바꿀 때 지금 설계에 맞춰 다시 쓴다.

## 1. 공통 (멱등·오류)

| 할 일 | 근거 |
|---|---|
| `Idempotency-Key`는 본문이 달라도 첫 응답을 그대로 줌(오류 응답도 24시간) → 내용 비교는 BCM이 함. 거래 생성에는 이 헤더를 싣지 않고 `externalTxId`만 | FB-IDEMP-03·FB-IDEMP-04, FB-TX-26 · fb-direct-test-2026-10-06-fq14, token-direct-test-2026-10-12-o |
| 같은 `externalTxId` 재사용 → 400 code 1438(끝난 거래도). 직접 시험 관찰뿐이라 판정에 쓰지 않음(1438은 결과 불명으로) | FB-TX-06, FB-IDEMP-05 (0065) |

## 2. 계정·주소 (재고 채우기)

| 할 일 | 근거 |
|---|---|
| 생성에 멱등이 없음: 키가 다르면 vault 둘 → 1단계 bulk는 이름 조회 복구 없음 — 작업 id 없이 24시간이 지나면 벤더 호출 없이 만드는 중 재고(PENDING)·경보(사용자 2026-12-02), 이름은 그 작업의 Success 응답 안에서만 맞추고 여럿이면 만드는 중 재고·경보 | FB-VAULT-09 |
| 재고 채우기 응답 유실 → 24시간 안 같은 Idempotency-Key 재전송, 그 뒤엔 다시 보내지 않고 만드는 중 재고(PENDING)·경보(운영자 처리, 사용자 2026-12-02 — 이름 조회 복구 뺌) | FB-IDEMP-01 · FB-VAULT-08 |
| 자산 wallet 재생성 → 1026(400), 기존 것을 안 돌려줌. 2단계 복구 조회 없음(사용자 2026-11-30) — 1026도 성공 확인 못 함(연결 전 재고는 버림). 연결된 재고는 1026 뒤 그 vault 자산 wallet 주소를 한 번 조회해 딱 하나·주소 같음이면 저장 | FB-VAULT-03 · `FireblocksAssetWalletRecoveryTest` |
| 만들 자산 목록 조합의 asset id를 환경별 자산 파일에서 바꿈 → 옛 id로 만든 wallet을 새 id의 보강 완료로 세지 않게 기동 거절(자산 행에 저장한 asset id와 대조) — 시험: 옛 id로 재고를 채운 뒤 새 id를 넣고 기동 | 사용자 결정 2026-11-30 |
| 공통 계약 시험 '응답을 잃으면 결과 불명': 1단계 bulk 시작 응답 유실은 24시간 안 같은 요청 재전송, 그 뒤 다시 보내지 않고 만드는 중 재고(PENDING)·경보(사용자 2026-12-02 이름 조회 뺌). 429 중복 방지 장치 | FB-VAULT-03 |

## 3. 입금

| 할 일 | 근거 |
|---|---|
| 놓친 웹훅 회수 resend_by_query: 최근 72시간·한 번 24시간 이하, 창은 createdAt 기준 양 끝 포함, 시작=끝이면 400, 도착은 최대 58초 늦음 | FB-WH-04·FB-WH-08·FB-WH-12 · fb-direct-test-2026-10-23-q · `ResendBackfillIntegrationTest` |
| 공통 계약 시험 'Fireblocks 놓친 웹훅 회수': 재전송 요청·응답·작업 상태 시나리오(provider-contract-scenarios 입금 절의 재전송 줄들) | — 옛 시험 이름에서 옮김 |
| 블록 포함은 `CONFIRMING` + `blockInfo` + 확인 수 1 이상일 때만(`CONFIRMING`인데 mempool인 경우 있음) | FB-TX-16·FB-TX-35 · fb-direct-test-2026-10-10-h, replace-direct-test-2026-10-12-n R2 (0064) |
| 한 거래 안의 여러 이동 → 레그 번호는 `blockchainIndex`(= logIndex) | FB-TX-20·FB-TX-21·FB-TX-28 · fb-direct-test-2026-10-11-j |
| **블록 바뀜**: `CONFIRMING` 그대로 `blockInfo`만 바뀜 → 확정 전이면 같은 BCTX를 이어 씀, 확정 뒤면 보류(`REINCLUDED_AFTER_FINAL`) | FB-ANS-01·FB-ANS-02, FQ-13 회신 (0037) · `DepositRulesTest` |
| 들어온 거래 `REJECTED`는 최종 아님(동결·해제 가능) | FB-TX-01 (0006·0033) |
| **AML 동결 하위 상태 셋** → 입력째 `SCREENING_HELD` 보류, 입금을 만들거나 바꾸지 않음(입금중이면 그대로), 원장·이벤트 없음, 뒤 알림은 막지 않음(보류 사유 CHECK) | FB-TX-40 · `FireblocksWebhookDecoderTest`("a frozen incoming transfer…") |
| wallet을 안 만든 자산도 vault에 입금 반영됨(관리 밖 관찰로) | FB-VAULT-12, FB-TX-08 · fb-direct-test-2026-10-07-fq17 |
| 목록 조회 after·before는 생성 시각 기준 → 창 밖에서 바뀐 거래는 단건 조회로 쫓음 | FB-ANS-04 |
| vault가 컨트랙트로 묶어 보내면 이동별 순번 없음 — 받는 주소만으로는 이동을 가를 수 없음(같은 계정에 USDC·KRWK를 함께 보내는 묶음이 정상). 받는 곳과 자산을 함께 써서 요청 레그를 맞출 수 있는지는 묶음 실행 설계에서 검증, 묶음 sweep은 AA 쪽 검토 | progress.md에서 옮김 |
| 대상 밖 토큰 오입금 돌려주기(운영 설계 나중 목록): 자산 등록·vault 켜기 → 입금 거래 없이 잔고·체인으로 확인 → 그 주소에 가스 채움 → 송금. 등록 전 몫의 송금은 미확인 | [직접 시험](../vendor/questions/fireblocks-custom-asset-direct-test-2026-11-04.md) |

## 4. 송금

| 할 일 | 근거 |
|---|---|
| 제출 뒤 상태별 해석·실패 하위 상태 — [vendor-error-handling.md](vendor-error-handling.md) 2절 'Fireblocks'와 4절 벤더별 차이(옛 프로젝트 코드를 읽은 기록, 지금 규칙은 transfer.md) | FB-TX-16 |
| `BLOCKED`는 최종(자금 바로 풀림) | FB-ANS-03 |
| 가스 부족: `FAILED` + `INSUFFICIENT_FUNDS_FOR_FEE`(txHash 빈 값) | FB-TX-07 · token-direct-test-2026-10-12-o R5 (0046) |
| **체인에서 빠짐**: `DROPPED_BY_BLOCKCHAIN`은 RBF 교체·mempool 제거·노드 거절·재편성 탈락을 모두 뜻함 → 원 거래 하나만 보고 실패로 정하지 않고 시도 사슬 전체로 판정, 단일 시도면 마지막 hash로 `DROPPED`(`DROPPED_BY_CHAIN`) | FB-TX-12, FB-ANS-02 (0044·0064) · `TransferWorkerIntegrationTest` |

## 5. 그때 정할 것

- Co-Signer 콜백 시험을 열지(공유 workspace 정책 규칙 추가·공개 콜백 서버 필요). 질문 FQ-28~31(미문의).
- Gasless 직접 시험 여부(공유 workspace 설정·정책 규칙 필요).
- 운영 쓰기 한도.
