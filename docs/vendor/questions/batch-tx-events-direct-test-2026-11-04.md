# 기록 — 직접 시험: 한 거래 안 여러 토큰 이동의 웹훅·조회와 순서 칸 (Dfns·Fireblocks, 2026-11-04)

> 하나의 txHash에 토큰 이동이 여럿일 때 두 벤더의 웹훅·조회 API가 몇 건으로, 어떤 차례로, 어떤 순번 칸과 함께 나오는지 보려고 사용자 지시(2026-11-04, 두 벤더 SaaS 실호출 허가, 테스트넷만, 우리 시험 주소·vault만)로 impl 세션이 실행했다. 앞선 같은 주제 시험은 Dfns [묶음 G](dfns-direct-test-2026-10-10-g.md)·Fireblocks [묶음 J](fb-direct-test-2026-10-11-j.md)(Ethereum Sepolia, EOA가 Multicall3로 보냄).
> 실행: 2026-11-03 23:33:20Z~23:45:30Z(KST 11-04 08:33~08:45). 조회 두 번 — r1 23:34:46Z~, r2 23:44:44Z~23:45:30Z(마지막은 Fireblocks 알림 목록). Worker 저장본은 r2 뒤 내려받음.
> 환경: Base Sepolia(chainId 84532). Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘 release·메인넷은 보지 않았다.
> 보내는 쪽 셋:
> - B1: 시험 2 Safe `0x4e4a…b708`(Safe v1.4.1 + Safe4337Module, 주인 = Dfns 시험 키) — userOp 하나에서 MultiSendCallOnly v1.4.1 `0x9641…02e2`를 delegatecall해 이동 8건. Dfns `Eip712` 서명, 공개 번들러 `https://public.pimlico.io/v2/84532/rpc`, paymaster 없음.
> - B2: Fireblocks 시험 vault 92 — `CONTRACT_CALL`로 USDC `approve`(Multicall3, 합계만큼) 뒤 Multicall3 `aggregate3`로 `transferFrom` 3건.
> - B3: Dfns 시험 키의 Base Sepolia 지갑 `0x0d5b…e4e8` — Broadcast `kind` `Transaction`으로 B2와 같은 방식 3건.
> 받는 쪽 둘: Dfns 시험 지갑 `0x95a3…d136`(아래 "Dfns 지갑"), Fireblocks 시험 vault 106 `0x66Bf…d0e6`(아래 "vault 106").
> 자산: USDC(Circle 테스트넷, decimals 6), 다른 에셋은 앞 시험에서 배포한 시험 토큰 TKRW `0xde65…2605`(decimals 6, 두 벤더 모두 등록하지 않음). TKRW는 시험 전에 SimpleAccount(EntryPoint v0.8, 주인 = 같은 Dfns 키)에서 시험 2 Safe로 1.0을 옮겼다(T1).
> 같은 받는 주소·같은 에셋 금액은 일부러 크기 순이 아니게 넣었다 — 금액 순서와 logIndex 순서를 가리려고.
> 웹훅 수신: 사용자 Cloudflare Worker(헤더·본문 원문 바이트 저장). Dfns는 기존 웹훅(구독 `*`), Fireblocks는 기존 Webhooks v2. 시험이 만들거나 지우지 않았다.
> 관찰은 이 workspace·sandbox·이 시점의 거래 세 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T2333*`~`20261103T2344*`(실행마다 폴더)·`runs/batchtx-kv/webhook-dump.json`(Worker 저장본 45건)·`state.json`의 `BATCHTX`, 시험 코드 `batchtx.py`·`batchtx_an.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (준비) SimpleAccount userOp — TKRW 1.0 → 시험 2 Safe. Dfns `Hash` 서명 | success true |
| T2 | (B1) 시험 2 Safe userOp 하나, 이동 8건(아래 R1 표의 L1~L8 차례) | success true, 바깥 거래 `0x8491…edcd`, 블록 54134709(23:33:30Z), 영수증 status 0x1 |
| T3 | (B2) vault 92 `CONTRACT_CALL` 둘 — `approve`, `aggregate3`(Dfns 지갑 0.00022 → vault 106 0.00121 → Dfns 지갑 0.00021) | 둘 다 `COMPLETED`, `aggregate3` 거래 `0x7134…d37d`, 블록 54134829(23:33:54Z) |
| T4 | (B3) Dfns 지갑 `0x0d5b…e4e8` Broadcast 둘 — `approve`, `aggregate3`(vault 106 0.00025 → Dfns 지갑 0.00024 → vault 106 0.00023) | 둘 다 `Confirmed`, `aggregate3` 거래 `0xcd78…8e89`, 블록 54135013(23:34:31Z) |
| T5 | 영수증 읽기(공개 RPC `https://sepolia.base.org`) — 세 거래의 ERC-20 Transfer 로그 | R1 |
| T6 | 조회 r1·r2 — Dfns 지갑 이력(`GET /wallets/{walletId}/history?limit=50`, Dfns 지갑·보낸 Dfns 지갑), Dfns 웹훅 사건 목록(`GET /webhooks/{webhookId}/events`), Fireblocks `GET /v1/transactions?txHash=`·단건 조회·`GET /v1/transactions?destId=106&destType=VAULT_ACCOUNT`·알림 목록(`GET /v1/webhooks/{id}/notifications?resourceId=`) | R2~R6·R9 |
| T7 | Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-03T23:33`) — 45건 중 세 거래의 txHash가 든 것 26건(Dfns 12·Fireblocks 14), 그 밖에 B2 거래의 txHash 전 알림 | R7·R8 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (체인 기준값) 영수증의 Transfer 로그 — 넣은 차례와 logIndex 차례가 같았다.<br>B1 `0x8491…edcd`: 16 L1 USDC 200 → Dfns 지갑 / 17 L2 USDC 1200 → vault 106 / 18 L3 USDC 300 → Dfns 지갑 / 19 L4 TKRW 100000 → Dfns 지갑 / 20 L5 USDC 1100 → vault 106 / 21 L6 USDC 100 → Dfns 지갑 / 22 L7 USDC 1300 → vault 106 / 23 L8 TKRW 200000 → vault 106. 모든 로그의 from은 Safe.<br>B2 `0x7134…d37d`: 0 USDC 220 → Dfns 지갑 / 1 USDC 1210 → vault 106 / 2 USDC 210 → Dfns 지갑. from은 vault 92 주소.<br>B3 `0xcd78…8e89`: 1 USDC 250 → vault 106 / 2 USDC 240 → Dfns 지갑 / 3 USDC 230 → vault 106. from은 `0x0d5b…e4e8`. |
| R2 | (Dfns 지갑 이력 — 받는 쪽) Dfns 지갑 이력에 세 거래의 줄이 7건 — 이동마다 한 줄(B1 4건: USDC 3·TKRW 1, B2 2건, B3 1건). 같은 거래·같은 에셋·같은 받는 지갑 이동이 합쳐지지 않았다. 줄마다 `index`(문자열)가 R1의 logIndex와 같았다. 칸: `walletId`·`network`·`direction`·`timestamp`(블록 시각)·`status` `Confirmed`·`blockNumber`·`txHash`·`index`·`kind` `Erc20Transfer`·`from`·`to`·`value`·`fee`·`contract`·`metadata`·`symbol`·`decimals`. TKRW 줄도 `kind` `Erc20Transfer`, `symbol` "TKRW"로 나왔다. r1·r2가 같았다. |
| R3 | (Dfns 지갑 이력 차례) 응답 차례는 B3 "2" → B2 "0" → B2 "2" → B1 "19" → "21" → "16" → "18"이었다. 거래끼리는 최근 블록이 먼저였지만, 같은 거래 안은 `index` 순서도 역순도 아니었다(B1 19·21·16·18, B2는 0·2). r1·r2 차례가 같았다. |
| R4 | (Dfns 지갑 이력 — 보낸 쪽) B3 보낸 지갑의 이력에 `direction` `Out` 3건(`index` "3" → "1" → "2" 차례), 각 `index`가 logIndex와 같았다. |
| R5 | (Fireblocks — 받는 쪽 vault 106, B1·B3) USDC Transfer 로그마다 들어온 거래 하나 — B1 3건, B3 2건. `operation` `TRANSFER`, `source.type` `UNKNOWN`, `sourceAddress` = 보낸 주소, `destinations` 빈 배열, `networkRecords` 없음. `blockchainIndex`가 logIndex와 같았고(B1 "17"·"20"·"22", B3 "1"·"3"), `index`는 거래 안 vault 106 이동 차례대로 0·1·2(B1), 0·1(B3)이었다. `blockInfo.blockHeight`는 영수증 블록과 같았다. `amountInfo.amount`는 금액과 같았다(예: 1200 → "0.0012"). B1의 TKRW 이동(L8)은 들어온 거래가 없었다(r2까지). |
| R6 | (Fireblocks — 보낸 쪽 vault 92, B2) txHash로 찾은 거래는 `aggregate3`의 `CONTRACT_CALL` 1건뿐이었다. vault 106으로 간 이동(logIndex 1)도 따로 들어온 거래가 생기지 않았다. 그 대신 이 거래의 `networkRecords`에 5개가 있었다: ① `UNKNOWN` → vault 106 0.00121 ② vault 92 → 0x95a3 0.00021 ③ vault 92 → 0x66Bf 0.00121 ④ vault 92 → 0x95a3 0.00022 ⑤ vault 92 → Multicall3 ETH 0. 모두 `type` `CONTRACT_CALL`. 칸은 `source`·`destination`·`destinationAddress`·`assetId`·`netAmount`·`amountUSD`·`networkFee`·`txHash`·`isDropped`뿐 — logIndex·`blockchainIndex`·`index`에 해당하는 칸이 없었다. ②~④는 logIndex 역순으로 놓였다. 거래 최상위의 `blockchainIndex`·`index`도 없었다. |
| R7 | (Fireblocks 웹훅) B1·B3의 들어온 거래마다 `transaction.created`(CONFIRMING, 확인 1, `blockchainIndex`·`index`·`blockInfo` 이미 있음)와 `transaction.status.updated`(COMPLETED) 2건, 모두 10건. Worker 수신 차례는 B1 17 created → 20 created → 17 completed → 22 created → 20 completed → 22 completed, B3 1 created → 1 completed → 3 created → 3 completed — 같은 종류끼리는 logIndex 차례였고, 블록 뒤 2.6~3.8초에 모두 왔다. B2는 `CONTRACT_CALL` 하나의 알림만(SUBMITTED~COMPLETED 8건) — `networkRecords`는 `transaction.network_records.processing_completed`(블록 뒤 2.6초)에서 5개로 처음 실렸다. 알림 목록 API는 `id`·`eventType`·`resourceId`·`status`·시각만 주었다. 같은 알림 id 중복은 없었다. |
| R8 | (Dfns 웹훅) `wallet.blockchainevent.detected`가 이동마다 1건 — Dfns 지갑 In 7건(TKRW 포함), B3 보낸 지갑 Out 3건. 그 밖에 B3 거래의 `wallet.transaction.broadcasted`·`confirmed` 2건. 모두 `deliveryAttempt` 1, 같은 이동(지갑·방향·`index`)이 두 번 온 것은 없었다. `blockchainEvent.index`는 logIndex와 같았다. 사건 시각(`date`)은 블록 뒤 약 3~6초, Worker 수신은 블록 뒤 14~112초였다. 수신 차례: B1 In "18"(+14.2초) → "16"(+15.8초) → "21"(+21.2초) → "19" TKRW(+59.1초), B2 In "2"(+19.5초) → "0"(+64.6초), B3 Out "1"(+25.9초) → "2"(+70.9초) → "3"(+88.6초), B3 In "2"(+112.4초). 거래끼리도 섞였다(B1 TKRW가 B2 뒤, B2 "0"이 B3 Out "1" 뒤). B1의 사건 `date` 차례도 "18"(.780) → "16"(.781) → "19"(.851) → "21"(33.172)으로 logIndex 차례가 아니었다. |
| R9 | (Fireblocks 목록 차례) `GET /v1/transactions?txHash=`와 목적지 vault 필터 목록 모두 `createdAt` 내림차순으로 나왔고, `createdAt`이 logIndex 차례로 커서 결과는 logIndex 역순이었다(B1 22·20·17, B3 3·1). |
| R10 | (다른 에셋) TKRW(두 벤더 모두 미등록)는 Dfns가 지갑 이력·웹훅 모두 이동으로 보였고, Fireblocks는 vault 106 쪽에 아무 거래도 만들지 않았다(R5). |
| R11 | (벤더 지갑이 보낸 묶음) 두 벤더 모두 막히지 않았다 — Fireblocks vault 92 `CONTRACT_CALL`(정책 통과), Dfns Broadcast `kind` `Transaction`(그 지갑에 정책 없음). `approve`는 합계만큼만 줬고 `aggregate3`로 모두 썼다. |

## 순서 칸 정리

| 벤더 | 경우 | 이동마다 건 | 순번 칸 | 벤더 값만으로 한 에셋 이동 순서 복원 |
|---|---|---|---|---|
| Dfns | 받는 쪽·보낸 쪽(이력·웹훅) | 예(R2·R4·R8) | `index` = logIndex, `blockNumber`, `txHash` | 예(관찰) — 받은 차례·목록 차례로는 안 됨(R3·R8), `blockNumber`·`index`로 정렬해야 함 |
| Fireblocks | 바깥에서 vault로 들어옴(B1·B3, USDC 5건 — 미등록 TKRW는 기록 없음 R10) | 예(R5) | `blockchainIndex` = logIndex(문서 FB-TX-10), `blockInfo.blockHeight`, `index` | 예(관찰) — 목록은 역순(R9), `blockHeight`·`blockchainIndex`로 정렬해야 함 |
| Fireblocks | vault가 컨트랙트로 보냄(B2) | 아니오 — `CONTRACT_CALL` 하나 + `networkRecords`(R6) | 없음 | 아니오 — 금액·받는 주소로만 구별, 같은 금액·같은 주소면 못 가림 |

## 정리하지 않은 것
- 각 경우 1회 관찰이다. 웹훅 수신 차례는 이번 관찰일 뿐, Fireblocks에서 같은 종류끼리 logIndex 차례로 온 것(R7)도 보장인지 모른다.
- Fireblocks에 등록된 다른 에셋(예: 다른 테스트 토큰)이 한 거래에 섞인 경우는 보지 못했다(TKRW는 미등록, R10).
- Fireblocks vault가 `CONTRACT_CALL`로 같은 workspace의 다른 vault에 보낸 경우 받는 vault 쪽 기록이 영영 따로 생기지 않는지는 r2(블록 뒤 약 11분)까지만 봤다(R6).
- vault가 보낸 다른 경로(Fireblocks `destinations` 여러 개 송금)는 보지 않았다.
- 서로 다른 거래 사이 토큰 이동 순서: logIndex는 블록 단위라 블록 번호·logIndex로 정렬된다(transactionIndex는 필요 없음). 두 벤더 응답에 transactionIndex 칸은 없었다. 이번에는 세 거래가 서로 다른 블록이라 같은 블록의 두 거래는 보지 않았다.
- 시험 뒤 남은 것: 시험 2 Safe(TKRW 0.7, USDC 0.002035), Dfns·Fireblocks 시험 주소의 받은 시험 금액. Multicall3 허용량은 0으로 끝났다.
