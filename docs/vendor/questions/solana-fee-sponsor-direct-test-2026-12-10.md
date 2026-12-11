# 기록 — 직접 시험: Solana 수수료 대납(Dfns Fee Sponsor·Fireblocks Solana Gasless, 2026-12-10)

> 사용자 지시(2026-12-10 "응 1번으로 시험해줘", Fireblocks 설정 뒤 "둘 다 진행해")로 돌렸다. SOL이 없는 지갑에서 SPL 토큰을 보낼 때 다른 지갑이 수수료(와 ATA rent)를 내는지 본다. 두 벤더를 같은 질문으로 맞추려는 빈칸 채우기 시험(T7·T8·T12)도 같은 실행에서 했고 이 기록에 함께 적는다.
> 실행: 저장소 밖 스크립트(`ata/gs387.py`·`ata/fg387.py`, 공통 `ata/common374.py`·`ata/sol.py`, 벤더 REST와 Solana devnet 공개 RPC를 직접 부름). 실행자는 구현 세션이다. Dfns 대납 2026-12-10T00:59:59Z~01:00:40Z, Fireblocks 대납·빈칸 채우기 01:07:22Z~01:08:31Z.
> 환경: Dfns **SaaS sandbox**(SolanaDevnet) · Fireblocks **테스트넷 workspace**(Solana devnet) · 체인 읽기는 `https://api.devnet.solana.com`.
> Fireblocks workspace 설정(사용자가 콘솔에서 함, 시험이 바꾸지 않음): Gasless transactions의 Solana를 켬, Relay = vault `MOB_TEST`(vault 23), Usage = "On by default". 시험 동안 켜 둔 채로 둠.
> 관찰은 이 org·workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261210T005957Z-fs-387`·`20261210T010721Z-fg-387`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다(웹훅 받는 주소도 옮기지 않음). 테스트넷 주소는 확인용으로 옮겼다.
> 근거: DFNS-FEE-05(R3, 보조 R2·R4·R5·R6)·FB-TX-57(R11, 보조 R12·R13)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 조사(호출 전)

| 벤더 | 문서 내용 | 이번 시험 |
|---|---|---|
| Dfns(문서 2026-12-10 조회) | [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) 테스트넷 표에 `Solana` — `SolanaDevnet`(EVM 줄과 달리 EIP-7702 각주 없음). 대납 지갑은 "pays gas out of its own native balance", 대납 지갑과 대납받는 지갑은 같은 네트워크, 대납 지갑으로 등록된 지갑은 대납받을 수 없다. [Create Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/create-fee-sponsor.md) 본문 `walletId`(필수)·`name`·`allowEndUser`, 상태 `Active`·`Deactivated`·`Archived`. [Transfer Asset](https://docs.dfns.co/api-reference/wallets/transfer-asset.md) `Spl`·`Spl2022` 묶음에 `feeSponsorId`·`createDestinationAccount`·`useDurableNonce`가 있고, `createDestinationAccount`는 "If `true`, pay to create the associated token account for the recipient if it doesn't exist. Defaults to `false`."(대납 때 누가 rent를 내는지는 문서에 없음). [List Sponsored Fees](https://docs.dfns.co/api-reference/fee-sponsors/list-sponsored-fees.md) `GET /fee-sponsors/{feeSponsorId}/fees`. | 시험함(T1~T5) |
| Fireblocks(헬프센터 사본 2026-05-18 저장, 문서 표시 "Updated 3 months ago") | [Configuring Solana Gasless transactions](https://support.fireblocks.io/hc/en-us/articles/20170988182300-Configuring-Solana-Gasless-transactions): "Solana Gasless allows a vault address to send SPL Solana native tokens, whereas a different vault would pay for the transaction fee in SOL." "This is valid across all Solana-based tokens, not including the SOL base token." "A Fee Payer-sponsored transaction is signed by two vault accounts: the local relay and the token owner. A transaction can be sent only from vault accounts sharing a key set with the local relay vault account." 설정은 Settings > General > Gasless transactions에서 "Toggle on Solana", Fee Payer가 될 local relay를 고른다. | 시험함(T9~T11) |
| Fireblocks API(2026-12-10 조회) | [Create a new transaction](https://developers.fireblocks.com/reference/createtransaction) `useGasless`(boolean): "- Override the default gasless configuration by sending true\false". [Get all webhooks](https://developers.fireblocks.com/api-reference/webhooks-v2/get-all-webhooks.md) `GET /v1/webhooks`. [Get all notifications by webhook id](https://developers.fireblocks.com/api-reference/webhooks-v2/get-all-notifications-by-webhook-id.md) `GET /v1/webhooks/{webhookId}/notifications`(쿼리 `resourceId` "Resource ID to filter by"), 알림 `status`는 "The status of the Notification", 값 `COMPLETED`·`FAILED`·`IN_PROGRESS`·`ON_HOLD`(값마다의 설명은 문서에 없음). | T6·T8·T11 |
| Fireblocks 콘솔 화면(사용자 캡처, 2026-12-10) | Solana 설정 창 문구: "Gasless will be available for SPL token transfers." Relay — Vault accounts: "Gas fees will be covered by a vault account in this workspace."(`MOB_TEST` 선택) Usage — Vault accounts: "On by default" / "Off by default", "This can be changed on a per-transaction basis." 이 창에서 "Off by default"는 고를 수 없었다(사용자 관찰). | 설정은 "On by default"로 저장됨 |

## 쓴 지갑

USDC(Solana devnet) mint는 `4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU`, Fireblocks 자산 id는 `SOL_USDC_JKVK`다.

| 역할 | 벤더 | 주소 | 시작 잔고 |
|---|---|---|---|
| Dfns 대납 지갑 | Dfns `wa-7n8se-…duk9` | `6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg`(USDC ATA `FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm`) | SOL 49238993 lamports · USDC 9000(최소 단위) |
| Dfns 보내는 지갑 | Dfns `wa-4i24j-…gahm8` | `BfBp6ZemBCa1hrpKmSwxHfHH4uYzqAMmfXX8tDGmTGYG`(USDC ATA `5RiRc3tU8k9N9QjCaxYycYomRDRn5iJG2hGLSPGknijg`) | SOL 0 · USDC 1000 |
| Fireblocks relay·보내는 vault | Fireblocks vault 23 | `5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg`(USDC ATA `5jT5mDvL1TuevUwKT6EzvsYqTJaanx72CKxa8orwGDTU`) | SOL 6938430777 lamports(T6 직전) · USDC 19985500 |
| Fireblocks 보내는 vault(SOL 0) | Fireblocks vault 10217 `bcm-ct-gl-d359a9`(이번에 만듦) | `HbDahBfEz4UpUERt65crG63qtoZnyrH9fuAwzk4ayWnK` | SOL 0 |
| 받는 주소(ATA 없음) | 새 키(계정 없음) | `E1Zn8fKF1kCNAWE4bjAas2oaamTeS9yJVhNTFsTG2ro7`(USDC ATA `JMw349BRNPdqAxKkr46kVxTfmREVk8kL9e97NNeCYKK` 없음) | — |
| 받는 주소(ATA 없음) | Dfns `wa-01k9e-…l1pk`(T7에서 만듦) | `6ZHpjhM9yir9TvSG54w7J5sFxQ5evpT8TCHPJSQJEgBw`(USDC ATA `FpafCw6oA7enLJgYpmvG3jQKkkLpMKNTxyozycxEDMtJ` 없음) | SOL 0 |

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | Dfns `GET /fee-sponsors?limit=50`(시험 전) | R1 |
| T2 | (G1) Dfns `POST /fee-sponsors` {walletId 대납 지갑, name `bcm-ct-sol-fs`} → `GET /fee-sponsors/{id}` | R2 |
| T3 | (G2) Dfns 보내는 지갑 `POST /wallets/{id}/transfers` {kind `Spl`, to = vault 23 주소(ATA 있음), amount `500`, mint USDC, `feeSponsorId`} → 상태 조회, devnet RPC `getTransaction` | R3 |
| T4 | (G3) 같은 지갑 {kind `Spl`, to = `E1Zn8…`(ATA 없음), amount `100`, mint USDC, `createDestinationAccount` true, `feeSponsorId`} → 상태 조회, `getTransaction` → `GET /fee-sponsors/{id}/fees?limit=20` | R4·R5 |
| T5 | (G4, 대조) 같은 지갑 {kind `Spl`, to = vault 23 주소(ATA 있음), amount `100`, mint USDC}(`feeSponsorId` 없음) | R6 |
| T6 | Fireblocks `GET /v1/webhooks` | R7 |
| T7 | (빈칸 채우기) Dfns `POST /wallets` {network `SolanaDevnet`, name `bcm-ct-sol-new-09f6`} → devnet RPC `getAccountInfo`(지갑 주소·USDC ATA) → `GET /wallets/{id}/assets` | R8 |
| T8 | (빈칸 채우기) Fireblocks `POST /v1/vault/accounts`(vault 10217) → `POST …/SOL_TEST` → vault 23에서 USDC 0.003을 `ONE_TIME_ADDRESS` = vault 10217 SOL 주소로(`useGasless` false) → 상태 조회, `getTransaction`, `GET /v1/transactions?destType=VAULT_ACCOUNT&destId=10217`, 웹훅마다 `GET /v1/webhooks/{id}/notifications?resourceId={받는 쪽 거래 id}` | R9·R10 |
| T9 | (FG1) Fireblocks vault 10217 → `ONE_TIME_ADDRESS` Dfns 대납 지갑 주소(ATA 있음) USDC 0.001(`useGasless` 없음 — workspace 기본 On) → 상태 조회, `getTransaction`, vault 23 SOL 앞뒤 | R11 |
| T10 | (FG2) vault 10217 → T7 Dfns 새 지갑 주소(ATA 없음) USDC 0.001(`useGasless` 없음) → 같은 조회 | R12 |
| T11 | (FG3, 대조) vault 10217 → Dfns 대납 지갑 주소 USDC 0.0005, `useGasless` false | R13 |
| T12 | (빈칸 채우기) Dfns 대납 지갑(SOL 있음) `POST /wallets/{id}/transfers` {kind `Spl`, to = vault 23 주소(ATA 있음), amount `1000`, mint USDC}(대납 없음) → 상태 조회, `getTransaction` | R14 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 시험 전 Dfns fee sponsor는 둘, 모두 `EthereumSepolia`(`Archived` 하나·`Active` 하나). SolanaDevnet sponsor는 없었다. |
| R2 | 생성 응답 `{id "fs-01k9e-ndple-evur923bps86q882", name "bcm-ct-sol-fs", walletId 대납 지갑, network "SolanaDevnet", status "Active", dateCreated "2026-12-10T01:00:03.118Z"}`. 곧바로 조회해도 `Active`. |
| R3 | (G2) `POST` 응답 `status` `Broadcasted`·`txHash` 있음(`dateRequested` 01:00:04.806Z·`dateBroadcasted` 01:00:06.599Z), 조회 `Confirmed`(`dateConfirmed` 01:00:06.000Z, `fee` "10045"). hash `64bXUCzXDjg7EUXtANdDWdKXRyHoaArzLwT4K2PzYYevR2MVZLQH1JDuv1NuZV2ZvxnbHfGGpy9jVdYqDnNH3MGW`(slot 531370841, `blockTime` 01:00:06Z, `err` null). 체인: 서명 둘(첫째 = fee payer = 대납 지갑 `6PNYS…`, 둘째 = 보내는 지갑 `BfBp6…`), 최상위 instruction ComputeBudget 둘 → `transferChecked`(authority `BfBp6…`, source `5RiRc…`, destination `5jT5m…`). `meta.fee` 10045, lamports가 바뀐 계정은 대납 지갑 하나(49238993 → 49228948, −10045). 보내는 지갑 SOL 0 그대로, USDC 1000 → 500(최소 단위). |
| R4 | (G3) `POST` 응답 `Broadcasted`(`dateRequested` 01:00:19.110Z·`dateBroadcasted` 01:00:20.879Z), 조회 `Confirmed`(`dateConfirmed` 01:00:20.000Z, `fee` "11532"). hash `547wMVGhgJqG51FEyNgMsqfKeLWabkjVZWWpdQ4twJKf8d58TSqbZBtdcEaLoqys5CyvcwSdg9UFpG6SRGryQD9L`(slot 531370900, `blockTime` 01:00:20Z, `err` null). 체인: 서명 둘(fee payer = 대납 지갑, 보내는 지갑), 최상위 instruction ComputeBudget 둘 → ATA 프로그램 `createIdempotent`(`source` = 대납 지갑, `account` `JMw34…`) → `transferChecked`(authority `BfBp6…`) 100. 안쪽 instruction은 차례로 Token `getAccountDataSize`(`extensionTypes` immutableOwner) → System `createAccount`(`source` 대납 지갑, `lamports` 754475, `space` 165, `owner` Token 프로그램) → `initializeImmutableOwner` → `initializeAccount3`(`owner` 받는 주소 `E1Zn8…`). `meta.fee` 11532. 대납 지갑 49228948 → 48462941(−766007 = 11532 + 754475), 새 ATA 0 → 754475. 보내는 지갑 SOL 0 그대로, USDC 500 → 400. 받는 ATA 잔고 100. |
| R5 | `GET /fee-sponsors/{id}/fees` 항목 둘: G3(`requestId` `xfr-01k9e-ne98j-…`, `fee` "11532") · G2(`requestId` `xfr-01k9e-ndr9n-…`, `fee` "10045"), 둘 다 `sponsoreeId` = 보내는 지갑. rent 754475는 항목에 없었다. |
| R6 | (G4) `POST` 200 응답에 바로 `status` `Failed`, `reason` "Transaction failed when it was simulated in order to estimate the compute unit consumption. The compute unit estimate provided is for a transaction that failed when simulated and may not be representative of the compute units this transaction would consume if successful. Inspect the `cause` property of this error to learn more", `txHash` 없음. 보내는 지갑 SOL 0·USDC 400 그대로. |
| R7 | Fireblocks 웹훅 넷: `ENABLED` 둘(이벤트 5개·4개), `SUSPENDED` 둘(이벤트 49개씩). 새로 등록하지 않았다. |
| R8 | (Dfns 새 지갑) 생성 응답 `{id "wa-01k9e-nr9o1-e1ebdt04mfe2l1pk", network "SolanaDevnet", address "6ZHpjhM9yir9TvSG54w7J5sFxQ5evpT8TCHPJSQJEgBw", status "Active", custodial true, signingKey {scheme "EdDSA", curve "ed25519"}, dateCreated "2026-12-10T01:07:25.580Z"}`. 만든 직후 `getAccountInfo`는 지갑 주소·USDC ATA `FpafC…` 모두 `value` null. `assets`는 `{kind Native, symbol testSOL, decimals 9, verified false, balance "0"}` 하나. |
| R9 | (Fireblocks 입금) vault 23 → vault 10217 SOL 주소 USDC 0.003(`useGasless` false): 상태 `SUBMITTED` → `PENDING_SIGNATURE` → `BROADCASTING`(이때 `networkFee` 0.001498562) → `COMPLETED`/`CONFIRMED`(`networkFee` 0.000764597, `paidRent` "0.000754475"), hash `a7FE8Kzb4fzbQ39UuummcwtsiLbwqY385q62Krup9ah5yhezQnawG4TUUKi1zHQGJwHATss4X1AJPctitqfa6sx`(slot 531372722). 체인 `meta.fee` 10122(`networkFee` 0.000764597 = 10122 + rent 754475). 서명 둘(vault 23, nonce authority `EXGQ1…`), `advanceNonce` → `createIdempotent`(`source` vault 23) → `transferChecked` → ComputeBudget 둘, vault 23 −764597, 새 ATA `7CNrZQC1ovDMVStQjKXCPDrjRQ65z9Tj21Q9mdvyBnq9` 0 → 754475. 받는 쪽 거래 `8d948dc8-…`: `source.type` `UNKNOWN`·name "External", `destination.type` `VAULT_ACCOUNT`(10217), `COMPLETED`/`CONFIRMED`, `createdAt` 01:07:39.037Z. |
| R10 | 받는 쪽 거래 `8d948dc8-…`의 웹훅 알림(`notifications?resourceId=`): `ENABLED` 웹훅 둘 모두 `transaction.created`(`createdAt` 01:07:39.354Z)·`transaction.status.updated`(`createdAt` 01:07:39.544Z) 둘, 알림 `status` `COMPLETED`. `SUSPENDED` 웹훅 둘은 같은 두 이벤트가 알림 `status` `ON_HOLD`. |
| R11 | (FG1, ATA 있는 주소) 상태 `SUBMITTED` → `PENDING_SIGNATURE` → `BROADCASTING` → `COMPLETED`/`CONFIRMED`(`createdAt` 01:07:47.598Z, `lastUpdated` 01:07:54.831Z). hash `4vXctBM7ahmDntNBHQtfsYMi1hwjnA4A1644eUXGqSBRGkhdwgZJEr7CAhKhbaTJEDsU14cGAjUxig7pCxW15Fcc`(slot 531372783). 응답 `networkFee` 0.0000164, `feeInfo` {networkFee "0.0000164", paidByRelay true, relayId "23", relayType "LOCAL"}, `feePayerInfo` {feePayerAccountId "23"}, `paidRent` 칸 없음. 체인: 서명 셋(첫째 = fee payer = vault 23 `5w5hv…`, vault 10217 `HbDah…`, nonce authority `EXGQ1…`), `advanceNonce` → `transferChecked`(authority `HbDah…`) → ComputeBudget 둘. `meta.fee` 16400, lamports가 바뀐 계정은 vault 23 하나(−16400). vault 10217 SOL 0 그대로. |
| R12 | (FG2, ATA 없는 주소) 상태 `SUBMITTED` → `PENDING_SIGNATURE` → `COMPLETED`/`CONFIRMED`(`createdAt` 01:08:02.412Z, `lastUpdated` 01:08:08.086Z). hash `5RGdwBVCavGeMX521FuprATvh2Fnh7BPn7U7q52McaiuyYTGtPnkmv1cZyi1fBGdbLkD2L3zcPGwLiQESuKTjuyS`(slot 531372844). 응답 `networkFee` 0.0000164·`feeInfo`·`feePayerInfo`는 R11과 같고 `paidRent` 칸 없음. 체인: 서명 셋(fee payer = vault 23, vault 10217, nonce authority), `advanceNonce` → `createIdempotent`(`source` = vault 23, `account` `FpafC…`) → `transferChecked`(authority `HbDah…`) → ComputeBudget 둘, 안쪽 `createAccount`(`source` vault 23, `lamports` 754475, `space` 165). `meta.fee` 16400, vault 23 −770875(= 16400 + 754475), 새 ATA 0 → 754475. vault 10217 SOL 0 그대로. |
| R13 | (FG3, `useGasless` false) `POST /v1/transactions` 400 `{"message": "The source account does not have sufficient SOL_TEST to cover the network fee. The SOL_USDC_JKVK balance may still be sufficient.", "code": 1402}`. 거래가 만들어지지 않았다. |
| R14 | (Dfns, ATA 있는 주소, 대납 없음) `POST` 응답 `Broadcasted`(`dateRequested` 01:08:20.510Z·`dateBroadcasted` 01:08:21.283Z), 조회 `Confirmed`(`dateConfirmed` 01:08:21.000Z, `fee` "5045"). hash `3RQhcnzXAiKuwFfKg8XcX9B3jENCmh1QdcrT2gYMR95r4BPUrbe2gNucusPJchAhhYRs3KM889QCmSNdgmrXWScJ`(slot 531372904). 체인: 서명 하나(보낸 지갑 `6PNYS…`), ComputeBudget 둘 → `transferChecked` 1000(create instruction 없음). `meta.fee` 5045, 보낸 지갑 −5045. |

- Dfns 응답의 `dateConfirmed`(G2 01:00:06.000Z·G3 01:00:20.000Z·T12 01:08:21.000Z)는 같은 응답의 `dateBroadcasted`(06.599Z·20.879Z·21.283Z)보다 앞이다. 체인 `blockTime`은 G2 01:00:06Z·G3 01:00:20Z·T12 01:08:21Z로 `dateConfirmed`와 같은 초다(값 그대로 옮김).
- vault 23 SOL: T8 직전 6938430777 → T11 뒤 6936878905(−1551872 = 764597 + 16400 + 770875). 이 사이 다른 대납 거래로 줄어든 몫은 없었다.

## 하지 못한 시험

- Dfns: 대납 지갑 정책(`Wallets:Sign` 막기·승인 대기)일 때의 동작, `Spl2022` 토큰, `useDurableNonce`와 함께 쓰기는 보지 않았다.
- Fireblocks: Usage "Off by default"는 콘솔에서 고를 수 없어 기본 끔 + 거래 단위 켬(`useGasless` true)은 보지 않았다. 웹훅을 받는 서버에서 본문을 보지 않았고, 알림 목록 API의 값만 옮겼다.

## 만든 벤더 자원·끝 잔고

- Dfns fee sponsor `fs-01k9e-ndple-evur923bps86q882`(SolanaDevnet, 대납 지갑 `wa-7n8se-…duk9`, `Active` 그대로 둠).
- Dfns 지갑 `wa-01k9e-nr9o1-e1ebdt04mfe2l1pk`(T7, SolanaDevnet) — 끝 USDC 1000(최소 단위)·SOL 0.
- Fireblocks vault 10217 `bcm-ct-gl-d359a9`(SOL 0, USDC 0.001).
- Fireblocks workspace Solana gasless 설정(Relay vault 23, On by default) — 사용자가 켬, 켜 둔 채.
- 끝 잔고: Dfns 대납 지갑 SOL 48457896 lamports·USDC 9000(최소 단위), Dfns 보내는 지갑 SOL 0·USDC 400, 받는 주소 `E1Zn8…`의 ATA USDC 100. vault 23 SOL 6936878905 lamports·USDC 19983500(최소 단위).
