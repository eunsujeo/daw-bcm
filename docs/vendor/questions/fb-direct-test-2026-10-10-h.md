# 기록 — Fireblocks 직접 시험 묶음 H: 거래 `lastUpdated`와 웹훅·재전송·조회 (2026-10-10)

> M2 2b의 Fireblocks 신구 판단(벤더 시각)에 거래 `lastUpdated`를 쓸 수 있는지 묻기 전에 보려고 impl이 만든 계약 시험 `FireblocksLastUpdatedObservationTest`(묶음 H, 설계 fb-direct-tests.md 3절 H)를 실행했다 — 2026-10-10 16:22:24Z~16:54:22Z(KST 10-11 01:22~01:54), 완료(complete true, gaps 없음, 조회 오류 0). vendor-qa가 사용자 지시로 impl 창에서 실행했다. 같은 날 앞선 1회(16:18Z)는 웹훅 생성 단계에서 송금 전에 멈췄다(설명의 하이픈 거절 — 자금 이동 없음).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A~F와 같은 workspace). Ethereum Sepolia, USDC_ETH_TEST5_0GER 0.01, 같은 workspace의 vault 사이 1건(묶음 F의 목적지 vault 재사용). 웹훅은 사용자가 콘솔에서 만든 것(Webhooks v2, ENABLED, 구독 5종 — `transaction.created`·`transaction.status.updated` 포함)을 썼고 수신은 사용자 Cloudflare Worker(헤더·본문 원문 바이트 저장)다.
> 관찰은 이 workspace·이 시점의 거래 1건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/lastupdated/20261010T162224Z-2d669695/`(manifest.json·h-summary.json·call-001~086 원 요청·응답, `webhook-dump.json` = Worker 저장본 중 이 실행의 Fireblocks 전달 21건, `jwks-us.json`·`jwks-us.headers.txt` = 검증에 쓴 공개 키 응답 본문·헤더 사본 — 빌드 산출물, 커밋하지 않음). vendor-qa가 h-summary가 아니라 원 응답과 Worker 저장본을 직접 읽어 아래 값을 대조했다. workspace id·주소·웹훅 주소는 옮기지 않았다.
> 근거: FB-TX-17(R1, 보조 R2·R3·R7·C3·C4)·FB-WH-10(R4, 보조 R5·R6·C6·C7·C8)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가). 이 근거로 Fireblocks 벤더 시각 관문을 열지 않는다(같은 `lastUpdated`로 내용이 다른 알림이 있었다 — R1·R7).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | `GET /v1/webhooks/{id}`(사용자 웹훅) | 200, ENABLED |
| C2 | `POST /v1/transactions` — 출발 vault → 목적지 vault(`VAULT_ACCOUNT` 둘), USDC 0.01 | 200, 거래 1건(16:23:29Z 요청 시작·16:23:32Z 응답 기록) |
| C3 | `GET /v1/transactions/{id}` 약 2초마다 72회 — 요청 직후부터 종료(COMPLETED) 뒤, 그리고 r1·r2·r3 | 모두 200 |
| C4 | `GET /v1/transactions`(목적지 vault 필터, after·before 창, limit 500) — r1(16:24:20Z)·r2(16:35:23Z)·r3(16:54:21Z) | 모두 200, 각 1행 |
| C5 | `GET /v1/webhooks/{id}/notifications?resourceId={거래 id}` — r1·r2·r3 | 모두 200, 각 7건 |
| C6 | `POST /v1/webhooks/{id}/notifications/resend_by_resource` 본문 `{"resourceId": 거래 id, "excludeStatuses": []}` — 2회(16:30:21Z, 16:36:22Z) | 둘 다 202 |
| C7 | (시험 밖) Worker 저장본을 Cloudflare 관리 API로 받음(실행 뒤) | 이 실행의 Fireblocks 전달 21건(서명 헤더로 구분) |
| C8 | (시험 밖) C7의 21건 서명을 vendor-qa가 검증 — `https://keys.fireblocks.io/.well-known/jwks.json`(US, 200, `cache-control: public, max-age=3600, s-maxage=3600`, 키 2개 RS512 — 응답 본문 jwks-us.json·헤더 jwks-us.headers.txt 사본)의 공개 키로, 헤더의 JWS 헤더와 본문 원문 바이트(base64url)로 다시 만든 입력을 openssl `dgst -sha512 -verify`로 확인. 대조로 본문 끝에 한 바이트를 더한 입력도 확인 | 아래 R6 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (웹훅 원래 전달 7건 — 알림 순서대로) `transaction.created` SUBMITTED `lastUpdated` 1791649413205 → `transaction.status.updated` QUEUED 1791649415451 → PENDING_SIGNATURE 1791649416264 → BROADCASTING(확인 0) 1791649419122 → CONFIRMING/PENDING_BLOCKCHAIN_CONFIRMATIONS(확인 0) 1791649419372 → CONFIRMING/PENDING_BLOCKCHAIN_CONFIRMATIONS(확인 1) **1791649419372** → COMPLETED/CONFIRMED(확인 3) 1791649461408. 상태가 바뀔 때마다 `lastUpdated`가 커졌고, CONFIRMING 확인 0 알림과 확인 1 알림은 `lastUpdated`가 같았다 — 서로 다른 알림 id·알림 `createdAt`이고, `data`는 확인 수뿐 아니라 블록 정보·`blockchainIndex`(R7)와 수수료 관련 필드(`fee`·`networkFee`·`feeInfo`)·`blockchainInfo`도 달랐다. 모든 전달의 `data.id`는 이 거래였다. 값을 밀리초 epoch로 읽으면 SUBMITTED가 16:23:33.205Z, COMPLETED가 16:24:21.408Z다. |
| R2 | (단건 조회 C3) 상태가 바뀐 지점의 값: SUBMITTED 1791649413205, PENDING_SIGNATURE 1791649416264, CONFIRMING 확인 0 1791649419372, CONFIRMING 확인 1 1791649419372(그대로), COMPLETED 확인 3 1791649461408 — 같은 상태의 웹훅 `data.lastUpdated`와 모두 같았다. QUEUED·BROADCASTING은 2초 간격 조회에 보이지 않았다(웹훅에만). COMPLETED 뒤 r1·r2·r3 단건 조회는 모두 1791649461408이었다. |
| R3 | (목록 조회 C4) r1·r2·r3 모두 이 거래 1행, COMPLETED, `lastUpdated` 1791649461408 — 단건 조회와 같았다. |
| R4 | (재전송 C6 → Worker 저장본) 재전송 두 번마다 7건이 다시 왔다(16:30:24~16:30:26Z, 16:37:24~16:37:26Z). 다시 온 7건은 각각 원래 전달과 **알림 `id`가 같았고 본문 원문 바이트(sha256)도 같았다** — `createdAt`(알림 시각)·`data.lastUpdated`·`data` 전체가 원래 값 그대로였다. 다시 온 순서는 원래 알림 순서와 같았다. |
| R5 | (알림 목록 C5) r1·r2·r3 모두 7건, `status` COMPLETED. 각 알림의 `createdAt`은 그대로였고 `updatedAt`은 재전송마다 새 값으로 바뀌었다. (C7 Worker 웹훅 원문) 받은 알림의 최상위 키는 `id`·`eventType`·`resourceId`·`createdAt`·`webhookId`·`workspaceId`·`data`였다(`webhookId`는 FB-WH-05의 표에 없는 키). |
| R6 | (서명 C8) 21건 모두 `Fireblocks-Webhook-Signature`가 `header..signature`(가운데 비어 있음) 모양이고 JWS 헤더는 `alg` RS512·`kid` 하나(JWKS의 두 키 중 하나)였다. 21건 모두 원문 바이트 기준 검증 성공, 한 바이트를 더한 입력은 21건 모두 실패했다. Legacy 헤더 `Fireblocks-Signature`는 21건 모두 없었다. |
| R7 | (블록 정보 — 웹훅 원래 전달과 C3) 같은 `lastUpdated` 1791649419372의 두 CONFIRMING 알림 가운데 확인 0 알림은 `blockInfo`가 빈 객체 `{}`이고 `blockchainIndex`가 없었으며, 확인 1 알림은 `blockInfo` {blockHeight "11885711", blockHash 0x79d2…737e}와 `blockchainIndex` "10"이 있었다. 같은 상태의 단건 조회도 같았다(확인 0은 `blockInfo` {"blockHash": null} — 웹훅의 `{}`와 표기가 다름, 확인 1은 같은 블록 값). `txHash`·`destinationAddress`는 BROADCASTING부터 있었고 `amountInfo.amount`는 모든 알림에서 "0.01"이었다. COMPLETED의 `blockInfo`·`blockchainIndex`는 확인 1과 같았다. |

## 읽는 법

- R1·R2: 이 거래에서는 상태가 바뀔 때 `lastUpdated`가 커졌고, 웹훅·단건 조회가 같은 상태에서 같은 값을 줬다. 그러나 **같은 `lastUpdated`로 내용이 다른 알림 두 건**(CONFIRMING 확인 0·1)이 있었다 — `lastUpdated`만으로 둘의 신구를 가를 수 없다. 두 알림은 확인 수만이 아니라 블록·레그 정보도 달랐다(R7) — 신구 판단에 쓰려면 같은 값일 때의 처리를 설계가 정해야 한다.
- R1·R2: `lastUpdated`는 Fireblocks 쪽 시각이다. 이 실행의 BCM 쪽 기록 시각(capturedAt)과 견주면 COMPLETED 값(16:24:21.408Z)이 그 상태를 처음 본 조회의 기록 시각(16:24:19.95Z)보다 늦다 — 두 시계를 섞어 비교하지 않는다.
- R7: 같은 `lastUpdated`의 두 알림은 확인 수만이 아니라 **블록 정보와 `blockchainIndex`의 유무**도 달랐다(확인 0은 블록·레그 정보 없음). 블록 정보가 비어 있는 알림과 채워진 알림이 같은 벤더 시각을 가질 수 있다는 뜻이다(비어 있는 것이 실제로 블록 미포함인지는 아래처럼 근거가 없다). 웹훅(`{}`)과 조회(`{"blockHash": null}`)는 "블록 없음"을 다르게 적었다.
  - `destinationAddress`가 BROADCASTING부터 있었다 — FB-TX-13(v1 데이터 객체 문서)의 "CONFIRMING, COMPLETED … 그 밖에는 비어 있음"과 다른 관찰이다. BCM이 BROADCASTING을 무시하는 판단은 이 관찰로 바꾸지 않는다(질문 후보로만 둔다).
  - 지금 설계(main 3316f08, impl 확인)에서는 확인 0 알림이 레그 번호 없는 관찰이 되어 입력 단위 보류(NO_LEG_INDEX)를 만들고, 확인 1·COMPLETED 처리는 막지 않는다. 대신 Fireblocks 관문을 연 뒤 이번 확인 0과 같은 레그 번호 없는 새 관찰은 사람 대사용 입력 보류가 된다(같은 알림·관찰의 재수신은 보류를 다시 쌓지 않는다. 모든 입금에 이런 알림이 오는지는 이번 1건으로 알 수 없다).
  - 블록 정보가 비어 있는 CONFIRMING을 '아직 블록에 들어가지 않음'(관찰 없음)으로 볼 문서 근거는 없다 — `blockInfo`는 "The hash and height of the block in which the transaction was mined"이고 blockHash null은 목적지가 여럿인 outgoing 거래에 대해서만 적혀 있으며(FB-TX-13), 하위 상태 `PENDING_BLOCKCHAIN_CONFIRMATIONS`는 "The transaction is awaiting confirmation on the blockchain."까지만 말한다([Sub-statuses](https://developers.fireblocks.com/reference/sub-statuses)). 이번 1건에서 확인 0과 빈 블록 정보가 함께 나온 것은 그 해석과 같은 방향일 뿐이다 — 질문 후보: "CONFIRMING에서 `blockInfo`가 비어 있으면 아직 블록에 포함되지 않았다는 뜻인가, 그때 `blockchainIndex`도 늘 없는가".
- R3: COMPLETED 뒤 30분 동안 세 조회(종료 직후·약 11분 뒤·30분 뒤)에서 값이 같았다. 조회 사이를 연속으로 본 것은 아니고, reorg·되돌림 때의 값은 보지 않았다.
- R4: 재전송은 새 알림을 만들지 않고 **같은 알림을 같은 바이트로 다시 보냈다** — 알림 `id`로 중복을 거를 수 있고, 재전송된 알림의 `data.lastUpdated`는 그 알림이 처음 만들어질 때의 값이다(지금 거래 상태가 아니다). 그래서 재전송으로 받은 옛 상태 알림이 최신 상태 뒤에 도착할 수 있다 — 신구 판단이 이를 견뎌야 한다.
- R6: 공개 문서(FB-WH-06)대로 원문 바이트로 서명이 맞았다. Legacy 헤더가 오지 않은 것은 문서의 "until March 20th, 2026"과 같은 방향이다.
- 이 시험이 답하지 않은 것: 외부에서 들어온 입금(source `UNKNOWN`)의 `lastUpdated`, 상태가 거꾸로 가는 경우(FAILED 등), 여러 거래 사이의 비교, `lastUpdated`의 보장(뜻은 FB-TX-13 — "last update date and time"까지), 단위(밀리초로 읽으면 맞지만 문서는 "Unix timestamp"까지만).
