# 기록 — Dfns 직접 시험 묶음 K: 바깥에서 들어온 입금의 조기 감지 (DQ-38, 2026-10-11)

> 묶음 G 실행 4(같은 Dfns 조직 지갑끼리 이동)에서 입금중 웹훅 `wallet.blockchain_event.transfer.included`가 오지 않아, 출발지가 바깥이면 다른지 보려고 impl이 만든 계약 시험 `FireblocksEarlyDetectionObservationTest`(묶음 K, 설계 fb-direct-tests.md 3절 K)를 사용자 승인으로 vendor-qa가 impl 창에서 실행했다 — 2026-10-11 07:04:26Z~07:20:25Z(KST 16:04~16:20), 완료(complete true, gaps 없음).
> 환경: 보내는 쪽은 Fireblocks 테스트넷 workspace(API 환경 US)의 출발 vault, 받는 쪽은 Dfns **SaaS sandbox** 지갑 A(묶음 G의 받는 지갑 A, EthereumSepolia). Dfns 입장에서 출발지가 같은 조직 밖인 입금이다. 자산 Circle Sepolia USDC(0.01). 웹훅은 사용자가 Dfns 대시보드에 등록한 것(Enabled, 구독 `*` — 모든 이벤트, 시험이 만들거나 지우지 않음), 수신은 사용자 Cloudflare Worker.
> 관찰은 이 sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release는 확인하지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/early-detection/20261011T070426Z-8fd49e4a/`(manifest.json·k-summary.json·001~032 원 응답 — 웹훅 확인 002, 송금 005, 출발 거래 006~025, 영수증 026, Wallet History·웹훅 사건 목록 027~032, `webhook-dump.json` = Worker 저장본 중 이 입금의 전달 — 빌드 산출물, 커밋하지 않음). vendor-qa가 원 응답과 Worker 저장본을 직접 읽어 대조했다. 지갑 id·주소·txHash·웹훅 주소는 옮기지 않았다.
> 근거: DFNS-WH-11(R1, 보조 R2·R3·C1·C4·C5)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | 송금 전 확인 — 공개 RPC `eth_chainId`, Dfns `GET /webhooks/{id}`(사용자 웹훅), 지갑 A 조회, 출발 vault USDC 잔액 | Sepolia, 웹훅 Enabled·events `["*"]`·주소 일치, 지갑 A Active, 잔액 충분 |
| C2 | Fireblocks `POST /v1/transactions` — 출발 vault → 지갑 A 주소(`ONE_TIME_ADDRESS`), USDC 0.01 | 200(07:04:34Z 요청) |
| C3 | 출발 거래 단건 조회(종료까지) | SUBMITTED → PENDING_SIGNATURE → BROADCASTING → CONFIRMING → COMPLETED(07:05:22Z 관찰) |
| C4 | 공개 RPC `eth_getTransactionReceipt` | status 0x1, 블록 11890100, 로그의 `blockTimestamp` 07:04:48Z, USDC Transfer 1개 logIndex 27(값 10000) |
| C5 | Dfns 지갑 A `GET /wallets/{id}/history`와 그 웹훅의 List Webhook Events — r1(07:05:22Z)·r2(07:10:22Z)·r3(07:20:22Z) | 모두 성공 응답 |
| C6 | (시험 밖) Worker 저장본을 관리 API로 받음(실행 뒤) | 이 실행 시간대의 Dfns 전달 1건 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | 이 입금에 대해 Worker가 받은 Dfns 웹훅은 **`wallet.blockchainevent.detected` 1건뿐**이었다(07:05:43Z 수신, 봉투 date 07:05:43.316Z, status Confirmed, direction In, index "27", blockNumber 11890100, timestamp 2026-10-11T07:04:48.000Z). **`wallet.blockchain_event.transfer.included`는 0건**이었고, 웹훅 사건 목록(C5)의 included 사건도 r1·r2·r3 모두 0이었다. |
| R2 | detected의 `index` "27"은 영수증 logIndex 27과, `timestamp`는 영수증 로그의 `blockTimestamp`(07:04:48Z)와 같았다. detected는 블록 시각 뒤 약 55초에 Worker가 받았다. |
| R3 | Wallet History는 r1(07:05:22Z)에는 이 입금이 없었고, r2·r3에는 In·Confirmed·index "27"·blockNumber 11890100으로 같은 값이 있었다. |

## 읽는 법

- R1: 출발지가 Dfns 조직 밖인 입금에서도 입금중 웹훅은 오지 않았고 Confirmed 알림 하나로 처음 알려졌다 — 묶음 G 실행 4(같은 조직 지갑끼리, [dfns-direct-test-2026-10-10-g.md](dfns-direct-test-2026-10-10-g.md) R10)와 같은 모습이고, Dfns 문서 Supported Networks 표에서 Ethereum의 Early detection이 표시되지 않은 것과 같은 방향이다(1회 관찰, EthereumSepolia만 — Base는 보지 않음).
- R2·R3: 바깥 입금에서도 `index`·`timestamp`의 대응은 묶음 G와 같았다.
- 이 시험이 답하지 않은 것: Base, 온프렘 release, 벤더의 지원 계획(DQ-38 질문).
