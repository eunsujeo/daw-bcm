# 기록 — 직접 시험: Dfns bulk 지갑 생성·키 재사용 지갑 생성(2026-12-11)

> 사용자 지시(2026-12-11 "해봐")로 Dfns sandbox를 불렀다. 송금은 하지 않았다.
> 실행: BCM `bcm-scheduler` 시험(`DfnsLiveFillTest` — Dfns 어댑터, Testcontainers DB)과 저장소 밖 직접 호출 도구(`Probe.java`, REST 직접). 2026-12-11T08:21:50Z~08:35:38Z.
> 환경: Dfns **SaaS sandbox**(EthereumSepolia·BaseSepolia·SolanaDevnet). 서비스 계정 자격 증명은 RSA 3072(PKCS#8). BCM 시험은 설정을 `local`로 띄우고 어댑터만 Dfns로 바꿨다 — 원 기록 표의 provider 값은 `local`이다.
> 관찰은 이 org·시점의 1회 실행이며 벤더 보장이 아니다. 온프렘 release·HSM 키 저장소는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/20261211T082144Z-f1-s11/`·`20261211T083415Z-f1-s11/`. 저장소 밖이라 커밋하지 않는다. 비밀 값·사용자 액션 토큰은 기록하지 않았다. 이 문서에는 키·지갑 id와 주소를 옮기지 않았다.
> 근거: DFNS-WALLET-28(R1, 보조 R2·R3)·DFNS-WALLET-29(R6, 보조 R1·R4)·DFNS-WALLET-30(R4)으로 등록(kind direct-test — 벤더 보장이 아니고 자동화 근거가 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | `POST /auth/action/init` {userActionHttpPath `/wallets/bulk-create`, payload {network `EthereumSepolia`(문자열), count 2, name 접두어}} — 08:21:50~59 BCM 시험이 EthereumSepolia·SolanaDevnet 두 본문으로(원 본문은 남지 않음, 로그에 HTTP 400만), 08:33:09 직접 호출 도구가 EthereumSepolia로 한 번 더(원 본문 남김) | 400(R1) |
| T2 | 옛 job(2026-10-28)의 `GET /wallets/bulk-create/{jobId}` | 200(R2) |
| T3 | `POST /auth/action/init` {같은 경로, payload {networks [`EthereumSepolia`], count 2, name 접두어}}, 비교로 `/wallets` 지갑 생성 init 하나(둘 다 보내지 않음) | 200·200(R1) |
| T4 | 사용자 액션 서명 뒤 `POST /wallets/bulk-create` {networks [`EthereumSepolia`], count 2, name 접두어}, 같은 모양으로 [`SolanaDevnet`] | 둘 다 200(R3) |
| T5 | job 지갑 목록 `GET /wallets/bulk-create/{jobId}/wallets`(limit 없음) 두 job | 200(R4) |
| T6 | T5의 EthereumSepolia 지갑 둘 각각의 signingKey.id로 `POST /wallets` {network `BaseSepolia`, signingKey.id} | 둘 다 200(R5) |
| T7 | `GET /wallets/bulk-create/{jobId}` (T4 EthereumSepolia job) | 200(R2) |
| T8 | 같은 job 목록을 limit 1로, 받은 `nextPageToken`을 `paginationToken`으로 다음 쪽, limit 100000 | 200·200·400(R4) |
| T9 | T6 첫 지갑과 같은 signingKey.id·같은 `BaseSepolia`로 `POST /wallets` 한 번 더 | 400(R6) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 본문에 `network`(문자열)를 넣은 init은 400 `{"error":{"id":…,"status":400,"message":"path not found"}}`였다. `networks`(목록)로 넣은 init은 200(challenge·challengeIdentifier·supportedCredentialKinds `Key`)이었다. 2026-10-28 직접 시험([dfns-bulk-direct-test-2026-10-28.md](dfns-bulk-direct-test-2026-10-28.md) D1·D4)의 실행 스크립트는 `network` 문자열을 보냈고 200이었다 — 이번 관찰과 다르다. |
| R2 | job 상태 응답 칸은 id·orgId·status·`networks`(목록)·namePrefix·tags·keystoreId·masterKeyId·totalCount·completedCount·dateCreated·dateUpdated·dateCompleted였다. 2026-10-28 job도 이번 조회에서는 `networks` 목록으로 나왔다. T7은 `Completed`, totalCount 2·completedCount 2. |
| R3 | 두 bulk 시작 모두 HTTP 200 {id, status `Pending`}이었다(서명 단계 포함 약 1~3초). EthereumSepolia job은 시작 약 9초 뒤 `Completed`(dateCompleted − dateCreated). SolanaDevnet job 지갑의 dateCreated는 시작 응답 약 36초 뒤였다. |
| R4 | 목록 응답은 {items, nextPageToken}이고, 마지막 쪽에는 `nextPageToken` 칸이 없었다(null이 아니라 칸 없음). limit 없이 두 지갑이 한 쪽에 왔다(기본 쪽 크기는 알 수 없음). limit 1이면 `nextPageToken`이 영숫자·`_`로 된 64자 문자열이었고, 그것을 `paginationToken`으로 준 다음 쪽은 나머지 하나였고 `nextPageToken` 칸이 없었다. limit 100000은 400 "Query parameters failed validation", details `too_big`·maximum 2000(`limit`)이었다. 지갑 항목 칸은 id·network·status `Active`·signingKey{id, scheme, curve, publicKey, storeId}·address·name·dateCreated·custodial true·tags였고, 이름은 접두어 뒤 0·1(SolanaDevnet 목록은 1·0 차례로 왔다). |
| R5 | 두 BaseSepolia 지갑 생성은 200이었고(서명 단계 포함 약 1~2초) 응답의 network `BaseSepolia`, signingKey.id가 요청과 같았고 address가 있었다. |
| R6 | 400 `{"error":{"id":…,"status":400,"message":"key already used for network","details":{"keyId":<요청 키>,"network":"BaseSepolia","walletId":<T6 지갑 id>}}}`였다. 오류 칸 `error`는 문자열이 아니라 객체였다. |
| R7 | 이 실행의 모든 호출(서명 단계 `/auth/action/init`·`/auth/action` 포함)에서 429는 없었다. 직접 호출 도구가 헤더를 남긴 응답 가운데 job 상태 200(T2·T7)·목록 200·400(T8)·지갑 생성 400(T9)에는 `retry-after`(3~60)·`x-ratelimit-limit` 1000·`x-ratelimit-remaining`(985~999)·`x-ratelimit-reset`이 있었고, 서명 단계 다섯 응답(T1·T3·T9 앞의 init 넷, T9 앞의 action 하나)에는 없었다. |

## 만든 벤더 자원

- Dfns sandbox: bulk job 2개(마스터 키 2개), 지갑 6개(EthereumSepolia 2, SolanaDevnet 2, T6의 BaseSepolia 2). 지우지 않았다.

## 남은 질문

1. 온프렘(번들 2.0.10 이상)에서 같은 요청·응답 모양인지 — 특히 bulk 시작 본문(이번 sandbox·2026-12-11 공개 문서의 `networks` 목록인지, 2026-10-28 관찰의 `network` 문자열인지), 서비스 계정 자격 증명 키 종류, API host.
2. 목록 기본 쪽 크기 — 공개 API reference는 500(2026-12-11 확인), 관찰하지 않음(이번엔 2개라 한 쪽에 옴).
3. 서명 단계의 429와 `Retry-After`(이번엔 한도를 넘기지 않음).
