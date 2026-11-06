# 기록 — 직접 시험: Dfns 승인 정책으로 입금 지갑 집금 서명 거르기 (2026-11-06)

> Fireblocks Co-Signer 콜백([sweep-fb-cosigner-direct-test-2026-11-06.md](sweep-fb-cosigner-direct-test-2026-11-06.md))과 같은 일(입금 지갑 서명 내용을 보고 승인·거절)을 Dfns에서 어디까지 할 수 있는지 보려고 사용자 지시(2026-11-06, Dfns sandbox 실호출 허가, 만든 정책은 시험 뒤 지움)로 impl 세션이 실행했다. 앞선 정책 시험: [sweep-policy-gasstation-direct-test-2026-11-06.md](sweep-policy-gasstation-direct-test-2026-11-06.md)(R1~R3). 문의: [m5-policy.md](m5-policy.md) DQ-45.
> 실행: 2026-11-06 04:41:13Z~04:42:03Z(서비스 계정 승인자 정책 시도, 태그·정책 생성, 서명 요청 여섯 건, 시작자 결정 시도), 사용자의 대시보드 결정 04:47:56Z~04:49:40Z, 04:49:58Z~04:50:33Z(읽기·제출 한 건·정리), 04:50:42Z 웹훅 이벤트 조회. 환경: Ethereum Sepolia, Dfns SaaS sandbox. 온프렘 release는 보지 않았다.
> 주소(시험 이름): 입금 지갑 dep1 `0x20fa…4d46`(3009 기록과 같음), Dfns 옴니버스(받는 지갑) `0x3156…0bc7`, 다른 주소 `0x87C5…9d12`(Fireblocks vault 92 주소), 바깥 relayer = 로컬 시험 키 `0x648e…968a`(저장소 밖).
> 승인자: 사람 사용자 하나(10-12 승인 시험에서 결정한 같은 조직 사용자). 결정은 사용자가 Dfns 대시보드에서 했다. 이 세션의 자격 증명은 서비스 계정(시작자)뿐이다.
> 관찰은 이 sandbox·이 시점의 몇 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 추가 실행(서비스 계정 승인자, Dfns가 조직 기능을 켠 뒤 — m5-policy.md DQ-45): 2026-11-06 08:59:12Z~09:03:22Z(T10~T15), 웹훅 조회 09:04Z 무렵. 원 기록 `runs/20261106T0859*-sweep-d13-*`·`20261106T090*-sweep-d13-*`·`state.json`의 `SWEEP_D13`, 시험 코드 `sweep/d13.py`.
> 원 기록: `~/Workspace/aa-test/runs/20261106T044*-sweep-d6-*`·`20261106T045*-sweep-d6-*`·`state.json`의 `SWEEP_D6`, 시험 코드 `sweep/d6.py`. 저장소 밖이라 커밋하지 않는다.
> 근거: DFNS-POL-03(R4, 보조 R1·R6)·DFNS-POL-04(R2, 보조 R6)·DFNS-POL-05(R12, 보조 R9)·DFNS-POL-06(R11, 보조 R10·R3)으로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). R3은 DFNS-POL-06의 보조. 나머지 행(R7 기능 꺼져 있던 때의 서비스 계정 승인자, R13·R14 등)은 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (D4) 정책 `Wallets:Sign` `AlwaysTrigger` `RequestApproval`(승인자 = 이 서비스 계정, `serviceAccountsCanApprove` true, 태그 범위) 생성 | HTTP 400 |
| T2 | dep1에 태그 `sweep-deposit-test` → 정책 `Wallets:Sign` `AlwaysTrigger` `RequestApproval`(승인 그룹 quorum 1, 승인자 = 사람 사용자 하나, `initiatorCanApprove` false, `serviceAccountsCanApprove` false, `autoRejectTimeout` 120), `filters` `{"walletTags": {"hasAny": ["sweep-deposit-test"]}}` | HTTP 200, `Active` |
| T3 | dep1 키로 `Eip712` 서명 요청 여섯 건(`POST /keys/{keyId}/signatures`) — u3009-omni(USDC 3009 `to` = 옴니버스, 5000), u3009-other(`to` = 다른 주소, 1000), upermit-omni(USDC `Permit` spender = 옴니버스, 1000), upermit-other, kpermit-omni(KRWK `Permit`, value 1), kpermit-other | 모두 HTTP 200 `Pending` |
| T4 | 서명 요청·승인 객체 읽기(`GET /keys/{keyId}/signatures/{id}`, `GET /v2/policy-approvals/{id}`) | R1·R2 |
| T5 | 서비스 계정(시작자)이 kpermit-other에 `Approved` 결정(`POST /v2/policy-approvals/{id}/decisions`) | HTTP 403 |
| T6 | 사용자가 대시보드에서 -omni 셋 승인, -other 셋 거절 → 다시 읽기 | R4 |
| T7 | u3009-omni 서명만 바깥 relayer가 USDC `transferWithAuthorization`으로 제출 | `0xdf5f…3765`, 블록 12074314(04:50:24Z), status 0x1 |
| T8 | 정책 지움(`DELETE /v2/policies/{id}`), dep1 태그 지움 | 정책 `Archived`, 태그 `[]` |
| T9 | 웹훅 이벤트 조회(`GET /webhooks/{webhookId}/events`) | R6 |
| T10 | (추가) dep1 태그 → 정책 A: `RequestApproval`(승인자 = 이 서비스 계정, `serviceAccountsCanApprove` true, `initiatorCanApprove` false, `autoRejectTimeout` 2), 같은 태그 범위 | HTTP 200, `Active` |
| T11 | (추가) 정책 A에서 USDC 3009(`to` = 다른 주소) 서명 요청 → 이 서비스 계정(시작자)이 `Denied` 결정 | R10 |
| T12 | (추가) 정책 A에서 한 건 더 → 이 서비스 계정이 `Approved` 결정 → 만료까지 지켜봄 | R11 |
| T13 | (추가) 정책 A 지움 → 정책 B: A와 같고 `initiatorCanApprove` true, `autoRejectTimeout` 120 → 서명 요청 여섯 건(T3과 같은 여섯 경우, USDC 3009 금액 1000) | 모두 `Pending` |
| T14 | (추가) 승인 대기 목록(`GET /v2/policy-approvals?status=Pending`)을 읽어, 승인 객체의 `activity.signatureRequest.requestBody`에서 3009는 `message.to`, permit은 `message.spender`가 옴니버스면 `Approved`, 아니면 `Denied`를 이 서비스 계정이 API로 결정 | R12 |
| T15 | (추가) u3009-omni만 바깥 relayer 제출(블록 12075556) → 정책 A·B 지움(`Archived`), dep1 태그 지움(`[]`) → 웹훅 이벤트 조회 | R13·R14 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (승인 대기) 여섯 건 모두 서명 요청 `Pending`, `approvalId` 있음, `signature` 없음. 승인 객체 `status` `Pending`, `decisions` [], `expirationDate` = 생성 + 2시간(예: u3009-omni 04:41:28.6Z → 06:41:28.6Z), `policyEvaluations` [{`triggered` true, `reason` "Rule always triggered.", `context` {}}]. |
| R2 | (승인 객체의 서명 내용) `activity.signatureRequest`의 `details`와 `requestBody`에 요청한 EIP-712 `types`·`domain`·`message`가 그대로 있었다(받는 주소·spender·value가 `message` 안에). 받는 주소·금액·토큰을 따로 풀어 둔 칸은 승인 객체·서명 요청·웹훅 어디에도 없었다. |
| R3 | (시작자 결정) 서비스 계정(시작자)의 `Approved` 결정은 HTTP 403 "User us-… is not allowed to approve the activity they initiated". 이 시도로 생긴 웹훅은 없었다. |
| R4 | (사람 결정 뒤) 승인 셋: 승인 객체 `Approved`(`decisions` = 사람 사용자 `Approved` 하나, `dateResolved` 있음), 서명 요청 `Signed`(`signature`·`dateSigned` 있음). 거절 셋: 승인 객체 `Denied`, 서명 요청 `Rejected`, `reason` "blocked by policy", `signature` 없음. 웹훅 `policy.approval.resolved`에서 `wallet.signature.signed`·`rejected`까지 0.04~0.23초. |
| R5 | (집금 한 건) u3009-omni 서명을 로컬에서 복원한 주소 = dep1 주소. 바깥 relayer 제출 영수증: logIndex 5 `AuthorizationUsed`(authorizer dep1), 6 `Transfer` dep1 → 옴니버스 5000. 체인 잔고 dep1 6000 → 1000, 옴니버스 514500 → 519500. 나머지 승인된 두 서명(USDC·KRWK `Permit` spender = 옴니버스)은 제출하지 않았다. |
| R6 | (웹훅) 여섯 건 모두 같은 차례: `wallet.signature.requested` → `policy.triggered` → `policy.approval.pending`(본문에 승인 객체와 서명 요청 `details` 원문) → 결정 뒤 `policy.approval.resolved`(본문 `status` Approved/Denied·`activityId`·`activityKind`뿐) → `wallet.signature.signed`(승인) 또는 `wallet.signature.rejected`(거절, `reason` "blocked by policy"). 태그를 달 때 `wallet.tags.modified`. |
| R7 | (서비스 계정 승인자) T1은 HTTP 400 "Cannot create policy with service account approvers: feature not enabled." — 11-06 앞선 시험(정책 기록 R3)과 같다. 켜기 요청은 DQ-45 후속. |
| R8 | (승인 대기 만료, 문서) Create Policy API 문서: `autoRejectTimeout`은 정수 또는 null, 최소 1, 예시 주석 "// minutes", 기본값은 적혀 있지 않다. `initiatorCanApprove` "Whether the initiator of the activity can participate in the approval." — 기본은 시작자가 승인하지 못한다(https://docs.dfns.co/api-reference/policies/create-policy, 2026-11-06 접속). R1의 만료 2시간이 설정 120과 맞다. 만료까지 기다리지는 않았다. |
| R9 | (추가 — 서비스 계정 승인자 정책) 기능이 켜진 뒤 정책 A·B 모두 HTTP 200으로 만들어졌다(R7과 같은 요청 모양에서 거절 없음). 이 서비스 계정은 `ManagedFullAdminAccess` 권한으로 `Policies:Evaluations:Vote` 작업을 갖고 있었다. |
| R10 | (추가 — 시작자의 거절) `initiatorCanApprove` false 정책에서 시작자인 이 서비스 계정의 `Denied` 결정은 HTTP 200으로 받아들여졌다. 승인 객체 `Denied`(`decisions` = 이 서비스 계정 `Denied` 하나), 서명 요청 `Rejected`·`reason` "blocked by policy". 웹훅 `wallet.signature.requested` → `policy.triggered` → `policy.approval.pending` → `policy.approval.resolved` → `wallet.signature.rejected`. |
| R11 | (추가 — 시작자의 승인·만료) 같은 정책에서 시작자의 `Approved` 결정은 HTTP 403 "User us-… is not allowed to approve the activity they initiated". 그 요청은 `expirationDate`(생성 + 2분, 09:01:41.0Z) 뒤 09:02:00.97Z에 승인 객체 `Expired`(`decisions` [])·서명 요청 `Rejected`·"blocked by policy"가 됐다. 웹훅은 R10과 같은 차례(`policy.approval.resolved` 09:02:00.970Z, `wallet.signature.rejected` 09:02:01.008Z). |
| R12 | (추가 — 원문 읽어 자동 결정) `initiatorCanApprove` true 정책에서 이 서비스 계정이 자기 요청 여섯 건을 결정했고 모두 HTTP 200. 3009·USDC permit·KRWK permit 모두 옴니버스 → `Approved` → 서명 요청 `Signed`, 다른 주소 → `Denied` → `Rejected`·"blocked by policy". 결정에 쓴 값은 승인 대기 목록 응답의 `requestBody.message` 원문뿐이었다. |
| R13 | (추가 — 집금 한 건) u3009-omni 서명 복원 주소 = dep1. 바깥 relayer 제출 `0x74a1…4b7f` 블록 12075556 status 0x1: logIndex 233 `AuthorizationUsed`(authorizer dep1), 234 `Transfer` dep1 → 옴니버스 1000. 잔고 dep1 1000 → 0, 옴니버스 524500 → 525500. |
| R14 | (추가 — 웹훅 조회 범위) 웹훅 이벤트 조회는 두 번 모두 첫 쪽 100건만 읽었다. 응답에 `nextPageToken`이 있었지만 다음 쪽은 조회하지 않았다. 그 범위에서 정책 B 여섯 건의 웹훅은 일부만 보였다(예: upermit-omni `wallet.signature.requested`·`policy.approval.pending`·`wallet.signature.signed`). 여섯 건 전체 차례는 확인하지 못했다. |

## 정리

| 질문 | 관찰(Dfns) |
|---|---|
| 입금 지갑 서명을 승인 대기로 세울 수 있나 | 된다 — 지갑 태그 범위 `RequestApproval` 정책에 3009·permit `Eip712` 서명이 모두 걸렸다(R1) |
| 승인자가 서명 내용을 볼 수 있나 | 승인 객체·`policy.approval.pending` 웹훅에 EIP-712 원문이 있다. Fireblocks `trustedEnrichment`처럼 풀어 둔 칸은 없어 승인자가 원문에서 `to`·`spender`·`value`를 읽어야 한다(R2·R6) |
| 승인·거절 결과 | 승인 → `Signed`, 거절 → `Rejected`/"blocked by policy"(R4) |
| 자동 승인자 | 서비스 계정 승인자는 조직 기능이 꺼져 있어 못 만든다(R7). 시작자(서비스 계정)는 승인하지 못한다(R3) — 지금은 사람만 결정할 수 있다 |
| 승인 대기 시간 | 정책 `autoRejectTimeout`(분)으로 만료가 잡힌다(R1·R8). 만료되면 승인 객체 `Expired`, 서명 요청 `Rejected`(R11) |
| (추가) 서비스 계정 자동 승인 | 켜진 뒤 된다 — 서비스 계정이 승인 대기 원문의 `to`·`spender`를 읽어 옴니버스만 승인, 나머지 거절(R9·R12) |
| (추가) 시작자 = 승인자 | 시작자 서비스 계정은 `initiatorCanApprove` false면 승인 못 함(403), 거절은 됨. true면 자기 요청을 승인할 수 있다(R10~R12). 서비스 계정 둘과 `initiatorCanApprove` false로 요청·승인을 나누는 구성은 검증 후보다 — 다른 계정의 승인과, 시작자의 거절이 허용되는 범위는 확인하지 않았다 |

## 정리하지 않은 것
- 각 경우 1회 관찰이다. 사람 승인자 한 명, quorum 1만 봤다.
- (추가 전) 만료로 자동 거절되는 것, 서비스 계정 승인자의 결정은 보지 못했다 — 추가 시험에서 봤다(R10~R12).
- (추가) 요청하는 서비스 계정과 승인하는 서비스 계정을 나눈 경우는 시험하지 않았다(서비스 계정을 새로 만들지 않음).
- 승인된 permit 두 건은 제출하지 않았다.
- 정책 지운 뒤 웹훅(`wallet.tags.modified` 등)은 조회 범위 밖이었다.
- (추가) 정책 B에서 승인됐지만 제출하지 않은 permit 서명 둘(USDC·KRWK, spender = 옴니버스, `deadline` 2026-11-06 11:02:21Z = 요청 메시지 생성 + 2시간).
- 시험 뒤 남은 것(추가 시험 전): dep1 USDC 1000(0.001), 승인됐지만 제출하지 않은 permit 서명 둘(spender = 옴니버스, `deadline` 2026-11-06 06:41:24Z = 요청 메시지 생성 + 2시간).
- 추가 시험 뒤: dep1 USDC 0, 정책 A·B `Archived`, dep1 태그 없음.
