# 기록 — Fireblocks 직접 시험 묶음 J: 한 거래에 든 여러 외부 입금 (2026-10-11)

> 한 거래 안의 여러 입금을 Fireblocks가 어떻게 만들고 알리는지 보려고 impl이 만든 계약 시험 `FireblocksMultiDepositObservationTest`(묶음 J, 설계 fb-direct-tests.md 3절 J)를 사용자 요청으로 vendor-qa가 impl 창에서 실행했다 — 2026-10-11 03:17:00Z~03:47:43Z(KST 12:17~12:47), 완료(complete true, gaps 없음).
> 환경: 보내는 쪽은 Dfns **SaaS sandbox** 지갑(묶음 G의 보낸 지갑), 받는 쪽은 Fireblocks API 환경 US의 우리 테스트넷 workspace(묶음 A~I와 같은 workspace) 시험 vault 둘 — X(vault 106)와 Y(vault 95), 각 vault의 Ethereum Sepolia USDC 주소. Fireblocks 입장에서 출발지가 바깥인 입금이다. 자산 USDC(decimals 6), 0.01씩. 웹훅은 사용자 콘솔 웹훅, 수신은 사용자 Cloudflare Worker.
> 관찰은 이 workspace·이 시점의 거래 두 건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/multi-deposit/20261011T031700Z-de4c1963/`(manifest.json·j-summary.json·001~043 원 응답 — 영수증 020·021 포함, `webhook-dump.json` = Worker 저장본 중 이 네 거래의 전달 8건, `jwks-us.json`·`jwks-us.headers.txt` — 빌드 산출물, 커밋하지 않음). vendor-qa가 j-summary가 아니라 원 응답과 Worker 저장본을 직접 읽어 대조했다. workspace id·주소·웹훅 주소는 옮기지 않았다.
> 근거: FB-TX-20(R1, 보조 R2·R3·R4·R5·C2·C3)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | (Dfns) J1 — Transfer Asset, 보낸 지갑 → X 주소 USDC 0.01 | Broadcasted, 영수증 status 0x1, 블록 11888963(영수증 로그의 `blockTimestamp` 0x6acaffb8 = 03:17:12Z), Transfer 로그 1개 logIndex 93 |
| C2 | (Dfns) approve(Multicall3에 USDC 0.03) 뒤 J2 — Multicall3 `aggregate3`로 `transferFrom` 3회(X 0.01, X 0.01, Y 0.01), 보내기 전 `eth_call` 흉내 실행 | 둘 다 Broadcasted, J2 영수증 status 0x1, 블록 11888965(영수증 로그의 `blockTimestamp` 0x6acaffd0 = 03:17:36Z), Transfer 로그 3개 logIndex 37(→X)·38(→X)·39(→Y), 값 모두 10000 |
| C3 | (Fireblocks) `GET /v1/transactions`(목적지 vault X·Y 각각 필터, after·before 창) — r1(03:17:37Z)·r2(03:22:37Z)·r3(03:47:37Z) | r1은 X·Y 모두 0건, r2·r3은 X 3건·Y 1건 |
| C4 | (Fireblocks) 찾은 거래의 `GET /v1/transactions/{id}`, 그 거래의 `getNotifications`(r2·r3) | 모두 200 |
| C5 | (시험 밖) Worker 저장본을 관리 API로 받고, 8건의 서명을 US JWKS로 RS512 검증(묶음 H와 같은 방법) | 8건 모두 원문 바이트 기준 검증 성공 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (들어온 거래 C3·C4) J2 한 체인 거래에 대해 Fireblocks는 **Transfer 로그마다 들어온 거래를 하나씩** 만들었다 — X에 두 건(같은 vault로 간 두 이동이 하나로 합쳐지지 않음), Y에 한 건, 모두 id가 다르다. J1에 대해서는 X에 한 건. 네 건 모두 source.type `UNKNOWN`(name "External"), destination.type `VAULT_ACCOUNT`, operation `TRANSFER`, status COMPLETED/CONFIRMED(확인 3). |
| R2 | 각 들어온 거래의 `blockchainIndex`는 그 이동의 영수증 logIndex와 같았다 — J1 "93", J2 X "37"·"38", J2 Y "39". `index`는 J2 X의 두 건이 0과 1, J2 Y가 0, J1이 0이었다. `blockInfo.blockHeight`는 영수증 블록 번호와 같았다. `amountInfo.amount`는 모두 "0.01"(값 10000, decimals 6과 같음). |
| R3 | 네 건 모두 `destinations`는 빈 배열, `networkRecords` 필드는 없었다. |
| R4 | (알림 C5) 거래마다 따로 왔다 — 들어온 거래 하나에 `transaction.created`(CONFIRMING, 확인 1, `blockInfo`·`blockchainIndex` 이미 있음)와 `transaction.status.updated`(COMPLETED, 확인 3) 두 건씩, 모두 8건. 확인 0이나 블록 정보 없는 알림은 없었다. 같은 알림 id 중복은 없었다. |
| R5 | (시각) J2 블록(03:17:36Z) 뒤 세 들어온 거래의 첫 알림은 03:18:02.068Z(X 37) → 02.343Z(X 38) → 02.680Z(Y 39), 완료 알림은 03:18:22.540Z → 22.850Z → 23.078Z에 Worker가 받았다(Worker 수신 시각) — 세 레그 사이 차이는 첫 알림 최대 0.612초, 완료 알림 최대 0.538초였고 순서는 logIndex 순이었다. 거래 생성 시각(`createdAt`)도 03:18:01.673Z~02.275Z로 같은 범위였다. J1도 블록(03:17:12Z) 뒤 약 26초에 첫 알림(03:17:38.981Z), 약 49초에 완료 알림이 왔다. 그래서 r1(03:17:37Z)에는 아직 목록에 없었다. |

## 읽는 법

- R1·R2: 이 거래들에서 Fireblocks의 "들어온 거래 하나"는 체인 거래가 아니라 **이동(Transfer 로그) 하나**였다 — BCM의 BCTX(레그 하나)와 같은 단위다. 같은 vault로 간 두 이동도 따로 왔고 `blockchainIndex`로 구별됐다. 묶음 F·I(이동 하나짜리)와 같은 대응이 이동 여럿인 거래에서도 맞았다. `index`의 뜻은 문서가 말하는 범위(FB-TX-10)보다 넓게 해석하지 않는다.
- R3: 이런 입금은 `destinations`가 빈 배열이고 `networkRecords`가 없어 M2의 "다중 목적지·묶음 거래 보류"에 걸리지 않는 모습이었다.
- R4·R5: 받는 쪽 알림은 레그마다 따로 왔지만 Worker 수신 시각 차이가 1초 안이었다 — 묶음 G의 Dfns(레그 사이 최대 약 40초)보다 훨씬 작았다. 첫 알림은 블록에 들어간 뒤(확인 1) 처음 왔고, 그 전 단계(확인 0)는 없었다(묶음 I의 받는 쪽과 같은 모습).
- 이 시험이 답하지 않은 것: 다른 네트워크·다른 자산, 같은 vault의 다른 자산이 섞인 거래, 내부 호출(trace) 이동, Fireblocks vault끼리 컨트랙트로 보낸 경우, reorg 때의 모습.
