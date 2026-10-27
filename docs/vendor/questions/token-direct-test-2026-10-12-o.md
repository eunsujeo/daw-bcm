# 기록 — 직접 시험 묶음 O: 토큰 송금 가속·멱등·내부 이동·가스 부족 (Fireblocks·Dfns, 2026-10-12)

> M3 송금 설계(ADR-0044, `docs/design/m3-transfer.md` 11절 T1~T14)의 재료로, impl이 만든 계약 시험 `FireblocksTokenObservationTest`(O1·O3)·`DfnsTokenObservationTest`(O2·O4)를 사용자 지시로 vendor-qa가 impl 창에서 실행했다. 실제 테스트넷 송금(USDC 소액, 가스)이 나갔다. KRWK는 보내는 쪽에 잔액이 없어 사용자 결정("KRWK 없이 진행")으로 KRWK 경우(T8, T1-krwk)는 빼고 돌렸다.
> 실행 넷(UTC 2026-10-12):
> - O3 Fireblocks(03:15:29Z~03:28:51Z, complete true) — T10·T3·T14·T5(`FB_O3_STEPS=t10,t3,t14,t5`). 그 앞 03:14Z 실행은 KRWK 잔액 검사에서 송금 없이 멈춤.
> - O4 Dfns(03:29:14Z~03:42:21Z, complete true) — T10·T14·T5·T11.
> - O1 Fireblocks(03:43:11Z~03:58:39Z, complete true) — T1 USDC·T2 USDC·T13 USDC + T12 시간열.
> - O2 Dfns(03:59:13Z~07:32:26Z, complete true) — T1 USDC(Slow)·T2 USDC(Fast)·T13 USDC + T7·T4(장시간)·T12.
> 환경: Ethereum Sepolia. Fireblocks API 환경 US의 우리 테스트넷 workspace(시험 출발 vault, 시험 받는 vault, 시험이 새로 만든 가스 없는 vault), Dfns **SaaS sandbox**(보낸 지갑, 받는 지갑 A, 시험이 새로 만든 가스 없는 지갑). 웹훅은 사용자 Fireblocks 콘솔 웹훅·Dfns 사용자 웹훅.
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release는 확인하지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/token-misc/20261012T031529Z-85d7994f/`(O3)·`.../fireblocks/token-replace/20261012T034311Z-32434345/`(O1)·`.../dfns/token-misc/20261012T032914Z-207cbaec/`(O4)·`.../dfns/token-replace/20261012T035913Z-7a070026/`(O2), 각 manifest.json·원 응답·RPC 응답 — 빌드 산출물, 커밋하지 않음. vendor-qa가 manifest 요약이 아니라 원 응답을 직접 읽어 대조했다. 지갑·vault id·주소·웹훅 주소는 옮기지 않았다.
> 근거: FB-TX-26(R2)·FB-TX-27(R6, 보조 R7·R8·R5)·FB-TX-28(R3)·DFNS-HIST-07(R4, 보조 C8)·DFNS-TX-11(R9, 보조 R10·R11·R5·R12·R1)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | (FB O3) T10 USDC 0.01 → 10분 뒤 처음 조회 | 200 |
| C2 | (FB O3) T3 같은 HTTP `Idempotency-Key` 헤더와 같은 externalTxId를 함께 써서 원 요청(0.01·A) → 금액만 0.02로 → 받는 주소만 다른 곳으로, 차례로 create | 세 번 모두 같은 txId·`SUBMITTED` |
| C3 | (FB O3) T14 시험 출발 vault → 시험 받는 vault USDC 0.01, 받는 쪽 들어온 거래 찾기 | 200 |
| C4 | (FB O3) T5 새 vault 생성, USDC 0.01 준비 송금 → 그 vault(ETH 0)에서 A로 USDC 0.005 | 생성·준비 완료, 본 송금 FAILED |
| C5 | (FB O1) T1 USDC 0.01을 `gasPrice` 7 wei(base fee 15 wei의 절반)로 → 정체 확인 → 같은 내용 + `replaceTxByHash` + feeLevel HIGH + 새 externalTxId | 정체, 가속 생성 |
| C6 | (FB O1) T2 USDC 0.01 feeLevel MEDIUM → 곧바로 가속(HIGH, 새 externalTxId) | 둘 다 생성 |
| C7 | (FB O1) T13 USDC 0.01 정체(C5와 같은 방식) → 60초 뒤 판정 신호·HIGH 추정 읽기 → 판정이 '가속'이면 C5와 같은 시험 가속 1회 | 판정 '가속', 가속 생성 |
| C8 | (Dfns O4) T10 USDC 0.01 → 10분 뒤 처음 조회 / T14 보낸 지갑 → A USDC 0.01 / T5 새 지갑에 USDC 0.01 준비 → 그 지갑(ETH 0)에서 A로 USDC 0.005 / T11 웹훅 사건 목록 전체·실패 | 모두 200(T5 본 송금은 Failed) |
| C9 | (Dfns O2) T1 USDC 0.01 priority Slow → Broadcasted 확인 직후(약 2~3초) Speed Up / T2 같은 것을 priority Fast로 / T13 Slow → 60초 판정 → 수수료 추정 읽기 | Speed Up 둘 다 받아들여짐, T13은 가속 안 함 |
| C10 | (Dfns O2) 전송·가속 거래 재조회(T7), 장시간 관찰(T4, 약 3시간 30분), RPC 영수증·거래, 이력, 웹훅 사건 목록 | 200(가속 거래 한 번은 조회 시간 초과) |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (FB T10) 만든 지 10분 뒤 처음 조회한 거래는 이미 `COMPLETED`(`CONFIRMED`, 확인 3)였고 `blockInfo`(blockHeight·blockHash)가 있었다. Dfns(O4 T10)도 10분 뒤 처음 조회에 `Confirmed`이고 `dateBroadcasted`·`dateConfirmed`가 있었다. |
| R2 | (FB T3) 같은 `Idempotency-Key` 헤더와 같은 `externalTxId`를 함께 쓰고 **금액이나 받는 주소를 바꿔 다시 보내도 오류 없이 처음 거래의 txId를 돌려줬고**(`SUBMITTED`), 실제로 나간 것은 처음 내용(0.01, 원래 받는 주소) 하나였다. 바뀐 내용으로 나간 거래는 없었다. |
| R3 | (FB T14 — BCM vault끼리) 받는 vault의 들어온 거래는 `source.type` **`UNKNOWN`**(name "External"), `destination.type` `VAULT_ACCOUNT`였다. 보낸 거래와 들어온 거래의 `blockchainIndex`는 둘 다 "36"이었고 영수증 Transfer 로그의 logIndex 0x24(=36)와 같았다. 들어온 거래의 `index`는 0이었다. |
| R4 | (Dfns T14 — BCM 지갑끼리) 보낸 쪽 Out 사건과 받는 쪽 In 사건의 `index`가 둘 다 "102"였고 `from`·`to`가 같았다. |
| R5 | (가스 부족 T5) Fireblocks: ETH 0인 vault의 USDC 송금은 **`FAILED` + `INSUFFICIENT_FUNDS_FOR_FEE`**, `txHash` 빈 문자열, `blockInfo` 빈 객체. Dfns: ETH 0인 지갑의 USDC 송금은 **`Failed`, `reason` "INTERNAL_ERROR: insufficient funds"**, txHash·`dateBroadcasted`·`dateConfirmed`와 실패 시각 전용 필드는 없었고 `dateRequested`는 있었다. 둘 다 준비로 옮긴 USDC 0.01은 시험 vault·지갑에 남겨 두었다(회수 안 함). |
| R6 | (FB T1 USDC — 정체·가속) `gasPrice` 7 wei로 만든 거래는 체인에 나간 뒤 **`CONFIRMING`·확인 0·블록 정보 없음, RPC 영수증 없음**으로 머물렀다(T12 시간열). 가속(새 externalTxId)은 `COMPLETED`가 됐고 가속 거래의 `replacedTxHash` = 원 거래 txHash, 원 거래는 `FAILED` + `DROPPED_BY_BLOCKCHAIN`이었다 — 묶음 N(ETH)과 같은 모양이 토큰 송금에서도 나왔다. |
| R7 | (FB T2 USDC — 경합) MEDIUM으로 보낸 원 거래를 곧바로 가속했더니 **가속 거래가 이겨** `COMPLETED`, 원 거래는 `FAILED`/`DROPPED_BY_BLOCKCHAIN`이었다. 원 거래가 이기는 경우는 이번에 나오지 않았다. |
| R8 | (FB T13 — 판정 흉내) 정체 거래를 만든 지 62초 뒤 신호 후보(txHash 있음·비종결·`blockInfo.blockHash` 없음·확인 0)가 모두 맞았고 HIGH 추정(`gasPrice` "1.005000013", 단위는 응답에 없음)을 읽었다. 판정은 '가속'이었고 시험 가속 1회로 정체가 풀렸다(가속 거래 `COMPLETED`, 원 거래 `FAILED`/`DROPPED_BY_BLOCKCHAIN`). |
| R9 | (Dfns T1·T2 — 가속 경합) Slow·Fast 둘 다 Broadcasted를 본 직후(조회 기록부터 Speed Up 요청까지 약 2초, 응답까지 약 3초) 부른 Speed Up이 받아들여졌지만(별도 거래 `SpeedUpTransaction`, 새 txHash), **원 전송이 먼저 블록에 들어갔다**(블록 11896353·11896354, RPC 영수증 status 0x1). 전송 객체는 `Confirmed`·**원 txHash**·`replacementId`(진 가속 거래)였고 `wallet.transfer.confirmed`도 원 txHash로 왔다. 가속 거래는 RPC 영수증·거래 모두 없었고, **약 3시간 32분 뒤**(07:31:31Z) `wallet.transaction.failed`, `reason` "nonce too low: next nonce 25, tx nonce 22"(T2는 "… tx nonce 23")가 왔다. 묶음 N(가속이 이김)과 반대 결과다. |
| R10 | (Dfns T13 — 판정 흉내) Slow 전송은 03:59:36Z 블록에 포함됐다(영수증 로그 blockTimestamp — 뒤에 받은 전송 객체의 `dateConfirmed`도 같은 값). 60초 뒤(04:00:34Z) 조회한 전송 객체는 아직 **`Broadcasted`·`dateConfirmed` 없음**이었고, `wallet.transfer.confirmed`는 사건 `date` 04:00:35.935Z였다. 시험은 수수료 상한을 호출 전에 강제할 수 없어 가속하지 않고 판정만 기록했다. |
| R11 | (Dfns T7·T4) 가속 거래 객체는 만든 직후 두 건 모두 조회됐고(`Broadcasted`), T2 가속 거래의 04:25Z 재조회는 시험 쪽 HTTP 시간 초과로 읽지 못했으며, T1 가속 거래는 07:31Z 재조회에서 `Failed`(R9의 reason)였다. 약 3시간 30분 동안 지켜본 세 전송 객체는 `Confirmed` 뒤 바뀌지 않았다. |
| R12 | (Dfns T11) 사용자 웹훅의 사건 목록에 `wallet.transfer.requested`·`broadcasted`·`confirmed`·`failed`가 모두 있었고, 전달 실패(`deliveryFailed=true`) 목록은 비어 있었다 — 이번 기간에 회수할 실패가 없었다. |
| R13 | (FB T14 — `sourceAddress`, 2026-10-13 원 기록 다시 읽어 덧붙임) 보낸 거래는 `SUBMITTED` 때 `sourceAddress`가 빈 문자열이었고 `CONFIRMING` 때 출발 vault 주소였다. 받는 vault의 들어온 거래는 `CONFIRMING`·`COMPLETED` 두 조회 모두 `sourceAddress`가 보낸 거래의 출발 vault 주소와 같았고 `destinationAddress`도 보낸 거래와 같았다(source.type은 UNKNOWN — R3). 원 기록 O3 016·017(보낸 거래)·027·028(들어온 거래). |

## 읽는 법

- R2: 이번 실행에서 Fireblocks는 같은 `Idempotency-Key` 헤더·같은 `externalTxId`의 다른 내용을 오류 없이 처음 거래로 돌려줬다(`externalTxId`만 같을 때의 동작은 따로 보지 않았다). M3 설계의 "같은 키·다른 내용이면 409"는 BCM이 직접 판단해야 한다는 근거 후보다.
- R3·R4: BCM 주소끼리의 이동에서 두 벤더 모두 보낸 쪽·받는 쪽의 이동 번호가 같았다(Fireblocks `blockchainIndex`, Dfns `index`). 내부 이동 받는 쪽 자동 대조(U12 ②)의 관찰 재료다. Fireblocks는 받는 쪽 출발지를 `UNKNOWN`으로 줬지만 들어온 거래의 `sourceAddress`는 출발 vault 주소였다(R13) — 받는 쪽은 `source.type`이 아니라 보낸 주소로 BCM 주소인지 알 수 있었다(이번 실행, 같은 workspace vault 출발).
- R5: 가스 부족 실패는 두 벤더 모두 txHash 없이 실패로 끝났다(이번 실행). Dfns 실패 전송에는 `dateRequested`만 있고 실패 시각 전용 필드는 없었다(DFNS-TX-09의 스키마와 같다).
- R6~R8: Fireblocks 토큰 송금 가속은 ETH(묶음 N)와 같은 모양이었다. T13은 신호 후보 관찰과 승인된 시험 가속이며(60초·HIGH 추정만 기록), 지금 채택한 자동 가속 정책(보통 등급 비교·Sepolia 3분·운영 상한)을 검증한 것은 아니다. 신호 후보는 정체 거래에서 나타났지만, 정상 거래도 브로드캐스트 직후 짧게 같은 모양일 수 있다(이번에는 정체 거래만 판정했다). HIGH 추정의 단위는 응답에 없다.
- R9: Dfns에서 `replacementId`가 있어도 가속이 진 경우가 있었다 — 이긴 거래·확정 거래는 실제로 블록에 들어간 txHash로 판단해야 한다(계약의 REPLACED는 대체 거래가 나왔다는 뜻이고 원 거래가 졌다는 뜻이 아니다). 진 가속 거래의 실패 알림은 몇 시간 뒤에 올 수 있었다.
- R10: 이번 Dfns 전송은 블록에 포함된 뒤 `Confirmed`가 관찰되기까지 약 1분이 걸렸고 그동안 `Broadcasted`였다(Confirmed는 Confirmation Delay 뒤의 상태 — DFNS-ANS-32). '`Broadcasted`·`dateConfirmed` 없음'만으로 정체를 판단하면 정상 전송도 걸린다. Dfns 대기 시간은 이 차이보다 길어야 한다.
- 이 시험이 답하지 않은 것: KRWK(T8 금액 왕복, KRWK 가속), Dfns 정체(Slow도 수 초 안에 확정 — 정체를 만들지 못함), Dfns 가속이 이기는 토큰 송금, Fireblocks 원 거래가 이기는 경합, Base 네트워크, 온프렘.
