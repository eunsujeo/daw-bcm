# DAW-CORE와의 약속

DAW-CORE가 보는 계약 가운데 CORE와 맞춘 것만 모은다. 규칙 설명은 각 정본(명세·ADR)에 있고 여기는 "무엇을 약속했나 · 출처 · 정본 위치"만 적는다. CORE가 보는 칸·상태·경로를 바꾸자는 제안은 먼저 이 목록과 대조한다.

구분: **약속**(CORE와 맞춤) · **결정**(사용자 결정 — CORE와 맞춘 약속은 아님) · **알릴 것**(BCM이 정해 CORE에 알려야 함)

## 이벤트

| 항목 | 내용 | 구분 | 출처 | 정본 |
|---|---|---|---|---|
| 거래 상태 여섯 | 전파됨 `BROADCAST` · 컨펌됨 `CONFIRMED` · 확정됨 `FINALIZED` · 대체됨 `REPLACED`(새 txHash로 발행) · 폐기됨 `DROPPED`(체인에 기록 없이 빠짐만) · 실패함 `FAILED`(송금만 — 그 밖의 근거 있는 실패: 정책 거절·차단, 벤더가 전파 전 실패, 잔액 부족, 블록에 들어갔다가 revert, 사유 미분류) | 약속(실패함 `FAILED`와 폐기됨의 좁힌 뜻은 결정 — CORE 협의 전) | 사용자 2026-10-20, 실패함 2026-11-02 | [asyncapi](../api/asyncapi.yaml), [transfer.md 3.1절](sequences/transfer.md) |
| 레그 풀·구분 | `pool` 고객/은행(`CUSTOMER`·`BANK`), 구분 `addressRole`(받는주소·정산주소·보내는주소 … → `DEPOSIT`·`OMNIBUS`·`TREASURY`·`WITHDRAWAL`) | 약속 | 원래 설계(DAWBC), 사용자 2026-10-20 | [asyncapi](../api/asyncapi.yaml), [ADR-0054 결정 4·사용자 결정 기록 15(되살림)](../adr/0054-event-transfer-contract.md) |
| 입금 두 단계 | 블록 포함 "입금중"(컨펌됨) → 확정 "입금완료"(확정됨) | 약속 | 원래 설계(DAWBC) | [ADR-0036](../adr/0036-event-stages-and-ack.md) |
| 거래 묶음 id | 송금 요청의 `tid`를 모든 이벤트에 그대로 | 약속 | 원래 설계(DAWBC) — CORE와 합의(사용자 확인 2026-10-26) | [ADR-0054 결정 3](../adr/0054-event-transfer-contract.md) |
| 금액 형식 | 실제 값의 소수 문자열(`"10.5"`) | 약속 | CORE 요청 2026-10-16 | [ADR-0057](../adr/0057-decimal-amount-at-boundary.md) |
| 확정 뒤 되돌림 | 이벤트 없음(확정 기준을 메인넷 최종 확정까지 늘리고, 만에 하나면 BCM 보류·경보) | 약속 | 사용자 2026-10-20 | [ADR-0064 3절](../adr/0064-core-agreed-tx-states.md) |
| 처리 확인(ack) | REST `POST /events/acks`(`eventIds` 1~500, 멱등, 없는 id는 `unknownEventIds`). 확인 기한(협의)이 지나도록 확인이 없으면 BCM이 같은 `eventId`·같은 내용으로 다시 보내고 경보 | 알릴 것 | 사용자 2026-10-14·10-19·10-30 | [ADR-0054 결정 5](../adr/0054-event-transfer-contract.md), [ADR-0033](../adr/0033-m2-deposit-events.md) |
| 사람이 닫기 없앰 | `POST /admin/transactions/{txId}/close`·송금 이벤트 `closedBy` 칸·`failureReason` `OPERATOR_CLOSED`·오류 `UNPROCESSABLE_ENTITY`(`TRANSFER_NOT_HELD`)·`CONFLICT` `TRANSFER_CHANGED` 없앰. 송금은 벤더 종결 상태로만 끝나고, 보류된 송금도 BCM이 계속 다시 확인함 — 배포 전이라 호환 없이 | 알릴 것 | 사용자 2026-10-30 | [transfer.md 3절](sequences/transfer.md), [openapi](../api/openapi.yaml), [asyncapi](../api/asyncapi.yaml) |
| 토픽 하나 | `bcm.bctx-events.v1`, 키 `bctxId`, 파티션 1 — 체인 이동(BCTX) 이벤트의 토픽. | 결정 | 사용자 2026-10-14 | [ADR-0054 결정 2](../adr/0054-event-transfer-contract.md) |

## API

| 항목 | 내용 | 구분 | 출처 | 정본 |
|---|---|---|---|---|
| 첫 배포에서 뺀 API·값 | 콜드 전부(콜드 송금 `POST /transactions/cold-transfers`, 콜드 주소 등록·조회 API 셋, 콜드 계정 용도, 출금의 `COLD_DESTINATION`, `destinationType` `COLD`, `closedBy` `BCM`·`DESTINATION_DEACTIVATED`), 운영자 가속, 정지 중 미제출 닫기, 감시 끝, 받는 쪽 후보 운영(넷), 관리 밖 자산 관찰 조회, 일일 마감(다섯). 계정 용도 목록은 은행 계정 용도만. `REPLACED`·`replacedTxHashes`·시도의 `SPEED_UP` 칸은 그대로 둠 | 결정 | 사용자 2026-10-27 | [openapi](../api/openapi.yaml), [asyncapi](../api/asyncapi.yaml) |
| 주소 발급 동기 | `POST /accounts/{accountId}/addresses`(은행 계정 `/admin/…`)는 동기 — 200에 항목 `{network, symbol, address, addressStatus}`(늘 주소 있음), 준비 안 됐으면 503 `ADDRESS_STOCK_UNAVAILABLE`(`Retry-After` 뒤 같은 요청), 주소 발급 이벤트(`bcm.address-events.v1`)와 `issuanceStatus`·`failureReason`은 없앰(2026-10-27의 비동기 안을 바꿈) | 알릴 것 | 사용자 2026-10-28 | [openapi](../api/openapi.yaml) |
| 전신 API 모양 | 경로 `/blockchain/manage-api`·`/transactions`·`/admin`, 본문 `externalTxId`(영문·숫자와 `-_.:` 1~128자), `from`·`to`·`amount`, 응답 첫 칸 `txId`(BCM 송금 id)·`externalTxId`·`createdAt`·`amount`·`from`·`to`(주소 문자열) + BCM 칸 `toAccountId`·`destinationType`(사용자 2026-10-21), 늘 202, `limit`·`order`, 오류 코드 | 약속(단, 언제든 바꿔도 됨 — 사용자 2026-10-21) | 사용자 2026-10-20 | [ADR-0063 5.1 결정 기록·7 구현 기록](../adr/0063-predecessor-api-alignment.md), [openapi](../api/openapi.yaml) |
| 조회 상태 | 송금 이벤트 여섯 + `REQUESTED`(접수됨), 보류는 `holdReason`·`heldAt` | 알릴 것 | 사용자 2026-10-20 | [ADR-0064 4.2](../adr/0064-core-agreed-tx-states.md), [openapi](../api/openapi.yaml) |
| 보류 사유 값 | 보류 목록 `GET /admin/holds`의 `reason`(응답·거르기 값)에서 벤더 이름을 뺀다 — `DFNS_HISTORY_DIFF` → `HISTORY_HELD`, `DFNS_SIGNATURE_GATE` 없앰(배포 전이라 호환 없이, 구현은 입금 완료 준비 D9) | 알릴 것 | 사용자 2026-10-22 | [ADR-0069 3절](../adr/0069-deposit-vendor-neutral.md), [ADR-0062](../adr/0062-stuck-and-held-list-api.md) |
| 입금 동결 보류 | 벤더가 들어온 거래를 동결하면 보류 목록 `GET /admin/holds`에 `reason` `SCREENING_HELD`(입력 단계 보류라 `network`·`txHash`는 null). 그 입력으로는 입금을 만들거나 바꾸지 않고(입금중이었으면 그대로) 원장·이벤트 없음, 뒤 알림 처리는 막지 않음 — 이벤트 계약 그대로. 지금은 Fireblocks만, 스크리닝을 쓸지는 미정 | 알릴 것 | 사용자 2026-10-26 | [m2-events 4.9](m2-events.md), [openapi](../api/openapi.yaml) |
| 송금 시도 엔티티 종류 | 운영 송금 응답 `attempts[].entityKind` 값을 벤더 이름에서 모양 이름으로 — `FB_TRANSACTION` → `TRANSACTION`, `DFNS_TRANSFER` → `TRANSFER`, `DFNS_TRANSACTION` → `TRANSFER_REPLACEMENT`(배포 전이라 호환 없이, 구현은 송금 완료 준비 T8) | 알릴 것 | 사용자 2026-10-23 | [ADR-0070 1절·7절 Q1](../adr/0070-transfer-vendor-neutral.md), [openapi](../api/openapi.yaml) |
| 송금 응답 줄이기 | 송금 요청 `POST /transactions` 202는 전신처럼 `data.txId` 하나(같은 `externalTxId` 재요청도 202·같은 `txId`, 나머지 칸은 조회·이벤트로), 송금 조회 `GET /transactions/{txId}`·`GET /transactions/external/{externalTxId}`에는 시도 `attempts`가 없음 — 시도는 운영 조회 `GET /admin/transactions/{txId}`와 운영 동작 응답에만(배포 전이라 호환 없이) | 알릴 것 | 사용자 2026-10-26 | [openapi](../api/openapi.yaml) |
| 멱등 키 문자 | 영문·숫자와 `- _ . :`만, 1~128자, `.`·`..`만인 키는 거절(키 조회 경로에서 찾을 수 있게) | 알릴 것 | 사용자 2026-10-21 | [ADR-0063 5.1 결정 기록·7 구현 기록](../adr/0063-predecessor-api-alignment.md), [openapi](../api/openapi.yaml) |
| 송금 형식 규칙 명세 | 명세를 코드 동작에 맞춘다(코드 동작은 그대로): 요청 `tid`는 ASCII 공백(스페이스·탭·줄바꿈 등) 없는 1~64자(유니코드 공백은 받음), 키 조회 경로 `externalTxId`는 요청 본문과 같은 규칙(틀리면 400 `VALIDATION_FAILED`), 내부 이동의 `from`·`to`(계정 id)는 길이(UTF-16 1~36단위)만 형식으로 보고 형식이 틀린 계정 id는 없는 계정으로 400 `SOURCE_NOT_ALLOWED`·`DESTINATION_NOT_ALLOWED`, `GET /transactions/{txId}`의 형식이 틀린 id는 404 `NOT_FOUND`(그 경로의 400은 `X-Request-Id` 형식 오류), 출금 요청의 400 `ASSET_NOT_SUPPORTED`는 `details` 없음(주소 발급·내부 이동은 `[{index}]`) | 알릴 것 | 사용자 2026-10-23·10-26 | [ADR-0070 10절](../adr/0070-transfer-vendor-neutral.md), [openapi](../api/openapi.yaml) |
| tid로 송금 조회 | `GET /transactions?tid=` — 그 `tid`의 출금·내부 이동 모두(한 줄은 송금 조회와 같은 칸), `txId` 오름차순, 커서 페이지(`limit` 1~500, 기본 200), 없는 `tid`는 빈 목록 200, `tid` 빠짐·형식 400 `VALIDATION_FAILED`. 정산은 같은 `tid`로 묶고 실패한 이동은 새 `externalTxId`로 다시 요청 | 알릴 것 | 사용자 2026-11-02 | [openapi](../api/openapi.yaml), [transfer.md 2절](sequences/transfer.md) |
| 내부 이동 묶음 요청 | `POST /transactions/internal-transfers` 본문은 `tid`·`network`·`from`·`to` 하나와 이동 목록 `transactions`(1~10개, 이동마다 `externalTxId`·`symbol`·`amount`). 묶음은 같은 네트워크·같은 계정 쌍, 다르면 요청을 나누고 같은 `tid`. 멱등·결과·이벤트·조회는 이동마다(`externalTxId`·`txId`, 조회 API 그대로). 접수는 전부 또는 전무: 키가 모두 처음이면 접수, 모두 있고 같은 내용이면 202 같은 `txId`들, 섞임·다른 내용은 전체 409 `[{index, txId}]`, 한 요청 안 같은 키·같은 자산은 400. 정지 중 새 묶음 503(모두 있고 같으면 202). 202는 요청 순서 `[{externalTxId, txId}]`. 오류 위치는 `transactions[n].x`·`index`. 지금은 이동마다 따로 체인 거래, 일부만 실패할 수 있음 | 알릴 것 | 사용자 2026-11-03 | [openapi](../api/openapi.yaml), [transfer.md 2절](sequences/transfer.md) |
| 결과 모름의 보류 시점 | 벤더에 보낸 결과를 모르는데 벤더 조회가 잠시 안 되면(서버 오류·호출 한도·응답 없음) 보낸 때부터 최대 5분(배포 설정 `BCM_TRANSFER_RECOVERRETRYWINDOW`) 다시 확인한 뒤 보류(`holdReason` `UNKNOWN_OUTCOME`) — 그동안 조회는 보류 아님·`status` 그대로(첫 제출이면 `REQUESTED`, 가속이면 마지막으로 보낸 단계), 이벤트 없음. 칸·상태·이벤트는 그대로 | 알릴 것 | 사용자 2026-10-23·24 | [ADR-0070 11절](../adr/0070-transfer-vendor-neutral.md), [openapi](../api/openapi.yaml) |
| 금액 자릿수 | 자산 자릿수 초과 400, 정수부·소수부 각 18자리 | 알릴 것 | 사용자 2026-10-20 | [ADR-0063 5.1](../adr/0063-predecessor-api-alignment.md), [ADR-0057](../adr/0057-decimal-amount-at-boundary.md) |
| 계정 종류 | 고객 계정은 계정 만들기, 은행 쪽 계정(CORE와 이야기한 COMPANY — 은행 자산 개념, 기관 고객 아님)은 운영 API. 공개 계정 경로(`/accounts…`)는 고객 계정만 다루고, 은행 계정 주소는 운영 API로 발급·조회 | 결정 | 사용자 2026-10-19, 바로잡음 2026-10-26 | [ADR-0059](../adr/0059-account-purpose-ops.md), [ADR-0071](../adr/0071-account-types-customer-bank.md) |
| 계정 종류 이름·공개 응답 | 공개 계정 만들기는 고객 계정만 — 요청은 `ref`만(`accountType` 칸 없음, 보내면 400), 응답(`POST /accounts`·`GET /accounts/{accountId}`)은 `accountId`·`ref`(`accountType`·`purpose` 없음 — 운영 응답에는 있음), 공개 계정 경로에 은행 계정 id는 404 `ACCOUNT_NOT_FOUND`(기관 고객 `COMPANY` 없음), 은행 계정은 운영 API의 `BANK`(옛 `SYSTEM`), 용도 이름 `BANK_TREASURY`·`BANK_WITHDRAWAL`·`BANK_COLD`(옛 `COMPANY_*` — 레그 `pool`·`addressRole` 값은 그대로)(배포 전이라 호환 없이) | 알릴 것 | 사용자 2026-10-26 | [ADR-0071](../adr/0071-account-types-customer-bank.md), [openapi](../api/openapi.yaml) |
| 받는 곳으로 종류 결정 | BCM 주소면 내부 이동, 그 밖 외부(콜드는 이번 작업 범위 밖) | 결정 | 사용자 2026-10-20, 바로잡음 2026-10-27(CORE와 약속한 것 아님) | [ADR-0061](../adr/0061-bcm-destination-as-internal.md) |
| 업무 정책은 BCM 밖 | 누가 어디로 보낼 수 있나 같은 업무 판단은 BCM이 하지 않는다(CORE가 할지 다른 곳이 할지는 BCM이 신경 쓰지 않음) | 결정 | 사용자 2026-10-20 | [ADR-0061](../adr/0061-bcm-destination-as-internal.md) |
| 접근 | 인증 없음, IP 허용 목록으로 CORE만, 사람 신원은 본문 `operator` | 약속 | 사용자 2026-10-14 | [ADR-0052](../adr/0052-ip-access-no-auth.md) |
| 원장 대사 | 풀 잔고 조회(`GET /ledger/pool-balances`, 풀·네트워크·자산별, 기준 번호 `lastLedgerNo`)와 내역 조회(`after` 이어 읽기, 줄마다 `eventId`)로 CORE가 비교 — CORE 풀 잔고 == BCM 풀 잔고 − 미처리 확정, 정한 시간이 지난 미처리 확정은 불일치(시간은 협의). 주소별 잔고 API는 온체인 대사 설계 때 정함, 일일 마감은 나중으로 미룸 | 결정 | 사용자 2026-10-21·10-27·10-28 확인 | [ADR-0053](../adr/0053-bcm-address-ledger.md), [ADR-0057](../adr/0057-decimal-amount-at-boundary.md) |

확인: 사용자 2026-10-21 — 위 구분은 사용자 확인을 거쳤다. 새 약속이 생기면 이 표에 먼저 더한다.
