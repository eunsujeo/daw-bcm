# 기록 — 직접 시험: Dfns bulk 지갑 100개(2026-10-28)

> 주소 재고를 Dfns bulk로 채우는 시간을 보려고 사용자 지시(2026-10-28 '100개 시간측정만 하자')로 돌렸다. Dfns에는 숨김 기능이 없어 100개로 한정했다. 송금·키 재사용 호출은 하지 않았다.
> 실행: 저장소 밖 스크립트(`bulk100.py`, Dfns REST를 직접 부름). 실행자는 조율 세션이다. 2026-10-28T05:34:30Z~05:35:07Z.
> 환경: Dfns **SaaS sandbox**(EthereumSepolia).
> 관찰은 이 org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·HSM 키 저장소는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/dfns-bulk100-2026-10-28/bulk100.log`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 지갑 id와 주소를 옮기지 않았다.
> 근거: DFNS-WALLET-24(R1, 보조 R2·R3)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | `POST /wallets/bulk-create` {network `EthereumSepolia`, count 100, name 접두어} — 한 번만 | 200 `Pending`(R1) |
| T2 | `GET /wallets/bulk-create/{jobId}` 약 5~6초 간격 8번 | `Pending` 7번 → `Completed`(R1) |
| T3 | `GET /wallets/bulk-create/{jobId}/wallets?limit=100` | 200(R2) |
| T4 | 모든 응답의 한도 헤더 | (R3) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 시작 응답은 HTTP 200 {id, status `Pending`}(1111ms, 사용자 액션 서명 제외)이었다. 상태 조회 7번은 `Pending`·completedCount 0·totalCount 100이었고, 시작 응답부터 34.9초 뒤 8번째 조회에서 `Completed` 100/100이었다. 마지막 `Pending` 관찰은 29.0초였고 실제 완료 시각은 재지 않았다. |
| R2 | 지갑 목록 응답은 `items`만 있었고(다음 페이지 토큰 없음) 지갑 100개, 주소 중복 0·빈 주소 0, 이름 번호 0~99였다. |
| R3 | 응답 헤더 `x-ratelimit-limit` 100, `x-ratelimit-remaining`이 시작 POST 뒤 99에서 상태·목록 조회(GET)마다 1씩 줄어 91이 됐다. 429는 없었다. |

## 만든 벤더 자원

- Dfns sandbox: 마스터 키 1개(묶음 것), EthereumSepolia 지갑 100개(이름 `bcmbulk100-21621-0`~`-99`).

## 남은 질문

1. 100개를 넘는 묶음에서 지갑 목록의 페이지 처리.
2. 진행 중 completedCount가 늘 0인지.
3. 큰 묶음의 시간.
4. 온프렘에서 같은 동작인지.
