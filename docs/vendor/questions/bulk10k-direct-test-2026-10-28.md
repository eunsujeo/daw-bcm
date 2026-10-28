# 기록 — 직접 시험: Fireblocks bulk vault 1만 개(2026-10-28)

> 주소 재고를 채우는 시간을 보려고 사용자 지시(2026-10-28 '만건 시간체크부터 하자', '생성이 끝나면 만건 모두 비노출해보자')로 돌렸다. 송금은 하지 않았다.
> 실행: 저장소 밖 스크립트(`bulk10k.py`·`hide10k.py`·`h3.py`, Fireblocks REST를 직접 부름). 실행자는 조율 세션이다. 2026-10-28T03:46:55Z~03:55:11Z.
> 환경: Fireblocks **테스트넷 workspace**(API 환경 US).
> 관찰은 이 workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 기본 숨김은 지금 동작대로 설계하고 벤더에 묻지 않는다(사용자 2026-10-28 '지금 동작이 좋아. 질문안해도 돼').
> 원 기록: `~/Workspace/nonce-test/runs/bulk10k-2026-10-28/`(`bulk10k.log`·`bulk10k-final.json`·`hide10k.log`). 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 주소를 옮기지 않았다.
> 근거: FB-VAULT-17(R1, 보조 R2)·FB-VAULT-18(R3)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| B1 | `POST /v1/vault/accounts/bulk` {count 10000, baseAssetIds [`ETH_TEST5`, `BASECHAIN_ETH_TEST5`], names 1만 개}, Idempotency-Key 지정 — 한 번만 보냄 | 201(R1) |
| B2 | `GET /v1/vault/accounts/bulk/{jobId}` 약 10초 간격 28번 | `In Progress` 27번 → `Success`(R1) |
| B3 | 최종 상태 응답 전체 검사 | (R2) |
| H1 | `POST /v1/vault/accounts/{id}/hide` 첫 10개(병렬 5) | 모두 400(R3) |
| H2 | 나머지 숨기기 — H1 결과를 보고 약 2분 20초 만에 중단 | 기록은 H1의 10개만 남음 |
| H3 | `GET /v1/vault/accounts/{id}` — 처음·중간·끝 표본 5개와 앞 시험(`bulk-address-direct-test-2026-10-28.md` T1)의 vault 하나 | 모두 200(R3) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 시작 응답은 HTTP 201 {jobId, approvalRequestId null}(3318ms)이었다. 상태 조회는 27번 `{"status":"In Progress"}`만 왔고(진행 정보·vaultAccounts 없음) 시작부터 322초 뒤 28번째 조회에서 `Success`였다 — 첫 Success 관찰 기준이며 실제 완료는 그 앞 10초 안이다. 시작·상태 조회 응답에 X-RateLimit-*·Retry-After 헤더는 없었고 429도 없었다. |
| R2 | 최종 응답의 vaultAccounts는 10,000개, vault id는 이어진 번호였다. 두 자산 주소가 다른 vault 0개, 주소 중복 0개, 빈 주소 0개였다. |
| R3 | 숨기기 첫 10개는 모두 HTTP 400 {"message":"Vault account is already hidden, cannot hide","code":1019}였다. 표본 5개와 앞 시험의 bulk vault를 읽으면 6개 모두 `hiddenOnUI` true였다 — bulk 요청에는 숨김 칸이 없다(SDK 34.0.0 `CreateMultipleAccountsRequest`). |

## 만든 벤더 자원

- Fireblocks 테스트넷: vault 1만 개(이름 `bcm-ct-bulk10k-40f456-1`~`-10000`, 자산 `ETH_TEST5`·`BASECHAIN_ETH_TEST5`, 자금 보내지 않음, `hiddenOnUI` true).

## 남은 질문

1. 여러 작업을 동시에 돌릴 때 시간·한도(이번엔 한 작업만).
2. 상태 응답에 진행률이 없다 — 끝나기 전에는 몇 개가 만들어졌는지 알 수 없다.
