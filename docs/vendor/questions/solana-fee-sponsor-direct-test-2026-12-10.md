# 기록 — 직접 시험: Solana 수수료 대납(Dfns Fee Sponsor·Fireblocks Solana Gasless, 2026-12-10)

> 사용자 지시(2026-12-10 "응 1번으로 시험해줘")로 돌렸다. SOL이 없는 지갑에서 SPL 토큰을 보낼 때 다른 지갑이 수수료(와 ATA rent)를 내는지 본다.
> 실행: 저장소 밖 스크립트(`ata/gs387.py`, 공통 `ata/common374.py`·`ata/sol.py`, 벤더 REST와 Solana devnet 공개 RPC를 직접 부름). 실행자는 구현 세션이다. 2026-12-10T00:59:59Z~01:00:40Z.
> 환경: Dfns **SaaS sandbox**(SolanaDevnet) · 체인 읽기는 `https://api.devnet.solana.com`. Fireblocks는 호출하지 않았다(아래 조사).
> 관찰은 이 org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261210T005957Z-fs-387`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 테스트넷 주소는 확인용으로 옮겼다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 조사(호출 전)

| 벤더 | 문서 내용 | 이번 시험 |
|---|---|---|
| Dfns | [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) 테스트넷 표에 `Solana` — `SolanaDevnet`(EVM 줄과 달리 EIP-7702 각주 없음). 대납 지갑은 "pays gas out of its own native balance", 대납 지갑과 대납받는 지갑은 같은 네트워크, 대납 지갑으로 등록된 지갑은 대납받을 수 없다. [Create Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/create-fee-sponsor.md) 본문 `walletId`(필수)·`name`·`allowEndUser`, 상태 `Active`·`Deactivated`·`Archived`. [Transfer Asset](https://docs.dfns.co/api-reference/wallets/transfer-asset.md) `Spl`·`Spl2022` 묶음에 `feeSponsorId`·`createDestinationAccount`·`useDurableNonce`가 있고, `createDestinationAccount`는 "If `true`, pay to create the associated token account for the recipient if it doesn't exist. Defaults to `false`."(대납 때 누가 rent를 내는지는 문서에 없음). [List Sponsored Fees](https://docs.dfns.co/api-reference/fee-sponsors/list-sponsored-fees.md) `GET /fee-sponsors/{feeSponsorId}/fees`. | 시험함(T1~T5) |
| Fireblocks | 헬프센터 [Configuring Solana Gasless transactions](https://support.fireblocks.io/hc/en-us/articles/20170988182300-Configuring-Solana-Gasless-transactions): "Solana Gasless allows a vault address to send SPL Solana native tokens, whereas a different vault would pay for the transaction fee in SOL." "This is valid across all Solana-based tokens, not including the SOL base token." "A Fee Payer-sponsored transaction is signed by two vault accounts: the local relay and the token owner. A transaction can be sent only from vault accounts sharing a key set with the local relay vault account." 설정은 콘솔 Settings > General > Gasless transactions에서 Solana를 켜고 Fee Payer가 될 local relay vault를 고른다. | 호출 안 함 — workspace에서 Solana Gasless를 켜고 local relay vault를 골라야 한다(콘솔 설정, 사용자 몫). |

## 쓴 지갑

| 역할 | Dfns 지갑 | 주소 | 시작 잔고 |
|---|---|---|---|
| 대납 지갑 | `wa-7n8se-…duk9` | `6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg` | SOL 49238993 lamports · USDC 9000 |
| 보내는 지갑 | `wa-4i24j-…gahm8` | `BfBp6ZemBCa1hrpKmSwxHfHH4uYzqAMmfXX8tDGmTGYG`(USDC ATA `5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg`) | SOL 0 · USDC 1000 |
| 받는 주소(ATA 있음) | — (Fireblocks vault 23) | `5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg`(USDC ATA `5jT5mDvL1TuevUwKT6EzvsYqTJaanx72CKxa8orwGDTU`) | USDC 19985000 |
| 받는 주소(ATA 없음) | — (새 키, 계정 없음) | `E1Zn8fKF1kCNAWE4bjAas2oaamTeS9yJVhNTFsTG2ro7`(USDC ATA `JMw349BRNPdqAxKkr46kVxTfmREVk8kL9e97NNeCYKK` 없음) | — |

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | `GET /fee-sponsors?limit=50`(시험 전) | R1 |
| T2 | (G1) `POST /fee-sponsors` {walletId 대납 지갑, name `bcm-ct-sol-fs`} → `GET /fee-sponsors/{id}` | R2 |
| T3 | (G2) 보내는 지갑 `POST /wallets/{id}/transfers` {kind `Spl`, to = ATA 있는 주소, amount `500`, mint USDC, `feeSponsorId`} → 상태 조회, devnet RPC `getTransaction` | R3 |
| T4 | (G3) 같은 지갑 {kind `Spl`, to = ATA 없는 주소, amount `100`, mint USDC, `createDestinationAccount` true, `feeSponsorId`} → 상태 조회, `getTransaction` → `GET /fee-sponsors/{id}/fees?limit=20` | R4·R5 |
| T5 | (G4, 대조) 같은 지갑 {kind `Spl`, to = ATA 있는 주소, amount `100`, mint USDC}(`feeSponsorId` 없음) | R6 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 시험 전 fee sponsor는 둘, 모두 `EthereumSepolia`(`Archived` 하나·`Active` 하나). SolanaDevnet sponsor는 없었다. |
| R2 | 생성 응답 `{id "fs-01k9e-ndple-evur923bps86q882", name "bcm-ct-sol-fs", walletId 대납 지갑, network "SolanaDevnet", status "Active", dateCreated "2026-12-10T01:00:03.118Z"}`. 곧바로 조회해도 `Active`. |
| R3 | (G2) `POST` 응답 `status` `Broadcasted`·`txHash` 있음(`dateRequested` 01:00:04.806Z·`dateBroadcasted` 01:00:06.599Z), 조회 `Confirmed`(`dateConfirmed` 01:00:06.000Z, `fee` "10045"). hash `64bXUCzXDjg7EUXtANdDWdKXRyHoaArzLwT4K2PzYYevR2MVZLQH1JDuv1NuZV2ZvxnbHfGGpy9jVdYqDnNH3MGW`(slot 531370841, `err` null). 체인: 서명 둘(첫째 = fee payer = 대납 지갑 `6PNYS…`, 둘째 = 보내는 지갑 `BfBp6…`), 최상위 instruction ComputeBudget 둘 → `transferChecked`(authority `BfBp6…`, source `5RiRc…`, destination `5jT5m…`). `meta.fee` 10045, lamports가 바뀐 계정은 대납 지갑 하나(49238993 → 49228948, −10045). 보내는 지갑 SOL 0 그대로, USDC 1000 → 500. |
| R4 | (G3) `POST` 응답 `Broadcasted`(`dateRequested` 01:00:19.110Z·`dateBroadcasted` 01:00:20.879Z), 조회 `Confirmed`(`dateConfirmed` 01:00:20.000Z, `fee` "11532"). hash `547wMVGhgJqG51FEyNgMsqfKeLWabkjVZWWpdQ4twJKf8d58TSqbZBtdcEaLoqys5CyvcwSdg9UFpG6SRGryQD9L`(slot 531370900, `err` null). 체인: 서명 둘(fee payer = 대납 지갑, 보내는 지갑), 최상위 instruction ComputeBudget 둘 → ATA 프로그램 `createIdempotent`(`source` = 대납 지갑, `account` `JMw34…`) → `transferChecked`(authority `BfBp6…`) 100. 안쪽 instruction에 System `createAccount`(`source` 대납 지갑, `lamports` 754475, `space` 165, `owner` Token 프로그램)·`initializeImmutableOwner`·`initializeAccount3`(`owner` 받는 주소 `E1Zn8…`). `meta.fee` 11532. 대납 지갑 48462941(49228948 → −766007 = 11532 + 754475), 새 ATA 0 → 754475. 보내는 지갑 SOL 0 그대로, USDC 500 → 400. 받는 ATA 잔고 100. |
| R5 | `GET /fee-sponsors/{id}/fees` 항목 둘: G3(`requestId` `xfr-01k9e-ne98j-…`, `fee` "11532") · G2(`requestId` `xfr-01k9e-ndr9n-…`, `fee` "10045"), 둘 다 `sponsoreeId` = 보내는 지갑. rent 754475는 항목에 없었다. |
| R6 | (G4) `POST` 응답에 바로 `status` `Failed`, `reason` "Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more", `txHash` 없음. 보내는 지갑 SOL 0·USDC 400 그대로. |

- Dfns 응답의 `dateConfirmed`(G2 01:00:06.000Z·G3 01:00:20.000Z)는 같은 응답의 `dateBroadcasted`(06.599Z·20.879Z)보다 앞이다(값 그대로 옮김).

## 하지 못한 시험

- Fireblocks Solana Gasless: workspace 콘솔에서 Solana Gasless를 켜고 local relay vault를 골라야 해 호출하지 않았다.
- 대납 지갑 정책(`Wallets:Sign` 막기·승인 대기)일 때의 동작, `Spl2022` 토큰, `useDurableNonce`와 함께 쓰기는 보지 않았다.

## 만든 벤더 자원·끝 잔고

- Dfns fee sponsor `fs-01k9e-ndple-evur923bps86q882`(SolanaDevnet, 대납 지갑 `wa-7n8se-…duk9`, `Active` 그대로 둠).
- 끝 잔고: 대납 지갑 SOL 48462941 lamports·USDC 9000, 보내는 지갑 SOL 0·USDC 400, 받는 주소(ATA 있음) USDC 19985500, 새 ATA `JMw34…` USDC 100(rent 754475 lamports).
