# 기록 — 직접 시험: Fireblocks 토큰 wallet 쓰기 한도 공유(2026-10-28)

> 토큰 종류가 다르면 토큰 wallet 만들기의 쓰기 한도를 나눠 쓰는지 보려고 사용자 지시(2026-10-28 '테스트 해보자')로 돌렸다. 송금은 하지 않았다.
> 실행: 저장소 밖 스크립트(`shared.py`, Fireblocks REST를 직접 부름). 실행자는 조율 세션이다. 2026-10-28T07:01:20Z~07:05:30Z.
> 환경: Fireblocks **테스트넷 workspace**(API 환경 US). 대상은 1만 개 시험(`bulk10k-direct-test-2026-10-28.md`)의 vault 중 토큰 wallet이 없는 400개.
> 관찰은 이 workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 운영 workspace(계약 등급)의 한도는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/fb-sharedlimit-2026-10-28/shared.log`(429 응답 헤더 포함). 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 주소를 옮기지 않았다.
> 근거: FB-VAULT-23(R2, 보조 R1)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| S1 | `POST /v1/vault/accounts/{id}/USDC_ETH_TEST5_0GER` × 200(vault 200개), 동시 20 | 모두 200(R1) |
| S2 | 65초 쉰 뒤, 다른 vault 200개에 토큰 세 종류(`USDC_ETH_TEST5_0GER`·`USDC_BASECHAIN_ETH_TEST5_8SH8`·`USDT_ETH_TEST5_7CSX`)를 같은 시각에 시작 — 토큰마다 동시 20 | 429 뒤 다시 보내 모두 200(R2) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 39.9초, 초당 5.02건, 응답 200 × 200, 429 0이었다. |
| R2 | 전체 144.9초, 합계 600건 성공, 합계 초당 4.14건(토큰별 1.39·1.38·1.40)이었다. 토큰마다 429가 40건(합계 120건)이었고, 429 응답 120건 모두 헤더 `x-ratelimit-limit: 200`·`x-ratelimit-windowsize: 60`과 `x-reason` "Exceeded WRITE Limit of Tenant for POST /v1/vault/accounts/:vaultAccountId/:assetId max: 200 … window: 60"이 있었다. `Retry-After`는 19~25초였다. 429가 아닌 오류는 없었고, 응답 주소는 모두 그 vault의 기본 자산 주소와 같았다. |

## 읽은 것

- 세 토큰을 합친 속도가 한 토큰만일 때의 0.82배였고 429가 0에서 120으로 늘었다 — 토큰 종류끼리 한도를 나눠 쓰는 것으로 보인다(FB-ANS-05의 workspace 단위 한도와 같은 방향).
- 429 사유에는 자산이 아니라 경로 모양과 Tenant가 적혀 있다. 이 경로의 한도는 60초에 200건(초당 약 3.3건)으로 보인다.
- 앞 동시성 시험(`fb-concurrency-direct-test-2026-10-28.md`)의 동시 20 초당 5.04건은 39.6초 실행의 평균이고 그때도 429가 7건 있었다. 60초 창을 이어서 도는 지속 처리량으로 일반화할 수 없다.

## 만든 벤더 자원

- Fireblocks 테스트넷: vault 400개에 토큰 wallet 800개(USDC Ethereum 400, USDC Base 200, USDT Ethereum 200). 자금 없음.

## 남은 질문

1. 운영 workspace(계약 등급)에서 이 경로의 한도.
2. 다른 쓰기 경로(vault 만들기·송금 만들기)와 한도를 나눠 쓰는지 — 429 사유가 경로별로 적혀 있지만 시험하지 않았다.
