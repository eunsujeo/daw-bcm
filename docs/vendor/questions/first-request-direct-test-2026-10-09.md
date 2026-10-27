# 기록 — 직접 시험: 새 계정의 첫 발급 요청이 한 번에 끝나는가 (Fireblocks·Dfns, 2026-10-09)

> 사용자 요청("daw-core에서는 한번의 요청에 모두 발급되길 원할 것 같아", 2026-10-09)으로 impl이 만든 계약 시험 `FirstRequestContractTest`(bcm-presentation)를 사용자가 직접 실행했다 — Fireblocks 2026-10-09 03:29:26Z, Dfns 03:29:50Z(KST 12:29·12:29).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(직접 시험 묶음 A~D와 같은 workspace). Dfns **SaaS sandbox**(온프렘은 확인하지 않음 — 지금 확인 안 함, 2026-10-06 사용자 결정).
> 조건: 요청 시간 한도 30초(`bcm.issuance.request-budget` 기본값, ADR-0015 결과 절·m1-wallet.md 6.9절 — 2026-10-09 변경), 반복 5회, 재요청 간격 5초, 최대 10요청. 반복마다 새 계정을 만들고 USDC를 `ETHEREUM_SEPOLIA` 1개, 또는 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA` 2개로 요청했다.
> 측정 범위: BCM 발급 유스케이스(`AddressIssuanceService.issue`)를 직접 부르고 DB는 Testcontainers PostgreSQL이다. 시간에는 벤더 SDK와 벤더 HTTP 호출 시간이 들어 있고, DAW-CORE→BCM HTTP·컨트롤러·응답 직렬화는 들어 있지 않다.
> 관찰은 이 workspace·sandbox·이 시점의 5회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-presentation/build/contract/first-request-fireblocks-20261009T032926Z.txt`·`first-request-dfns-20261009T032950Z.txt`(빌드 산출물, 커밋하지 않음). vendor-qa가 원 기록의 줄과 아래 값을 대조했다. 원 기록에는 계정 id·주소·벤더 id가 없다.
> 근거: FB-VAULT-13(R1, 보조 R2·T1·T2·T3)·DFNS-WALLET-12(R3, 보조 R4·T4·T5·T6)으로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 결과 요약

| # | 벤더 · 네트워크 수 | 첫 요청에 끝남 | 필요한 요청 수 | 첫 요청 시간 최소/중앙/최대(ms) |
|---|---|---|---|---|
| R1 | Fireblocks · 1 | 5/5 | 모두 1 | 1736 / 1850 / 2364 |
| R2 | Fireblocks · 2 | 5/5 | 모두 1 | 2599 / 2679 / 2861 |
| R3 | Dfns · 1 | 5/5 | 모두 1 | 2909 / 3692 / 5583 |
| R4 | Dfns · 2 | 5/5 | 모두 1 | 5139 / 5538 / 5902 |

- 20회 모두 실패 없음. 모든 벤더 호출 결과가 `Done`이었고 재전송·조회(FIND)는 한 번도 없었다.
- 시간 한도(30초)에 걸려 멈춘 것으로 추정되는 요청 0건(`estimatedBudgetStop` — 추정값).

## 단계별 시간(벤더 호출 한 번의 시간, ms)

| # | 벤더 | 단계 | 최소 ~ 최대 |
|---|---|---|---|
| T1 | Fireblocks | 계정 단계(vault 생성) | 385 ~ 802 |
| T2 | Fireblocks | 자산 단계(자산 wallet 생성, 네트워크마다 한 번) | 951 ~ 1193 |
| T3 | Fireblocks | BCM 처리(요청 시간 − 벤더 시간, 잔여) | 221 ~ 587 |
| T4 | Dfns | 계정 단계(키 생성, 사용자 액션 서명 포함) | 1192 ~ 3061 |
| T5 | Dfns | 네트워크 단계(지갑 생성, 네트워크마다 한 번) | 978 ~ 2754 |
| T6 | Dfns | BCM 처리(잔여) | 112 ~ 253 |

## 읽는 법

- R1~R4: 이번 조건에서는 두 벤더 모두 새 계정의 첫 요청에 주소가 나왔다. 가장 오래 걸린 요청도 약 5.9초로 30초 한도의 약 5분의 1이다.
- T4: Dfns 키 생성은 1.2~3.1초로 퍼짐이 컸다. 2026-10-06 시험의 약 4.7초(DFNS-KEY-03)보다 짧았다. 서명 단계별 시간은 `DfnsCreateTimingObservationTest`(아직 실행 전)로 따로 잰다.
- T3·T6은 위 측정 범위(유스케이스 직접 호출, Testcontainers DB)에서 요청 시간에서 벤더 시간을 뺀 잔여 시간이다. 운영 환경의 BCM 처리 지연을 보장하는 값이 아니다.
- BCM 발급 단계 이름으로 보면: Fireblocks는 '네트워크 단계'에서는 벤더를 부르지 않고, 자산 wallet은 '자산 단계'에서 네트워크마다 한 번 만든다(T2). Dfns는 '자산 단계'에서 벤더를 부르지 않는다(네트워크 단계에서 만든 지갑 주소를 쓴다).
- 이 시험이 답하지 않은 것: 네트워크가 많을 때(3개 이상)·벤더가 느리거나 오류를 낼 때·동시에 많은 계정을 발급할 때의 시간, HTTP 계층을 포함한 응답 시간, Dfns 온프렘의 시간, 같은 계정의 두 번째 발급(계정 단계를 건너뜀)의 시간.
- 표본이 작다(조건마다 5회). "첫 요청에 끝남"은 목표이지 보장이 아니다(openapi.yaml '다시 보내기').
