# 기록 — 직접 시험: Solana 토큰 계정(ATA)과 토큰별 주소(Fireblocks·Dfns, 2026-12-09)

> 사용자 지시(2026-12-09 "시험 해보자", "USDT SOL, USDC SOL 주소가 같은지도 봐줘")로 돌렸다.
> 실행: 저장소 밖 스크립트(`ata/discover.py`·`ata/bal.py`·`ata/addr372.py`·`ata/prep373.py`·`ata/f1.py`·`ata/f2.py`·`ata/f3d1.py`·`ata/d2.py`·`ata/sim376.py`·`ata/sol.py`, 벤더 REST와 Solana devnet 공개 RPC를 직접 부름). 실행자는 구현 세션이다. 2026-12-09T07:30Z~07:46Z, 시뮬레이션 07:58Z.
> 환경: Fireblocks **테스트넷 workspace**(Solana devnet) · Dfns **SaaS sandbox**(SolanaDevnet) · 체인 읽기는 `https://api.devnet.solana.com`.
> 관찰은 이 workspace·org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261209T07*-ata-*`(실행마다 폴더).
> "+n초"는 조회로 그 값을 처음 본 시각이다. R6(+1.4·+8.7·+12.7초)·R7의 받는 쪽 조회(+12.6·+13.2초)·R10(+15.7초)은 송금 POST를 보내기 직전부터, R7~R9·R11의 송금 상태는 송금 생성 POST 응답을 받은 뒤부터 잰 값이다.
> T13·R12의 시뮬레이션은 우리가 직접 만든 거래(서명 없음, 보내지 않음)이고 Dfns가 만든 거래가 아니다. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 테스트넷 주소는 확인용으로 옮겼다.
> 근거: FB-VAULT-25(R3, 보조 R5·R6)·FB-TX-49(R7, 보조 R9·R8)·FB-VAULT-24(R7, 보조 R8)·DFNS-HIST-09(R10)·DFNS-TX-26(R11)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 쓴 자산

| 자산 | Fireblocks 자산 id | mint | 토큰 프로그램 | decimals |
|---|---|---|---|---|
| USDC(Solana devnet) | `SOL_USDC_JKVK` | `4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU` | `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`(SPL Token) | 6 |
| 시험 토큰(Solana Test Token) | `SOL_TTOKEN_CHGU` | `FYEEA9iZJpad1ZCkigi9BvkCNcW4QNun23hEPrAfELDA` | `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`(SPL Token) | 9 |

- USDT는 쓰지 않았다. Fireblocks 지원 자산 목록에서 Solana devnet(`nativeAsset` `SOL_TEST`)에 딸린 자산은 `SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU` 셋뿐이고, USDT Solana는 메인넷 `SOL_USDT_EWAY`(`nativeAsset` `SOL`)만 있었다. 그래서 두 번째 토큰은 `SOL_TTOKEN_CHGU`로 했다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | Fireblocks `GET /v1/supported_assets`, `GET /v1/assets/{id}`(두 토큰), `GET /v1/vault/accounts_paged?assetId=…&minAmountThreshold=0.000000001`(`SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU`, 전체 페이지) | R1 |
| T2 | Dfns `GET /wallets`(전체 페이지) → SolanaDevnet 지갑마다 `GET /wallets/{id}/assets` | R1 |
| T3 | devnet RPC `getSignaturesForAddress`(USDC mint, 5건) → `getTransaction`의 `postTokenBalances`에서 (토큰 계정, owner, mint)를 꺼내 ATA 계산값과 견줌 | R2 |
| T4 | Fireblocks `POST /v1/vault/accounts` {name `bcm-ct-ata-0256d8`} → 같은 vault에 `POST /v1/vault/accounts/{id}/{assetId}`(`SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU` 차례로) → 각 `GET …/addresses_paginated`, `GET /v1/vault/accounts/{id}` | R3 |
| T5 | Dfns `GET /wallets/{id}`·`GET /wallets/{id}/assets`(기존 SolanaDevnet 지갑 하나, 잔고 0) | R4 |
| T6 | T4·T5 지갑 주소마다 두 mint의 ATA 계산 → devnet RPC `getAccountInfo`(mint 두 개와 ATA 네 개) | R5 |
| T7 | (송금 시험 준비, 사용자 2026-12-09) Fireblocks vault 23에 `SOL_USDC_JKVK` wallet 만들기 → `POST /v1/transactions` {assetId `SOL_TEST`, amount `0.05`, source vault 23, destination `ONE_TIME_ADDRESS` = T5의 Dfns 지갑 주소} → 상태 조회, devnet RPC `getTransaction`·`getBalance`, Dfns `GET /wallets/{id}/assets` | R6 |
| T8 | (F1, 사용자 2026-12-09 "USDC 받았어. 시험 진행해줘" — vault 23에 사용자가 Circle faucet으로 devnet USDC 20) 새 vault A `bcm-ct-ata-a-0651b7`에 `SOL_TEST` wallet만 만들기 → `GET /v1/vault/accounts/{A}/SOL_USDC_JKVK` → vault 23에서 `SOL_USDC_JKVK` 0.01을 `ONE_TIME_ADDRESS` = A의 SOL 주소로 → 상태 조회, `GET /v1/transactions?destType=VAULT_ACCOUNT&destId={A}`, A의 `SOL_USDC_JKVK` 조회, devnet RPC | R7 |
| T9 | (F2) vault 23 → A `SOL_TEST` 0.01(수수료용, `VAULT_ACCOUNT`) → A의 `SOL_USDC_JKVK` 0.005를 vault 23(`VAULT_ACCOUNT`)으로 | R8 |
| T10 | (F3) vault 23 `SOL_USDC_JKVK` 0.01을 `ONE_TIME_ADDRESS` = T5 Dfns 지갑 주소(USDC ATA 없음)로 → devnet RPC | R9 |
| T11 | (D1) T10을 받은 Dfns 지갑: `GET /wallets/{id}/history`·`GET /wallets/{id}/assets`, `GET /webhooks` → 웹훅마다 `GET /webhooks/{id}/events?limit=20` | R10 |
| T12 | (D2) T5 Dfns 지갑에서 USDC ATA 없는 다른 Dfns SolanaDevnet 지갑 주소 `BfBp6ZemBCa1hrpKmSwxHfHH4uYzqAMmfXX8tDGmTGYG`(SOL 0)로 `POST /wallets/{id}/transfers` {kind `Spl`, amount `1000`, mint USDC} — 먼저 `createDestinationAccount` 없이, 이어 `createDestinationAccount` true → 상태 조회, devnet RPC 잔고 | R11 |
| T13 | (사용자 2026-12-09 "직접 시뮬레이션해서 확인해줘") devnet RPC `simulateTransaction`(서명 없이 `sigVerify` false, `replaceRecentBlockhash` true) — 보내는 쪽 T5 Dfns 지갑(USDC ATA `FVYYa…YFLm`, 잔고 9000), 받는 쪽 새 ed25519 키 주소 `E1Zn8fKF1kCNAWE4bjAas2oaamTeS9yJVhNTFsTG2ro7`(계정 없음, 그 USDC ATA `JMw349BRNPdqAxKkr46kVxTfmREVk8kL9e97NNeCYKK` 없음 — `getAccountInfo` null). S1: SPL Token `transferChecked`(1000, decimals 6, 대상 = 받는 쪽 ATA)만. S2: 그 앞에 ATA 프로그램 `createIdempotent`(payer = 보내는 쪽). S3: `transferChecked` 대상을 받는 쪽 지갑 주소 자체로 | R12 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (잔고) Fireblocks에서 `SOL_TEST`가 0이 아닌 vault는 11개(0.9998~14.995 SOL)였고, `SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU`는 모든 vault에서 0이었다. Dfns SolanaDevnet 지갑 103개는 모두 `assets`가 `Native` `testSOL` 하나·잔고 0이었다. SPL 토큰 잔고가 두 벤더 어디에도 없어 이때는 송금 시험을 멈췄다(사용자가 devnet USDC를 받은 뒤 R7~R11). |
| R2 | (ATA 계산 확인) USDC mint의 최근 거래 5건에 나온 토큰 계정 10개 모두 PDA([owner, 토큰 프로그램, mint], `ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL`)로 계산한 값과 같았다. 이 확인은 원 기록 폴더 없이 돌렸다. 같은 계산으로 낸 다른 주소 셋의 USDC ATA는 R7·R9·R11에서 체인이 만든 주소와 같았다(`SOL_TTOKEN_CHGU` ATA는 체인과 대조하지 않았다). |
| R3 | (Fireblocks 주소) 새 vault 하나에 만든 `SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU` wallet 생성 응답과 `addresses_paginated`가 모두 같은 주소 `7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG`를 보였다(`legacyAddress`·`tag` 빈 값). 세 wallet 생성은 SOL 잔고 0인 vault에서 모두 성공했고, 만든 뒤 vault 자산은 세 개 모두 0이었다. |
| R4 | (Dfns 주소) SolanaDevnet 지갑 하나는 주소 하나(`6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg`)이고 `assets`에는 토큰이 없었다(이때는 받은 기록이 없었다 — USDC를 지갑 주소로 받은 기록은 R10). |
| R5 | (체인) 두 mint 모두 owner가 SPL Token 프로그램인 `mint` 계정이었다. 계산한 ATA 네 개(아래 표)는 서로 다르고 지갑 주소와도 달랐고, `getAccountInfo`가 모두 `null`(계정 없음)이었다. Fireblocks는 토큰 wallet을 만든 직후에도 ATA가 체인에 없었다. |
| R6 | (준비) vault 23의 `SOL_USDC_JKVK` wallet 생성 응답 주소는 같은 vault `SOL_TEST` 주소와 같은 `5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg`였다(R3과 같음). SOL 0.05 송금은 `SUBMITTED`(+1.4초) → `BROADCASTING`(+8.7초, subStatus `QUEUED_FOR_BROADCAST`) → `COMPLETED`(+12.7초, subStatus `CONFIRMED`), 거래 hash `4aM21mtCzPgKs53tSXupsXq9nXXQ5HvFetovKvA5Rs5FH4kaL9kvMPwr23JDrAajuEXaSahYkwfi5T5gQb3CGTvK`, `networkFee` 0.000010006 SOL(체인 `meta.fee` 10006 lamports·slot 531111337·`err` null). Dfns 지갑은 송금 전 0, 뒤 `assets` `testSOL` 50000000(decimals 9 — 0.05 SOL)·체인 잔고 50000000 lamports. vault 23 `SOL_TEST`는 6.999979983 → 6.949969977. |
| R7 | (F1 — 토큰 wallet 없는 vault로 입금) 보내기 전 A의 `SOL_USDC_JKVK` 조회는 404 {"message": "Not found", "code": 1006}, A의 USDC ATA `GKj4jxk2Tb2mMczEFbQ9C4WVi9WrpisocVr9ebs2xKnx`는 체인에 없었다. 송금은 `SUBMITTED` → `PENDING_SIGNATURE`(+3.2초) → `COMPLETED`/`CONFIRMED`(+5.9초), hash `5BwELVErRwQ3G2Rv6MfYsAQjnEWbx3xFmHdeXzQ16r97TWoasZwarQLVnbJgjVPaAQjR9daH7ErxcfsBQayZ5gF3`(slot 531112184). 체인의 최상위 명령은 `advanceNonce`(durable nonce) → ATA 프로그램 `createIdempotent`(source·fee payer = vault 23 주소, wallet = A의 SOL 주소) → `transferChecked` 10000 → compute budget 둘. ATA는 vault 23이 만들었고 rent 754475 lamports(devnet `getMinimumBalanceForRentExemption(165)`와 같음)를 냈다. 체인 수수료 10122 lamports, Fireblocks `networkFee` 0.000764597 = 수수료 + rent, 거래 응답(보낸 거래·A 쪽 거래 모두) `paidRent` "0.000754475". A 쪽에는 별도 거래 하나(id가 보낸 거래와 다름, `source.type` `UNKNOWN`·name "External", `destination` A)가 첫 조회(+12.6초) 때 이미 `COMPLETED`였고, A에 `SOL_USDC_JKVK` wallet이 생겨(+13.2초 첫 확인) 잔고 0.01, 주소(`addresses_paginated`, type `Permanent`)는 A의 SOL 주소 `HbFQjLFsFHpaeZFnsRHqSiSPvCCD8wP32T42SbC14zat`와 같았다. |
| R8 | (F2 — 자동 생긴 토큰 wallet에서 보내기) A로 SOL 0.01(`COMPLETED` +8.5초, hash `2r2XWYUUYrn7EVQDzSZ2KNm36WStLbje6b5gUY37koMtPnkr8ELaAd6AExh7gztdLpbVFMq2PkZk6PjYFVLqqJUY` — A 쪽 거래는 이 거래 하나, `source.type` `VAULT_ACCOUNT`) 뒤 A의 `SOL_USDC_JKVK` 0.005 → vault 23 송금이 `SUBMITTED` → `PENDING_SIGNATURE` → `BROADCASTING` → `COMPLETED`/`CONFIRMED`(+8.7초), hash `4pnsgfweBdR4EABd9PLcwYVyBcJVEo4WzwP4FWsxim3N2QUWdBzTN3M9T1V9K7QiTAANnVVQEb3GcuCXZXmQbzKm`. fee payer는 A 주소(10023 lamports), vault 23의 ATA는 이미 있어 create 명령 없이 `advanceNonce` → `transferChecked` 5000 → compute budget 둘. 거래 응답에 `paidRent` 칸 없음. A 잔고 SOL 0.009989977·USDC 0.005. |
| R9 | (F3 — ATA 없는 외부 주소로 보내기) `COMPLETED`/`CONFIRMED`(+6.1초), hash `GA4CR9W468RDdLuWANTYro8gfmbRfNwrbbEKHm4ga8N3Uw2SYJR9LQ75HgTxfWM2zGJ1om4NheG4bp3hRpLbeTA`(slot 531112420). F1과 같이 `advanceNonce` → `createIdempotent`(fee payer·rent = vault 23) → `transferChecked` 10000 → compute budget 둘. 새 ATA `FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm`에 rent 754475 lamports, 체인 수수료 10122, `networkFee` 0.000764597(`feeInfo.networkFee` 같음), `paidRent` "0.000754475". |
| R10 | (D1 — Dfns 받는 쪽) 지갑 history(+15.7초 조회)에서 이 거래의 줄은 하나: `kind` `SplTransfer`, `direction` `In`, `status` `Confirmed`, `from` vault 23 주소, `to` 지갑 주소(ATA 아님), `mint` USDC, `value` "10000", `fee` "10122", `index` "3", `blockNumber` 531112420, `metadata.asset` {symbol `USDC`, decimals 6}. 웹훅 둘(이벤트 `*`) 가운데 하나에 `wallet.blockchainevent.detected`(같은 본문, `date` 07:45:16.939Z, `deliveryFailed` false)가 있었다. 다른 하나의 events 응답(`limit=20`, 요청 07:45:24.116Z 1회 — 이벤트 `date` 약 7.2초 뒤)은 4건뿐이었고 모두 앞선 SOL 입금 이벤트의 전달 시도(`status` `ECONNABORTED`, `deliveryFailed` true)였으며 이 거래는 없었다. `assets`에 `{kind Spl, mint USDC, symbol USDC, decimals 6, verified false, balance "10000"}`가 새로 나왔다(같은 지갑의 `testSOL`도 verified false). ATA는 보낸 쪽(vault 23)이 만들었다(R9). |
| R11 | (D2 — Dfns에서 ATA 없는 주소로) `createDestinationAccount` 없이: `POST` 200에 바로 `status` `Failed`, `reason` "Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more"(응답에 `cause` 칸 없음), `txHash` 없음. 보낸 지갑 SOL 50000000·USDC 10000 그대로(수수료 안 나감), 받는 ATA 없음 그대로. `createDestinationAccount` true: `Broadcasted` → `Confirmed`(벤더 시각 `dateRequested` 07:45:47.951Z·`dateBroadcasted` 07:45:48.912Z·`dateConfirmed` 07:45:49.000Z, 조회로는 +3.9초에 확인), hash `4bAagx81mEixPyfGmKd9j9BwYnjYCUM88x4dZst7VfgaPFQwBNzfvPpsVHUjnZ95A2bxtCeVTKpgszddjzqc3kAk`(slot 531112570). 명령은 compute budget 둘 → `createIdempotent`(source·fee payer = 보낸 Dfns 지갑) → `transferChecked` 1000(durable nonce 없음). 새 ATA `5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg`에 rent 754475를 보낸 지갑이 냈다. Dfns `fee` 6532(체인 `meta.fee`와 같음 — rent 미포함), 보낸 지갑 SOL 차감 761007 = 6532 + 754475. 받은 지갑 `assets`에 USDC 1000이 나왔다. |
| R12 | (시뮬레이션) S1: `err` {"InstructionError": [0, "InvalidAccountData"]}, `unitsConsumed` 218, 로그 "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [1]" → "Program log: Error: InvalidAccountData" → "… consumed 218 of 200000 compute units" → "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA failed: invalid account data for instruction". S2: `err` null, `unitsConsumed` 13623, 로그 "Program log: CreateIdempotent" → (Token `GetAccountDataSize`·System·"Program log: Initialize the associated token account"·Token 둘, 모두 success) → "Program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL success" → Token `transferChecked` "consumed 105 of 386482 compute units"·"success". S3: S1과 같은 `err`·`unitsConsumed` 218·같은 로그 네 줄. |

주소 비교:

| 자산 | 벤더가 보여 준 주소 | ATA 주소(계산, 체인에 아직 없음) | 같은가 |
|---|---|---|---|
| Fireblocks `SOL_TEST` | `7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG` | (SOL은 ATA 없음 — 지갑 주소 그대로) | — |
| Fireblocks `SOL_USDC_JKVK` | `7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG` | `Hm5nirMbR8dyGWVHwbcvfETLXjgfEwBhcKTSTZh8crEh` | 벤더 주소는 SOL과 같음, ATA는 다름 |
| Fireblocks `SOL_TTOKEN_CHGU` | `7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG` | `Bq3vZoRM63Nsd4aH1KGABeVMXkPXH7UNytAzh19waGzp` | 벤더 주소는 SOL과 같음, ATA는 USDC ATA와도 다름 |
| Dfns SolanaDevnet 지갑 — SOL | `6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg` | (SOL은 ATA 없음) | — |
| Dfns 같은 지갑 — USDC | 지갑 주소 하나(토큰별 주소 칸 없음) | `FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm` | ATA는 지갑 주소와 다름 |
| Dfns 같은 지갑 — 시험 토큰 | 지갑 주소 하나 | `GgbBJCgMJm3RT12wX7FXkkkmWtM3iFUGuVCFqWEsgoeK` | ATA는 USDC ATA와도 다름 |

- 탐색기 확인: devnet RPC `getAccountInfo` 응답으로 봤다(Explorer `https://explorer.solana.com/address/<주소>?cluster=devnet`와 같은 자료).

## 하지 못한 시험

- 'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 번째 토큰(`SOL_TTOKEN_CHGU`) 잔고가 없어 빼고, USDC만으로 'ATA 없음'을 봤다(R7·R9·R11). 처음(07:30Z) 송금 시험은 SPL 잔고가 없어 멈췄고, 사용자가 devnet USDC를 받은 뒤 R7~R11을 했다.
- rent 754475 lamports는 devnet `getMinimumBalanceForRentExemption(165)` 응답 값이다. 메인넷 값은 조회하지 않았다.

## 만든 벤더 자원

- Fireblocks 테스트넷: vault `bcm-ct-ata-0256d8` 1개(`SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU` wallet, 잔고 0). vault `bcm-ct-ata-a-0651b7` 1개(`SOL_TEST` 0.009989977·자동 생긴 `SOL_USDC_JKVK` 0.005). 기존 vault 23에 `SOL_USDC_JKVK` wallet(R6) — 끝 잔고 SOL 6.938430777·USDC 19.985.
- Dfns sandbox: 새로 만든 것 없음. 기존 SolanaDevnet 지갑 하나(T5) — 끝 잔고 SOL 0.049238993·USDC 0.009, 다른 기존 지갑 하나(`BfBp6…`) — USDC 0.001·SOL 0.
- 체인에 생긴 ATA 셋: A(`GKj4j…`)·T5 지갑(`FVYYa…`)·`BfBp6…` 지갑(`5RiRc…`).
