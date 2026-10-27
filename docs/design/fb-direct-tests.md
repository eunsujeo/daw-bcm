# Fireblocks 직접 시험 — 벤더에 묻기 전에 계약 테스트로 관찰한다

> 관측 결과는 정리본 [벤더 관측](vendor-observations.html)에 모아 두었다.

> 결정: 사용자 2026-10-06 — API로 관찰할 수 있는 벤더 동작은 벤더에 묻기 전에 구현 세션의 계약 테스트로 확인한다. 실행은 사용자 지시가 있을 때만 한다(`-PcontractTest`).
> 대상 문의: FQ-06·FQ-07·FQ-12·FQ-14·FQ-17(남은 입금 감지)·FQ-18 — 시험 항목과 "벤더 답 필요" 구분은 문의 원장([questions/README.md](../vendor/questions/README.md), 각 질문의 "직접 시험" 줄)이 정본이다.
> 이 문서는 그 시험을 **어떻게 만들고 돌리는지**의 설계다. 구현: 묶음 A(`FireblocksCatalogObservationTest`)·묶음 B(`FireblocksVaultObservationTest`)·C·D의 출발 vault 준비(`FireblocksSourceVaultTest` — 7절)·묶음 C(`FireblocksTransferObservationTest` — E의 조건을 상태 파일로 게시까지)·상태 파일 잠금·시도 기록(`ObservationState`)·묶음 E(`FireblocksResendObservationTest`)·묶음 D(`FireblocksDepositObservationTest` — 1단계 준비·전송·출발 거래 관찰, 2단계 관찰 창·판정)·묶음 F(`FireblocksWebhookOrderObservationTest`)·묶음 I(`FireblocksAmountObservationTest`)·묶음 J(`FireblocksMultiDepositObservationTest`)·묶음 K(`FireblocksEarlyDetectionObservationTest`)·묶음 L(`FireblocksNativeDepositObservationTest`)·묶음 Q(`FireblocksResendQueryObservationTest`).

## 1. 원칙

- **관찰은 보장이 아니다.** 시험은 "고른 조건에서 받은 응답"만 남긴다. 공식 제약·우선순위·보장·보존 기간은 계속 벤더 답이 필요하다(문의 원장).
- **설계 근거로 쓰려면 등록한다.** 관찰을 설계·자동화 근거로 쓰려면 비밀을 뺀 요청·응답·시각·환경·조건을 남기고, 사용자 승인 뒤 evidence로 등록한다. 그 전에는 쓰지 않는다(questions/README.md 기준 단락).
- **기록 형식은 Dfns 입금 관찰과 같다**(`DfnsDepositContractTest`): 실행마다 새 디렉터리(시각+임의 접미사), 응답은 원본 그대로(원본을 받을 수 없는 호출은 **정규화 SDK 관찰**로 표시 — 4절), 끝까지 가면 `manifest.json`의 `complete: true`. 실패는 단계·예외 종류·HTTP 상태만 남기고 원래 예외를 cause로 두지 않는다(토큰·키·URL이 실릴 수 있다).
- **testnet만.** 시험은 카탈로그의 testnet 자산 id(`ETH_TEST5`·`BASECHAIN_ETH_TEST5`·기동 시 확정한 USDC — FB-ASSET-02·FB-ASSET-03·FB-ASSET-04)만 쓴다. 다른 자산 id를 쓰는 요청은 보내기 전에 시험이 스스로 멈춘다.
- **운영 코드·포트는 바꾸지 않는다.** 거래 생성·조회 같은 능력은 M3에서 포트(`application.port`)와 세 provider에 함께 넣는다(CLAUDE.md — Fireblocks 호환). 이 시험은 `provider.fireblocks` 테스트 패키지 안의 **시험 전용 호출 도구**로 SDK를 직접 부른다 — SDK 타입은 그 패키지 밖으로 나가지 않는다.

## 2. 묶음 — 비용과 위험이 다르므로 따로 돌린다

| 묶음 | 문의 | 쓰기 | 자금 | 사용자 준비 |
|---|---|---|---|---|
| A 카탈로그 | FQ-18 | 없음 | 없음 | 없음 |
| B vault | FQ-14 | vault·자산 wallet 생성(지울 수 없음) | 없음 | 없음 |
| C 거래 | FQ-06·FQ-07·FQ-12 | 거래 생성(테스트넷 자금 이동) | 출발 vault에 테스트넷 ETH·USDC | 출발 vault 지정·충전 |
| D 입금 감지 | FQ-17 | vault·native 자산 wallet 생성, USDC 이체 1건 | 출발 vault의 USDC | C와 같은 출발 vault |
| E 24시간 재전송 | FQ-07 일부 | 거래 재전송 | C와 같음 | C 실행 24시간 뒤 다시 실행 |
| F 웹훅 순서·입금 쪽 거래 | FQ-04·FQ-15 | vault·USDC 자산 wallet 생성, USDC 이체 N건(기본 3) | 출발 vault의 USDC(기본 0.01 × 3) | C와 같은 출발 vault, 웹훅 저장분 조회 접속(vendor-qa) |
| J 한 거래 안 여러 입금 | (M2 레그 번호 관찰 — 문의 전) | Fireblocks 쓰기 없음. Dfns SaaS 지갑에서 거래 3건(J1·approve·J2) | Dfns 지갑의 USDC 0.04 + Sepolia 가스 | 두 벤더 자격 증명, 받는 시험 vault 둘 |
| K 바깥 입금의 Dfns 조기 감지 | (Dfns 입금중 단계 관찰 — DQ-28과 연결) | Fireblocks 출발 vault에서 Dfns 지갑 A로 주소 송금 1건. Dfns 쓰기 없음 | 출발 vault의 USDC 0.01 + Sepolia 가스 | 두 벤더 자격 증명, Dfns 사용자 웹훅(대시보드에서 만든 것) |
| Q 재전송 질의의 시간 창 | FQ-21 | 재전송 요청 최대 7회(한 거래로 거름). 맞는 최근 알림이 없고 허락했을 때만 USDC 이체 1건 | 없음(보낼 때만 출발 vault의 USDC 0.01) | 콘솔 웹훅 id·주소, 웹훅 저장분 조회(vendor-qa) |
| L native 입금의 레그 번호 | (native 격리 알림 관문 — 사용자 결정 2026-10-11 "직접 시험 뒤 연다") | Dfns 보내는 지갑에서 거래 2건(L1 Transfer Asset native·L3 Multicall3 `aggregate3Value`), Fireblocks 출발 vault에서 Dfns 지갑 A로 주소 송금 1건(L2) | Dfns 지갑의 ETH 0.00004 + Sepolia 가스, 출발 vault의 ETH 0.00001 + 수수료 여유(사용자가 정함) | 두 벤더 자격 증명, 받는 시험 vault X, Dfns 사용자 웹훅 |

권하는 실행 순서: A → B → (출발 vault 준비) C → D → E. 각 묶음은 다른 묶음의 결과에 기대지 않는다(D·E는 앞 단계의 상태 파일만 쓴다).

## 3. 시험 항목

각 항목은 "보내는 요청 / 남기는 것 / 판정"이다. 판정은 **관찰을 분류**할 뿐 실패시키지 않는다. 결과는 셋으로 나눈다.
- **관찰**: 시험이 고른 조건에서 받은 응답 — 의도한 4xx(같은 키·다른 본문, 너무 긴 `externalTxId` 등)도 관찰이다.
- **미완료**(`complete: false`, 사유 기록): 인증·권한 오류, 전송 실패·시간 초과, 페이지 수집 미완료(반복 커서·최대 페이지), 인터럽트(인터럽트 상태는 보존), 실패 기록 자체의 오류. 미완료는 판정하지 않는다.
- **실패**(테스트 실패): 설정 오류, 응답 형식 오류(구조 파싱 불가), 안전 조건 위반(testnet 밖 자산 id, 시험이 만들지 않은 목적지 등).
`complete: true`는 **수집을 끝까지 했다**는 뜻이지 벤더 계약을 통과했다는 뜻이 아니다. 비밀 없는 예외·인터럽트 보존은 Dfns 입금 관찰의 단위 테스트를 그대로 유지한다.

### A. FQ-18 — 테스트넷 USDC asset id (읽기)
- 요청: 카탈로그 native(`getAsset`)로 `blockchainId`를 얻고, 그 `blockchainId`로 `listAssets`를 끝까지 넘긴다(FB-ASSET-04 — 이미 기동 확인이 하는 일).
- 남기는 것: 두 Circle contract(CIRCLE-USDC-01)마다 `onchain.address`가 같은 자산 **전부**의 legacy id·`blockchainId`·`assetClass`·`onchain.decimals`·`standards`, 건수. 기동 확인은 한 건이 아니면 거절하지만, 시험은 여러 건이어도 모두 적는다.
- 판정: 건수 0 / 1 / 여럿.

### B. FQ-14 — vault 생성 응답 유실 복구
- ① 같은 `name`·`customerRefId`로 **다른** `Idempotency-Key`를 써서 vault를 두 번 만든다 → 두 응답(같은 vault id인지, 새 vault인지, 오류인지).
- ② 만든 직후 `getPagedVaultAccounts(namePrefix)`로 조회해 보이는지, 안 보이면 몇 번째 조회(시각 포함)에서 보이는지 — Dfns 시험1과 같은 기록 방식.
- ③ 같은 `Idempotency-Key`에 **다른 본문**(이름이 다름)으로 다시 보낸 응답, 같은 키·같은 본문을 **동시에** 두 번 보낸 응답(FB-IDEMP-03은 이 동작이 문서에 없다고 한다).
- ④ `hiddenOnUI = true`로 만든 vault가 `getPagedVaultAccounts`에 나오는지(FB-VAULT-02 — 요청 필드). 어댑터는 이 필드를 쓰지 않으므로 시험 도구가 따로 만든다.
- ⑤ Ethereum·Base Sepolia에서 native·USDC 자산 wallet을 만들 때의 생성 응답(`address`·`status`·`activationTxId` — FB-VAULT-01·FB-SDK-04 응답 모델)과 `getVaultAccountAssetAddressesPaginated` 주소 건수(FB-VAULT-04).
- 쓰기: 실행마다 **vault 생성 요청 8회**(① 2·③ 다른 본문 2·동시 2·④ 1·⑤ 1)와 **자산 wallet 생성 요청 최대 4회** — 실제로 생기는 vault 수는 벤더 응답에 달렸다(최대 8개). 자산 wallet은 운영 기동 확인(§6.7)을 통과한 testnet id로만, 통과하지 않으면 만들지 않는다. 이름은 `bcm-ct-fq14-…`(무작위), 운영 이름 형식과 겹치지 않는다.

### C. FQ-06·FQ-07·FQ-12 — 거래
- 준비: 사용자가 지정한 **출발 vault**(`FIREBLOCKS_SOURCE_VAULT_ID`)에 테스트넷 ETH·USDC가 있어야 한다. 목적지는 시험이 만든 새 vault의 자산 wallet이다(외부 주소로 보내지 않는다). 금액은 고정 최소값(설정으로 정하고 manifest에 남김).
- 거래 승인 정책(TAP)·서명 흐름이 sandbox workspace에서 어떻게 동작하는지는 **모른다** — 시험은 상태를 그대로 기록한다.
  관찰을 멈추는 조건과 공식 final을 나눈다: 공식 final은 FB-TX-01의 `Completed`·`Cancelled`·`Blocked`·`Failed`이고, 시험은 그 값이거나 outgoing 거래가 `REJECTED`를 받으면 관찰을 멈춘다(REJECTED는 "관찰 종료 — 공식 final 아님"으로 따로 분류).
  incoming `REJECTED`(해제 전 자산이 묶일 수 있다 — FB-TX-01)는 이 시험의 범위 밖으로 따로 표시한다. `subStatus`는 기록만 하고 의미를 해석하지 않는다(등록 근거 없음).
  제한 시간(설정, 기본 30분) 안에 멈춤 조건에 닿지 않으면 "미종결"로 남긴다.
- FQ-06: 거래마다 상태·`subStatus`·`numOfConfirmations`를 일정 간격으로 조회해 시각과 함께 남긴다 — `COMPLETED`가 된 때의 `numOfConfirmations` 값. Ethereum·Base Sepolia × ETH·USDC 4건.
- FQ-07: (가) 같은 `Idempotency-Key`·다른 `externalTxId`, (나) 다른 `Idempotency-Key`·같은 `externalTxId`로 보낸 응답(만들어진 거래 수 포함, `GET /v1/transactions/external_tx_id/{id}` — FB-IDEMP-02로 확인).
- FQ-12: 고른 길이(예: 32·36·64·100·256자)의 `externalTxId`로 보낸 응답, 같은 값 재사용, **실패·거절된 거래**의 값 재사용(실패 거래를 만드는 조건은 구현 때 정한다 — 예: 잔액보다 큰 금액. 만들지 못하면 "조건 미성립"으로 남긴다), 제출 직후 `external_tx_id` 조회에 보였는지.
- 쓰기·비용: 거래 수 십여 건(테스트넷 자금 소모, 수수료 포함), 목적지 vault 1개.

### D. FQ-17 — native 자산 wallet만 있는 vault의 USDC 입금 감지 (2단계)
- 1단계(준비): 새 vault와 **native 자산 wallet만** 만들고 주소를 상태 파일(아래 '2단계 시험의 상태 파일')과 화면에 남긴다. USDC 자산 wallet은 만들지 않는다.
- 입금 — **시험 사건**: C의 출발 vault에서 **시험이 보낸다**(faucet 등 사용자 전송은 쓰지 않는다 — 그 거래의 확정·성공·금액을 등록된 API로 확인할 수 없다).
  출발 vault의 USDC를 1단계 주소로 보낸다(목적지를 주소로 지정 — Fireblocks가 이것을 내부 이동으로 다루는지는 모른다, 응답을 기록한다).
  시험 사건은 네트워크(Ethereum Sepolia)·contract(CIRCLE-USDC-01)·목적지 주소·금액·전송 시각과 **출발 거래 id**, 그 거래가 공식 final `Completed`(FB-TX-01)가 된 뒤의 txHash다.
- 2단계(관찰): 관찰 창(설정, 기본 60분)과 주기(기본 1분) 동안 `getTransactions`(FB-TX-02 — 시간 범위는 전송 시각 앞뒤로, 목적지 vault로 거름)를 **끝까지** 넘기고(다음 커서 없음까지, 반복 커서·최대 페이지면 미완료), vault의 자산 목록·잔액을 원본으로 남긴다.
- 판정 — **이 순서로** 정한다(앞의 조건이 맞으면 거기서 끝):
  1. 수집 미완료(조회 실패·반복 커서·최대 페이지) → **판단 불가**.
  2. 출발 거래가 공식 final `Completed`가 아니다(미종결·`Failed`·`Cancelled`·`Blocked`·`REJECTED`) → **판단 불가**(사건이 성립하지 않음).
  3. 시험 사건(txHash 또는 출발 거래 id·목적지·contract)과 맞는 거래가 둘 이상 → **판단 불가**.
  4. 맞는 거래가 정확히 하나 → **감지됨**. 다른 유입은 세지 않는다(잔액 변화만으로는 판정하지 않는다 — 기록만).
  5. 관찰 창을 다 쓰고 매 조회를 끝까지 넘겼는데 없다 → **보이지 않음** — 그 창·그 조건의 관찰일 뿐 영구 미감지 보장이 아니다(FQ-17은 계속 벤더 답이 필요하다).

### E. FQ-07 일부 — 24시간 뒤 같은 `Idempotency-Key`
- C에서 고른 조건의 키·본문을 상태 파일(아래 '2단계 시험의 상태 파일')에 남기고, 24시간이 지난 뒤 **따로 사용자 지시**가 있을 때 다시 실행하면 같은 키·같은 본문을 다시 보내 응답을 남긴다.
  실행 전에 "새 거래가 생길 수 있다 — 자금 소모"를 안내한다. 24시간은 상태 파일의 **최초 요청 시각**부터 잰다 — 지나지 않았으면 보내지 않고 멈춘다.

### F. FQ-04·FQ-15 — 웹훅 순서·웹훅 없이 찾기의 관찰 재료 (사용자 승인 2026-10-09)
- 보내는 요청: 이 실행의 vault와 Ethereum Sepolia USDC 자산 wallet을 만들고, C의 출발 vault에서 그 vault로 USDC를 N회(기본 3, 간격 기본 30초) 보낸다(vault 사이 거래). 결과 불명(5xx)·거절이면 다시 보내지 않고 그 뒤 전송도 하지 않는다.
- 남기는 것: 전송마다 출발 거래 id·externalTxId·요청·응답 시각, 출발 거래의 상태 변화(공식 final 또는 REJECTED까지, 제한 30분), 확정된 txHash로 목적지 vault의 `getTransactions`에서 찾은 **입금 쪽 거래**(다른 id — D와 같은 모양)의 상태 변화(`createdAt`·`lastUpdated` 포함, 멈출 때까지 또는 관찰 창 기본 30분). 대조용 요약 `f-summary.json`에는 주소·workspace id·키를 남기지 않는다.
- 웹훅은 이 시험이 받지 않는다 — 같은 workspace의 웹훅을 이미 받는 다른 서비스의 저장분을 vendor-qa가 이 기록의 거래 id로 골라 읽어 대조한다(읽기 전용, 사용자 승인). 그 대조(같은 거래의 상태 웹훅 순서, 빠진 상태·중복, 입금 쪽 거래의 웹훅 여부, 출발·입금 쪽의 상대 순서)는 시험 밖의 기록이다.
- 판정은 하지 않는다 — 시험은 재료를 남긴다. `complete: true`는 전송·관찰을 끝까지 했다는 뜻이다. 입금 쪽이 관찰 창 안에 멈추지 않으면 `depositSettled: false`로 남긴다(관찰).

### H. 거래 `lastUpdated`를 신구 판단에 쓸 수 있는가 (사용자 결정 2026-10-10 "직접 시험 먼저")
- 알아낼 것: H-Q1 같은 거래의 상태가 바뀔 때마다(확인 수만 바뀔 때도) `lastUpdated`가 커지는가, H-Q2 `COMPLETED` 뒤 그대로인가(r1·r2·r3), H-Q3 웹훅 `data.lastUpdated`가 그 상태의 단건 조회 값과 같은가, H-Q4 재전송된 알림의 `data`·알림 id·`createdAt`이 원래 전달과 같은가, H-Q5 목록 조회의 `lastUpdated`가 단건 조회와 같은가.
- 보내는 요청: 웹훅 준비(주소만 받으면 이 실행이 `transaction.created`·`transaction.status.updated`로 만들고 끝에 지운다 — 실패해도. id도 받으면 사용자가 콘솔에서 만든 웹훅을 쓰되 그 웹훅의 주소가 받은 주소와 같고 `ENABLED`이며 두 거래 이벤트를 구독할 때만 쓴다 — 아니면 송금 전에 멈춘다. 만들기가 403이면 송금 전에 멈추고 콘솔 경로(같은 주소·두 이벤트·켜짐)를 안내한다) → 1분 대기 → C의 출발 vault에서 F의 vault(`FB_DEST_VAULT_ID`, `bcm-ct-` 이름의 시험 vault이고 USDC 자산 wallet이 있어야 한다)로 USDC 1건 → 2초마다 단건 조회(종료 뒤 2분까지) → r1(종료 확인 시점) → 재전송 1(종료 + 6분, resource ID별, `excludeStatuses` 빈 배열 — 없으면 `COMPLETED` 알림이 빠진다) → r2(재전송 1 + 5분) → 재전송 2(재전송 1 + 6분 — 같은 리소스는 5분 간격) → r3(종료 + 30분). r은 단건 조회·목적지 vault 목록 조회·그 웹훅의 알림 목록(거래 id로 거름).
- 웹훅 주소는 경로에 토큰이 있어 비밀이다. 주소 계약: https(벤더의 웹훅 생성 조건), 그리고 이 시험의 가림을 위한 제한 — 토큰은 경로 마지막 구간이고 16자 이상이며 `A-Z a-z 0-9 _ -`만 쓴다(퍼센트 인코딩한 토큰은 받지 않는다), 사용자 정보·쿼리·조각 없음 — 아니면(또는 주소가 없으면) 어떤 호출보다 먼저 멈춘다.
  모든 기록(요청·응답 본문·호출 메타·요약·manifest)에서 주소·경로·토큰을 문자 그대로·`/` 이스케이프·퍼센트 인코딩 표현으로 가리고, JSON이면 해석한 값(유니코드 이스케이프 등)에 남은 것도 트리에서 바꿔 다시 쓴다(그 기록은 원문 바이트가 아니게 됨 — manifest에 표시). 끝까지 남으면 그 기록 전체를 버린다.
- 정리: 이 실행이 만든 웹훅은 생성 응답의 id를 꺼내는 즉시 정리 대상이다(기록이 실패해도 지운다). 생성 결과를 모르면(전송 실패·시간 초과) 송금하지 않고 수동 확인(설명 `bcmcth{run}` — 영문·숫자만, Fireblocks가 `-`를 "special characters"로 거절했다: 2026-10-10 실행)을 남긴다. 삭제는 인터럽트 중에도 시도하고, 실패·불명이면 수동 정리 필요와 함께 미완료다. 사용자가 만든 웹훅은 지우지 않는다.
- 수집: 인증·권한·한도(401·403·429)는 전체 중단. 그 밖의 필수 조회 실패(단건·목록·알림 목록·조회 중 오류), 알림 목록의 반복 커서·페이지 한도, 목록의 다음 페이지(첫 페이지만 본다)는 관찰을 이어 가되 끝에 `complete: false`(미완료)다. 차례·재전송마다 계획 시각과 실제 시각을 남긴다.
- 남기는 것: `h-summary.json`(상태 타임라인 — 상태·하위 상태·확인 수·`lastUpdated`·`createdAt`·처음 본 시각, 조회별 `lastUpdated`, 알림 목록 요약 — id·종류·상태·`createdAt`·`updatedAt`, 재전송 요청이 모든 상태를 포함했는지), `manifest.json`(거래·vault·웹훅 id, 사건 이름, 삭제 결과), 원본 호출 기록. 판정은 하지 않는다. 받은 웹훅 본문은 사용자 Worker 저장본을 vendor-qa가 받아 H-Q3·H-Q4·JWKS 서명을 대조한다.
- 근거: FB-TX-01·FB-TX-02·FB-TX-03·FB-TX-04, FB-WH-04(resource ID별 재전송)·FB-WH-05(알림 객체·재전송 5분 간격)·FB-WH-07(웹훅 관리 API — 만들기·조회·지우기, 알림 목록, `excludeStatuses`의 기본값과 빈 배열의 뜻).
- 비용·시간: USDC 0.01 + 가스. 대기는 구독 1분 + 종료까지(최대 30분) + 종료 뒤 30분이라 약 35~61분이고, 호출 지연이 더해진다(2초 조회는 응답 뒤 2초를 기다린다). 실행: `./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksLastUpdatedObservationTest*'`.

### I. 소수 18자리 금액(선택한 토큰 — KRWK 또는 KBKRW)이 `amountInfo`에 잘림 없이 실리는가 (사용자 결정 2026-10-11 — 금액 관문 근거)
- 알아낼 것: I-Q1 출발 쪽 거래의 `amountInfo`(amount·requestedAmount·netAmount·amountUSD) 문자열이 보낸 금액 문자열과 같은가, I-Q2 목적지 쪽(주소로 보내 생기는 `source.type` UNKNOWN 거래 — 묶음 D)의 같은 필드가 같은가(단건·목적지 목록), I-Q3 웹훅 id가 있으면 두 거래의 알림 목록. 웹훅 원문의 `data.amountInfo`와 영수증 Transfer 값(10^18 단위) 대조는 vendor-qa가 Worker 저장본·공개 RPC로 한다.
- 보내는 요청: 출발 vault의 그 토큰 잔액 읽기(available이 금액보다 작거나 읽지 못하면 보내지 않고 멈춘다) → 출발 vault에서 목적지 시험 vault(`FB_DEST_VAULT_ID`, `bcm-ct-` 이름, 출발이 아님)의 Ethereum Sepolia EVM 주소(USDC 자산 wallet 주소)로 그 토큰 1건(ONE_TIME_ADDRESS) → 2초마다 출발 거래 단건 조회(종료까지, 최대 30분) → 30초마다 목적지 vault 목록(첫 페이지)에서 같은 txHash·다른 id의 거래를 찾음(최대 10분) → 그 거래 단건 조회 → 웹훅 id가 있으면 두 거래의 알림 목록.
- 토큰: `FIREBLOCKS_I_ASSET` — `KRWK`(기본, 카탈로그 자산) 또는 `KBKRW`(사용자가 넣은 Fireblocks 시험 자산 `KBKRW_ETH_TEST5_6KCC` — 2026-10-11 읽기: Ethereum Sepolia, ERC20, decimals 18, 컨트랙트 `0xe64B8b9be27a2DcEF434932d4e7065EB3E098f47`, 운영 카탈로그 자산 아님, 사용자 결정 2026-10-11). 그 밖은 어떤 호출보다 먼저 멈춘다. 두 토큰 모두 묶음 I 목록에 있고 기동 확인으로 벤더의 컨트랙트·자릿수와 대조한다.
- 금액: 기본 `0.123456789012345678`(소수 18자리, 끝자리 0 아님 — 잘림·반올림이 보이게, 설정 `FIREBLOCKS_I_KRWK_AMOUNT`). 평범한 양수 소수이고 소수 자릿수가 고른 토큰의 자릿수 이하(KRWK 18 — FB-ASSET-06, KBKRW 18)가 아니면 어떤 호출보다 먼저 멈춘다.
- 결과 불명: 송금이 5xx·형식 틀림이면 다시 보내지 않고 externalTxId로 한 번 찾는다 — 없으면 미완료(사람이 확인). 4xx는 실패.
- 자산: 묶음 I 전용 목록(Ethereum Sepolia native·USDC·KRWK·KBKRW — 시험 키트 `GROUP_I`)으로 기동 확인·자산 계획·허용 id 검사를 한다(자금 이동 실호출의 기본 목록 M1은 넓히지 않는다). 확인이 통과하지 않거나 고른 토큰·USDC가 계획에 없으면 보내기 전에 멈춘다.
- 수집: 인증·권한·한도(401·403·429)는 전체 중단. 그 밖의 필수 조회 실패, 출발이 `COMPLETED`가 아니거나 txHash가 없어 목적지를 찾지 못함, 목적지 쪽 거래를 찾지 못함·단건 형식 틀림, 목록 다음 페이지, 알림 목록 잘못된 커서(숫자·객체·빈 문자열)·반복 커서·페이지 한도, 출발 거래 미종료는 이어 가되 끝에 `complete: false`. 관찰 창(출발 30분·목적지 10분)은 호출 직전과 반환 직후에 본다 — 창 밖에서 새로 조회하지 않고, 창을 넘겨 돌아온 응답은 기록만 하고 완료로 쓰지 않는다.
- 남기는 것: `i-summary.json`(출발 거래 상태 타임라인, 출발·목적지 단건·목록의 amountInfo 네 필드 문자열 그대로와 요청 금액 문자열과 같은지, 알림 목록 요약), `manifest.json`(자산 id·vault id·목적지 주소·웹훅 id·complete·gaps), 원본 호출 기록. 판정은 하지 않는다.
- 근거: FB-TX-02·FB-TX-03·FB-TX-04·FB-TX-14·FB-TX-18(금액 필드), FB-VAULT-04·FB-VAULT-06(주소·잔액), FB-ASSET-06(KRWK 자릿수), FB-IDEMP-02(externalTxId 조회), FB-WH-07(알림 목록).
- 비용·시간: 선택한 토큰(KRWK 또는 KBKRW) 소량(기본 약 0.12) + Sepolia 가스. 약 5~40분. 실행: `./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksAmountObservationTest*'` — 구현 `FireblocksAmountObservationTest`(준비)·`FbAmountRun`(흐름)·`FbAmountRunTest`(네트워크 없는 시험).

### J. 한 거래 안에 같은 vault로 가는 입금이 여럿일 때 Fireblocks가 어떻게 보여 주는가 (사용자 요청 2026-10-11 — 실행은 사용자 지시 때)
- 알아낼 것: J-Q1 한 거래(J2 — Multicall3로 묶은 USDC `transferFrom` 세 번: vault X에 둘, vault Y에 하나)에 Fireblocks가 목적지 쪽 거래를 vault마다 몇 개 만드는가, 그 거래의 `destinations`·`networkRecords`가 채워지는가(몇 개·무엇으로), J-Q2 목적지 쪽 거래의 `blockchainIndex`(·`index`)가 영수증 로그의 `logIndex`와 어떻게 대응하는가와 `amountInfo` 값(이동 하나의 금액인가 합인가), J-Q3 알림 목록(웹훅 id가 있을 때)의 시각·상태, J-Q4 vault별 거래 목록에 어떻게 보이는가(r1·r2·r3 사이에 바뀌는가). 대조군: 같은 Dfns 지갑에서 X로 보낸 평범한 이동 하나(J1).
- 보내는 쪽: 묶음 G의 Dfns SaaS sandbox 지갑(`DFNS_SENDER_WALLET_ID`) — Fireblocks 출발 vault는 쓰지 않는다(밖에서 들어오는 입금을 보려고). 흐름과 안전 장치는 묶음 G와 같다([dfns-direct-test-2026-10-10-g.md](../vendor/questions/dfns-direct-test-2026-10-10-g.md)):
  공개 RPC가 Sepolia인지·Multicall3 코드가 있는지 → 보내는 지갑(EthereumSepolia·Active·주소) → 잔액(ETH ≥ 지금 가스 가격 × 600,000, USDC ≥ 0.04 — 모자라면 아무것도 보내지 않는다) → J1(Transfer Asset, X로 0.01) → approve(Multicall3에 USDC **정확히 0.03**) → `eth_call` 흉내(되돌려지면 J2를 보내지 않는다) → J2(Sign and Broadcast, `aggregate3`: X 0.01·X 0.01·Y 0.01).
  쓰기는 한 번씩만 — 결과 불명·실패면 다시 보내지 않고 그 뒤 쓰기도 하지 않는다(미완료). approve 뒤 J2가 성공하지 않으면 허용량이 남을 수 있다고 manifest(`allowanceMayRemain`)·화면에 알린다.
- 받는 쪽: X = `FB_DEST_VAULT_ID`(묶음 H·I의 목적지 vault), Y = `FB_J_SECOND_VAULT_ID` — 둘 다 `bcm-ct-` 이름의 시험 vault이고 출발 vault(`bcm-ct-source-`)가 아니며 서로 다르다. 받는 주소는 각 vault의 Ethereum Sepolia USDC 주소. USDC 자산 id는 운영 기동 확인으로 확정하고, 그 컨트랙트가 보내는 쪽 USDC(Circle Sepolia)와 같아야 한다 — 아니면 보내기 전에 멈춘다. Fireblocks에는 쓰지 않는다(웹훅도 만들지 않는다 — id만 받는다).
- 관찰: J2 영수증이 성공으로 보인 직후 r1, r1 + 5분 r2, r1 + 30분 r3. 차례마다 vault별 거래 목록(목적지 vault, 시작 5분 전부터 지금 + 1분, 페이지 끝까지 — 최대 20쪽), 거기서 J1·J2 txHash의 거래마다 단건 조회, 웹훅 id(`FIREBLOCKS_WEBHOOK_ID`)가 있으면 그 거래의 알림 목록. 영수증(J1·J2)은 공개 Sepolia RPC 원문으로 남긴다(이동마다 `logIndex`·받는 쪽·금액).
- 비밀 가림: 묶음 G·H와 같다 — 이 실행의 두 벤더 비밀(Dfns 토큰, RPC 주소의 키 조각, Fireblocks API 키와 비밀 키)을 모든 원문·manifest·요약·화면·예외에서 `[redacted]`로 바꾼다 — 응답에 되돌아온 경우도 마지막 저장 경계에서 걸린다. Fireblocks 호출 기록은 응답 본문과 메서드·경로·상태·다음 쪽 커서만 남긴다. 웹훅 주소는 쓰지 않는다.
- 수집·분류: 묶음 G·I와 같다 — Dfns·RPC 쪽 오류는 G처럼 멈춘다. 쓰기 관찰 기한(15분)은 영수증 조회를 시작하기 전과 **돌아온 뒤**에 본다 — 기한 뒤에 돌아온 영수증은 쓰지 않고 다음 쓰기로 넘어가지 않는다(미완료). Fireblocks 401·403·429는 전체 중단, 그 밖의 Fireblocks 읽기 실패(호출 예외 — 종류만 남김, 2xx가 아닌 응답, 읽을 수 없는 JSON)·빈 커서(다음 쪽 헤더가 빈 값 — 헤더가 없을 때만 끝)·반복 커서·페이지 한도는 이어 가되 끝에 미완료(`gaps`). J1·J2를 Fireblocks가 보여 주지 않는 것은 관찰이지 미완료가 아니다.
- 남기는 것: `j-summary.json`(주소·txHash를 이름표 sender·X·Y·J1·J2로 바꾼 요약 — 영수증 이동, 차례별·vault별 J1·J2 거래의 목록 값과 단건 값: id·상태·하위 상태·`blockchainIndex`·`index`·`amountInfo` 네 필드·source·destination·`destinations`·`networkRecords`(있는지·개수·원문)·확인 수·`createdAt`·`lastUpdated`, 알림 요약 — id·종류·상태·`createdAt`·`updatedAt`), `manifest.json`(지갑·vault id·주소·txHash·complete·gaps — 커밋하지 않는 빌드 산출물), 원본 호출 기록. 판정은 하지 않는다 — 대조는 vendor-qa가 한다.
- 근거: 보내는 쪽은 묶음 G와 같다(DFNS-TX-03·DFNS-TX-01·DFNS-HIST-03·CIRCLE-USDC-01·ETH-RPC-02·ETH-RPC-03 — Sign and Broadcast·Multicall3은 등록 근거가 없어 시험 도구로만). 받는 쪽 FB-TX-02(목록)·FB-TX-04(응답 필드)·FB-TX-10(`index`·`blockchainIndex`)·FB-TX-14(`amountInfo`)·FB-TX-15(`destinations`·`networkRecords`)·FB-VAULT-04(주소)·FB-WH-07(알림 목록).
- 비용·시간: 테스트넷 USDC 0.04 + Sepolia 가스(거래 셋). 약 35~50분. 두 벤더 자격 증명이 다 필요하다(env/dfns.env + env/fireblocks.env, `SEPOLIA_RPC_URL`). 실행: `./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksMultiDepositObservationTest*'` — 구현 `FireblocksMultiDepositObservationTest`(준비)·`FbMultiDepositRun`(흐름)·`FbMultiDepositRunTest`(네트워크 없는 시험)·`DfnsSaasSender`(`provider.dfns` — Dfns SDK 쓰기, SDK 타입은 그 패키지 안에만).

### K. 바깥에서 들어온 Dfns 입금에 입금중 웹훅이 오는가 (사용자 요청 2026-10-11 — 실행은 사용자 지시 때)
- 알아낼 것: K-Q1 출발지가 Dfns 조직 밖(Fireblocks)인 USDC 입금에 Dfns가 입금중 웹훅 `wallet.blockchain_event.transfer.included`(사건 status `Included`)를 보내는가 — 묶음 G 실행 4(같은 조직 지갑끼리 이동)에서는 모든 사건을 구독한 사용자 웹훅에 0건이었다. K-Q2 그 사건과 확정 사건(`wallet.blockchainevent.detected`)의 시각·status·`index`·`blockNumber`, K-Q3 Wallet History에 보이는 모습(r1·r2·r3). Dfns 문서의 지원 네트워크 표는 Ethereum·Base의 조기 감지(Early detection)를 지원하지 않는다고 적는다([Networks](https://docs.dfns.co/networks)) — 이 시험은 그것을 실제로 본다. 대조군은 두지 않는다.
- 보내는 쪽: 출발 vault(`FIREBLOCKS_SOURCE_VAULT_ID`, `bcm-ct-source-` — 묶음 C·I와 같다)에서 Dfns 지갑 A(`DFNS_RECEIVER_A_WALLET_ID` — 묶음 G의 A)의 EthereumSepolia 주소로 USDC 0.01 한 건(ONE_TIME_ADDRESS, `externalTxId` `bcm-ct-k-…`). USDC 자산 id는 운영 기동 확인으로 확정하고, 그 컨트랙트가 Circle Sepolia USDC여야 한다.
- 보내기 전(아니면 아무것도 보내지 않는다): 공개 RPC가 Sepolia인지, Dfns 사용자 웹훅(`DFNS_WEBHOOK_ID`·`DFNS_WEBHOOK_URL` — 묶음 G 사용자 웹훅 모드와 같은 확인: 주소가 정확히 같음·`Enabled`·구독에 detected와 transfer.included 또는 `*`), 지갑 A가 EthereumSepolia·Active이고 주소가 있는지, 출발 vault USDC available ≥ 0.01. Dfns에는 쓰지 않는다(웹훅을 만들거나 지우지 않는다).
- 결과 불명: 송금이 5xx·형식 틀림이거나 **호출이 예외로 끝나면**(시간 초과·응답 없음·전송 예외·원문 짝짓기 실패) 다시 보내지 않고 `externalTxId`로 한 번 찾는다(없거나 그 조회도 실패하면 미완료 — manifest `sendOutcomeUnknown`, 사람이 확인). 4xx는 실패, 401·403·429는 전체 중단(이 경로로 우회하지 않는다), 인터럽트는 표시를 지키고 멈춘다.
- 관찰: 출발 거래를 종료까지 2초마다(최대 30분) → 영수증(공개 RPC)이 성공으로 보일 때까지 5초마다(최대 15분, 원문 저장 — Transfer 로그의 `logIndex`·받는 쪽·금액) → 그 직후 r1, r1 + 5분 r2, r1 + 15분 r3에 지갑 A의 Wallet History(Erc20Transfer, 페이지 끝까지)와 그 웹훅의 사건 목록(List Webhook Events, 페이지 끝까지). 시작한 차례의 페이지 수집은 다음 예정 시각을 넘길 수 있다 — 넘긴 차례는 건너뛰지 않고 늦게 읽되 차례마다 예정 시각·실제 시작·끝 시각과 `late`(예정보다 1분 넘게 늦음)를 남긴다. 영수증 요약의 시각은 BCM이 성공 영수증을 읽은 시각(`receiptSeenAt` — 채굴 시각이 아니다)과, 영수증 로그에 있으면 블록 시각(`blockTimestamp`)을 따로 적는다.
- 비밀 가림: 묶음 G·J와 같다 — 두 벤더 비밀(Dfns 토큰, Fireblocks API 키·비밀 키), RPC 주소의 키 조각, 웹훅 주소(경로 토큰)를 모든 원문·manifest·요약·화면·예외에서 `[redacted]`로 바꾼다. Get Webhook 원문의 주소 필드는 같은지 여부로 바꿔 남긴다.
- 수집·분류: Fireblocks 401·403·429는 전체 중단. 출발이 `COMPLETED`가 아니거나 txHash가 없으면 Dfns 쪽을 보지 않고 미완료, 영수증이 되돌려졌거나 15분 안에 보이지 않으면 미완료. Dfns·RPC 읽기 오류는 묶음 G처럼 멈춘다. 입금중 사건이 오지 않는 것은 관찰이지 미완료가 아니다(수 0).
- 남기는 것: `k-summary.json`(주소·txHash를 이름표 A·K로 바꾼 요약 — 출발 거래 상태 타임라인, 영수증 블록·이동, 차례별 Wallet History 행과 웹훅 사건 행, `includedCount`·`included`·`detectedCount`·`detected` — 사건 시각(봉투 `date`)·status·`index`·`blockNumber`·`timestamp`·전달 상태), `manifest.json`(지갑·vault id·주소·txHash·웹훅 id와 확인 결과·complete·gaps — 커밋하지 않는 빌드 산출물), 원본 호출 기록. 판정은 하지 않는다 — 대조는 vendor-qa가 한다.
- 근거: 보내는 쪽 FB-TX-01·FB-TX-03·FB-TX-04·FB-IDEMP-02·FB-VAULT-06·CIRCLE-USDC-01, 받는 쪽 DFNS-HIST-01·DFNS-HIST-03·DFNS-WH-09(사건 봉투 — Get Webhook·List Webhook Events는 등록 근거가 없어 시험 도구로만), 영수증 ETH-RPC-02·ETH-RPC-03.
- 비용·시간: 테스트넷 USDC 0.01 + Sepolia 가스(거래 하나). 약 20~50분(출발 거래 종료·영수증 대기 + 15분). 두 벤더 자격 증명이 다 필요하다(env/dfns.env + env/fireblocks.env, `SEPOLIA_RPC_URL`). 실행: `./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksEarlyDetectionObservationTest*'` — 구현 `FireblocksEarlyDetectionObservationTest`(준비)·`FbEarlyDetectionRun`(흐름)·`FbEarlyDetectionRunTest`(네트워크 없는 시험). 사용자 웹훅 확인은 묶음 G와 같은 함수(`DfnsMultiTransfer.userWebhook`)를 쓴다.

### L. native(Sepolia ETH) 입금에 두 벤더가 레그 번호를 주는가 (사용자 요청 2026-10-11 — 실행은 사용자 지시 때)
- 알아낼 것: L-Q1 들어온 native 이동에 Fireblocks 거래가 `blockchainIndex`·`index`를 싣는가, 값의 모양(최상위 이동과 내부 호출 이동), `networkRecords`·`amountInfo`. L-Q2 Dfns `NativeTransfer` 사건에 `index`가 있는가, 값과 `from`·`to`(공개 명세는 셋 다 선택 필드 — DFNS-HIST-01·DFNS-WH-09). L-Q3 같은 이동의 값이 목록·단건·웹훅에서, 그리고 r1·r2·r3 다시 읽기에서 같은가. L-Q4 한 거래 안의 내부 호출 이동 셋(같은 vault에 둘)을 두 벤더가 어떻게 나눠 보여 주는가. 결과는 native 격리 입금을 알리는 레그 키(사용자 결정 대기 — 선택지 (나))의 재료다.
- 보내는 쪽(쓰기 순서 L1 → L3 → L2, 각각 한 번만):
  - L1 — Dfns 보내는 지갑(`DFNS_SENDER_WALLET_ID`, 묶음 G·J)에서 Fireblocks 시험 vault X(`FB_DEST_VAULT_ID` — 준비가 확인한 `bcm-ct-` vault, 출발 vault 아님)의 Ethereum Sepolia ETH 주소로 Transfer Asset(`kind` `Native`) 0.00001 ETH(10^13 wei).
  - L3 — 같은 지갑의 Sign and Broadcast로 Multicall3 `aggregate3Value`를 부른다 — 한 거래에서 내부 호출로 X·X·A에 0.00001 ETH씩(거래 value 0.00003 ETH). 선택자 `0x174dea71`은 함수 서명의 keccak-256 앞 4바이트(묶음 J의 `aggregate3`와 같은 방법, 시험 벡터로 고정). 보내기 전에 같은 value로 `eth_call` 흉내를 내고 되돌려지면 보내지 않는다. `FB_L_SKIP_BATCH=true`면 L3를 하지 않는다.
  - L2 — Fireblocks 출발 vault(`FIREBLOCKS_SOURCE_VAULT_ID`, `bcm-ct-source-`)에서 Dfns 지갑 A(`DFNS_RECEIVER_A_WALLET_ID`)의 주소로 ETH 0.00001(ONE_TIME_ADDRESS, `externalTxId` `bcm-ct-l-…`, 묶음 K와 같은 방식). 자산 id는 운영 기동 확인으로 확정한 Ethereum Sepolia native(`ETH_TEST5` — FB-ASSET-02)만.
- 보내기 전(아니면 아무것도 보내지 않는다): 공개 RPC가 Sepolia인지, Multicall3 코드(L3를 할 때), Dfns 사용자 웹훅(묶음 K와 같은 확인), 보내는 지갑·A가 EthereumSepolia·Active이고 주소가 있는지, 보내는 쪽·X·A가 서로 다른 주소인지, 출발 vault ETH available ≥ 0.00001 + 수수료 여유(`FB_L_SOURCE_FEE_RESERVE` — 사용자가 정하는 ETH 값, 없거나 0 이하면 보내지 않는다. BCM은 Fireblocks 수수료를 미리 계산하지 않는다), Dfns 보내는 지갑 ETH ≥ 지금 가스 가격 × 600,000 + 보낼 ETH(L1 하나 + L3 셋).
- 결과 불명: Dfns 쓰기는 묶음 J와 같다(다시 보내지 않고 그 뒤 쓰기도 하지 않는다 — 미완료). Fireblocks 송금은 묶음 K와 같다(5xx·형식 틀림·예외면 `externalTxId`로 한 번 찾고, 4xx는 실패).
- 관찰: 거래마다 BCM이 성공 영수증을 처음 읽은 시각(`receiptSeenAt` — 채굴 시각이 아니다), 영수증과 최상위 거래(`eth_getTransactionByHash` — value·from·to), L3의 `debug_traceTransaction`(callTracer — 내부 호출마다 받는 쪽·value). 공개 RPC가 trace를 지원하지 않거나 오류면 **기록만** 한다(`available: false`·오류 code — 미완료가 아니다). r1은 **모든 송신·체인 확인(영수증·최상위 거래·trace) 뒤** 바로이고 r2·r3는 그로부터 5분·30분 뒤다 — L2가 오래 걸리면 L1·L3의 첫 조회는 그 영수증을 본 지 한참 뒤가 된다(거래별 `receiptSeenAt`과 비교해 읽는다). 시작한 차례의 수집이 다음 예정 시각을 넘기면 건너뛰지 않고 늦게 읽되 차례마다 `scheduledAt`·`at`·`finishedAt`과 `late`(예정보다 1분 넘게 늦음)를 남긴다(묶음 K와 같다). 차례마다 Fireblocks X의 거래 목록(L1·L3 txHash, 페이지 끝까지)·단건·알림 목록(`FIREBLOCKS_WEBHOOK_ID`가 있으면), 출발 거래(L2) 단건, Dfns A와 보내는 지갑의 Wallet History(`kind=NativeTransfer`, 페이지 끝까지)와 사용자 웹훅의 사건 목록.
- 비밀 가림·수집·분류: 두 벤더 비밀·RPC 키 조각·웹훅 주소는 `[redacted]` — 가림은 묶음 H와 같은 경계(`FbLastUpdated.redact` — 문자 그대로·`\/`·퍼센트 인코딩, JSON이면 `\uXXXX` 등 이스케이프를 푼 값까지, 그래도 남으면 그 기록 전체를 버림)로 원문·manifest·요약·화면·예외에 적용한다. 해석한 값에서 가리느라 다시 쓴 기록은 manifest 호출 줄에 `reserialized: true`(원문 바이트가 아님)로 표시한다. Fireblocks 401·403·429는 전체 중단, 그 밖의 Fireblocks 읽기 실패는 이어 가되 미완료(`gaps`), Dfns·RPC 읽기 오류는 멈춘다. 레그 번호가 없거나 사건이 오지 않는 것은 관찰이지 미완료가 아니다.
- 남기는 것: `l-summary.json`(주소·txHash를 이름표 sender·X·A·source·multicall3, L1·L2·L3로 바꾼 요약 — `transactions`(블록·상태·로그 수·최상위 value·from·to), `l3Trace`, 차례별 `fireblocksX`(목록·단건·알림 — 묶음 J와 같은 필드), `fireblocksL2Source`, `dfnsHistory`(A·sender — `index`와 `indexPresent`·`from`·`to`), `dfnsWebhook`), `manifest.json`, 원본 호출 기록. 판정은 하지 않는다 — 대조는 vendor-qa가 한다.
- 근거: 보내는 쪽 DFNS-TX-03·DFNS-ASSET-01·DFNS-TX-01·DFNS-HIST-03, FB-TX-01·FB-TX-03·FB-TX-04·FB-IDEMP-02·FB-VAULT-06·FB-ASSET-02, 받는 쪽 FB-TX-02·FB-TX-10·FB-TX-14·FB-TX-15·FB-WH-07, DFNS-HIST-01·DFNS-WH-09·DFNS-WH-12(List Webhook Events — 쿼리·응답 모양, 여기서는 관찰 도구로 쓴다), 영수증 ETH-RPC-02·ETH-RPC-03. Sign and Broadcast·Multicall3(`aggregate3Value`)·`eth_getTransactionByHash`·`debug_traceTransaction`·Get Webhook은 등록 근거가 없어 시험 도구로만 쓰고 그 응답으로 판정하지 않는다.
- 남는 위험: Sign and Broadcast의 `transaction.value`를 10진 wei 문자열로 보낸다(묶음 J는 `"0"`만 보냈다) — Dfns가 다르게 읽으면 Multicall3가 value 불일치로 되돌리고 가스만 쓴다(L3 미완료, L2는 보내지 않는다). Fireblocks 시험 vault X가 내부 호출로 들어온 ETH를 거래로 만드는지는 이 시험이 보는 것이다.
- 비용·시간: Sepolia ETH 0.00005(Dfns 0.00004 + Fireblocks 0.00001) + 가스·수수료(거래 셋). 출발 vault에는 0.00001 + 수수료 여유가 있어야 한다. 여유는 보내기 전의 확인일 뿐이라 실제 수수료가 더 크면 L1·L3가 나간 뒤 L2가 거절될 수 있다(manifest `feeRisk`). 약 40~70분(쓰기·영수증 대기 + 30분). 두 벤더 자격 증명이 다 필요하다(env/dfns.env + env/fireblocks.env, `SEPOLIA_RPC_URL`, `FB_L_SOURCE_FEE_RESERVE`). 실행: `./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksNativeDepositObservationTest*'` — 구현 `FireblocksNativeDepositObservationTest`(준비)·`FbNativeDepositRun`(흐름)·`FbNativeDepositRunTest`(네트워크 없는 시험). 보내는 쪽은 묶음 J의 `DfnsSaasSender`를 쓴다.

### Q. `resend_by_query`의 시간 창 — 기준 시각·경계·작업 상태 (사용자 결정 2026-10-23 — FQ-21, 리뷰 834~851 이월 Minor)
- 알아낼 것: Q-Q1 `startTime`·`endTime`이 거르는 시각이 알림 `createdAt`·거래 `lastUpdated`·알림 `updatedAt`(재전송마다 바뀜 — FB-WH-10) 중 무엇인가, Q-Q2 시작·끝 경계를 포함하는가(시작=끝 요청의 응답도), Q-Q3 작업 상태 `COMPLETED`·`processed`·`total`이 받는 쪽이 늘 2xx일 때 무엇을 세는가, Q-Q4 첫 작업의 상태를 실행 끝(약 40분 뒤)에도 읽을 수 있는가.
- 대상: 콘솔 웹훅(`FIREBLOCKS_WEBHOOK_ID`·주소 — H와 같은 확인, 만들거나 지우지 않는다)의 최근 알림에서 거래 하나 — 알림이 둘 이상이고 모두 두 거래 이벤트·`COMPLETED`이며 가장 이른 `createdAt`이 지금−72시간+3시간 뒤(창이 최근 72시간 안 — FB-WH-08), 거래가 끝났고 `lastUpdated`가 있어야 한다. `FIREBLOCKS_Q_TX_ID`로 정할 수도 있다. 맞는 거래가 없으면 `FIREBLOCKS_Q_SEND=true`일 때만 H와 같은 준비로 USDC 0.01 1건을 보내고 알림이 다 올 때까지 기다린다(사용자 허락 2026-10-23 — 그 밖에는 송금 전에 멈춘다).
- 보내는 요청: 모두 `resourceId`로 그 거래만 거른다(다른 거래 알림을 다시 보내지 않게 — 운영은 `resourceId` 없이 창만 쓴다 — `resourceId`가 없을 때도 창의 뜻이 같은지는 이 시험이 보지 않는다). 상태 네 가지·두 거래 이벤트는 운영과 같다. 요청 사이 6분(같은 리소스 5분 간격 — FB-WH-05), 첫 요청은 마지막 알림 `createdAt` + 6분 뒤.
  ① 대조 — 모든 알림 `createdAt`을 1초 넓혀 감싼 창. ② 기준마다 한 시각만 감싼 창 [t−1, t+1] 셋 — 앞뒤 1ms 안에 다른 후보 시각이 없는 가장 늦은 시각(`updatedAt`은 보내기 직전 목록으로 다시 고른다), 없으면 건너뛴다. ③ ②에서 202가 **한 기준만**이면 그 기준으로 [t, t+1]·[t−1, t]·[t, t] 셋, 아니면 건너뛴다. 202마다 `Location`의 작업 상태를 5초마다 끝(`COMPLETED`·`FAILED`)까지(3분), 끝에 첫 작업을 한 번 더.
- 수집: 인증·권한·한도(401·403·429)는 전체 중단, 보낸 요청 본문에 `resourceId`가 그 거래가 아니면 실패. 5xx·`Location` 없음·작업 미종료·목록 실패는 이어 가되 미완료. 4xx(시작=끝 등)는 관찰이다.
- 남기는 것: `q-summary.json`(대상 거래·후보 사유, 요청마다 창·기준·시각·HTTP·`total`·작업 상태 줄(바뀔 때만)·보내기 전후 알림 목록 — id·종류·상태·`createdAt`·`updatedAt`), `manifest.json`, 원본 호출 기록(웹훅 주소를 가림 — H와 같은 규칙). 판정은 하지 않는다. 받은 본문(어느 알림이 몇 번 왔는지, `data.lastUpdated`)은 Worker 저장본으로 vendor-qa가 대조한다.
- 답하지 않는 것: 빈도·동시 작업 수 제한(정책 질문으로 남김), 받는 쪽이 실패할 때 `processed`·`COMPLETED`, 작업 보존 기간의 상한. 다른 알림의 `data.lastUpdated`는 목록에 없어 창을 고를 때 따지지 않는다(거래 마지막 값보다 앞선다고 봄 — 저장본으로 확인).
- 근거: FB-WH-05(재전송 간격)·FB-WH-07(웹훅 조회·알림 목록)·FB-WH-08(`resend_by_query`)·FB-WH-09(작업 상태)·FB-WH-10(재전송이 `updatedAt`만 바꿈), FB-TX-01·FB-TX-04, 보낼 때는 H의 근거.
- 비용·시간: 자금 없음(보낼 때만 USDC 0.01 + 가스). 요청 최대 7회 × 6분이라 약 40~45분(보내면 종료·정착 대기가 더해진다). 실행: `./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksResendQueryObservationTest*'`.

### 2단계 시험의 상태 파일 (D·E 공통)
- 위치: `build/` 밖의 설정 경로(`FIREBLOCKS_OBSERVATION_STATE_DIR`) — `clean`으로 사라지지 않게. 비밀은 담지 않는다(키·본문·id·주소는 비밀이 아니다).
- 내용: 형식 버전, 묶음·단계·run id, API 환경(FB-SDK-03 값)·workspace id(FB-WS-01), 네트워크·자산 id·contract, 출발 vault·**시험이 만든** 목적지 vault·주소, 정확한 요청 본문과 `Idempotency-Key`, 최초 요청 시각과 결과(거래 id·상태), 시험 사건(D).
- 재개 전 검증: 형식 버전, 현재 API 환경·workspace가 파일과 같은지, 목적지가 이 시험이 만든 vault인지(파일의 run id와 vault 이름), 자산이 testnet 목록에 있는지 — 하나라도 다르면 보내지 않고 실패.
- 쓰기: 단계마다 새 파일을 원자적으로 게시한다(임시 파일 → 이동). 이미 있는 파일은 고치지 않고, 재시도는 별도 시도 기록으로 남긴다.
  재개는 잠금 파일로 하나만 — 잠금이 있으면 동시 재개를 거절한다.
- 순서: 잠금 획득 → 시도 기록(시도 id·`Idempotency-Key`·본문·**전송 의도**)을 원자적으로 게시 → 전송 → 결과를 별도 파일로 게시 → 잠금 해제.
- 중단: 전송 의도는 있는데 결과가 없는 시도는 "결과 불명"으로 남기고 **자동으로 다시 보내지 않는다**(사용자가 확인한 뒤 새 시도로 진행).
  잠금이 남아 있으면(프로세스가 죽은 경우) 사용자가 확인하고 지우기 전에는 재개하지 않는다 — 구현 테스트로 확인한다.
- 비실호출 단위 테스트: 비정상 파일, 환경·workspace 불일치, 시험이 만들지 않은 목적지, 24시간 미경과, 동시 재개, 전송 뒤 기록 전 중단.

## 4. 구현 구조

- 클래스 — 묶음마다 하나(`@Tag("vendor")`, 따로 실행): `FireblocksCatalogObservationTest`(A), `FireblocksVaultObservationTest`(B), `FireblocksTransferObservationTest`(C·E), `FireblocksDepositObservationTest`(D), `FireblocksWebhookOrderObservationTest`(F), `FireblocksLastUpdatedObservationTest`(H — 흐름은 `FbLastUpdatedRun`, 네트워크 없는 시험 `FbLastUpdatedRunTest`), `FireblocksMultiDepositObservationTest`(J — 흐름 `FbMultiDepositRun`, 보내는 쪽 `DfnsSaasSender`는 `provider.dfns`에 둔다), `FireblocksEarlyDetectionObservationTest`(K — 흐름 `FbEarlyDetectionRun`, Dfns는 서명 없는 읽기만), `FireblocksNativeDepositObservationTest`(L — 흐름 `FbNativeDepositRun`, 보내는 쪽 `DfnsSaasSender`), `FireblocksResendQueryObservationTest`(Q — 흐름 `FbResendQueryRun`, 계산 `FbResendQuery`, 네트워크 없는 시험 `FbResendQueryRunTest`·`FbResendQueryTest`). 패키지 `provider.fireblocks`(test).
- **시험 전용 호출 도구** `FireblocksProbe`(test): SDK 클라이언트로 위 요청을 보낸다. 운영 `FireblocksGateway`·어댑터는 바꾸지 않는다. 기존 기동 확인(카탈로그 legacy id 확정)은 운영 경로(`FireblocksAssetCatalog`)를 그대로 쓴다.
  - **원본 응답**: SDK의 `ApiResponse.getData`(FB-SDK-05)는 역직렬화한 DTO라 다시 JSON으로 만들면 원문과 다를 수 있다(모르는 필드·null과 부재·숫자 표현). 그래서 **역직렬화 전 HTTP 본문**을 받는 방법을 쓴다 —
    SDK v34.0.0(v32.0.0에서 확인, ApiClient는 v34.0.0까지 같다)은 역직렬화 전에 부르는 비동기 응답 가로채기를 제공한다(FB-SDK-06 — API 객체를 처음 만들기 전에 설정한다). 제공하지 않으면 DTO를 다시 직렬화한 것을 **"정규화 SDK 관찰"**로 표시해 원본 증거와 구분한다.
  - 요청과 응답의 연결: 호출마다 요청(메서드·경로·`Idempotency-Key`·본문 해시)과 그 응답(상태 코드·헤더·본문)을 한 기록으로 묶는다 — 동시 전송(B③)에서도 섞이지 않게 호출 단위로 묶는다.
  - 비실호출 단위 테스트: 모르는 필드·null과 부재·큰 숫자·4xx 본문이 원문 그대로 남는지, 동시 호출의 요청·응답이 바르게 묶이는지.
- **공용 관찰 도구**: Dfns 입금 관찰의 `DfnsDeposit`(실행 디렉터리·manifest·비밀 없는 실패·JSON 구조 파싱)를 `provider.observation`(test) 공용 도구로 옮기고(TCK가 쓰는 `provider.contract`와 섞지 않는다), Dfns·Fireblocks 시험이 함께 쓴다. 기존 Dfns 테스트 동작은 바꾸지 않는다(같은 단위 테스트가 그대로 통과해야 한다).
- 결과 위치: `build/contract/fireblocks/<묶음>/<실행 시각>-<접미사>/` — 응답 기록 파일(원본 또는 정규화), 상태 기록(조회 시각열), `manifest.json`(묶음·조건·자산 id·vault id·거래 id·**수집 방식**(원본 HTTP / 정규화 SDK, 호출마다)·complete·failure, 비밀 없음). 원문 보존 테스트는 원본 방식에, 정규화 표시 테스트는 정규화 방식에 적용한다.
- 환경변수: 기존 `FIREBLOCKS_API_KEY`·`FIREBLOCKS_SECRET_KEY_PATH`·`FIREBLOCKS_ENVIRONMENT`에 C·D·E용 `FIREBLOCKS_SOURCE_VAULT_ID`, E·D용 상태 파일 경로 `FIREBLOCKS_OBSERVATION_STATE_DIR`. 값은 manifest에 쓰지 않는다(vault id는 쓴다 — 비밀이 아니다).
- 비실호출 단위 테스트: 판정 분류(건수·종결 여부·감지 여부)·안전 조건(testnet 밖 자산 id 거절)·상태 파일 읽기/쓰기·비밀 없는 실패를 흉내 응답으로 고정한다.

## 5. 근거

- 쓰는 등록 근거: FB-SDK-01·FB-SDK-03(SDK·환경), FB-ASSET-02·FB-ASSET-03·FB-ASSET-04(자산), CIRCLE-USDC-01(contract), FB-VAULT-01·FB-VAULT-02·FB-VAULT-04·FB-SDK-04(vault·자산 wallet 요청과 응답 모델), FB-SDK-05(응답 래퍼 — 상태 코드·헤더·역직렬화한 본문, 원본이 아니다 — 4절), FB-IDEMP-01·FB-IDEMP-02·FB-IDEMP-03(멱등), FB-TX-01·FB-TX-02(거래 상태·목록).
- **구현 착수 전에 등록이 필요했던 사실**(SDK v32.0.0 원문 대조 → 사용자 승인 — FB-SDK-06·FB-TX-03·FB-TX-04·FB-VAULT-06로 등록, 7절): 거래 생성 요청의 필드(출발·목적지 vault, 자산 id, 금액, `externalTxId`)와 응답, 거래 응답의 `numOfConfirmations`·`subStatus`·txHash, vault 계정의 자산 목록·잔액 조회, **역직렬화 전 HTTP 응답을 받는 SDK 방법**(4절 — 없으면 정규화 관찰로 표시). 위 ID의 소스 사실 범위에서 구현한다 — 동작 보장이나 그 밖의 필드가 필요하면 따로 등록한다.

## 6. 실행과 결과 반영

- 실행은 사용자 지시로 묶음마다 한다(`./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksCatalogObservationTest*'` 등). 실행 전에 그 묶음의 쓰기·자금·남는 리소스를 안내한다.
- 결과는 구현 세션이 정리해 관찰 파일로 vendor-qa에 넘긴다 → 문의 원장의 "직접 시험" 줄과 질문을 다듬는다(보낼지는 사용자 결정).
- 설계 근거로 채택할 관찰은 manifest와 응답 기록(원본 또는 명시된 정규화 관찰 — 수집 방식을 함께 적는다)을 출처로 evidence 등록안을 만들어 사용자 승인을 받는다(1절).

## 7. 정한 것 (사용자 결정 2026-10-06)

- C·D의 출발 vault: **시험이 만들고 사용자가 충전한다** — 준비 단계가 전용 vault(`bcm-ct-source-…`)와 ETH·USDC 자산 wallet을 만들고 주소를 알려 주면 사용자가 faucet으로 충전한다. 그 vault id를 `FIREBLOCKS_SOURCE_VAULT_ID`로 넘긴다.
- 기본값: 금액 ETH 0.0001·USDC 0.01, 거래 관찰 제한 30분, D 관찰 창 60분·주기 1분(모두 설정으로 바꿀 수 있고 manifest에 남긴다).
- FQ-12의 실패 거래: 출발 vault **잔액보다 큰 금액**으로 만들어 본다 — 만들어지지 않으면 "조건 미성립"으로 남긴다.
- 근거(5절의 등록 필요 사실): FB-SDK-06(원본 응답 — 비동기 응답 가로채기)·FB-TX-03(거래 생성·조회)·FB-TX-04(거래 응답 필드)·FB-VAULT-06(vault 자산 잔액)로 등록(사용자 승인 2026-10-06).
