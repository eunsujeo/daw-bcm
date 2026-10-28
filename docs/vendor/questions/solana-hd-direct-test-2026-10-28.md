# 기록 — 직접 시험: Solana 주소 미리 생성(Dfns ed25519 HD·Fireblocks bulk vault, 2026-10-28)

> Solana는 지금 범위 밖이지만 주소 미리 생성을 미리 검토하려고 사용자 지시(2026-10-28 '테스트를 지금 해보는게 좋아요')로 돌렸다. 지갑·주소 생성만 봤고 송금·입금은 하지 않았다.
> 실행: 저장소 밖 스크립트(`solhd.py`·`fbsol.py`, 벤더 REST를 직접 부름). 실행자는 조율 세션이다. Dfns 2026-10-28T03:14:47Z~03:15:01Z, Fireblocks 03:15:42Z~03:15:48Z.
> 환경: Dfns **SaaS sandbox**(SolanaDevnet, 대조로 EthereumSepolia) · Fireblocks **테스트넷 workspace**(API 환경 US).
> 관찰은 이 org·workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). Dfns 온프렘 release·HSM 키 저장소는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/solana-hd-2026-10-28/`(`dfns-solana.log`·`fb-solana.log`). 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 키·지갑·vault id와 주소를 옮기지 않았다.
> 근거: DFNS-WALLET-20(R1, 보조 R2)·DFNS-WALLET-21(R3)·FB-VAULT-16(R4)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| S1 | Dfns `POST /keys` {scheme `EdDSA`, curve `ed25519`, masterKey true}, 이어 `GET /keys/{id}` | 200(R1) |
| S2 | `POST /wallets` {network `SolanaDevnet`, signingKey.deriveFrom {keyId 마스터, path `m/0`}} | 200(R1) |
| S3 | S2와 같고 path `m/1'` | 400(R2) |
| S4 | `POST /keys` {EdDSA, ed25519, deriveFrom {keyId 마스터, path `m/2`}} → 그 키 id로 `POST /wallets` {SolanaDevnet, signingKey.id} | 200·200(R1) |
| S5 | `POST /wallets` {SolanaDevnet, signingKey.deriveFrom {keyId 마스터}} — 경로 생략 | 200(R1) |
| S6 | S2와 같은 요청(path `m/0` 다시) | 400(R2) |
| S7 | S2의 파생 키 id로 `POST /wallets` {network `EthereumSepolia`, signingKey.id} | 400(R3) |
| S8 | 같은 날 HD 시험의 secp256k1 마스터 키에서 `POST /wallets` {SolanaDevnet, deriveFrom path `m/2000`} | 400(R3) |
| F1 | Fireblocks `GET /v1/supported_assets`에서 Solana 테스트 기본 자산 확인 → `POST /v1/vault/accounts/bulk` {count 1, baseAssetIds [`ETH_TEST5`, `SOL_TEST`], names 1개} → 상태 조회 | 작업 시작 → `Success`(R4) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (만들기) ed25519 마스터 키가 200, status Active·masterKey true로 만들어졌다(사용자 액션 1317ms·POST 1203ms). 그 키에서 `deriveFrom`+경로 `m/0`으로 SolanaDevnet 지갑이 200으로 만들어졌고 주소는 base58 44자 모양이었다(사용자 액션 826ms·POST 758ms). 파생 키를 `GET`으로 읽으면 masterKey false, `store.derivationPath` `m/0`, `store.keyId`는 마스터 키와 같은 MPC 키 id였다. `POST /keys`로 자식 키(`m/2`)를 먼저 만들고 그 키로 지갑을 만드는 길도 됐다(키 POST 667ms·지갑 POST 419ms). 경로를 생략하면 Dfns가 `m/1147563635/1/1`로 정했다. |
| R2 | (거절) hardened 경로 `m/1'`는 400 "Request body failed validation"(`signingKey.deriveFrom.path` 형식 오류), 이미 쓴 경로 `m/0` 재요청은 400 "duplicate derivation path"(`details`에 마스터 키 id·derivationPath)였다. |
| R3 | (키 종류) ed25519 파생 키로 EthereumSepolia 지갑을 만들면 400 "key not valid for target network"이고 `details.supportedKeyFormats`가 [{protocol CGGMP24, scheme ECDSA, curve secp256k1}]이었다. secp256k1 마스터 키에서 SolanaDevnet 지갑을 파생하면 400 "master key does not match scheme or curve"였다. |
| R4 | Fireblocks 워크스페이스의 Solana 테스트 기본 자산은 `SOL_TEST` 하나였다. bulk vault 요청 {baseAssetIds [`ETH_TEST5`, `SOL_TEST`]}은 시작 응답에 {jobId, approvalRequestId null}이 왔고(POST 1172ms, HTTP 상태는 기록하지 않음), 요청 시작부터 약 5.7초 뒤 첫 상태 조회에서 `Success`였다. 만든 vault 하나에 `SOL_TEST` 주소(base58 44자 모양)와 `ETH_TEST5` 주소(0x 40자)가 함께 있었다. |

## 만든 벤더 자원

- Dfns sandbox: ed25519 마스터 키 1개, 파생 키 3개(경로 `m/0`·`m/2`·`m/1147563635/1/1`), SolanaDevnet 지갑 3개(이름 `solhd-57286-*`).
- Fireblocks 테스트넷: vault 1개(이름 `bcm-ct-solbulk-4a69f9-1`, 이 시험에서 자금을 보내지 않음·잔액 미조회).

## 남은 질문

1. 두 벤더가 Solana 입금(SOL·SPL 토큰)을 어떻게 알리는지 — 송금·입금은 보지 않았다.
2. Dfns 온프렘·HSM 키 저장소에서 ed25519 HD 파생이 같은지.
3. Fireblocks: Solana 기본 자산이 든 vault에 SPL 토큰이 토큰 지갑 없이도 잡히는지(EVM은 FB-VAULT-15).
