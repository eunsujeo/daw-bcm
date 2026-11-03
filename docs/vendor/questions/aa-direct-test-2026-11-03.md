# 기록 — 직접 시험: Safe 4337 주인 키 교체·nonce 키 병렬·입금의 보낸 주소 (Fireblocks·Dfns, 2026-11-03)

> 같은 스마트 계정 주소에서 주인 키를 Dfns 키에서 Fireblocks 키로 바꿀 수 있는지, 한 계정에서 nonce 키가 다른 userOp를 나란히 보낼 수 있는지, 스마트 계정이 보낸 토큰 입금의 보낸 주소가 벤더 기록에 어떻게 잡히는지 보려고 사용자 지시(2026-11-03, 벤더 sandbox 실호출 허가)로 impl 세션이 실행했다.
> 실행: 2026-11-03 04:43:50Z~04:51:34Z, 시험 3은 04:53:05Z~05:01:35Z.
> 환경: Base Sepolia(chainId 84532). Fireblocks 테스트넷 workspace(API 환경 US). Dfns SaaS sandbox. 온프렘 release·메인넷은 보지 않았다.
> 계약(Safe 배포 기록의 주소, 두 테스트넷 모두 코드 있음을 `eth_getCode`로 확인): EntryPoint v0.7 `0x0000000071727De22E5E9d8BAf0edAc6f37da032`, Safe4337Module v0.3.0 `0x75cf11467937ce3F2f357CE24ffc3DBF8fD5c226`(`SUPPORTED_ENTRYPOINT()` = EntryPoint v0.7), SafeModuleSetup `0x2dd68b007B46fBe91B9A7c3EDa5A7a1063cB5b47`, SafeProxyFactory v1.4.1 `0x4e1DCf7AD4e460CfD30791CCC4F9c8a4f820ec67`, SafeL2 v1.4.1 `0x29fcB43b46531BcA003ddC8FCB67FFE91900C762`.
> 계정: Safe(주인 1명·문턱 1, Safe4337Module을 모듈·fallback handler로). 시험 1 Safe `0xb170…5a50`(처음 주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키), 시험 2 Safe `0x4e4a…b708`(주인 = 같은 Dfns 키).
> 서명: userOp마다 Safe4337Module의 SafeOp EIP-712(도메인 `chainId`·`verifyingContract` = 모듈). Dfns는 `kind` `Eip712`(`network` `BaseSepolia`), Fireblocks는 vault 10의 `TYPED_MESSAGE` `EIP712`(정책상 허용된 vault — 서명만 했고 vault 10 자금은 움직이지 않았다). 해시 서명(`Hash`·`RAW`)은 쓰지 않았다.
> 번들러: 키 없는 공개 엔드포인트 `https://public.pimlico.io/v2/84532/rpc`. paymaster는 쓰지 않았다.
> 자금: Fireblocks 시험 vault 92에서 Safe 둘에 ETH 0.003·USDC 0.05/0.03. 받는 쪽은 Fireblocks 시험 vault 106, 시험 3은 Dfns 시험 지갑 `0x95a3…d136`(Base Sepolia)도. 토큰은 USDC(Circle 테스트넷)만.
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T*`(실행마다 폴더)·`state.json`, 시험 코드 `safe4337.py`·`safe1.py`·`safe2.py`·`dfnsnum.py`·`safe3*.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | vault 92에서 시험 1 Safe 주소(배포 전, 팩토리 `createProxyWithNonce`를 `eth_call`로 계산)에 ETH 0.003·USDC 0.05 | 둘 다 `COMPLETED` |
| T2 | (Dfns) 시험 1 Safe의 첫 userOp: 계정 생성 + USDC 0.01 → vault 106. Dfns `Eip712` 서명 | 성공(R1) |
| T3 | (Dfns) 같은 Safe에서 `swapOwner(0x…01, Dfns 주소, vault 10 주소)`를 부르는 userOp. Dfns `Eip712` 서명 | 성공(R2) |
| T4 | (FB) 같은 Safe에서 USDC 0.01 → vault 106. vault 10 `TYPED_MESSAGE` `EIP712` 서명 | 성공(R3) |
| T5 | (Dfns) 같은 Safe에서 USDC 0.01 → vault 106. 옛 주인 Dfns `Eip712` 서명 | 번들러 거절(R4) |
| T6 | EntryPoint `balanceOf`로 계정 예치금 읽기 | R5 |
| T7 | vault 92에서 시험 2 Safe에 ETH 0.003·USDC 0.03, 첫 userOp로 계정 생성 + USDC 1단위(키 0) | 성공 |
| T8 | (Dfns) nonce 키가 다른 userOp 5개(각 순번 0, USDC 1~5단위)를 미리 서명해 동시에 제출 | R6 |
| T9 | (Dfns) 한 키의 순번 0·1, 그리고 다른 한 키의 순번 0~3을 앞 응답을 받자마자 다음 것으로 제출 | R7 |
| T10 | (Dfns) 키가 다른 16개(순번 0) + 한 키의 순번 0~7, 모두 24개를 동시에 제출 | R8 |
| T11 | (Dfns) 서명만: `Eip712` message의 uint 값을 JSON 숫자·문자열로 | R9 |
| T12 | 주인 Dfns 지갑 주소의 Base Sepolia ETH 잔고 읽기(시험 전) | R13 |
| T13 | (시험 3) 시험 2 Safe에서 userOp 둘: USDC 0.001 → Dfns 시험 지갑 `0x95a3…d136`, USDC 0.002 → vault 106. 공개 번들러 경유. 바깥 거래와 영수증의 USDC Transfer 로그 읽기 | R10·R11 |
| T14 | (시험 3) Dfns 지갑 이력(`GET /wallets/{walletId}/history`), Fireblocks 들어온 거래 목록(`GET /v1/transactions?destId=106&destType=VAULT_ACCOUNT`)·단건 조회 | R10·R11 |
| T15 | (시험 3) Dfns 웹훅 사건(`GET /webhooks/{webhookId}/events`, 쪽 넘김), Fireblocks 웹훅 목록·알림 목록·알림 상세(`GET /v1/webhooks/{id}/notifications`·`…/{notificationId}`) | R12 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (계정 생성 + 이동) Safe4337Module `getOperationHash` 값과 로컬 SafeOp EIP-712 해시가 같았다(T2~T5 모두). Dfns `Eip712` 서명이 Dfns 지갑 주소로 복원됐다. 거래 `0xc51f…c143`에서 계정 생성과 USDC 0.01 이동이 함께 됐다(Safe −10000·vault 106 +10000). 가스 추정은 주인이 아닌 키로 만든 임시 서명(앞 12바이트 0 = `validAfter`·`validUntil` 0)으로 됐다. 영수증 userOp 가스 비용 약 0.0000027 ETH. |
| R2 | (주인 교체) 거래 `0x14d6…0e1d`, userOp success true. 교체 전 `getOwners()` = Dfns 지갑 주소, 교체 뒤 = vault 10 주소. Safe 주소와 코드 길이(171바이트)는 그대로였다. 코드 바이트 전체는 비교하지 않았다. |
| R3 | (새 주인) vault 10 `TYPED_MESSAGE`가 `COMPLETED`, 서명이 vault 10 주소로 복원됐다. 거래 `0x8b09…29dc`에서 USDC 0.01이 움직였다(Safe −10000·vault 106 +10000). |
| R4 | (옛 주인) 가스 추정은 됐고, Dfns 서명을 붙인 제출은 `-32507` "UserOperation reverted with reason: AA24 signature error"로 거절됐다. 잔고는 그대로였다. |
| R5 | (예치금) 시험 뒤 EntryPoint v0.7 `balanceOf`(시험 1 Safe) = 296482450000 wei. 어제 계정(SimpleAccount, EntryPoint v0.8)도 예치금이 남아 있었다(1091352950000·1194685750000 wei). 주인 교체 userOp(T3) 앞뒤로 계정 ETH 잔고 차이는 0이었다. userOp 앞뒤 예치금은 비교하지 않았다. |
| R6 | (키 다른 5개) 5개 모두 받았고 모두 success true. 번들 거래 3개·블록 2개(53796950·53796951)에 들어갔고, 들어간 순서는 키 0·4·2·1·3이었다(제출 순서와 다름). Safe USDC는 −15(1+2+3+4+5)였다. Safe4337Module은 0이 아닌 nonce 키를 막지 않았다. |
| R7 | (같은 키 연달아) 순번 0·1(0.65초 간격), 순번 0~3(약 0.7초 간격) 모두 받았고 순번마다 다른 블록에 순서대로 들어갔다. Base Sepolia 블록 간격이 1초보다 짧아, 다음 순번을 보낼 때 앞 순번이 이미 블록에 들어갔는지는 가리지 못했다. |
| R8 | (24개 동시) 키가 다른 16개와 한 키의 순번 0은 받았고, 같은 키 순번 1~7은 `-32500` "UserOperation reverted with reason: AA25 invalid account nonce"로 거절됐다. 받은 17개는 한 블록(53797590)의 번들 거래 3개(10·5·2개)에 들어갔고 모두 success true였다. 한 계정에 17개까지는 개수로 거절된 것이 없었고, 개수 한도는 보지 못했다. 앞선 시도에서 userOp마다 `pimlico_getUserOperationGasPrice`를 부르자(약 25번) "Public API key rate limit exceeded"를 받아 가스 가격을 한 번만 읽도록 바꿨다. |
| R9 | (Dfns 큰 수) `Eip712` message의 uint를 JSON 숫자로 주면 2^53−1·2^32는 `Signed`, 2^53·2^53+1·2^63·2^64는 400 "overflow"였다. 2^53·2^64를 10진 문자열로 주면 `Signed`였다. nonce 키가 0이 아니면 nonce는 2^64 이상이라 문자열로 넣었고, T8~T10의 서명은 모두 `Signed`였다. |
| R10 | (보낸 주소 — Dfns) 바깥 거래 `0x2f32…bfea`의 from은 번들러 EOA `0x4337…001d`, to는 EntryPoint였다. USDC Transfer 로그(logIndex 7)의 from은 Safe `0x4e4a…b708`이었다. 받는 Dfns 지갑 이력 한 줄: `kind` `Erc20Transfer`, `direction` `In`, `status` `Confirmed`, `from` = Safe 주소, `to` = 받는 지갑, `value` "1000", `index` "7", `txHash` = 바깥 거래, `blockNumber`, `fee` "953718029314". 번들러 EOA는 이 줄의 어느 칸에도 없었다. |
| R11 | (보낸 주소 — Fireblocks) 바깥 거래 `0x25fd…bee6`의 from은 번들러 EOA `0x4337…aaa1`(R10과 다른 EOA), USDC Transfer 로그(logIndex 21)의 from은 Safe였다. vault 106의 들어온 거래: `operation` `TRANSFER`, `status` `COMPLETED`, `source` = {`type` `UNKNOWN`, `name` "External", `id`·`subType` 빈 값}, `sourceAddress` = Safe 주소, `destination` = vault 106, `destinationAddress` = vault 106 주소, `amount` 0.002, `blockchainIndex` "21", `blockchainInfo.evmTransferType` `TOKEN`, `assetType` `ERC20`, `signedBy`·`createdBy` 빈 값, `networkFee` 있음. 번들러 EOA는 응답 어디에도 없었다. 단건 조회도 같았다. |
| R12 | (웹훅) Fireblocks 알림 목록에 R11 거래의 `transaction.created`·`transaction.status.updated`가 있었다. 목록·상세 응답에는 `id`·`eventType`·`resourceId`(거래 id)·`status`·시각만 있고 본문은 없었다. Dfns 웹훅 `wallet.blockchainevent.detected`(사건 시각 04:53:20Z, 보낸 시각 05:00:34Z, 응답 200, 1회)가 왔다. `blockchainEvent`의 `from` = Safe 주소, `to` = 받는 지갑, `kind` `Erc20Transfer`, `direction` `In`, `index` "7" 등 칸은 R10의 지갑 이력 줄과 같았고, 번들러 EOA는 없었다. 그 전 04:49Z 서명 사건들도 04:55Z 넘어 보내져, 이 시험 동안 Dfns 웹훅 전달은 수 분씩 늦었다. |
| R13 | (주인 EOA) 주인 Dfns 지갑 `0x0d5b…e4e8`의 Base Sepolia ETH 잔고는 0이었다. 그 키로 서명한 userOp가 실행됐다(R1·R2). |

## 정리하지 않은 것
- 같은 키 다음 순번을 앞 순번이 확실히 대기 중일 때 받는지는 가리지 못했다(R7).
- 번들러의 계정별 대기 개수 한도는 보지 못했다(R8).
- Fireblocks `TYPED_MESSAGE`에 2^53 이상 uint를 넣는 경우는 시험하지 않았다(T4는 nonce 키 0).
- 주인 교체 뒤 Dfns 주소 감시는 보지 않았다.
- 여러 계정의 userOp가 바깥 거래 하나에 섞이는 경우는 보지 않았다(받은 번들은 이 계정 userOp만 봤다).
- 시험 뒤 남은 것: Safe 둘(시험 1 주인 = vault 10 키, 시험 2 주인 = Dfns 키)의 남은 시험 자금.
