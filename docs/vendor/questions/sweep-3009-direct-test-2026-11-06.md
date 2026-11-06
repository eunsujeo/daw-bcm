# 기록 — 직접 시험: ERC-3009 집금(입금 주소 서명 → relayer 제출)의 벤더 기록 (Dfns·Fireblocks, 2026-11-06)

> 고객 입금 주소(일반 EOA)가 USDC `TransferWithAuthorization`에 서명하고 relayer가 제출해 옴니버스로 모을 때, 두 벤더 이력·웹훅·조회에 무엇이 남는지 보려고 사용자 지시(2026-11-06, 집금·대납 방법 직접 시험 S1~S4, 두 벤더 sandbox 실호출 허가, 테스트넷만)로 impl 세션이 실행했다. 조사 결과는 [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md) 6절, 단계 목록은 [sweep-tests-plan-2026-11-06.md](sweep-tests-plan-2026-11-06.md).
> 실행: 2026-11-06 00:13:20Z~00:30:11Z. 환경: Ethereum Sepolia(chainId 11155111), Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘 release·메인넷은 보지 않았다.
> 주소(시험 이름):
> - Dfns 입금 지갑 dep1 `0x20fa…4d46`, dep2 `0x4186…5655` — 이 시험에서 새로 만든 일반 EOA(코드 없음), 정책 없음.
> - Dfns 옴니버스 = 받는 시험 지갑 `0x3156…0bc7`. Dfns 같은 org relayer = 시험 지갑(주인 키) `0x0d5b…e4e8`.
> - Fireblocks 입금 vault 10212 `0x7096…3154`, 10213 `0xef25…946a` — 이 시험에서 새로 만든 우리 시험 vault. Fireblocks 옴니버스 = vault 106 `0x66Bf…d0e6`. Fireblocks 같은 workspace relayer = vault 92 `0x87C5…9d12`.
> - 바깥 relayer = 로컬 시험 키 `0x648e…968a`(저장소 밖 보관, 두 벤더 밖 주소).
> 자산: USDC(Circle 테스트넷, `0x1c7D…7238`, decimals 6). 서명 메시지: `TransferWithAuthorization`, 도메인 "USDC"·"2"·11155111·USDC 주소, `validAfter` 0, `validBefore` 서명 시각 + 1시간, `nonce` 무작위 32바이트. 서명마다 로컬에서 서명자 주소를 복원해 입금 주소와 같음을 확인했다.
> 웹훅 수신: 사용자 Cloudflare Worker(헤더·본문 원문 저장). Dfns 기존 웹훅(구독 `*`), Fireblocks 기존 Webhooks v2. 시험이 만들거나 지우지 않았다.
> 관찰은 이 workspace·sandbox·이 시점의 거래 몇 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T00*-sweep-*`(실행마다 폴더)·`runs/sweep-kv1`~`sweep-kv3`(Worker 저장본)·`state.json`의 `SWEEP_D`·`SWEEP_F`, 시험 코드 `sweep/sw.py`·`sweep/s34.py`·`sweep/s12.py`·`sweep/seen_all.py`·`sweep/kv.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거: FB-TX-45(R6, 보조 R7)·DFNS-HIST-08(R3, 보조 R4·R8)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (준비) Dfns 입금 지갑 둘 생성, 주인 키 지갑에서 Transfer API로 USDC 0.05씩·바깥 relayer에 ETH 0.01. Fireblocks 입금 vault 둘 생성, MOB_TEST vault에서 `TRANSFER`로 USDC 0.05씩 | 모두 `Confirmed`·`COMPLETED` |
| T2 | (S3) dep1 `Eip712` 서명(옴니버스로 0.01) → 바깥 relayer가 USDC `transferWithAuthorization`(v·r·s 형)을 직접 제출 | 서명 `Signed`(요청 뒤 0.2초), 거래 `0x8cbb…d768`, 블록 12072967(00:17:12Z), 영수증 status 0x1 |
| T3 | (S4) 서명 셋 — A dep1 0.011, B dep2 0.012, C dep2 1000(잔고 초과) → 같은 org relayer가 Broadcast `kind` `Transaction`으로 Multicall3 `aggregate3`(세 호출 모두 `allowFailure` true) | Dfns 거래 `Confirmed`, `0xa6a4…ae9a`, 블록 12072970(00:17:48Z), status 0x1 |
| T4 | (S1) vault 10212 `TYPED_MESSAGE`(`assetId` ETH_TEST5, EIP-712 `TransferWithAuthorization`, to = vault 106 주소) | `BLOCKED`·`BLOCKED_BY_POLICY` — 여기서 Fireblocks 입금 vault 서명은 멈춤(R5) |
| T5 | (S2를 바꾼 시험) Dfns 입금 지갑 서명 셋 — A dep1 0.013, B dep2 0.014, C dep2 1000(잔고 초과), to = vault 106 주소 → vault 92 `CONTRACT_CALL`로 Multicall3 `aggregate3`(`allowFailure` true) | `COMPLETED`, `0xee22…5f8a`, 블록 12072994(00:22:36Z), status 0x1 |
| T6 | 조회 — Dfns 지갑 이력(`GET /wallets/{walletId}/history`)·전송·거래 목록·키 서명 목록·지갑 자산, Fireblocks `GET /v1/transactions?txHash=`·단건·목적지·출발지 vault 목록·vault 자산 잔고·알림 목록, 정책 읽기(`GET /v1/policy/active_policy?policyType=TYPED_MESSAGE`). 마지막 조회 00:30:11Z | R3~R8 |
| T7 | Worker 저장본 받기(`--since 2026-11-06T00:12`, 세 번) | R4·R7 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (체인 — S3·S4) S3 영수증: logIndex 191 `AuthorizationUsed`(authorizer = dep1, nonce = 서명의 nonce), 192 `Transfer` dep1 → 옴니버스 10000. 바깥 거래 from = 바깥 relayer, to = USDC. S4 영수증: 100 `AuthorizationUsed`(dep1) → 101 `Transfer` dep1 11000 → 102 `AuthorizationUsed`(dep2) → 103 `Transfer` dep2 12000. C(잔고 초과)는 로그가 하나도 없었고 거래는 성공(status 0x1)이었다. dep2 잔고는 B만큼만 줄었다. |
| R2 | (체인 — S2를 바꾼 시험) 영수증: 36 `AuthorizationUsed`(dep1) → 37 `Transfer` dep1 → vault 106 13000 → 38 `AuthorizationUsed`(dep2) → 39 `Transfer` dep2 → vault 106 14000. C는 로그 없음, 거래 status 0x1, 바깥 거래 from = vault 92. |
| R3 | (Dfns 지갑 이력) 이동마다 한 줄, `kind` `Erc20Transfer`, `from` = 입금 지갑(relayer 아님), `index` = logIndex. dep1 `Out` 192(S3)·101(S4)·37(T5), dep2 `Out` 103(S4)·39(T5), 옴니버스 `In` 192·101·103. relayer(주인 키 지갑) 이력에는 이 거래들의 줄이 없었다. 실패한 C는 어느 지갑 이력에도 없었다. dep1·dep2의 전송 목록(`/transfers`)과 거래 목록(`/transactions`)은 0건이었다. 키 서명 목록에 서명 요청마다 `Signed` 한 줄(`requestBody.kind` `Eip712`, 요청한 `externalId`). 지갑 자산 잔고(dep1 11000·dep2 18000, 00:28Z)는 체인 잔고와 같았다. |
| R4 | (Dfns 웹훅) 입금 지갑 쪽 출금은 `wallet.blockchainevent.detected`(`direction` `Out`, `index` = logIndex)로만 왔고 `wallet.transfer.*`·`wallet.transaction.*`는 없었다. 옴니버스는 같은 이동마다 `detected` `In`. S4 relayer는 `wallet.transaction.requested`·`broadcasted`·`confirmed`. 서명마다 `wallet.signature.requested`·`signed`. 실패한 C는 서명 사건만 있고 `detected`가 없었다. 모두 `deliveryAttempt` 1, 같은 사건 중복 없음. 사건 시각(`date`)과 Worker 수신 사이는 0.1초~약 3분 30초였고(예: S4 `transaction.confirmed` `date` 00:18:43Z → 수신 00:21:12Z, S3 `signature.requested` `date` 00:17:09Z → 수신 00:19:36Z), 수신 차례는 사건 차례와 달랐다(같은 서명의 `signed`가 `requested`보다 먼저 옴). `detected`의 `date`는 블록 뒤 약 54~60초(S3·S4)였다. |
| R5 | (Fireblocks 입금 vault 서명 막힘) vault 10212의 `TYPED_MESSAGE`는 `PENDING_ENRICHMENT` 뒤 `BLOCKED`·`BLOCKED_BY_POLICY`(웹훅 `transaction.created` 1건·`status.updated` 2건 — PENDING_ENRICHMENT·BLOCKED). 정책 읽기: `TYPED_MESSAGE` 허용 규칙 셋의 출발 vault는 0(특정 자산만)·10·106(`platform` safe, `operations` SafeOp만)뿐이었다 — 새 vault는 어느 규칙에도 없다. vault 10은 우리 시험 vault가 아니어서 쓰지 않았다. 그래서 Fireblocks 입금 vault 쪽 출금 기록(S1의 ③ 출금 거래·`notBroadcastByFireblocks`·잔고 갱신, ④ `typedMessageEnrichment`·`policyEnrichment`)과 vault 서명으로 만든 S2는 보지 못했다. |
| R6 | (Fireblocks — relayer vault 92가 낸 묶음, T5) txHash로 찾은 거래는 vault 92의 `CONTRACT_CALL` 1건뿐이었다. 바깥 주소(Dfns 입금 지갑)에서 vault 106으로 간 이동인데도 vault 106 쪽 들어온 거래는 생기지 않았다(목적지 vault 106 목록, 블록 뒤 약 1분·6분·7분 30초 조회). 이동은 그 거래의 `networkRecords`에만 있었다: ① `UNKNOWN`("External") → vault 106 USDC 0.014 ② `UNKNOWN` → vault 106 USDC 0.013 ③ vault 92 → Multicall3 ETH 0. 칸은 `source`·`destination`·`destinationAddress`·`assetId`·`netAmount`·`amountUSD`·`networkFee`·`txHash`·`isDropped`·`type`뿐 — `networkRecords` 자체에는 이동별 보낸 주소(입금 지갑)·logIndex 칸이 없었다. 같은 거래 응답의 `extraParameters.contractCallData`·`contractCallDecodedData`(우리가 보낸 호출 입력)에는 입금 주소·금액·nonce가 들어 있다 — 입력의 어느 호출이 실제로 실행됐는지는 응답이 연결해 주지 않는다. 거래 최상위에 `blockchainIndex`·`index`·`notBroadcastByFireblocks` 칸은 응답에 없었다. vault 106 USDC 잔고(0.327, `blockHeight` 12072994)는 체인 잔고와 같았다. |
| R7 | (Fireblocks 웹훅 — T5) `CONTRACT_CALL`의 `transaction.created` → `status.updated`(PENDING_ENRICHMENT·QUEUED·PENDING_SIGNATURE·BROADCASTING·CONFIRMING·COMPLETED). 본문의 `networkRecords`는 BROADCASTING·CONFIRMING에서 1개(vault 92 → Multicall3), COMPLETED에서 3개였다. vault 106 쪽 알림은 없었다. `transaction.network_records.processing_completed`는 00:30Z 저장본까지 오지 않았다. |
| R8 | (같은 묶음의 Dfns 쪽 — T5) dep1·dep2 이력 `Out` 37·39와 `detected` `Out` 2건이 왔다 — 제출한 쪽이 Fireblocks vault여도 R3·R4와 같은 모양이었다. |

## 정리

| 질문 | Dfns | Fireblocks |
|---|---|---|
| 입금 주소 쪽 출금이 보이나 | 보임 — 이력 `Out`·`detected` `Out`, `from` = 입금 지갑, `index` = logIndex(R3·R4·R8). 송금 기록(전송·거래)은 없음 | 못 봄 — 입금 vault 서명이 정책에 막힘(R5) |
| 옴니버스 입금이 보이나 | 보임 — 이력 `In`·`detected` `In`, 제출자가 누구든(R3·R4) | relayer가 같은 workspace vault면 들어온 거래 없음, relayer 거래 `networkRecords`에 `UNKNOWN` 출발만, 보낸 주소·logIndex 없음(R6) |
| 묶음 한 건 실패 | 실패 건은 서명 기록만, 이동 기록 없음, 바깥 거래는 `Confirmed`(R1·R3·R4) | 바깥 거래 `COMPLETED`, 실패 건 기록 없음(R2·R6) |
| 이동별 결과로 쓸 수 있는 것 | 이력·웹훅의 `index`·`from`(관찰) | 판단: 체인 영수증(`AuthorizationUsed`·`Transfer`)으로 본다 — `networkRecords`에는 보낸 주소·logIndex가 없고, 호출 입력은 실행 결과와 연결되지 않음(R2·R6) |

## Fireblocks 정책에 필요한 변경 (바꾸지 않음)

- 상태(사용자 2026-11-06): 공용 정책 규칙 필요 — 사용자가 workspace 관리자에게 요청 예정.
- 규칙 게시 뒤(2026-11-06) S1·S2를 다시 했다: [sweep-fb-rerun-direct-test-2026-11-06.md](sweep-fb-rerun-direct-test-2026-11-06.md).
- 공용 workspace라 바꾸지 않았다. S1·S2(Fireblocks 입금 vault 서명)를 하려면 `TYPED_MESSAGE` 허용 규칙 하나가 필요하다:
  - 출발: vault 10212·10213(이 시험의 입금 vault)
  - 시작자: 우리 API user(시험 거래를 만든 사용자)
  - 자산: ETH_TEST5(또는 전체), 목적지: 전체
  - `platform`·`operations`: 일반 EIP-712(Safe·SafeOp 한정이 아님)
  - 결과: ALLOW, 서명자: 시작자
- 규칙이 생기면 같은 코드(`sweep/s12.py s1`·`s2`)로 다시 돌린다.

## 정리하지 않은 것
- 각 경우 1회 관찰이다. 웹훅 지연(최대 약 3분 30초)은 이번 관찰일 뿐이다.
- Dfns 웹훅 사건 목록 API(`GET /webhooks/{webhookId}/events`)를 00:19~00:20Z에 조회했을 때 그 뒤에 Worker가 받은 사건 일부가 목록에 없었다. 목록의 정렬·반영 시점은 보지 않았고, 이 기록의 웹훅 관찰은 Worker 저장본 기준이다.
- 바깥 relayer가 Fireblocks 옴니버스로 제출하는 경우(옴니버스 vault에 `UNKNOWN` 들어온 거래가 생기는지)는 이번에 보지 않았다 — 앞선 시험은 [multi-aa-to-fireblocks-bundled-direct-test-2026-11-04.md](multi-aa-to-fireblocks-bundled-direct-test-2026-11-04.md).
- vault 106 쪽 들어온 거래가 영영 안 생기는지는 블록 뒤 약 7분 30초까지만 봤다(R6).
- Dfns relayer 지갑 이력에 바깥 거래(가스만 쓴 거래) 줄이 없는 것은 이 거래들에 그 지갑의 토큰·ETH 이동이 없어서로 보이나 확인하지 않았다(추론).
- 3009는 서명만 있으면 누구나 제출할 수 있다. 이번에는 우리 relayer만 제출했다.
- 시험 뒤 남은 것: dep1·dep2 USDC(00:28Z dep1 0.011·dep2 0.018 — 뒤의 permit 시험이 더 썼다), 바깥 relayer ETH 약 0.009, Fireblocks 입금 vault 10212·10213 USDC 0.05씩.
