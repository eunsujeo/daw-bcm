# 기록 — 직접 시험: 한 거래에 성공·실패 송금 요청이 섞인 경우 (2026-11-04)

> 두 스마트 계정의 요청을 한 번들러 거래에 묶되 하나는 성공, 하나는 실패하게 해서, 체인과 두 벤더 기록에 실패한 쪽의 흔적이 남는지 보려고 사용자 지시(2026-11-04)로 impl 세션이 실행했다. 보내는 계정·번들러·제출 방법은 [스마트 계정 둘 → Dfns 지갑 시험](multi-aa-to-dfns-direct-test-2026-11-04.md)·[스마트 계정 둘 → Fireblocks vault 시험](multi-aa-to-fireblocks-bundled-direct-test-2026-11-04.md)과 같다.
> 실행: 2026-11-04 04:38:38Z~04:41:07Z.
> 환경: Base Sepolia(chainId 84532). Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘·메인넷은 보지 않았다.
> 보내는 쪽: SimpleAccount(EntryPoint v0.8) 계정 A `0x4072…1E75`(주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키, Dfns `Hash` 서명), 계정 B `0xA4f0…F5c4`(주인 = Fireblocks vault 10 키, `TYPED_MESSAGE` `EIP712` 서명 — 서명만).
> 받는 쪽: Dfns 시험 지갑 `0x95a3…d136`, Fireblocks 시험 vault 106 `0x66Bf…d0e6`.
> 요청: 계정 A(성공) — userOp 하나에 USDC 0.001 → Dfns 지갑, USDC 0.001 → vault 106. 계정 B(실패) — userOp 하나에 USDC 0.001 → Dfns 지갑, USDC 최소 단위 10^15(10^9 USDC, 잔고 초과) → vault 106.
> 번들러: 키 없는 공개 엔드포인트 `https://public.pimlico.io/v2/84532/rpc`. paymaster 없음. 두 userOp를 미리 서명해 두고 두 스레드로 거의 동시에 제출했다. 계정 B의 가스 추정은 두 번째 이동을 최소 단위 1로 바꿔서 하고 callGasLimit을 두 배로 했다(Dfns 시험의 실패 묶음과 같은 방법). 첫 번에 묶였으므로 직접 `handleOps` 제출(대안)은 하지 않았다.
> 웹훅 수신: 사용자 Cloudflare Worker. Dfns·Fireblocks 기존 웹훅. 시험이 만들거나 지우지 않았다.
> 관찰은 이 sandbox·workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T043838Z-mixed-ok`·`20261104T043952Z-mixed-seen`·`20261104T044055Z-mixed-estfail`·`runs/mixed-kv/webhook-dump.json`(Worker 저장본 10건)·`state.json`의 `MIXED`, 시험 코드 `mixed.py`·`estfail.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 계정 A·B userOp 하나씩 만들고 서명 | 둘 다 서명이 주인 주소로 복원됨 |
| T2 | 두 userOp를 `eth_sendUserOperation`으로 동시에 제출(A 04:38:52.251Z, B 04:38:52.253Z) | 둘 다 userOpHash를 돌려받음(거절 없음), R1 |
| T3 | 전후 잔고(공개 RPC `balanceOf`) | R1 |
| T4 | Fireblocks txHash 조회·받는 vault 기준 조회(`destType=VAULT_ACCOUNT&destId=106`), Dfns 지갑 이력(`GET /wallets/{walletId}/history?limit=50`)(04:39:52Z) | R3·R4·R5 |
| T5 | 계정 B 실패 userOp를 실제 callData(잔고 초과) 그대로 `eth_estimateUserOperationGas`만(제출 안 함, 04:40:55Z) | R6 |
| T6 | Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-04T04:38 --until 2026-11-04T04:45`, 04:41Z) — 10건 | R3·R4·R5 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (체인) 두 userOp가 같은 바깥 거래 하나 `0x97fd0b8657ab7dda9f63468e0c631170a51a772de6550e3cdfa92b94a31a87e1`(블록 54226322, 04:38:53Z, `transactionIndex` 2)에 들어갔다. 영수증 status 0x1, from은 번들러 EOA `0x4337316b905049c7742687800dcce8833b1dbc2e`. 로그 여덟: 0·1 EntryPoint `Deposited`, 2 `BeforeExecution`, 3 Transfer A → Dfns 지갑 USDC 0.001, 4 Transfer A → vault 106 USDC 0.001, 5 `UserOperationEvent` A success true, 6 `UserOperationRevertReason` B, 7 `UserOperationEvent` B success false. 계정 B의 Transfer 로그는 없었다(첫 이동 USDC 0.001 → Dfns 지갑도 없음). 잔고: A USDC −0.002, B USDC 그대로, Dfns 지갑 +0.001, vault 106 +0.001. |
| R2 | (실패 원인) 로그 6의 revertReason은 SimpleAccount `ExecuteError(1, Error("ERC20: transfer amount exceeds balance"))` — 묶음의 두 번째 이동(0부터 1)에서 실패했다. 로그 7의 `actualGasCost`는 697885650000 wei로, 실패한 B도 가스는 냈다. |
| R3 | (Fireblocks) txHash 조회는 1건 — A → vault 106(`blockchainIndex` "4" = logIndex, `index` 0, `sourceAddress` = A, `amountInfo.amount` "0.001", `blockInfo.blockHeight` "54226322", `status` `COMPLETED`, `createdAt` 04:38:54.596Z). 받는 vault 기준 조회에도 이 거래 것은 같은 1건뿐(나머지는 앞 시험 거래). 웹훅은 이 거래의 `transaction.created`(본문 `createdAt` 04:38:54.861Z, Worker 수신 04:38:54.940Z)·`transaction.status.updated` `COMPLETED`(본문 `createdAt` 04:38:54.978Z, Worker 수신 04:38:55.275Z) 2건, 둘 다 `blockchainIndex`·`blockInfo.blockHeight` 있음. `feeInfo.networkFee` "0.000001319784201833" = 바깥 거래 수수료 전체(gasUsed × effectiveGasPrice + l1Fee = 1319784201833 wei). |
| R4 | (Dfns) 지갑 이력에 이 거래 줄은 1줄 — A → Dfns 지갑(`index` "3" = logIndex, `from` = A, `value` "1000", `blockNumber` 54226322, `status` `Confirmed`, `fee` "1319784201833" = 바깥 거래 수수료 전체). 웹훅 `wallet.blockchainevent.detected` 1건(사건 `date` 04:38:55.832Z, 블록 뒤 약 2.8초, Worker 수신 04:39:09.189Z, `deliveryAttempt` 1), 칸 값은 이력 줄과 같음. |
| R5 | (실패 이동의 흔적) 계정 B의 두 이동(실패)은 Fireblocks 조회·웹훅, Dfns 이력·웹훅 어디에도 없었다. 계정 B 주소가 나온 곳은 B 서명용 Fireblocks `TYPED_MESSAGE` 거래 알림 5건(서명할 메시지 안)뿐이다. 그 밖 웹훅 2건은 A 서명의 Dfns `wallet.signature.*`. 번들러 EOA는 두 벤더의 이 시험 응답·웹훅 어느 칸에도 나오지 않았다. |
| R6 | (가스 추정) 실제 실패 callData로 가스 추정만 하면 공개 번들러는 거절했다 — `code` -32521, "UserOperation reverted during simulation with reason: 0x5a154675…"(R2와 같은 ExecuteError). T2처럼 성공하는 값으로 추정한 가스 한도를 붙여 제출하면 받아서 체인에 올렸다. |

## 순번 정리

| 이동 | 체인 logIndex | Dfns `index` | Fireblocks `blockchainIndex` |
|---|---|---|---|
| A → Dfns 지갑 USDC 0.001 | 3 | "3" | 받는 쪽 아님 |
| A → vault 106 USDC 0.001 | 4 | 받는 쪽 아님 | "4" |
| B → Dfns 지갑 USDC 0.001(실패) | 로그 없음 | 줄 없음 | 받는 쪽 아님 |
| B → vault 106 USDC 10^9(실패) | 로그 없음 | 받는 쪽 아님 | 거래 없음 |

## 정리하지 않은 것
- 1회 관찰이다. 성공·실패 userOp가 한 거래에 묶인 것은 이번 공개 번들러의 동작이다.
- 실패 이동이 받는 쪽 벤더 기록에 없다는 것만 봤다. 보내는 쪽이 벤더 지갑(vault·Dfns 지갑)인 경우는 보지 않았다(이번 보내는 쪽은 스마트 계정).
- 시험 뒤 남은 것: Dfns 지갑 USDC +0.001, vault 106 USDC +0.001. 계정 A USDC 0.018, 계정 B USDC 0.02.
