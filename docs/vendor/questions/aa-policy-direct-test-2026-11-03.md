# 기록 — 직접 시험: Dfns 정책이 4337 userOp의 EIP-712 서명을 금액·받는 주소로 막을 수 있나 (2026-11-03)

> Dfns `Wallets:Sign` 정책의 금액 한도·받는 주소 허용 목록 규칙이 SafeOp EIP-712 서명 요청의 `callData` 안 USDC 금액·받는 주소를 보고 가르는지 보려고 사용자 지시(2026-11-03, Dfns SaaS sandbox 실호출 허가, 테스트넷만)로 impl 세션이 실행했다. 비교로 같은 정책에서 Transfer API 송금도 냈다.
> 실행: 2026-11-03 05:16:23Z~05:19:27Z(정책 시험), 05:19:55Z(시험 뒤 목록 읽기).
> 환경: Dfns SaaS sandbox. 서명은 Base Sepolia(chainId 84532)용 SafeOp, 송금은 Ethereum Sepolia USDC(Circle 테스트넷). 온프렘 release·메인넷은 보지 않았다.
> 지갑: 시험 지갑 `wa-01k3r-15gqi-…`(Ethereum Sepolia, 주소 `0x0d5b…e4e8`, 키 `key-01k3r-15get-…` — 이 키의 지갑은 이것 하나). 11-03 시험 2 Safe `0x4e4a…b708`의 주인이다. 받는 쪽은 우리 Dfns 받는 지갑 `0x3156…0bc7`, 허용 목록 밖 주소로는 Fireblocks 시험 vault 106 주소 `0x66Bf…d0e6`.
> 정책: 단계마다 하나를 만들고(`activityKind` `Wallets:Sign`, `filters.walletId.in` = 위 시험 지갑 하나, 동작 `Block`) 그 단계가 끝나면 지웠다(`DELETE /v2/policies/{policyId}` → `Archived`). 시험 뒤 이 시험의 정책은 모두 `Archived`였다.
> 서명 요청: `POST /keys/{keyId}/signatures`, `kind` `Eip712`, `network` `BaseSepolia`(T2에서 한 번 `EthereumSepolia`). 메시지는 11-03 기록과 같은 Safe4337Module SafeOp(도메인 `chainId` 84532·`verifyingContract` = 모듈), `callData` = `executeUserOp(USDC, 0, transfer(받는 주소, 금액))`. 가스 칸은 고정 값, nonce는 900번대(쓰지 않은 값)로 서명만 하고 번들러에 내지 않았다.
> 관찰은 이 sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T0516*`·`T0518*`·`T0519*`(`poltest-P0`~`P4`, `poltest-after*`), 시험 코드 `poltest.py`·`polprobe.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 정책(Block) | 요청 | 결과 |
|---|---|---|---|
| T1 | 없음 | SafeOp(USDC 0.001 → 받는 지갑) `Eip712` 서명 | R1 |
| T2 | `AlwaysTrigger` | 같은 모양 SafeOp `Eip712` 서명, `network` `BaseSepolia`·`EthereumSepolia` 하나씩 | R1 |
| T3 | `TransactionAmountLimitNominal`(Base Sepolia·Ethereum Sepolia USDC 각 `limit` "5000" = 0.005 USDC) | SafeOp `Eip712` 서명: USDC 1000단위(한도 아래)·10000단위(한도 위) | R2 |
| T4 | T3과 같음 | Transfer API USDC 1000단위·10000단위 → 받는 지갑 | R3 |
| T5 | `TransactionRecipientWhitelist`(받는 지갑 주소 하나) | SafeOp `Eip712` 서명: 받는 지갑으로(허용)·vault 106 주소로(허용 안 됨), 각 USDC 1000단위 | R4 |
| T6 | T5와 같음 | Transfer API USDC 1000단위 → 받는 지갑·vault 106 주소 | R5 |
| T7 | `TransactionAmountLimit`(USD 1,000,000) | SafeOp `Eip712` 서명 USDC 1000단위, Transfer API USDC 1000단위 | R6 |
| T8 | `TransactionAmountLimitNominal` + `RequestApproval`(승인자 = 이 서비스 계정만) | 정책 만들기 | R7 |
| T9 | 없음(시험 뒤) | 키 서명 요청 목록·지갑 송금 목록 읽기 | R8 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (대조) 정책 없이는 `Signed`. `AlwaysTrigger` 정책을 지갑에 걸자 두 서명 요청 모두 HTTP 412 "blocked by policy"(`details.reasons` "Rule always triggered.")였다. 키 서명 요청(`/keys/{keyId}/signatures`)에도 지갑 id로 건 정책이 걸렸고, `network`가 지갑 네트워크(Ethereum Sepolia)와 다른 `BaseSepolia`여도 같았다. |
| R2 | (금액 한도 — 서명) 한도 아래·위 모두 HTTP 412 "blocked by policy", `details.reasons` "Unable to evaluate the nominal transfer amount. Cannot evaluate the amount on a signature request." 금액에 따른 차이는 없었다. |
| R3 | (금액 한도 — 송금) 1000단위는 받아져 `Broadcasted` → `Confirmed`(거래 `0xff65…9d8c`). 10000단위는 HTTP 412 "Blocked by policy", `details.reasons` "Transfer amount (0.01 USDC) is at or above the nominal limit (0.005 USDC)." |
| R4 | (허용 목록 — 서명) 허용·허용 안 된 받는 주소 모두 HTTP 412 "blocked by policy", `details.reasons` "Recipient address cannot be inferred from a signature request." 주소에 따른 차이는 없었다. |
| R5 | (허용 목록 — 송금) 받는 지갑으로는 `Confirmed`(거래 `0xc5b8…ea63`). vault 106 주소로는 HTTP 412 "Blocked by policy", `details.reasons` "Recipient address 0x66Bfe6E96Cc5f66D5ECc9C53B31b76d45256d0e6 is not whitelisted." |
| R6 | (USD 한도) 서명은 HTTP 412, `details.reasons` "Unable to evaluate whether transfer exceeds (USD 1000000). Cannot evaluate the amount on a signature request." 송금도 HTTP 412, "Unable to evaluate whether transfer exceeds (USD 1000000). Could not get USD market price for the asset." |
| R7 | (승인 대기) 정책 만들기가 HTTP 400 "Cannot create policy with service account approvers: feature not enabled."였다. 정책은 생기지 않았다. 사람 승인자가 필요해 승인 대기 경로는 시험하지 않았다. |
| R8 | (남은 기록) 막힌 서명 요청 7건은 키 서명 목록에 `status` `Rejected`, `reason` = 412의 `details.reasons`와 같은 문장, `signature` 없음으로 남았다. 막힌 송금 3건도 지갑 송금 목록에 `Rejected`, `reason` 같은 문장, `txHash` 없음으로 남았다. |

## 문서 조사

Dfns(2026-11-03 읽음):
- [Policies](https://docs.dfns.co/core-concepts/policies) "Available rules" 아래 경고: `TransactionAmountLimit`·`TransactionAmountLimitNominal`·`TransactionRecipientWhitelist`는 "only evaluate plain value transfers", 받는 주소·금액을 뽑을 수 없으면(서명 요청·swap·컨트랙트 호출·값 0 거래) "fail closed and trigger".
- [Policies for signature requests](https://docs.dfns.co/guides/signing-policies): "DFNS policies don't introspect raw serialized signature payloads." EIP-712 typed data는 뽑을 칸이 없는 서명이라 정책을 엄격히 볼 지갑에만 범위를 걸라고 쓴다(지갑 태그 `walletTags.hasAny`).
- [openapi](https://docs.dfns.co/openapi.yaml) `Wallets:Sign` 규칙 종류: `AlwaysTrigger`·`TransactionRecipientWhitelist`·`TransactionAmountLimit`·`TransactionAmountLimitNominal`·`TransactionAmountVelocity`·`TransactionCountVelocity`·KYT·Travel Rule 사전 검사. `Eip712`·`Hash` 서명만을 위한 규칙 종류는 없다. 필터는 `walletId`·`walletTags`·`keyId`·`keyStoreId`다. 이번에 시험한 범위는 `walletId`뿐이다.
- KYT 사전 검사 규칙(Chainalysis·Elliptic·Global Ledger)에는 `fallbackBehaviours.skipUnscreenableTransaction`(해시 서명처럼 검사할 수 없는 요청을 건너뜀)이 있다. 금액 한도·받는 주소 규칙에는 이런 설정이 없다. KYT 연동이 없어 시험하지 않았다.
- 승인 대기 중인 요청을 서비스 계정이 풀어 보고 승인·거절하는 방법이 [Build programmable approval policies](https://docs.dfns.co/solutions/build-programmable-approval-policies)에 있다(예시는 컨트랙트 호출의 `data`를 ABI로 풀어 봄). R7처럼 이 sandbox에서는 서비스 계정 승인자를 둘 수 없었다.

Fireblocks(정책 변경 시험 안 함 — 공유 workspace, 2026-11-03 읽음):
- [Policies developer guide](https://developers.fireblocks.com/reference/configure-transaction-authorization-policy): 규칙 종류에 `TYPED_MESSAGE`가 있다. 받는 쪽(DST) 제한은 Typed Message·RAW·Burn 규칙의 예외라고 쓴다("the rule should not include a destination limitation").
- 같은 문서 `applyForTypedMessage`: `CONTRACT_CALL` 규칙에 켜면 EIP-712·ETH personal message 서명에도 그 규칙이 맞는다. 따로 `TYPED_MESSAGE` 규칙을 만들어도 된다.
- 문서에 EIP-712의 도메인·메시지 칸, 그 안의 금액·받는 주소로 거르는 규칙 칸은 없다. `TYPED_MESSAGE` 규칙에서 금액 칸이 평가되는지는 문서에 없다.

## 정리하지 않은 것
- `RequestApproval` 동작(승인 대기가 되는지, 승인 객체에 SafeOp가 어떻게 보이는지)은 사람 승인자가 필요해 보지 않았다(R7).
- `TransactionAmountVelocity`·`TransactionCountVelocity`가 서명 요청에 어떻게 되는지는 시험하지 않았다.
- `Hash` 서명, EntryPoint v0.8 userOp(`PackedUserOperation`) EIP-712는 시험하지 않았다(문서상 같은 fail closed).
- 지갑 태그·키·키 저장소 범위(`walletTags`·`keyId`·`keyStoreId`)는 시험하지 않았다(지갑 id 범위만).
- 온프렘 정책 엔진이 같은지는 보지 않았다.
- Fireblocks `TYPED_MESSAGE` 규칙의 실제 동작은 시험하지 않았다(문서만).
