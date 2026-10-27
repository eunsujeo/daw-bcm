# 기록 — 직접 시험 묶음 L: ETH(native) 입금의 레그 번호 (Fireblocks·Dfns, 2026-10-11)

> 고객 주소로 들어온 ETH(격리 대상)를 DAW-CORE에 알리려면 같은 이동을 가리킬 레그 번호가 필요하다(사용자 결정 2026-10-11 — 지금은 보류, 직접 시험 뒤 판단). 그래서 impl이 만든 계약 시험 `FireblocksNativeDepositObservationTest`(묶음 L)를 사용자 지시로 vendor-qa가 impl 창에서 실행했다 — 2026-10-11 11:26:24Z~11:58:01Z(KST 20:26~20:58), 완료(complete true, gaps 없음).
> 환경: Ethereum Sepolia. Fireblocks API 환경 US의 우리 테스트넷 workspace(받는 vault X = 106, 출발 vault 92), Dfns **SaaS sandbox**(보낸 지갑, 받는 지갑 A). 금액은 ETH 0.00001씩(10,000,000,000,000 wei). 웹훅은 Dfns 쪽 사용자 웹훅(구독 `*`).
> - L1: Dfns 보낸 지갑 → Fireblocks vault X 주소로 ETH 직접 송금(거래의 최상위 value).
> - L3: Dfns 보낸 지갑 → Multicall3 `aggregate3Value` 한 거래 안에서 내부 호출로 X·X·Dfns A에 ETH 각 0.00001(보내기 전 `eth_call` 흉내 통과).
> - L2: Fireblocks vault 92 → Dfns 지갑 A 주소로 ETH 직접 송금(`ONE_TIME_ADDRESS`).
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release는 확인하지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/native-deposit/20261011T112624Z-7eec2343/`(manifest.json·l-summary.json·001~077 원 응답 — 영수증 039·041·043, Fireblocks 목록 045·056·067, Dfns 이력·웹훅 사건 목록 053~055·064~066·075~077 등 — 빌드 산출물, 커밋하지 않음). vendor-qa가 원 응답을 직접 읽어 대조했다. 지갑 id·주소는 옮기지 않았다.
> 근거: FB-TX-21(R1, 보조 R2·R4)·DFNS-HIST-05(R3, 보조 R4)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 관찰

| # | 관찰 |
|---|---|
| R1 | (Fireblocks, 받는 vault X — 목적지 필터 목록 r1·r2·r3와 단건) L1 직접 송금의 들어온 거래는 **`blockchainIndex` 필드가 없었고** `index` 0, `networkRecords` 없음, source.type `UNKNOWN`, `amountInfo.amount` "0.00001"이었다. |
| R2 | (Fireblocks, X) L3 한 거래의 X로 간 내부 호출 둘은 **들어온 거래 둘로 따로** 만들어졌고 `blockchainIndex` "0"·"1", `index` 0·1이었다(나머지 필드는 R1과 같은 모양). r1(11:27:54Z)·r2(+5분)·r3(+30분) 조회에서 값이 같았다. Fireblocks 웹훅 본문 값은 이번에 보지 않았다(알림 목록은 전달 기록만). |
| R3 | (Dfns, 받는 지갑 A — Wallet History와 사용자 웹훅 `wallet.blockchainevent.detected`) L2 직접 송금의 NativeTransfer는 **`index` 필드가 없었고**, L3의 A로 간 셋째 내부 호출은 `index` **"3"**(from = Multicall3 주소)이었다. 둘 다 status Confirmed, value "10000000000000". 이력 r2·r3와 웹훅에서 같은 값이었다(r1 이력에는 아직 없었다). 보낸 지갑의 L1 Out NativeTransfer도 `index`가 없었다. |
| R4 | 공개 RPC의 `debug_traceTransaction`은 실패했다 — 내부 호출 번호(Fireblocks "0"·"1", Dfns "3")가 무엇을 세는지 체인 trace와 대조하지 못했다. 세 영수증 모두 status 0x1(블록 11891410·11891411·11891412). |

## 읽는 법

- R1·R3: **이번 직접 송금(거래의 최상위 value)에서는 Fireblocks `blockchainIndex`와 Dfns `index`가 없었다**(Fireblocks `index`는 0이었다 — BCM은 레그 번호로 `blockchainIndex`를 쓴다). 그래서 "벤더 레그 번호로 native 관문을 연다"만으로는 이런 ETH 입금을 알릴 수 없다 — 번호 없는 최상위 이동을 어떻게 가리킬지 따로 정해야 한다(EVM 거래의 최상위 value는 거래당 하나라는 일반 성질).
- R2·R3: 내부 호출로 들어온 ETH에는 두 벤더 모두 번호를 줬고 조회 사이에 같았다. Fireblocks는 받는 vault에 간 내부 이동마다 들어온 거래를 따로 만들었다(묶음 J의 토큰과 같은 모습). 번호가 무엇을 세는지(Fireblocks 0·1, Dfns 3)는 이 관찰로 알 수 없다 — 문서에도 없다.
- 이 시험이 답하지 않은 것: Base, 온프렘 release, Fireblocks 웹훅 본문의 native 값, 내부 호출 번호의 뜻·보장.
