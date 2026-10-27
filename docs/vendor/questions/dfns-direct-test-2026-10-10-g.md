# 기록 — Dfns 직접 시험 묶음 G: 한 거래 안 여러 USDC 이동의 `index`와 웹훅 (DQ-09·DQ-16, 2026-10-10)

> M2 입금 식별(DQ-09 ②: 한 거래 안의 같은 지갑·방향·자산·금액 이동을 무엇으로 구별하는가)을 묻기 전에 보려고 impl이 만든 계약 시험 `DfnsMultiTransferObservationTest`(묶음 G)를 같은 날 세 번 실행했다. 모두 완료(complete true, 기대한 입금이 모두 Confirmed로 보임).
> - 실행 1: 2026-10-10 01:25:12Z~01:57:27Z, 웹훅 없음. 원 기록 `20261010T012512Z-469fabdd/`.
> - 실행 2: 02:26:53Z~02:58:44Z, 웹훅 없음(웹훅 주소를 빠뜨린 실행). 원 기록 `20261010T022653Z-2c7700b8/`.
> - 실행 3: 03:03:06Z~03:35:02Z, 웹훅 켬. 원 기록 `20261010T030306Z-588c7a7a/`.
> - 실행 4(2026-10-11 추가): 06:05:01Z~06:36:45Z, 사용자가 Dfns 대시보드에 직접 등록한 웹훅(구독 `*` — 모든 이벤트, Enabled, 시험이 만들거나 지우지 않음) 사용. 원 기록 `20261011T060501Z-904b84c6/`(Worker 저장본 `webhook-dump.json` 포함). 목적: 입금중 웹훅 `wallet.blockchain_event.transfer.included`가 Ethereum Sepolia에서 오는지.
> 환경: Dfns **SaaS sandbox**, `EthereumSepolia`, USDC(0.01씩). 온프렘 release에서 같은지는 확인하지 않았다. 받는 지갑 A·B는 네 실행 모두 같은 지갑(같은 날 앞선 실행 — 잔액 부족으로 송금 없이 멈춤 — 에서 만든 것)이다.
> 관찰은 이 sandbox·이 시점의 4회 실행(실행 1~3: 2026-10-10, 실행 4: 2026-10-11)이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록 위치: 메인 작업 트리 `bcm-provider/build/contract/dfns-g/` 아래 위 네 폴더(manifest.json·g-summary.json·원 응답, 실행 3·4는 Worker 저장본 `webhook-dump.json`까지 — 빌드 산출물, 커밋하지 않음). vendor-qa가 g-summary가 아니라 원 응답(지갑 이력·영수증·웹훅 사건 목록·Worker 저장본)을 직접 읽어 아래 값을 대조했다. 지갑 id·주소·txHash·웹훅 주소는 옮기지 않았다.
> 근거: DFNS-HIST-04(R2, 보조 R1·R3·R4·R5)·DFNS-WH-07(R6, 보조 R7·R8·C7·C8·C9)·DFNS-WH-08(R9, 보조 C10)로 등록(실행 1~3 범위, kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가). 실행 4는 DFNS-WH-10(R10, 보조 C11)로 등록(kind direct-test — 같은 한계). 이 근거로 M2의 Dfns `index` 관문(벤더 문서·회신으로만 연다)을 열지 않는다.
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | (실행 1) Transfer Asset(SDK `wallets.transferAsset`, kind `Erc20`) — 보낸 지갑에서 A로 USDC 0.01 | Broadcasted, 영수증 status 0x1, 블록 11881224 |
| C2 | (실행 1) Sign and Broadcast(SDK `wallets.signAndBroadcastTransaction`, kind `Transaction`) 2회 — USDC `approve`(Multicall3, 0.03) 뒤 Multicall3 `aggregate3`로 `transferFrom` 3회(A 0.01, A 0.01, B 0.01). 보내기 전 `eth_call`로 흉내 실행 | 둘 다 Broadcasted, G2 영수증 status 0x1, 블록 11881226 |
| C3 | (실행 1) 공개 Sepolia RPC `eth_chainId`·`eth_getTransactionReceipt`(시험 안에서 조회) — C1(G1)·C2(G2) | chainId 0xaa36a7. G1 로그 1개, G2 로그 3개 — 모두 USDC Transfer, `removed` false, blockHash가 영수증과 같음 |
| C4 | (실행 1) `GET /wallets/{id}/history?kind=Erc20Transfer`(페이지 끝까지) — 보낸 지갑·A·B, r1(01:27:24Z, 기대 입금이 모두 Confirmed로 보인 때)·r2(r1+5분)·r3(r1+30분) | 모두 성공 응답 본문 수집(2xx, 정확한 상태 코드 미기록) |
| C5 | (실행 1) `GET /wallets/all/history`(List Org Wallet History, startTime·endTime, 페이지 끝까지) — r1·r2·r3 | 모두 성공 응답 본문 수집(2xx, 정확한 상태 코드 미기록) |
| C6 | (실행 2·3) C1~C5와 같은 순서·같은 금액. r1은 실행 2 02:28:42Z, 실행 3 03:04:57Z | 실행 2: G1 블록 11881532, G2 블록 11881534. 실행 3: G1 블록 11881713, G2 블록 11881715. 영수증 모두 status 0x1, G1 로그 1개·G2 로그 3개(모두 USDC Transfer, `removed` false) |
| C7 | (실행 3) 송금 전 Create Webhook — 수신 주소는 사용자 Cloudflare Worker(받은 헤더와 본문 원문 바이트를 그대로 저장), 사건 11종(`wallet.blockchainevent.detected`, `wallet.transfer.*` 5종, `wallet.transaction.*` 5종). 끝난 뒤 Delete Webhook | 생성됨, 삭제 요청·삭제 확인 모두 true. 서명 secret은 사용자 쪽 파일에만 저장 |
| C8 | (실행 3) List Webhook Events(그 웹훅의 사건 목록, Dfns 쪽 조회) — r1·r2·r3 | r1 12건, r2·r3 17건 — 모두 성공 응답 본문 수집(2xx, 정확한 상태 코드 미기록) |
| C9 | (실행 3, 시험 밖) Cloudflare 관리 API로 Worker 저장본을 내려받음(실행 뒤) | 17건 |
| C10 | (실행 3, 시험 밖) 사용자가 C9의 17건 서명을 secret 파일로 검증 — 받은 본문 원문 바이트로 HMAC-SHA256한 값과, 본문을 파싱해 공백 없이 다시 직렬화한 값 두 가지를 `X-DFNS-WEBHOOK-SIGNATURE`와 비교(결과는 건수만 출력) | 아래 R9 |
| C11 | (실행 4) C1·C2와 같은 송금 — G1 블록 11889803(영수증 로그 `blockTimestamp` 06:05:12Z, logIndex 108), G2 블록 11889805(06:05:36Z, logIndex 162·163·164). 시작 때 `GET /webhooks/{id}`로 사용자 웹훅 확인(status Enabled, events `["*"]`), List Webhook Events r1(06:06:41Z)·r2(06:11:41Z)·r3(06:36:41Z), 끝난 뒤 Worker 저장본 | 모두 성공 응답, 송금 status 0x1 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (실행 1) 영수증 Transfer 로그(블록 단위 logIndex): G1은 97(보낸 지갑→A). G2는 36(→A)·37(→A)·38(→B) — 세 로그의 금액은 모두 10000(최소 단위). |
| R2 | (실행 1) r1의 Wallet History(Erc20Transfer)에서 A는 3건 — G1 `index` "97", G2 "36"·"37"(같은 거래·같은 지갑·같은 방향·같은 금액 두 건이 서로 다른 index). B는 1건 — G2 "38". 보낸 지갑의 Out은 "97"·"36"·"37"·"38" 4건. 모든 항목의 `index`는 문자열이고 R1의 logIndex(10진)와 같았으며, `status` Confirmed, `blockNumber`는 영수증 블록 번호와 같았다. 결정적 이벤트 id 필드는 없었다. |
| R3 | (실행 1) r2·r3의 Wallet History는 세 지갑 모두 r1과 항목 수·`index`·`status`·`blockNumber`가 같았다. |
| R4 | (실행 1) List Org Wallet History(r1·r2·r3 모두)에는 우리 두 거래의 항목이 8건(A In 3, B In 1, 보낸 지갑 Out 4) 있었고 어느 항목에도 `index`·`status`·`blockNumber` 키가 없었다. 그 밖의 항목은 1건(보낸 지갑의 SepoliaETH 입금)이었다. |
| R5 | (실행 2·3) R1~R3과 같은 모습이었다. 영수증 logIndex는 실행 2가 G1 87(→A), G2 127(→A)·128(→A)·129(→B), 실행 3이 G1 57(→A), G2 84(→A)·85(→A)·86(→B). Wallet History의 `index`는 A·B·보낸 지갑 모두 각 logIndex(10진 문자열)와 같았고(같은 금액 두 건 127·128, 84·85가 서로 다름), `status` Confirmed, `blockNumber`는 영수증과 같았다. r1·r2·r3 세 조회의 값이 같았다. List Org Wallet History(r1·r2·r3 모두)의 우리 거래 항목 8건에는 `index`·`status`·`blockNumber`가 없었고, 그 밖의 항목은 0건이었다(실행 1은 1건 — R4). |
| R6 | (실행 3) Worker 저장본 17건: `wallet.transfer.*` 3건·`wallet.transaction.*` 6건·`wallet.blockchainevent.detected` 8건. detected 8건의 `data.blockchainEvent`는 G1 A In "57"·보낸 지갑 Out "57", G2 A In "84"·"85", B In "86", 보낸 지갑 Out "84"·"85"·"86" — `index`가 R5의 logIndex·Wallet History와 같았고 모두 `kind` Erc20Transfer, `status` Confirmed, `blockNumber`가 영수증과 같았다. 본문 최상위 키는 `id`·`kind`·`date`·`timestampSent`·`deliveryAttempt`·`data`였다. |
| R7 | (실행 3) 17건 모두 `deliveryAttempt` 1이었고 `retryOf`는 없었다. 같은 `id`가 두 번 온 것도, 같은 체인 이동(거래·지갑·방향·`index`)의 detected가 두 번 온 것도 없었다. C8 r3의 사건 목록 17건과 Worker 저장본 17건은 `id`가 모두 대응했고 `data`가 같았다. 목록의 전달 상태(`status`)는 모두 "200", `deliveryFailed`는 모두 false였다. |
| R8 | (실행 3) 도착 순서: G2의 보낸 지갑 Out은 "86"(03:04:54.732Z) → "84"(03:05:03.487Z) → "85"(03:05:24.092Z), 받는 쪽은 A "84"(03:05:03.482Z) → B "86"(03:05:44.851Z) → A "85"(03:05:44.868Z) 순서로 왔다. G2 detected 6건의 `date`는 03:04:54.6~03:04:54.9Z였고 도착은 그 뒤 약 0.1~50초였다. Wallet History는 r1(03:04:57Z)에 이미 8건 모두 Confirmed였고, C8 r1 사건 목록에는 detected가 3건만 있었다(r2·r3은 8건). |
| R9 | (실행 3) C10 결과: 17건 모두 원문 바이트 기준 일치, 재직렬화 기준도 17건 일치(둘 다 불일치 0). 17건 모두 원문과 재직렬화 결과가 바이트로 같았다. |
| R10 | (실행 4) Worker 저장본에 이 실행의 Dfns 전달은 17건 — `wallet.blockchainevent.detected` 8건(모두 status Confirmed), `wallet.transfer.*` 3건, `wallet.transaction.*` 6건. **`wallet.blockchain_event.transfer.included`는 0건**이었고, 사건 목록(C11 r1·r2·r3)의 included 사건 수도 모두 0이었다. detected 8건의 `index`는 영수증 logIndex(108·162·163·164)와 같았고, `timestamp`는 블록 시각과 같았다(06:05:12.000Z·06:05:36.000Z). detected는 블록 뒤 약 1분 8초~2분 33초에 Worker가 받았다. |

## 읽는 법

- R1·R2·R5: 한 거래(G2) 안에서 같은 지갑으로 같은 금액이 두 번 들어온 경우, Wallet History의 `index`가 둘을 구별했고 그 값은 체인의 블록 단위 log index였다(3회 실행 모두). 2026-10-01 관찰(webhooks.md DQ-09 — 로그 1개짜리 입금 1건, `index` "2" = logIndex 0x2)과 같은 방향이며, 이번에는 한 거래에 로그가 여럿이고 같은 금액이 겹친 경우까지 맞았다.
- R3·R5: 확정 관찰 시점·5분 뒤·30분 뒤 세 조회에서 `index`가 같은 값이었다(조회 사이를 연속으로 본 것은 아니다). reorg 때의 동작은 보지 않았다.
- R4·R5: 조직 단위 이력에는 `index`가 없어 이 목록만으로는 한 거래 안의 같은 금액 이동을 구별할 수 없다 — 대사에는 지갑별 Wallet History가 필요하다는 기존 판단(M2)과 맞는다.
- R6: 웹훅 `wallet.blockchainevent.detected` 본문의 `index`도 Wallet History·logIndex와 같았다(8/8, 1회 실행).
- R7: 이번 실행에서는 재전송·중복이 없었다 — 중복이 생기지 않는다는 뜻은 아니다(문서는 재시도를 말한다 — DFNS-WH-05).
- R8: 도착 순서는 `index` 순서도, 받는 쪽·보내는 쪽 짝도 따르지 않았다(문서의 "순서 보장 없음"과 같은 방향 — DFNS-WH-05). Wallet History에는 이미 Confirmed로 보이는데 웹훅은 아직 오지 않은 때가 있었다(최대 약 50초).
- R9: 받은 본문 원문 바이트로 서명이 맞았다 — 회신(DQ-16, DFNS-ANS-15 "본문으로 보낸 바이트와 정확히 같다")과 맞는 SaaS 관찰이다. 다만 이번 본문은 원문과 재직렬화 결과가 같아, 둘이 다를 때 어느 쪽이 맞는지는 이 표본으로 가를 수 없다.
- R10: 모든 이벤트를 구독했는데도 입금중 웹훅(`…transfer.included`)은 오지 않았다 — Dfns 문서 Supported Networks 표의 "Early detection"이 Ethereum에 표시되지 않은 것과 같은 방향이다(1회 관찰). 이 EthereumSepolia 실행에서는 입금이 Confirmed부터 관찰됐고, 문서 표에서 Ethereum의 Early detection이 표시되지 않은 것과 같은 방향이다(Base는 시험하지 않았다 — 문서 표에는 Base도 표시 없음, Ethereum Classic은 Yes). 설계의 "Dfns는 `CONFIRMED` 없이 `FINALIZED`만 올 수 있음"과 맞는다.
- 이 시험이 답하지 않은 것: `index`가 빠지는 경우, native 이동의 값, 재전송된 웹훅의 모습, 온프렘 release 동작, Dfns의 보장(값의 뜻은 공개 스키마에 설명이 없다 — DFNS-WH-06).
