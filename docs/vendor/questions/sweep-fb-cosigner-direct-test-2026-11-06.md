# 기록 — 직접 시험: Fireblocks Co-Signer 콜백으로 입금 vault 3009 서명 거르기(S6) (2026-11-06)

> 입금 vault의 3009 서명을 콜백이 받는 주소로 승인·거절할 수 있는지 보려고 사용자 지시(2026-11-06, 공용 정책 `TYPED_MESSAGE` 규칙 "BCM sweep test - typed message"의 서명자를 Co-Signer API user로 바꿔 게시, 벤더 sandbox 실호출 허가, 정책·설정 변경 금지)로 impl 세션이 실행했다. 앞선 기록: [sweep-fb-rerun-direct-test-2026-11-06.md](sweep-fb-rerun-direct-test-2026-11-06.md)(R10 정책 읽기). 단계 목록은 [sweep-tests-plan-2026-11-06.md](sweep-tests-plan-2026-11-06.md).
> 실행: 2026-11-06 03:43:06Z 정책 읽기, 04:01:29Z~04:02:04Z 서명 두 건, 04:04:03Z~04:05:05Z 조회, 04:10:29Z 잔고 읽기. 환경: Ethereum Sepolia(chainId 11155111), Fireblocks 테스트넷 workspace(API 환경 US). 온프렘·메인넷은 보지 않았다.
> 정책 규칙(읽기만): `TYPED_MESSAGE` "BCM sweep test - typed message" — 출발 vault 10212·10213, 시작자 우리 API user, 자산 ETH_TEST5, `platform` "*", ALLOW, `designatedSigners` `SINGLE` = Co-Signer API user(콜백이 등록된 API user). 규칙 목록 4번째.
> 콜백 서버: 시험용 PoC 콜백 서버(사내 Kubernetes)의 signer 콜백. 시험 동안만 검사를 넣은 이미지로 바꿨다 — `TYPED_MESSAGE`이고 EIP-712 `primaryType`이 `TransferWithAuthorization`이면 `message.to`, `Permit`이면 `message.spender`가 vault 106 주소일 때 APPROVE, 아니면 REJECT. 그 밖의 요청은 전처럼 자동 승인. 배포·되돌리기는 사용자가 했다.
> 주소(시험 이름): 입금 vault 10212 `0x7096…3154`·10213 `0xef25…946a`(ETH 0), 옴니버스 = vault 106 `0x66Bf…d0e6`, 다른 주소 = vault 92 `0x87C5…9d12`, 바깥 relayer = 로컬 시험 키 `0x648e…968a`(저장소 밖).
> 서명 메시지: 3009 기록과 같은 모양(USDC 도메인 "USDC"·"2", `validBefore` 서명 + 1시간, `nonce` 무작위).
> 관찰은 이 workspace·이 시점의 거래 두 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T03*-sweep-fbpol3`·`20261106T040*-sweep-s6-*`·`20261106T041*-sweep-s6-bal`, 콜백 서버 로그 발췌 `runs/s6-callback-log-excerpt.md`(사용자가 붙여 준 로그에서 필요한 줄·칸을 그대로 옮김, 원문은 대화에만), 시험 코드 `sweep/s6.py`·`sweep/s6seen.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소·서명된 enrichment JWT는 기록하지 않았다.
> 근거: 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 정책 읽기 — `GET /v1/policy/active_policy?policyType=TYPED_MESSAGE` | 4번째 규칙 서명자 = Co-Signer API user |
| T2 | (a) vault 10212 `TYPED_MESSAGE` 3009(`to` = vault 106, 10000 = 0.01 USDC) → 서명이 나오면 바깥 relayer가 USDC `transferWithAuthorization` 제출 | 서명 `COMPLETED`, 거래 `0x040e…3bac`, 블록 12074073(04:01:48Z), status 0x1 |
| T3 | (b) vault 10213 `TYPED_MESSAGE` 3009(`to` = vault 92 주소, 10000) — 서명이 나와도 제출하지 않음 | `CANCELLED` / `REJECTED_BY_USER` |
| T4 | 조회 — 서명 거래 단건 둘, txHash로 거래 목록, 10213 출발 목록, 웹훅 알림 조회(`GET /v1/webhooks/{id}/notifications?resourceId=`, 알림마다 `includeData=true`) | R1~R5 |
| T5 | 콜백 서버 로그(사용자가 붙여 줌, 04:01:00Z 뒤) | R6~R8 |
| T6 | 체인 USDC 잔고 읽기(10212·10213, 04:10:29Z) | R4 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (a 승인) txId `664a2045…` 요청 04:01:30.1Z, `createdAt` 04:01:31.5Z. 웹훅 `transaction.created`(SUBMITTED) → `status.updated` PENDING_ENRICHMENT 04:01:31.9Z · QUEUED 04:01:32.7Z · PENDING_SIGNATURE 04:01:34.1Z · `COMPLETED` 04:01:40.6Z. `signedBy` = [Co-Signer API user], `subStatus` "". `signedMessages[0].signature`를 로컬에서 복원한 주소 = 10212 주소. |
| R2 | (a 집금) 바깥 relayer 제출 영수증: logIndex 205 `AuthorizationUsed`(authorizer 10212), 206 `Transfer` 10212 → 106 10000. 체인 잔고 10212 24000 → 14000, 106 415500 → 425500. Fireblocks: txHash로 찾은 거래는 vault 106에 들어온 `TRANSFER` `bea7252c…` 1건 — `source.type` `UNKNOWN`, `sourceAddress` = 10212 주소, `blockchainIndex` "206", 금액 0.01. 웹훅 `created`(CONFIRMING / PENDING_BLOCKCHAIN_CONFIRMATIONS) 04:02:14.5Z(블록 뒤 약 26초) → `status.updated` `COMPLETED`/CONFIRMED 04:02:34.9Z. |
| R3 | (b 거절) txId `c2052e23…` 요청 04:01:58.8Z, `createdAt` 04:01:59.9Z. 웹훅 `transaction.created`(SUBMITTED) → PENDING_ENRICHMENT 04:02:00.3Z · QUEUED 04:02:01.0Z · PENDING_SIGNATURE 04:02:01.5Z · `CANCELLED` / subStatus `REJECTED_BY_USER` 04:02:02.9Z. 거래 단건: `signedBy` [], `rejectedBy` = Co-Signer API user, `signedMessages` [], `txHash` "". 10213 출발 목록에 `CANCELLED` / `REJECTED_BY_USER`로 남았다. |
| R4 | (b 자금) 제출할 서명이 없어 체인 거래를 내지 않았다. 04:10:29Z 체인 잔고 10213 USDC 32000(직전 재시험 기록 R6의 0.032와 같음), 10212 14000. |
| R5 | (웹훅 대상) 같은 알림이 workspace 웹훅 넷 모두에 있었다. 우리 Worker 웹훅의 전달 상태는 모두 COMPLETED. |
| R6 | (콜백 판단) 로그: (a) `Incoming request` 04:01:34.958Z → `Sweep check … kind=3009 to=0x66Bf…d0e6 -> APPROVE` 04:01:34.962Z → `Response: APPROVE` 04:01:35.056Z. (b) `Incoming request` 04:02:01.871Z → `Sweep check … kind=3009 to=0x87C5…9d12 -> REJECT` 04:02:01.872Z → `Response: REJECT` 04:02:01.896Z. 콜백 요청은 PENDING_SIGNATURE 알림 뒤 1초 안에 왔고, REJECT 응답 뒤 약 1초에 `CANCELLED`가 됐다. `requestId` = txId. |
| R7 | (콜백 본문 — 거래 칸) `operation` "TYPED_MESSAGE", `sourceType` "VAULT", `sourceId` "10212"(a)·"10213"(b), `destType`·`destId` null, `destAddress` "", `destAddressType` "WHITELISTED", `asset` "ETH_TEST5", `amount`·`requestedAmount` "0.0", `signerId` = Co-Signer API user, `externalTxId`·`note`는 요청 값 그대로. `extraParameters.rawMessageData.messages[0]`(`type` "EIP712")의 `content`는 서명 요청한 EIP-712 전체(domain·message·`primaryType` "TransferWithAuthorization") 그대로였고, 콜백은 이 `message.to`로 판단했다. |
| R8 | (콜백 본문 — Fireblocks 해석) `extraParameters.securityEnrichment.typedMessageEnrichment`: `messageKind`·`messageClass` "None", `enrichmentInfo.verifyingContractName` "USDC", `raw` = 같은 EIP-712. `extraParameters.securityEnrichment.transactionSecurity` `status` "SKIPPED", `reasonCode` "TESTNET". `destinations[0].enrichmentJson`: `templateMessageName` "UNIFIED_ALLOWANCE", `dynamicTemplateExtraParameters.trustedEnrichment` — `messageType` "TransferWithAuthorization (EIP-3009)", `spender` = 받는 주소(a 106, b vault 92), `spenderLabel` "Transfer to", `amount` "0.01", `tokens[0]` `assetId` "USDC_ETH_TEST5_0GER", `permitExpiryDate` = `validBefore` 시각, `signedEnrichment`(RS256 JWT), `policyEnrichment` `{"policy": {}}`. `destinations[0]` `amountNative` "0.0", `amountUSD` 0. `destinations[0].actionInfo`: `byRule` true, `ruleType` "TENANT", `capturedRuleNumV2` "3", `rulesSnapshotId`, `capturedRuleV2` = 위 규칙 전체(이름·id·`designatedSigners`)를 담은 JSON 문자열. |

## 정리

| 질문 | 관찰(Fireblocks) |
|---|---|
| 콜백이 입금 vault 3009 서명을 거를 수 있나 | 된다 — 받는 주소가 옴니버스면 APPROVE → 서명 `COMPLETED`·집금 됨, 아니면 REJECT → `CANCELLED` / `REJECTED_BY_USER`·서명 없음(R1·R3·R6) |
| 콜백이 판단에 쓸 칸 | 서명할 EIP-712 원문(`extraParameters.rawMessageData`, R7)과 Fireblocks가 푼 3009 내용(`destinations[0].enrichmentJson.dynamicTemplateExtraParameters.trustedEnrichment` — 받는 주소·금액·토큰, R8) 둘 다 온다 |
| 거절이 어떻게 보이나 | 상태 `CANCELLED`, subStatus `REJECTED_BY_USER`, `rejectedBy` = Co-Signer API user, 웹훅도 같은 상태(R3) |
| 어느 정책 규칙이 걸렸나 | 콜백 본문 `destinations[0].actionInfo.capturedRuleV2`(JSON 문자열)에 규칙 전체가 온다. 거래 응답에는 `ruleId` 칸이 없었다(재시험 기록 R1) |
| 집금 뒤 Fireblocks 기록 | 재시험 기록 R2와 같다 — 입금 vault 출금 거래 없이 106 들어온 `TRANSFER`(`UNKNOWN`, `sourceAddress` = 입금 vault 주소)만(R2) |

## 정리하지 않은 것
- 각 경우 1회 관찰이다. 콜백이 응답하지 않거나 늦을 때, `RETRY`·`IGNORE` 응답은 보지 않았다.
- `Permit` 서명은 이번에 내지 않았다 — 콜백 검사엔 넣었지만 관찰은 3009만이다.
- `trustedEnrichment`·`signedEnrichment`를 콜백이 검증하는 방법(JWT 서명 키·발급자)은 보지 않았다. 이번 콜백은 EIP-712 원문의 `message.to`만 봤다.
- 콜백 본문 원문은 저장소에 두지 않았다. 발췌는 사용자가 붙여 준 로그에서 옮긴 것이다.
- 시험 뒤 남은 것: 10212 USDC 0.014·10213 0.032(ETH 0, R4 체인 읽기), 바깥 relayer ETH 조금 줄어듦.
