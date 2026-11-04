# 기록 — 직접 시험: 스마트 계정 둘이 Dfns 지갑으로 보낸 입금 (2026-11-04)

> [11-02 시험 A](aa-direct-test-2026-11-02.md)(T17·T18·R13 — 스마트 계정 둘 → Fireblocks vault 106)를 받는 쪽만 Dfns 시험 지갑으로 바꿔 다시 했다. Dfns 지갑 이력·웹훅에 스마트 계정 입금이 어떻게 나오는지, 두 계정의 요청이 번들러 거래 하나에 묶이는지 보려고 사용자 지시(2026-11-04, 두 벤더 sandbox 실호출 허가)로 impl 세션이 실행했다.
> 실행: 2026-11-04 04:23:17Z~04:26:09Z. Worker 저장본은 끝난 뒤 내려받음.
> 환경: Base Sepolia(chainId 84532). Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘·메인넷은 보지 않았다.
> 보내는 쪽(11-02와 같은 계정): SimpleAccount(EntryPoint v0.8) 계정 A `0x4072…1E75`(주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키, Dfns `Hash` 서명), 계정 B `0xA4f0…F5c4`(주인 = Fireblocks vault 10 키, `TYPED_MESSAGE` `EIP712` 서명 — 서명만, vault 10 자금은 움직이지 않음).
> 받는 쪽: Dfns 시험 지갑 `0x95a3…d136`(`wa-01k48-25ddp-e599dasa93jjmksl`).
> 묶음: 11-02 T18과 같음 — userOp 하나에 USDC 0.01 + 그 계정이 만든 시험 토큰 TKRW 1(계정 A `0xde65…2605`, 계정 B `0x1dD0…7Efa`, 둘 다 decimals 6). 실패 묶음은 TKRW 수량을 잔고보다 크게(최소 단위 10^15 = TKRW 10^9).
> 번들러: 키 없는 공개 엔드포인트 `https://public.pimlico.io/v2/84532/rpc`. paymaster 없음. 성공 묶음은 두 userOp를 미리 서명해 두고 두 스레드로 거의 동시에 제출했다.
> 웹훅 수신: 사용자 Cloudflare Worker. Dfns는 기존 웹훅(구독 `*`). 시험이 만들거나 지우지 않았다.
> 관찰은 이 sandbox·workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T042317Z-multi-ok`·`20261104T042349Z-multi-fail`·`20261104T042609Z-multi-seen`·`runs/multi-kv/webhook-dump.json`(Worker 저장본 13건)·`state.json`의 `MULTI`, 시험 코드 `multi.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (성공 묶음) 계정 A·B userOp 하나씩 만들고 서명 — 가스 추정, A는 Dfns `Hash`, B는 Fireblocks `TYPED_MESSAGE` | 둘 다 서명이 주인 주소로 복원됨 |
| T2 | 두 userOp를 `eth_sendUserOperation`으로 동시에 제출(A 04:23:32.930Z, B 04:23:32.931Z) | R1 |
| T3 | (실패 묶음) 계정 A userOp 하나 — USDC 0.01 + TKRW 최소 단위 10^15(TKRW 10^9, 잔고 초과). 가스 추정은 TKRW 최소 단위 1(TKRW 0.000001)로 하고 callGasLimit 두 배로 서명·제출(04:23:56.252Z) | R2 |
| T4 | 전후 잔고(공개 RPC `balanceOf`) | R1·R2 |
| T5 | Dfns 지갑 이력(`GET /wallets/{walletId}/history?limit=50`, 04:26:09Z) | R3 |
| T6 | Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-04T04:22`) — 13건 | R4 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (성공 묶음) 두 userOp가 같은 바깥 거래 하나 `0xc0e1df01f14780b922ba26f016d1f445fd9443cc12b9f6e34e1646f5f56b23ed`(블록 54221725, 04:23:33Z, 블록 안 `transactionIndex` 2 — 0부터)에 들어갔고 둘 다 success true였다. 바깥 거래 from은 번들러 EOA `0x4337316b905049c7742687800dcce8833b1dbc2e`. Transfer 로그 넷 — logIndex 3 A USDC 0.01, 4 A TKRW 1, 6 B USDC 0.01, 7 B TKRW 1(모두 Dfns 지갑으로). 잔고는 A·B 모두 USDC −0.01·TKRW −1, Dfns 지갑 USDC +0.02·두 TKRW +1씩. |
| R2 | (실패 묶음) 공개 번들러가 받아 체인에 올렸다 — 거래 `0xb1b3e441451bc1eba087f03ea373473fa28758d8033aea90da5e36378b3b3487`(블록 54221842, 04:23:57Z), from은 다른 번들러 EOA `0x4337350b136106bb7ab5cadca839630fe49c1190`. userOp success false, Transfer 로그 없음, 보낸 쪽·받는 쪽 잔고 변화 없음. |
| R3 | (Dfns 지갑 이력) R1 거래의 이동마다 한 줄, 모두 4줄 — `direction` `In`, `status` `Confirmed`, `blockNumber` 54221725, `txHash` = R1, `kind` `Erc20Transfer`. `index`는 logIndex와 같았다("3"·"4"·"6"·"7"). `from`은 각 이동을 보낸 스마트 계정 주소(A `0x4072…`, B `0xa4f0…`)였다. TKRW 두 줄은 `symbol` "TKRW"·각 토큰 `contract`로 나왔다. 응답 차례는 "7" → "3" → "4" → "6"이었다. 네 줄의 `fee`는 모두 "1453788141839"로, 바깥 거래 영수증의 gasUsed × effectiveGasPrice(1453788140956) + l1Fee(883)와 같았다. R2 거래의 줄은 없었다. |
| R4 | (웹훅) `wallet.blockchainevent.detected` 4건 — R1 거래의 이동마다 1건, 모두 `deliveryAttempt` 1, `walletId` = 받는 지갑. 사건 `date`는 블록 뒤 약 3.1~3.3초(04:23:36.099Z~.275Z). Worker 수신은 "3"(블록 뒤 +3.2초) → "4"(+12.6초) → "7"(+12.6초) → "6"(+33.5초). `data.blockchainEvent` 칸은 R3 이력 줄과 같은 칸(`walletId`·`network`·`direction`·`timestamp`·`status`·`blockNumber`·`txHash`·`index`·`kind`·`from`·`to`·`value`·`fee`·`contract`·`metadata`·`symbol`·`decimals`·`orgId`). R2 거래의 웹훅은 오지 않았다. 그 밖 9건은 서명(`wallet.signature.*`)과 Fireblocks `TYPED_MESSAGE` 서명 거래의 알림이다. |
| R5 | (번들러 EOA) 두 번들러 EOA 주소는 Dfns 이력·웹훅(13건 전체) 어느 칸에도 나오지 않았다. 번들러가 낸 바깥 거래 수수료는 R3·R4의 `fee` 값으로만 나왔다. |

## 11-02 시험 A와 다른 점

| | 11-02(받는 쪽 Fireblocks vault 106) | 이번(받는 쪽 Dfns 지갑) |
|---|---|---|
| 들어온 기록 | USDC만 `TRANSFER`(`source.type` `UNKNOWN`, `sourceAddress` = 스마트 계정). TKRW는 없음(workspace 자산 아님) | USDC·TKRW 모두 이동마다 한 줄·웹훅 하나, `from` = 스마트 계정 |
| 두 계정 요청 | 따로 실행해 바깥 거래가 따로였음(`0xa317…`·`0xd284…`) | 동시에 제출해 바깥 거래 하나에 묶임 |
| 실패 묶음 | 체인에 올라감, success false, 둘 다 안 움직임 | 같음, Dfns에 기록 없음 |

## 정리하지 않은 것
- 1회 관찰이다. 두 userOp가 한 거래에 묶인 것은 이번 공개 번들러의 동작이며, 묶일지는 번들러가 정한다 — 보장 문서는 찾지 못했다(AA 결정 초안 7절).
- 한 바깥 거래에 성공 userOp와 실패 userOp가 섞인 경우는 보지 않았다(이번 실패 묶음은 따로 실렸다).
- Dfns 이력·웹훅에 userOpHash에 해당하는 칸은 없었다(칸 목록 R3·R4).
- 시험 뒤 남은 것: Dfns 시험 지갑이 받은 USDC 0.02·TKRW 1씩(두 토큰). 두 계정의 잔고는 USDC 0.03씩.
