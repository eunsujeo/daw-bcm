# 기록 — 직접 시험: Fireblocks에 시험 토큰을 자산으로 등록한 뒤 입금·돌려보내기 (2026-11-04)

> [묶음 거래 시험](batch-tx-events-direct-test-2026-11-04.md) R10에서 Fireblocks가 입금 거래를 만들지 않은 시험 토큰 TKRW를 workspace에 자산으로 등록하고, 입금이 잡히는지와 받은 vault에서 보낸 주소로 돌려보낼 수 있는지 보려고 사용자 지시(2026-11-04, 공유 workspace — 이 자산 추가 외 설정 변경 금지, 다른 사람 vault 자금 이동 금지)로 impl 세션이 실행했다.
> 실행: 2026-11-04 00:54:27Z~01:01:20Z(KST 09:54~10:01). 웹훅 저장본은 끝난 뒤 내려받음.
> 환경: Base Sepolia(chainId 84532), Fireblocks 테스트넷 workspace(API 환경 US). 메인넷·다른 workspace는 보지 않았다.
> 토큰: TKRW `0xde65…2605`(decimals 6, 앞 시험에서 배포한 시험 토큰).
> 받는 vault: Fireblocks 시험 vault 106 `0x66Bf…d0e6`(묶음 거래 시험과 같은 vault). 보낸 주소: SimpleAccount `0x4072…1E75`(EntryPoint v0.8, 주인 = Dfns 시험 키, 아래 "SA_D").
> 가스 채우기: Fireblocks 시험 vault 92(우리 vault) → vault 106.
> 관찰은 이 workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T0054*`~`20261104T0101*`(실행마다 폴더)·`runs/custom-kv/webhook-dump.json`(Worker 저장본 18건, Fireblocks 16건)·`state.json`의 `CUSTOM_ASSET`, 시험 코드 `cat1.py`~`cat6.py`·`custom_asset.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 등록 전 확인 — `GET /v1/supported_assets`, `GET /v1/assets?blockchainId=<BASECHAIN_ETH_TEST5의 blockchainId>&pageSize=200` | TKRW 컨트랙트 자산 없음(R1) |
| T2 | 등록 — `POST /v1/assets` `{"blockchainId":"BASECHAIN_ETH_TEST5","address":"0xde65…2605"}`(00:55:17Z) | 200(R1) |
| T3 | vault 106 — `GET /v1/vault/accounts/106/{assetId}`(켜기 전), `POST /v1/vault/accounts/106/{assetId}`(켜기, 00:55:39Z), 주소·잔고 조회 | R2 |
| T4 | 옛 입금 조회 — 켜기 전·켠 뒤 약 1.5분·약 6분: `GET /v1/transactions?txHash=<묶음 거래 1>`, `GET /v1/transactions?assets={assetId}` | R3 |
| T5 | 체인 기준값 — vault 106 주소의 TKRW `balanceOf`, `state.json`에 남은 모든 거래 영수증에서 vault 106으로 간 TKRW Transfer 로그(공개 RPC는 `eth_getLogs`가 200블록씩만 돼서 이 방법으로) | R3 |
| T6 | 새 입금 — SA_D userOp 하나(TKRW 0.03 → vault 106), Dfns `Hash` 서명, 공개 번들러 | 거래 `0xb0b4…51e6`, 블록 54160143(00:58:17Z), logIndex 2, 영수증 status 0x1 |
| T7 | 새 입금 조회(00:59:06Z~) — txHash로·단건·자산으로 거래 조회, 잔고 | R4 |
| T8 | 돌려보내기 1 — vault 106(Base ETH 0) → SA_D TKRW 0.01, `POST /v1/transactions` `assetId` TKRW 자산 ID, `destination` `ONE_TIME_ADDRESS`(00:59:27Z) | R5 |
| T9 | 가스 채우기 — vault 92 → vault 106 `BASECHAIN_ETH_TEST5` 0.0005(00:59:38Z) | `COMPLETED`, 거래 `0xfc7a…13fd`, 블록 54160589 |
| T10 | 돌려보내기 2 — T8과 같은 요청(00:59:58Z) | R6 |
| T11 | 마지막 조회(01:00:56Z~) — 거래·잔고·알림 목록, Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-04T00:54`) | R3·R7 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (등록) 등록 전 지원 자산 목록(1066건)과 Base Sepolia 자산 목록(한 페이지)에 TKRW 컨트랙트 자산이 없었다(기호가 비슷한 `TESTKRW_BASECHAIN_ETH_TEST5_84N8`은 다른 컨트랙트 `0xF405…04eA`). 등록 응답: `legacyId` `TKRW_BASECHAIN_ETH_TEST5_SCUV`, `assetClass` FT, `onchain` symbol TKRW·name "Test KRW"·decimals 6·standard ERC20, `metadata.scope` Local, `deprecated` false. 컨트랙트에서 읽은 값과 같았다. |
| R2 | (vault에 켜기) 켜기 전 `GET /v1/vault/accounts/106/TKRW_BASECHAIN_ETH_TEST5_SCUV`는 404 code 1006. 켜기 응답 `{"id":"106","address":"0x66Bf…d0e6"}` — `BASECHAIN_ETH_TEST5`·USDC와 같은 주소(`bip44AddressIndex` 0). 켠 직후 잔고 `total`·`balance`·`available` 1.2, `blockHeight` 54159358. |
| R3 | (등록 전에 들어온 입금) 체인에서 vault 106 주소의 TKRW 잔고는 1200000(1.2)이었고, 찾은 Transfer 로그는 둘이다: 11-02 `0xa317…a033` 블록 53433676 logIndex 2 SA_D → 1.0, 11-04 묶음 거래 1 `0x8491…edcd` 블록 54134709 logIndex 23 시험 2 Safe → 0.2. 두 이동 모두 등록·켜기 뒤 마지막 조회(01:01:14Z, 등록 약 6분 뒤)까지 Fireblocks 거래가 생기지 않았다 — 묶음 거래 1의 txHash 조회는 USDC 3건만, 자산으로 조회는 새 입금·돌려보내기 거래만. 잔고에는 두 이동이 합쳐져 있었다(새 입금 전 `available` 1.2). |
| R4 | (새 입금) 거래 하나 — `operation` `TRANSFER`, `source.type` `UNKNOWN`(name External), `sourceAddress` = SA_D, `destination` vault 106, `amountInfo.amount` "0.03", `blockchainIndex` "2"(= logIndex), `blockInfo.blockHeight` "54160143"(= 영수증 블록), `index` 0, `numOfConfirmations` 1. USDC 입금(묶음 거래 시험 R5)과 같은 칸이 왔다. 잔고 1.2 → 1.23. |
| R5 | (돌려보내기 1, vault 106 Base ETH 0) 생성 응답 `SUBMITTED` 뒤 3초 안에 `FAILED`, `subStatus` `INSUFFICIENT_FUNDS_FOR_FEE`, `feeCurrency` `BASECHAIN_ETH_TEST5`, `txHash` 빈 값, `networkFee` -1. 체인 거래 없음, TKRW 잔고 1.23 그대로. |
| R6 | (돌려보내기 2, vault 106 Base ETH 0.0005) `COMPLETED`, 거래 `0x3614…daf6`, 블록 54160702(01:00:09Z), logIndex 0 vault 106 → SA_D TKRW 0.01. 웹훅 상태 차례 `SUBMITTED` → `QUEUED` → `PENDING_SIGNATURE` → `BROADCASTING` → `CONFIRMING` → `COMPLETED` — 승인 대기(`PENDING_AUTHORIZATION`)·`BLOCKED` 없음, 응답·웹훅에 `authorizationInfo` 키 없음. 영수증 `from` = vault 106 주소. `feeInfo` networkFee 0.000035432280000176(L2 0.00003543228, L1 1.7599989391228754e-16), `feeCurrency` `BASECHAIN_ETH_TEST5`. vault 106 Base ETH 0.0005 → 0.000464567719999824로 그만큼 줄었고 체인 잔고(464567719999824 wei)와 같았다. TKRW 1.23 → 1.22. `COMPLETED` 응답에 `blockchainIndex` "0"·`blockInfo.blockHeight` "54160702", `index` 없음. |
| R7 | (웹훅) 새 입금은 `transaction.created`(`CONFIRMING`, `blockchainIndex`·`blockInfo`·`index` 이미 있음, Worker 수신 00:58:19.341Z = 블록 뒤 약 2.3초)와 `transaction.status.updated`(`COMPLETED`, 00:58:19.729Z) 2건. 돌려보내기 1은 created(`SUBMITTED`)·status.updated(`FAILED`) 2건, 돌려보내기 2는 created 1건 + status.updated 5건. 같은 알림 중복은 없었다. |
| R8 | (가스 채우기 거래, 네이티브 Base ETH) `COMPLETED` 응답에 `blockInfo.blockHeight`는 있고 `blockchainIndex` 키는 없고, `index` 0이었다. |
| R9 | (등록 전 몫을 보낼 수 있나) 잔고 수치로는 등록 전 1.2가 `available`에 들어 있었다. 돌려보낸 0.01은 새 입금 0.03보다 작아, 등록 전 몫을 실제로 보냈는지는 이 시험으로 가려지지 않는다. |

## 정리하지 않은 것
- 각 경우 1회 관찰이다. 등록 전 입금이 더 오래 지나서 거래로 생기는지는 등록 약 6분 뒤까지만 봤다.
- 돌려보내기가 정책에 걸리지 않은 것은 이 workspace의 지금 정책에서의 결과다. 정책 규칙은 읽지 않았다.
- 돌려보낸 받는 곳은 스마트 계정(SA_D)이다. 일반 EOA로 돌려보낸 경우는 보지 않았다.
- 등록 전 몫(1.2)보다 큰 금액이나 새 입금보다 큰 금액은 보내지 않았다(R9).
- Dfns는 이번에 보지 않았다(받는 쪽이 Fireblocks뿐).

## 남은 것
- Fireblocks workspace에 등록한 자산 `TKRW_BASECHAIN_ETH_TEST5_SCUV` — 유지(사용자 결정 11-04).
- vault 106에 켠 TKRW 자산과 잔고 1.22 TKRW, Base ETH 0.000464567719999824(가스 채운 것의 나머지).
- SA_D는 TKRW 0.01을 돌려받았다.
- 등록 전 몫을 쓰는 더 큰 금액(새 입금에서 남은 0.02보다 큰 금액)으로 돌려보내는 시험은 지금 하지 않는다(나중에 정함, 사용자 결정 11-04).
