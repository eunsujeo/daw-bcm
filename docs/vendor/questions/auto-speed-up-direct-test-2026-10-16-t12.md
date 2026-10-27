# 기록 — 직접 시험 T12: 자동 가속의 정체 판정 관찰 (Fireblocks·Dfns, 2026-10-16)

> 자동 가속을 켜도 되는 조건 가운데 T12 관찰([ADR-0056](../../adr/0056-auto-speed-up.md) 결정 8의 2·4)의 재료다. 계획은 [auto-speed-up-t12-plan.md](auto-speed-up-t12-plan.md)에 있다. 계약 시험 `FireblocksTokenObservationTest.group T12`·`DfnsTokenObservationTest.group T12`를 사용자가 승인(2026-10-16)하고 자기 셸에서 실행했다. 실제 테스트넷 송금(USDC 0.01씩)이 나갔다.
> 실행: main 체크아웃 `0b4c818b` 시점(T12 도구가 들어간 뒤). 실행자는 사용자다. 기록은 구현 세션이 원 기록을 직접 읽고 정리했다.
> - Fireblocks 2026-10-16 06:01:50Z~06:12:57Z(BUILD SUCCESSFUL 11분 10초) — complete true, gaps 없음, stopped 없음, 사람 정리 없음.
> - Dfns 06:29:37Z~06:32:31Z(BUILD SUCCESSFUL 2분 55초) — complete true, gaps 없음, stopped 없음, 사람 정리 없음.
> - 그 앞의 Fireblocks 실행(05:57:47Z)은 `SEPOLIA_RPC_URL`이 없어 준비 단계에서 멈췄다. 쓰기는 없었다.
> 환경: Ethereum Sepolia, USDC. Fireblocks 테스트넷 workspace의 시험 출발 vault → 받는 시험 vault(목적지 ONE_TIME_ADDRESS), Dfns **SaaS sandbox**의 보낸 지갑 → 지갑 A. 둘 다 같은 연결 환경 안의 BCM 시험 주소끼리 이동이다. 실행하는 동안 base fee는 15~19 wei였다(거의 빈 테스트넷).
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·Base·메인넷 혼잡은 보지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/stall-t12/20261016T060150Z-de8109d5/`(manifest·원 응답 001~049)·`…/dfns/stall-t12/20261016T062937Z-28ce2677/`(manifest·001~024), 화면 로그. 빌드 산출물이라 커밋하지 않는다. 비밀은 기록할 때 이미 가렸다. 이 문서에는 지갑·vault id·주소·txHash·키를 옮기지 않았다.
> 시각의 출처를 나눠 적는다. "블록 시각"은 체인 거래의 `blockTimestamp`다. "~를 본 때"는 시험 도구가 그 응답을 받은 시각이다(5초마다 읽음). "벤더 시각"은 응답 안의 시각 필드다(Dfns `dateBroadcasted`·`dateConfirmed`).
> 근거: FB-TX-36(R2)·FB-TX-37(R9)·DFNS-TX-17(R13)·DFNS-TX-18(R15)로 등록(2026-10-16, 보조 행은 등록부의 also, kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가). 그 밖의 행은 등록되지 않았다.
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (FB) USDC 0.01, 수수료 지정 없음(BCM 송금과 같음). 보내기 전 검사: medium 추정 1.005000014 gwei·base fee 15 wei | `COMPLETED`(확인 3), 블록 11925523 |
| T2 | (FB) USDC 0.01, `gasPrice` 0.000000007 gwei(7 wei = base fee 15 wei의 절반). 6분 정체 관찰 | 6분 내내 `CONFIRMING`·확인 0·블록 정보 없음·영수증 없음 → 정리 가속 확인 통과 |
| T2-r | (FB) 정리 가속 한 번: `replaceTxByHash` + feeLevel HIGH + 새 externalTxId. 직전 확인: 상태 CONFIRMING·확인 0·영수증 없음, HIGH 1.005000015 gwei, base fee 17 wei, gas 한도 54644 → 예산 0.00005491722 ETH | `COMPLETED`, 블록 11925557. T2는 그 뒤 `FAILED`/`DROPPED_BY_BLOCKCHAIN`(R10) |
| T3 | (Dfns) USDC 0.01, priority 없음(기본 Standard). 보내기 전 검사: standard `maxFeePerGas` 590045735 wei·base fee 18 wei | `Confirmed`, 블록 11925653 |
| T4 | (Dfns) USDC 0.01, priority Slow. 보내기 전 검사: slow `maxFeePerGas` 300000033 wei | `Confirmed`, 블록 11925659 — 정체를 만들지 못함 |

호출 수:
- 벤더 쓰기: Fireblocks POST 3번(T1·T2·T2-r), Dfns 전송 2번. Dfns Speed Up은 0번이다.
- 추정 읽기: Fireblocks 20번, Dfns 6번.
- 거래(전송) 읽기: 5초마다 했다. 바뀐 응답만 저장했으므로 실제 횟수는 실행 시간으로 어림한 값이다(Fireblocks 약 140번, Dfns 약 35번). 끝의 externalTxId 조회는 Fireblocks 3번이다.
- 체인 RPC: 읽기만 했다(영수증 5초마다, 시간열 15초마다, 끝에 txHash마다 거래·영수증).

비용(체인 영수증 기준):
- Fireblocks: T1 0.000053847000807705 ETH + T2-r 0.00005411623607694 ETH. T2는 블록에 들어가지 않아 0이다. 합계 약 0.000108 ETH.
- Dfns: T3 0.000029079841723299 ETH + T4 0.000018846450646164 ETH. 합계 약 0.000048 ETH.
- USDC: 벤더마다 0.02가 시험 주소끼리 옮겨졌다(T2는 대체돼 나가지 않았다).

## 관찰

| # | 관찰 |
|---|---|
| R1 | (FB T1 — 정상 거래의 ⓑ) 시험이 txHash를 처음 본 때(06:02:05.2Z)부터 시험이 본 때 기준으로: 영수증은 약 11초 뒤, `blockInfo`(blockHash·blockHeight)와 확인 1은 약 35초 뒤, `COMPLETED`(확인 3)는 약 40초 뒤였다. 블록 시각은 06:02:12Z였다. 영수증을 본 뒤에도 벤더 응답은 약 24초 동안 `CONFIRMING`·확인 0·블록 정보 없음이었다. 3분 대기 안에 ⓑ가 풀렸다. |
| R2 | (FB `feeInfo.gasPrice` — 단위·뜻) 블록 정보가 생긴 응답부터 `feeInfo.gasPrice`가 나왔다. T1 "1.0000000150000001", T2-r "1.00500002"였다. gwei로 읽어 체인 영수증의 `effectiveGasPrice`와 견주면, T2-r은 1.00500002 gwei = 1005000020 wei로 **정확히 같았다**. T1은 1.0000000150000001 gwei = 1000000015.0000001 wei로, 영수증의 정수 1000000015 wei와 **거의 같지만 10^-7 wei 차이가 있었다**(시험 도구의 올림 변환 값은 1000000016). 차이의 원인은 확인하지 않았다. T1은 `maxFeePerGas`(1000000018 wei)와는 분명히 달랐다. |
| R3 | (FB 정체 중 `feeInfo.gasPrice` 없음) 벤더가 블록 정보를 보이기 전 응답에는 `feeInfo.gasPrice`가 없었다. T1의 블록 전 CONFIRMING, T2의 6분 정체 전체, T2-r의 블록 전이 모두 그렇다. 그래서 정체 중인 T2의 ⓒ "우리 거래 단가"는 이 필드로 읽을 수 없었다(관찰 줄 ⓒ = unknown). 그때 `feeInfo`에는 `networkFee`·`feeUSD`만 있었다. |
| R4 | (FB `feeInfo.networkFee` — 벤더 블록 표시 전·후) 벤더가 블록 정보를 보이기 전 `networkFee`는 체인 거래의 gas 한도 × `maxFeePerGas`를 ETH로 적은 값과 같았다. T1 0.000054644000983592 = 54644 × 1000000018 wei, T2 "3.82508e-13" = 54644 × 7 wei(지수 표기 문자열), T2-r 0.000065899861311440 = 65572 × 1005000020 wei. 블록 정보를 보인 뒤에는 gasUsed × `effectiveGasPrice`(T1 53847 × 1000000015 wei = 0.000053847000807705, T2-r 0.00005411623607694)로 바뀌었다. 블록에 들어가지 않은 T2는 끝(`FAILED`)까지 블록 전 값이었다. |
| R5 | (FB `gasLimit`) 거래 응답의 `gasLimit`은 모든 응답에서 없었다(null). 체인 거래의 `gas`는 T1·T2 54644, T2-r 65572였다. |
| R6 | (FB 추정 — 단위) 실행 전체 20번의 estimate network fee에서 `baseFee`는 "1.5e-8"~"1.8e-8"이었다. gwei로 읽으면 15~18 wei이고, 같은 실행의 시간열에서 본 체인 base fee도 15~18 wei였다(범위 수준의 비교다 — 같은 순간끼리 짝지어 대조하지는 않았다). `gasPrice`(low·medium·high)는 `baseFee` + `priorityFee`였다(예: medium 1.005000014 = 1.004999999 + 0.000000015). 값은 지수 표기 문자열을 포함한다. 첫 추정은 medium 1.005000014·high 2.010000014 gwei였고, 그 뒤 19번은 medium 1.000000015~1.000000018, high 1.005000014~1.005000017 gwei였다. |
| R7 | (FB ⓒ 참고 값) T1은 블록 뒤에만 비교할 수 있었고 `feeInfo.gasPrice` 1.0000000150000001 vs medium 1.000000015 → "same-or-higher"였다(10^-16 gwei 차이로 갈린 비교다). 블록 전에는 ⓒ가 unknown이었다(R3). |
| R8 | (FB T2 — 정체 거래) `gasPrice` 7 wei로 만든 거래는 체인에 type 0x2·`maxFeePerGas` = `maxPriorityFeePerGas` = 7 wei로 나갔다. 6분 동안 `CONFIRMING`(`PENDING_BLOCKCHAIN_CONFIRMATIONS`)·확인 0·블록 정보 없음·영수증 없음이었다(ⓐ·ⓑ 모두 맞음). RPC는 정체 동안(06:08:42Z까지) 이 거래를 돌려줬다(nonce 35). 정리 가속을 확인할 때(06:08:50Z)도 gas 54644를 읽었다. 가속 거래를 보낸 뒤 첫 시간열 행(06:08:57Z)부터는 RPC에 이 거래가 없었다. 앞선 묶음 N·O·R과 같은 모양이다. |
| R9 | (FB T2-r — 비용 산식 전제, ADR-0056 결정 5) 가속 거래의 gas 한도는 65572로, 원 거래 54644보다 컸다(약 1.2배). **전제 (가)는 맞지 않았다.** 가속 거래의 `maxFeePerGas` = `maxPriorityFeePerGas` = 1005000020 wei였고, 확인 때 읽은 HIGH 추정 1.005000015 gwei(1005000015 wei)보다 5 wei 높았다. **전제 (나)도 이번에는 맞지 않았다**(차이는 작다). 그래서 확인 때의 예산(HIGH × 54644 = 0.00005491722 ETH)은 가속 거래의 최대 비용(65572 × 1005000020 wei = 0.00006589986 ETH)보다 작았다. 실제 낸 비용(gasUsed 53847 × 1005000020 wei)은 0.00005411624 ETH였다. 모두 테스트넷 상한(0.0005 ETH)보다 훨씬 아래다. |
| R10 | (FB T2-r 뒤 원 거래) 가속 거래의 블록 11925557 시각은 06:09:00Z였다. 시험은 영수증을 06:09:05.1Z에, 벤더의 블록 표시와 `COMPLETED`를 06:09:43.9Z에 처음 봤다. 원 거래의 `FAILED`/`DROPPED_BY_BLOCKCHAIN`은 06:12:54.7Z에 처음 봤다 — 블록 시각부터 약 3분 55초, 가속 거래의 벤더 블록 표시를 본 때부터 약 3분 11초 뒤다. 가속 거래의 `replacedTxHash`는 생성 응답에는 없었고, 첫 거래 조회 응답부터 원 txHash였다. 가속 거래는 `SUBMITTED` → `BROADCASTING`(`QUEUED_FOR_BROADCAST`) → `CONFIRMING` → `COMPLETED`였다. |
| R11 | (Dfns T3·T4 — 정상 전송의 ⓑ) 체인 블록에는 몇 초 만에 들어갔다. 블록 시각은 T3 06:29:48Z(벤더 `dateBroadcasted` 06:29:45.2Z), T4 06:31:12Z(`dateBroadcasted` 06:31:03.9Z)였고, 뒤에 받은 벤더 `dateConfirmed`도 같은 값이었다. 하지만 시험이 전송 객체의 `Confirmed`·`dateConfirmed`를 처음 본 것은 처음 `Broadcasted`를 본 때부터 T3 약 74초, T4 약 86초 뒤였다(블록 시각부터는 T3 약 72초, T4 약 78초). 그동안은 `Broadcasted`·`dateConfirmed` 없음(ⓐ·ⓑ 맞음)이었다. 3분 대기 안에 풀렸다. 묶음 O R10(약 1분)과 같은 방향이다. |
| R12 | (Dfns 정체 못 만듦) Slow로 보낸 T4도 약 8초 만에 블록에 들어갔다(`dateBroadcasted` → 블록 시각). 묶음 O와 같이 Dfns 정체를 만들지 못했다. |
| R13 | (Dfns `details` — 가스 필드·단위·시점) 첫 `Broadcasted` 응답부터 `details`가 있었고 끝까지 같았다. 가스 키는 `type`(2, 숫자), `nonce`(숫자), `gasLimit`("81966", 문자열), `maxFeePerGas`, `maxPriorityFeePerGas`(문자열)였다. `chainId`·`value`·`to`·`data`도 있었다. 체인 거래의 `type`·`nonce`·`gas`·`maxFeePerGas`·`maxPriorityFeePerGas`와 모두 같았다. 따라서 단위는 wei이고, `details.maxFeePerGas`는 실제 유효 단가가 아니라 **EIP-1559 최대 단가**다(T3 유효 단가 `effectiveGasPrice` 540045717 < `maxFeePerGas` 540045734). |
| R14 | (Dfns `fee`) `Broadcasted` 동안에는 `fee`가 없었다. `Confirmed` 뒤 `fee`는 체인 영수증의 gasUsed × `effectiveGasPrice`(wei)와 같았다(T3 53847 × 540045717 = 29079841723299, T4 53847 × 350000012 = 18846450646164). |
| R15 | (Dfns ⓒ 참고 값 — 정상 거래가 '낮음') 기본 Standard로 보낸 T3의 `details.maxFeePerGas`는 540045734 wei로, 같은 시각 Estimate Fees의 standard `maxFeePerGas` 590045735 wei보다 낮았다. 그래서 ⓒ가 "lower"였다. T4(Slow)의 350000030 wei는 slow 추정 300000033 wei보다 높았고, standard보다 낮았다. 두 전송 모두 몇 초 안에 블록에 들어갔으므로, 이 비교 방식에서는 **정상 거래도 ⓒ "낮음"이 나왔다.** |
| R16 | (Dfns 추정 — 갱신) 3분 동안 읽은 Estimate Fees 6번이 모두 같은 `blockNumber` 11925651·같은 값이었다. 같은 시간에 체인 블록은 11925653·11925659로 나아갔다. 응답의 단가는 wei였고 `baseFeePerGas` "19"는 체인 base fee(18~19 wei)와 맞았다. |
| R17 | (가속 수수료와 상한) 두 벤더 모두 보내기 전 검사(추정·base fee 5 gwei 이하)를 통과했다. Fireblocks 정리 가속도 상한 검사(HIGH 5 gwei 이하, HIGH × gas 한도 0.0005 ETH 이하)를 통과했다. 실제 비용은 상한보다 훨씬 작았다. |

## 읽는 법

- R2·R3: Fireblocks `feeInfo.gasPrice`는 gwei로 읽으면 **유효 단가**와 같거나(T2-r) 거의 같았다(T1, 10^-7 wei 차이 — 원인 미확인). 다만 블록 정보가 보인 뒤에만 나와서, 정체(블록 밖) 판단에는 쓸 수 없었다. ADR-0056 결정 2 ⓒ의 Fireblocks 재료(`feeInfo.gasPrice`)는 이번 관찰대로라면 정체 중에 늘 "판단 불가"가 된다.
- R4·R5: 블록 전 `networkFee`는 gas 한도 × 최대 단가와 같았다. 하지만 거래 응답에 `gasLimit`이 없어서, 벤더 응답만으로 단가를 따로 꺼낼 수 없었다(체인 RPC는 판단에 쓰지 않는다 — ADR-0005 결정 4).
- R9: Fireblocks 가속 거래의 gas 한도가 원 거래보다 컸고, 최대 단가도 확인 때 HIGH 추정보다 조금 높았다. "HIGH 추정 × 원 거래 gas 한도"는 이번 실행에서 가속 거래의 비용 상계가 아니었다.
- R11: 두 벤더 모두 정상 거래의 ⓑ는 3분 안에 풀렸다(시험이 처음 txHash·`Broadcasted`를 본 때부터 Fireblocks 약 35초, Dfns 약 74·86초). 다만 각 1~2건이고, 블록이 거의 빈 테스트넷의 관찰이다.
- R13·R15: Dfns `details.maxFeePerGas`는 최대 단가(wei)였다. 그런데 기본 Standard로 보낸 전송도 그 값이 standard 추정보다 낮게 나왔다. "details.maxFeePerGas < standard maxFeePerGas"로는 정상과 정체를 가를 수 없었다. 이유(전송 때 쓴 추정이 시험이 읽은 추정과 다름, 추정이 갱신되지 않음 — R16 — 등)는 확인하지 않았다.
- 이 시험이 답하지 않은 것: Dfns 실제 정체, 혼잡한 네트워크(base fee가 의미 있는 값일 때), Fireblocks `maxFee` 동작, Dfns Speed Up의 10% 인상 성분·비용 산식 전제(T13), Base, 온프렘.
