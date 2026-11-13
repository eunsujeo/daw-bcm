# 기록 — 직접 시험: 계정 추상화(ERC-4337·EIP-7702) (Fireblocks·Dfns, 2026-11-02)

> 두 벤더 키로 4337 스마트 계정과 7702 위임을 쓸 수 있는지, 두 토큰 이동을 한 거래로 묶을 수 있는지, 하나가 실패하면 둘 다 되돌아가는지, 벤더 쪽에 기록·조회·웹훅이 남는지 보려고 사용자 지시(2026-11-02, 벤더 sandbox 실호출 허가)로 impl 세션이 실행했다.
> 실행: 2026-11-02 08:15:30Z~08:38:07Z, T19만 08:42:32Z(원 기록 `runs/20261102T084232Z-owner-probe/`).
> 환경: Ethereum Sepolia(T1~T16·T19), Base Sepolia(T17·T18). Fireblocks 테스트넷 workspace(API 환경 US). Dfns SaaS sandbox. 온프렘 release·메인넷은 보지 않았다.
> 계약: EntryPoint v0.8 `0x4337084D9E255Ff0702461CF8895CE9E3b5Ff108`, SimpleAccountFactory v0.8 `0x13E9ed32155810FDbd067D4522C492D6f68E5944`, Simple7702Account v0.8 `0x4Cd241E8d1510e30b2076397afc7508Ae59C66c9`(eth-infinitism 배포 기록의 주소, 두 네트워크 모두 코드 있음을 `eth_getCode`로 확인). 번들러는 키 없는 공개 엔드포인트 `https://public.pimlico.io/v2/<chainId>/rpc`. paymaster는 키가 필요해 쓰지 않았고 스마트 계정이 가스를 냈다.
> 토큰: USDC(Circle 테스트넷)와 시험 토큰 TKRW(decimals 6, 이 시험에서 배포 — Sepolia `0x9f78221914267b88e446f20ed6a2361c269073f6`, Base Sepolia는 스마트 계정마다 하나). 시험 지갑에 KRWK 잔고가 없어 TKRW로 대신했다.
> 지갑: Dfns 시험 지갑 `0x0d5b…e4e8`(자금·서명 키), Dfns HD 시험 지갑 둘(7702 시험, 위임된 채로 남음), Fireblocks 시험 vault 92(자금), vault 10(정책상 TYPED_MESSAGE가 허용된 vault — 서명에만 썼고 체인 거래는 없음), 받는 쪽은 Dfns 지갑 `0x3156…8bc7`·Fireblocks vault 106.
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/`(실행마다 폴더, 원 요청·응답 번호 파일)·`state.json`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (Dfns) Generate Signature(`POST /keys/{keyId}/signatures`) `kind` `Hash`·`Eip191`·`Eip712`·`Eip7702`, 처음엔 `network` 없이 | `Hash`만 서명됨, 나머지 셋은 400(R1) |
| T2 | (Dfns) T1의 셋을 `network` `EthereumSepolia`를 넣어 다시 | 넷 다 `Signed`(R1) |
| T3 | (FB) vault 92에서 `RAW`(해시)·`RAW`(7702 위임 해시)·`TYPED_MESSAGE`(`EIP191`·`EIP712`) | 넷 다 `BLOCKED`/`BLOCKED_BY_POLICY`(R2) |
| T4 | (FB) workspace 정책 읽기(`GET /v1/policy/active_policy?policyType=…`) — 바꾸지 않음 | 규칙 확인(R2) |
| T5 | (Dfns) SimpleAccount(주인 = Dfns 지갑 키)로 userOp 하나: 계정 생성 + `executeBatch`(USDC 0.01·TKRW 1). userOp 해시를 `Hash`로 서명, 공개 번들러로 제출 | 성공(R3) |
| T6 | (Dfns) 같은 계정, TKRW를 잔고보다 많이 보내는 묶음. EIP-712(`Eip712`)로 서명 | 번들러 거절 → Dfns 지갑이 `handleOps`를 직접 보냄, userOp 실패·둘 다 안 움직임(R4) |
| T7 | (FB) SimpleAccount(주인 = vault 10 키)로 T5와 같은 묶음. userOp를 `TYPED_MESSAGE` `EIP712`로 서명 | 성공(R5) |
| T8 | (FB) T7 계정으로 T6과 같은 실패 묶음 | T6과 같음(R5) |
| T9 | (Dfns) ETH 0인 HD 시험 지갑에서 Sign and Broadcast `kind` `UserOperations`(USDC 0.01·TKRW 1) + `feeSponsorId`(org의 기존 대납자) | 성공, type 4 거래 하나(R6) |
| T10 | (Dfns) T9 지갑에서 TKRW를 잔고보다 많이 보내는 `UserOperations` | 체인에 보내기 전 `Failed`(R7) |
| T11 | (Dfns) 다른 HD 시험 지갑이 `Eip7702`로 Simple7702Account 위임 서명(nonce = 지갑 nonce + 1) → Sign and Broadcast `type` 4, `authorizationList`, 받는 주소 = 자기 자신, `data` = `executeBatch`(USDC 0.01·TKRW 1) | 성공(R8) |
| T12 | (Dfns) T11 지갑에서 type 2 거래로 자기 자신에게 실패 묶음(`gasLimit` 직접) | 체인에서 되돌려짐, `Failed`(R8) |
| T13 | (FB) 빈 기존 시험 vault 10211에 USDC 0.02를 넣고, 거기서 vault 106으로 USDC 0.01 `useGasless` `true` | 400 code 1455(R9) |
| T14 | (Dfns) 스마트 계정 둘에 주소 감시(`POST /address-watches`) — T5 전에 만듦 | 둘 다 `Active`(R10) |
| T15 | (Dfns) 지갑 이력(`GET /wallets/{walletId}/history`)·자산·주소 감시 자산·이력·`blockchain-events`·웹훅 사건(`GET /webhooks/{webhookId}/events`) 읽기 | R10·R11 |
| T16 | (FB) vault 106의 들어온 거래 목록(`GET /v1/transactions?destId=106&destType=VAULT_ACCOUNT`) 읽기 | R12 |
| T17 | (Base Sepolia) vault 92에서 스마트 계정 둘(주소는 Sepolia와 같음)에 ETH 0.004·USDC 0.05. 각 계정이 첫 userOp로 계정 생성 + CREATE2로 TKRW 배포(자기에게 발행) | 둘 다 성공(R13) |
| T18 | (Base Sepolia) 두 계정으로 T5·T6과 같은 성공·실패 묶음, 받는 쪽 vault 106. 서명은 Dfns `Hash`·FB `TYPED_MESSAGE` `EIP712` | 성공 둘·실패 둘(R13) |
| T19 | SimpleAccount v0.8 구현·Simple7702Account 코드에서 주인 변경 함수 선택자 찾기 | R14 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (Dfns 서명) `Hash`는 `network` 없이 서명됐다. `Eip191`·`Eip712`·`Eip7702`는 `network`가 없으면 400 "missing 'network' or 'blockchainKind'"였고, 넣으면 `Signed`였다. 넷 다 응답의 `r`·`s`·`recid`로 복원한 주소가 지갑 주소와 같았다(해시는 각 표준대로 로컬 계산). T5·T6의 userOp 서명 요청에는 웹훅 `wallet.signature.requested`·`wallet.signature.signed`가 왔다. |
| R2 | (FB 서명 막힘) T3 넷 다 `BLOCKED_BY_POLICY`. 정책에 `RAW_SIGNING` 규칙이 0개, `TYPED_MESSAGE` 규칙은 vault 10(시작자 누구나)·vault 0(특정 사용자)뿐이었다. `UPGRADE` 규칙("Auto Upgrade VAs to EIP7702 …")과 시작자가 `gasless-orchestrator`인 `CONTRACT_CALL` 규칙("Gasless Policy")도 있었다. |
| R3 | (4337, Dfns 키) 번들러 가스 추정은 복원되는 더미 서명이어야 했다(s가 큰 값이면 AA23 `0xd78bce0c`, 복원 안 되는 값이면 AA23 `0xf645eedf`). EntryPoint `getUserOpHash` 값과 로컬 EIP-712 해시(도메인 `ERC4337`·`1`)가 같았다. 거래 `0x5eef…07ba`에서 계정 생성과 두 이동이 함께 됐다(USDC −10000·TKRW −1000000, 받는 쪽 같은 양). userOp 가스비는 약 0.00122 ETH(`actualGasCost` `0x452430be82aca`), 계정 ETH는 약 0.00155 줄었다(차액은 EntryPoint 예치금). Dfns에는 서명 요청만 남고 체인 거래는 Dfns 거래가 아니다. |
| R4 | (4337 실패) 공개 번들러는 실행이 되돌려질 userOp를 "Internal error from bundler"(-32603)로 받지 않았다(Dfns 키 묶음 세 번, Fireblocks 키 묶음 한 번). 같은 서명된 userOp를 Dfns 시험 지갑이 EntryPoint `handleOps`로 보내자 거래 `0x1773…2e53`은 체인 status 1, Dfns 상태 `Confirmed`였고, `UserOperationEvent`의 success는 false였다. USDC·TKRW 둘 다 움직이지 않았고 계정 ETH만 줄었다. Dfns 지갑 이력에는 EntryPoint가 번들러에게 돌려준 가스(`NativeTransfer` In, index `internal:3`)가 남았다. |
| R5 | (4337, FB 키) vault 10의 `TYPED_MESSAGE` `EIP712`가 `COMPLETED`, `signedMessages`의 서명이 vault 10 주소로 복원됐다. 성공 묶음은 거래 `0x4536…9014`에서 둘 다 움직였다. 실패 묶음은 R4와 같았다(번들러 거절 → Dfns 지갑이 `handleOps`, 거래 `0xac9f…f3a`, success false, 둘 다 안 움직임). Fireblocks에는 `TYPED_MESSAGE` 거래만 남았다. |
| R6 | (7702, Dfns 대납) 거래 `0x7c02…001b`는 type 4, 받는 주소는 보낸 지갑 자신이었고 로그 2개(두 이동)였다. 끝난 뒤 지갑 코드는 `0xef0100a34e1e389097409aa65ff374af50b402e4a8f5c3`(위임 대상 `0xa34e…f5c3`) — Fee Sponsor 문서·블로그의 계약 주소 `0xbd77…b569`와 달랐다. 지갑 ETH는 0 그대로였다. |
| R7 | (7702 대납 실패) 생성 응답부터 `Failed`, `reason` "balance", txHash 없음. 아무것도 움직이지 않았다(체인에 나간 실패 묶음은 이 경로에서 보지 못했다). |
| R8 | (7702, Dfns type 4) Dfns가 `Eip7702` 서명(nonce 1)과 `type` 4·`authorizationList`(`chainId`·`address`·`nonce`·`signature` = 응답의 `encoded`) 요청을 받았다. 거래 `0xd02c…3142`에서 위임과 두 이동이 함께 됐고, 지갑 코드는 `0xef0100` + Simple7702Account 주소가 됐다. 실패 묶음 거래 `0x57b2…84de`는 체인 status 0, Dfns `Failed`·`reason` "execution reverted", 둘 다 안 움직였다. |
| R9 | (FB Gasless) `useGasless` `true` 요청이 400 code 1455 "Missing Gasless configuration"으로 거절됐다(R2의 정책 규칙이 있어도). vault 주소의 코드는 그대로 비어 있었다. Fireblocks 거래 생성 요청 칸(OpenAPI 1.6.2)에는 `authorizationList` 같은 7702 칸이 없다. |
| R10 | (Dfns 주소 감시) 스마트 계정 두 주소의 감시는 `Active`였고, 자산 조회가 USDC·TKRW·ETH 잔고를 체인 값과 같게 보였으며, 이력에 userOp 안의 이동(예: 계정 → EntryPoint 가스 `NativeTransfer`, index `internal:1.1.2`)이 있었다. 웹훅 `address_watch.blockchain_event.transfer.confirmed`가 왔다. `GET /address-watches/{id}/blockchain-events`는 빈 목록이었다. |
| R11 | (Dfns 지갑 이력) 받는 Dfns 지갑 이력에 T5·T9·T11의 이동이 `Erc20Transfer` In으로 이동마다 한 줄씩 있었다(보낸 주소 = 스마트 계정 또는 7702 지갑, index는 로그 번호). 7702 지갑(T9·T11)의 이력에는 같은 이동이 `Erc20Transfer` Out으로 있었다. 웹훅 `wallet.blockchainevent.detected`가 왔다. T5·T6의 스마트 계정 주소는 Dfns 지갑이 아니라 지갑 이력에는 없다(주소 감시로만 보임). |
| R12 | (FB 들어온 거래) vault 106에 T7의 USDC 0.01이 `TRANSFER`·`COMPLETED`·`source.type` `UNKNOWN`·`sourceAddress` = 스마트 계정 주소·`blockchainIndex` 16으로 나왔다. 같은 거래의 TKRW 이동은 목록에 없었다(workspace 자산 아님). 스마트 계정 주소 자체를 감시하는 API는 찾지 못했다. |
| R13 | (Base Sepolia) 두 계정 모두 계정 생성 + TKRW 배포가 userOp 하나로 됐고, 성공 묶음은 둘 다 움직였다. 실패 묶음은 이번엔 공개 번들러가 받아 체인에 올렸고(`0xc1d5…91e7`·`0x3eb4…a2a2`) userOp success false, 둘 다 안 움직였다. vault 106에 두 계정의 USDC 0.01이 `UNKNOWN` 출발 들어온 거래로 나왔다. 영수증의 userOp 가스 비용은 약 0.00000077~0.00000097 ETH였고, 같은 실행에서 조회한 계정 ETH 잔고 차이는 0이었다(까닭은 확인하지 않았다). |
| R14 | (주인 변경) 팩토리 `accountImplementation()`이 돌려준 SimpleAccount v0.8 구현 `0x2842…9ec3`과 Simple7702Account의 Sepolia 코드에서 찾았다. SimpleAccount 구현에는 `transferOwnership`·`changeOwner`·`setOwner`가 없고 `upgradeToAndCall`·`initialize`가 있다. Simple7702Account에는 셋 다 없다. 주인 교체는 시험하지 않았다. |

## 정리하지 않은 것
- Fireblocks `RAW` 서명과 Universal Gasless는 workspace 설정(정책 규칙·Console 설정)이 없어 보지 못했다. 설정을 바꾸지 않았다.
- 공개 번들러가 실패 userOp를 Sepolia에서는 거절하고 Base Sepolia에서는 받은 까닭은 알 수 없다.
- 4337 계정의 주인 교체(벤더를 바꿔도 주소 유지)는 시험하지 않았다.
- 시험 뒤 남은 것: 7702 위임된 Dfns HD 시험 지갑 둘, Dfns 주소 감시 둘, 스마트 계정 둘(두 네트워크)의 남은 시험 자금.
