# 기록 — Fireblocks 직접 시험 묶음 D: 네이티브 자산 wallet만 있는 vault의 USDC 입금 감지 (FQ-17, 2026-10-07)

> FQ-17의 남은 질문(USDC 자산 wallet 없이 네이티브 자산 wallet만 있는 vault로 USDC를 보내면 입금이 감지·집계되는지)을 impl이 만든 계약 테스트(묶음 D)로 사용자가 두 단계로 실행했다 — 1단계 2026-10-07 00:34:13Z, 2단계 00:36:12Z(KST 09:34·09:36).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A·B·C와 같은 workspace). 수집 방식은 원 HTTP 요청·응답 그대로(raw-http). 금액 USDC 0.01.
> 관찰은 이 workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/deposit/20261007T003413Z-185a42e7/`(1단계)·`20261007T003612Z-e0ae6bc5/`(2단계)의 manifest.json·call-NNN(빌드 산출물, 커밋하지 않음). vendor-qa가 manifest와 원본 요청·응답을 읽어 아래 값과 대조했다. workspace id·주소·txHash 값은 옮기지 않았다.
> 근거: FB-TX-08(R1, 보조 C2·C3·C4)·FB-VAULT-12(R2, 보조 C2·R3)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 사용자 승인 뒤 impl에 넘긴다). 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 1단계 — 준비와 송금

| # | 요청 | 관찰 |
|---|---|---|
| C1 | `POST /v1/vault/accounts` | 200 — 목적지 vault 95 |
| C2 | `POST /v1/vault/accounts/95/ETH_TEST5` | 200 — 네이티브(Ethereum Sepolia ETH) 자산 wallet만 만들었다. USDC 자산 wallet 생성 요청은 보내지 않았다. |
| C3 | `POST /v1/transactions` — 출발 vault 92의 USDC_ETH_TEST5_0GER 0.01을 `destination: {type: ONE_TIME_ADDRESS}`로 C2 wallet 주소에 보냄 | 200, 출발 거래 acf515f1-… |
| C4 | 출발 거래 상태 조회(약 20초 간격) | SUBMITTED → CONFIRMING(확정 0) → COMPLETED(확정 3, subStatus CONFIRMED), 요청 뒤 약 1분 |

## 2단계 — 감지 확인 (창 60분, 주기 1분 중 첫 차례에 판정)

| # | 요청 | 관찰 |
|---|---|---|
| R1 | `GET /v1/transactions?destType=VAULT_ACCOUNT&destId=95`(송금 약 10분 전부터 창 끝까지) | 200, 한 페이지(다음 페이지 없음)에 거래 1건. 그 거래는 출발 거래와 **다른 id**(9fb20b31-…)였고, txHash가 출발 거래와 같았으며, assetId USDC_ETH_TEST5_0GER, operation TRANSFER, source.type UNKNOWN, destination VAULT_ACCOUNT 95, status COMPLETED(subStatus CONFIRMED), numOfConfirmations 3이었다. 출발 거래(acf515f1)는 이 목록에 없었다. |
| R2 | `GET /v1/vault/accounts/95/USDC_ETH_TEST5_0GER` | 200 — total·balance·available 0.01. USDC 자산 wallet을 만들지 않았는데 이 조회가 200이었다. |
| R3 | `GET /v1/vault/accounts/95/ETH_TEST5` | 200 — 잔액 0. |

판정: 입금 감지됨(목적지 vault로 거른 목록에서 일치 1건, 식별 불가 0건) — 첫 차례(1단계가 끝난 직후)에 판정하고 끝냈다.

## 읽는 법

- R1·R2: 네이티브 자산 wallet만 있는 vault로 USDC를 보냈을 때, 목적지 vault로 거른 거래 목록에 그 USDC 입금이 나타났고 USDC 잔액도 조회됐다(1회 관찰).
- R1: 목적지 쪽 거래는 출발 거래와 id가 달랐고(txHash는 같음), 출발 거래는 목적지 vault로 거른 목록에 나오지 않았다.
- 이 시험이 답하지 않은 것: 감지 시각의 상한, 늘 이렇게 id가 나뉘는지, USDC 자산 조회가 언제부터 200이었는지(입금 전 상태는 보지 않음).
- 출발이 같은 workspace의 vault였으므로 외부에서 들어온 입금과 같다고 단정하지 않는다 — 관찰한 것은 source.type UNKNOWN까지다.
- USDC 자산 wallet을 만들 때 네이티브 자산 wallet이 자동으로 생기는지(FQ-17 사용자 API 시험)와는 반대 방향의 시험이다.
