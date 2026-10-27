# 기록 — 직접 시험: 온체인 대사 클라이언트의 실 RPC 읽기 (Ethereum Sepolia, 2026-10-15)

> 온체인 대사(ADR-0051) JSON-RPC 클라이언트의 첫 실 RPC 읽기다. 시험 `JsonRpcSepoliaReadTest`(태그 `chain-rpc`, `-PchainRpcTest`)를 사용자 사전 승인(2026-10-15 — 읽기 메서드만, 네트워크당 초당 5회 이하)에 따라 **사용자가 직접** 실행했다.
> 실행: 2026-10-15, 커밋 `308fb8e6`(별도 작업 트리), `./gradlew :bcm-infra:test -PchainRpcTest --tests "*JsonRpcSepoliaReadTest"` — BUILD SUCCESSFUL(20초).
> 환경: Ethereum Sepolia, 개발용 외부 RPC 제공자(사용자 결정 2026-10-15). RPC 주소는 기존 벤더 환경 파일의 환경 변수로만 받았고 이 기록에 적지 않는다(주소·호스트 없음).
> 호출: 8번(읽기만 — `eth_chainId`·`eth_getBlockByNumber` 2번·`eth_getCode`·`eth_getLogs` 2번·`eth_getTransactionReceipt`·`eth_call`(Multicall3 `aggregate3`)), 호출 사이 300ms 이상. 서명·전송 메서드는 부르지 않았다.
> 관찰은 이 제공자·이 시점의 1회 실행이며 노드·제공자·체인의 보장이 아니다(questions/README "직접 시험 먼저"). 근거 ID는 없다 — 등록하지 않았다.
> 원 기록: 시험 출력의 `chain-rpc …` 줄 8개(아래 R1~R7) — 원 응답은 남기지 않았다.

## 호출

| # | 요청 | 결과 |
|---|---|---|
| T1 | `eth_chainId` | Found 11155111 |
| T2 | `eth_getBlockByNumber`(`finalized`, false) → 그 번호로 다시 `eth_getBlockByNumber` | 두 응답이 같은 블록(번호·hash·부모 hash·시각) |
| T3 | `eth_getCode`(Multicall3 주소, T2의 블록 번호) | Found |
| T4 | `eth_getLogs`(블록 11905266 한 블록, 카탈로그 Sepolia USDC·KRWK 컨트랙트, Transfer 토픽, 주소 필터 없음 — 시험 전용 원 호출) | 로그 2개 |
| T5 | 포트 `transferLogs`(같은 블록, 들어옴, T4 첫 로그의 받는 주소) | Found 1개 |
| T6 | `eth_getTransactionReceipt`(T4 첫 로그의 거래) | Found |
| T7 | `eth_call` Multicall3 `aggregate3`(T2의 블록 번호, USDC·KRWK × T4 받는 주소의 `balanceOf`) | Found 2개 값 |

블록 11905266은 직접 시험 묶음 R R6(Dfns 가속 거래가 들어간 블록 — [기록](internal-move-direct-test-2026-10-13-r.md))이다.

## 관찰

| # | 관찰 |
|---|---|
| R1 | chain id는 11155111이었다. |
| R2 | `finalized` 태그 조회가 블록을 돌려줬다 — 번호 11919010, 시각 1792050132. 같은 번호로 다시 읽은 블록이 같았다. |
| R3 | Multicall3 주소에 그 블록 기준 코드가 있었다(3,808바이트). |
| R4 | 블록 11905266의 관리 자산 Transfer 로그는 2개였다. 첫 로그의 받는 주소로 거른 들어옴 조회는 로그 1개(logIndex 30, 금액 최소 단위 10)를 돌려줬고, 클라이언트의 최소 검증(구간·컨트랙트·방향 토픽·`removed`·토픽 수·data 크기)을 통과했다. |
| R5 | 그 거래의 영수증은 블록 11905266, 성공(status 0x1), 로그 2개 가운데 Transfer로 풀린 것 1개였다. 영수증 로그의 거래·블록 결속 검증을 통과했다. |
| R6 | 블록 11919010을 번호로 지정한 `aggregate3` 잔고 읽기가 요청 수(2)와 같은 수의 결과를 돌려줬고, 모든 하위 호출이 success·32바이트 값이었다. |
| R7 | 호출은 8번이었다(시험의 상한 10 이하). |

## 이 기록으로 말할 수 없는 것

- 다른 제공자·운영 노드의 `finalized` 지원, 로그 조회 구간 상한, 오래된 블록 상태 보존(설계 14.1 연동 시험 항목) — 이번에는 최근 확정 블록 한 번과 과거 블록 하나의 로그만 읽었다.
- 429·시간 초과 같은 실패 경로 — 이번 실행에는 나오지 않았다.
- Base Sepolia — 부르지 않았다.
