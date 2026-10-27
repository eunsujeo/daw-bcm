# 기록 — 직접 시험 T13: 자동 가속 흐름 관찰 (Fireblocks·Dfns, 2026-10-16)

> 자동 가속을 켜도 되는 조건 가운데 "T13 관찰"([ADR-0056](../../adr/0056-auto-speed-up.md) 결정 8의 3)과 "비용 산식 전제 관찰"(결정 8의 4, 결정 5 바뀜)의 재료다. Dfns는 사용자 결정 기록 22의 T13 Dfns 항목(운영자 경로 Speed Up 한 번 + 직전 Estimate Fees)이다. 계획은 [auto-speed-up-t13-plan.md](auto-speed-up-t13-plan.md)(승인 — 사용자 결정 기록 27)에 있다. 계약 시험 `AutoSpeedUpT13ContractTest.fireblocks`·`.dfns`·`.leftover`를 사용자가 자기 셸에서 실행했다. 실제 테스트넷 송금(USDC 0.01씩)이 나갔다.
> 실행: main 체크아웃 `3f751249` 시점(T13 도구와 기동 수정이 들어간 뒤). 실행자는 사용자다. 기록은 원 기록을 직접 읽고 정리했다.
> - Fireblocks 2026-10-16 16:31:20Z 시작, T3 `HELD` 16:43:25Z(BUILD SUCCESSFUL 12분 11초) — complete true, gaps 없음, stopped 없음. 사람 정리 항목: T3 정체 거래(R10·R11).
> - Dfns 22:11:45Z 시작, T5 `FINALIZED` 22:14:38Z(BUILD SUCCESSFUL 3분 2초) — complete true, gaps 없음, stopped 없음, 사람 정리 없음.
> - 남은 거래 확인(leftover) 22:10:56Z — 읽기만(R11).
> - 그 앞의 Fireblocks 실행 세 번은 모두 송신 전에 멈췄다. 벤더 쓰기는 없었다(calls 0).
>   - 15:44:47Z: 예상 확정 시간 `BCM_FINALITY_ETHEREUM_SEPOLIA`가 없어 준비 단계에서 멈췄다. 계획서 10절이 "환경 파일에 있다"고 잘못 적었다.
>   - 15:46:20Z: 워커 앱 기동 실패(`BeanCreationException`). 시험 작업 폴더가 `bcm-worker`라 키 파일 상대 경로를 못 찾은 도구 버그였고, 고친 뒤 다시 실행했다(리뷰 681).
>   - 16:30:05Z: 워커 앱 기동 거절 — `bcm.transfer.auto-speed-up.gas-floor.KRWK must be set`. 기동 검사는 카탈로그의 고객 자산마다 가스 한도 설정값을 요구한다. 계획서 명령에는 USDC만 있었다. `BCM_SPEEDUP_GASFLOOR_KRWK=100000`을 붙여 다시 실행했다(앱 기동용 — 이 시험은 USDC만 보낸다).
> 환경: Ethereum Sepolia, USDC. Fireblocks 테스트넷 workspace의 시험 출발 vault → 받는 시험 vault(목적지 ONE_TIME_ADDRESS), Dfns **SaaS sandbox**의 보내는 지갑 → 지갑 A(T12와 같은 지갑). 둘 다 같은 연결 환경 안의 BCM 시험 주소끼리 이동이다. 실행하는 동안 base fee는 19~27 wei였다(거의 빈 테스트넷).
> 설정: 대기 시간 `PT3M`, 예상 확정 시간 `PT15M`, USDC 가스 한도 설정값 100000(KRWK도 100000), 단가 여유 1.1, 상한 단가 5 gwei·가속 한 번 총 0.0005 ETH(T3만 단가 상한을 낮춤). 도구가 띄운 워커 앱의 실조립 설정을 승인값과 견줘 `approved`였다(Dfns는 대기 시간 없음 — 자동 가속을 켜지 않음).
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·Base·메인넷 혼잡은 보지 않았다.
> 원 기록: 메인 작업 트리 `bcm-worker/build/contract/fireblocks/auto-speed-up-t13/20261016T163120Z-3810e300/`(manifest·원 응답 001~291)·`…/dfns/auto-speed-up-t13/20261016T221145Z-3a6231c1/`(manifest·001~115)·`…/leftover/auto-speed-up-t13/20261016T221056Z-74c6bbc8/`, 화면 로그. 빌드 산출물이라 커밋하지 않는다. 비밀은 기록할 때 이미 가렸다. 이 문서에는 지갑·vault id·주소·txHash·키를 옮기지 않았다. 아래 `(NNN)`은 그 실행 폴더의 원 응답 파일 번호다.
> 시각의 출처를 나눠 적는다. "블록 시각"은 체인 블록의 `blockTimestamp`다. "~를 본 때"는 시험 도구나 워커가 그 응답을 받은 시각이다. 다만 "조회 시작"은 도구가 조회(노드 중계·벤더 조회 루프)를 시작하며 잡은 시각이고, "저장"은 응답을 받은 뒤 원 응답 파일에 적은 시각이다 — 둘을 나눠 적는다. "BCM 시각"은 시험 DB의 상태 전이 시각이다. "벤더 시각"은 응답 안의 시각 필드다(Dfns `dateBroadcasted`·`dateConfirmed`·`dateRequested`).
> 근거: FB-TX-38(R6, 보조 R2·R3·R4·R5·R7·R8)·FB-TX-39(R10, 보조 R11)·DFNS-TX-19(R14, 보조 R12·R13·R15)로 등록(2026-10-17 사용자 승인, kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가). 이 관찰로 Fireblocks의 켜도 되는 조건 3·4를 채웠고, Dfns 조건 4는 미확인으로 남았다(ADR-0056 사용자 결정 기록 28).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (FB) 자동 가속 켬. 정상 송금 USDC 0.01, 수수료 지정 없음. 보내기 전 검사: medium 추정 1.000000026 gwei·base fee 26 wei | `FINALIZED`. 대기 시간 전에 끝나 자동 가속 판단 없음(R1) |
| T2 | (FB) 정체 송금 USDC 0.01, 원 제출에만 `gasPrice` 13 wei(그때 base fee 27 wei의 절반). `BROADCAST` 직후 송금 비상 정지 → 대기 뒤 해제 | 정지 중 접수 없음 → 해제 뒤 `STALLED` → 자동 가속 → `REPLACED` → `FINALIZED`(R2~R9) |
| T3 | (FB) 단가 상한을 0.502500012 gwei(그때 HIGH 추정 1005000025 wei의 절반)로 낮춘 워커. 정체 송금 USDC 0.01(`gasPrice` 13 wei) | `CAP_EXCEEDED` → `HELD`(`SPEED_UP_FEE_CAP`), 가속 없음. 정체 거래가 남음(R10·R11) |
| T4 | (Dfns) 자동 가속 끔. 송금 USDC 0.01, priority Slow. 보내기 전 검사: slow `maxFeePerGas` 100250060 wei·base fee 20 wei. `BROADCAST` 뒤 Estimate Fees를 읽고 운영자 가속 경로로 Speed Up 한 번 | 도구의 Speed Up 전 검사 통과 → Speed Up `Failed`("transaction is already confirmed on chain"). 원 전송이 `Confirmed` → `FINALIZED`(R12~R15) |
| T5 | (Dfns) T4의 Speed Up이 `Failed`라 조건대로 한 번 더. 같은 방법(Slow, base fee 19 wei) | 검사 통과 → Speed Up `Failed`("nonce too low: next nonce 34, tx nonce 33"). 원 전송 `Confirmed` → `FINALIZED`(R12~R15) |

호출 수(도구 쓰기 가드 집계):
- 벤더 쓰기: Fireblocks 4번(원 제출 3·자동 가속 1), Dfns 4번(전송 2·Speed Up 2). 가드의 거절·중단은 없었다(`refusals`·`stopReasons` 비어 있음).
- 추정 읽기: Fireblocks — 도구가 송금마다 보내기 전 1번(T3는 상한 계산용 1번 더), 워커가 자동 가속 판단마다 1번(T2 접수·호출 직전 2번, T3 접수 1번). Dfns — 도구가 송금 전·Speed Up 직전·Speed Up 전 검사에 읽었다(006·013·016·056·063·067).
- 체인 RPC: 읽기만 했다. 워커의 막힘 판단 읽기는 로컬 기록기를 거쳐 원문을 남겼다(FB 109~111·119~121·274~276).

비용(체인 영수증 기준 — 도구 계산):
- Fireblocks: T1 0.000053847001400022 ETH + T2 가속 거래 0.00005411623661541 ETH. T2 원 거래·T3는 블록에 들어가지 않아 0이다. 합계 약 0.000108 ETH.
- Dfns: T4 0.000018851835615399 ETH + T5 0.000029621235292317 ETH. 새 가속 거래의 체인 txHash·비용은 관찰하지 못했다(가속 요청 객체는 `Failed`). 합계 약 0.000048 ETH.
- USDC: Fireblocks 0.02(T1·T2 — T2는 대체 거래로 한 번만 나갔다), Dfns 0.02가 시험 주소끼리 옮겨졌다. T3의 0.01은 정체 거래에 묶여 있다(정리 방법에 따라 나가거나 안 나간다).

## 관찰

| # | 관찰 |
|---|---|
| R1 | (FB T1 — 정상 송금) BCM 시각 `BROADCAST` 16:31:53.7Z → `FINALIZED` 16:33:06.2Z(약 73초). 체인 블록 11928494, 시험이 영수증을 처음 본 때는 16:32:03.7Z(012). 대기 시간(3분)이 지나기 전에 벤더가 끝내 자동 가속 작업의 대상이 되지 않았다 — **"이미 블록"(INCLUDED) 판단은 관찰하지 못했다.** 자동 가속 시도 없음, 연속 판단 불가 경보 없음(`undecidableAlert` false). 체인 거래: type 0x2, gas 54644, `maxFeePerGas` 1000000032 wei, 유효 단가 1000000026 wei. |
| R2 | (FB T2 — 정지 중) BCM 시각 `BROADCAST` 16:33:27.3Z, 도구가 정지를 켠 때 16:33:32.1Z(약 5초 뒤). 대기 끝 16:36:27.3Z. 그 뒤 정지를 끈 16:36:50.7Z까지 자동 가속 작업이 두 차례 돌았고(작업 lease token 16→18), 판단 기록과 가속 시도는 없었다. 그동안 원 거래는 벤더 `CONFIRMING`(`PENDING_BLOCKCHAIN_CONFIRMATIONS`)·확인 0, 영수증 없음(034~104). base fee는 25~27 wei로 원 거래 단가 13 wei보다 높게 머물러 정체가 성립했다. |
| R3 | (FB T2 — 접수 판단 재료, 워커가 실제로 받은 원문) 정지 해제 뒤 첫 판단 — 조회 시작 16:37:05.5Z~추정 16:37:07.6Z(원 거래 응답 저장 16:37:06.18Z, 109): 노드의 원 거래 `blockNumber` null·`from` 출발 주소·nonce 37·type 0x2·`maxFeePerGas` 13 wei·gas 54644(109), `latest` nonce 37(110 — 아직 안 쓰임), 최신 블록 base fee 26 wei(111). 벤더 상태 `CONFIRMING`. 판단 `STALLED`. 워커의 HIGH 추정 1005000026 wei(추정 `baseFee` 27 wei — 체인 26 wei와 10배 안). 가속 시도 생성 16:37:08.0Z, 저장한 결속은 (원 txHash, 출발 주소, nonce 37). |
| R4 | (FB T2 — 호출 직전 다시 확인) 조회 시작 16:37:23.6Z~추정 16:37:25.1Z에 다시 읽었다(원 거래 응답 저장 16:37:24.16Z, 119): 원 거래 블록 없음·같은 `from`·nonce 37(119), `latest` nonce 37(120), base fee 25 wei(121), HIGH 1005000026 wei. 결속과 같았다. 호출 시작 기록 16:37:25.4Z. |
| R5 | (FB T2 — 상한 확인 재료) 적용된 상한: 가스 한도 100000(= max(54644 × 1.5 = 81966, 설정값 100000)), 확인 단가 1105500029 wei(= HIGH 1005000026 × 1.1, 올림), 총액 0.0001105500029 ETH. 단가 상한 5 gwei·총액 상한 0.0005 ETH 안이었다. |
| R6 | (FB T2 — 가속 거래 vs 산식, 결정 5 바뀜) 가속 거래(178): nonce 37, gas 65572, `maxFeePerGas` = `maxPriorityFeePerGas` = 1005000030 wei, type 0x2. gas 65572 ≤ 100000 — **전제 (가) 맞음**. 1005000030 wei ≤ 확인 단가 1105500029 wei — **전제 (나) 맞음**(HIGH 추정 1005000026 wei보다는 4 wei 높았다 — T12 R9와 같은 방향, 여유 안). 최대 비용 65572 × 1005000030 wei = 0.00006589986196716 ETH ≤ 적용 총액 0.0001105500029 ETH — 맞음. 도구 판정 `premiseGas`·`premisePrice`·`premiseTotal` 모두 holds. |
| R7 | (FB T2 — 이벤트·시각) 가속 거래 블록 11928520, 블록 시각 16:37:36Z. BCM `REPLACED` 16:37:38.3Z, 시험이 가속 거래 영수증을 처음 본 때 16:37:41.4Z(129), 벤더 가속 거래 `COMPLETED` — 조회 루프 시작 16:38:14.96Z, 응답 저장 16:38:15.97Z(144) — (`REPLACED`부터 36초 — 루프 시작 기준 참고값), BCM `FINALIZED` 16:38:20.7Z. 원 거래의 벤더 `FAILED`는 조회 루프 시작 16:39:46.22Z, 응답 저장 16:39:46.50Z(176)였다(`REPLACED`부터 127초 — 루프 시작 기준 참고값, 늦은 종결 지켜보기 안). 가속 거래의 `replacedTxHash`는 첫 거래 조회 응답(127)부터 원 txHash였고, `note`에 "This transaction will cancel a previous transaction"이 있었다. 끝에 노드는 원 거래를 돌려주지 않았다(177 — result null). |
| R8 | (FB T2 — 실제 수수료) BCM 기록은 `UNCONFIRMED`(값 없음, 상한 넘음 아님). 도구의 영수증 계산은 gasUsed 53847 × 1005000030 wei = 0.00005411623661541 ETH(179). 벤더 `feeInfo.networkFee`는 블록 전 0.000065899861967160(= gas 65572 × 최대 단가), 블록 뒤 0.00005411623661541·`gasPrice` "1.0050000300000002"(T12 R2·R4와 같은 모양). |
| R9 | (FB T2 — 팁 참고, 판단에 안 씀) 정체 시작 무렵 `eth_feeHistory`(032, 최근 5블록): base fee 26~27 wei, reward 칸에는 7·10·13 wei 같은 작은 값과 1000000 wei·약 1 gwei가 섞여 있었다. 우리 팁은 13 wei였다. |
| R10 | (FB T3 — 상한 넘음) 워커가 원 거래 `CONFIRMING`을 본 때 16:40:12.4Z. 대기 뒤 판단 16:43:13.2Z~16:43:16.5Z(274~276): 원 거래 블록 없음·nonce 38, `latest` nonce 38, base fee 25 wei, HIGH 1005000025 wei → 판단 `CAP_EXCEEDED`(확인 단가가 낮춘 상한 0.502500012 gwei를 넘음). BCM `HELD`(`SPEED_UP_FEE_CAP`) 16:43:25.3Z, 가속 시도 없음. 경보는 이 도구가 기록하지 않아 원 기록에 없다. |
| R11 | (FB 남은 거래) 끝에 남은 것: T3 송금 `HELD`, 원 거래 영수증 없음·벤더 `CONFIRMING`. leftover(22:10:56Z): 출발 주소 nonce `latest` 38·`pending` 39 — 대기 중 거래 하나. T2 원 거래는 영수증 없음이 맞다(같은 nonce를 가속 거래가 썼고 벤더 `FAILED`). 사용자의 Fireblocks 콘솔 정리와 그 뒤 확인은 아래 칸에 적는다. 정리 뒤 확인: 사용자가 Fireblocks 콘솔에서 Drop을 시도했다. 사용자가 옮긴 콘솔 문구는 "This transaction will cancel a previous transaction"(받는 주소·자산·금액이 T3과 같음)과 "Nonce too low"다. Drop이 몇 번 시도됐는지, 어느 시도가 nonce 38을 차지했는지는 원 기록이 없어 모른다. leftover(22:39:43Z, `20261016T223943Z-2beed015`): 조회한 노드에서 출발 주소 nonce `latest`와 `pending`이 39로 같아졌다, 벤더 T3 시도 `FAILED`, T3 원 거래 영수증 없음. Drop 거래 자체의 hash·수수료는 도구가 기록하지 않아 원 기록에 없다. BCM 시험 DB의 T3 송금은 `HELD`로 끝난 채다(시험 DB는 실행 뒤 사라짐). |
| R12 | (Dfns — 지갑·원 전송) 두 Get Wallet 응답이 요청한 id·`network` `EthereumSepolia`·`Active`였다(001·002). T4 원 전송: 벤더 `dateBroadcasted` 22:11:56.655Z, 블록 11930095·블록 시각 22:12:00Z, BCM `BROADCAST` 22:12:03.3Z(블록 뒤). T5 원 전송: `dateBroadcasted` 22:13:12.943Z, 블록 11930102·블록 시각 22:13:24Z, BCM `BROADCAST` 22:13:19.1Z(블록 앞). 요청 본문 priority는 `Slow`였지만 원 전송의 체인 `maxFeePerGas`는 T4 350100037 wei, T5 550100029 wei로, 같은 때 slow 추정 100250060 wei보다 높았다(gas 81966, nonce 32·33). |
| R13 | (Dfns — Speed Up 직전 추정과 도구 검사) Speed Up 직전 Estimate Fees(013·016·063·067)는 네 번 모두 같은 `blockNumber` 11930079·`baseFeePerGas` 19·slow 100250060·standard 951000019·fast 1000000018 wei였다(그 사이 체인 블록은 11930095·11930102로 나아감 — T12 R16과 같은 모양). 도구 검사(운영 공용 산식): T4 비교 단가 = max(350100037 × 1.1 = 385110041, Fast 1000000018) = 1000000018 wei, T5 = max(605110032, 1000000018) = 1000000018 wei. 확인 단가 1100000020 wei(× 1.1, 올림), 가스 한도 122949(= 81966 × 1.5), 예산 0.00013524390245898 ETH. 둘 다 `allowed`. 검사 전후의 시도 fencing token·lease 주인·`row_ver`·송금 `BROADCAST`·정지 아님이 같았다. |
| R14 | (Dfns — Speed Up 결과) 두 번 모두 생성 응답부터 `Failed`였고 체인 txHash가 없었다. T4: 벤더 `dateRequested` 22:12:10.476Z(원 전송 블록 시각보다 약 10초 뒤), `reason` "transaction is already confirmed on chain", `details` 없음. T5: `dateRequested` 22:13:28.087Z(블록 시각보다 약 4초 뒤), `reason` "nonce too low: next nonce 34, tx nonce 33", `details` 있음 — nonce 33·`gasLimit` "81966"·`maxFeePerGas` "850125032"·`maxPriorityFeePerGas` "850124992"(072·111). 이 850125032 wei는 10% 인상 값(605110032)과도 Fast(1000000018)와도 달랐다. 어떻게 정한 값인지는 확인하지 않았다. 두 Speed Up의 `requestBody.signedTx`를 풀면 원 전송 그대로였다 — T4 nonce 32·`maxPriorityFeePerGas` 350099997·`maxFeePerGas` 350100037·gas 81966, T5 nonce 33·550099991·550100029·81966(T5는 서명 r·s도 체인 원 거래와 같음). BCM은 Speed Up 시도를 실패로 두고 송금은 그대로 진행했다. |
| R15 | (Dfns — 비용 산식 전제와 확정) 벤더 가속 요청 객체는 `Failed`로 생성됐고 새 가속 거래의 체인 txHash·포함·비용은 관찰하지 못해, 어느 쪽(10% 인상·Fast)이 쓰였는지와 gas 한도·총액 전제는 **"켜도 되는 조건 4 미확인"**이다(도구 판정 `usedSide` unknown, `premisePrice`·`premiseGas` "condition 4 unconfirmed (value missing)"). T5 `details` 값만 보면 단가 850125032 wei ≤ 확인 단가 1100000020 wei, gasLimit 81966 ≤ 122949였다(체인에서 관찰하지 못한 가속 요청 객체의 벤더 값이다). 원 전송이 이겨 확정: 벤더 `Confirmed`를 본 때 T4 22:13:01.9Z(`dateConfirmed` 22:12:00.000Z — 블록 시각과 같음), T5 22:14:31.4Z(블록 시각부터 약 67초). BCM `FINALIZED` T4 22:13:04.9Z, T5 22:14:38.4Z. 벤더 `fee`는 영수증 계산 값과 같았다(T4 18851835615399, T5 29621235292317 wei). |

## 읽는 법

- R1: Fireblocks 정상 송금은 대기 시간(3분) 안에 끝나 자동 가속 작업이 판단하지 않았다. "이미 블록" 판단 경로 자체는 이번 실호출로 보지 못했다(가짜 노드 시험으로만 덮음).
- R2~R7: Fireblocks 자동 가속 흐름(정지 중 접수 없음 → 체인 읽기 막힘 판단 → 상한 확인 → 접수 → 호출 직전 다시 확인 → 가속 → `REPLACED` → `FINALIZED`)이 운영 조립 그대로 한 번 끝까지 돌았다. 두 판단의 재료는 워커가 실제로 받은 노드 응답으로 남았다.
- R6: 새 산식(가스 한도 = max(원 gas × 1.5, 자산별 설정값), 단가 = HIGH × 단가 여유)에서는 가속 거래의 gas 한도와 최대 단가가 모두 상한 안이었다. 가속 거래 단가는 이번에도 HIGH 추정보다 조금(4 wei) 높았다 — 단가 여유가 이 차이를 덮었다. 한 번의 관찰이다.
- R8: Fireblocks 가속 거래의 BCM 수수료 기록은 `UNCONFIRMED`였다. 상한 비교는 영수증 계산 값으로 했다.
- R10: 상한을 넘으면 가속하지 않고 `HELD`로 갔다. 대신 정체 거래가 출발 vault의 nonce를 잡고 남아 사람이 정리해야 한다.
- R12~R15: Dfns 정상 전송은 몇 초 만에 블록에 들어가, 운영자 경로 Speed Up이 벤더에 닿은 때는 이미 블록 뒤였다. 벤더 가속 요청 객체는 `Failed`로 생성됐고(거래 id·`dateRequested` 있음, T5는 `details`도 있음), 새 가속 거래의 체인 txHash·포함·비용은 관찰하지 못했다. 그래서 Fast 쪽 단가가 쓰이는지는 보지 못했다. Dfns 켜도 되는 조건 4를 이 관찰로 대신할 수 없다 — Dfns 자동 가속은 그대로 지원하지 않는다(기록 22).
- R12: priority `Slow`로 보낸 전송의 최대 단가가 slow 추정보다 높았다. 이유는 확인하지 않았다.
- 이 시험이 답하지 않은 것: INCLUDED 판단의 실호출, 상한 넘음 경보, Dfns Speed Up 거래의 실제 단가·gas 한도, Fireblocks `maxFee` 동작(이번에 뺌), 혼잡한 네트워크, Base, 온프렘.
