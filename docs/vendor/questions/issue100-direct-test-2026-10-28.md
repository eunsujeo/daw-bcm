# 기록 — 직접 시험: 네트워크별 주소 100개 준비 시간(Fireblocks·Dfns, 2026-10-28)

> 주소 재고를 채우는 시간을 네트워크·자산별로 보려고 사용자 지시(2026-10-28 'Fireblocks, DFNS 시간 체크 — 각 네트워크 100개 주소 발급, 대상 USDC ETHEREUM·BASE·SOLANA, USDT ETHEREUM·SOLANA·TRON')로 돌렸다. USDT Solana는 devnet 공식 USDT 출처를 확인하지 못해 사용자 지시로 뺐다(2026-10-28). Sepolia USDT 컨트랙트는 사용자가 정했다. 송금은 하지 않았다.
> 실행: 저장소 밖 스크립트(벤더 REST를 직접 부름). 실행자는 조율 세션이다.
> 환경: Fireblocks **테스트넷 workspace**(API 환경 US) · Dfns **SaaS sandbox**.
> 관찰은 이 workspace·org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). Dfns 온프렘 release·HSM 키 저장소는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/`의 `fb-issue100-2026-10-28/`·`fb-usdt100-2026-10-28/`·`fb-usdt-eth100-2026-10-28/`·`dfns-issue100-2026-10-28/`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 vault·키·지갑 id와 주소를 옮기지 않았다.
> 근거: FB-VAULT-20(R2, 보조 R3)·FB-ASSET-07(R4, 보조 R1)·FB-VAULT-21(R5)·DFNS-WALLET-25(R6, 보조 R8)·DFNS-WALLET-26(R7)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| P0 | Fireblocks `GET /v1/supported_assets` | 200(R1) |
| P1 | `POST /v1/vault/accounts/bulk` {count 100, baseAssetIds [`ETH_TEST5`, `BASECHAIN_ETH_TEST5`, `SOL_TEST`, `TRX_TEST`], names 100개}, Idempotency-Key — 한 번만 → 상태 조회 약 5초 간격 | 201 → `Success`(R2) |
| P2 | 토큰 wallet `POST /v1/vault/accounts/{id}/{assetId}` — USDC Ethereum·Base·Solana 각 100(동시성 5) | 모두 성공(2xx, 표본 200)(R3) |
| U1 | 테스트넷 USDT 컨트랙트 출처 찾기 | Tron Nile·Shasta faucet 페이지만 찾음(R4, 출처 URL은 아래) |
| U2 | `POST /v1/assets` {blockchainId `TRX_TEST`, Nile USDT} · {blockchainId `TRX_TEST`, Shasta USDT} | 400 · 200(R4) |
| E1 | `POST /v1/assets` {blockchainId `ETH_TEST5`, 사용자 제공 Sepolia USDT `0x80af3aed1ea1a23393e9a4c781f7e992e052821f`} | 200(R4) |
| U3·E2 | 등록한 USDT 토큰 wallet — Tron·Ethereum 각 100(동시성 5) | 모두 200(R5) |
| Q1 | Dfns `POST /wallets/bulk-create` {EthereumSepolia, count 100} → 상태 약 6초 간격 → 지갑 목록 | 200 → `Completed`(R6) |
| Q2 | Q1 지갑 100개의 signingKey.id로 `POST /wallets` {BaseSepolia, signingKey.id}(동시성 5) | 모두 200, 429 5번 뒤 재전송(R7) |
| Q3 | `POST /wallets/bulk-create` {SolanaDevnet, count 100} | 200 → `Completed`(R6) |
| Q4 | `POST /wallets/bulk-create` {TronNile, count 100} | 200 → `Completed`(R6) |
| Q4b | Q1 지갑 하나의 signingKey.id로 `POST /wallets` {TronNile, signingKey.id} — 1건 | 200(R8) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | Fireblocks 지원 자산 목록(1,064개)에 테스트넷 기본 자산 `ETH_TEST5`·`BASECHAIN_ETH_TEST5`·`SOL_TEST`·`TRX_TEST`와 USDC 토큰 `USDC_ETH_TEST5_0GER`·`USDC_BASECHAIN_ETH_TEST5_8SH8`·`SOL_USDC_JKVK`가 있었다. USDT 테스트넷 자산은 `USDT_BSC_TEST`뿐이었다. |
| R2 | bulk 시작은 HTTP 201 {jobId, approvalRequestId null}(1121ms)이었고, 7.4초 조회 `In Progress`, 15.8초 조회 `Success`였다. vault 100개에 네 기본 자산 주소가 각 100개, 빈 주소 0, `ETH_TEST5`·`BASECHAIN_ETH_TEST5` 주소 같음 100/100이었다. |
| R3 | USDC 토큰 wallet 100개씩 모두 성공(2xx, 기록한 표본은 HTTP 200)이었다. 전체 시간·호출당 중앙값: Ethereum 44.4초·1797ms, Base 45.3초·1765ms, Solana 38.4초·1514ms. 응답 주소는 그 네트워크 기본 자산 주소와 같았다(각 100/100). 429와 한도 헤더는 없었다. |
| R4 | 등록 API는 `POST /v1/assets`(SDK 34.0.0 `registerNewAsset`)다. Nile faucet 페이지(https://nileex.io/join/getJoinPage)의 USDT를 `TRX_TEST`로 등록하면 400 code 1010 "Unable to get expected metadata: decimals, name, symbol", Shasta faucet 페이지(https://shasta.tronex.io/join/getJoinPage)의 USDT(`TG3XXyExBkPp9nzdajDZsozEu4BkaSJozs`)는 200 `USDT_TRX_TEST4`("Tether USD _Tron Shasta_", decimals 6, TRC20)였다. 사용자 제공 Sepolia USDT는 200 `USDT_ETH_TEST5_7CSX`("Testnet USDT", decimals 6, ERC20, metadata scope Local)였다. Ethereum Sepolia·Solana devnet의 공식 테스트넷 USDT 출처는 찾지 못했다(없다는 확인은 아니다). faucet 페이지 확인은 실행 중 기록이며 원 로그에는 등록 요청·응답만 있다. |
| R5 | 등록한 USDT 토큰 wallet 100개씩 모두 HTTP 200이었다. Tron 39.9초·중앙값 1577.5ms, Ethereum 36.9초·중앙값 1444.5ms. 응답 주소는 그 vault의 `TRX_TEST`·`ETH_TEST5` 주소와 같았다(각 100/100). 429와 한도 헤더는 없었다. |
| R6 | Dfns bulk 100개는 모두 시작 200 `Pending`이었다. 시작 POST 응답 수신부터 첫 `Completed` 100/100 조회까지: EthereumSepolia 12.7초(마지막 `Pending` 6.8초), SolanaDevnet 11.6초(마지막 `Pending` 5.7초), TronNile 29.3초(23.4초 조회에서 `InProgress`). 시작 사용자 액션부터 주소 목록을 받기까지는 약 16.1초·14.3초·31.6초였다(완료 응답에는 주소가 없어 목록을 따로 조회). 목록은 각 1쪽(limit 100)에 100개, 다음 페이지 없음, 주소 중복 0·빈 주소 0이었다. EthereumSepolia 묶음 마스터 키는 ECDSA·secp256k1, SolanaDevnet 묶음 마스터 키는 EdDSA·ed25519였고 Solana 지갑 키 하나의 경로는 `m/1147563635/1/34`였다. Tron 주소는 `T`로 시작하는 34자였다. |
| R7 | 키 재사용 BaseSepolia 지갑 100개는 모두 200이었고 Ethereum과 같은 주소 100/100이었다. 전체 48.3초, POST 중앙값 399ms, 사용자 액션 중앙값 711.5ms였다. `x-ratelimit-remaining`이 0이 된 뒤 POST 5건이 429(Retry-After 23·22초)였고, 기다린 뒤 다시 보내 모두 성공했다. |
| R8 | EthereumSepolia bulk 지갑 하나의 signingKey.id로 만든 TronNile 지갑은 200(953ms), status Active, `T`로 시작하는 Tron 주소였다. |

## 정리 — 100개 주소를 받기까지

- Fireblocks: bulk 시작 요청 전부터 첫 `Success` 조회(응답에 주소 있음)까지 15.8초 + 토큰 wallet 100개 전체 시간.
- Dfns: bulk 시작 사용자 액션부터 주소 목록을 받기까지(+ Base는 키 재사용 100개 전체 시간).

| 대상 | Fireblocks | Dfns |
|---|---|---|
| USDC Ethereum | 약 60초 | 약 16초 |
| USDC Base | 약 61초 | 약 64초(16.1 + 키 재사용 48.3, 429 대기 포함) |
| USDC Solana | 약 54초 | 약 14초 |
| USDT Ethereum | 약 53초 | 약 16초(USDC와 같은 지갑) |
| USDT Tron | 약 56초 | 약 32초 |

## 만든 벤더 자원

- Fireblocks 테스트넷: vault 100개(이름 `bcm-ct-issue100-*`), 토큰 wallet 500개(USDC 3종·USDT 2종), 사용자 자산 2개(`USDT_TRX_TEST4`·`USDT_ETH_TEST5_7CSX`). 자금 없음.
- Dfns sandbox: 마스터 키 3개, 지갑 401개(EthereumSepolia·BaseSepolia·SolanaDevnet·TronNile 각 100, TronNile 1).

## 남은 질문

1. 등록한 테스트넷 USDT로 실제 입금이 거래 목록·웹훅에 잡히는지, scope Local 자산이 기본 자산과 같게 동작하는지.
2. 이 workspace의 `TRX_TEST`가 Shasta인지 — 등록 성공·거절과 응답 이름에서 읽은 것이며 Fireblocks 문서로 확인하지 않았다.
3. Dfns 온프렘 API 한도에서 키 재사용 시간.
