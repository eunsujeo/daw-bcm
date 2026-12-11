# 기록 — 직접 시험: 집금 서명 정책(Dfns 지갑 태그)과 Fireblocks Gas Station 자동 충전 (2026-11-06)

> 집금 방법을 고를 때 필요한 정책·설정 동작을 보려고 사용자 지시(2026-11-06, 집금·대납 방법 직접 시험 S6·S7·S9, 두 벤더 sandbox 실호출 허가, 테스트넷만, Fireblocks 공용 workspace 설정은 바꾸지 않음)로 impl 세션이 실행했다. 조사 결과는 [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md) 1·3절, 3009 시험은 [sweep-3009-direct-test-2026-11-06.md](sweep-3009-direct-test-2026-11-06.md).
> 실행: 2026-11-06 00:43:55Z~00:54:30Z(첫 태그 요청부터 정책 읽기까지). vault 10214 ETH·충전 거래 목록은 00:53:59Z까지 지켜봤다. 환경: Ethereum Sepolia, Dfns SaaS sandbox, Fireblocks 테스트넷 workspace(API 환경 US). 온프렘 release·메인넷은 보지 않았다.
> 주소: Dfns 입금 지갑 dep1 `0x20fa…4d46`·dep2 `0x4186…5655`(3009 기록과 같음). Fireblocks 새 시험 vault 10214(이 시험에서 `autoFuel` true로 만듦), Gas Station 탱크 = MOB_TEST(23).
> 관찰은 이 workspace·sandbox·이 시점의 몇 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T004*-sweep-s7-*`·`*-sweep-s9-*`·`*-sweep-fbpol*`·`runs/sweep-kv7`(Worker 저장본)·`state.json`의 `SWEEP_G`, 시험 코드 `sweep/s7.py`·`sweep/s7seen.py`·`sweep/s9.py`·`sweep/s9read.py`·`sweep/fbpol.py`·`sweep/fbpol2.py`·`sweep/gtx.py`. 저장소 밖이라 커밋하지 않는다.
> 근거: DFNS-POL-02(R1, 보조 R2)·FB-TX-56(보조 R4·R5 — 주 출처는 [sweep-fb-rerun-direct-test-2026-11-06.md](sweep-fb-rerun-direct-test-2026-11-06.md) R7)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (S7) dep1에 태그 `sweep-deposit-test`(`PUT /wallets/{walletId}/tags`). dep2는 태그 없음 | HTTP 200 |
| T2 | (S7) 정책 `Wallets:Sign`, `AlwaysTrigger`, `Block`, `filters` `{"walletTags": {"hasAny": ["sweep-deposit-test"]}}` 생성 → dep1·dep2 키로 USDC `TransferWithAuthorization` `Eip712` 서명 요청(`POST /keys/{keyId}/signatures`) → 정책 지움 | 정책 `Active`, dep1 HTTP 412, dep2 `Signed`, 지운 뒤 `Archived` |
| T3 | (S7) 정책 `Wallets:Sign`, `AlwaysTrigger`, `RequestApproval`(승인 그룹 `serviceAccountsCanApprove` true, 승인자 = 이 서비스 계정), 같은 태그 범위 | 생성 HTTP 400 |
| T4 | (S7) dep1 태그 지움 | HTTP 200, 태그 `[]` |
| T5 | (S9) Gas Station 설정 읽기(`GET /v1/gas_station`), 3009 시험 vault 10212·10213(`autoFuel` 없이 만듦)의 ETH 읽기 | R4 |
| T6 | (S9) vault 10214를 `autoFuel` true로 만들고 MOB_TEST에서 USDC 0.03 `TRANSFER` | USDC `COMPLETED`(00:46:42Z) — 자동 충전 거래 R5 |
| T7 | (S9) vault 10214 ETH를 00:53:59Z까지 다시 읽음, 자동 충전 거래 단건 조회, 정책 읽기(`GET /v1/policy/active_policy?policyType=TRANSFER`) | R5·R6 — 집금 `TRANSFER`는 ETH가 없어 하지 않음 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (S7 — 태그 범위 정책) 태그 단 dep1의 서명 요청은 HTTP 412 `"blocked by policy"`(`details.reasons` `["Rule always triggered."]`)였고, 키 서명 목록에 그 요청이 `Rejected`로 남았다. 같은 때 태그 없는 dep2의 서명 요청은 `Signed`. 지갑 태그 범위가 `/keys/{keyId}/signatures` 서명에도 걸렸다. |
| R2 | (S7 — 웹훅) dep1: `wallet.signature.requested`·`wallet.signature.rejected`·`policy.triggered`. `policy.triggered` 본문 `data.policyEvaluation`에 `status` "Blocked"·`reason`·정책 전체와 `activity.signatureRequest.requestBody`가 있었고, 그 안에 EIP-712 `types`·`domain`·`message`(from·to·value·validAfter·validBefore·nonce) 전체가 그대로 있었다. 태그를 달고 뗄 때 `wallet.tags.modified`. |
| R3 | (S7 — 서비스 계정 승인자) 정책 생성이 HTTP 400 `"Cannot create policy with service account approvers: feature not enabled."`로 거절됐다 — 승인 객체에 EIP-712 내용이 어떻게 보이는지는 보지 못했다(Dfns 활성화 대기). |
| R4 | (S9 — 설정) Gas Station `configuration`: `gasThreshold` "0.005", `gasCap` "0.01", `maxGasPrice` null. `autoFuel` 없이 만든 vault 10212·10213은 USDC 입금 뒤 약 25분까지 ETH 0이었고 자동 충전 거래가 없었다. |
| R5 | (S9 — 자동 충전 막힘) `autoFuel` true인 vault 10214에 USDC 입금 거래가 `CONFIRMING`인 동안 자동 충전 거래가 생겼다(생성 00:46:39.5Z, 입금 `COMPLETED` 00:46:42Z 전) — `TRANSFER` ETH_TEST5 0.01, 출발 MOB_TEST(23) → vault 10214, `createdBy` "gas-station", `note` "Gas Tank auto-fuel", `extraParameters.skipKeysetRestriction` true. 생성 2초 뒤 `BLOCKED`·`BLOCKED_BY_POLICY`(웹훅 `transaction.created`·`status.updated` 2건), txHash 없음. 00:53:59Z까지 vault 10214 ETH 0, 다른 충전 거래 없음. |
| R6 | (S9 — 정책 읽기) `TRANSFER` 규칙 셋: 특정 vault 14 사이(2-TIER), "Transfer to whitelisted addresses"(출발 vault → 목적지 vault·바깥, 서명자 지정 사용자, ALLOW), "allow all"(전체, 서명자 = 시작자, ALLOW). 어느 규칙이 충전 거래를 막았는지는 응답에 없어 모른다. |

## 멈춘 것과 필요한 변경 (바꾸지 않음)

- 상태(사용자 2026-11-06): 공용 정책 규칙 필요 — 사용자가 workspace 관리자에게 요청 예정. S6·S9 모두.
- 규칙 게시 뒤(2026-11-06) S9를 다시 했고 S6은 정책 읽기로 확인만 했다: [sweep-fb-rerun-direct-test-2026-11-06.md](sweep-fb-rerun-direct-test-2026-11-06.md).
- S9: Gas Station 자동 충전 거래가 공용 workspace 정책에 막힌다(R5). 충전을 거쳐 일반 `TRANSFER`로 집금하는 흐름은 보지 못했다. workspace 관리자가 Gas Station이 시작하는 충전 `TRANSFER`(시작자 gas-station, 출발 Gas Station 탱크 vault)가 통과하는 규칙을 확인·추가해야 한다. 어느 규칙이 막았는지는 이 시험으로 모른다(R6).
- S6: `TYPED_MESSAGE` 규칙의 Message parameters와 Co-Signer 콜백 검사는 공용 정책에 새 규칙을 넣어야 해서 시작하지 않았다. 필요한 것:
  - 먼저 3009 기록의 `TYPED_MESSAGE` 허용 규칙(입금 vault 서명)
  - 그 규칙의 Message parameters(advanced)로 `to` = 옴니버스 주소만 허용 — workspace에서 Early Access가 켜져 있는지, 켜져 있어도 USDC 도메인·3009 `message.to`를 조건으로 지정할 수 있는지부터 확인(지원 여부와 거르는 효과는 확인 전)
  - Co-Signer 콜백 검사는 그 규칙의 서명자를 콜백이 걸린 API user로 지정하고, 콜백 서버가 3009 `message`의 `to`·`value`를 보고 APPROVE·REJECT하도록 고침([cosigner-direct-test-2026-11-03.md](cosigner-direct-test-2026-11-03.md))

## 정리

| 질문 | 관찰 |
|---|---|
| Dfns 정책을 지갑 태그로 입금 지갑에만 걸 수 있나 | 됨 — 태그 단 지갑의 `Eip712` 서명만 막힘(R1) |
| Dfns가 막은 서명의 내용을 우리가 볼 수 있나 | `policy.triggered` 웹훅에 EIP-712 전체가 옴(R2) |
| Dfns 서비스 계정 승인자 | 이 조직엔 꺼져 있음(R3) — Dfns 활성화 대기 |
| Fireblocks Gas Station 충전 시작 조건 | `autoFuel` vault에 토큰 입금이 확인되는 중에 충전 거래가 생김(R5). `autoFuel` 없는 vault는 없음(R4) |
| Fireblocks 충전 뒤 집금 | 못 봄 — 충전 거래가 정책에 막힘(R5) |

## 정리하지 않은 것
- 각 1회 관찰이다.
- Dfns `policy.triggered`는 막힌 경우만 봤다. `RequestApproval`(사람 승인자)에서 승인 객체에 내용이 보이는지는 보지 않았다.
- 태그 범위 `hasAll`·여러 태그, 태그를 단 뒤 정책이 적용되기까지 걸리는 시간은 보지 않았다(태그 단 뒤 약 2초 뒤 정책 생성, 그 6초 뒤 서명).
- Gas Station `gasThreshold`·`gasCap`이 충전량(0.01)과 어떻게 이어지는지는 문서로 확인하지 않았다.
- 시험 뒤 남은 것: vault 10214 USDC 0.03(ETH 0), 막힌 충전 거래 기록 하나.
