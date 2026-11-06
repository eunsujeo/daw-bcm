# 기록 — 직접 시험: ERC-2612 permit 집금(입금 주소 서명 → relayer `permit`·`transferFrom`)의 벤더 기록 (Dfns, 2026-11-06)

> 고객 입금 주소(일반 EOA)가 `Permit`에 서명하고 relayer가 `permit`·`transferFrom`으로 옴니버스로 모을 때 Dfns 이력·웹훅에 무엇이 남는지, KRWK `permit`이 실제로 실행되는지 보려고 사용자 지시(2026-11-06, 집금·대납 방법 직접 시험 S5, 벤더 sandbox 실호출 허가, 테스트넷만)로 impl 세션이 실행했다. 조사 결과는 [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md), 3009 시험은 [sweep-3009-direct-test-2026-11-06.md](sweep-3009-direct-test-2026-11-06.md), 토큰 함수 읽기는 [token-auth-direct-test-2026-11-06.md](token-auth-direct-test-2026-11-06.md).
> 실행: 2026-11-06 00:24:40Z~00:29:14Z(마지막은 Worker 수신). 환경: Ethereum Sepolia, Dfns SaaS sandbox. 온프렘 release·메인넷은 보지 않았다.
> Fireblocks는 하지 않았다 — 입금 vault의 `TYPED_MESSAGE`가 공용 workspace 정책에 막힌다(3009 기록 R5). 규칙이 생긴 뒤 같은 방식으로 한다.
> 주소는 3009 기록과 같다: Dfns 입금 지갑 dep1 `0x20fa…4d46`·dep2 `0x4186…5655`, 옴니버스 `0x3156…0bc7`, 같은 org relayer = 주인 키 지갑 `0x0d5b…e4e8`, 바깥 relayer = 로컬 시험 키 `0x648e…968a`.
> 서명 메시지: `Permit`(owner·spender·value·nonce·deadline), nonce는 서명 직전 `nonces(owner)`, deadline은 서명 시각 + 1시간. 도메인 — USDC "USDC"·"2", KRWK "StableCoin"·"1"(Ethereum Sepolia), chainId 11155111, 토큰 주소. 서명마다 로컬에서 서명자 주소를 복원해 owner와 같음을 확인했다.
> 관찰은 이 sandbox·이 시점의 거래 몇 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T002*-sweep-s5-*`·`*-sweep-seen-all`·`runs/sweep-kv4`(Worker 저장본)·`state.json`의 `SWEEP_P`, 시험 코드 `sweep/s5.py`. 저장소 밖이라 커밋하지 않는다.
> 근거: R2는 KRWK-TOKEN-02의 보조로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (P1) dep1 USDC `Permit`(spender = 바깥 relayer, 0.005) → 바깥 relayer가 `permit` 제출 → 같은 relayer가 `transferFrom`(dep1 → 옴니버스, 0.005) | `permit` `0x4822…bfff` 블록 12073005, `transferFrom` `0xdbbb…4847` 블록 12073007, 둘 다 status 0x1 |
| T2 | (P2) dep2 USDC `Permit`(spender = 같은 org relayer 지갑, 0.006) → 그 지갑이 Broadcast `kind` `Transaction`으로 `permit`, 이어서 `transferFrom`(dep2 → 옴니버스) | 두 Dfns 거래 `Confirmed` — `0x5d14…599b` 블록 12073009, `0x6cf9…90f9` 블록 12073014 |
| T3 | (P3) dep1 KRWK `Permit`(spender = 바깥 relayer, value 1 — dep1 KRWK 잔고 0) → 바깥 relayer가 `permit`만 제출 | `0x1e77…d23e` 블록 12073020, status 0x1 |
| T4 | 체인 읽기 — 각 단계 앞뒤 `balanceOf`·`allowance`·`nonces`, 영수증 로그 | R1·R2 |
| T5 | 조회 — Dfns 지갑 이력·전송·거래 목록·키 서명 목록(00:28Z), Worker 저장본(`--since 2026-11-06T00:24`) | R3·R4 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (체인 — USDC) P1: `permit` 영수증에 `Approval`(owner dep1, spender 바깥 relayer, 5000) 하나, 뒤에 allowance 5000·`nonces` 0 → 1, 잔고는 그대로. `transferFrom` 영수증에 `Transfer` dep1 → 옴니버스 5000(logIndex 123), 뒤에 allowance 0. P2도 같은 모양 — `Approval`(spender 주인 키 지갑, 6000) 뒤 `Transfer`(logIndex 180), allowance 6000 → 0, `nonces` 0 → 1. `permit` 거래 gasUsed 264743·264755, `transferFrom` 57664. 두 경우 모두 거래 둘(서명 하나에 체인 거래 둘)이었다. |
| R2 | (체인 — KRWK) P3 `permit`이 성공했다 — `Approval`(owner dep1, spender 바깥 relayer, 1) 하나, allowance 0 → 1, `nonces` 0 → 1. 잔고 0인 주소에서도 `permit`은 됐다. |
| R3 | (Dfns 지갑 이력) `transferFrom`만 이동 줄로 나왔다 — dep1 `Out` 123, dep2 `Out` 180, 옴니버스 `In` 123·180, `from` = 입금 지갑, `index` = logIndex. `permit` 거래(`Approval`만 있음)는 입금 지갑·relayer 지갑 이동 이력 어디에도 줄이 없었다(P3 KRWK 포함). P2 `permit`은 relayer 지갑의 Dfns 거래(`tx-01k6n-3u2q…`, `Confirmed`)로는 남았다. dep1·dep2의 전송·거래 목록은 0건. 키 서명 목록에 서명 요청마다 `Signed`(`Eip712`). |
| R4 | (Dfns 웹훅) `transferFrom` 이동마다 `wallet.blockchainevent.detected` — dep1·dep2 `Out`, 옴니버스 `In`. `permit` 거래에는 `detected`가 없었다(P2 `permit`은 아래 relayer 거래 웹훅만). P2 relayer 지갑의 두 거래는 `wallet.transaction.requested`·`broadcasted`·`confirmed`. 서명마다 `wallet.signature.requested`·`signed`. 모두 `deliveryAttempt` 1. 수신은 사건 시각 뒤 0.05초~약 2분이었고 차례가 섞였다(예: P2 `transferFrom`의 `confirmed`가 `broadcasted`보다 먼저 옴). |

## 정리

| 질문 | 관찰(Dfns) |
|---|---|
| permit 집금이 되나 | USDC는 두 경우 모두 `permit`·`transferFrom` 두 거래로 집금됨(R1). KRWK는 `permit` 실행만 확인, 집금(`transferFrom`)은 시험 안 함(R2) |
| 이력 모양이 3009와 같은가 | 이동(`Transfer`) 줄은 3009와 같은 모양(입금 지갑 `Out`·옴니버스 `In`, `index` = logIndex). `permit`(허용량 부여)은 지갑 이동 이력·`wallet.blockchainevent.detected`에 없음. Dfns relayer로 제출한 P2 `permit`은 relayer의 거래 기록·`wallet.transaction.*` 웹훅만 남음(R3·R4) |
| 허용량이 남나 | 서명 금액만큼 주고 같은 금액을 옮겨 0으로 끝남(R1). KRWK는 1이 남음(R2) |

## 정리하지 않은 것
- 각 경우 1회 관찰이다.
- 정책 동작은 이 시험에서 보지 않았다(입금 지갑에 정책 없음) — S7(Dfns 서명 정책)에서 본다.
- spender를 Multicall3로 두고 여러 `transferFrom`을 묶는 모양은 하지 않았다. 그 경우 허용량이 Multicall3에 걸려 누구나 Multicall3를 불러 쓸 수 있다(추론, Multicall3는 호출자를 거르지 않음 ETH-MULTICALL-01).
- `permit`과 `transferFrom` 사이에 다른 거래가 끼는 경우(허용량을 다른 곳이 쓰는 경우)는 보지 않았다. spender는 우리 relayer 주소였다.
- KRWK `transferFrom`은 잔고가 없어 하지 않았다. KRWK 허용량 1(바깥 relayer)이 남아 있다.
- Fireblocks는 하지 않았다(위 머리 설명). 규칙 게시 뒤(2026-11-06) 다시 했다: [sweep-fb-rerun-direct-test-2026-11-06.md](sweep-fb-rerun-direct-test-2026-11-06.md).
