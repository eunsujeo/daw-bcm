# 기록 — 직접 시험: 스마트 계정 둘이 한 거래로 Fireblocks vault에 보낸 입금 (2026-11-04)

> [스마트 계정 둘 → Dfns 지갑 시험](multi-aa-to-dfns-direct-test-2026-11-04.md)(같은 날, 두 userOp가 번들러 거래 하나에 묶임)을 받는 쪽만 Fireblocks 시험 vault 106으로 바꿔 다시 했다. 한 바깥 거래에 묶인 두 계정의 입금이 Fireblocks 들어온 거래·웹훅에 어떻게 나오는지 보려고 사용자 지시(2026-11-04)로 impl 세션이 실행했다.
> 실행: 2026-11-04 04:34:55Z~04:36:30Z. Worker 저장본은 끝난 뒤 내려받음.
> 환경: Base Sepolia(chainId 84532). Fireblocks 테스트넷 workspace(API 환경 US), Dfns SaaS sandbox(계정 A 서명만). 온프렘·메인넷은 보지 않았다.
> 보내는 쪽(앞 시험과 같은 계정): SimpleAccount(EntryPoint v0.8) 계정 A `0x4072…1E75`(주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키, Dfns `Hash` 서명), 계정 B `0xA4f0…F5c4`(주인 = Fireblocks vault 10 키, `TYPED_MESSAGE` `EIP712` 서명 — 서명만, vault 10 자금은 움직이지 않음).
> 받는 쪽: Fireblocks 시험 vault 106 `0x66Bf…d0e6`.
> 묶음: 앞 시험과 같음 — userOp 하나에 USDC 0.01 + 그 계정이 만든 시험 토큰 TKRW 1(계정 A `0xde65…2605`, 계정 B `0x1dD0…7Efa`, 둘 다 decimals 6). 계정 A의 TKRW는 workspace 자산 `TKRW_BASECHAIN_ETH_TEST5_SCUV`로 등록돼 vault 106에 켜져 있다([자산 등록 시험](fireblocks-custom-asset-direct-test-2026-11-04.md)). 계정 B의 TKRW는 등록하지 않았다. 성공 묶음만 했다.
> 번들러: 키 없는 공개 엔드포인트 `https://public.pimlico.io/v2/84532/rpc`. paymaster 없음. 두 userOp를 미리 서명해 두고 두 스레드로 거의 동시에 제출했다(앞 시험과 같은 방법). 묶이지 않으면 세 번까지 다시 하기로 했고, 첫 번에 묶였다.
> 웹훅 수신: 사용자 Cloudflare Worker. Fireblocks·Dfns 기존 웹훅. 시험이 만들거나 지우지 않았다.
> 관찰은 이 sandbox·workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T043455Z-multifb-ok`·`20261104T043627Z-multifb-seen`·`runs/multifb-kv/webhook-dump.json`(Worker 저장본 13건)·`state.json`의 `MULTI_FB`, 시험 코드 `multi_fb.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 계정 A·B userOp 하나씩 만들고 서명 — 가스 추정, A는 Dfns `Hash`, B는 Fireblocks `TYPED_MESSAGE` | 둘 다 서명이 주인 주소로 복원됨 |
| T2 | 두 userOp를 `eth_sendUserOperation`으로 동시에 제출(A 04:35:11.082Z, B 04:35:11.084Z) | R1 |
| T3 | 전후 잔고(공개 RPC `balanceOf`) | R1 |
| T4 | txHash로 조회 `GET /v1/transactions?txHash=<R1 거래>`(04:36:28Z) | R2 |
| T5 | 받는 vault 기준 조회 `GET /v1/transactions?destType=VAULT_ACCOUNT&destId=106&after=<블록 10분 전>&limit=100`(04:36:29Z) | R2 |
| T6 | Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-04T04:34`) — 13건 | R3 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 두 userOp가 같은 바깥 거래 하나 `0x51c8d3dfb24593edbd5c46e60f77e693a73e74194a6aeb6f95bfb73d4546c462`(블록 54225216, 04:35:12Z, 블록 안 `transactionIndex` 2 — 0부터)에 들어갔고 둘 다 success true였다. 바깥 거래 from은 번들러 EOA `0x43377dbea2343d54b8548b4df2c8b8333ded891b`(앞 시험과 다른 EOA). Transfer 로그 넷 — logIndex 3 A USDC 0.01, 4 A TKRW 1, 6 B USDC 0.01, 7 B TKRW 1(모두 vault 106으로). 잔고는 A·B 모두 USDC −0.01·TKRW −1, vault 106 USDC +0.02·두 TKRW +1씩. |
| R2 | (들어온 거래) txHash 조회와 받는 vault 기준 조회 모두 같은 3건이었다(받는 vault 기준 조회의 그 기간 결과도 이 3건뿐). 이동마다 1건이고 합쳐지지 않았다 — A USDC(`blockchainIndex` "3"), B USDC("6"), A TKRW("4", `assetId` `TKRW_BASECHAIN_ETH_TEST5_SCUV`). 셋 모두 `operation` `TRANSFER`, `status` `COMPLETED`, `source.type` `UNKNOWN`(name External), `sourceAddress` = 그 이동을 보낸 스마트 계정 주소, `destination` vault 106, `blockInfo.blockHeight` "54225216", `numOfConfirmations` 1. `blockchainIndex`는 체인 logIndex와 같았다. `index`는 A USDC 0, B USDC 1, A TKRW 0이었다. 등록하지 않은 계정 B의 TKRW 이동(logIndex 7)은 거래가 없었다. `createdAt` 차례는 A USDC(04:35:13.748Z, 블록 뒤 약 1.7초) → B USDC(14.086Z) → A TKRW(14.442Z), 응답 차례는 그 역순이었다. 세 건의 `feeInfo.networkFee`는 모두 "0.000001356587783647"로, 바깥 거래 영수증의 gasUsed × effectiveGasPrice(1356587782790 wei) + l1Fee(857 wei)와 같았다. |
| R3 | (웹훅) R2의 거래마다 `transaction.created`(`CONFIRMING`, `subStatus` `PENDING_BLOCKCHAIN_CONFIRMATIONS`) 1건과 `transaction.status.updated`(`COMPLETED`, `CONFIRMED`) 1건, 모두 6건. 두 웹훅 모두 `blockchainIndex`·`blockInfo.blockHeight`가 들어 있었다. Worker 수신 차례·시각: A USDC created 04:35:14.079Z → updated 14.399Z → B USDC created 14.456Z → updated 14.770Z → A TKRW created 14.880Z → updated 15.193Z(블록 뒤 약 2.1~3.2초). 그 밖 7건은 계정 B 서명용 `TYPED_MESSAGE` 거래의 알림 5건(`created`·`status.updated`)과 계정 A 서명의 Dfns `wallet.signature.*` 2건이다. |
| R4 | (번들러 EOA) 번들러 EOA 주소는 R2 조회 응답·R3 웹훅(13건 전체) 어느 칸에도 나오지 않았다. 번들러가 낸 바깥 거래 수수료 전체가 들어온 거래마다 같은 값으로 나왔다 — R2 조회 응답의 `fee`·`networkFee`·`feeInfo.networkFee`, R3 입금 웹훅 6건의 `feeInfo.networkFee`. |

## Dfns 시험과 비교

| | Dfns 지갑([앞 시험](multi-aa-to-dfns-direct-test-2026-11-04.md)) | Fireblocks vault 106(이번) |
|---|---|---|
| 두 계정 요청 | 동시에 제출해 바깥 거래 하나에 묶임 | 같음(첫 번에 묶임) |
| 들어온 기록 | 이동마다 이력 한 줄, 4줄(USDC 둘·TKRW 둘) | 이동마다 거래 1건, 3건(USDC 둘·등록한 계정 A TKRW). 등록하지 않은 계정 B TKRW는 없음 |
| 보낸 주소 칸 | `from` = 각 스마트 계정 | `sourceAddress` = 각 스마트 계정, `source.type` `UNKNOWN` |
| 순번 칸 | `index` = logIndex | `blockchainIndex` = logIndex(`index`는 다른 값) |
| 블록 번호 칸 | `blockNumber` | `blockInfo.blockHeight` |
| 수수료 칸 | 줄마다 `fee` = 바깥 거래 수수료 전체 | 거래마다 `fee`·`networkFee`·`feeInfo.networkFee` = 바깥 거래 수수료 전체 |
| 웹훅 | `detected` 이동마다 1건, 블록 뒤 약 3~34초, 도착 차례는 logIndex 차례 아님 | 거래마다 `created`·`status.updated` 1건씩, 블록 뒤 약 2~3초, 이번엔 logIndex 차례가 아님(3 → 6 → 4) |
| 번들러 EOA | 어느 칸에도 없음 | 어느 칸에도 없음 |

## 정리하지 않은 것
- 1회 관찰이다. 두 userOp가 한 거래에 묶인 것은 이번 공개 번들러의 동작이며, 묶일지는 번들러가 정한다.
- `index` 값의 뜻(이번엔 같은 자산 안에서 0·1로 보임)은 문서로 확인하지 않았다.
- Fireblocks 조회·웹훅에 userOpHash에 해당하는 칸은 없었다(R2·R3).
- 시험 뒤 남은 것: vault 106이 받은 USDC 0.02·계정 A TKRW 1(Fireblocks 잔고), 계정 B TKRW 1(체인에만, 자산 등록 안 됨). 두 계정의 잔고는 USDC 0.02씩.
