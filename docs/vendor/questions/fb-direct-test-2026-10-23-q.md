# 기록 — Fireblocks 직접 시험 묶음 Q: `resend_by_query`의 시간 창 (FQ-21, 2026-10-23)

> FQ-21(재전송 질의의 범위·완료의 뜻)을 묻기 전에 보려고 impl이 만든 계약 시험 `FireblocksResendQueryObservationTest`(묶음 Q, 설계 [fb-direct-tests.md](../../design/fb-direct-tests.md) 3절 Q)를 실행했다 — 2026-10-22 23:54:15Z~2026-10-23 00:30:28Z(KST 10-23 08:54~09:30), 완료(complete true, gaps 없음). 사용자 허락(2026-10-23)으로 사용자가 실행했다. 송금은 하지 않았다(`sendAllowed` false — 최근 72시간 안의 알림을 썼다).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나. 웹훅은 사용자가 콘솔에서 만든 것(Webhooks v2, ENABLED — 시험이 만들거나 지우지 않음), 수신은 사용자 Cloudflare Worker(헤더·본문 원문 바이트 저장).
> 대상: 2026-10-21 11:41Z에 끝난 vault 사이 거래 하나(Ethereum Sepolia)의 알림 7건. 모든 재전송 요청은 `resourceId`로 이 거래만 걸렀다 — `resourceId` 없이 창만 쓰는 운영 요청에서 같은지는 이 시험이 보지 않았다.
> 관찰은 이 workspace·이 시점의 거래 1건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `adapters/bcm-provider/build/contract/fireblocks/resendquery/20261022T235413Z-6f1c8173/`(manifest.json·q-summary.json·call-001~031 원 요청·응답, `webhook-dump.json` = Worker 저장본 475건 — 사용자가 실행 뒤 `~/bin/fetch-webhook-kv.py`로 받음, 이 거래의 전달 17건). 빌드 산출물이라 커밋하지 않는다. vendor-qa가 q-summary가 아니라 원 응답과 Worker 저장본을 직접 읽어 아래 값을 대조했다. workspace id·주소·웹훅 주소는 옮기지 않았다.
> 근거: FB-WH-12(R1, 보조 R2·R3·R4·R5·R6·R7·C1·C2·C3·C4·C5·C6·C7·C8·C9)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 대상 알림

| 알림 | 종류 | 알림 `createdAt` | 거래 `data.status` |
|---|---|---|---|
| N1 | `transaction.created` | 11:41:07.638Z | SUBMITTED |
| N2~N5 | `transaction.status.updated` | 11:41:08.633Z~11:41:12.298Z | QUEUED·PENDING_SIGNATURE·BROADCASTING·CONFIRMING |
| N6 | `transaction.status.updated` | 11:41:49.826Z | CONFIRMING |
| N7 | `transaction.status.updated` | **11:41:52.523Z** | COMPLETED |

거래 `lastUpdated`는 11:41:52.302Z(N7 `createdAt`보다 221ms 앞), N7의 알림 `updatedAt`은 재전송마다 바뀌었다(C4가 쓴 값 2026-10-23 00:00:25.680Z).

## 호출

모든 재전송은 `POST /v1/webhooks/{id}/notifications/resend_by_query`, 본문 `statuses` 네 가지(`COMPLETED`·`FAILED`·`IN_PROGRESS`·`ON_HOLD`)·`events` 두 거래 이벤트·`resourceId` 대상 거래. 시각은 밀리초 epoch(아래는 UTC로 적음). 요청 사이 6분(같은 리소스 5분 간격 — FB-WH-05).

| # | 창 `[startTime, endTime]` | 노린 것 | 응답 | 작업 상태(5초마다, 끝까지) |
|---|---|---|---|---|
| C1 | 11:41:06.638Z ~ 11:41:53.523Z(모든 `createdAt`을 1초 넓혀) | 대조 | 202 `{"total":7}` | 23:54:18.733Z `COMPLETED` processed 7 / total 7 |
| C2 | N7 `createdAt` −1ms ~ +1ms | 기준 = 알림 `createdAt`? | 202 `{"total":1}` | 00:00:20.720Z `COMPLETED` 1/1 |
| C3 | 거래 `lastUpdated` −1ms ~ +1ms | 기준 = 거래 `lastUpdated`? | 200 `{"total":0}` | 작업 없음 |
| C4 | N7 `updatedAt`(보내기 직전 목록 값) −1ms ~ +1ms | 기준 = 알림 `updatedAt`? | 200 `{"total":0}` | 작업 없음 |
| C5 | N7 `createdAt` ~ +1ms | 시작 경계 | 202 `{"total":1}` | 00:18:24.982Z `COMPLETED` 1/1 |
| C6 | N7 `createdAt` −1ms ~ N7 `createdAt` | 끝 경계 | 202 `{"total":1}` | 00:24:26.219Z `COMPLETED` 1/1 |
| C7 | N7 `createdAt` ~ N7 `createdAt` | 시작 = 끝 | 400 `{"message":"startTime must be before endTime"}` | 작업 없음 |
| C8 | C1의 작업 id 상태를 실행 끝(C1 뒤 2,169초)에 다시 읽음 | 작업 기록 보존 | 200 `{"jobId":"be3e…","status":"COMPLETED","processed":1,"total":1}` | — |
| C9 | (시험 밖) Worker 저장본을 Cloudflare 관리 API로 받음(실행 뒤) | 실제 도착 대조 | 475건, 이 거래 17건 | — |

202 응답 넷(C1·C2·C5·C6)의 `Location`은 모두 같은 경로 `…/notifications/resend_by_query/jobs/be3e8a0308b1d8ff675c608b608fa39d`였다.

## 관찰

| # | 관찰 |
|---|---|
| R1 | (기준 시각) 한 시각만 감싼 2ms 창 셋 가운데 알림 `createdAt`을 감싼 C2만 그 알림을 골랐고(`total` 1), 거래 `lastUpdated`(C3)·알림 `updatedAt`(C4)를 감싼 창은 `200 {"total":0}`이었다. 이 시험에서 창은 **알림 `createdAt`** 으로 걸렀다. |
| R2 | (경계) 시작을 `createdAt`과 같게 둔 창(C5)과 끝을 `createdAt`과 같게 둔 창(C6)이 모두 그 알림을 골랐다 — **양 끝을 포함했다**. 시작 = 끝(C7)은 `400 "startTime must be before endTime"`으로 거절됐다. |
| R3 | (고를 것이 없을 때) C3·C4는 200 `{"total":0}`이고 `Location`·작업이 없었다. |
| R4 | (`COMPLETED`의 뜻) 작업은 202 뒤 0.3~0.6초 안에 `COMPLETED`·`processed` = `total`이 됐다. 그 순간 알림 목록에서 해당 알림은 아직 `IN_PROGRESS`였고(C1 직후 N3, C2 직후 N7), Worker 도착은 `COMPLETED`보다 늦었다 — C1 6.1~8.2초 뒤(23:54:24.821Z~26.910Z), C2 4.8초 뒤, C5 0.5초 뒤, C6 58.5초 뒤. **작업 `COMPLETED`는 받는 쪽 도착을 뜻하지 않았다.** `processed`·`total`은 고른 알림 수와 같았다. |
| R5 | (도착 수) 각 요청이 고른 알림이 **각각 한 번씩** 도착했다 — C1 일곱 알림 1회씩(알림 `createdAt` 순서, 약 0.33초 간격), C2·C5·C6은 N7 1회씩. 고르지 않은 알림은 오지 않았다. C3·C4·C7 뒤에는 이 거래의 전달이 없었다. |
| R6 | (재전송 본문) 재전송된 본문은 원래 전달(2026-10-21)과 **바이트까지 같았다**(N7 다섯 전달의 sha256 같음 — 알림 id·`createdAt`·`data.lastUpdated` 포함). 재전송임을 알리는 헤더는 없었다(Fireblocks 헤더는 `Fireblocks-Webhook-Signature`뿐). 묶음 H의 `resend_by_resource` 관찰(FB-WH-10)과 같다. |
| R7 | (작업 id) 창이 서로 다른 네 요청(C1·C2·C5·C6)이 **같은 작업 id**를 받았다. C8에서 C1의 id를 다시 읽자 C1 값(7/7)이 아니라 마지막 요청 C6의 값(1/1)이 나왔다. 이 시험은 모든 요청이 같은 웹훅·같은 `resourceId`라 작업 id가 웹훅 단위로 같은지, 리소스 단위로 같은지는 가리지 못했다. |
| R8 | (보존) C1의 작업 id는 2,169초 뒤에도 200으로 읽혔다 — 다만 R7 때문에 그 값은 C1의 결과가 아니다. |

## BCM에 주는 뜻 (판단은 설계·사용자 몫)

- R1·R2: 입금 앱의 알림 재전송(창을 1시간 겹치게 잡고 알림 id로 중복을 거름)은 기준 시각과 경계에 기대지 않아 그대로 맞는다.
- R4: 설계가 이미 `COMPLETED`를 도착 보장으로 읽지 않는다 — 이 관찰과 맞다.
- R7: 입금 앱은 재전송 요청 직후 그 작업 id의 상태가 `COMPLETED`면 그 창을 끝낸다. 같은 웹훅에 다른 재전송이 끼면 남의 작업 상태를 읽을 수 있다 — 배포 전 점검표 4절(BCM 웹훅 수동 재전송 금지)과 설계 메모 후보(202의 `total`과 작업 상태의 `total`이 다르면 판정 불가)로 남겼다. 고칠지는 사용자 결정.
- 이 시험이 답하지 않은 것: 빈도·동시 작업 수 제한, 받는 쪽이 실패할 때의 `processed`·`COMPLETED`, 작업 id 공유 범위(웹훅/리소스), `resourceId` 없는 창만의 요청 — FQ-21에 남긴다.
