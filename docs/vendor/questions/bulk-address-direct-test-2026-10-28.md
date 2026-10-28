# 기록 — 직접 시험: 주소 미리 생성(bulk·HD, 2026-10-28)

> 고객 입금 주소를 미리 만들어 두고 나중에 계정에 연결하는 방식을 보려고 사용자 지시(2026-10-28 '둘 다 시험해주세요', '시간 측정도 해주세요')로 돌렸다. 실제 테스트넷 송금(USDC 0.01 세 번)이 나갔다.
> 실행: Fireblocks는 옛 프로젝트 하네스(`~/Workspace/daw-bcm-v1` `adapters/bcm-provider`)의 임시 시험(`-PcontractTest`, 끝난 뒤 지움), Dfns 시간 측정은 저장소 밖 스크립트(`hdtime.py`, 벤더 REST를 직접 부름). 실행자는 조율 세션이다.
> 환경: Fireblocks **테스트넷 workspace**(API 환경 US, Java SDK 34.0.0) · Dfns **SaaS sandbox**(Java SDK 1.0.0-aa54832889ec, 시간 측정은 REST). EthereumSepolia·BaseSepolia.
> 관찰은 이 workspace·org·시점의 1회 실행이며(Dfns bulk D1·D2만 두 실행) 벤더 보장이 아니다(questions/README "직접 시험 먼저"). Dfns 온프렘 release·HSM 키 저장소·메인넷은 보지 않았다.
> 원 기록: `~/Workspace/nonce-test/runs/bulk-address-2026-10-28/`(`fb.log`·`fb-webhook.log`·`dfns.log`·`dfns-hd-timing.log`). 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 vault·키·지갑 id·주소·txHash를 옮기지 않았다.
> 근거: FB-VAULT-14(R1, 보조 R2)·FB-VAULT-15(R3)·FB-WH-13(R4)·DFNS-WALLET-17(R5)·DFNS-WALLET-18(R6)·DFNS-WALLET-19(R7)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | Fireblocks `POST /v1/vault/accounts/bulk` {count 3, baseAssetIds [`ETH_TEST5`, `BASECHAIN_ETH_TEST5`], names 3개}, 이어 `GET /v1/vault/accounts/bulk/{jobId}` | 201 → `Success`(R1) |
| T2 | 같은 API {count 1, baseAssetIds [`ETH_TEST5`, `USDC_ETH_TEST5_0GER`]} | 400(R2) |
| T3 | T1 vault 하나(USDC 자산 없음)로 USDC 0.01 송금, 받는 쪽 거래 목록·vault 자산 조회 | 입금 COMPLETED(R3) |
| T4 | 콘솔 웹훅(v2) 알림 목록 조회 — T3 받는 쪽 거래 | 알림 2건 전달(R4) |
| T5 | USDC 0.01을 USDC 자산 없는 vault·있는 vault로 하나씩, 알림 목록 30초 간격 4번 조회 | 두 입금 모두 알림 2건 전달(R4) |
| D1·D2 | Dfns `bulkCreateWallets` {network EthereumSepolia·BaseSepolia, count 3} | 402(R5) |
| D3 | SDK 소스 확인 — `BulkCreateWalletsRequest` | (R5) |
| D4 | HD 미리 생성 직렬 10명 — 고객마다 ① `POST /keys` `deriveFrom {keyId 기존 마스터 키, path m/1000~m/1009}` ② 그 키 id로 EthereumSepolia 지갑 ③ 같은 키 id로 BaseSepolia 지갑 | 모두 200(R6) |
| D5 | 같은 ①②③을 고객 5명(m/1010~m/1014) 동시에 | 모두 200(R6) |
| D6 | D4·D5 응답 헤더의 한도 정보 | (R7) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | Fireblocks bulk vault 생성은 비동기 작업이다 — 시작 201 `{jobId, approvalRequestId null}`, 상태 1.5초 `In Progress` → 4.9초 `Success`. 상태 응답 `vaultAccounts`에 vault마다 자산별 주소가 있고, **한 vault의 `ETH_TEST5`·`BASECHAIN_ETH_TEST5` 주소가 같았다**(3/3). |
| R2 | baseAssetIds에 토큰을 넣으면 400 `BAD_CLIENT_REQUEST` "Mass vault accounts creation is only supported for base assets"였다. 실패 뒤 vault가 생겼는지는 따로 조회하지 않았다. |
| R3 | USDC 자산이 없는 vault(`getVaultAccountAsset`이 404 code 1006)로 USDC 0.01을 보내자 약 63초 뒤 받는 쪽 거래가 COMPLETED(subStatus CONFIRMED, 보낸 쪽 External)로 `GET /v1/transactions?destType=VAULT_ACCOUNT&destId=…`에 잡혔고, **vault 자산에 USDC가 저절로 생겼다**. T5의 두 번째 vault에서도 받는 거래 COMPLETED와 USDC 자산 조회 성공을 확인했다. |
| R4 | 웹훅(v2, ENABLED, transaction.created·transaction.status.updated 등 구독) 알림 목록에서 USDC 자산이 없던 vault의 입금 거래에 transaction.created·transaction.status.updated 2건이 있었고 둘 다 전달 COMPLETED였다. USDC 자산이 이미 있는 vault로의 입금도 같은 두 종류·2건·COMPLETED였다. 알림 본문 내용은 보지 않았다. |
| R5 | Dfns sandbox org에서 bulk 지갑 생성은 402였다(두 실행에서 총 4회, "Feature disabled. Contact support to enable." 본문은 두 번째 실행의 2회에서 확인). SDK `BulkCreateWalletsRequest`의 칸은 network·count·name·tags·keystoreId뿐이고 기존 마스터 키를 지정하는 칸은 없다(`CreateKeyRequest`에는 `masterKey`·`deriveFrom`이 있음). |
| R6 | HD 미리 생성은 직렬 10명이 40.0초(고객당 4.0초)였다. POST 시간 중앙값(최소~최대): ① 658(643~959)ms ② 438(394~558)ms ③ 410(390~600)ms. 호출마다 사용자 액션(init+서명)이 중앙값 약 740ms 따로 걸렸다. 동시 5명은 전체 4.1초였고 POST 시간은 늘지 않았다(① 660 ② 392 ③ 401ms), 429는 없었다. **②③ 주소는 15/15 같았다.** |
| R7 | 응답 헤더 `x-ratelimit-limit: 100`, `x-ratelimit-remaining`이 POST마다 1씩 줄고, `retry-after` 약 60초, `x-ratelimit-reset`은 시작 약 60초 뒤였다 — 60초 창에 POST 100으로 보인다. 사이의 사용자 액션 호출이 같은 창에 세지는지는 확정하지 못했다. 단순 환산(보장 아님): 천만 명 직렬 약 463일, 동시 5 약 95일, 60초에 POST 100이면 고객당 POST 3 → 약 210일. |

## 만든 벤더 자원

- Fireblocks 테스트넷: vault 3개(T1, 이름 `bcm-ct-bulk-95c64b-1~3`) — 두 곳에 USDC 0.02·0.01이 남음. 소스 vault에서 USDC 0.03과 가스가 나감.
- Dfns sandbox: 파생 키 15개(경로 m/1000~m/1014)와 지갑 30개(이름 `hdtime-*`). 마스터 키는 같은 날 HD 시험(`dfns-hd-direct-test-2026-10-28.md`)의 것을 썼다.

## 남은 질문(벤더 답 필요)

1. Dfns: bulk 지갑 생성으로 여러 네트워크에 같은 주소를 줄 방법(기존 마스터 키 지정, 다른 네트워크 일괄 추가)이 있는지. sandbox는 계약 전이라 켤 수 없다(사용자 2026-10-28).
2. Dfns: 온프렘 API 호출 한도를 정하거나 올릴 수 있는지, 사용자 액션 서명 호출도 한도에 세는지.
3. Fireblocks: bulk vault API는 SDK 설명상 beta다 — 정식 지원 일정, 작업 수 한도(쓰기 한도는 FB-ANS-05 남은 질문).
