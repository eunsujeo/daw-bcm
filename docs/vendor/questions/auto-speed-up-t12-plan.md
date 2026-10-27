# 계획 — 직접 시험 T12: 자동 가속의 정체 판정 관찰 (Fireblocks·Dfns, Ethereum Sepolia USDC)

> 상태: **계획 — 아직 실행하지 않았다.** 실행은 아래 "사용자 승인에 필요한 것"을 사용자가 승인한 뒤, 사용자 셸에서만 한다([ADR-0056](../../adr/0056-auto-speed-up.md) 사용자 결정 기록 13 — 그 결정은 실행 승인이 아니다).
> 무엇을 위한 시험인가: 자동 가속을 켜도 되는 조건 가운데 "T12 관찰"과 "비용 산식 전제 관찰"의 일부([ADR-0056](../../adr/0056-auto-speed-up.md) 결정 8의 2·4, [설계 m3-transfer.md](../../design/m3-transfer.md) 11.2 T12 행). 관찰 결과가 포트 모양(우리 거래 단가를 어느 필드에서 어떤 단위로 읽는지)을 정한다 — 그래서 구현 전에 한다.
> 시험 도구: `bcm-provider` 시험 소스의 `FireblocksTokenObservationTest.group T12`([FbStallRun](../../../adapters/bcm-provider/src/test/kotlin/com/whatto/bcm/provider/fireblocks/FbStallRun.kt))·`DfnsTokenObservationTest.group T12`([DfnsStallRun](../../../adapters/bcm-provider/src/test/kotlin/com/whatto/bcm/provider/dfns/DfnsStallRun.kt)), 쓰기 상한 [T12Caps](../../../adapters/bcm-provider/src/test/kotlin/com/whatto/bcm/provider/observation/T12Caps.kt). 태그 `vendor`라 기본 빌드에서 돌지 않고, `-PcontractTest`일 때만 돈다. 필요한 값(지갑·vault·reserve·RPC)이 없으면 아무것도 보내지 않고 멈춘다.
> 관찰은 이 workspace·sandbox·그 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").

## 1. 무엇을 보나

ADR-0056 결정 2의 세 신호와 결정 8의 2·4에서 가져왔다.

| 볼 것 | Fireblocks | Dfns |
|---|---|---|
| ⓐ 비종결 | 상태가 `COMPLETED`·`FAILED`·`CANCELLED`·`BLOCKED`·`REJECTED`가 아님 | 상태가 `Broadcasted` |
| ⓑ 블록 표시 없음 | `blockInfo.blockHash` 없음이고 `numOfConfirmations` 0 ([BlockInfo 명세](https://raw.githubusercontent.com/fireblocks/java-sdk/v34.0.0/api/openapi.yaml) — FB-TX-35) | `Broadcasted`이고 `dateConfirmed` 없음 |
| ⓒ 재료 — 우리 거래 단가·gas 한도 | `feeInfo.gasPrice`(설명 없음 — FB-TX-33), `gasLimit`, `feeInfo` 원문 전체 | `fee`, `details` 원문 전체와 그 안의 gas·fee·nonce·type 키(모양이 체인마다 다름 — DFNS-TX-16) |
| ⓒ 재료 — 지금 추정 | estimate network fee의 `low`·`medium`·`high`마다 `gasPrice`·`baseFee`·`priorityFee`·`networkFee`(단위가 명세에 없음 — FB-TX-32) | Estimate Fees의 `slow`·`standard`·`fast`마다 `maxFeePerGas`·`maxPriorityFeePerGas`(wei — DFNS-FEE-02), `baseFeePerGas` |
| 체인 값(대조용, 시험 도구만 읽음) | 체인 거래의 `type`·`nonce`·`gas`·`gasPrice`·`maxFeePerGas`·`maxPriorityFeePerGas`, 영수증의 `status`·`gasUsed`·`effectiveGasPrice`, 그때 최신 base fee | 같음 |

답을 얻고 싶은 질문:

1. **정상 거래는 대기 시간(3분) 안에 ⓑ가 풀리나?** — 시험이 txHash(Dfns는 `Broadcasted`)를 처음 본 때부터 블록 표시를 처음 본 때까지의 초. BCM의 기준 시각(처음 `BROADCAST`를 기록한 DB 시각 — 사용자 결정 기록 4)을 이 시험 시계로 흉내 낸 값이다.
2. **정체 거래는 3분 뒤에도 ⓐ·ⓑ가 맞고 ⓒ가 "낮음"인가?** — 정체 거래의 ⓐ·ⓑ·ⓒ 시간열.
3. **우리 거래 단가는 어느 필드에, 어떤 단위로 있나?** — 벤더 값과 체인 값을 나란히 놓는다. 그 값이 체인의 `maxFeePerGas`(EIP-1559 최대 단가)와 같은지, `effectiveGasPrice`(실제 유효 단가)와 같은지, 둘 다 아닌지를 사람이 읽는다. gas 한도도 같다(`gasLimit`·`details` ↔ 체인 `gas`).
4. **추정 API 단가의 단위** — Fireblocks 추정 `gasPrice`를 gwei로 읽으면 그때 체인 base fee와 맞는지(Dfns는 문서상 wei).
5. **비용 산식 전제(Fireblocks만, 정리 가속을 보냈을 때)** — 가속 거래 gas 한도 ≤ 원 거래 gas 한도인지, 가속 거래 `maxFeePerGas` ≤ 확인 때 읽은 HIGH 추정 단가인지(ADR-0056 결정 5의 (가)·(나)). Dfns의 (가)·(나)와 10% 인상의 성분은 T13에서 본다.

시험 도구는 ⓒ를 판정하지 않는다. 관찰 줄에는 "두 값이 같은 단위라면" 비교한 참고 값(lower·same-or-higher)만 함께 적는다.

## 2. 정체 거래를 만드는 방법

- **Fireblocks**: 거래 요청의 `gasPrice`에 지금 base fee의 절반을 넣는다(묶음 N·O·R에서 쓴 방법 — [묶음 O 기록](token-direct-test-2026-10-12-o.md) R6). 명세는 `gasPrice`를 "For non-EIP-1559, EVM-based transactions"라고 쓴다(FB-TX-34). 앞선 시험에서 이렇게 만든 거래가 type 0x2로 나갔지만(FB-TX-23) 그것이 이 필드의 적용 범위를 넓히지는 않는다 — **이 방법은 시험 도구에서만 쓰고, 운영 코드의 근거가 아니다.** 명세의 다른 길(`maxFee`)은 문장이 끝나지 않아 동작을 모른다(FB-TX-34) — T13에서 본다. 그래서 이번에도 `gasPrice` 방법을 쓴다(사용자 승인 항목 6).
  - 그 결과 정체 거래의 `feeInfo.gasPrice`는 우리가 넣은 값이 될 수 있다. 정상 거래(수수료 지정 없음)의 값과 나눠 읽는다.
- **Dfns**: 송금 요청에 가스 가격을 넣는 필드가 없다(DFNS-TX-06). priority `Slow`로 보내 본다. 앞선 시험(묶음 O)에서는 Slow도 몇 초 안에 블록에 들어가 정체를 만들지 못했다([묶음 O 기록](token-direct-test-2026-10-12-o.md) R10·읽는 법). 이번에도 못 만들면 그 사실을 남기고, ADR-0056 사용자 결정 기록 8의 대안(정상 전송에서 "가속 안 함"이 나오는지 + T13의 시험 전용 조립)으로 넘어간다. **Dfns T12에서는 Speed Up을 부르지 않는다.**

## 3. 순서

한 벤더씩 따로 돌린다(Fireblocks 먼저, 끝나고 Dfns). 둘 다 같은 연결 환경 안의 BCM 시험 주소끼리 보낸다.

| # | 벤더 | 하는 일 | 끝나는 때 |
|---|---|---|---|
| T1 | Fireblocks | 출발 vault → 받는 시험 vault(`FB_DEST_VAULT_ID`)의 USDC 주소로 **USDC 0.01, 수수료 지정 없음**(BCM 송금과 같음). 보내기 전 검사(4절). 5초마다 거래를 읽고 30초마다 추정을 읽어 관찰 줄을 남긴다. | `COMPLETED` 등 종결, 또는 지켜보기 한도(기본 30분). 종결이 아니면 T2를 보내지 않는다(nonce) |
| T2 | Fireblocks | 같은 곳으로 **USDC 0.01, `gasPrice` = 지금 base fee의 절반**. 정체 관찰 시간(기본 6분 — 3분 대기보다 길게) 동안 T1과 같이 관찰한다. | 블록에 들어가거나 종결되면 "정체를 만들지 못함"을 남기고 종결까지 지켜본다 |
| T2-r | Fireblocks | 정체 관찰 시간이 지나도 정체(txHash 있음·비종결·영수증 없음)면 **정리 가속 한 번**: 같은 내용 + `replaceTxByHash`(원 txHash) + `feeLevel` HIGH + 새 externalTxId. 보내기 직전에 원 거래·추정·base fee를 새로 읽어 가속 상한(4절)을 확인한다. 상한을 넘거나 못 읽으면 보내지 않는다. | 두 거래가 종결되거나 지켜보기 한도 |
| T3 | Dfns | 보내는 지갑 → 받는 지갑 A로 **USDC 0.01, priority 없음**(기본 Standard — BCM 송금과 같음). 보내기 전 검사, 5초·30초 간격 관찰. | `Confirmed` 등 종결, 또는 지켜보기 한도. 종결이 아니면 T4를 보내지 않는다 |
| T4 | Dfns | 같은 곳으로 **USDC 0.01, priority Slow**. 정체 관찰 시간 동안, 그 뒤 종결까지 관찰한다. Speed Up은 부르지 않는다. | 종결 또는 지켜보기 한도 |

끝에 각 txHash의 체인 거래·영수증을 읽어 원문을 남기고, 벤더 값과 체인 값을 나란히 놓은 표(manifest `T12`)와 Fireblocks 정리 가속의 비교 재료(manifest `costPremise`)를 쓴다.

## 4. 금액·횟수·상한 (코드가 단언하는 값)

| 항목 | 값 | 코드에서 |
|---|---|---|
| 건당 금액 | USDC 0.01 | 진입점이 송금마다 단언, 흐름도 시작 때 확인 |
| 원 송금 횟수 | 벤더마다 최대 2건(Fireblocks T1·T2, Dfns T3·T4) | 진입점 횟수 단언(`T12Caps.MAX_SENDS`) |
| 정리 가속 | Fireblocks 최대 1건(T2-r — 같은 nonce 대체라 USDC가 더 나가지 않음), Dfns 0건 | Fireblocks 진입점 단언(`MAX_REPLACEMENTS`, feeLevel HIGH만). Dfns 어댑터에는 Speed Up·다른 쓰기가 없다 |
| 합계 USDC | 벤더마다 최대 0.02, 둘 합쳐 최대 0.04 | 시작 때 잔액이 고른 차례 수 × 0.01 이상인지 확인 |
| 받는 곳 | Fireblocks 받는 시험 vault(`bcm-ct-`, 출발 vault 아님), Dfns 받는 지갑 A만 | 진입점 단언 |
| 보내기 전 검사 | 그 송금이 쓸 등급의 추정 단가(Fireblocks `medium` — gwei로 읽음, Dfns `standard`·`slow`의 `maxFeePerGas`)와 체인 최신 base fee가 **모두 5 gwei 이하**일 때만 보낸다 | `T12Caps.beforeSend` |
| 정체 지정 단가 | base fee의 절반, base fee가 5 gwei 위면 T2를 보내지 않는다 | `T12Caps.stallPriceWei`, 진입점이 다시 단언 |
| 정리 가속 상한 | HIGH 추정(gwei로 읽음) ≤ 5 gwei, 체인 base fee ≤ 5 gwei, HIGH × 원 거래 gas 한도(벤더 `gasLimit`·체인 `gas` 가운데 큰 값) ≤ 0.0005 ETH — ADR-0056 결정 5 테스트넷 상한 그대로 | `T12Caps.beforeReplacement` |
| 가스 ETH(대략) | Fireblocks 약 0.0015 ETH 이하, Dfns 약 0.001 ETH 이하(Sepolia, 위 검사가 통과했을 때의 대략 — 보장 아님) | 실행 전 잔액 확인: Fireblocks는 `FB_O_SOURCE_FEE_RESERVE` 이상, Dfns는 지금 가스 가격 × 600,000 + `DFNS_O_FEE_RESERVE` 이상 |

수수료는 벤더가 정한다. 위 검사는 혼잡할 때 시작하지 않으려는 추정 예산 검사이지 실제 지출 상한이 아니다(ADR-0056 결정 5와 같은 한계). Fireblocks 추정 `gasPrice`를 gwei로 읽는 것은 가정이라(FB-TX-32에 단위 없음) 체인 base fee도 함께 본다.

## 5. 호출 수와 간격

- 벤더 쓰기: Fireblocks 최대 3번(T1·T2·T2-r), Dfns 최대 2번(T3·T4). 결과 불명 쓰기는 다시 보내지 않는다.
- 벤더 읽기: 거래(전송) 5초마다, 추정 30초마다(Fireblocks 추정은 30초 캐시 — FB-TX-32). 송금 하나를 30분 내내 지켜봐도 거래 읽기 약 360번·추정 약 60번이다. 보통은 몇 분 안에 끝난다(앞선 시험에서 정상 거래는 1~2분).
- 체인 RPC(읽기만): 영수증 5초마다, 시간열 행(거래·최신 블록) 15초마다, 끝에 txHash마다 거래·영수증 한 번.
- 걸리는 시간: Fireblocks 약 10~70분(정체 관찰 6분 + 지켜보기), Dfns 약 10~70분.

## 6. 멈추는 규칙

- 401·403·429 → 전체 중단. 정리 쓰기도 하지 않는다.
- 송금·가속의 결과가 불명(5xx·연결 실패·응답 해석 실패) → **다시 보내지 않는다.** Fireblocks 원 송금은 externalTxId로 한 번만 찾고, 가속은 찾지도 않는다. Dfns는 externalId를 기록에 남긴다. 그 뒤 쓰기는 모두 멈추고 manifest `manualCleanup`에 남긴다. **조회로 거래를 찾아도** 결과 불명이었다는 사실은 그대로다 — 찾은 거래는 지켜보기만 하고, 다음 송금·정리 가속은 보내지 않으며 실행은 미완료다.
- 보내기 전 검사(4절)가 하나라도 못 읽거나 넘으면 그 송금과 뒤 쓰기를 하지 않는다.
- 앞 송금(T1·T3)이 지켜보기 한도 안에 종결되지 않으면 뒤 송금(T2·T4)을 보내지 않는다.
- 정리 가속(T2-r)은 같은 차례에 새로 읽은 원 거래가 아직 블록 밖·비종결이고 상한 안일 때만. "비종결"은 가속 직전 응답에서 상태를 `BROADCASTING`·`CONFIRMING`(앞선 시험에서 정체 거래가 보인 상태)으로 읽었을 때만이다 — 상태가 없음·null·빈 값·다른 값이면 "모름"이다. "블록 밖"은 세 가지가 모두 맞을 때다: 벤더 응답에 `blockInfo.blockHash`·`blockHeight`가 없음, `numOfConfirmations`가 0으로 읽힘, 체인 영수증 조회가 **성공해서** 없음이 확인됨. 영수증 읽기 실패·모양이 다름·확인 수 없음도 "모름"이다. "모름"이면 보내지 않고 사람이 정리할 항목에 남긴 뒤 멈춘다. 그때 정체 거래가 남을 수 있다 — 출발 vault의 nonce를 잡으므로 **사람이 Fireblocks 콘솔에서 정리**한다(manifest `manualCleanup`·`leftNotTerminal`).
- 읽기 실패는 빈틈으로 남기고 다음 차례에 다시 읽는다. 오래된 추정으로 판단하지 않는다(읽기 실패 때 지난 추정을 지운다).
- 지켜보기 한도 뒤에도 종결이 아닌 거래·전송은 `manualCleanup`에 남기고 실행은 "미완료"로 끝난다.
- 위 규칙으로 안전하게 멈춘 실행(상한 초과로 안 보냄, 거절, 뒤 차례 생략 포함)도 "미완료"다 — 고른 관찰을 다 하지 못했기 때문이다(manifest `stopped`, `complete` false).
- 이 규칙들은 실호출 없이 가짜 벤더·체인·시계로 시험한다(`FbStallRunTest`·`DfnsStallRunTest`·`T12CapsTest`).

## 7. 기록

- 원 기록: 실행한 작업 트리의 `adapters/bcm-provider/build/contract/fireblocks/stall-t12/{시각}-{접미사}/`·`…/dfns/stall-t12/…` — `manifest.json`(관찰 줄 `rows`, 시각 `times`, 시간열 `timeline`, `T12` 표, `chain`, Fireblocks `costPremise`), 원 응답 `NNN-*.json`. 빌드 산출물이라 커밋하지 않는다.
- 비밀: 모든 원문·manifest·화면 출력은 Fireblocks API key·비밀키, Dfns 토큰, RPC 주소의 키 조각, 웹훅 주소를 가린 뒤 쓴다(기존 묶음과 같은 가림). 기록 문서에는 지갑·vault id·주소를 옮기지 않는다.
- 실행 화면에는 관찰 줄이 한 줄씩 나온다(비밀 없음) — 예: `[t12-fb] t2 … status=CONFIRMING/… conf=0 block=- a=true b=true c(ours … vs medium …, same unit assumed)=lower gasLimit=… receipt=none`.
- 기록 문서: 실행 뒤 `docs/vendor/questions/auto-speed-up-direct-test-<날짜>-t12.md`(이름에 `-direct-test-`, 표 행은 C1·R1처럼)를 만든다. 원 응답을 직접 읽어 대조한다. 근거 등록(ADR-0056 "근거 등록" 7 — kind direct-test)은 등록안만 내고 사용자 승인 뒤에 한다. 등록 뒤 기록 머리 문구를 갱신한다.

## 8. 실행 명령 (사용자 셸)

실행 위치(정함): **리뷰 통과 뒤 main에 병합하고, main 체크아웃 `/Users/mob.bit/Workspace/daw-bcm`에서 실행한다**(키 파일 상대 경로가 저장소 루트 기준이다). 환경 파일은 벤더 파일 하나만 읽는다 — `SEPOLIA_RPC_URL`은 Fireblocks·Dfns 환경 파일에 각각 들어 있다. 아래 시험 전용 값이 그 파일에 없으면 명령 앞에 붙인다.

Fireblocks (T1·T2·T2-r):

```sh
cd /Users/mob.bit/Workspace/daw-bcm && set -a && . /Users/mob.bit/Workspace/daw-bcm/env/fireblocks.env && set +a && \
FIREBLOCKS_SOURCE_VAULT_ID=<시험 출발 vault> FB_DEST_VAULT_ID=<받는 bcm-ct- 시험 vault> FB_O_SOURCE_FEE_RESERVE=<승인한 ETH> \
./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksTokenObservationTest.group T12*'
```

Dfns (T3·T4):

```sh
cd /Users/mob.bit/Workspace/daw-bcm && set -a && . /Users/mob.bit/Workspace/daw-bcm/env/dfns.env && set +a && \
DFNS_SENDER_WALLET_ID=<보내는 지갑> DFNS_RECEIVER_A_WALLET_ID=<받는 지갑 A> DFNS_O_FEE_RESERVE=<승인한 ETH> \
./gradlew :bcm-provider:test -PcontractTest --tests '*DfnsTokenObservationTest.group T12*'
```

- 필요한 값: Fireblocks `FIREBLOCKS_API_KEY`·`FIREBLOCKS_SECRET_KEY_PATH`·`FIREBLOCKS_ENVIRONMENT`·`FIREBLOCKS_SOURCE_VAULT_ID`·`FB_DEST_VAULT_ID`·`FB_O_SOURCE_FEE_RESERVE`, Dfns `DFNS_BASE_URL`(SaaS)·`DFNS_AUTH_TOKEN`·`DFNS_CREDENTIAL_ID`·`DFNS_CREDENTIAL_KEY_PATH`·`DFNS_SENDER_WALLET_ID`·`DFNS_RECEIVER_A_WALLET_ID`·`DFNS_O_FEE_RESERVE`, 공통 `SEPOLIA_RPC_URL`(https). 하나라도 없으면 보내지 않고 멈춘다.
- 선택: `T12_STEPS`(Fireblocks `t1,t2`, Dfns `t3,t4` 가운데 일부 — 기본 전부), `T12_STALL_MINUTES`(기본 6, 4~30), `T12_WATCH_MINUTES`(기본 30, 5~60).
- 실행 전 확인: Fireblocks 출발 vault에 USDC 0.02 이상·ETH가 reserve 이상, Dfns 보내는 지갑에 USDC 0.02 이상·ETH 여유. 받는 쪽이 BCM 시험 주소인지.

## 9. 사용자 승인에 필요한 것

1. **금액** — 건당 USDC 0.01, 벤더마다 최대 0.02(합계 0.04). 가스 ETH는 대략 Fireblocks 0.0015·Dfns 0.001 이하(보장 아님).
2. **횟수** — Fireblocks 송금 2번 + 정리 가속 최대 1번, Dfns 송금 2번(Speed Up 없음). 각 벤더 1회 실행.
3. **사용 지갑** — Fireblocks 시험 출발 vault → 받는 시험 vault(`bcm-ct-`), Dfns SaaS sandbox 보내는 지갑 → 받는 지갑 A. 네트워크 Ethereum Sepolia만.
4. **가스 여유(reserve)** — `FB_O_SOURCE_FEE_RESERVE`·`DFNS_O_FEE_RESERVE` 값(제안: 각 0.005 ETH).
5. **수수료 상한** — 보내기 전 추정·base fee 5 gwei 이하, 정리 가속은 HIGH 5 gwei 이하·HIGH × gas 한도 0.0005 ETH 이하. 넘으면 보내지 않는다.
6. **Fireblocks 정체 만드는 법** — 명세상 non-EIP-1559용인 `gasPrice`(base fee의 절반)를 시험 도구에서만 쓴다(묶음 N·O·R과 같은 방법).
7. **중단 규칙** — 6절. 특히 결과 불명이면 다시 보내지 않고 조회만, 정리 가속이 상한에 걸리면 정체 거래를 남기고 사람이 콘솔에서 정리.
8. **실행 명령** — 8절(사용자 셸, 리뷰 통과 뒤 main에 병합하고 main 체크아웃에서).

## 10. 이 시험이 답하지 않는 것

- 자동 가속 흐름 전체(대기 → 판정 → 상한 확인 → 가속 → `REPLACED` → `FINALIZED`), 상한 넘음·정지 중 동작, Fireblocks `maxFee` 동작, Dfns 10% 인상의 성분과 가속 거래의 비용 산식 전제 — T13.
- Dfns 실제 3분 정체(만들지 못하면 사용자 결정 기록 8의 위험 수용으로 남음), Base 네트워크, 메인넷 혼잡, 온프렘 release.
- 한 번의 관찰이다 — 정상 거래가 3분 안에 풀리는지는 이번 한 건의 값이다. 더 보려면 `T12_STEPS=t1`(또는 `t3`)로 따로 다시 돌릴 수 있다(다시 승인 필요).
