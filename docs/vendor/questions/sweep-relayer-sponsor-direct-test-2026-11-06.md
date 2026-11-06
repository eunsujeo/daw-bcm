# 기록 — 직접 시험: relayer(운영 주소)만 벤더 대납으로 3009 집금 제출 (Dfns·Fireblocks, 2026-11-06)

> 입금 주소는 일반 EOA로 두고, 집금을 제출하는 relayer(운영 주소)만 벤더 대납 상품으로 가스를 내게 할 수 있는지 보려고 사용자 지시(2026-11-06, 집금·대납 방법 직접 시험 S8, 두 벤더 sandbox 실호출 허가, 테스트넷만)로 impl 세션이 실행했다. 조사 결과는 [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md) 1절 보조 사실·4절, 3009 시험은 [sweep-3009-direct-test-2026-11-06.md](sweep-3009-direct-test-2026-11-06.md).
> 실행: 2026-11-06 00:37:50Z~00:42:17Z(마지막은 Worker 수신). 환경: Ethereum Sepolia, Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘 release·메인넷은 보지 않았다.
> 입금 서명: 두 벤더 모두 3009 기록의 Dfns 입금 지갑 dep1 `0x20fa…4d46`·dep2 `0x4186…5655`가 `Eip712`로 서명했다 — Fireblocks 입금 vault 서명은 공용 정책에 막힌다(3009 기록 R5).
> relayer:
> - Dfns — 이 시험에서 새로 만든 지갑 `0xe019…c0c3`(ETH 0, 코드 없음). 대납자는 기존 시험 Fee Sponsor `fs-01k27-j6p4s-evurd3ktd2a6buk1`(앞선 시험들이 쓴 것, 바꾸지 않음).
> - Fireblocks — 우리 시험 vault 10211 `0xe1C9…5111`(ETH 0, 11-05 Universal Gasless 시험에서 이미 7702 위임됨 — [fireblocks-gasless-7702-direct-test-2026-11-05.md](fireblocks-gasless-7702-direct-test-2026-11-05.md)). 대납 relay vault는 그 시험과 같은 MOB_TEST(23).
> 옴니버스: Dfns 받는 시험 지갑 `0x3156…0bc7`, Fireblocks vault 106 `0x66Bf…d0e6`.
> 관찰은 이 workspace·sandbox·이 시점의 거래 두 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T003*-sweep-s8-*`·`*-sweep-s8-seen`·`runs/sweep-kv5`(Worker 저장본)·`state.json`의 `SWEEP_S8`, 시험 코드 `sweep/s8.py`·`sweep/s8seen.py`. 저장소 밖이라 커밋하지 않는다.
> 근거: DFNS-FEE-03(R1, 보조 R2)·FB-TX-46(R3)으로 등록, R4·R5는 FB-TX-45의 보조(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). R6은 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (Dfns) relayer 지갑 생성 | `0xe019…c0c3`, 코드 `0x`, nonce 0 |
| T2 | (Dfns) dep1 3009 서명(옴니버스로 0.003), dep2 3009 서명(0.004) → relayer 지갑 `POST /wallets/{walletId}/transactions` `kind` `UserOperations` + `feeSponsorId`, `userOperations` = USDC `transferWithAuthorization` 두 호출 | `Confirmed`, `0x1027…43d2`, 블록 12073069, status 0x1 |
| T3 | (Fireblocks) dep1 3009(vault 106으로 0.002), dep2(0.0025) → vault 10211 `CONTRACT_CALL`(Multicall3 `aggregate3`, `allowFailure` true 둘), `useGasless` true | `COMPLETED`, `0x5a21…0550`, 블록 12073077, status 0x1 |
| T4 | 앞뒤 체인 읽기(ETH·USDC·코드·nonce), 영수증·거래 읽기, 조회 — Dfns 거래·지갑 이력, Fireblocks 단건·`txHash`·출발지·목적지 목록. Worker 저장본(`--since 2026-11-06T00:37`) | R1~R6 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (Dfns 체인) 거래 `type` 0x4, from = 대납자 지갑 `0x7995…be88`, to = relayer, `authorizationList` 하나(relayer 위임, 대상 `0xa34e…c3`, nonce 0). 뒤에 relayer 코드 `0xef0100a34e…c3`, relayer nonce 0 → 1, relayer ETH 0 그대로. 로그: 44 `AuthorizationUsed`(dep1) → 45 `Transfer` dep1 3000 → 46 `AuthorizationUsed`(dep2) → 47 `Transfer` dep2 4000. dep1·dep2 코드는 앞뒤 `0x`, nonce 0 그대로. gasUsed 688924, Dfns 거래 `fee` "688924000000000". |
| R2 | (Dfns 기록) relayer 지갑의 Dfns 거래 하나(`requestBody`에 `kind` `UserOperations`·`feeSponsorId`). 대납자 키의 서명이 따로 생겼다(`externalId` "<거래 id>/sponsor-fee"). 이력: dep1 `Out` 45, dep2 `Out` 47, 옴니버스 `In` 45·47(`from` = 입금 지갑). relayer 지갑 이력에는 이 거래 줄이 없었다. 웹훅: relayer `wallet.transaction.requested`·`broadcasted`·`confirmed`, 대납자 키 `wallet.signature.requested`·`signed`, 이동마다 `detected`(`Out` 2·`In` 2), 모두 `deliveryAttempt` 1. 위에 든 사건의 수신은 사건 시각 뒤 약 20초~2분 10초, 차례 섞임(`confirmed`가 `broadcasted`보다 먼저 옴). |
| R3 | (Fireblocks 체인) 거래 `type` 0x2, from = relay vault 23 주소 `0x6285…7636`, to = vault 10211(위임된 주소). 로그: 110 `AuthorizationUsed`(dep1) → 111 `Transfer` dep1 → vault 106 2000 → 112 `AuthorizationUsed`(dep2) → 113 `Transfer` dep2 2500. vault 10211은 앞뒤 ETH 0·nonce 1·코드 그대로(이미 위임됨). dep1·dep2 코드 `0x`·nonce 0 그대로. |
| R4 | (Fireblocks 기록) 같은 txHash로 거래 둘 — ① 우리가 낸 vault 10211 `CONTRACT_CALL`(목적지 Multicall3, `networkRecords` 하나 = vault 10211 → Multicall3 ETH 0) ② Fireblocks가 만든 relay vault 23 `CONTRACT_CALL`(목적지 vault 10211, `externalTxId` = ①의 거래 id). USDC 이동은 ②의 `networkRecords`에만 있었다 — `UNKNOWN`("External") → vault 106 0.0025·0.002, 그리고 vault 23 → vault 10211 ETH 0. 항목 칸은 `source`·`destination`·`destinationAddress`·`assetId`·`netAmount`·`amountUSD`·`networkFee`·`txHash`·`isDropped`·`type`뿐이었다 — 이동별 보낸 주소·logIndex 칸 없음(`txHash` 목록 조회 응답). vault 106 쪽 들어온 거래는 없었다(00:41Z 목적지 목록). 대납 표시는 조회마다 달랐다 — `txHash` 목록 조회의 ①에는 `gaslessInfo`(`isMetaTx` true·`relayVaultAccountId` "23" 등)와 `feeInfo.paidByRelay` true·`relayId` "23"·`relayType` "LOCAL"이 있었고, ① 단건 조회에는 `gaslessInfo` 칸이 없고 `feeInfo`는 `networkFee`만 있었다. `useGasless` 칸은 두 응답 모두 없었다. |
| R5 | (Fireblocks 웹훅) ①·② 각각 `transaction.created`·`status.updated`(SUBMITTED → … → COMPLETED). ②의 COMPLETED 본문에 `networkRecords` 3개, ①의 COMPLETED 본문에 1개. vault 106 쪽 알림 없음. |
| R6 | (같은 묶음의 Dfns 쪽 — T3) dep1 `Out` 111·dep2 `Out` 113 이력 줄과 dep1 `detected` `Out` 111(Worker 00:42:17Z까지 받은 것)이 왔다. |

## 정리

| 질문 | Dfns | Fireblocks |
|---|---|---|
| relayer만 대납으로 집금 제출이 되나 | 됨 — `UserOperations` + `feeSponsorId`, 대납자 지갑이 type 4로 제출(R1) | 됨 — `useGasless` `CONTRACT_CALL`, relay vault가 제출(R3) |
| 위임되는 주소 | relayer만(첫 대납 거래에서 위임). 입금 지갑 코드 `0x` 유지(R1) | relayer vault만(이번엔 이미 위임됨). 입금 지갑 코드 `0x` 유지(R3) |
| relayer에 ETH가 필요한가 | 아니오 — ETH 0으로 성공(R1) | 아니오 — ETH 0으로 성공(R3) |
| 옴니버스 입금 기록 | 이동마다 `In`(R2) | relay vault 거래의 `networkRecords`에 `UNKNOWN` 출발로만, 옴니버스 들어온 거래 없음(R4) |

## 정리하지 않은 것
- 각 1회 관찰이다. 묶음 안 한 건 실패는 이번에 넣지 않았다(Dfns `UserOperations`에서 한 호출이 실패하면 묶음 전체가 되돌려지는지는 [aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md)의 7702 실패 시험 참고 — 이번엔 시험 안 함).
- Dfns `UserOperations`는 Multicall3를 거치지 않고 relayer 계정이 두 호출을 직접 실행했다. Fireblocks는 우리가 Multicall3 `aggregate3`를 호출 데이터로 줬다.
- Fireblocks vault 10211의 첫 위임 거래는 이번에 보지 않았다(11-05에 이미 위임됨). 새 vault의 첫 대납 `CONTRACT_CALL`이 같은 모양인지는 모른다.
- 대납 비용(대납자·relay vault가 낸 ETH)의 회계 기록은 보지 않았다.
- Dfns relayer 지갑 이력에 바깥 거래 줄이 없는 것은 그 지갑의 토큰·ETH 이동이 없어서로 보이나 확인하지 않았다(추론).
