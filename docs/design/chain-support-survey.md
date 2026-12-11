# Solana·Tron·XRP Ledger — 체인 규칙과 벤더 지원 범위 (2026-12-02)

- 목적: 세 체인을 첫 배포(F1 재고 채우기)부터 넣을지 정하기 전에 사실만 모은다. 설계·추천은 쓰지 않는다.
- 결정(2026-12-02): F1은 EVM + Solana, Tron·XRPL은 나중([account.md](sequences/account.md) 5.12절 20번·5.14절).
- 확인 날짜: 표의 모든 공식 문서 링크는 2026-12-02에 열어 확인했다. 칸마다 날짜를 적는다.
- Solana 공식 문서(solana.com/docs)는 2026-12-02에 HTTP 429로 열리지 않았다. 그 페이지를 만드는 공식 저장소 `solana-foundation/solana-com`의 원문(main)을 대신 읽었다. 표의 Solana 링크는 그 원문이다.
- 벤더 근거 ID 가운데 kind가 direct-test인 것은 우리가 한 번 해 본 관찰이다. 벤더 보장이 아니고 운영 코드 근거가 될 수 없다.
- 벤더 sandbox는 이번에 부르지 않았다. 문서로 확인하지 못한 것은 "확인 못 함"으로 적고 7절에 모았다.

## 1. 한눈 표

| 항목 | Solana | Tron | XRP Ledger |
|---|---|---|---|
| 곡선 | ed25519 | secp256k1(EVM과 같음) | secp256k1 또는 ed25519 |
| 토큰을 받으려면 | 같은 mint의 토큰 계정이 있어야 함(지갑 주소로 보낼 때는 보통 ATA, 보내는 쪽이 만들어 주는 경우가 많음) | TRC-20 받기는 활성화 없이 됨, 그 주소에서 보내려면 활성화 필요 | XRP를 받아 계정이 생긴 뒤, trust line 토큰(USDC·RLUSD)은 받는 쪽이 TrustSet, MPT는 받는 쪽이 MPTokenAuthorize(allow-listing이면 발행자 승인도) |
| USDC | 발행 중(SPL Token) | 발행 중단(2024-02) | 발행 중(trust line 토큰) |
| USDT | 발행 중 | 발행 중(TRC-20) | Tether 지원 목록에 없음 |
| RLUSD | 지원 목록에 없음 | 지원 목록에 없음 | 발행 중(trust line 토큰) |
| Fireblocks 지원 | 메인넷·테스트넷, bulk vault 시험 성공 | 메인넷·Shasta, bulk vault 시험 성공 | 메인넷·테스트넷, bulk 시험 안 함, 토큰은 API 등록 불가(Support 요청) |
| Dfns 지원(SaaS 문서) | Tier-1, bulk-create 시험 성공 | Tier-1, bulk-create 시험 성공 | Tier-1, bulk-create 지원 목록에 없음 |
| Dfns 온프렘 | 회신: bulk-create 2.0.10 이상(EVM·Tron·Solana). HSM 경로 Ed25519 HD는 hardened 전용(driver 변경 기록, Thales Luna·IBM EP11). Securosys Primus 회신(2026-11-08): Solana HD를 지갑 API로 쓰려면 제품 API 수정이 먼저. 대상 HSM·번들에서 실제 bulk 동작은 확인 못 함 | 회신: bulk-create 2.0.10 이상(EVM·Tron·Solana) | 제품 소개서에 이름만 있음, 대상 release 지원 확인 없음 |

## 2. 체인 규칙

비교용 EVM(Ethereum) 줄을 각 표에 둔다.

### 2.1 키·서명, 주소 형식

| 체인 | 곡선 | 주소 형식 | EVM 키로 그 주소를 만들 수 있나 | 출처·확인 |
|---|---|---|---|---|
| EVM | secp256k1(ECDSA) | Keccak-256(공개키) 끝 20바이트, `0x` + 40자 | 같은 체인 | [ethereum.org accounts](https://ethereum.org/en/developers/docs/accounts/) 2026-12-02 |
| Solana | ed25519(주소는 Ed25519 공개키 또는 PDA) | 32바이트, base58 32~44자 | 확인 못 함 — 문서에 언급 없음(주소가 Ed25519 공개키·PDA라는 것까지만) | [account-structure](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/accounts/account-structure.mdx) · [wallets](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/wallets.mdx) 2026-12-02 |
| Tron | secp256k1(ECDSA) | Keccak-256(공개키) 끝 20바이트 앞에 `0x41` → Base58Check 34자, `T`로 시작 | 된다 — 문서가 "`41` 뒤 20바이트는 같은 공개키의 Ethereum 주소와 같다"고 적음 | [Tron account](https://developers.tron.network/docs/account) 2026-12-02 |
| XRP Ledger | secp256k1 또는 ed25519. 원장 기본은 secp256k1, xrpl.js 기본은 Ed25519라 알고리즘을 지정하라고 함 | SHA-256 → RIPEMD-160(20바이트) → base58(Ripple 사전), `r`로 시작 25~35자 | 확인 못 함 — 문서에 Ethereum 키 언급 없음 | [cryptographic-keys](https://xrpl.org/docs/concepts/accounts/cryptographic-keys) · [addresses](https://xrpl.org/docs/concepts/accounts/addresses) 2026-12-02 |

### 2.2 주소가 받을 수 있게 되는 조건

| 체인 | 네이티브 받기 | 토큰 받기 | 받기 전 준비가 없을 때 | 출처·확인 |
|---|---|---|---|---|
| EVM | 일반 EOA는 ETH 받기 전에 따로 만들거나 활성화하는 단계가 없음 | 토큰 수신 제한은 토큰 컨트랙트마다 다름(이 문서에서 조사하지 않음) | EOA는 미리 할 일이 없어 그런 경우가 없음 | [ethereum.org accounts](https://ethereum.org/en/developers/docs/accounts/) 2026-12-02 |
| Solana | 새 계정은 처음부터 rent 면제 최소 잔고 이상이어야 함(아니면 `InsufficientFundsForRent`). 데이터 없는 지갑 650,240 lamports | 같은 mint의 토큰 계정이 있어야 받음. ATA는 지갑·mint·토큰 프로그램으로 정해지는 기본 토큰 계정이고, Associated Token Program 밖에서 만드는 일반 토큰 계정도 있음. 지갑 주소로 보낼 때는 보통 보내는 쪽이 ATA를 송금 거래 안에서 만듦. 만드는 비용(payer)은 누구든 낼 수 있음 | 토큰 계정이 없으면 그 토큰을 받을 수 없음(보내는 거래가 계정을 같이 만들지 않으면) | [modification-rules](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/accounts/modification-rules.mdx) · [how-payments-work](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/payments/how-payments-work.mdx) · [create-token-account](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/tokens/basics/create-token-account.mdx) 2026-12-02 |
| Solana — 보관료 값 | (128 + 데이터 바이트) × 5,080 lamports(2026-10 기준) | 토큰 계정(원래 Token Program) 165바이트 1,488,440 lamports(0.00148844 SOL). Token-2022 ATA는 ImmutableOwner를 넣은 기본 예가 170바이트 1,513,840 lamports, 확장이 더 붙으면 크기와 금액이 늘어남 | 고정값으로 박지 말고 `getMinimumBalanceForRentExemption`으로 조회하라고 함. 닫으면 돌려받는 보관료임 | [rent](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/rent.mdx) 2026-12-02 |
| Tron | 활성화: 기존 계정이 TRX·TRC-10을 보내거나 `wallet/createaccount`(표준 활성화 — 활성화하는 쪽이 생성 수수료 1 TRX(메인넷) + Bandwidth, 스테이킹·위임 Bandwidth가 모자라면 0.1 TRX 소각). 컨트랙트가 TRX·TRC-10을 보내도 활성화되고 이때는 1 TRX 없이 Energy 25,000이 더 듦 | 일반 TRC-20 송금은 받는 계정을 활성화하지 않음. 토큰은 도착함 | 토큰은 그 주소에 남음. 그 주소에서 나중에 거래하려면 활성화와 TRX·자원이 필요. 입금 주소 기록은 "계정 없음"과 "활성화됨·잔고 0"을 나눠야 한다고 함 | [Tron account](https://developers.tron.network/docs/account) · [non-custodial track](https://developers.tron.network/docs/track-2-non-custodial-wallet-developer) · [exchange·custodial track](https://developers.tron.network/docs/track-1-exchange-and-custodial-wallet-integration) 2026-12-02 |
| XRP Ledger | 계정은 base reserve 이상 XRP를 보내는 Payment로만 생김. 메인넷 base reserve 1 XRP, owner reserve 항목당 0.2 XRP(Fee Voting으로 바뀔 수 있음). 계정 없는 주소에 모자란 XRP를 보내면 `tecNO_DST_INSUF_XRP` | 받는 쪽이 TrustSet으로 trust line을 만들어야 함. 처음 두 줄 예외: trust line을 만들 때 새 줄을 포함해 계정이 가진 원장 객체가 2개 이하면 owner reserve를 0으로 보고, 3개 이상이면 보통대로 적용(trust-line-tokens). reserves 페이지는 "1 XRP보다 많이 넣으면 처음 두 줄도 보통 reserve"라고 적음 | trust line 토큰 송금 안내: 받는 쪽에 trust line이 없을 때 흔한 결과는 `tecPATH_DRY`(경로로 아무것도 못 보냄 — 발행자 rippling 설정, 받는 줄 미승인 등 다른 원인도 있음). 결과 코드 표: `tecNO_AUTH` = 승인이 필요한 발행자에게 이미 있는 줄이 승인 안 됨, `tecNO_LINE` 항목 설명은 OfferCreate 문맥. 한 코드로 정해진다고 보장하는 문장은 없음 | [reserves](https://xrpl.org/docs/concepts/accounts/reserves) · [accounts](https://xrpl.org/docs/concepts/accounts) · [tec codes](https://xrpl.org/docs/references/protocol/transactions/transaction-results/tec-codes) · [send a trust line token](https://xrpl.org/docs/tutorials/payments/send-a-trust-line-token) · [trust-line-tokens](https://xrpl.org/docs/concepts/tokens/fungible-tokens/trust-line-tokens) 2026-12-02 |
| XRP Ledger — MPT | XRP 받기는 위 줄과 같음 | 받는 쪽이 먼저 받겠다는 거래(MPTokenAuthorize)를 보내야 함. 발행에 allow-listing이 켜져 있으면 발행자 승인도 필요(없으면 `tecNO_AUTH`). 보유자의 MPToken 객체 하나가 owner reserve 한 단위(XLS-0033 2.1.2.4) | 보유자 opt-in이 없을 때의 오류 코드는 확인 못 함 | [multi-purpose-tokens](https://xrpl.org/docs/concepts/tokens/fungible-tokens/multi-purpose-tokens) · [send an MPT](https://xrpl.org/docs/tutorials/payments/send-an-mpt) · [XLS-0033](https://xls.xrpl.org/xls/XLS-0033-multi-purpose-tokens.html) 2026-12-02 |

### 2.3 스테이블 코인

| 체인 | USDC | USDT | RLUSD | 토큰 방식 | 출처·확인 |
|---|---|---|---|---|---|
| EVM | 발행 중 | 발행 중(ERC-20) | 발행 중(ERC-20) | ERC-20 | [Circle 주소표](https://developers.circle.com/stablecoins/usdc-contract-addresses) · [Tether 지원 목록](https://tether.to/en/supported-protocols) · [RLUSD 지원 체인](https://docs.ripple.com/products/stablecoin/overview/supported-chains-and-networks) 2026-12-02 |
| Solana | 발행 중(mint `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`) | 발행 중 | 지원 목록에 없음 | USDC·USDT는 원래 Token Program(`Tokenkeg…`), PYUSD·USDG는 Token-2022(Solana 문서 기준. Circle 문서에서는 프로그램 종류를 확인 못 함) | [Circle 주소표](https://developers.circle.com/stablecoins/usdc-contract-addresses) · [Tether 지원 목록](https://tether.to/en/supported-protocols) · [RLUSD 지원 체인](https://docs.ripple.com/products/stablecoin/overview/supported-chains-and-networks) · [how-payments-work](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/payments/how-payments-work.mdx) 2026-12-02 |
| Tron | 발행 중단 — Circle이 2024-02-21부터 TRON에서 새로 발행하지 않음, Circle 주소표·Circle Mint 지원 체인에도 TRON 없음 | 발행 중(TRC-20) | 지원 목록에 없음 | TRC-20 | [Circle 공지](https://www.circle.com/blog/circle-is-discontinuing-support-for-usdc-on-the-tron-blockchain) · [Circle Mint 지원 체인](https://developers.circle.com/circle-mint/references/supported-chains-and-currencies) · [Tether 지원 목록](https://tether.to/en/supported-protocols) · [RLUSD 지원 체인](https://docs.ripple.com/products/stablecoin/overview/supported-chains-and-networks) 2026-12-02 |
| XRP Ledger | 발행 중(`5553444300000000000000000000000000000000.rGm7WCVp9gb4jZHWTEtGUr4dd74z2XuWhE`) | Tether 지원 목록에 없음 | 발행 중(발행자 `rMxCKbEDwqr76QuheSUMdEGf4B9xJ8m5De`, trust line + 최소 1.2 XRP reserve 필요라고 적음). 발행자 설정표: `lsfAllowTrustLineClawback`·`lsfGlobalFreeze` 켬, `lsfNoFreeze` 끔(설정표 기재 — 지금 원장 상태는 따로 보지 않음) | trust line 토큰(issued token). USDC는 TrustSet 뒤 받는 흐름 | [Circle 주소표](https://developers.circle.com/stablecoins/usdc-contract-addresses) · [Circle XRPL trust line](https://developers.circle.com/stablecoins/quickstart-setup-usdc-trustline-xrpl) · [RLUSD on XRPL](https://docs.ripple.com/products/stablecoin/developer-resources/rlusd-on-the-xrpl) · [RLUSD 발행자 설정표](https://github.com/ripple/RLUSD-Implementation/blob/main/doc/rlusd-xrpl-settings.md) · [Tether 지원 목록](https://tether.to/en/supported-protocols) 2026-12-02 |

### 2.4 수수료

| 체인 | 수수료 모델 | 출처·확인 |
|---|---|---|
| EVM | 실행 수수료 = 사용한 가스 × (base fee + priority fee), base fee는 소각 | [ethereum.org gas](https://ethereum.org/en/developers/docs/gas/) 2026-12-02 |
| Solana | 기본 서명당 5,000 lamports(50% 소각). 우선 수수료 = ceil(CU 가격(micro-lamports) × 요청 CU 한도 / 1,000,000), 요청 한도 기준·검증자 몫 | [fee-structure](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/fees/fee-structure.mdx) 2026-12-02 |
| Tron | Bandwidth(거래 바이트)·Energy(TVM 계산). 활성 계정마다 하루 무료 Bandwidth 600, Energy 무료분 없음. 모자라면 TRX 소각(Bandwidth 1,000 sun, Energy 100 sun — 제안으로 바뀌는 값). `fee_limit` 넘으면 `OUT_OF_ENERGY`로 되돌려지고 쓴 Energy는 청구. TRC-20 출금에는 Energy·토큰 잔고·`fee_limit` 필요 | [resource-model](https://developers.tron.network/docs/resource-model) · [paying-for-resources](https://developers.tron.network/docs/paying-for-resources) · [exchange·custodial track](https://developers.tron.network/docs/track-1-exchange-and-custodial-wallet-integration) 2026-12-02 |
| XRP Ledger | 일반 거래 최소 10 drops, 소각. 다중 서명 10 × (1 + 서명 수), AccountDelete 200,000 drops. 부하가 크면 오름 | [transaction-cost](https://xrpl.org/docs/concepts/transactions/transaction-cost) 2026-12-02 |

### 2.5 확정 기준·거래 유효 시간

| 체인 | 기준 | 출처·확인 |
|---|---|---|
| EVM | slot 12초, epoch 32 slot. 연속 epoch의 두 checkpoint 사이에 supermajority link가 생기면 이미 justified였던 앞 checkpoint가 finalized, 새 checkpoint는 justified | [ethereum.org PoS](https://ethereum.org/en/developers/docs/consensus-mechanisms/pos/) 2026-12-02 |
| Solana | `finalized` = 지분 80%(한 라운드) 또는 60%(두 라운드)가 인증한 블록, 블록 뒤 약 150ms. `confirmed`는 이제 `finalized`와 같음(호환용). 2026-10-21(epoch 1064)부터 Alpenglow가 TowerBFT를 대체(그 전에는 약 32 slot). recent blockhash는 150블록, 약 30초 지나면 만료(Dfns 문서는 같은 150블록을 약 90초로 적음 — 5절) | [confirmation](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/transactions/confirmation.mdx) · [finality](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/defi/finality.mdx) 2026-12-02 |
| Tron | SR 27명, 블록 3초. 서로 다른 활성 SR 19명 이상이 그 높이 이상 블록을 만들면 solidified(되돌릴 수 없음), 보통 약 1분. 입금은 solidified 높이부터 읽으라고 함 | [consensus](https://developers.tron.network/docs/concensus) · [non-custodial track](https://developers.tron.network/docs/track-2-non-custodial-wallet-developer) · [exchange 연동](https://developers.tron.network/docs/exchangewallet-integrate-with-the-tron-network) 2026-12-02 |
| XRP Ledger | `tesSUCCESS`·`tec` 결과는 validated ledger에 들어가야 최종. 원장은 약 3~5초마다 닫힘 | [finality-of-results](https://xrpl.org/docs/concepts/transactions/finality-of-results) · [ledger-close-times](https://xrpl.org/docs/concepts/ledgers/ledger-close-times) 2026-12-02 |

### 2.6 메모·태그

| 체인 | 규칙 | 계정마다 주소를 따로 주는 방식에서 | 출처·확인 |
|---|---|---|---|
| EVM | 전용 memo 필드는 없음. 거래에 임의 바이트를 담는 선택 `data`(input) 필드가 있음 | BCM은 받는 주소로 계정을 가름(deposit.md) | [ethereum.org transactions](https://ethereum.org/en/developers/docs/transactions/) 2026-12-02 |
| Solana | Memo program — 송장·주문 번호를 거래 로그에 남겨 대사에 씀. Token-2022 받는 계정은 "Required Memo on Transfer"를 켜서 메모 없는 송금을 받지 않게 할 수 있음 | 주소를 따로 줘도 받는 쪽 토큰 계정이 필수 메모를 켰으면 보낼 때 메모를 앞에 넣어야 함. 일반 입금 식별에 메모가 필요하다는 문장은 없음 | [payment-with-memo](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/payments/send-payments/payment-with-memo.mdx) · [exchange](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/defi/exchange.mdx) 2026-12-02 |
| Tron | 거래 `raw_data.data`는 선택 메모(hex 바이트). 메모 수수료는 위원회 매개변수 68번이 1 TRX(v4.8.11 문서 표). 지금 문서는 값 대신 `wallet/getchainparameters`로 조회하라고 함 | 거래소 연동 안내는 받는 주소로 고객을 맞추고 메모를 말하지 않음 | [transaction](https://developers.tron.network/docs/tron-protocol-transaction) · [v4.8.11 매개변수 표](https://cn.developers.tron.network/v4.8.11/docs/super-representatives) · [super-representatives](https://developers.tron.network/docs/super-representatives) · [exchange·custodial track](https://developers.tron.network/docs/track-1-exchange-and-custodial-wallet-integration) 2026-12-02 |
| XRP Ledger | destination tag — 한 주소를 여러 고객이 함께 쓸 때 누구 몫인지 가리킴. `RequireDest`(`lsfRequireDestTag`)를 켜면 태그 없는 결제 거부(`tecDST_TAG_NEEDED`) | 문서: 고객마다 주소를 따로 두면 주소마다 reserve가 묶여, 태그가 가벼운 방법이라고 적음. 주소를 따로 주는 방식을 금지하지는 않음 | [source-and-destination-tags](https://xrpl.org/docs/concepts/transactions/source-and-destination-tags) · [AccountRoot](https://xrpl.org/docs/references/protocol/ledger-data/ledger-entry-types/accountroot) 2026-12-02 |

### 2.7 주소 재사용·계정 삭제

| 체인 | 규칙 | 출처·확인 |
|---|---|---|
| EVM | 사용자가 EOA를 닫는 거래는 없고 같은 키의 주소를 계속 씀. EIP-161: 거래가 건드린 빈 계정(nonce 0·잔고 0·코드 없음)은 거래 끝에 상태에서 지움 | [ethereum.org accounts](https://ethereum.org/en/developers/docs/accounts/) · [EIP-161](https://eips.ethereum.org/EIPS/eip-161) 2026-12-02 |
| Solana | 토큰 계정 CloseAccount: 토큰 잔고 0이어야 함(wrapped SOL 예외), 소유자나 close authority가 서명하고 돌려받을 주소를 정함. 보관료 포함 lamports 전부 돌아옴(ATA를 만든 payer에게 자동으로 가지 않음). lamports가 0이 된 계정은 거래가 끝난 뒤 지워짐(토큰 잔고 0만으로는 지워지지 않음 — rent lamports가 남으면 계정이 남음). 결제 안내에 ATA를 만들고 닫은 뒤 같은 과정을 되풀이하는 예가 있음 — 같은 지갑·mint·토큰 프로그램의 ATA가 닫혔으면 다시 만들 수 있음 | [close-account](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/tokens/basics/close-account.mdx) · [modification-rules](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/core/accounts/modification-rules.mdx) · [verify-address](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/payments/send-payments/verify-address.mdx) 2026-12-02 |
| Tron | 시스템 컨트랙트 종류 목록에 계정 삭제가 없음(없다는 문장은 확인 못 함) | [contract types](https://developers.tron.network/docs/tron-contracttype) 2026-12-02 |
| XRP Ledger | AccountDelete: Sequence와 원장 번호 차이 조건(경계식이 문서마다 다름 — 5절), 지울 수 없는 객체가 있으면 `tecHAS_OBLIGATIONS`, 객체 1,000개 넘으면 `tefTOO_BIG`, 받는 곳은 이미 있는 다른 계정. 비용 0.2 XRP 이상 소각 — validated ledger에 들어간 거래면 삭제가 실패(`tec`)해도 청구. 지운 뒤 같은 주소를 보통 방법으로 다시 만들 수 있음 | [AccountDelete](https://xrpl.org/docs/references/protocol/transactions/types/accountdelete) · [deleting-accounts](https://xrpl.org/docs/concepts/accounts/deleting-accounts) 2026-12-02 |

## 3. 벤더 지원 — Fireblocks

Fireblocks Help Center 글(support.fireblocks.io)은 2026-12-02에 본문을 받아 읽었다. 같은 날 리뷰 대조에서는 그 서버가 403을 돌려 독립 확인을 못 했다.

| 항목 | Solana | Tron | XRP Ledger | 출처·확인 |
|---|---|---|---|---|
| 네트워크·기본 자산 | 메인넷 `SOL`, Devnet `SOL_TEST`. 우리 workspace의 Solana 테스트 기본 자산은 `SOL_TEST` 하나(FB-VAULT-16) | 메인넷 `TRX`, Shasta `TRX_TEST`. Shasta USDT는 등록 200, Nile USDT는 400(FB-ASSET-07) | 메인넷·테스트넷 지원. 공식 목록에 자산 id 칸 없음, XRP SDK 문서에 "XRP or XRP_TEST" | [지원 체인](https://support.fireblocks.io/hc/en-us/articles/8993656344092) · [XRP SDK](https://support.fireblocks.io/hc/en-us/articles/20775552075804) 2026-12-02 |
| 키 곡선 | `MPC_EDDSA_ED25519`, 경로 `[44, 1, {vault id}, 0, 0]`(테스트넷, FB-VAULT-19) | 확인 못 함 — 체인별 곡선 표 없음, 시험 안 함 | 확인 못 함 — 같음 | FB-VAULT-19 |
| vault bulk(`baseAssetIds`) | 시험 성공(1개·100개, FB-VAULT-16·FB-VAULT-20) | 시험 성공(100개, FB-VAULT-20) | 시험 안 함. 문서의 bulk 미지원 목록(HBAR·TON·SUI·TERRA·ALGO·DOT)에는 없음 | FB-VAULT-08 · [bulk API](https://developers.fireblocks.com/api-reference/vaults/bulk-creation-of-new-vault-accounts) 2026-12-02 |
| 토큰 wallet | USDC 100개 성공, 주소는 SOL 주소와 같음(FB-VAULT-20). 2025-12부터 토큰 wallet을 만들어도 온체인 거래 없음 — 첫 입금 때 보내는 쪽이 토큰 계정을 만들고 rent를 냄 | 등록 USDT 100개 성공, 주소는 TRX 주소와 같음(FB-VAULT-21) | 토큰 wallet을 만들면 온체인 trust line 거래가 생김(서명 필요). 첫 토큰 wallet은 XRP wallet에 1.2 XRP 이상 있어야 성공(1 XRP base + 0.2 XRP), 토큰 wallet마다 0.2 XRP | [Solana 토큰 wallet](https://support.fireblocks.io/hc/en-us/articles/21920810203164) · [direct custody wallets](https://developers.fireblocks.com/docs/create-direct-custody-wallets) · [XRP 토큰 wallet](https://support.fireblocks.io/hc/en-us/articles/17003160162332) 2026-12-02 |
| 받는 쪽 준비(보낼 때) | 받는 쪽 토큰 계정이 없으면 Fireblocks가 create-token을 자동으로 함, rent 0.00203928 SOL이 수수료에 더해짐 | 없는 계정으로 TRX를 보내면 자동 생성, 생성 수수료 1.0 TRX. Fireblocks 문서 문구: 활성화엔 0.1 TRX 넘게 보내야 함(체인 공통 최소액이 아니라 이 문서의 안내). wallet 활성화 거래 대상 목록에 Tron 없음 | 새 주소는 1 XRP 이상 넣어야 활성화, 그 1 XRP는 보낼 수 없음. Fireblocks는 trust line을 기본 flag로 만들고, "wallet 잔고가 최소 reserve(1 XRP + trust line마다 0.2 XRP) 밑으로 내려가면 trust line이 온체인에서 자동 삭제될 수 있다"고 적음(XRPL 문서의 삭제 조건과 다름 — 5절) | [SPL 받는 쪽](https://support.fireblocks.io/hc/en-us/articles/15085568581916) · [paidRent](https://support.fireblocks.io/hc/en-us/articles/21164911852572) · [TRON 수수료](https://support.fireblocks.io/hc/en-us/articles/6407661908124) · [거래 유형](https://support.fireblocks.io/hc/en-us/articles/14266915000220) · [XRP 활성화](https://support.fireblocks.io/hc/en-us/articles/360011700780) · [XRP trust line](https://support.fireblocks.io/hc/en-us/articles/10014355343516) 2026-12-02 |
| 토큰 등록 | `POST /v1/assets`(mint 주소). SPL·Token-2022 모두, 확장 기능마다 제한 | `POST /v1/assets`(컨트랙트 주소) | `POST /v1/assets` 지원 체인에 없음 — Support에 요청. TransferRate가 있는 XRPL 토큰은 미지원 | [register asset](https://developers.fireblocks.com/api-reference/blockchains-&-assets/register-an-asset) · [토큰 추가](https://support.fireblocks.io/hc/en-us/articles/6641659764508) · [TransferRate](https://support.fireblocks.io/hc/en-us/articles/16417084308124) 2026-12-02 |
| 스테이블 코인 자산 id | 테스트넷 목록에 `SOL_USDC_JKVK`(issue100 시험 R1). 메인넷 USDC legacy_id `SOL_USDC_PTHX`(문서 예시, 공개 자산 목록) | 메인넷 USDT legacy_id `TRX_USDT_S2UZ`(공개 자산 목록). USDC는 Circle 발행 중단(2.3절) | 메인넷 RLUSD legacy_id `RLUSD_XRP_MNHU`(공개 자산 목록). XRPL USDC 자산 id는 확인 못 함 | docs/vendor/questions/issue100-direct-test-2026-10-28.md R1 · [Solana gasless](https://developers.fireblocks.com/docs/solana-gasless) · [공개 자산 목록](https://www.fireblocks.com/supported-assets) 2026-12-02(페이지 HTML의 레코드 — 항목마다 id는 따로 UUID, 위 값은 legacy_id. 우리 workspace에서 쓸 수 있는지는 확인 못 함) |
| 입금 감지 | 2022-10-26부터 모든 자산 입금 자동 인식. vault 안 asset wallet: 전역 등재 자산이면 그 wallet이 없어도 입금 때 자동 생성, 전역이 아닌 자산은 먼저 Add Asset 필요. 온체인 토큰 계정은 보내는 쪽이 만듦(위 줄). SOL은 pending 없이 끝나 `COMPLETED` 뒤 잔고 이벤트가 안 올 수 있음 | 모든 자산 입금 자동 인식. 소액·실패형 스팸 입금도 보일 수 있음. TRX도 `COMPLETED` 뒤 잔고 이벤트가 안 올 수 있음 | 문서로 확인 못 함 | [자동 인식](https://support.fireblocks.io/hc/en-us/articles/6976727692956) · [direct custody wallets](https://developers.fireblocks.com/docs/create-direct-custody-wallets) · [validate balances](https://developers.fireblocks.com/docs/validate-balances) · [스팸](https://support.fireblocks.io/hc/en-us/articles/8711957593884) 2026-12-02 |
| 확정 | confirmed 단계에서 완료 표시 | 컨펌 수 최대 20 | 컨펌 1 | [컨펌](https://support.fireblocks.io/hc/en-us/articles/29217405771164) 2026-12-02 |
| 수수료 | `feeLevel` 대상(FB-TX-34). priority fee는 RPC `getRecentPrioritizationFees`(슬롯별 표본)로 구해 Fireblocks 수수료 등급 LOW·MEDIUM·HIGH에 맞춤 | `feeLevel` 대상 아님(FB-TX-34). TRC-20은 energy 모자라면 TRX 소각, 우선순위 지정 불가, USDT는 받는 쪽에 이미 있으면 약 7 TRX·없으면 약 14 TRX | `feeLevel` 대상 아님(명세 범위 UTXO·EVM·Solana, FB-TX-34), 따로 `fee` 필드 "For Ripple" | FB-TX-34 · [getRecentPrioritizationFees](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/rpc/http/getrecentprioritizationfees.mdx) · [priority fee](https://support.fireblocks.io/hc/en-us/articles/13995244288412) · [TRON 수수료](https://support.fireblocks.io/hc/en-us/articles/6407661908124) · [create transaction](https://developers.fireblocks.com/api-reference/transactions/create-a-new-transaction) 2026-12-02 |
| 가스 대납·충전 | Solana Gasless(같은 key set의 fee payer vault가 SPL 송금 수수료를 냄, SOL 송금 제외) | Gasless 미지원. Gas Station 지원(개발 문서 지원 표). Help Center 기본값 글: "TRON (TRX) is only compatible with Fireblocks Gas Station 2.0", 기본값 threshold 10·cap 60 | Gasless 지원 목록(EVM·Solana)과 Gas Station 지원 목록(EVM·TRON)에 XRPL 없음 | [Solana gasless](https://developers.fireblocks.com/docs/solana-gasless) · [gas management](https://developers.fireblocks.com/docs/gas-management) · [Gas Station](https://developers.fireblocks.com/docs/work-with-gas-station) · [Gas Station 기본값](https://support.fireblocks.io/hc/en-us/articles/9378061609884) 2026-12-02 |
| 메모·태그 | 문서로 확인 못 함 | 문서로 확인 못 함 | `tag` = destination tag(숫자, 32-bit). 한 XRP wallet에 tag로 여러 입금 주소를 만들 수 있음(온체인 주소 같음). 주소 확인 API가 `isActive`·`requiresTag`를 돌려줌 | [transaction objects](https://developers.fireblocks.com/reference/transaction-objects) · [direct custody wallets](https://developers.fireblocks.com/docs/create-direct-custody-wallets) · [validate address](https://developers.fireblocks.com/api-reference/transactions/validate-destination-address) 2026-12-02 |
| 기타 제한 | 묶음 송금 SOL 16곳·SPL 7곳 | 스테이킹·위임은 dApp(WalletConnect)으로만 | 계정 닫기 기본 미지원(Fireblocks: base reserve 회수는 Raw Signing으로만). XRPL 규칙상 삭제에 0.2 XRP 이상 소각 — 1 XRP만 남은 계정이 자기 잔고로 내면 돌려받는 것은 최대 0.8 XRP(2.7절). 송금 외 거래 유형 미지원, Authorization·Freeze는 Raw Signing으로만 | [Solana batched](https://developers.fireblocks.com/transactions/solana-batched-transactions) · [TRON 수수료](https://support.fireblocks.io/hc/en-us/articles/6407661908124) · [XRP 활성화](https://support.fireblocks.io/hc/en-us/articles/360011700780) · [XRPL 고급 기능](https://support.fireblocks.io/hc/en-us/articles/8975403471644) 2026-12-02 |

## 4. 벤더 지원 — Dfns

Dfns 공개 문서는 SaaS 기준이다. 온프렘이 같은지는 줄마다 따로 적는다.

| 항목 | Solana | Tron | XRP Ledger | 출처·확인 |
|---|---|---|---|---|
| 네트워크 | `Solana`·`SolanaDevnet`, Tier-1 | `Tron`·`TronNile`, Tier-1 | `XrpLedger`·`XrpLedgerTestnet`(옛 이름 Ripple), Tier-1(2026-01-19 주 추가) | [networks](https://docs.dfns.co/networks) · [changelog](https://docs.dfns.co/changelog/platform) 2026-12-02 |
| 키 곡선 | ed25519 | secp256k1 | secp256k1 또는 ed25519 | [key formats](https://docs.dfns.co/networks/supported-key-formats) 2026-12-02 |
| 키 섞기 | ed25519 키로 EVM 지갑, secp256k1 마스터 키로 Solana 지갑은 400(DFNS-WALLET-21) | EVM bulk 지갑의 `signingKey.id`로 TronNile 지갑 200(DFNS-WALLET-25) | 시험 안 함 | DFNS-WALLET-21 · DFNS-WALLET-25 |
| HD 파생(SaaS) | 지갑 API `deriveFrom`은 hardened 경로를 받지 않음(DFNS-WALLET-05). 비hardened m/0으로 SolanaDevnet 지갑 생성(DFNS-WALLET-20) | 개별 지갑 `deriveFrom` 시험 안 함 | 확인 못 함 | DFNS-WALLET-05 · DFNS-WALLET-20 |
| bulk-create | 시험 성공(100개, DFNS-WALLET-25) | 시험 성공(100개, DFNS-WALLET-25) | 지원 목록(`BulkWalletNetwork`)에 없음 | DFNS-WALLET-06 · DFNS-WALLET-25 · [create wallets](https://docs.dfns.co/guides/developers/create-wallets) · [openapi 2.0.687](https://docs.dfns.co/openapi.yaml) 2026-12-02 |
| bulk-create 요청 단위 | 지금 문서: `networks` 배열은 주소 형식이 같은 네트워크끼리만(모두 EVM, 또는 Tron, 또는 Solana, 또는 Bitcoin). `count`는 주소 수(1~1,000,000)이고 주소마다 네트워크별 지갑 하나씩 같은 주소로 생김. Solana와 EVM·Tron은 한 요청에 묶을 수 없음 | 같음 | bulk 대상 아님 | [create wallets](https://docs.dfns.co/guides/developers/create-wallets) 2026-12-02 |
| 받는 쪽 준비 | 받는 쪽 ATA는 Transfer의 `createDestinationAccount: true`로 Dfns가 만듦, rent는 fee payer가 냄 | Dfns 문서는 처음 TRX를 받으면 활성화된다는 경로 하나를 설명하고, 보내기 전에 0.1 TRX 이상 잔고를 안내함. 체인 문서상 활성화 경로는 기존 계정이 보내는 TRX·TRC-10 받기, `wallet/createaccount`, 컨트랙트가 보내는 TRX·TRC-10 받기(2.2절 — TRC-20 받기는 활성화하지 않음). 다른 경로로 활성화된 지갑을 Dfns가 어떻게 다루는지는 문서에 없음. Dfns `activate` API 대상 아님(Starknet·Concordium·Canton만). 누가 자금을 넣는지는 문서가 정하지 않음 | 1 XRP가 들어와야 활성화. trust line은 그 지갑의 거래로 만듦 — `AcceptInboundAsset` kind(`issuer`·`currency`)가 XRPL `TrustSet`에 대응(변경 기록), 네트워크 페이지는 Broadcast `TrustSet`도 안내. trust line 등마다 0.2 XRP, 새 계정 처음 두 줄 무료 | [Solana](https://docs.dfns.co/networks/solana) · [Tron](https://docs.dfns.co/networks/tron) · [XRPL](https://docs.dfns.co/networks/xrpl) · [openapi 2.0.687](https://docs.dfns.co/openapi.yaml) · [changelog](https://docs.dfns.co/changelog/platform) 2026-12-02 |
| 토큰 kind | `Native`·`Spl`·`Spl2022`(Token-2022 transfer hook 지원 — 2026-11-09 주 변경 기록) | `Native`·`Trc10`·`Trc20`·`Trc721` | `Native`·`Iou`(currency·issuer)·`Xls33`(MPT). Transfer `amount`는 최소 단위 문자열 — IOU는 소수 6자리로 다뤄 1토큰이 `"1000000"`, MPT는 발행별 `AssetScale`에 따른 최소 단위 | [supported assets](https://docs.dfns.co/networks/supported-assets) · [Solana](https://docs.dfns.co/networks/solana) · [XRPL](https://docs.dfns.co/networks/xrpl) · [changelog](https://docs.dfns.co/changelog/platform) 2026-12-02 |
| 토큰 목록 | Dfns가 관리하는 verified 목록과 조직별 추가 목록이 있음. 이 문서에서 체인별 USDC 수록은 확인 못 함. 조직 등록에는 기능 활성화(token management)와 `Registry: Verified Assets` 권한이 필요 | 같음 | 조직 등록 지원 체인에 없음 | [verify tokens](https://docs.dfns.co/guides/verify-tokens) 2026-12-02 |
| 입금 웹훅 | `wallet.blockchainevent.detected`(Tier-1). 이벤트 종류 `SplTransfer`·`Spl2022Transfer` | `Trc10Transfer`·`Trc20Transfer` 등. wallet history엔 성공한 call의 전송만 | `IouTransfer`·`Xls33Transfer`, `memo` 칸 있음 | [webhook events](https://docs.dfns.co/api-reference/webhook-events) · [changelog](https://docs.dfns.co/changelog/platform) 2026-12-02 |
| Confirmation Delay | 8블록(DFNS-CONF-01) | 19블록 | 5, validated ledger에 들어가면 확정 | DFNS-CONF-01 · [networks](https://docs.dfns.co/networks) · [changelog](https://docs.dfns.co/changelog/platform) 2026-12-02 |
| 메모·태그 | SPL memo(영숫자 64자까지) | Tron 토큰 전송에 memo 없음 | destination tag는 Transfer `memo`에 숫자(0~4,294,967,295)만 | [Solana](https://docs.dfns.co/networks/solana) · [Tron](https://docs.dfns.co/networks/tron) · [XRPL](https://docs.dfns.co/networks/xrpl) 2026-12-02 |
| 수수료·유효 시간 | Fee Sponsor 지원(DFNS-FEE-01). recent blockhash "about 150 blocks (roughly 90 seconds)", 길게 쓰려면 durable nonce | Fee Sponsor 미지원(TRX 스테이킹·자원 위임 안내). Estimate Fees 미지원. 거래 유효 24시간 | Fee Sponsor 지원 표에 없음. 거래 유효 24시간 | DFNS-FEE-01 · [fee sponsors](https://docs.dfns.co/features/fee-sponsors) · [Solana](https://docs.dfns.co/networks/solana) · [Tron](https://docs.dfns.co/networks/tron) · [XRPL](https://docs.dfns.co/networks/xrpl) 2026-12-02 |
| 온프렘 — 서명 | HSM 경로 Ed25519: DFNS-HSM-02 표는 Thales Luna·Securosys·IBM 지원, AWS CloudHSM은 ECDSA만. DFNS-HSM-05 소개서는 AWS CloudHSM Ed25519를 "Q4 2026(non-FIPS 클러스터)"로 적음 — 예정 시기이고 제공 확인은 없음 | secp256k1 지원(DFNS-HSM-02·DFNS-HSM-05) | 확인 못 함 — 아래 줄 | DFNS-HSM-02 · DFNS-HSM-05 |
| 온프렘 — bulk·HD | bulk-create는 번들 2.0.10 이상에 있고 EVM·Tron·Solana에서 마스터 키당 1,000,000개까지 HD 파생 키를 만든다고 회신(DFNS-ANS-01 원 회신 1.1절). 같은 회신은 독립 키를 권장 모델로 적음. HSM 경로 Ed25519 파생은 hardened 전용(DFNS-HSM-01 — Thales Luna·IBM EP11 driver). Securosys HD는 hsm-driver 다음 release(2026-11-08 Securosys Primus 회신 기준), Solana HD를 지갑 API로 쓰려면 제품 API 수정이 먼저이고 시기 없음(DFNS-ANS-36). 대상 HSM·release에서 Solana bulk가 실제로 되는지는 확인 못 함 | bulk-create는 같은 회신에서 Tron 포함(DFNS-ANS-01 원 회신 1.1절) | bulk 회신 목록에 없음 | DFNS-ANS-01 · DFNS-HSM-01 · DFNS-ANS-36 · docs/vendor/source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md 1.1절 |
| 온프렘 — 그 밖 | SaaS와 같게 동작한다는 일반 회신만, 체인별 답 아님 | 같음 | 제품 소개서의 체인 목록에 "Ripple"이 이름으로만 나옴. 대상 온프렘 release의 XRPL 지원 확인은 없음 | docs/vendor/questions/onprem.md DQ-10 · docs/vendor/source/dfns/DFNS-Solution-Proposal-2026-11.md p.37 |

## 5. 문서끼리 다른 곳

| 무엇 | 한쪽 | 다른 쪽 |
|---|---|---|
| Solana 토큰 계정 보관료 | Solana 원문: 165바이트 1,488,440 lamports(5,080 lamports/byte, 2026-10 기준) | Fireblocks 문서: rent 0.00203928 SOL |
| Solana recent blockhash 유효 시간 | Solana 원문: 150블록, 약 30초 | Dfns Solana 페이지: 약 150블록, 약 90초 |
| XRPL 처음 두 trust line | trust-line-tokens: 새 줄 포함 소유 객체 2개 이하면 owner reserve 0, 3개 이상이면 보통. reserves 페이지: 1 XRP보다 많이 넣으면 처음 두 줄도 보통 reserve. Dfns: 새 계정 처음 두 줄 무료 | Fireblocks: 첫 토큰 wallet은 XRP wallet에 1.2 XRP 이상 있어야 성공. RLUSD 문서: 최소 1.2 XRP |
| XRPL trust line 자동 삭제 | XRPL: 양쪽 설정이 기본 상태이고 토큰 잔고가 0이면 자동 삭제(Authorized 플래그는 한 번 켜면 못 꺼서 기본 상태 판정에서 뺌) | Fireblocks: wallet 잔고가 최소 reserve 밑이면 자동 삭제될 수 있다고 적음 |
| XRPL AccountDelete 경계 | 거래 레퍼런스: `Sequence + 256 < LedgerIndex`(아니면 `tecTOO_SOON`) | 개념 문서: `Sequence + 255 <= LedgerIndex` |
| Fireblocks Solana 토큰 wallet | Help Center(2025-12 GA): 토큰 wallet 만들기에 온체인 거래 없음 | API 명세 `ENABLE_ASSET` 설명: Solana는 asset wallet에 온체인 거래 필요 |
| Fireblocks Gas Station의 TRON | 개발 문서: TRON 지원(버전 언급 없음). Help Center 기본값 글: Gas Station 2.0에서만 | [Help Center "About the Gas Station"](https://support.fireblocks.io/hc/en-us/articles/360016557960): EVM만 적음 |
| Dfns bulk-create 요청 | DFNS-WALLET-06을 2026-12-11에 지금 문서대로 고침(`networks` 배열·Bitcoin 포함) | 지금 문서·openapi 2.0.687: `networks` 배열(같은 주소 형식끼리), 모든 EVM 메인넷·Bitcoin 추가(2026-10-26 주) |
| Dfns Solana 토큰 kind | supported-assets: `Spl` 한 줄에 SPL·SPL 2022 | Solana 페이지·openapi: `Spl2022` 따로 |
| 테스트넷 Tron | Fireblocks `TRX_TEST` = Shasta | Dfns `TronNile` = Nile |

Tron 활성화 금액은 서로 다른 것이다: 1 TRX는 표준 활성화(기존 계정이 TRX·TRC-10을 보내거나 `wallet/createaccount`)에서 활성화하는 쪽이 내는 메인넷 생성 수수료(Tron 원문·Fireblocks)이고, 컨트랙트가 TRX·TRC-10을 보내 활성화하면 1 TRX 대신 Energy 25,000이 더 든다. 그 밖에 Dfns의 0.1 TRX는 그 지갑이 보내기 전에 가질 잔고 안내, Fireblocks의 "0.1 TRX 넘게 보내야 활성화"는 Fireblocks 문서의 안내다.

## 6. F1 재고 채우기에 걸리는 점 (사실만)

지금 재고 구성은 Ethereum·Base × USDC·KRWK, Solana × USDC다(결정 2026-12-02, account.md 3절 — 이 조사 때는 USDC Ethereum·Base·Solana, USDT Ethereum·Tron이었다). 재고 하나는 Fireblocks vault 하나(기본 자산 bulk + 2단계 토큰 wallet), Dfns는 Ethereum bulk와 Solana bulk를 따로 시도해 같은 번호끼리 한 재고로 짝짓고 2단계에서 EVM 키로 Base 지갑을 만든다. 두 쪽 1단계 자원이 다 있는 재고만 2단계로 간다(account.md 3.1절). Dfns 자산 자원은 네트워크 지갑이 있으면 벤더 호출 없이 생긴다(account.md 3절 표). Tron·XRP Ledger는 지금 구성에 없다 — 아래 표의 Tron·XRP Ledger 줄은 나중 검토용 조사 결과다.

| 체인 | Fireblocks 재고 | Dfns 재고 |
|---|---|---|
| Solana | 1단계 bulk에 `SOL_TEST` 성공(FB-VAULT-20). 2단계 USDC 토큰 wallet 100개 성공. 토큰 wallet 만들기에 온체인 거래가 없다는 문서와 있다는 명세가 다름(5절) | Solana bulk 성공(SaaS sandbox, DFNS-WALLET-25). 지금 문서상 Solana는 EVM과 한 bulk 요청에 묶을 수 없음(4절) — 지금 설계도 따로 시도함. 온프렘 bulk-create는 회신상 Solana 포함(DFNS-ANS-01). HSM 경로 Ed25519 파생은 hardened 전용(DFNS-HSM-01, Thales Luna·IBM EP11 driver), Securosys Primus 회신(2026-11-08, DQ-51)은 Solana HD를 지갑 API로 쓰려면 제품 API 수정이 먼저라고 함(DFNS-ANS-36) — 대상 HSM·설치 번들에서 Solana bulk가 되는지 확인 못 함. 안 되면 짝을 이룰 Solana 쪽 1단계 자원이 생기지 않음 |
| Tron | 1단계 bulk에 `TRX_TEST` 성공(FB-VAULT-20). 2단계 USDT 토큰 wallet 성공(FB-VAULT-21). TRC-20 받기는 활성화가 필요 없음(2.2절). 받은 주소에서 내보내려면 활성화와 TRX·자원 필요 | EVM 키로 Tron 지갑 200(DFNS-WALLET-25). 받기는 활성화 필요 없음(2.2절). 그 주소에서 보내려면 계정이 활성화돼 있어야 하고(체인 경로 2.2절), Dfns는 보내기 전 0.1 TRX 잔고를 안내(4절). USDC는 Tron에서 발행 중단(2.3절) |
| XRP Ledger | bulk에 XRP를 넣는 것은 시험 안 함. 토큰 wallet(trust line)은 온체인 거래이고 만들 때 XRP wallet에 1.2 XRP 이상 필요(Fireblocks 문서). XRPL 토큰은 API 등록 불가(Support 요청). 재고 채우기에 XRP 넣기·서명 거래를 넣을지는 정하지 않음 | bulk-create 대상 아님. 개별 지갑(`POST /wallets`) 생성 문서는 있으나 XRPL로 시험 안 함. 토큰을 받기 전에 계정 활성화(1 XRP)가 필요하고, trust line 토큰(USDC·RLUSD)은 받는 쪽 TrustSet(`AcceptInboundAsset`), MPT는 받는 쪽 MPTokenAuthorize가 필요. 지금 재고 완료 조건(구성의 자원이 다 참)에는 체인 거래가 없음 — 넣을지는 정하지 않음. 온프렘 지원 근거 없음 |
| XRP Ledger reserve | 주소마다 base reserve 1 XRP가 묶임. XRPL 규칙: trust line을 만들 때 새 줄 포함 소유 객체 2개 이하면 owner reserve 0, 3개부터 보통(reserves 페이지는 1 XRP보다 많이 넣으면 처음 두 줄도 보통이라고 적음). Fireblocks 문서는 첫 토큰 wallet에 1.2 XRP를 요구 | 주소마다 base reserve 1 XRP. XRPL 규칙은 왼쪽 칸과 같음. Dfns 문서: 새 계정 처음 두 trust line 무료. 계정을 지우면 0.2 XRP 이상 소각 |
| 연결 전 입금 규칙 | 지금 규칙: 계정 주소에 없는 재고 주소로 들어온 이동을 relay가 관찰했을 때, 보낸 주소가 BCM 주소로 확인되지 않고(모름 포함) 판단 시점에 재고가 PENDING·READY면 자산 종류와 상관없이 그 재고를 DISCARDED로 바꿈. 보낸 주소가 BCM 주소면 이 분기를 건너뛰고, 연결이 먼저 성공했으면(ASSIGNED) 재고는 남음(deposit.md 3.2·3.5절, account.md 3.6절). 연결 전에 넣는 활성화·trust line용 XRP·TRX도 이 조건에 맞으면 같은 규칙을 따름. 그 자금을 어디서 보낼지는 정하지 않았고, XRP 입금 웹훅이 실제로 오는지는 확인 못 함 | 같음 |

## 7. 확인 못 한 것 — 직접 시험 또는 질문 필요

- Fireblocks Tron·XRP의 키 곡선과 파생 경로, 메인넷 경로의 coin type 칸.
- Fireblocks에서 XRP를 vault bulk `baseAssetIds`에 넣을 수 있는지, 넣으면 1 XRP 활성화와 어떻게 이어지는지.
- Fireblocks가 Tron 계정 활성화를 대신 해 주는지.
- Fireblocks XRPL trust line을 API로 만드는 정확한 호출·응답, 그 거래가 웹훅으로 오는지, trust line 지우는 API.
- Fireblocks XRPL USDC 자산 id와 전역 지원 여부. 공개 목록 legacy_id `SOL_USDC_PTHX`·`TRX_USDT_S2UZ`·`RLUSD_XRP_MNHU`의 자산을 우리 workspace에서 쓸 수 있는지.
- Fireblocks에서 Solana·Tron·XRP 토큰 입금이 실제 웹훅으로 오는지(송금·입금 시험 없음), 등록한 테스트넷 토큰(scope Local) 입금 웹훅이 오는지.
- 우리 Fireblocks workspace의 `TRX_TEST`가 Shasta인지, Gas Station 2.0인지, Solana Gasless가 켜지는지.
- Fireblocks XRP 송금에 `feeLevel`을 넣었을 때 실제 반응(명세상 범위 밖).
- Fireblocks Solana·Tron 송금의 메모 지원(문서로 확인 못 함).
- 받을 Dfns 온프렘 release에 Solana·Tron·XRPL 송금·인덱서·웹훅이 들어 있는지(DQ-10 회신은 체인별 답이 아님). XRPL 온프렘 지원 전체.
- Dfns XRPL 지갑의 기본 곡선, 개별 지갑 생성과 `deriveFrom` HD 파생. Tron 개별 지갑 `deriveFrom`.
- Dfns XRPL 입금 이벤트 `memo`에 destination tag가 담기는지.
- Dfns Solana·Tron·XRPL 입금이 실제 웹훅으로 오는지, 송금이 되는지(직접 시험 없음).
- Dfns 온프렘 HSM 경로에서 Solana 지갑을 독립 키로, 또는 bulk(HD)로 만드는 것이 대상 HSM·release에서 되는지.
- Dfns verified 목록의 체인별 USDC 수록 여부.
- Solana: EVM 키로 주소를 만들 수 있는지, solana.com 사이트의 실제 페이지 주소(429).
- Tron: 활성화 안 된 주소로 TRC-20을 보낼 때 추가 Energy, 메모 수수료의 지금 메인넷 값(문서 표는 v4.8.11), 계정 삭제가 없다는 명시 문장.
- XRPL: EVM 키로 주소를 만들 수 있는지, MPT 보유자 opt-in 없을 때 오류 코드, RLUSD 발행자 설정의 지금 원장 상태.

## 8. 등록 제안

근거 ID는 만들지 않는다. 등록할 때 사용자 승인 뒤 ID를 정한다.

| 후보 출처 | 담을 내용 | 비고 |
|---|---|---|
| https://docs.dfns.co/networks | Tier 정의, Solana·Tron·XRPL Tier-1, Delay(Solana 8·Tron 19·XRPL 5) | DFNS-CONF-01 넓히기 후보 |
| https://docs.dfns.co/networks/supported-key-formats | Solana ed25519, Tron secp256k1, XRPL 둘 다 | |
| https://docs.dfns.co/networks/xrpl | 활성화 1 XRP, `TrustSet`, reserve, destination tag는 `memo`, `Iou`·`Xls33` 금액 단위 | |
| https://docs.dfns.co/networks/tron | 활성화, Fee Sponsor 미지원·자원 위임, Estimate Fees 미지원 | |
| https://docs.dfns.co/networks/solana | `createDestinationAccount` ATA 생성, rent 부담, blockhash 유효 시간, durable nonce | |
| https://docs.dfns.co/guides/developers/create-wallets · https://docs.dfns.co/openapi.yaml | bulk-create `networks` 배열(같은 주소 형식끼리)·`count` 의미·지원 네트워크(XRPL 없음), `AcceptInboundAsset` | DFNS-WALLET-06은 2026-12-11에 고침(bulk-create 요청 모양·지원 네트워크), `AcceptInboundAsset`은 갱신 후보 |
| https://docs.dfns.co/features/fee-sponsors | 지원 네트워크(Solana 있음, Tron·XRPL 없음) | DFNS-FEE-01 보강 후보 |
| docs/vendor/source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md 1.1절 | 온프렘 bulk-create의 체인 범위(EVM·Tron·Solana)와 독립 키 권장 | DFNS-ANS-01 보강 후보 |
| https://support.fireblocks.io/hc/en-us/articles/21920810203164 · https://support.fireblocks.io/hc/en-us/articles/15085568581916 | Solana 토큰 wallet 온체인 거래 없음, 받는 쪽 토큰 계정 자동 생성·rent | |
| https://support.fireblocks.io/hc/en-us/articles/6407661908124 | TRON bandwidth·energy, 계정 생성 1 TRX, USDT 수수료 차이 | |
| https://support.fireblocks.io/hc/en-us/articles/17003160162332 · https://support.fireblocks.io/hc/en-us/articles/360011700780 · https://support.fireblocks.io/hc/en-us/articles/10014355343516 | XRP 활성화, trust line 생성 조건·자동 삭제 문구, 계정 닫기 미지원 | |
| https://developers.fireblocks.com/api-reference/blockchains-&-assets/register-an-asset · https://support.fireblocks.io/hc/en-us/articles/6641659764508 | 토큰 등록 지원 체인(Ripple 없음), XRPL 토큰은 Support 요청 | |
| https://support.fireblocks.io/hc/en-us/articles/6976727692956 · https://developers.fireblocks.com/docs/validate-balances | Solana·Tron 입금 자동 인식, `COMPLETED` 뒤 잔고 이벤트 없을 수 있음 | |
| https://developers.fireblocks.com/docs/gas-management · https://support.fireblocks.io/hc/en-us/articles/9378061609884 | Gasless는 EVM·Solana만, TRON은 Gas Station(2.0에서만) | |
| https://www.fireblocks.com/supported-assets | 메인넷 자산 legacy_id(`SOL_USDC_PTHX`·`TRX_USDT_S2UZ`·`RLUSD_XRP_MNHU`)와 항목 id(UUID) | 페이지 HTML의 레코드가 출처 |
