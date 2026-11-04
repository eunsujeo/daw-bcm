# 기록 — 직접 시험: 보내는 일반 송금의 logIndex·블록 번호 칸 (Dfns·Fireblocks, 2026-11-04)

> 우리가 벤더 송금 API로 보내는 일반 송금(요청 1건 = 체인 거래 1건)의 벤더 기록·웹훅에 거래 안 이동 위치(logIndex)와 블록 번호가 채워지는지 보려고 사용자 지시(2026-11-04, 두 벤더 SaaS 실호출 허가, 테스트넷만, 우리 시험 지갑·vault만)로 impl 세션이 실행했다. 한 거래 안 여러 이동은 [batch-tx-events-direct-test-2026-11-04.md](batch-tx-events-direct-test-2026-11-04.md).
> 실행: 2026-11-04 00:09:56Z~00:16:06Z. Worker 저장본은 00:16Z 뒤 내려받음.
> 환경: Base Sepolia(chainId 84532). Fireblocks 테스트넷 workspace(API 환경 US), Dfns SaaS sandbox. 온프렘 release·메인넷은 보지 않았다.
> 보내는 쪽: Fireblocks 시험 vault 92, Dfns 시험 키의 Base Sepolia 지갑 `0x0d5b…e4e8`. 받는 쪽: 바깥 주소 = 시험 1 Safe `0xb170…5a50`(어느 벤더의 지갑도 아님, Dfns 주소 감시 등록됨), 우리 다른 지갑 = Fireblocks 시험 vault 106 `0x66Bf…d0e6`, Dfns 시험 지갑 `0x95a3…d136`.
> 자산: USDC(Circle 테스트넷), 건마다 0.0001(최소 단위 100).
> 웹훅 수신: 사용자 Cloudflare Worker(헤더·본문 원문 바이트 저장). 두 벤더 모두 기존 웹훅, 시험이 만들거나 지우지 않았다.
> 관찰은 이 workspace·sandbox·이 시점의 거래 10건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T0009*`~`20261104T0016*`(실행마다 폴더)·`runs/outidx-kv/webhook-dump.json`(Worker 저장본 62건)·`state.json`의 `OUTIDX`, 시험 코드 `outidx.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거: DFNS-TX-25(R5, 보조 R6·R7·R1)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). Fireblocks 관찰(R2~R4)은 등록 전이다.
> 추가 T7(2026-11-04 02:54Z, 사용자 승인 — 읽기 API만, 새 송금 없음): Fireblocks 거래 목록을 받는 vault·보낸 vault 기준으로 걸러, T1·T2의 vault 106 송금 4건과 [묶음 거래 시험](batch-tx-events-direct-test-2026-11-04.md) B2(vault 92 `aggregate3`, 안에 vault 106 이동 포함)가 나오는지 봤다. 원 기록 `~/Workspace/aa-test/runs/20261104T025443Z-destfilter`·`state.json`의 `DESTFILTER`, 시험 코드 `destfilter.py`. R8·R9는 근거 ID 등록 전.
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (Fireblocks) `POST /v1/transactions` 두 건 — vault 92 → `ONE_TIME_ADDRESS`(시험 1 Safe), vault 92 → `VAULT_ACCOUNT` 106. 끝날 때까지 `GET /v1/transactions/{id}` | 둘 다 `COMPLETED` |
| T2 | (Fireblocks) T1과 같은 두 건을 세 번 더(모두 네 번, 8건) | 모두 `COMPLETED` |
| T3 | (Dfns) Transfer API `POST /wallets/{walletId}/transfers`(`kind` `Erc20`) 두 건 — → 시험 1 Safe, → Dfns 시험 지갑. 끝날 때까지 `GET /wallets/{walletId}/transfers/{transferId}` | 둘 다 `Confirmed` |
| T4 | 영수증 읽기(공개 RPC `https://sepolia.base.org`) — 10건의 ERC-20 Transfer 로그 | R1 |
| T5 | 약 5분 뒤 조회 — Fireblocks `GET /v1/transactions?txHash=`·단건(T1 두 건), Dfns 송금 단건(T3 두 건), Dfns 지갑 이력(보낸 지갑·Dfns 시험 지갑) | R2~R6 |
| T6 | Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-04T00:09`) | R3·R7 |
| T7 | (Fireblocks, 읽기만) `GET /v1/transactions` 두 번 — 받는 vault 기준 `destType=VAULT_ACCOUNT&destId=106`, 보낸 vault 기준 `sourceType=VAULT_ACCOUNT&sourceId=92`. 둘 다 `after=1793660400000`(2026-11-02 23:00Z)·`before=1793754000000`(2026-11-04 01:00Z)·`limit=500`. 거르기 칸은 공식 OpenAPI(`swagger.fireblocks.com/openapi.yaml`, `getTransactions`)의 `sourceType`·`sourceId`·`destType`·`destId`·`after`·`before` | R8·R9 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (체인 기준값) 거래마다 Transfer 로그 1개. Fireblocks 8건은 모두 logIndex 0(블록 54145679·54145740·54146007·54146068·54146201·54146257·54146326·54146395). Dfns는 → 시험 1 Safe logIndex 6(블록 54145813), → Dfns 시험 지갑 logIndex 32(블록 54145858). |
| R2 | (Fireblocks 거래 조회) 8건 모두 `COMPLETED` 응답에 `blockchainIndex` "0"(문자열), `blockInfo.blockHeight` = 영수증 블록 번호. `index`는 vault 106으로 보낸 4건이 0, 바깥 주소로 보낸 4건은 칸 없음. `QUEUED`·`SUBMITTED` 응답에는 셋 다 없었고, `BROADCASTING` 응답은 `blockchainIndex` 없음·`blockInfo.blockHash` null, vault 106 건만 `index` 0이 있었다. 조회에서 잡힌 `CONFIRMING` 응답 3건(확인 수 0 — 바깥 주소 1건, vault 106 2건)도 `blockchainIndex`·`blockInfo.blockHeight`가 없고 `blockInfo.blockHash` null, vault 106 건만 `index` 0이었다. |
| R3 | (Fireblocks 웹훅) 거래마다 `transaction.created`(SUBMITTED)·`status.updated`(QUEUED·PENDING_SIGNATURE·BROADCASTING·CONFIRMING·COMPLETED) 6건. `blockchainIndex`·`blockInfo.blockHeight`는 `COMPLETED` 알림에만 있었다(CONFIRMING 알림에는 없음). `index`는 vault 106 건만 BROADCASTING부터 0. |
| R4 | (Fireblocks 받는 쪽) T1의 vault 92 → vault 106 송금을 약 00:16Z에 `txHash`로 조회한 목록에는 그 송금 거래 1건(`source` vault 92, `destination` vault 106)만 보였다. Worker 저장본(00:09Z~00:16Z)에도 vault 106 송금 4건마다 그 송금 거래의 알림만 있었다. |
| R5 | (Dfns 송금 조회 — 근거 DFNS-TX-25) `Confirmed` 응답의 칸은 `id`·`walletId`·`network`·`requester`·`requestBody`·`metadata`·`status`·`txHash`·`fee`·`dateRequested`·`dateBroadcasted`·`dateConfirmed`·`details`(서명한 거래 칸 — `to`·`data`·`nonce`·`gasLimit` 등)·`externalId`. `index`·`blockNumber`에 해당하는 칸이 없었다. 약 5분 뒤 다시 읽어도 같았다. |
| R6 | (Dfns 지갑 이력 — 근거 DFNS-TX-25 보조) 보낸 지갑에 `direction` `Out` 2줄 — `index` "6"·"32", `blockNumber` 54145813·54145858로 R1과 같았다. Dfns 시험 지갑에 `In` 1줄 — `index` "32", `blockNumber` 54145858. |
| R7 | (Dfns 웹훅 — 근거 DFNS-TX-25 보조) `wallet.transfer.requested`·`broadcasted`·`confirmed`는 본문이 `transferRequest`(R5와 같은 송금 객체)이고 `index`·`blockNumber`가 없었다. `wallet.blockchainevent.detected`는 보낸 지갑 `Out` 2건(`index` "6"·"32")과 Dfns 시험 지갑 `In` 1건(`index` "32")이 왔고 `blockNumber`가 R1과 같았다. 시험 1 Safe로 간 송금 5건(Fireblocks 4건, Dfns 1건)은 주소 감시 웹훅 `address_watch.blockchain_event.transfer.confirmed`로도 왔다(`index` = R1 logIndex, 블록 번호 같음). |
| R8 | (받는 vault 기준 목록, T7) 47건(`source`는 `UNKNOWN` 또는 vault 92). T1·T2의 vault 106 송금 4건은 모두 나왔다 — `operation` `TRANSFER`, `destination` `{"id":"106","type":"VAULT_ACCOUNT"}`, `destinationAddress` `0x66Bf…d0e6`, `blockchainIndex` "0", `index` 0, `amountInfo.amount` "0.0001", `networkRecords` 없음. 묶음 거래 B2의 두 거래(`approve`·`aggregate3`)는 나오지 않았다. |
| R9 | (보낸 vault 기준 목록, T7) 15건. 송금 4건은 R8과 같은 값으로 나왔다. B2 `aggregate3` 거래도 나왔다 — `operation` `CONTRACT_CALL`, `destination` `{"type":"ONE_TIME_ADDRESS"}`, `destinationAddress` Multicall3 `0xcA11…CA11`, `blockchainIndex`·`index` 키 없음, `amountInfo.amount` "0"(`assetId` `BASECHAIN_ETH_TEST5`), `networkRecords` 5개. B2 `approve` 거래는 `operation` `APPROVE`(요청은 `CONTRACT_CALL`로 보냄), `destinationAddress` Multicall3, `blockchainIndex` "0", `index` 키 없음, `amountInfo.amount` "0.00164"(USDC)로 나왔다. |

## 칸 정리

| 벤더 | 쪽 | 어디서 | logIndex 칸 | 블록 번호 칸 |
|---|---|---|---|---|
| Fireblocks | 보낸 쪽(바깥 주소로·vault로) | 거래 조회·웹훅 | `blockchainIndex` 있음 — `COMPLETED`부터(R2·R3), 이번 값은 모두 "0"(체인 logIndex도 0) | `blockInfo.blockHeight` 있음 — `COMPLETED`부터 |
| Fireblocks | 받는 쪽(vault 106, vault끼리) | 거래 조회·웹훅 | 조회·저장본에 보인 것은 보낸 쪽과 같은 거래 하나(R4) | 같음 |
| Dfns | 보낸 쪽 | 송금 조회·`wallet.transfer.*` 웹훅 | 없음(R5·R7) | 없음 |
| Dfns | 보낸 쪽 | 지갑 이력·`wallet.blockchainevent.detected` | `index` 있음(R6·R7) | `blockNumber` 있음 |
| Dfns | 받는 쪽(Dfns 지갑) | 지갑 이력·`wallet.blockchainevent.detected` | `index` 있음 | `blockNumber` 있음 |

## 정리하지 않은 것
- Fireblocks 보낸 송금 8건은 체인 logIndex가 모두 0이라, `blockchainIndex`가 0이 아닌 logIndex를 따라가는지는 이번에 보지 못했다. Ethereum Sepolia vault끼리 송금에서 "24"·"34"·"47"이 logIndex와 같았던 관찰은 FB-TX-11.
- Fireblocks 송금 총 8건 중 `CONFIRMING` 거래 조회 응답은 3건(바깥 주소 4건 중 1건, vault 106 4건 중 2건)에서만 잡혔다. 이 3건과 웹훅 `CONFIRMING` 알림에는 블록 칸이 없었다(R2·R3).
- Fireblocks에서 받는 쪽만 우리 vault인 송금(바깥에서 들어온 것)은 [batch-tx-events-direct-test-2026-11-04.md](batch-tx-events-direct-test-2026-11-04.md) R5.
- 시험 뒤 남은 것: 시험 1 Safe가 받은 USDC 0.0005, vault 106·Dfns 시험 지갑이 받은 시험 금액.
