# 기록 — 직접 시험: Dfns bulk 지갑 생성(2026-10-28)

> sandbox org에서 bulk 지갑 생성이 켜진 뒤(벤더 회신 2026-10-28 "Enabled"), 주소 재고를 bulk로 채울 수 있는지와 bulk 지갑의 키로 다른 EVM 네트워크 지갑을 같은 주소로 만들 수 있는지 보려고 사용자 지시로 돌렸다. 송금은 하지 않았다.
> 실행: 저장소 밖 스크립트(`bulk.py`, Dfns REST를 직접 부름). 실행자는 조율 세션이다. 2026-10-28T05:32:20Z~05:33:06Z.
> 환경: Dfns **SaaS sandbox**(EthereumSepolia·BaseSepolia). 요청 모양은 Java SDK 1.0.0-aa54832889ec `BulkCreateWalletsRequest`.
> 관찰은 이 org·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·HSM 키 저장소는 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/dfns-bulk-2026-10-28/bulk.log`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 키·지갑 id와 주소를 옮기지 않았다.
> 근거: DFNS-WALLET-22(R1, 보조 R2·R3)·DFNS-WALLET-23(R4, 보조 R5)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| D1 | `POST /wallets/bulk-create` {network `EthereumSepolia`, count 3, name 접두어} → `GET /wallets/bulk-create/{jobId}` 약 6초 간격 → `GET /wallets/bulk-create/{jobId}/wallets` | 200 `Pending` → `Completed`(R1) |
| D2 | D1 지갑 셋의 `GET /keys/{signingKey.id}`, 작업의 `GET /keys/{masterKeyId}` | 첫 키·마스터 키 200, 나머지 두 키는 경로만 기록(R2) |
| D3 | D1 지갑 셋 각각의 signingKey.id로 `POST /wallets` {network `BaseSepolia`, signingKey.id} | 모두 200(R4) |
| D4 | `POST /wallets/bulk-create` {network `BaseSepolia`, count 3} | 200 → `Completed`(R3) |
| D5 | D1 마스터 키로 `POST /wallets` {BaseSepolia, signingKey.deriveFrom {keyId 마스터, path `m/1147563635/1/0`}} | 400(R5) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 시작 응답은 HTTP 200 {id, status `Pending`}(638ms)이었다. 첫 상태 조회부터 masterKeyId·keystoreId가 있었고, 6.4초 조회는 `Pending`, 12.3초 조회에서 `Completed`(completedCount 3/3)였다. 지갑 목록은 3개였고 이름은 접두어 뒤에 0부터 번호가 붙었다(`…-0`~`…-2`). 지갑마다 signingKey가 달랐다. |
| R2 | 지갑 키 셋의 `store.derivationPath`는 `m/1147563635/1/0`·`/1`·`/2`였다. 상세 속성을 기록한 첫 키는 masterKey false, `store.keyId`가 마스터 키와 같은 MPC 키 id였다(나머지 두 키의 HTTP 상태·속성은 원 기록에 없음). 마스터 키는 masterKey true, ECDSA·secp256k1이었다. |
| R3 | BaseSepolia bulk(D4)도 시작 200이었고 23.0초 조회에서 `Completed` 3/3이었다. masterKeyId가 D1과 달랐고 주소는 D1과 겹치지 않았다. |
| R4 | D1 지갑 각각의 signingKey.id로 만든 BaseSepolia 지갑은 3건 모두 200(394~424ms)이었고, 주소가 각 EthereumSepolia 지갑과 같았다(3/3). |
| R5 | bulk 지갑의 경로를 마스터 키의 `deriveFrom`으로 다시 쓰자 400 "Request body failed validation", details "m/1147563635 is reserved"(`signingKey.deriveFrom.path`)였다. |

## 만든 벤더 자원

- Dfns sandbox: 마스터 키 2개(D1·D4 묶음), 파생 키 6개, 지갑 9개(EthereumSepolia 3, D3의 BaseSepolia 3, D4의 BaseSepolia 3).

## 남은 질문

1. 큰 묶음의 bulk 시간(100개는 따로 잰다)과, 그 뒤 지갑마다 키 재사용 호출의 한도.
2. 지갑 목록의 페이지 처리(이번엔 3개라 한 번에 옴).
3. 온프렘(번들 2.0.10 이상)에서 같은 동작인지. 시작 응답 코드는 서면 회신(202)과 이번 sandbox 관찰(200)이 다르다(DFNS-WALLET-06 참고).
