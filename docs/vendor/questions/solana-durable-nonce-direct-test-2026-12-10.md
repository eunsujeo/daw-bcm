# 기록 — 직접 시험: Solana durable nonce(Fireblocks·Dfns, 2026-12-10)

> 사용자 지시(2026-12-10 "벤더가 어떻게 얼마나 지원하는지 알고 싶은 거니, 5번 빼고는 해야 하지 않을까?")로 돌렸다. Solana 송금에서 두 벤더가 durable nonce를 어떻게 쓰는지(동시 송금, nonce 계정 주인, 취소·바꾸기, blockhash 만료)를 벤더 응답과 체인 값으로 본다. 벤더 없이 체인만 쓰는 시뮬레이션은 하지 않았다.
> 실행: 저장소 밖 스크립트(`nonce/n0_chain.py`~`nonce/n13_recheck.py`, 공통 `nonce/nc.py`·`ata/common374.py`·`ata/sol.py`, 벤더 REST와 Solana devnet 공개 RPC를 직접 부름). 실행자는 구현 세션이다. 체인 조회 2026-12-10T05:11:15Z~05:13:04Z, 벤더 호출 05:13:54Z~05:29:26Z(송금·거래 요청을 보낸 때는 05:15:17Z~05:27:31Z).
> 환경: Dfns **SaaS sandbox**(SolanaDevnet) · Fireblocks **테스트넷 workspace**(Solana devnet) · 체인 읽기는 `https://api.devnet.solana.com`.
> Fireblocks workspace 설정(시험이 바꾸지 않음): Gasless transactions의 Solana가 켜져 있고 Relay = vault 23이다([solana-fee-sponsor-direct-test-2026-12-10.md](solana-fee-sponsor-direct-test-2026-12-10.md)). 이번 송금은 모두 vault 23이 보낸다.
> 관찰은 이 org·workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261210T051115Z-nonce-0-chain` ~ `20261210T052918Z-nonce-recheck`(이름에 `nonce-`가 든 30개). 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 테스트넷 주소는 확인용으로 옮겼다.
> 근거: FB-TX-50(R1, 보조 R2·R3·R4·R5·R6·R19·R21·R22)·FB-TX-51(R3, 보조 R4)·FB-TX-52(R5)·FB-TX-53(R6)·FB-TX-54(R7, 보조 R19)·DFNS-TX-27(R8, 보조 R9)·DFNS-TX-28(R10, 보조 R12·R14·R20)·DFNS-TX-29(R11, 보조 R20)·DFNS-TX-30(R14, 보조 R12·R13·R20)·DFNS-TX-31(R15)·DFNS-TX-32(R17, 보조 R16·R20)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 조사(호출 전)

문서는 모두 2026-12-10에 조회했다.

| 벤더 | 문서 내용 | 이번 시험 |
|---|---|---|
| Fireblocks — durable nonce 기본값·끄기 | [Interact with Solana Programs](https://developers.fireblocks.com/transactions/solana-program-calls): "By default, Fireblocks includes a durable nonce in your transaction by adding an `AdvanceNonce` instruction. This ensures the transaction remains valid even if it's not immediately submitted." "Set **useDurableNonce** to `false` to use the recent blockhash instead." "**useDurableNonce** is only used with Solana Program Calls. Other transactions do not use this field and will ignore its value." | T4(일반 송금에 `useDurableNonce` false), T16(program call) |
| Fireblocks — nonce 계정 관리 | 일반 송금의 nonce 계정을 누가·어떤 단위로 두는지는 개발자 문서에서 찾지 못했다. WalletConnect 거래 안내 [Solana Institutional Access Program: Protocol Onboarding Kit](https://www.fireblocks.com/solana-institutional-access-program): "Who creates and funds the nonce accounts? Fireblocks. Allocation, funding (rent-exemption), locking, advancing, recycling, and starvation prevention are all owned by Fireblocks. Neither your protocol nor the end user ever creates, funds, or tracks a nonce account." "15 minutes is Fireblocks’ default expiration for durable-nonce Solana transactions … In all cases, the expiration is enforced on Fireblocks’ side". | T1(체인 조회) |
| Fireblocks — 동시 송금 | [Manage withdrawals at scale](https://developers.fireblocks.com/docs/manage-withdrawals-at-scale): "On Solana, Fireblocks supports parallel transaction serialization per wallet using durable nonces, with up to 1,000 concurrent transactions in non-finalized states. Fee payer transactions and support for transactions without durable nonces are planned for the future." "For wallets that support parallel processing (specifically Solana and Tron), enable parallel processing for up to five concurrent transactions."(켜는 방법은 이 문서에 없다) [Statuses](https://developers.fireblocks.com/reference/statuses) Queued: "Fireblocks can only process a single transaction per blockchain standard per vault account." | T2·T3 |
| Fireblocks — 취소 | [Cancel a transaction](https://developers.fireblocks.com/api-reference/transactions/cancel-a-transaction): "Can be used only for transactions that did not get to the BROADCASTING state." | T5 |
| Fireblocks — 수수료 올려 바꾸기 | [Boost Transactions](https://developers.fireblocks.com/docs/boost-transactions): RBF는 "commonly used in Ethereum and other EVM-based networks", Drop은 "Drop EVM transaction", CPFP는 "primarily used in Bitcoin". Solana 항목은 없다. [Drop ETH (EVM) transaction by ID](https://developers.fireblocks.com/api-reference/transactions/drop-eth-evm-transaction-by-id). | T6·T17 |
| Fireblocks — 만료·미착지 | [Sub-Statuses](https://developers.fireblocks.com/reference/sub-statuses): `TIMEOUT` "… not approved or signed within the expiration window", `LOCKING_NONCE_ACCOUNT_TIMEOUT`·`NONCE_ALLOCATION_FAILED`("internal error"), `DROPPED_BY_BLOCKCHAIN`. Solana에서 어느 것이 나오는지는 문서에 없다. [Multi-Vault Solana Signing](https://developers.fireblocks.com/reference/multi-vault-solana-signing)(sign-only): "If the consuming transaction is not broadcast within roughly **10 minutes** of the first request reaching a fully signed state, the platform may advance the nonce and the bytes you hold become invalid." | T16(정책에 막힘) |
| Fireblocks — 읽지 못한 글 | 지원 센터 글 `https://support.fireblocks.io/hc/en-us/articles/30203273136156`(웹 검색 결과에 나온 제목 "Extending the Solana signing window for institutional transactions")은 사이트 확인 화면(403)만 받아 본문을 읽지 못했다. | 문서를 못 읽어 시험과 맞춰 보지 않음 |
| Dfns — 기본 blockhash | [Solana](https://docs.dfns.co/networks/solana): "Solana transactions require a **recent blockhash**, which stays valid for about 150 blocks (roughly 90 seconds)." "If the blockhash expires before broadcast, the transaction will fail." | T7·T8·T15 |
| Dfns — durable nonce | [Use Solana durable nonces](https://docs.dfns.co/guides/solana-durable-nonces): "DFNS manages a pool of nonce accounts per wallet." "each durable-nonce transfer then reserves one free account from the pool automatically and releases it once the transaction confirms" "Each nonce account serves one in-flight transaction at a time, so create as many as you need to sign in parallel (1–8 per request). Each account locks a small rent-exempt SOL deposit, paid by the paying wallet." "**Online signing wallet (MPC, or an HSM that signs online):** the wallet pays for the setup and owns the resulting nonce accounts." "Neither the dashboard nor the API lists a wallet's nonce accounts" 거절 문구 `no nonce account available`·`all nonce accounts are currently reserved`. [Sign and Broadcast Transaction](https://docs.dfns.co/api-reference/wallets/sign-and-broadcast-transaction) `kind: CreateSolanaNonceAccounts`(`count` 1~8, `nonceAuthority`, `priority`, `externalId`), [Transfer Asset](https://docs.dfns.co/api-reference/wallets/transfer-asset) `useDurableNonce`. | T9~T13 |
| Dfns — 취소·바꾸기 | [Cancel Transfer](https://docs.dfns.co/api-reference/wallets/cancel-transfer): "This endpoint works for:" 첫 항목 "EVM-compatible networks (Ethereum, Polygon, BSC, etc.)". [Speed Up Transfer](https://docs.dfns.co/api-reference/wallets/speed-up-transfer): "This endpoint only works for:" 첫 항목 "EVM-compatible networks (Ethereum, Polygon, BSC, etc.)". [Abort Transfer](https://docs.dfns.co/api-reference/wallets/abort-transfer): "Aborts a transfer that is currently in 'Executing' status and has not yet been signed. Sets the transfer status to 'Failed' and removes it from the retry queue."(네트워크 제한 문구 없음) | T14 |
| Dfns — 상태 | [Monitor transactions](https://docs.dfns.co/guides/developers/transaction-monitoring): `Pending → Executing → Broadcasted → Confirmed`, `Executing → Failed`, `Broadcasted → Failed`. Solana에서 blockhash가 만료된 뒤의 상태·재전송은 문서에 없다. | T15 |

## 쓴 지갑

| 역할 | 벤더 | 주소 | 시작 잔고 |
|---|---|---|---|
| Fireblocks 보내는 vault | Fireblocks vault 23 | `5w5hvujbh3mTJd3MtpVDaxx72cbtNAivnZyJxuSS1hFg`(USDC ATA `5jT5mDvL1TuevUwKT6EzvsYqTJaanx72CKxa8orwGDTU`) | SOL 6936878905 lamports · USDC 19983500(최소 단위) |
| Dfns 보내는 지갑(Fireblocks 송금의 받는 주소) | Dfns `wa-7n8se-tdcek-6d1argutfjv1duk9` | `6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg`(USDC ATA `FVYYaHmWgqXEUtpRZmfJ4V8JjYkzNP2VUiveqrFeYFLm`) | SOL 48457896 lamports · USDC 9000 |
| Dfns 송금의 받는 주소 | Dfns `wa-01k9e-nr9o1-e1ebdt04mfe2l1pk` | `6ZHpjhM9yir9TvSG54w7J5sFxQ5evpT8TCHPJSQJEgBw`(USDC ATA `FpafCw6oA7enLJgYpmvG3jQKkkLpMKNTxyozycxEDMtJ`) | SOL 0 · USDC 1000 |

USDC mint는 `4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU`(devnet), Fireblocks 자산은 `SOL_USDC_JKVK`다. 받는 주소는 모두 USDC ATA가 이미 있었다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (체인 조회, 벤더 호출 아님) 12-09·12-10에 Fireblocks가 낸 Solana 거래 8건의 `getTransaction`, 그 `advanceNonce`의 nonce 계정 `getAccountInfo`·`getSignaturesForAddress`(가장 오래된 거래까지), 계정 둘의 최근 거래 25건 | R1·R2 |
| T2 | Fireblocks `POST /v1/transactions` {assetId `SOL_USDC_JKVK`, source vault 23, destination `ONE_TIME_ADDRESS` Dfns 지갑 주소, amount 0.001001~0.001003} 3건을 같은 순간에 → 상태 조회, `getTransaction` | R3 |
| T3 | 같은 요청 6건(amount 0.001001~0.001006)을 같은 순간에 | R4 |
| T4 | 같은 요청 1건에 `extraParameters` {`useDurableNonce`: false} | R5 |
| T5 | 같은 요청(amount 0.002001~0.002004) 4건을 하나씩 만들고 `POST /v1/transactions/{id}/cancel`을 ① 만든 직후 ② `PENDING_SIGNATURE`를 본 직후 ③ `BROADCASTING`을 본 직후 ④ `COMPLETED`를 본 뒤에 보냄 | R6 |
| T6 | T5 ④의 끝난 거래에 `POST /v1/transactions/{id}/drop`, 그 hash를 `replaceTxByHash`에 넣은 새 송금 `POST /v1/transactions` | R7 |
| T7 | Dfns `POST /wallets/{id}/transfers` {kind `Spl`, to 받는 주소, mint USDC, amount `101`~`103`} 3건을 같은 순간에(`useDurableNonce` 없음) → 상태 조회, `getTransaction` | R8 |
| T8 | 같은 요청 6건(amount `201`~`206`)을 같은 순간에 | R9 |
| T9 | nonce 계정을 만들기 전에 같은 요청 1건(amount `301`)에 `useDurableNonce` true | R10 |
| T10 | Dfns `POST /wallets/{id}/transactions` {kind `CreateSolanaNonceAccounts`, count 2} → 상태 조회, `getTransaction`, 새 계정 `getAccountInfo` | R11 |
| T11 | `useDurableNonce` true 송금 4건(amount `401`~`404`)을 같은 순간에 | R12 |
| T12 | T11이 끝난 뒤 `useDurableNonce` true 송금 2건(amount `501`·`502`)을 같은 순간에 | R13 |
| T13 | `useDurableNonce` true 송금 2건(amount `601`·`602`)을 같은 순간에 → 두 `POST` 응답 직후 1건(`603`) → 앞 2건이 `Confirmed`인 것을 본 직후 1건(`604`) | R14 |
| T14 | blockhash 송금 1건(amount `702`)을 만들고 `PUT …/abort`, `POST …/cancel`, `POST …/speed-up`을 `POST` 응답 직후와 `Confirmed` 뒤에 한 번씩 | R15 |
| T15 | Dfns `POST /wallets/{id}/transactions` {kind `Transaction`, transaction = 지갑이 자기에게 SOL 몇 lamport를 보내는 서명 전 거래}. devnet `getLatestBlockhash`(finalized)로 받은 blockhash를 넣고, `getBlockHeight`(confirmed)가 `lastValidBlockHeight`에 가까워지거나 지난 뒤에 냄(10건) | R16·R17 |
| T16 | Fireblocks `POST /v1/transactions` {operation `PROGRAM_CALL`, assetId `SOL_TEST`, source vault 23, `extraParameters` {`programCallData` = vault 23이 자기에게 SOL 1 lamport를 보내는 서명 전 거래(유효한 blockhash), `useDurableNonce`: false}} | R18 |
| T17 | Fireblocks 송금(amount 0.004001)을 만들고 조회 응답에 `txHash`가 처음 보인 때(`BROADCASTING`) 그 hash를 `replaceTxByHash`에 넣은 같은 송금을 한 번 더 `POST` | R19 |
| T18 | (읽기만) 두 지갑 잔고, Dfns nonce 계정 둘의 `getAccountInfo`·`getSignaturesForAddress`, 실패·취소로 끝난 거래 다시 조회 | R20 |

## 결과

| # | 받은 값 |
|---|---|
| R1 | 8건(hash 앞 8자 `5BwELVEr`·`2r2XWYUU`·`4pnsgfwe`·`GA4CR9W4`·`4vXctBM7`·`5RGdwBVC`·`4aM21mtC`·`a7FE8Kzb`, 수수료 낸 주소는 vault 23이 7건·vault 10216이 1건) 모두 첫 명령이 System `advanceNonce`였다. 8건은 USDC 송금 6건(보낸 vault 23·10216·10217 — 10217의 `4vXctBM7`·`5RGdwBVC`는 vault 23이 relay)과 vault 23의 SOL 송금(`system:transfer`) 2건(`2r2XWYUU`·`4aM21mtC`)이다. nonce 계정은 8건이 모두 달랐다: `5dJs2vWa14wZ8Cyec5hFse7Ra6ionJnuMpvapJ1h2X2r`, `HZZF6YB2oGUXYXo47gmYRcJdkk2KP9ih2iQrX9XF8njW`, `HWGCSmd9GryHcTBLhJrVff8pPLARk5kT5adXR1bgym4r`, `DaQvruFMK8jpQNVUdT1GbUhCfZxnmdYRTqJ6zNcANr9E`, `3qyiyYMN9f2KUJxcGed7UFMr7894Ao9Rm2NJhfeLUULz`, `CPRgL6WoWQdBpy31WS66PBD1VjynaaWX2rbXGHorpSyu`, `Hx1n9cMABaVTTDN6pK7Xjb9Bt7ULaZ8ehF86eFGxNrmn`, `GQ2PCV1j7snUpH6e32jKSUPeMatzNN2syeMr1FYftY4H`. `nonceAuthority`는 8건 모두 `EXGQ1oMJwuYD5ecXydAbeXYWBrMUbC84iiCwfw4WYNzS`이고, 거래 서명자는 보내는 vault 주소(대납 거래 2건은 relay vault 주소도) + 이 주소였다. |
| R2 | nonce 계정 8개 모두 owner `11111111111111111111111111111111`(System Program), data 80바이트, `authority` = `EXGQ1oMJ…`, 잔고 1500000~1500021 lamports(조회 때 devnet `getMinimumBalanceForRentExemption(80)` 응답은 535600). 계정마다 `getSignaturesForAddress`로 본 거래가 326~376건이고, 가장 오래된 거래(2025-01-19 10:00:30Z~10:08:27Z)는 `EXGQ1oMJ…`가 수수료를 낸 `createAccount`(lamports 1500000, space 80, `source` = `EXGQ1oMJ…`) + `initializeNonce`였다(그 거래에서 `EXGQ1oMJ…` −1510000 = 1500000 + 수수료 10000). 계정 둘(`5dJs2vWa…`·`GQ2PCV1j…`)의 최근 25건은 모두 `nonceAuthority` `EXGQ1oMJ…`였고 수수료 낸 주소는 18가지·17가지였다(vault 23은 각 1건). `EXGQ1oMJ…` 자체는 System Program 소유, 잔고 15760748023 lamports. |
| R3 | (Fireblocks 3건 동시) `POST` 3건 모두 200 `SUBMITTED`. 조회로 본 상태: 1번 `SUBMITTED`(+2.6초) → `QUEUED`(+4.1초, `lastUpdated` 05:15:20.471Z) → `PENDING_SIGNATURE`(+5.7초), 2·3번 `SUBMITTED`(+2.6초·+2.8초) → `PENDING_SIGNATURE`(+5.7초·+6.0초, `QUEUED`는 보지 못함). 3건이 같은 때 `PENDING_SIGNATURE`였고, 이어 `BROADCASTING`/`QUEUED_FOR_BROADCAST` → `COMPLETED`/`CONFIRMED`. 응답 시각 `createdAt` 05:15:18.013Z·18.013Z·18.017Z, `lastUpdated` 05:15:25.045Z·25.440Z·25.665Z. 실패·거절 없음. 체인: slot 531434505·531434507·531434508, 수수료 10026씩, 서명자 vault 23 + `EXGQ1oMJ…`, 명령 `advanceNonce` → `transferChecked` → compute budget 둘. nonce 계정 3개가 모두 달랐다(`75pe1M8AsM6kPB4bSMw216C3sQf9yYs1gP2snr1Ca7LL`·`6pMZKb1CTShf8tSVHbNAUDAWS6WbvNvoVA1WdRjksa75`·`EQBEr5aUaLAdxvbcVYch3DidAE7YUXWMFedzxZ6NUJvN`). hash `3bNKKBCmrPn9Xvg8WpNUFbGbiLQXXRSgciqHp18xhBiUHPTbKytb2smWhBxw9Vtyjciq5SEWCR7t5gFiTMM81Fr5`·`3rTFPqn6nBf6jqgcbvSFo3bqd8MxLmLUTM9WHb5au8424JJC1irdbj9khjkxCBRdordF9n5PucfzYUopJhFGHCbL`·`DjN1C5NjCYFrmhpm66AqoiXfMXz2MFTzzPF8nDJYktJQkb4XSdx2CUW78psaBFe245HLzuZaCJvaeHNDwGgaTz2`. |
| R4 | (Fireblocks 6건 동시) `POST` 6건 모두 200 `SUBMITTED`, 6건 모두 `COMPLETED`/`CONFIRMED`. 조회로 본 상태는 건마다 `SUBMITTED` → `QUEUED` → `PENDING_SIGNATURE` → `BROADCASTING` → `COMPLETED` 가운데 일부였다(조회 사이 0.7초 쉼). `QUEUED`는 4건(요청 번호 5·3·6·1)에서 봤다. `createdAt` 05:15:33.681Z~05:15:34.091Z, `lastUpdated`(끝) 05:15:38.653Z~05:15:43.868Z. 체인에 들어간 차례는 요청 번호 5·3·4·2·6·1(slot 531434564·531434572·531434576·531434579·531434580·531434584), 수수료 10018씩. nonce 계정 6개가 모두 달랐고(`BqQq5gUF4XDWwhyxf9KSB28SqidHAq6PWX79zJ3jreoH`·`59UbPuttJn4vBJdtK9NXEvjythAJHfmGVbyP1gLozX2U`·`F7vqPhwcEMseiZRwhCXaHReL5e4kUpZ7FCzzcHRP5GYm`·`GT5nHPxTpJoVv295vQmZmywRX6g6ChDwgoQCt7U9PeaH`·`4yz4VFMWHE9Q74yiCCmxai8nF6sRVuikXc8hfbhx1rbD`·`3M8ktXLV6aG4HBL9f3GcwFSjE6RkAJDNMdgVLJexz388`) `nonceAuthority`는 모두 `EXGQ1oMJ…`였다. |
| R5 | (`useDurableNonce` false를 붙인 일반 송금) 200, 조회로 본 상태 `SUBMITTED` → `QUEUED`(+3.0초) → `PENDING_SIGNATURE` → `BROADCASTING` → `COMPLETED`/`CONFIRMED`, 조회 응답 `extraParameters` {"useDurableNonce": false}. 체인 거래 `2RzxatXU8w4Xkg8vS8QZsyd4wtbcaz5X2ugd6phMLWjJNnY1gnemR8xZPRsFHKsmBzs6M1smZthSGD5htbCrj8xG`(slot 531434620)의 첫 명령은 `advanceNonce`(nonce 계정 `CCfa4z5HMztrxs97KgmeKb4VVXFPcieUivLmFes21gbm`, `nonceAuthority` `EXGQ1oMJ…`)였다. |
| R6 | (Fireblocks 취소) ① 만든 직후(`POST` 응답 `SUBMITTED`): cancel 200 {"success": true} → `CANCELLED`/`CANCELLED_BY_USER`, `txHash` 빈 값(`33ad411f-…`). ② `PENDING_SIGNATURE`를 본 직후: cancel 200 {"success": true} → `CANCELLED`/`CANCELLED_BY_USER`, `txHash` 빈 값(`656bc321-…`). ③ `BROADCASTING`/`QUEUED_FOR_BROADCAST`를 본 직후: cancel 400 {"message": "Canceling the transaction failed", "code": 1406} → `COMPLETED`/`CONFIRMED`(hash `JEbrdqVPhmkeGL86KAwE6vMDfNacD38TU6NpXaX13cPkAX1v19JqwPQ4FL88gdtRySaxCxWEvE9Wp6yYEv2dkZn`, slot 531434757). 이 건은 cancel을 05:16:25.797Z에 보내 05:16:26.242Z에 응답을 받았고 체인 `blockTime`은 05:16:25Z다(초 단위라 앞뒤는 가를 수 없다). ④ `COMPLETED` 뒤: cancel 400 같은 본문(hash `3vFjVQUroDUe8wzARHPnXwHBUeU2PktZaHgPrTi2oEe1VKtUHFhVXJsAxJUpB8Wg5YxP8KvRcCMGwE8pwCpGhTvJ`, slot 531434802). ③④의 체인 거래는 첫 명령 `advanceNonce`, nonce 계정 ③ `2BrmNcW8Lc4VC9W8mHChLnceuAjAKU5dFhN69VvRRCij`·④ `3Wt8Tvsgm2Yc2GChKo6SvCZMyUJYKWxLisiEkiNP3nhW`, `nonceAuthority` `EXGQ1oMJ…`, 서명자 vault 23 + `EXGQ1oMJ…`. 취소된 두 건은 체인 hash가 없어 어느 nonce 계정이 잡혔는지 볼 수 없었다. ②③④는 `PENDING_SIGNATURE` 앞에 `QUEUED`도 봤다(+3.1초·+3.4초·+4.6초). |
| R7 | (끝난 거래에 drop·RBF) drop 400 {"message": "Unsupported asset: SOL_USDC_JKVK", "code": 1440}. `replaceTxByHash`에 끝난 거래 hash를 넣은 새 송금 400 {"message": "RBF transaction already mined", "code": 1443}(거래가 만들어지지 않았다). |
| R8 | (Dfns blockhash 3건 동시) `POST` 3건 모두 200, 응답 `status` `Broadcasted`·`txHash` 있음 → 조회 `Confirmed`. `dateRequested` 05:17:02.404Z·03.046Z·02.560Z, `dateBroadcasted` 05:17:03.351Z·03.528Z·03.354Z, `dateConfirmed` 3건 모두 05:17:03.000Z, `fee` "5045". 체인: slot 531434919·531434920·531434919, 서명자는 보낸 지갑 하나, 명령 compute budget 둘 → `transferChecked`(`advanceNonce` 없음), `recentBlockhash`는 두 가지(1·3번 `GLHvUu6yWNpVik3kSqTkfn2wPE2R9JydwviY6QyK2Jsg`, 2번 `83zcdWvZqGNVQnTdBbUYYU9RtHPqWh1Lh1nAvMVvvYoG`). hash `Zpwu4p1cpaJUb5pMuLvmsU1VHZwenr4LPZo3TzqV5MYMrqt97ZqFWZfLqzRrqwx52nrCkUcnH7NN6GqmYGg53ok`·`nSSusujyH6TT83UTE3szK2Yoe1p4ThHW7wrNaVLXMo74fMdfySCqDdRatzkqeR5rnqgUASYng9Mw8GRyUKHc5mB`·`29wahXnCX3yNwXFfGJBNNejfztasjd9tha624K2Ukr2cVWkFvkFmuMVA8BuP2MjMPXfCDggMHVUzYXMvFHgiKsnH`. |
| R9 | (Dfns blockhash 6건 동시) `POST` 6건 모두 200 `Broadcasted` → 6건 모두 `Confirmed`, 실패·거절 없음. `dateRequested` 05:17:19.505Z~05:17:20.018Z, `dateBroadcasted` 05:17:20.235Z~05:17:20.772Z, `dateConfirmed` 모두 05:17:20.000Z, `fee` "5045". 체인: slot 531434989(둘)·531434990(셋)·531434991(하나), `recentBlockhash` 세 가지, `advanceNonce` 없음. |
| R10 | (nonce 계정 없이 `useDurableNonce` true) `POST` 200, 응답 `status` `Failed`, `reason` "no nonce account available for wallet 6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg — create one with kind: 'CreateSolanaNonceAccounts' first", `txHash` 없음(`xfr-01k9f-6567f-efupc4901nl5oi5k`). |
| R11 | (`CreateSolanaNonceAccounts` count 2) `POST` 200 `Broadcasted`(`tx-01k9f-65jer-e959g2udlr2b8s4c`, `dateRequested` 05:17:43.259Z·`dateBroadcasted` 05:17:44.309Z) → `Confirmed`(`dateConfirmed` 05:17:46.000Z, `fee` "5099"). 응답 `details.lifetime` {"blockhash": …}(이 거래 자체는 blockhash 거래). hash `449jf2Z57A8RtjwXJw9yHsF9rPffgBVzmKwvRBUdarSPjYCq6Vknfgq1dbc5Erp7P5aBNtAnPHbWTRe3rRDHbFpR`(slot 531435099). 체인: 서명자는 지갑 하나, 명령 compute budget 둘 → `createAccountWithSeed`(`base`·`source` = 지갑 주소, `seed` "nonce/0", space 80, lamports 535600, owner System Program) → `initializeNonce`(`nonceAuthority` = 지갑 주소) → 같은 둘을 `seed` "nonce/1"로. 새 계정 `GVX6RajBfQwPojWqwZ3XGisquNTA5k1HrgdZrpcpt8TU`·`6TdhEL5KJnQq3PFZMHfjhu7AVovszZYiMMGSwvRrA5PS`, 각 535600 lamports(그때 `getMinimumBalanceForRentExemption(80)` 응답과 같음), `getAccountInfo` `authority` = 지갑 주소 `6PNYS8HT…`. 지갑 SOL 48412491 → 47336192(−1076299 = 535600 × 2 + 수수료 5099). |
| R12 | (durable nonce 4건 동시, 계정 2개) `POST` 4건 모두 200. 2건은 응답 `status` `Broadcasted` → `Confirmed`(`402` hash `3Gnx7HQahocBytb47DJnGznnTRsx92yBGcxPRJ12hnVFy8AkcKNK8rKvWk3AkFjR3rFSfkgDZLTpBScTFoLh6Djj` slot 531435168 nonce 계정 `6TdhEL5K…`, `403` hash `esV1LbuCSiGqTgEPse15hcoRfvcq3ivBtqRDK1VBp6y4W9cRKKmdpbwKF4w9Va772JABAvKPpH7ZdC9CycKpFhk` slot 531435165 nonce 계정 `GVX6RajB…`), `fee` "5061". 2건(`401`·`404`)은 응답 `status` `Failed`, `reason` "all nonce accounts for wallet 6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg are currently reserved — wait for one to be released or create more", `txHash` 없음. 성공한 거래의 체인 명령은 `advanceNonce`(`nonceAuthority` = 지갑 주소) → compute budget 둘 → `transferChecked`, 서명자는 지갑 하나. 조회 응답 `details.lifetime` {"nonce": "5ntAPNxesNG8D1S6vS2hHT2XVV8Rzzzt7ENKGXQDGjqn"}, `details.instructions` 첫 줄에 `advanceNonce`의 `nonceAccount`가 있었다. |
| R13 | (끝난 뒤 durable nonce 2건 동시) 2건 모두 200 `Broadcasted` → `Confirmed`. `501` nonce 계정 `GVX6RajB…`(slot 531435262), `502` nonce 계정 `6TdhEL5K…`(slot 531435264). |
| R14 | (풀리는 시점) 동시 2건(`601`·`602`) 200 `Broadcasted`(`dateBroadcasted` 05:18:36.003Z·36.412Z). 직후 보낸 `603`은 200 `Failed`(`dateRequested` 05:18:36.852Z, `reason` R12와 같은 "all nonce accounts … are currently reserved …") — 그 응답 직후 조회한 앞 2건은 둘 다 `Broadcasted`였다. 앞 2건이 `Confirmed`(`dateConfirmed` 05:18:36.000Z, 조회로는 +4.6초·+5.7초에 확인)인 것을 본 직후 보낸 `604`(`dateRequested` 05:18:40.966Z)는 200 `Broadcasted` → `Confirmed`(nonce 계정 `GVX6RajB…`, slot 531435332). `603`은 나중에 다시 조회해도 `Failed`·`txHash` 없음. |
| R15 | (Dfns abort·cancel·speed-up, 송금 `xfr-01k9f-684bj-e9jo2c65c07sgnjj`) `POST` 응답이 이미 `Broadcasted`였다. abort: `Broadcasted`일 때 400 {"error": {"id": "3561479649091092618", "status": 400, "message": "Transfer can only be aborted when in 'Executing' status. Current status: Broadcasted"}}(다른 다섯 응답도 같은 모양, `id`만 다름), `Confirmed` 뒤 400 "… Current status: Confirmed". cancel: 두 번 모두 400 "SolanaDevnet does not support transfer cancellation". speed-up: 두 번 모두 400 "SolanaDevnet does not support transfer speed up". 송금은 `Confirmed`(hash `31ScoHfccjAdtPbsS9HfbBTg3yx8DMR584mSxsQaduXgui9LNts86bBCpJDmeoKuoVkU3UUu3zkR8oo7u8QUBhgz`). |
| R16 | (Broadcast API, 유효 높이를 20블록 지난 blockhash) 제출 직전 `isBlockhashValid` false. `POST` 200, 응답 `status` `Failed`, `reason` "Transaction simulation failed", `txHash`·`dateBroadcasted` 없음(`tx-01k9f-6b5cr-e8sa9d2mf401t841`). 8분 뒤 다시 조회해도 같았다. |
| R17 | (Broadcast API, 만료 가까운 blockhash — 아래 표) 제출 직전 남은 블록이 18 이상이던 4건은 `Broadcasted` → `Confirmed`, 13 이하이던 6건(R16 포함)은 `POST` 응답에서 바로 `Failed`("Transaction simulation failed", `txHash` 없음)였다. `Broadcasted`로 나간 뒤 체인에 안 들어간 건은 나오지 않았다. `Failed` 6건은 나중에 다시 조회해도 `Failed`·`txHash` 없음이었고, 지갑 SOL은 들어간 4건의 수수료(5000씩)만 줄었다(R20). |
| R18 | (Fireblocks program call, `useDurableNonce` false) `POST` 200 `SUBMITTED` → `PENDING_ENRICHMENT` → `BLOCKED`/`BLOCKED_BY_POLICY`(`1a25fb7a-2d1d-4abb-b22a-ce83868e3fac`, `txHash` 빈 값). 만료된 blockhash는 넣어 보지 않았다. |
| R19 | (`BROADCASTING`으로 보인 거래의 hash로 `replaceTxByHash`) 첫 송금 `2f118c8c-…`이 `BROADCASTING`/`QUEUED_FOR_BROADCAST`·hash `g1sxLYSB5BV4mzg6c3pYy47EC2C3FWawDsqpfF2fBCavGYu5BAfXsAJiEEijjhg8QSK7gm5B2L6JKRxAP5Yr7A9`로 보인 +6.0초에 둘째 `POST`를 보냈고 +7.0초에 200 {"id": "34bd81c7-174d-4338-b246-0b1bfef36d2f", "status": "SUBMITTED"}를 받았다(직후 조회한 첫 송금은 `COMPLETED`). 둘 다 `COMPLETED`/`CONFIRMED`: 첫 송금 slot 531437530(nonce 계정 `D8Nsbq3SqpawPNHMcaQiDHsiU3qC8AjzVYYDruM7XUwF`), 둘째 hash `4oBvWtcSxPCd2BMP2rhGEsQS3kP6BbGymkcNMh6LmdgvYkzXosarqiRWKJJ2pjqHZXdCXaDszYoJJLC2eqiSrfBE` slot 531437552(nonce 계정 `84ifoZf6PyqzVgQSKa4SLkkGDez9HPdubid5XdkBFfAk`), 둘째 송금의 조회 응답에 `replacedTxHash` = 첫 hash(`POST` 200 응답은 `id`·`status`뿐). USDC 0.004001이 두 번 나갔다. 앞뒤 시각: 첫 거래 체인 `blockTime` 05:27:31Z, 둘째 `POST`를 보낸 때 05:27:31.393Z(응답 05:27:32.350Z), 둘째 `createdAt` 05:27:32.119Z, 첫 송금 `lastUpdated`(`COMPLETED`) 05:27:32.357Z — 첫 거래의 체인 `blockTime`과 둘째 `POST`를 보낸 때가 같은 초여서, 요청 때 첫 거래가 블록에 들어가 있었는지는 가를 수 없다. 블록에 들어가기 전인 것이 확인된 거래에 보낸 `replaceTxByHash`는 보지 못했다. |
| R20 | 끝 잔고(체인): vault 23 SOL 6936738629(−140276 = 10026 × 3 + 10018 × 11)·USDC 19961463(−22037 = 들어간 송금 14건 합), Dfns 지갑 SOL 47275720(−1182176 = 5045 × 10 + 5061 × 7 + 1076299 + 5000 × 4)·USDC 25193(+22037 − 5844), 받는 주소 USDC 6844(+5844 = 들어간 송금 17건 합). Dfns nonce 계정 둘은 535600 lamports 그대로, `authority` = 지갑 주소, `getSignaturesForAddress`는 `GVX6RajB…` 5건(만들기 1 + 송금 4)·`6TdhEL5K…` 4건(만들기 1 + 송금 3). 취소된 Fireblocks 2건·`BLOCKED` 1건, `Failed`였던 Dfns 송금 4건·거래 6건은 다시 조회해도 그대로였다. |
| R21 | (R3·R4·R5·R6 ③④·R19 모아 봄) 이날 Fireblocks가 낸 거래 14건의 nonce 계정은 14개가 모두 달랐고 R1의 8개와도 겹치지 않았다. `nonceAuthority`는 R1의 8건과 이 14건, 22건 모두 `EXGQ1oMJ…`다. |
| R22 | Fireblocks 거래 조회 응답(`GET /v1/transactions/{id}`)에는 nonce 계정을 알려 주는 칸이 없었다(`blockInfo`는 `blockHeight`·`blockHash`). nonce 계정은 체인 거래에서만 읽었다. |

R17의 건별 값(남은 블록 = `lastValidBlockHeight` − `getBlockHeight`(confirmed), `isBlockhashValid`는 processed 기준, blockhash를 받은 때부터 제출 직전까지 10건에서 devnet 블록 높이는 7.9~41.0초에 28~170 올랐다):

| 제출 직전 남은 블록 | `isBlockhashValid` | `POST` 응답 | 응답 뒤 남은 블록 | 끝 상태 |
|---|---|---|---|---|
| 120 | true | `Broadcasted` | 110 | `Confirmed` `wEaqokqbhNYuN2LK593rPmWkWgBDzLeEtSeftufFMjC98aHmTLHCxX1UUiew4ZwpYPodXytnFkaUg4rWMx9kKe9`(slot 531435927) |
| 28 | true | `Broadcasted` | 18 | `Confirmed` `1BZfh1nt4VKenM3BWGbsCpvHp5PkQpn5CYA2RbtAKu9trStGbUvQBwSUTMa3dg3XZLzyyfv44YBMrC6NaT2puUk`(slot 531436956) |
| 22 | true | `Broadcasted` | 13 | `Confirmed` `4mdG7Ss7seXU4jiJXDseFvnenSgE9xLpsTsuk7sg46su66yoQFCLMk61kt913paV6j5fGRD6p2MFqf6P2GsmsjYF`(slot 531437118) |
| 18 | true | `Broadcasted` | 10 | `Confirmed` `4JX3vXR3zY2A5PnZEQgp3TsRvorc8doJcjfmeiwtLUdueV7UqFd2FwsHiWSYuAL6DB41ZKNoFbhbxHS1Sp5VLwgf`(slot 531437288) |
| 13 | true | `Failed` "Transaction simulation failed" | 2 | `Failed`, `txHash` 없음(`tx-01k9f-6fm4g-e1ka10023tndfrag`) |
| 9 | true | `Failed` 같은 `reason` | 1 | `Failed`, `txHash` 없음(`tx-01k9f-6gqsn-esio9u1c2sp2o7c9`) |
| 6 | true | `Failed` 같은 `reason` | −2 | `Failed`, `txHash` 없음(`tx-01k9f-6i20u-e16a03uv4oief1pl`) |
| 2 | false | `Failed` 같은 `reason` | −6 | `Failed`, `txHash` 없음(`tx-01k9f-6d2fc-eb1p11431um6ekto`) |
| 0 | false | `Failed` 같은 `reason` | −7 | `Failed`, `txHash` 없음(`tx-01k9f-6eai4-et0qpp8677grbngs`) |
| −20 | false | `Failed` 같은 `reason` | −30 | `Failed`, `txHash` 없음(R16) |

- Dfns 응답의 `dateConfirmed`는 초 단위 값이고 같은 응답의 `dateBroadcasted`보다 앞인 건이 있다(값 그대로 옮김).
- Dfns `POST` 응답은 blockhash·durable nonce 송금 모두 받자마자 `Broadcasted` 또는 `Failed`였다. `Pending`·`Executing` 응답은 이번(2026-12-10 시험)에 보지 못했다.

## 하지 못한 시험

- Fireblocks에서 서명을 90초 넘게 묶어 둔 뒤 내보내기: 묶어 둘 방법으로 찾은 것은 Fireblocks의 승인·서명 대기뿐이고 정책이 있어야 해서 하지 않았다(정책을 만들지 않음). 그래서 Fireblocks durable nonce 송금이 오래 묶였을 때의 끝 상태는 보지 못했다. Dfns 쪽은 아래 "승인 정책으로 서명을 묶은 시험(2026-12-11)" 절에서 했다.
- `Broadcasted`(Fireblocks `BROADCASTING`)로 나간 뒤 체인에 들어가지 못한 거래: API로 만들 방법을 찾지 못했다(R17에서 나오지 않음).
- Fireblocks에서 blockhash 거래(`PROGRAM_CALL` + `useDurableNonce` false)와 그 만료: `BLOCKED`/`BLOCKED_BY_POLICY`로 끝났다(R18). 정책 규칙은 조회하지 않았다.
- Fireblocks "parallel processing" 설정을 켜고 끈 차이: 설정 위치를 문서에서 찾지 못했고 workspace 설정을 바꾸지 않았다. 이번 값은 지금 설정 그대로의 관찰이다.
- Dfns abort가 받아들여지는 경우(`Executing`)와 그때 nonce 계정이 풀리는지: `POST` 응답이 늘 `Broadcasted`여서 `Executing`인 송금을 얻지 못했다(2026-12-10 시험).
- Fireblocks에서 블록에 들어가기 전인 것이 확인된 Solana 거래에 `replaceTxByHash`: R19는 요청과 첫 거래의 `blockTime`이 같은 초라 가를 수 없었다.
- Fireblocks 취소 뒤 nonce 계정 상태: 취소된 거래에 체인 hash가 없고 응답에 nonce 계정 칸이 없어 보지 못했다(R6).
- Dfns durable nonce 송금에 abort·cancel·speed-up: blockhash 송금에만 했다(R15).
- Dfns `nonceAuthority`를 다른 지갑으로 준 nonce 계정, Dfns Fee Sponsor와 `useDurableNonce`를 함께 쓰기, 두 벤더 모두 동시 7건 이상, 메인넷은 보지 않았다.

## 만든 벤더 자원·끝 잔고

- Dfns 지갑 `wa-7n8se-tdcek-6d1argutfjv1duk9`의 nonce 계정 둘: `GVX6RajBfQwPojWqwZ3XGisquNTA5k1HrgdZrpcpt8TU`·`6TdhEL5KJnQq3PFZMHfjhu7AVovszZYiMMGSwvRrA5PS`(각 535600 lamports, 그대로 둠).
- 새 지갑·vault·정책은 만들지 않았다(2026-12-10 시험). Fireblocks workspace 설정은 바꾸지 않았다.
- 끝 잔고는 R20.

## 승인 정책으로 서명을 묶은 시험(2026-12-11)

> 사용자 지시(2026-12-11, Dfns 승인 정책 쪽만·시험 지갑에만·Dfns sandbox 호출)로 돌렸다. Dfns 승인 정책으로 Solana 송금을 `Pending`에 묶어 두었다가 승인·거절했을 때 Dfns와 체인이 낸 값을 적는다. Fireblocks는 하지 않았다.
> 실행: 저장소 밖 스크립트(`nonce/p0_pre.py`·`p1_bh.py`·`p2_dn.py`·`p3_rej.py`·`p1b_fin.py`·`p4_clean.py`, 공통 `nonce/pc.py`). 벤더 호출 2026-12-11 01:03:41Z~01:23:46Z. 환경은 위와 같다(Dfns SaaS sandbox, SolanaDevnet, 체인 읽기 `https://api.devnet.solana.com`).
> 지갑: Dfns `wa-7n8se-tdcek-6d1argutfjv1duk9`(주소 `6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg`), nonce 계정은 위 R11의 둘. 받는 주소는 위 시험과 같은 Dfns 지갑 주소 `6ZHpjhM9yir9TvSG54w7J5sFxQ5evpT8TCHPJSQJEgBw`(USDC ATA 있음). 금액은 USDC 최소 단위.
> 관찰은 이 org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261211T010341Z-nonce-pol-0-pre` ~ `20261211T012328Z-nonce-pol-clean`(이름에 `nonce-pol-`이 든 8개). 저장소 밖이라 커밋하지 않는다.
> 근거: DFNS-TX-33(R24, 보조 R23·R30)·DFNS-TX-34(R26, 보조 R25)·DFNS-TX-35(R29, 보조 R32)·DFNS-TX-36(R27, 보조 R28·R32)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

### 조사(호출 전)

| 항목 | 문서 문구 | 출처(접속일) |
|---|---|---|
| 송금이 서명 전에 기다리는 경우 | "A transfer can involve asynchronous steps, in this order of execution, and each can take far longer than the \~90-second window: 1. **Policy review.** A transfer that triggers an approval policy waits for reviewers before it is signed and broadcast. … 2. **Offline signing.** A wallet on the Offline Signer key store signs out-of-band, so the wait before broadcast is unbounded." 정책 없이 Transfer API 송금을 묶어 두는 방법은 Offline Signer key store 말고는 문서에서 찾지 못했다. 시험 지갑의 key store 종류는 이 시험에서 조회하지 않았다(T19 지갑 조회 응답에는 `signingKey.storeId`만 있었다). | https://docs.dfns.co/guides/solana-durable-nonces (2026-12-10) |
| blockhash와 승인 | "Solana transactions require a **recent blockhash**, which stays valid for about 150 blocks (roughly 90 seconds). This short window can cause issues when: Policies require approval before broadcast … If the blockhash expires before broadcast, the transaction will fail." "For transactions that need more time (such as those requiring policy approval), use a durable nonce account." | https://docs.dfns.co/networks/solana (2026-12-10) |
| 정책이 서명에 걸리는 때 | "Policies are evaluated before the requested action is executed. For `Wallets:Sign` policies, this means before the MPC signing ceremony begins." | https://docs.dfns.co/api-reference/policies (2026-12-11) |
| 정책 범위 | `filters.walletId.in`: "List of wallet IDs (up to 100). If the activity is from a wallet within one of these IDs, the policy applies to this wallet." | https://docs.dfns.co/api-reference/policies (2026-12-11) |
| 승인·거절 | `POST /v2/policy-approvals/{approvalId}/decisions`. "A rejection from any user of any groups immediately rejects an activity." `initiatorCanApprove` "defaults to `false`", `serviceAccountsCanApprove` "Requires activation by DFNS staff on your tenant". | https://docs.dfns.co/api-reference/policies/create-approval-decision · https://docs.dfns.co/api-reference/policy-approvals · https://docs.dfns.co/api-reference/policies (2026-12-11) |
| 정책 지우기 | `DELETE /v2/policies/{policyId}`: "The policy is archived, not erased: its status becomes `Archived`, it stops applying to new activities, and it can still be read with Get Policy." | https://docs.dfns.co/api-reference/policies/delete-policy (2026-12-11) |
| 송금 상태 | `Pending` "Transaction created, awaiting policy approval", `Rejected` "Blocked by policy or approval rejected". | https://docs.dfns.co/guides/developers/transaction-monitoring (2026-12-10) |

### 실행

| # | 한 일 | 결과 |
|---|---|---|
| T19 | (읽기만) 정책 목록, 시험 지갑 태그, 승인 대기 목록, 지갑 잔고, nonce 계정 둘 | 정책 15개 가운데 `Active`는 `Registry:Addresses:Modify` 하나, `Wallets:Sign` 14개는 모두 `Archived`. 지갑 태그 `[]`, 승인 대기 0건. SOL 47275720 lamports, USDC 25193 |
| T20 | 정책 만들기(`POST /v2/policies`): `Wallets:Sign`, `AlwaysTrigger`, `RequestApproval`(승인 그룹 quorum 1, 승인자 = 이 세션의 서비스 계정 하나, `initiatorCanApprove` true, `serviceAccountsCanApprove` true, `autoRejectTimeout` 30), `filters` {"walletId": {"in": ["wa-7n8se-tdcek-6d1argutfjv1duk9"]}} | HTTP 200, `Active`, `plc-01k9h-a44o0-e469d9edbda3vkdf`(01:05:18.596Z) |
| T21 | blockhash 송금(`useDurableNonce` 없음, amount 801) → 125초 기다림(15초마다 조회) → `Approved` 결정 | R23·R24 |
| T22 | durable nonce 송금 셋(`useDurableNonce` true, amount 811·812·813, 1.2~1.4초 사이를 두고) → 125초 기다림 → 둘째·셋째에 `Approved` → 둘이 `Confirmed`가 된 뒤 첫째에 `Approved` | R25·R26 |
| T23 | durable nonce 송금 하나(amount 821) → 20초 기다림 → `Denied` 결정 | R27 |
| T24 | durable nonce 송금 둘(amount 822·823) → 둘에 같은 때 `Approved` | R28 |
| T25 | durable nonce 송금 셋(amount 824·825·826) → 셋에 같은 때 `Approved` | R29 |
| T26 | blockhash 송금(amount 831) → 605초 기다림 → `Approved` 결정 | R30 |
| T27 | 정책 지우기(`DELETE /v2/policies/{policyId}`) → 정책·정책 목록 조회 → 정책 없이 blockhash 송금 하나(amount 841) → 지갑 태그·승인 대기 목록·nonce 계정·잔고 | R31·R32 |

### 결과

| # | 벤더·체인이 낸 값 |
|---|---|
| R23 | (blockhash 송금, 승인 대기) `POST` 200, `status` `Pending`, `approvalId` `ap-01k9h-a4dj7-eusrsjok2ufh0cvd`, `txHash`·`details` 칸 없음(`dateRequested` 01:05:27.604Z). 승인 객체 `Pending`, `decisions` [], `expirationDate` 01:35:27.638Z, `policyEvaluations` [{`policyId` 이 정책, `triggered` true, `reason` "Rule always triggered.", `context` {}}]. 125초 동안 조회한 상태는 `Pending` 그대로였다. 요청 직전부터 승인 직전까지 devnet 블록 높이는 518760307 → 518760831(+524, 127.9초). 요청 직전에 받은 최신 blockhash의 `lastValidBlockHeight`는 518760457이었다. |
| R24 | (blockhash 송금, 128초 뒤 승인) 결정 `POST` 200(01:07:35.272Z에 보냄, 응답의 승인 객체 `Approved`). 송금은 `Executing` → `Broadcasted` → `Confirmed`, `fee` 5045, `datePolicyResolved` 01:07:35.638Z, `dateBroadcasted` 01:07:36.587Z, `reason` 없음. txHash `54T2cAQTShhQjdDaoSpWwxRfysNi2qMxRZdVdtZwM4cpdAkrFsRL6jwMLgS8swMrgz6YxevXqzFo7KGiZK18SMsD`(slot 531732832, `blockTime` 01:07:36Z, `err` null, 서명자는 지갑 하나, `advanceNonce` 없음). 체인 거래의 `recentBlockhash` `PnBNkq1uBBfqSd9ktXabzKpRo6TmHurS3c7NDAvWyAE`(조회 응답 `details.lifetime.blockhash`도 같은 값)는 slot 531732825 블록의 blockhash다(블록 높이 518760839, `blockTime` 01:07:35Z, 거래가 들어간 slot의 7 slot 앞) — 승인 직전에 조회한 블록 높이 518760831보다 8 높다. 20초 뒤 다시 조회해도 `Confirmed` 그대로였고, 지갑 주소의 최근 서명 목록에 새 거래는 이것 하나였다. 지갑 USDC 25193 → 24392(−801), 받는 주소 6844 → 7645. |
| R25 | (durable nonce 송금 셋, 승인 대기 — nonce 계정은 둘) 셋 모두 `POST` 200 `Pending`(`dateRequested` 01:08:31.325Z·01:08:32.542Z·01:08:33.920Z), 거절 없음. 125초 동안 셋 다 `Pending` 그대로였다. nonce 계정 둘의 체인 nonce 값은 요청 전과 승인 직전이 같았다(`GVX6…` `6EZ6J25GxWt23rXAbhQQ8iqET5vUiKwz8HnDUxRojcDK`, `6Tdh…` `AD3zdDMfhaSpySviBfBWHrfq3fShpJM25KWBLRDpiNxe`). 요청 직전부터 승인 직전까지 블록 높이 +537. |
| R26 | (durable nonce 송금, 승인) 둘째·셋째 결정 200(승인 객체 `dateResolved` 01:10:43.415Z·01:10:44.667Z) → 둘째 `Confirmed`: hash `364fBGJx9BHiMrsWh9GR15syhSj3YnsMdbBJiubfmQZEap6cvU5kxUY9oCSsQfMJzVhtNn45HGSJqAvvhsG35ziM`, slot 531733623, nonce 계정 `GVX6RajBfQwPojWqwZ3XGisquNTA5k1HrgdZrpcpt8TU`. 셋째 `Confirmed`: hash `3M8BEC59C6Rmhwdos6ay54WgGxq1UBtWTZinHQWqJ7qPpdtyBs8oZW169vZ8JmMJuvX3H5uJUuaVe8b8LeZYvTsE`, slot 531733626, nonce 계정 `6TdhEL5KJnQq3PFZMHfjhu7AVovszZYiMMGSwvRrA5PS`. 둘 다 `fee` 5061, 첫 명령 `advanceNonce`(`nonceAuthority` = 지갑), 체인 `recentBlockhash`는 R25의 nonce 값. 그 뒤(01:10:53Z) 첫째는 `Pending` 그대로였다. 첫째 결정 200(`dateResolved` 01:10:55.141Z) → `Executing` → `Broadcasted` → `Confirmed`: hash `3GbRgZBXKDsF8FBgTP372jmZamdJr7kHLU5P6D29awFo87BaLx4FTd9PDSksTowDDJdUccYANHHuRboZi2a8v1Nq`, slot 531733672, `fee` 5061, nonce 계정 `GVX6RajBfQwPojWqwZ3XGisquNTA5k1HrgdZrpcpt8TU`, `recentBlockhash`(`details.lifetime.nonce`) `DHNJSUxiYMNwfcbRH3eoBYKGJCQGN9egAFBsm9vDt7F6` — 둘째 거래 뒤(01:10:54Z) 그 계정에서 조회한 nonce 값과 같다. 첫째는 요청(`dateRequested`)부터 `datePolicyResolved`(01:10:55.185Z)까지 143.9초였다. 15초 뒤 다시 조회해도 셋 다 `Confirmed` 그대로. |
| R27 | (거절) amount 821 송금(`xfr-01k9h-afolq-ev9qi2dcg86lalge`) `Pending` → `Denied` 결정 200(01:12:01.016Z에 보냄) → 송금 `Rejected`, `reason` "blocked by policy", `txHash` 없음, `datePolicyResolved` 01:12:01.333Z. 승인 객체 `Denied`(`decisions` = 이 서비스 계정 `Denied` 하나, `dateResolved` 01:12:01.295Z). nonce 계정 둘의 체인 nonce 값은 거절 앞뒤가 같았다. 40초쯤 뒤 다시 조회해도 `Rejected` 그대로. |
| R28 | (거절 뒤 durable nonce 송금 둘) 둘 다 `Pending` → 결정 200 둘 → 둘 다 `Confirmed`, `fee` 5061. amount 822: hash `5KEjA9N2wjK3rFyDZUBaKsfhb2CBUDUq7VaHPYkHrUpQZNeU5YRu3sspxcgW4ybXFjwGm5aN1f319hcmv6uTviAR`, slot 531733971, nonce 계정 `6Tdh…`. amount 823: hash `3XQo96DKoo2tShABa2fF5qhgVmUeqiQegNfKBSmZJn9iN6hVb8phv2uWLp67hqGAhkNnNr54i3iXuVhpezgaJ9Ti`, slot 531733970, nonce 계정 `GVX6…`. |
| R29 | (durable nonce 송금 셋을 같은 때 승인 — nonce 계정은 둘) 셋 모두 `Pending` → 결정 200 셋(승인 객체 `dateResolved` 01:12:20.368Z·01:12:20.242Z·01:12:20.392Z) → 셋 다 `Executing`으로 보인 뒤, amount 824·825는 `Confirmed`(`fee` 5061, hash `5PnMQ5oeaZUGwYF7fUTTfgHJHPwisEXdjrUPJrRkiFhAKFK7xWmieWoTL5MiVSWDAUi95XbQbVmVSt4MNkMRWMVQ`·`5dLrboQqmeGTv75m5RqKmfz1JvVEQhZDZLGKAgzZ5nEmqZt4WQAGtDgsvshAwtEDz36pTeik94k6Kk1Uy4yqadgt`, 둘 다 slot 531734024, nonce 계정 `6Tdh…`·`GVX6…`), amount 826(`xfr-01k9h-agv60-epr83crf5f2sdf3j`, 승인 `ap-01k9h-agv74-ehta48dss9ts4cj5`)은 `Failed` — `reason` "all nonce accounts for wallet 6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg are currently reserved — wait for one to be released or create more", `txHash` 없음, 응답에 `debugTrace` {"pool": 2, "network": "SolanaDevnet", "authority": "6PNYS8HTqtQXA2nM7Fzc2Q3uarJQXEvsvcQpZDaruzUg"}. 이 건의 승인 객체는 `Approved` 그대로다. 25초쯤 뒤 다시 조회해도 `Failed` 그대로였고 체인에 나가지 않았다(R32). |
| R30 | (blockhash 송금, 10분 뒤 승인) `POST` 200 `Pending`(`dateRequested` 01:12:56.500Z, 승인 객체 `expirationDate` 01:42:56.520Z). 605초 동안 `Pending` 그대로. 요청 직전부터 승인 직전까지 블록 높이 518762151 → 518764660(+2509, 608.5초), 요청 직전 최신 blockhash의 `lastValidBlockHeight`는 518762299였다. 결정 `POST` 200(01:23:06.092Z에 보냄, 승인 객체 `dateResolved` 01:23:07.297Z). 끝 상태(01:23:19Z 조회) `Confirmed`, `fee` 5045, `datePolicyResolved` 01:23:07.341Z, `dateBroadcasted` 01:23:08.326Z, `reason` 없음. txHash `3FFdf9JDkcTGPP6aRRpesNKUfNJBs9Lob5LDXmrwqpJYkALq8HKhKsjSzFcXv7zh9jHg3q3bYK9TaQkWL6bokHAa`(slot 531736713, `blockTime` 01:23:08Z, `err` null, `advanceNonce` 없음). `recentBlockhash` `5XNkWskmLN3JYgtSPqoHKYfzBV34NfUa7o7MdiiaTtSc`는 slot 531736707 블록의 blockhash다(블록 높이 518764678, `blockTime` 01:23:06Z, 거래가 들어간 slot의 6 slot 앞) — 승인 직전에 조회한 블록 높이 518764660보다 18 높다. 지갑 주소의 최근 서명 목록에 새 거래는 이것 하나였다. 승인 뒤 `Executing`·`Broadcasted`를 거쳤는지는 조회하지 못했다(시험 스크립트의 추적 한도가 요청 때부터 세어 승인 뒤 추적이 돌지 않았다). |
| R31 | (정책 지우기) 지우기 전 정책 `Active`, 승인 대기 0건. `DELETE` 200, 응답 `status` `Archived`(`dateUpdated` 01:23:31.868Z), 다시 조회해도 `Archived`. 정책 목록의 `Active`는 `Registry:Addresses:Modify` 하나(T19와 같음), 전체 16개(T19의 15개 + 이 정책). 그 뒤 blockhash 송금(amount 841)은 `POST` 응답부터 `Broadcasted`(`approvalId` 없음) → `Confirmed`, `fee` 5045, hash `61NePGbMnojPkAQ6ncfiTrCQKvkD2yFXjb5SgZxeh2uFj5DdTigM3YcZ3nvsNim25RZN4jmQNHfY1kMGG6FGePpK`, slot 531736842. 지갑 태그 `[]`(T19와 같음, 시험이 바꾸지 않음), 승인 대기 0건. |
| R32 | 끝 잔고(Dfns 지갑 자산 조회·체인): 지갑 SOL 47275720 → 47225158(−50562 = 5045 × 3 + 5061 × 7), USDC 25193 → 16990(−8203 = 801 + 811 + 812 + 813 + 822 + 823 + 824 + 825 + 831 + 841), 받는 주소 USDC 6844 → 15047(+8203). `Rejected`(821)·`Failed`(826) 건의 금액은 나가지 않았다. nonce 계정 둘은 535600 lamports씩 그대로다. |

덧붙임(받은 값에서 바로 읽히는 것만):

- `Pending`인 동안 송금 조회 응답에는 `txHash`·`details`가 없었다. `datePolicyResolved`는 `Executing` 응답부터 있었고, `details.lifetime`(`blockhash` 또는 `nonce`)은 `Broadcasted` 응답부터 있었다(amount 825는 `txHash`가 없는 `Executing` 응답에 이미 `details.lifetime.nonce`가 있었다). `Rejected`·`Failed` 응답에는 `datePolicyResolved`만 있고 `details`가 없었다.
- `datePolicyResolved`부터 `dateBroadcasted`까지는 아홉 건(R24·R26·R28·R29·R30의 `Confirmed` 건)에서 0.58~1.32초였다.
- durable nonce 송금 셋이 `Pending`인 동안 `POST`에서 "currently reserved" 거절은 없었고(R25), 승인된 뒤에 그 문구로 `Failed`가 된 건이 하나 있었다(R29).

### 하지 못한 것

- 승인 뒤 서명·broadcast 사이에 blockhash가 만료된 경우: 나오지 않았다(blockhash 두 건의 `datePolicyResolved`부터 `dateBroadcasted`까지 0.95초·0.99초).
- Broadcast API(`kind` `Transaction`, blockhash가 이미 든 거래 hex)를 승인 대기로 묶은 경우: 지시 범위가 Transfer API 송금이라 하지 않았다.
- `autoRejectTimeout`(30분)이 지나 저절로 거절되는 경우, 10분보다 긴 대기, 사람 승인자·승인 그룹 여럿: 하지 않았다.
- `Pending`·`Executing`인 송금에 abort: 하지 않았다.
- Offline Signer key store 지갑의 서명 대기: 하지 않았다(시험 지갑의 key store 종류는 조회하지 않았고, 정책 없이 보낸 송금은 `POST` 응답부터 `Broadcasted`였다 — R31).
- R29의 `Failed` 건을 같은 승인으로 다시 내보내는 방법이 있는지: 문서에서 찾지 못했고 시험하지 않았다.
- Fireblocks 쪽 승인 대기: 지시대로 하지 않았다.

### 만들고 지운 정책·끝 상태

- 정책 `plc-01k9h-a44o0-e469d9edbda3vkdf`(이름 `nonce-pol-test 20261211T010516Z`): 01:05:18.596Z에 만들어 01:23:31.868Z에 지웠다(`Archived`, R31). 범위는 `filters.walletId.in` = 시험 지갑 하나였다.
- 지갑 태그·다른 정책·권한은 바꾸지 않았다. 새 지갑·nonce 계정은 만들지 않았다.
- `Archived` 정책과 승인 기록 11개(`Approved` 10·`Denied` 1), 송금 기록 12개는 org에 남는다.
- 끝 잔고는 R32.
