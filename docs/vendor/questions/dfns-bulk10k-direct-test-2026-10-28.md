# 기록 — 직접 시험: Dfns bulk 지갑 1만 개(2026-10-28)

> 유저 1만 명분 재고를 채우는 시간을 보려고 사용자 지시(2026-10-28 'Dfns bulk 1만 개를 한 번 해보자')로 돌렸다. 송금·키 재사용 호출은 하지 않았다.
> 실행: 저장소 밖 스크립트(Dfns REST를 직접 부름). 실행자는 조율 세션이다. 2026-10-28T06:15:28Z~06:17:51Z.
> 환경: Dfns **SaaS sandbox**(EthereumSepolia).
> 시간 기준: (a) 시작 사용자 액션 시작부터, (b) 시작 POST 응답 수신부터.
> 관찰은 이 org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·HSM 키 저장소는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/dfns-bulk10k-2026-10-28/`(`bulk10k.log`·`bulk10k-wallets.json`). 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 지갑 id와 주소를 옮기지 않았다.
> 근거: DFNS-WALLET-27(R1, 보조 R2·R3)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| K1 | `POST /wallets/bulk-create` {network `EthereumSepolia`, count 10000, name 접두어} — 한 번만 | 200 `Pending`(R1) |
| K2 | `GET /wallets/bulk-create/{jobId}` 약 21초 간격 7번 | `InProgress` 6번 → `Completed`(R1) |
| K3 | `GET /wallets/bulk-create/{jobId}/wallets?limit=1000` + `paginationToken` | 10쪽에 1만 개, 기록한 1·2·10쪽 200(R2) |
| K4 | 기록된 응답의 한도 헤더 | (R3) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 시작 응답은 HTTP 200 {id, status `Pending`}(사용자 액션 732ms·POST 1099ms)이었다. 상태 조회는 처음부터 `InProgress`였고 completedCount가 0 → 1500 → 3500 → 5000 → 7000 → 9500으로 올랐으며, (b) 126.3초(a 128.1초) 조회에서 `Completed` 10000/10000이었다. 마지막 미완료 관찰은 (b) 105.4초였고 실제 완료 시각은 재지 않았다. |
| R2 | 목록은 `limit=1000`을 받아들였고 응답 칸은 `items`·`nextPageToken`(마지막 쪽은 `items`만)이었다. `nextPageToken`을 `paginationToken`으로 넘겨 10쪽, 15.0초에 받았다. 지갑 10000개, 주소 중복 0·빈 주소 0, 이름 번호 0~9999가 빠짐없이 있었다. 주소 목록을 다 받기까지 (a) 143.2초·(b) 141.3초였다. |
| R3 | 기록된 응답의 `x-ratelimit-limit`은 100이었다. `x-ratelimit-remaining`은 각 창 첫 기록에서 99였고 연속 기록에서는 호출마다 1씩 줄었다. 목록 2쪽→10쪽 사이는 97→89였다(3~9쪽 헤더는 기록하지 않음). 429 기록은 없었다. |

## 만든 벤더 자원

- Dfns sandbox: 마스터 키 1개(묶음 것), EthereumSepolia 지갑 10000개(이름 `bcmbulk10k-59070-0`~`-9999`).

## 남은 질문

1. 목록 limit을 1000보다 크게 줄 수 있는지.
2. 더 큰 묶음(10만 이상)의 시간.
3. 온프렘에서 같은 동작인지.
4. 진행 중 completedCount — 100개 시험(DFNS-WALLET-24)에서는 0으로만 보였고 이번엔 올랐다.
