# 기록 — 직접 시험: Fireblocks 집금 다시 하기(입금 vault 서명·permit·Gas Station, 공용 정책 규칙 생긴 뒤) (2026-11-06)

> 공용 정책에 막혀 멈췄던 Fireblocks 쪽 S1·S2·S5·S9를 다시 하고, S6은 정책 읽기로 확인만 하려고 사용자 지시(2026-11-06, Fireblocks 공용 정책 규칙 게시 뒤 집금 시험 이어서, 벤더 sandbox 실호출 허가, 설정·정책 변경 금지)로 impl 세션이 실행했다. 앞선 기록: [sweep-3009-direct-test-2026-11-06.md](sweep-3009-direct-test-2026-11-06.md)(R5 막힘), [sweep-permit-direct-test-2026-11-06.md](sweep-permit-direct-test-2026-11-06.md), [sweep-policy-gasstation-direct-test-2026-11-06.md](sweep-policy-gasstation-direct-test-2026-11-06.md)(R5 충전 막힘). 단계 목록은 [sweep-tests-plan-2026-11-06.md](sweep-tests-plan-2026-11-06.md).
> 실행: 2026-11-06 01:58:15Z~02:10:57Z(정책 읽기부터 Worker 저장본 받기까지), 뒤이어 02:12:12Z에 옛 충전 거래·집금 거래 단건과 바깥 relayer ETH를 한 번 더 읽었다. 환경: Ethereum Sepolia(chainId 11155111), Fireblocks 테스트넷 workspace(API 환경 US). 온프렘·메인넷은 보지 않았다.
> 새 공용 정책 규칙(사용자가 workspace 관리자에게 요청해 게시됨, 시험은 읽기만):
> - `TYPED_MESSAGE` "BCM sweep test - typed message" — 출발 vault 10212·10213, 시작자 우리 API user, 자산 ETH_TEST5, `platform` "*", ALLOW, 서명자 = 시작자. 규칙 목록 4번째(맨 끝).
> - `TRANSFER` "Gas Station fueling - MOB_TEST" — 시작자 서비스 `gas-station`, 출발 MOB_TEST(23), 목적지 전체, ETH_TEST5 0~0.02(NATIVE), ALLOW, 서명자 = 우리 API user. 규칙 목록 맨 위.
> 주소(시험 이름): 입금 vault 10212 `0x7096…3154`·10213 `0xef25…946a`(3009 기록에서 만든 우리 시험 vault, ETH 0), 옴니버스 = vault 106 `0x66Bf…d0e6`, 같은 workspace relayer = vault 92 `0x87C5…9d12`, 바깥 relayer = 로컬 시험 키 `0x648e…968a`(저장소 밖). Gas Station 시험 vault 10214 `0xd0ef…45ee`(정책 기록에서 `autoFuel` true로 만듦), 탱크 = MOB_TEST(23).
> 서명 메시지: 3009는 3009 기록과 같은 모양(USDC 도메인 "USDC"·"2", `validBefore` 서명 + 1시간, `nonce` 무작위), permit은 permit 기록과 같은 모양(USDC "USDC"·"2", KRWK "StableCoin"·"1", nonce는 서명 직전 `nonces(owner)`). 서명마다 로컬에서 서명자 주소를 복원해 입금 vault 주소와 같음을 확인했다.
> 웹훅 수신: 사용자 Cloudflare Worker(기존 Webhooks v2), 시험이 만들거나 지우지 않았다.
> 관찰은 이 workspace·이 시점의 거래 몇 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T0[12]*-sweep-*`(실행마다 폴더)·`runs/sweep-kv8`(Worker 저장본)·`state.json`의 `SWEEP_F`·`SWEEP_PF`·`SWEEP_G`, 시험 코드 `sweep/fbpol3.py`·`sweep/s12.py`·`sweep/s5f.py`·`sweep/s9.py`·`sweep/seen_fb.py`·`sweep/kv.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 근거: FB-TX-47(R2, 보조 R4·R9)·FB-TX-48(R3, 보조 R5)·FB-TX-56(R7, 보조 R8)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). 나머지 행은 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 정책 읽기 — `GET /v1/policy/active_policy?policyType=TYPED_MESSAGE`·`TRANSFER` | 위 새 규칙 둘 확인, `TRANSFER` 충전 규칙은 맨 위 |
| T2 | (S1) vault 10212 `TYPED_MESSAGE` 3009(옴니버스로 0.01) → 바깥 relayer가 USDC `transferWithAuthorization` 제출 | 서명 `COMPLETED`(요청 뒤 약 4초), 거래 `0x34a4…f8fc`, 블록 12073467(01:58:48Z), status 0x1 |
| T3 | (S2) 서명 셋 — A 10212 0.011, B 10213 0.012, C 10213 1000(잔고 초과), to = vault 106 → vault 92 `CONTRACT_CALL`로 Multicall3 `aggregate3`(`allowFailure` true) | 서명 셋 `COMPLETED`, 묶음 `COMPLETED`, `0x3762…b66b`, 블록 12073471(01:59:36Z), status 0x1 |
| T4 | (S5 F1) vault 10212 USDC `Permit`(spender = 바깥 relayer, 0.005) → 바깥 relayer가 `permit`, 이어서 `transferFrom`(10212 → vault 106) | `permit` `0x0977…d28a` 블록 12073478, `transferFrom` `0xff17…bb54` 블록 12073479, 둘 다 status 0x1 |
| T5 | (S5 F2) vault 10213 USDC `Permit`(spender = vault 92, 0.006) → vault 92 `CONTRACT_CALL`로 `permit`, 이어서 `transferFrom` | 둘 다 `COMPLETED` — `0xfb93…892e` 블록 12073481, `0xd56a…852a` 블록 12073489 |
| T6 | (S5 F3) vault 10212 KRWK `Permit`(spender = 바깥 relayer, value 1, KRWK 잔고 0) → 바깥 relayer가 `permit`만 | `0x0570…0289` 블록 12073494, status 0x1 |
| T7 | (S9) vault 10214(ETH 0)에 MOB_TEST에서 USDC 0.01 `TRANSFER` → 충전 지켜봄 → 10214에서 vault 106으로 USDC 0.04 `TRANSFER` | 입금 `COMPLETED`, 충전 `COMPLETED`, 집금 `COMPLETED` `0x9b6e…dfb9` 블록 12073504 |
| T8 | 조회(02:07:28Z~) — txHash별 거래 목록·단건, 10212·10213 출발·도착 목록, vault 자산 잔고, vault 106 도착 목록, 옛 충전 거래 단건. Worker 저장본(`--since 2026-11-06T01:58`, 84건) | R1~R9 |
| T9 | (S6) T1 정책 응답에서 `TYPED_MESSAGE` 규칙의 칸 확인(규칙 변경 없음) | R10 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (서명) 새 규칙 뒤 10212·10213의 `TYPED_MESSAGE` 일곱 건 모두 `COMPLETED`, 웹훅은 건마다 `transaction.created`(SUBMITTED) → `status.updated` PENDING_ENRICHMENT·QUEUED·PENDING_SIGNATURE·COMPLETED(PENDING_ENRICHMENT와 QUEUED 차례가 바뀐 건 하나). 서명 거래 응답: `source` = 입금 vault, `destination.type` `UNKNOWN`, `destinationAddress` "", `amountInfo` {}, `signedBy`·`createdBy` = 우리 API user, `signedMessages[0]`에 `derivationPath`·`signature`(r·s·v). `ruleId` 칸은 응답에 없었다. `typedMessageEnrichment`·`policyEnrichment` 칸은 응답에 없었다. 3009 기록 R5 때 막힌 서명 거래(`a7cbc6b2…`)는 `BLOCKED` 그대로 출발 목록에 남았다. |
| R2 | (S1 — 입금 vault 쪽 출금) 체인: logIndex 144 `AuthorizationUsed`(authorizer 10212), 145 `Transfer` 10212 → 106 10000. Fireblocks: 10212 출발 목록엔 `TYPED_MESSAGE`만 있고 출금 거래가 없었다. txHash로 찾은 거래는 vault 106에 들어온 `TRANSFER` 1건 — `source.type` `UNKNOWN`("External"), `sourceAddress` = 10212 주소(같은 workspace vault로 알아보지 않음), `blockchainIndex` "145", `index` 0, `createdBy` "", `notBroadcastByFireblocks` 칸 없음. 생성 01:59:14.9Z(블록 뒤 약 27초), `COMPLETED` 01:59:36.8Z. 웹훅도 이 들어온 거래의 `created`(CONFIRMING)·`status.updated`(COMPLETED)뿐, 10212 쪽 알림은 없었다. 10212 USDC 잔고(`total` 0.024)는 체인과 같았다. |
| R3 | (S2 — 같은 workspace relayer 묶음) 체인: 10 `AuthorizationUsed`(10212) → 11 `Transfer` 10212 → 106 11000 → 12 `AuthorizationUsed`(10213) → 13 `Transfer` 10213 → 106 12000. C(잔고 초과)는 로그 없음, 거래 status 0x1. Fireblocks: txHash로 찾은 거래는 vault 92 `CONTRACT_CALL` 1건뿐, vault 106 들어온 거래·10212·10213 출금 거래는 없었다(02:07Z 조회, 블록 뒤 약 8분). `networkRecords` 5개 — ① `UNKNOWN` → 106 USDC 0.012 ② 10213(`VAULT_ACCOUNT`) → `ONE_TIME_ADDRESS`(`destinationAddress` = 106 주소) 0.012 ③ `UNKNOWN` → 106 0.011 ④ 10212 → `ONE_TIME_ADDRESS`(106 주소) 0.011 ⑤ 92 → Multicall3 ETH 0. 출발이 workspace vault면 그 vault가 출발인 줄과 106이 받는 `UNKNOWN` 줄이 따로 나왔고, 둘을 잇는 칸·`sourceAddress`·logIndex 칸은 없었다. 웹훅 `networkRecords`는 BROADCASTING·CONFIRMING 1개, `transaction.network_records.processing_completed`(02:00:04Z)·COMPLETED 5개. |
| R4 | (S5 — 바깥 relayer permit) F1: `permit` 영수증 `Approval`(10212 → 바깥 relayer, 5000) 하나, allowance 0 → 5000, `nonces` 0 → 1. `transferFrom` 영수증 `Transfer` 10212 → 106 5000(logIndex 127), allowance 0. F3 KRWK: `Approval`(10212 → 바깥 relayer, 1), allowance 0 → 1, `nonces` 0 → 1. Fireblocks: `permit` 두 거래(F1·F3)는 txHash로 찾은 거래가 0건이었다. F1 `transferFrom`은 S1과 같은 모양 — vault 106 들어온 `TRANSFER`(`UNKNOWN`, `sourceAddress` = 10212 주소, `blockchainIndex` "127"), 10212 출금 거래 없음. |
| R5 | (S5 — vault 92 relayer permit) F2: `permit`·`transferFrom` 모두 vault 92 `CONTRACT_CALL`. `permit` 거래 `networkRecords` 3개 — `UNKNOWN` → 92 USDC 0, 10213 → `ONE_TIME_ADDRESS`(92 주소) USDC 0, 92 → USDC 컨트랙트 ETH 0(`Approval`이 금액 0 줄로 나옴). `transferFrom` 거래 3개 — `UNKNOWN` → 106 0.006, 10213 → `ONE_TIME_ADDRESS`(106 주소) 0.006, 92 → USDC 컨트랙트 ETH 0. vault 106 들어온 거래는 없었다(02:08Z 조회, `transferFrom` 블록 뒤 약 5분). 체인: `Approval`(10213 → 92, 6000), `Transfer` 10213 → 106 6000(logIndex 39), allowance 6000 → 0. |
| R6 | (잔고) 02:07Z 10212 USDC 0.024·10213 0.032·106 0.4155 — 모두 체인 잔고와 같았다. 10212·10213 도착 목록엔 3009 기록 T1의 입금 한 건씩만. |
| R7 | (S9 — 충전) 10214 입금 거래(생성 02:04:29.4Z) 1.75초 뒤 02:04:31.1Z에 충전 거래가 생겼다 — 입금 거래가 아직 QUEUED(브로드캐스트 전)일 때. `TRANSFER` ETH_TEST5 0.01, MOB_TEST → 10214, `createdBy` "gas-station", `note` "Gas Tank auto-fuel", `extraParameters.skipKeysetRestriction` true, `signedBy` = 우리 API user(새 규칙의 서명자), `ruleId` 칸 없음. QUEUED → PENDING_SIGNATURE → BROADCASTING → CONFIRMING → `COMPLETED` 02:05:18Z(입금 `COMPLETED` 02:05:16Z), 블록 12073497, 10214 ETH 0.01. 정책 기록 R5 때 막힌 충전 거래(`56977c4b…`)는 `BLOCKED` 그대로 남았고 다시 시도되지 않았다. |
| R8 | (S9 — 충전 뒤 집금) 10214 → 106 USDC 0.04 `TRANSFER`가 `COMPLETED`(블록 12073504, `blockchainIndex` 25, `networkFee` 0.000043078000603092 ETH). `signedBy`는 "Transfer to whitelisted addresses" 규칙의 서명자였다. 10214 ETH는 0.009956921999396908로 기준(0.005)보다 높았고, 02:07Z까지 추가 충전 거래는 없었다. 106 도착 목록에 `source` = vault 10214로 1건. |
| R9 | (웹훅 전체) 02:10Z 저장본 84건 모두 Fireblocks. 10212·10213 출발 거래 알림은 서명(`TYPED_MESSAGE`)뿐이었다. 체인 이동마다의 알림은 vault 106 들어온 `TRANSFER`(S1·F1)와 vault 92 `CONTRACT_CALL`(S2·F2)에만 있었다. |
| R10 | (S6 — 정책 읽기) `TYPED_MESSAGE` 규칙 4개의 칸은 `id`·`name`·`type`·`asset`·`source`·`verdict`·`platform`·`initiator`·`operation`·`destination`·`amount`·`externalDescriptor`·`policyEngineVersion` 안에서만 나왔다. 메시지 내용(도메인·`message.to` 등)을 거르는 칸은 어느 규칙에도 없었다. `operation`은 "bcm-type-message-policy-1"(`platform` "safe", `["SafeOp"]`)에만, 새 규칙은 `platform` "*"·`operation` 없음·`destination` 없음. 쓰는 규칙이 없어 API 응답만으로는 Message parameters를 지정할 수 있는지 알 수 없다. 규칙은 바꾸지 않았다. |

## 정리

| 질문 | 관찰(Fireblocks) |
|---|---|
| 입금 vault 쪽 출금이 보이나 | 출금 거래로는 안 보임 — 출발 목록엔 서명(`TYPED_MESSAGE`)만, 이동 알림 없음(R2·R9). 잔고는 맞게 줄어듦(R6). relayer가 같은 workspace vault면 그 거래 `networkRecords`에 입금 vault 출발 줄이 나옴(R3·R5) |
| 옴니버스 입금이 보이나 | 바깥 relayer가 내면 들어온 `TRANSFER`가 생기지만 `source` `UNKNOWN`, `sourceAddress` = 입금 vault 주소, `blockchainIndex` = logIndex(R2·R4). relayer가 workspace vault면 들어온 거래 없이 relayer 거래 `networkRecords`에만(R3·R5) |
| `notBroadcastByFireblocks` | 어느 거래 응답에도 칸이 없었다(R2) |
| 묶음 한 건 실패 | 묶음 `COMPLETED`, 실패 건 기록 없음(R3) |
| permit | USDC 두 경우 모두 `permit`·`transferFrom`으로 집금, KRWK `permit` 실행(R4·R5). 바깥 relayer `permit`은 Fireblocks에 기록 없음, vault 92 `permit`은 금액 0 `networkRecords`로 나옴 |
| Gas Station 뒤 집금 | 규칙 뒤 충전 됨 — 입금 거래가 생기자 브로드캐스트 전에 충전 거래 생성, 충전 뒤 일반 `TRANSFER` 집금 `COMPLETED`(R7·R8) |
| Message parameters | 정책 응답에 그런 칸을 쓰는 규칙이 없어 알 수 없음(R10) |

## 정리하지 않은 것
- 각 경우 1회 관찰이다.
- 어느 규칙이 서명·충전·집금을 통과시켰는지 응답에 `ruleId` 칸이 없어 모른다. 새 규칙이 통과시켰다는 것은 출발 vault·서명자로 본 추론이다(R1·R7·R8).
- vault 106 들어온 거래가 영영 안 생기는지는 블록 뒤 S2 약 8분, F2 `transferFrom` 약 5분까지만 봤다(R3·R5).
- 충전 거래가 입금 거래 생성만으로 시작되는지(체인 확인과 관계없는지)는 이 한 번으로 정하지 않는다 — 정책 기록 R5 때는 입금이 CONFIRMING일 때 생겼다(R7).
- Co-Signer 콜백 검사(S6 뒷부분)는 하지 않았다 — 공용 규칙의 서명자 변경이 필요하다. 서명자를 바꾼 뒤(2026-11-06) 했다: [sweep-fb-cosigner-direct-test-2026-11-06.md](sweep-fb-cosigner-direct-test-2026-11-06.md).
- 시험 뒤 남은 것: 10212 USDC 0.024·10213 0.032(ETH 0), 10212 KRWK 허용량 1(바깥 relayer), 10214 ETH 약 0.00996·USDC 0, 바깥 relayer ETH 약 0.0069.
