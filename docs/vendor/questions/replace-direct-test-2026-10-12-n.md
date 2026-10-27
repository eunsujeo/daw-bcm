# 기록 — 직접 시험 묶음 N: 송금 가속·취소 (Fireblocks RBF·Dfns Speed Up·Cancel, 2026-10-12)

> M3 송금 설계(수수료를 올린 재전송·대체된 txHash·멱등 키)의 재료로, 가속·취소 때 무엇이 바뀌고 어떻게 알려 주는지 보려고 impl이 만든 계약 시험 `FireblocksReplaceObservationTest`(묶음 N)를 사용자 지시로 vendor-qa가 impl 창에서 실행했다. 실제 테스트넷 송금(ETH 0.00001씩)이 나갔다.
> 실행 셋(UTC 2026-10-11, KST 2026-10-12):
> - 실행 1(22:57:31Z~23:07:46Z) Fireblocks F1~F3 — 시험 코드 결함으로 F1만 하고 멈춤(R1). 남은 정체 거래를 실행 3에서 이어 씀.
> - 실행 2(23:07:46Z~23:38:10Z) Dfns D1·D2 — complete false(가속한 전송이 30분 안에 종결되지 않음, R6).
> - 실행 3(23:38:47Z~23:42:05Z) Fireblocks — 결함 수정(main 47a8a591) 뒤 실행 1의 정체 거래에 F2(가속)만, 사용자 승인 — complete true.
> 실행 1·2 앞의 두 번(22:55Z)은 지갑 id 환경 변수가 없어 준비 단계에서 멈췄다(송금 없음, 실행의 수집 기록 없음 — 빈 결과 폴더).
> 환경: Ethereum Sepolia. Fireblocks API 환경 US의 우리 테스트넷 workspace(시험 출발 vault, ETH_TEST5) → Dfns 지갑 A(`ONE_TIME_ADDRESS`), Dfns **SaaS sandbox**(보낸 지갑 → 지갑 A). 웹훅은 사용자 Cloudflare Worker 저장본(Fireblocks 콘솔 웹훅, Dfns 사용자 웹훅).
> 관찰은 이 workspace·sandbox·이 시점의 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release는 확인하지 않았다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/replace/20261011T225731Z-ac3f4e91/`(실행 1, 001~015)·`.../fireblocks/replace/20261011T233847Z-2d1a436a/`(실행 3, 001~023)·`.../dfns/replace/20261011T230746Z-7a165409/`(실행 2, 001~027), 각 manifest.json, Worker 저장본(142건, scratchpad) — 빌드 산출물·커밋하지 않음. vendor-qa가 manifest 요약이 아니라 원 응답·RPC 응답·저장본 본문을 직접 읽어 대조했다. 지갑 id·주소·웹훅 주소는 옮기지 않았다.
> 근거: FB-TX-23(R3, 보조 R2·R4·R5·R8)·DFNS-TX-07(R6, 보조 R7·R8)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | (Fireblocks, 실행 1) F1 — createTransaction ETH 0.00001, `gasPrice` 12 wei(그때 base fee 24 wei의 절반), externalTxId X1 | 거래 생성(SUBMITTED). 1초 뒤 시험 코드가 정리용 Drop을 불러 HTTP 500 code 1440 "Failed dropping transaction with id …" |
| C2 | (Fireblocks, 실행 3) F2 — 같은 자산·출발·목적지·금액 + `replaceTxByHash`(F1 txHash) + feeLevel HIGH + externalTxId X1(같은 값) | HTTP 400 code 1438 "The external tx id that was provided in the request, already exists" |
| C3 | (Fireblocks, 실행 3) F2b — C2와 같고 externalTxId만 새 값 | 거래 생성, 약 48초 뒤 COMPLETED |
| C4 | (Dfns, 실행 2) D1 — Transfer Asset Native 0.00001, priority Slow, externalId → Broadcasted 확인 직후 Speed Up Transfer | 둘 다 받아들여짐 |
| C5 | (Dfns, 실행 2) D2 — 같은 송금 → Broadcasted 확인 직후 Cancel Transfer | 둘 다 받아들여짐 |
| C6 | 각 거래·전송 다시 조회, Sepolia RPC 영수증·거래, 받는 지갑 A·보낸 지갑 이력, Dfns 웹훅 사건 목록, Fireblocks 알림 목록, Worker 저장본 | 모두 200(영수증·거래 없음은 `result: null`) |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (실행 1 결함) Fireblocks는 브로드캐스트 전 거래의 `txHash`를 빈 문자열 `""`로 줬다(SUBMITTED·QUEUED 때). 시험 코드가 빈 문자열을 "있음"으로 보고 영수증을 물어 RPC 오류(-32602)로 멈췄고, 정체 판정 전에 정리 Drop을 불렀다 — Drop은 code 1440으로 실패했다. 그래서 F2·F3는 실행 1에서 하지 않았다(결함은 main 47a8a591에서 고침). |
| R2 | (Fireblocks 정체) F1은 `gasPrice` 12 wei로 만들었지만 체인에 나간 거래는 type 0x2(EIP-1559)였고 `maxFeePerGas`·`maxPriorityFeePerGas`가 모두 12 wei였다(RPC 거래 조회, nonce 24). base fee 24 wei보다 낮아 블록에 들어가지 않았다. 이 상태에서 Fireblocks는 거래를 **`CONFIRMING`(하위 상태 `PENDING_BLOCKCHAIN_CONFIRMATIONS`, 확인 0, txHash 있음)**으로 두었다 — 웹훅도 BROADCASTING → CONFIRMING(확인 0)까지 왔다. 실행 1의 조회·받은 웹훅과, 약 41분 뒤 가속 전 실행 3의 재개 조회에서 모두 `CONFIRMING`·확인 0·`blockInfo.blockHash` 없음이었다(그 사이 원 거래의 상태 웹훅은 없었다 — 사이의 모든 순간을 조회한 것은 아니다). |
| R3 | (Fireblocks 가속 — 멱등 키) 같은 `externalTxId`로 가속하면 **거절됐다**(HTTP 400 code 1438 "already exists"). 새 값으로 보내야 가속 거래가 만들어졌다. |
| R4 | (Fireblocks 가속 — 연결) 가속 거래(F2b)는 원 거래와 같은 nonce 24로 블록 11895061에 들어갔고(영수증 status 0x1, type 0x2, 받는 주소·값 같음) COMPLETED(확인 3)가 됐다. 가속 거래의 **`replacedTxHash`는 원 거래의 txHash**였다(txId가 아님). 이 값은 조회 응답뿐 아니라 가속 거래의 **웹훅 본문에도 처음(`transaction.created`, SUBMITTED)부터** 있었다. 종류(`operation`)는 TRANSFER였다. |
| R5 | (Fireblocks 원 거래의 끝) 가속 거래가 블록에 들어가고(블록 시각 23:39:12Z) 약 2분 40초 뒤 원 거래는 **`FAILED` + `DROPPED_BY_BLOCKCHAIN`**(확인 0, 블록 정보 없음)이 됐고 그 웹훅이 왔다(23:41:51Z 수신). 원 txHash는 RPC에서 영수증·거래 모두 없었다. 원 거래 객체에는 가속 거래를 가리키는 필드가 없었다. |
| R6 | (Dfns 가속) Speed Up은 **별도 거래 객체**(`tx-…`, `requestBody.kind` `SpeedUpTransaction`, `externalId` "<전송 id>/speed-up")로 만들어졌고 새 txHash를 가졌다. 이 거래가 원 전송과 같은 nonce 17로 블록 11894905에 들어가 `wallet.transaction.confirmed`가 왔다. 원 전송 객체에는 `replacementId`(그 거래 id)가 생겼지만 **`status`는 Broadcasted, `txHash`는 원 값 그대로**였고, 시험이 지켜본 30분 동안 종결되지 않았다(마지막 원 응답 23:08:02Z, 시험 판정 leftPending). 사건 목록(23:38:10Z까지)에 그 전송의 `wallet.transfer.confirmed`·`failed`는 없었다. 원 txHash는 RPC에서 영수증·거래 모두 없었다. |
| R7 | (Dfns 취소 — 경합) Cancel도 별도 거래 객체(`CancelTransaction`)로 받아들여졌지만 원 전송이 먼저 블록 11894905에 들어가 전송은 Confirmed(`wallet.transfer.confirmed`)가 됐고, 취소 거래는 `wallet.transaction.failed`가 됐다(사건 `date` 기준 전송 confirmed 23:09:05Z → 취소 failed 23:10:35Z, 약 1분 30초). 원 전송 객체에도 `replacementId`(실패한 취소 거래)가 남았다. 가속·취소 요청 본문의 `signedTx`는 원 거래의 서명 데이터였다(해독: 같은 nonce·받는 주소·값). |
| R8 | (받는 쪽) 두 벤더 모두 받는 지갑 A의 Dfns 이력·detected 웹훅에는 **블록에 실제로 들어간 거래의 txHash만** 나타났다 — Fireblocks 가속은 새 txHash, Dfns 가속은 새 txHash, Dfns 취소 경합은 원 txHash. 대체된 txHash는 나타나지 않았다. |
| R9 | (Dfns 가속 거래 객체의 시각 — 2026-10-13 Worker 저장본을 다시 읽어 덧붙임) 가속 거래(`SpeedUpTransaction`)의 웹훅 본문 `data.transactionRequest`는 `wallet.transaction.broadcasted`(사건 `date` 23:07:55.120Z)에서 `Broadcasted`·`dateBroadcasted` 23:07:55.107Z·`dateConfirmed` 없음, `wallet.transaction.confirmed`(사건 `date` 23:09:05.220Z)에서 `Confirmed`·`dateBroadcasted` 같은 값·**`dateConfirmed` 23:08:00.000Z**였다 — 블록 11894905의 시각(받는 쪽 이력 `timestamp` 23:08:00Z, R8)과 같았다. 가속 거래 객체를 Get Transaction으로 직접 조회한 기록은 이 실행에 없다(웹훅 본문만). |

## 읽는 법

- R2: Fireblocks의 `CONFIRMING`은 "블록에 들어감"을 뜻하지 않을 수 있다 — 이번에는 mempool에 걸린 거래가 확인 0으로 `CONFIRMING`이었다. 송금 쪽에서 블록 포함을 상태 이름만으로 판단하지 않고 블록 정보(blockHash·확인 수)를 함께 보는 것을 M3 설계에서 검토한다. 입금 쪽(M2)은 블록 해시·레그 키를 확인하고, 없으면 기록만 하거나 보류한다.
- R3: 가속 거래에는 원본과 다른 `externalTxId`가 필요했다 — CSM 회신(FQ-08 ③ "I believe you can use the same ID")과 이 workspace의 결과가 다르다. 이번 실행에서는 같은 키가 거절됐으므로, M3에서 DAW-CORE 멱등 키를 `externalTxId`로 쓴다면 가속 거래용 키를 따로 정하는 설계를 검토한다.
- R4·R5: 이번 실행에서 Fireblocks의 원 거래와 가속 거래를 잇는 값은 가속 거래의 `replacedTxHash`뿐이었다(원 거래 쪽에는 없음). 원 거래는 `FAILED`/`DROPPED_BY_BLOCKCHAIN`이 됐으므로, M3에서는 이것만으로 송금 실패를 정하지 않고 같은 nonce의 가속 거래 결과를 함께 보는 방식을 검토한다.
- R6·R7: 이번 실행에서 Dfns 가속한 송금의 완료는 전송 객체로 알 수 없었다(Broadcasted에 머묾). M3에서는 `replacementId`가 가리키는 거래의 상태·txHash로 따라가는 방식을 검토한다. 취소는 경합에서 질 수 있었고, 그때 원 전송이 완료됐다.
- R8: 이번 세 이동(모두 native ETH)에서 받는 쪽에는 실제로 들어간 txHash 하나만 나타났다 — 입금 설계에 추가 변경이 필요한 사례는 보지 못했다.
- 이 시험이 답하지 않은 것: Fireblocks Drop(F3, 이번에 하지 않음), 토큰(ERC-20) 송금의 가속, Dfns 가속 거래가 실패할 때 전송 객체의 모습, Dfns 전송 객체가 30분 뒤에라도 바뀌는지, `CONFIRMING`·확인 0이 다른 네트워크·조건에서도 같은지, 온프렘(DQ-27).
