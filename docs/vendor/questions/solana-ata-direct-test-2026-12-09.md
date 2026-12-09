# 기록 — 직접 시험: Solana 토큰 계정(ATA)과 토큰별 주소(Fireblocks·Dfns, 2026-12-09)

> 사용자 지시(2026-12-09 "시험 해보자", "USDT SOL, USDC SOL 주소가 같은지도 봐줘")로 돌렸다.
> 실행: 저장소 밖 스크립트(`ata/discover.py`·`ata/bal.py`·`ata/addr372.py`·`ata/sol.py`, 벤더 REST와 Solana devnet 공개 RPC를 직접 부름). 실행자는 구현 세션이다. 2026-12-09T07:30Z~07:35Z.
> 환경: Fireblocks **테스트넷 workspace**(Solana devnet) · Dfns **SaaS sandbox**(SolanaDevnet) · 체인 읽기는 `https://api.devnet.solana.com`.
> 관찰은 이 workspace·org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261209T0730*-ata-*`·`20261209T073410Z-ata-372`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 테스트넷 주소는 확인용으로 옮겼다.
> 근거 ID 없음(등록 전 — 제안만).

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

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (잔고) Fireblocks에서 `SOL_TEST`가 0이 아닌 vault는 11개(0.9998~14.995 SOL)였고, `SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU`는 모든 vault에서 0이었다. Dfns SolanaDevnet 지갑 103개는 모두 `assets`가 `Native` `testSOL` 하나·잔고 0이었다. SPL 토큰 잔고가 두 벤더 어디에도 없어 송금 시험(아래 '하지 못한 시험')은 하지 않았다. |
| R2 | (ATA 계산 확인) USDC mint의 최근 거래 5건에 나온 토큰 계정 10개 모두 PDA([owner, 토큰 프로그램, mint], `ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL`)로 계산한 값과 같았다. |
| R3 | (Fireblocks 주소) 새 vault 하나에 만든 `SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU` wallet 생성 응답과 `addresses_paginated`가 모두 같은 주소 `7dWNZXKKLvGbqKaZ4FTcE96by6u6dtnDH8Q2ToSDXBmG`를 보였다(`legacyAddress`·`tag` 빈 값). 세 wallet 생성은 SOL 잔고 0인 vault에서 모두 성공했고, 만든 뒤 vault 자산은 세 개 모두 0이었다. |
| R4 | (Dfns 주소) SolanaDevnet 지갑 하나는 주소 하나(`6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg`)이고 `assets`에는 토큰이 없었다(받은 기록이 없어 '두 토큰을 같은 지갑 주소로 받는지'는 보지 못함). |
| R5 | (체인) 두 mint 모두 owner가 SPL Token 프로그램인 `mint` 계정이었다. 계산한 ATA 네 개(아래 표)는 서로 다르고 지갑 주소와도 달랐고, `getAccountInfo`가 모두 `null`(계정 없음)이었다. Fireblocks는 토큰 wallet을 만든 직후에도 ATA가 체인에 없었다. |
| R6 | (준비) vault 23의 `SOL_USDC_JKVK` wallet 생성 응답 주소는 같은 vault `SOL_TEST` 주소와 같은 `5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg`였다(R3과 같음). SOL 0.05 송금은 `SUBMITTED`(+1.4초) → `BROADCASTING`(+8.7초, subStatus `QUEUED_FOR_BROADCAST`) → `COMPLETED`(+12.7초, subStatus `CONFIRMED`), 거래 hash `4aM21mtCzPgKs53tSXupsXq9nXXQ5HvFetovKvA5Rs5FH4kaL9kvMPwr23JDrAajuEXaSahYkwfi5T5gQb3CGTvK`, `networkFee` 0.000010006 SOL(체인 `meta.fee` 10006 lamports·slot 531111337·`err` null). Dfns 지갑은 송금 전 0, 뒤 `assets` `testSOL` 50000000(decimals 9 — 0.05 SOL)·체인 잔고 50000000 lamports. vault 23 `SOL_TEST`는 6.999979983 → 6.949969977. |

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
- (추정) 두 벤더 모두 보내는 쪽이 받는 지갑 주소(owner)로 보내면 토큰 계정은 owner + mint로 정해지므로, 같은 주소를 USDC·다른 SPL 토큰 입금 주소로 쓸 수 있다. 받은 기록으로는 확인하지 못했다.

## 하지 못한 시험(SPL 토큰 잔고 없음)

- Fireblocks F1·F2·F3: 다른 vault에서 토큰 보내기, 자동으로 생긴 토큰 wallet에서 보내기, ATA 없는 주소로 보내기 — 보낼 토큰이 없어 못 했다.
- Dfns D1·D2: 토큰 받기, ATA 없는 주소로 보내기(`createDestinationAccount` 없음·`true`) — 토큰과 SOL(수수료·rent)이 없어 못 했다.
- 'USDC ATA는 있고 다른 SPL 토큰 ATA는 없는' 재현: 두 토큰 모두 잔고가 없어 못 했다.
- 이어 하려면: devnet USDC(`SOL_USDC_JKVK` mint) 약 1개를 Fireblocks vault 23 주소로(Circle 테스트넷 faucet). Dfns 지갑 SOL 0.05는 준비했다(R6).

## 만든 벤더 자원

- Fireblocks 테스트넷: vault `bcm-ct-ata-0256d8` 1개(`SOL_TEST`·`SOL_USDC_JKVK`·`SOL_TTOKEN_CHGU` wallet, 잔고 0). 기존 vault 23에 `SOL_USDC_JKVK` wallet(R6).
- Dfns sandbox: 새로 만든 것 없음. 기존 SolanaDevnet 지갑 하나(T5)에 SOL 0.05를 받음(R6).
