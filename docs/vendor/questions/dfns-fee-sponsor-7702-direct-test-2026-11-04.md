# 기록 — 직접 시험: Dfns Fee Sponsor(EIP-7702) 대납 송금 (2026-11-04)

> ETH가 0인 Dfns 지갑이 Transfer API에 `feeSponsorId`만 넣어 USDC를 보낼 수 있는지, 체인과 두 벤더 기록에 무엇이 남는지 보려고 사용자 지시(2026-11-04, sandbox 쓰기 허가)로 impl 세션이 실행했다. 11-02 시험의 Dfns 대납(`UserOperations`, [aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md) T9·R6)과 달리 일반 Transfer API다.
> 실행: 2026-11-04 07:40:46Z~07:46:31Z.
> 환경: Ethereum Sepolia(chainId 11155111). Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘·메인넷은 보지 않았다.
> 보내는 쪽: 이 시험에서 새로 만든 Dfns 지갑 `0x46e1…9c11`(ETH 0, USDC 0.03을 Dfns 시험 지갑 `0x0d5b…e4e8`에서 받음).
> 대납: org에 이미 있던 Fee Sponsor `fs-01k27-…`(EthereumSepolia, `Active`, 대납 지갑 `0x7995…be88`, 11-02 시험에도 씀). 대납자 설정은 바꾸지 않았다.
> 받는 쪽: Fireblocks 시험 vault 106 `0x66Bf…d0e6`(USDC_ETH_TEST5_0GER).
> 웹훅: Dfns·Fireblocks 기존 웹훅의 사건 목록 API로 읽음. 시험이 만들거나 지우지 않았다.
> 관찰은 이 sandbox·workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T0740*-fs7702-*`~`20261104T074631Z-fs7702-wh2`·`state.json`의 `FS7702`, 시험 코드 `fs7702.py`·`fs7702_wh.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거: DFNS-FEE-04(R1, 보조 R2·R3·R4·R5)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 문서에서 찾은 것(2026-11-04)

| 항목 | 문서 내용 |
|---|---|
| 지원 체인 | [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) 표의 테스트넷에 `BaseSepolia`·`EthereumSepolia` 등이 있다. EVM 메인넷 줄에는 "The implementation leverages EIP-7702 that turns your EOA into a smart contract account" 각주가 붙어 있다. |
| 흐름 | 지갑을 대납자로 지정(`POST /fee-sponsors`, `walletId` 필수) → 대납 지갑에 네이티브 토큰 충전 → 송금 요청에 `feeSponsorId`(`fs-…`, 지갑 ID·주소는 거절) 지정. 대납 지갑과 대납받는 지갑은 같은 네트워크여야 한다. |
| 대납 지갑 ETH | 필요하다("A fee sponsor pays gas out of its own native balance"), 최소 잔고는 없다. 대납 지갑에 `Wallets:Sign`을 막거나 승인 대기로 두는 정책이 있으면 대납 송금이 실패한다. 대납 지갑 자신은 대납받을 수 없다. |
| 대납 비용 조회 | `GET /fee-sponsors/{feeSponsorId}/fees` — 항목마다 `sponsoreeId`·`requestId`·`fee`·`dateRequested`·`dateConfirmed`. |
| 위임 계약 주소 | 문서 페이지엔 주소가 없고 소스 저장소 링크만 있다. 저장소 [dfns/dfns-smart-account](https://github.com/dfns/dfns-smart-account) README 배포 표는 Ethereum Sepolia·Base Sepolia·Ethereum·Base 모두 `0xa34E1E389097409aA65Ff374Af50B402E4A8F5C3`(Plasma Testnet만 다름). 블로그 [Fee Sponsors on EVM](https://dfns.co/article/fee-sponsor-on-evm)(2025-06-04)의 주소 `0xbd77…b569`와 다르다. |
| 실행 방식 | README: 대납받는 지갑 code가 비면 EIP-7702 위임을 서명해 type 4로, 이미 Dfns Smart Account를 가리키면 type 2로 보낸다. 다른 계약을 가리키면 중단한다. 거래는 대납 지갑이 보내고 `to` = 대납받는 지갑, `data` = `handleOps(userOps, r, vs)`. |
| 위임 뒤 주소·해제 | 문서·README에 주소가 바뀐다는 말도, 위임 해제 방법도 없다. 계약에는 `handleOps`·`getNonce`·`isValidSignature`와 토큰 받기 함수뿐이고 해제 함수는 없다. |
| 온프렘 | 문서에 없다(DQ-11 그대로). |
| changelog | v1.910.1 "fee-sponsored transactions whose delegation step silently failed are now correctly reported as failed instead of confirmed", v2.0.325 "Gas estimates for the first sponsored EIP-7702 delegation of an unused account include the account creation cost" 등 — [platform changelog](https://docs.dfns.co/changelog/platform). |

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 대납자 목록(`GET /fee-sponsors`)·잔고 읽기 | EthereumSepolia 대납자 하나, 대납 지갑 약 1.9995 ETH |
| T2 | 새 지갑 만들기(`POST /wallets`, `EthereumSepolia`), Dfns 시험 지갑에서 USDC 0.03 보내기(대납 없음) | 지갑 code 없음·nonce 0·ETH 0 |
| T3 | 새 지갑 → vault 106 USDC 0.01, `kind` `Erc20` + `feeSponsorId`(07:42:18Z) | `Confirmed`(R1·R2) |
| T4 | 같은 요청 한 번 더(07:43:45Z) | `Confirmed`(R1·R2) |
| T5 | 같은 요청에서 `feeSponsorId`를 뺌(07:45:09Z) | 생성 응답부터 `Failed`(R3) |
| T6 | Dfns 송금 조회·지갑 이력(보낸 지갑·대납 지갑·자금 지갑)·대납 비용 목록·웹훅 사건, Fireblocks txHash 조회·웹훅 알림 목록(07:45:28Z, 07:46:31Z 다시) | R4~R7 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (체인) T3 거래 `0xbe8c…7c94`: type 4, `from` = 대납 지갑 `0x7995…be88`(nonce 2), `to` = 보낸 지갑, `authorizationList` 하나(`address` `0xa34e…f5c3`, `nonce` 0), status 1, gasUsed 415,292. T4 거래 `0xde96…5274`: type 2, `authorizationList` 없음, `from`·`to`는 T3과 같음, gasUsed 81,754. 두 거래 모두 Transfer 로그 하나, 로그의 `from` = 보낸 지갑 `0x46e1…9c11`(logIndex 45·340). T3 뒤 보낸 지갑 code는 `0xef0100a34e1e389097409aa65ff374af50b402e4a8f5c3`, 주소는 그대로. |
| R2 | (잔고) 보낸 지갑 ETH 0 그대로, USDC만 0.01씩 줄었다. 대납 지갑 ETH가 거래 수수료만큼(415,292 Gwei·81,753.999918246 Gwei) 줄었다. 보낸 지갑 nonce는 T3에서 0 → 1(위임 nonce 0 사용), T4에선 그대로. |
| R3 | (대납 없음) T5는 생성 응답부터 `Failed`, `reason` "insufficient funds for gas * price + value: have 0 want 73466101632580", txHash 없음. `details`는 type 2·nonce 1·`gasLimit` 81629인 보통 거래 모양이었다. 아무것도 움직이지 않았다. |
| R4 | (Dfns 송금 조회·웹훅) `requestBody.feeSponsorId`에 대납자 ID가 있고, 최상위 `feeSponsorId` 칸은 없었다(DFNS-TX-16의 칸이 비어 있음). `fee`는 대납 지갑이 낸 수수료와 같았다. `details`에 `address` = 보낸 지갑, `message`(`Eip712` `HandleOps` — `data`·`nonce`·`sponsor` = 대납 지갑, 도메인 `verifyingContract` = 보낸 지갑), `userOperations`(USDC `transfer` 하나)가 있었고, `authorization`(`Eip7702`, `address` `0xa34e…f5c3`)은 T3에만 있었다. `wallet.transfer.*` 웹훅의 `transferRequest`도 같은 모양이었다. logIndex·블록 번호 칸은 송금 조회·`wallet.transfer.*`에 없었다. |
| R5 | (Dfns 지갑 이력·`detected` 웹훅) 보낸 지갑 이력에 `Erc20Transfer` Out 한 줄씩, `from` = 보낸 지갑, `index` = logIndex(45·340), `blockNumber`, `fee` = 대납 지갑이 낸 수수료. `wallet.blockchainevent.detected`의 `blockchainEvent`도 같은 값. 대납 지갑 이력에는 두 거래가 없었다. 대납 비용 목록에 두 송금이 `requestId` = 송금 ID, `sponsoreeId` = 보낸 지갑 ID, `fee` = 위 수수료로 있었다. |
| R6 | (Fireblocks vault 106) 거래마다 들어온 거래 1건: `TRANSFER`·`COMPLETED`, `source.type` `UNKNOWN`, `sourceAddress` = 보낸 Dfns 지갑 주소(대납 지갑 아님), `blockchainIndex` = logIndex(45·340), `blockInfo.blockHeight`, `networkFee` = 대납 지갑이 낸 수수료. 웹훅 알림 목록(`GET /v1/webhooks/{id}/notifications`, 본문 없는 메타데이터)에는 workspace 웹훅 넷마다 거래별로 `transaction.created`·`transaction.status.updated`가 하나씩 있었다. 알림 `status`(전달 상태)는 두 웹훅이 `COMPLETED`, 두 웹훅이 `ON_HOLD`였다. 알림 본문의 거래 상태는 보지 않았다(`COMPLETED`는 거래 단건 조회 값). |
| R7 | (시각) 블록 시각 T3 07:42:24Z·T4 07:43:48Z. Dfns 웹훅 사건 `date`는 `wallet.transfer.confirmed`·`wallet.blockchainevent.detected` 모두 블록 뒤 약 55~58초, `detected`의 `timestampSent`는 T3 07:43:42Z(블록 뒤 78초)·T4 07:46:24Z(블록 뒤 156초). Fireblocks 알림 `createdAt`(`transaction.created`)은 블록 뒤 약 27~28초. `date`·`createdAt`은 사건·알림이 만들어진 시각, `timestampSent`는 Dfns가 보낸 시각이고, 수신 시각은 재지 않았다. |

## 정리하지 않은 것
- Base Sepolia에선 하지 않았다(대납자가 EthereumSepolia에만 있음).
- 위임 해제(EIP-7702 authorization을 0 주소로)는 Dfns API·문서에 길이 없어 시험하지 않았다.
- 다른 계약에 위임된 지갑(11-02 시험의 Simple7702Account 지갑)에서 대납 송금이 중단되는지는 기존 시험 지갑이라 보지 않았다.
- 대납 지갑 잔고 부족·대납 지갑 서명 정책으로 실패하는 경우, 온프렘 지원은 보지 않았다(DQ-11).
- 시험 뒤 남은 것: 위임된 새 지갑 `0x46e1…9c11`(USDC 0.01 남음).
