# 기록 — 직접 시험: Fireblocks Universal Gasless(EIP-7702) 대납 송금 (2026-11-05)

> ETH가 0인 Fireblocks vault가 `useGasless`만 켜서 USDC를 보낼 수 있는지, 체인과 두 벤더 기록에 무엇이 남는지 보려고 사용자 지시(2026-11-05, sandbox 쓰기 허가)로 impl 세션이 실행했다. Dfns 시험 [dfns-fee-sponsor-7702-direct-test-2026-11-04.md](dfns-fee-sponsor-7702-direct-test-2026-11-04.md)·[dfns-7702-delegation-direct-test-2026-11-05.md](dfns-7702-delegation-direct-test-2026-11-05.md)과 같은 항목으로 보고 끝에 비교 표를 둔다.
> 실행: 2026-11-05 00:42:29Z~00:52:41Z(한국 시각 09:42~09:52), 시험 전 상태 읽기부터 릴레이 거래 상세 조회까지.
> 환경: Ethereum Sepolia(chainId 11155111). Fireblocks 테스트넷 workspace(API 환경 US, 공유), Dfns SaaS sandbox. 온프렘·메인넷은 보지 않았다.
> workspace 설정(사용자가 콘솔에서 함, 시험이 바꾸지 않음): Gasless EVM 켬, Relay = This workspace / vault MOB_TEST(id 23), Vault accounts usage = Off by default(송금마다 `useGasless`로 켬), 정책 Vault account upgrade(Any·Allow), Contract call 정책 'Gasless Policy'(시작자 Gasless-Orchestrator)의 서명자에 우리 API user.
> 보내는 쪽: 우리 계약 시험이 만든 vault 10211 `0xe1C9…5111`(ETH 0, code 없음, nonce 0). USDC는 vault 92에서 넣음.
> 받는 쪽: Dfns 받는 지갑 `0x3156…0bc7`(Ethereum Sepolia), Fireblocks에선 `ONE_TIME_ADDRESS`로 지정.
> 웹훅: Fireblocks 알림 목록 API(본문 없는 메타데이터)와 Dfns 웹훅 사건 목록 API로 읽음. 시험이 만들거나 지우지 않았다.
> 관찰은 이 workspace·sandbox·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261105T004*-fbg*`·`20261105T005*-fbg*`·`state.json`의 `FBG`·`FBG_BASE`, 시험 코드 `fbg.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거: FB-TX-55(R2, 보조 R1·R3·R4·R5·R7)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 문서에서 찾은 것(2026-11-05)

| 항목 | 문서 내용 |
|---|---|
| 지원 체인 | 헬프센터 [Universal Gasless integrated chains](https://support.fireblocks.io/hc/en-us/articles/21285504712988-Universal-Gasless-integrated-chains) 테스트넷 표에 Ethereum Sepolia(11155111)·Base Sepolia(84532)가 있다. Early Access 기능이다. |
| 설정 | 헬프센터 [Configure Universal Gasless transaction fueling](https://support.fireblocks.io/hc/en-us/articles/19948348855964-Configure-Universal-Gasless-transaction-fueling): Settings > General > Gasless transactions fueling > EVM > Universal Gasless, Vault account upgrade 규칙, 릴레이 workspace의 Contract call 규칙(시작자 Gasless-Orchestrator, 시작자 ≠ 서명자). |
| 업그레이드 | 헬프센터 [Universal Gasless](https://support.fireblocks.io/hc/en-us/articles/19948199000092-Universal-Gasless): 첫 가스리스 거래 때 vault가 EIP-7702로 스마트 컨트랙트 지갑이 된다. 위임 계약 주소는 문서에 없다. |
| 위임 해제·다른 계약 위임 | OpenAPI(java-sdk v34)에 7702 위임·해제 칸이나 API가 없다(`UPGRADE`는 정책 작업 종류로만 나옴). 헬프센터 Gasless 문서에도 없다. 담당자 회신(2026-09-07, 이전 프로젝트 사본): "Once you upgrade a vault to EIP7702 you cant reverse it". |
| 응답 칸 | OpenAPI v34 `GaslessInfo`: `isMetaTx`·`relayTenantId`·`relayTenantName`·`relayVaultAccountId`, 메타 거래엔 최상위 `fee`를 빼고 `feeInfo`를 쓴다고 적혀 있다. `feeInfo.paidByRelay`·`relayType`은 OpenAPI에서 찾지 못했다. |
| 오류 1455 | API error codes: "Missing Gasless configuration — Gasless transactions aren't set up for this workspace/asset." |

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T0 | 설정 바꾸기 전(Vault accounts usage = None): vault 10211 → Dfns 받는 지갑 USDC 0.01 `useGasless: true`, Ethereum Sepolia(00:44:26Z)·Base Sepolia(00:45:43Z, 받는 쪽 Dfns Base 시험 지갑 `0x95a3…d136`) | 두 체인 모두 400 `{"message": "Missing Gasless configuration", "code": 1455}`, 거래 생성 안 됨(R1) |
| T1 | 사용자가 usage를 Off by default로 바꾼 뒤 같은 요청, Ethereum Sepolia(00:48:56Z) | `COMPLETED`(R2~R6) |
| T2 | 같은 요청 한 번 더(00:50:14Z) | `COMPLETED`(R2~R6) |
| T3 | 같은 요청에서 `useGasless: false`(00:51:25Z) | `FAILED`(R7) |
| T4 | Fireblocks 거래 조회(송금·릴레이 쪽)·txHash 조회·MOB_TEST source·dest 목록·웹훅 알림 목록, Dfns 받는 지갑 이력·웹훅 사건(00:51:44Z~00:52:22Z) | R4~R8 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (설정 전) 1455로 거절돼 거래가 없었다. vault code·nonce, MOB_TEST 잔고 모두 그대로였다. 11-02 시험([aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md) R9)과 같은 오류다. |
| R2 | (체인) T1 거래 `0x3626…db62`: type 4, `from` = MOB_TEST 주소 `0x6285…7636`(nonce 164), `to` = vault 주소, `authorizationList` 하나(`address` `0x0000fb77…b16b`, `nonce` 0), 입력 선택자 `0xe9ae5c53`(`execute(bytes32,bytes)`), status 1, gasUsed 421,658. T2 거래 `0x4ffb…9b4e`: type 2, `authorizationList` 없음, `from`·`to`·선택자는 T1과 같음(nonce 165), gasUsed 186,040. 두 거래 모두 로그는 USDC Transfer 하나, 로그의 `from` = vault 주소(logIndex 9·231). T1 뒤 vault code는 `0xef01000000fb7702036ff9f76044a501ac1aa74cbab16b`, 주소는 그대로. 위임 계약 `0x0000fb77…b16b`에는 code(7,314바이트)가 있다. |
| R3 | (잔고) vault ETH 0 그대로, USDC만 0.01씩 줄었다. vault nonce는 T1에서 0 → 1(위임 nonce 0 사용), T2에선 그대로. MOB_TEST ETH는 T1에 0.000423766297589844, T2에 0.00018697020353476 줄었다(거래 수수료와 같음). |
| R4 | (Fireblocks 송금 거래) T1·T2: `TRANSFER`, `source` vault 10211, `destination` `ONE_TIME_ADDRESS`, `sourceAddress` = vault 주소, `txHash` = 위 체인 거래, `blockchainIndex` = logIndex(9·231), `blockInfo.blockHeight`, `feeCurrency` `ETH_TEST5`. `feeInfo`는 생성 직후(`QUEUED`)부터 `paidByRelay: true`·`relayId: "23"`·`relayType: "LOCAL"`이었고, `COMPLETED`에서 `feeInfo.networkFee`와 최상위 `networkFee`·`fee`는 MOB_TEST가 실제로 낸 값과 같았다. `gaslessInfo` 칸은 다섯 거래(T1·T2 송금·릴레이, T3) 모두 없었다. 폴링(3초)에서 본 상태: `QUEUED` → `PENDING_SIGNATURE` → `BROADCASTING`/`QUEUED_FOR_BROADCAST` → `CONFIRMING`/`PENDING_BLOCKCHAIN_CONFIRMATIONS` → `COMPLETED`/`CONFIRMED`. |
| R5 | (릴레이 쪽 거래) 송금마다 MOB_TEST에 거래가 하나 더 생겼다: `CONTRACT_CALL`·`COMPLETED`, `assetId` `ETH_TEST5`, `source` vault 23, `destination` vault 10211, `amount` 0, `createdBy` `gasless-orchestrator`, `signedBy` = 송금 거래를 만든 우리 API user ID, `externalTxId` = 송금 거래 ID, 같은 `txHash`, `blockchainIndex` 없음, `extraParameters.contractCallData`(execute 호출 데이터). T1 쪽에만 `extraParameters.eip7702Authorizations`(`address` `0x0000Fb77…b16b`, `nonce` 0, `chainId` 11155111, `isDelegationInfo: true`)가 있었다. 릴레이 거래의 `networkFee`는 T1 0.003015000063·T2 0.000303403477245456로, 실제로 낸 값(R3)이 아니라 `BROADCASTING` 때 송금 거래에 나온 값과 같았다. txHash 조회에는 두 거래(송금·릴레이)가 나왔고, MOB_TEST를 dest로 거른 목록에는 없었다. |
| R6 | (Fireblocks 웹훅 알림 목록) workspace 웹훅 넷마다 송금 거래는 `transaction.created` 1·`transaction.status.updated` 5, 릴레이 거래는 `transaction.created` 1·`transaction.status.updated` 6·`transaction.network_records.processing_completed` 1이었다. 알림 `status`(전달 상태)는 두 웹훅 `COMPLETED`, 두 웹훅 `ON_HOLD`. 알림 본문은 보지 않았다. |
| R7 | (Gasless 없음) T3은 업그레이드된 vault에서도 생성 직후 `FAILED`/`INSUFFICIENT_FUNDS_FOR_FEE`, txHash 없음, `networkFee`·`fee` -1, `feeInfo` 비었음. 아무것도 움직이지 않았다. 알림은 `created` 1·`status.updated` 1. |
| R8 | (Dfns 받는 지갑) 이력에 `Erc20Transfer` In 한 줄씩, `from` = vault 주소(MOB_TEST 아님), `index` = logIndex(9·231), `blockNumber`, `fee` = MOB_TEST가 낸 수수료. `wallet.blockchainevent.detected` 사건 둘, `blockchainEvent.from` = vault 주소, `index` 같음. |
| R9 | (시각) 블록 시각 T1 00:49:12Z(생성 00:48:57Z 뒤 15초)·T2 00:50:24Z. Fireblocks 송금 거래 `transaction.created` 알림은 요청 뒤 약 1~2초, 마지막 `status.updated`는 블록 뒤 약 41~43초. Dfns `detected` 사건 `date`는 블록 뒤 57~58초, `timestampSent`는 블록 뒤 58~69초. 수신 시각은 재지 않았다. |

## Dfns Fee Sponsor와 비교

| 항목 | Dfns Fee Sponsor(11-04·11-05 시험) | Fireblocks Universal Gasless(이 시험) |
|---|---|---|
| 켜는 방법 | 대납자 만들기(`POST /fee-sponsors`) + 송금마다 `feeSponsorId` | workspace 설정(릴레이·usage·정책 둘) + 송금마다 `useGasless`(usage가 None이면 1455) |
| 첫 거래 | type 4, 위임 `0xa34e…f5c3`, gasUsed 415,292 | type 4, 위임 `0x0000fb77…b16b`, gasUsed 421,658 |
| 다음 거래 | type 2, gasUsed 81,754 | type 2, gasUsed 186,040 |
| 거래 `from`·가스 낸 주소 | 대납 지갑 | 릴레이 vault(MOB_TEST) |
| Transfer 로그 `from`·주소 | 보낸 지갑, 주소 그대로 | 보낸 vault, 주소 그대로 |
| 보낸 쪽 송금 기록 | 송금 조회 `fee` = 대납 지갑이 낸 값, 대납자 ID는 `requestBody`에만 | `feeInfo` `paidByRelay`·`relayId`·`relayType`, `networkFee` = 릴레이가 낸 값, `gaslessInfo` 없음 |
| 대납 쪽 기록 | 대납 지갑 이력엔 없음, 대납 비용 목록(`/fee-sponsors/{id}/fees`)에 송금마다 | 릴레이 vault에 `CONTRACT_CALL` 거래가 송금마다(`externalTxId` = 송금 ID, `networkFee`는 실제 값과 다를 수 있음) |
| 받는 쪽 기록 | Fireblocks 입금 `sourceAddress` = 보낸 지갑, `blockchainIndex` = logIndex | Dfns 이력·`detected` `from` = 보낸 vault, `index` = logIndex |
| 대납 없이 보냄(Dfns `feeSponsorId` 뺌, Fireblocks `useGasless: false`) | 생성 응답부터 `Failed`("insufficient funds for gas …") | 생성 직후 `FAILED`/`INSUFFICIENT_FUNDS_FOR_FEE` |
| 위임 해제 | 전용 해제 API는 찾지 못함, Generate Signature로 만든 0 주소 위임 서명을 가스 있는 다른 지갑이 Sign and Broadcast로 내면 풀림(11-05) | API·문서에 길 없음, 담당자 회신 "cant reverse" — 시험 안 함 |
| 다른 계약에 위임된 경우 | 대납 송금이 거래 전 `Failed`("EOA is already delegated to a different smart contract") | 시험 안 함 |

## 정리하지 않은 것
- Base Sepolia에선 설정 바꾼 뒤 다시 하지 않았다(T0만).
- 위임 해제·다른 계약 위임은 쓰기 시험을 하지 않았다(지시).
- 릴레이 잔고 부족, 정책 서명자 없음·승인 대기, 외부 workspace 릴레이는 보지 않았다.
- 웹훅 본문(`relayType` 값 등)은 보지 않았다(알림 목록 메타데이터만).
- 위임 계약 `0x0000fb77…b16b`의 소스·주인은 확인하지 않았다.
- 시험 뒤 남은 것: vault 10211(위임됨, Sepolia USDC 0.01, Base Sepolia USDC 0.01).
