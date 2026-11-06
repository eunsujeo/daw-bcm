# 기록 — 직접 시험: Simple7702Account에 위임된 Dfns 지갑으로 EntryPoint v0.8 userOp (2026-11-06)

> 11-02 T11·11-05 T12는 Simple7702Account 위임까지만 했고 userOp(EntryPoint·번들러)는 하지 않았다. 위임된 EOA가 userOp로 묶음 송금을 할 수 있는지 보려고 사용자 지시(2026-11-06, Dfns sandbox 실호출 허가, 새 위임 금지, paymaster 안 씀)로 impl 세션이 실행했다. 앞선 기록: [dfns-7702-delegation-direct-test-2026-11-05.md](dfns-7702-delegation-direct-test-2026-11-05.md)(T12·R11), [aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md).
> 실행: 2026-11-06 05:14:32Z~05:36:05Z. 환경: Ethereum Sepolia(chainId 11155111), Dfns SaaS sandbox, EntryPoint v0.8 `0x4337…f108`, 공개 번들러(11-02와 같은 Pimlico 공개 엔드포인트). 메인넷·Base는 보지 않았다.
> 계정: Dfns 시험 지갑 `0x46e1…9c11`(11-05 T12에서 Simple7702Account `0x4Cd2…66c9`에 위임). 시험 전 code `0xef0100`+`4cd2…66c9`, ETH 0, USDC 10000(0.01), 거래 nonce 2, EntryPoint nonce 0. 받는 쪽 = Dfns 옴니버스(받는 지갑) `0x3156…0bc7`. 선불 가스·`handleOps` 제출 = Dfns 시험 지갑 `0x0d5b…e4e8`.
> 확인한 공식 소스(eth-infinitism/account-abstraction v0.8.0): [`Eip7702Support.sol`](https://github.com/eth-infinitism/account-abstraction/blob/v0.8.0/contracts/core/Eip7702Support.sol) — initCode 길이가 2 이상이고 첫 20바이트(짧으면 0으로 채운 값)가 `bytes20(0x7702)`와 같을 때만 7702 표시로 보고, userOpHash 계산의 initCode 해시를 위임 주소(길이가 20을 넘으면 위임 주소 + `initCode[20:]`)의 해시로 바꾼다. 아니면 initCode 그대로 해시한다. 그래서 이미 위임된 계정은 initCode 없이 보냈다. [`Simple7702Account.sol`](https://github.com/eth-infinitism/account-abstraction/blob/v0.8.0/contracts/accounts/Simple7702Account.sol) — `_validateSignature`는 `ECDSA.recover(userOpHash, signature) == address(this)`, 실행은 자기 자신 또는 EntryPoint만.
> 관찰은 이 sandbox·이 시점의 몇 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T05*-aa8-*`·`*-aa8h-*`·`state.json`의 `AA8`, 시험 코드 `aa8.py`·`aa8h.py`. 저장소 밖이라 커밋하지 않는다.
> 근거: 등록 전이다. R6(Dfns 이력·웹훅에 체인 이동으로 남음)은 DFNS-HIST-08과 같은 모양이라 따로 등록하지 않는다(사용자 2026-11-06).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 계정 상태 읽기(code·ETH·USDC·nonce·EntryPoint `getNonce`) | 위임 그대로(`0x4Cd2…66c9`) |
| T2 | 번들러 `eth_estimateUserOperationGas`(ETH 0) | 오류 "AA21 didn't pay prefund" |
| T3 | Dfns 시험 지갑에서 ETH 0.001 송금(Dfns `Native` transfer). 첫 요청은 impl이 손으로 쓴 주소 체크섬이 틀려 `Failed`("bad address checksum", 이동 없음), 고쳐 다시 보냄 | `Confirmed`, `0x0efb…1790` |
| T4 | (A1) userOp — sender = 계정, initCode 없음, callData = `executeBatch`(USDC 4000 → 옴니버스, USDC 1000 → 옴니버스), 가스는 번들러 추정값. EntryPoint `getUserOpHash`와 로컬 EIP-712 해시 비교 → 계정 키로 Dfns `Eip712` 서명과 `Hash` 서명 → `Eip712` 서명으로 번들러 `eth_sendUserOperation` | 번들러가 해시를 돌려줌 → R3 |
| T5 | 번들러 상태 지켜봄(`pimlico_getUserOperationStatus`, 약 8분) | `not_submitted` → `submitted`(거래 셋) → `rejected` |
| T6 | 같은 A1 userOp를 Dfns 시험 지갑이 `handleOps([op], beneficiary = 시험 지갑)`로 직접 냄(Dfns `Transaction`, gasLimit 600000) | `Confirmed`, `0x99bf…e17f`, 블록 12074524(05:33:00Z) |
| T7 | (A2) userOp — `executeBatch`(USDC 1000 → 옴니버스, USDC 10^9 → 옴니버스, 잔고 초과), 서명 둘, 번들러에 내지 않고 T6처럼 직접 `handleOps` | `Confirmed`, `0x3471…ac36`, 블록 12074532(05:34:36Z) |
| T8 | 계정 상태·EntryPoint 예치금, Dfns 지갑 이력(`GET /wallets/{walletId}/history`)·지갑 거래 목록·키 서명 목록·웹훅 이벤트 | R5·R6 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (해시) A1·A2 모두 EntryPoint `getUserOpHash` = 로컬 EIP-712 해시(도메인 "ERC4337"·"1"·chainId·EntryPoint, `PackedUserOperation`). |
| R2 | (서명) A1·A2 모두 Dfns `Eip712`(`PackedUserOperation`) 서명과 `Hash`(userOpHash) 서명이 각각 `Signed`였고, 둘 다 userOpHash에서 복원한 주소 = 계정 주소였다. 두 서명의 r·s 값은 서로 달랐다. |
| R3 | (공개 번들러) A1 제출에 번들러가 userOpHash를 돌려줬고 약 4분 `not_submitted`였다. 그 뒤 번들러 거래 셋(`0x1e19…9419` 블록 12074471, `0x9561…3616` 블록 12074487, `0xba7e…991d` 블록 12074489)이 모두 status 0·gasUsed 325,275·로그 없음이었고, 상태가 `rejected`가 됐다. 첫 거래(`0x1e19…9419`) 입력을 그 블록 직전 상태로 `eth_call`하면 gas 325,275에서 "out of gas", 400,000에서 성공, `eth_estimateGas`는 351,663이었다 — 번들러가 잡은 거래 가스 한도가 모자랐다. 계정 ETH·EntryPoint nonce는 그대로였다. |
| R4 | (A1 직접 `handleOps`) status 1, gasUsed 338,266. 로그: 계정 → EntryPoint ETH 474,059,355,820,882 wei(`Deposited`), `BeforeExecution`, USDC `Transfer` 계정 → 옴니버스 4000(logIndex 82)·1000(83), `UserOperationEvent`(userOpHash = R1 값, nonce 0, success true, actualGasCost 404,755,888,247,810 wei, actualGasUsed 350,438), EntryPoint → 시험 지갑 ETH(수수료). 체인 잔고 계정 USDC 10000 → 5000, 옴니버스 519500 → 524500. 이 블록에는 ETH 이동마다 주소 `0xffff…fffe`의 `Transfer` 로그도 있었다. |
| R5 | (A2 잔고 초과) status 1(거래 자체는 성공), gasUsed 133,569. `UserOperationRevertReason`(nonce 1, 이유 = `ExecuteError(index 1, Error("ERC20: transfer amount exceeds balance"))`), `UserOperationEvent`(success false, actualGasCost 219,217,226,940 wei, actualGasUsed 189,796). USDC `Transfer` 로그 없음 — 첫 이동(1000)도 되돌려졌다. 계정 USDC 5000 그대로, EntryPoint nonce 1 → 2. 수수료는 A1에서 남은 EntryPoint 예치금에서 나가 계정 ETH는 그대로였다. |
| R6 | (Dfns 기록) 계정 지갑 이력: A1 거래로 `Out` `Erc20Transfer` 4000(index 82)·1000(83), `Out` `NativeTransfer` 474,059,355,820,882 → EntryPoint(index "internal:1.2") 세 줄. A2는 이력 줄이 없었다. 지갑 거래 목록(`/transactions`)은 비었다(transfer 목록은 조회하지 않음). 웹훅 `wallet.blockchainevent.detected`: 계정 셋(USDC 둘·ETH 하나), 옴니버스 둘(USDC In 4000·1000), 시험 지갑 하나(EntryPoint에서 ETH 404,755,888,247,810 In, index "internal:3"), 블록(05:33:00Z) 뒤 약 55초(05:33:54.6Z~54.8Z). 서명은 `wallet.signature.requested`·`signed` — `Eip712` 서명의 웹훅엔 `details`에 `PackedUserOperation` 원문이 있었고, `Hash` 서명의 웹훅엔 `details` 칸이 없었다. |

## 정리

| 질문 | 관찰 |
|---|---|
| Simple7702Account 위임 EOA로 v0.8 userOp가 되나 | 된다 — initCode 없이 `executeBatch` 두 이동이 한 userOp로 실행됐다(R4) |
| 서명 | Dfns `Eip712`(`PackedUserOperation`)·`Hash` 둘 다 userOpHash 서명으로 복원 = 계정(R1·R2) |
| 실패 묶음 | 거래는 성공, userOp success false, 묶음 전체 되돌림, 이유는 `UserOperationRevertReason`에(R5) |
| 공개 번들러 | 이번엔 가스 한도를 모자라게 잡아 세 번 실패 뒤 `rejected` — 직접 `handleOps`로 냈다(R3) |
| Dfns에 남는 것 | 이력·웹훅엔 체인 이동(USDC·ETH 선불)이 `Out`/`In`으로, 지갑 거래 목록(`/transactions`)은 비어 있음(R6) |

## 정리하지 않은 것
- 각 경우 1회 관찰이다. 번들러가 가스를 모자라게 잡은 까닭은 보지 않았다(11-02엔 같은 번들러로 SimpleAccount userOp가 됐다).
- initCode `0x7702` 표시를 넣은 경우는 보지 않았다.
- paymaster·가스 대납은 쓰지 않았다.
- 시험 뒤 남은 것: 계정 `0x46e1…9c11` ETH 525,940,644,179,118 wei·EntryPoint 예치금 69,084,250,346,132 wei·USDC 5000(0.005), 위임 그대로. Dfns 시험 지갑은 선불 0.001 ETH와 `handleOps` 두 거래 가스를 썼다.
