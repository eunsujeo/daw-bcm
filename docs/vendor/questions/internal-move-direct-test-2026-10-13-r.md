# 기록 — 직접 시험 묶음 R: BCM 주소끼리 이동의 받는 쪽과 가속 (Fireblocks·Dfns, 2026-10-13)

> M3-B 내부 이동(ADR-0044, 계획 [m3b-internal-move.md](../../design/m3b-internal-move.md) T14 남은 부분·T15·T16)의 재료로, impl이 만든 계약 시험 `FireblocksTokenObservationTest`·`DfnsTokenObservationTest`의 group R을 사용자 승인(2026-10-13)으로 vendor-qa가 impl 창에서 실행했다. 실제 테스트넷 송금(USDC 0.01씩)이 나갔다.
> 실행: Fireblocks 2026-10-13 09:35:48Z~09:43:39Z, Dfns 09:44:09Z~09:48:12Z(r1·r2)·10:14:20Z~10:16:54Z(r3) — 둘 다 완료(complete true, gaps 없음, 정체 거래 남지 않음).
> 환경: Ethereum Sepolia. Fireblocks 테스트넷 workspace의 시험 출발 vault → 시험 받는 vault(목적지 ONE_TIME_ADDRESS), Dfns **SaaS sandbox** 보낸 지갑 → 지갑 A. 둘 다 같은 연결 환경 안의 BCM 주소끼리 이동이다.
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release는 확인하지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/internal-move/20261013T093548Z-f9814673/`(manifest·원 응답 110개)·`…/dfns/internal-move/20261013T094409Z-2f156bea/`(manifest·001~039) — 빌드 산출물, 커밋하지 않음. vendor-qa가 manifest와 원 응답을 직접 읽어 대조했다. 지갑·vault id·주소는 옮기지 않았다.
> 근거: FB-TX-31(R2, 보조 R1·R3·R4)·DFNS-TX-14(R6, 보조 R8·R5)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | (FB r1) 출발 vault → 받는 vault 주소로 USDC 0.01, 보낸 거래·들어온 거래를 끝까지 조회 | 둘 다 COMPLETED |
| C2 | (FB r2) 같은 송금을 `gasPrice` 10 wei(base fee 20 wei의 절반)로 → 정체 확인 → `replaceTxByHash` + feeLevel HIGH + 새 externalTxId로 가속 1회 | 가속 거래 COMPLETED, 원 거래 FAILED |
| C3 | (Dfns r1) 보낸 지갑 → A로 USDC 0.01, 받는 쪽 이력·웹훅 사건 목록 | 둘 다 Confirmed |
| C4 | (Dfns r2) priority Slow로 보낸 직후 Speed Up 1회 | Speed Up 받아들여짐, 가속 거래 Confirmed, 원 전송 Failed |
| C5 | 영수증(Sepolia RPC), 알림·사건 목록, 보낸 지갑 이력 | 200(정체·대체된 원 거래는 영수증 없음) |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (FB r1 — 받는 쪽이 보이는 때) 받는 vault의 들어온 거래는 보낸 거래가 블록에 들어간 뒤에 생겼다 — 벤더 `createdAt`은 송금 응답 약 43초 뒤, 시험이 처음 찾은 것은 약 47초 뒤(서로 다른 시계)(들어온 거래의 첫 조회 CONFIRMING부터 블록 정보 있음). 송금 응답보다 먼저 온 받는 쪽 알림은 없었다(r2 가속 거래도 같음). |
| R2 | (FB — 레그 번호가 나오는 때) 보낸 거래의 `blockchainIndex`는 블록 정보가 없는 동안 없었고 블록 정보가 생긴 뒤 나왔다(r2 가속 거래: CONFIRMING 09:40:16Z 없음 → 09:40:53Z 46). 들어온 거래는 처음부터 블록 정보·`blockchainIndex`가 있었다. 보낸·들어온 거래의 `blockchainIndex`가 같았다(r1 42, r2 가속 46 — 각각 영수증 Transfer logIndex 0x2a·0x2e와 같음). 들어온 거래 `index`는 0. |
| R3 | (FB — `sourceAddress`) 들어온 거래는 CONFIRMING·COMPLETED 모두 출발 vault 주소였다. 보낸 거래는 SUBMITTED·QUEUED 때 빈 문자열이었고, r2 가속 거래는 **블록 정보 없는 CONFIRMING(09:40:16Z)에도 빈 문자열**이었다가 블록 정보가 생긴 CONFIRMING부터 출발 주소였다 — 원 거래 r2·r1의 블록 정보 없는 CONFIRMING은 출발 주소였다. |
| R4 | (FB r2 — 가속 때 받는 쪽) 정체된 원 거래(블록에 들어가지 않음)에는 받는 vault의 들어온 거래가 생기지 않았다. 가속 거래에만 들어온 거래가 생겼고(txHash·`blockchainIndex` 46 같음), 원 거래는 가속 채굴 뒤 FAILED/DROPPED_BY_BLOCKCHAIN이 됐다. |
| R5 | (Dfns r1 — 받는 쪽) A의 In 사건(이력·웹훅 `wallet.blockchainevent.detected`)과 보낸 지갑의 Out 사건이 같은 txHash·같은 `index` 59·같은 `from`·`to`였다(영수증 logIndex 0x3b = 59). 받는 쪽 첫 사건 `date`는 송금 응답 뒤였다. |
| R6 | (Dfns r2 — 가속이 이김) Slow 전송을 보낸 직후 Speed Up한 거래(별도 `SpeedUpTransaction`)가 블록 11905266에 들어가 Confirmed가 됐다(`wallet.transaction.confirmed` 09:47:19Z, Get Transaction `dateConfirmed` 09:46:24Z — 블록 시각과 같음). 원 전송은 그 뒤 **`Failed`, txHash = 원 txHash(영수증 없음), `reason` "nonce too low: next nonce 29, tx nonce 28", `replacementId` 있음**이 됐고 `wallet.transfer.failed`가 왔다(09:48:04Z). 받는 쪽 A와 보낸 지갑의 사건은 가속 거래 txHash로만 생겼고 `index` 64가 양쪽 같았다(영수증 logIndex 0x40). 원 txHash로 된 받는 쪽 사건은 없었다. |
| R7 | (T15) 두 벤더 모두 블록이 바뀌어 다시 포함되는 경우는 관찰되지 않았다. |
| R8 | (Dfns r3 — 같은 전송에 Speed Up 두 번, 추가 실행 2026-10-13 10:14:20Z~10:16:54Z, 원 기록 `…/dfns/internal-move/20261013T101420Z-a7f145b6/`) Slow 전송 직후 첫 Speed Up은 받아들여져 가속 거래가 생겼고, 곧바로 부른 둘째 Speed Up은 **HTTP 400 "Transfer already has a replacement transaction: tx-…"**(첫 가속 거래 id를 담음)로 거절됐다 — 가속 거래는 하나만 생겼다(replacementId 하나). 이번에도 가속 거래가 이겨 Confirmed(`dateConfirmed` 10:14:36Z)였고, 원 전송은 원 txHash의 `Failed`("nonce too low: next nonce 30, tx nonce 29")로 끝났다(R6과 같은 모습). 받는 쪽 사건은 가속 거래 txHash로만 생겼다. |

## 읽는 법

- R1·R2: 이번 실행에서 받는 쪽 기록은 송금이 블록에 들어간 뒤에 생겼고, 보낸 쪽 레그 번호도 블록 정보가 생긴 뒤에 나왔다 — 받는 쪽 대조는 보낸 쪽 레그 번호가 나온 뒤에 할 수 있다(그 전엔 기다림).
- R2·R5·R6: 두 벤더 모두 BCM 주소끼리 이동에서 보낸 쪽·받는 쪽 레그 번호가 같았다(묶음 O R3·R4와 같은 모습, 가속 거래 포함).
- R3: Fireblocks 보낸 거래의 `sourceAddress`는 블록 정보 없는 CONFIRMING에서도 비어 있을 수 있었다(가속 거래) — 공개 명세(FB-TX-29)의 'CONFIRMING이면 들어 있다'와 다른 관찰이다. 받는 쪽(들어온 거래)은 늘 들어 있었다.
- R4·R6: 가속 때 받는 쪽에는 이긴 거래 하나만 보였다(묶음 N·O R8과 같음).
- R6: Dfns에서 가속이 이기면 원 전송은 **원 txHash를 가진 Failed**로 끝날 수 있었다(묶음 N에서는 30분 동안 Broadcasted였다). 원 전송의 Failed만 보면 '체인에서 실패한 송금'처럼 보이지만 실제로는 가속 거래로 자금이 나갔다 — 원 전송 상태만으로 송금 실패를 정하면 안 된다(replacementId·가속 거래 상태를 먼저 본다).
- R8: 이번 실행에서 첫 가속 응답을 정상적으로 받은 뒤 같은 전송에 다시 부르자 400으로 거절됐고, 거절 본문이 첫 가속 거래 id를 가리켰다(가속 거래는 하나). 응답을 잃은(결과 불명) 상태에서 다시 부르는 경우는 이번에 실행하지 않았다. Dfns 가속이 이기고 원 전송이 원 txHash의 Failed로 끝나는 모습은 두 번(R6·R8) 나왔다.
- 이 시험이 답하지 않은 것: 응답 유실·결과 불명 뒤 Speed Up을 다시 부를 때의 동작, 재포함(T15), 같은 tx 안 여러 이동(T17 — M5), VAULT_ACCOUNT 목적지, Base, 온프렘.
