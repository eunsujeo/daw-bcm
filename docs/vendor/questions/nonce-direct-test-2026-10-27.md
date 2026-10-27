# 기록 — 직접 시험: 벤더의 nonce 배정 (Fireblocks·Dfns, 2026-10-27)

> 두 벤더가 nonce를 어떻게 붙이는지 문서·회신에 없는 부분(동시 제출 순서, 앞 거래가 막혔을 때 뒤 거래, 전파 전 실패 뒤 nonce, 다른 경로가 같은 nonce를 쓸 때, 막힌 거래를 가속 대신 취소할 때)을 보려고 사용자 지시(2026-10-27)로 돌렸다. BCM 코드가 아니라 저장소 밖의 시험 스크립트(`~/Workspace/nonce-test`, Python — 벤더 REST를 직접 부름)로 실행했다. 실제 테스트넷 송금(USDC 0.01씩)이 나갔다.
> 실행: 2026-10-27 05:21:35Z~07:05:12Z(취소 시험 T11~T13은 06:33:49Z부터). 실행자는 조율 세션이다. 두 벤더는 출발 주소가 달라 함께 돌렸고, 한 벤더 안에서는 앞 차례가 끝난 뒤 다음 차례를 보냈다. 끝난 뒤 쓴 주소 모두 nonce `latest`·`pending`이 같다(남은 정체 거래 없음).
> 환경: Ethereum Sepolia, USDC. Fireblocks 테스트넷 workspace(API 환경 US)의 시험 출발 vault와 받는 시험 vault(목적지 ONE_TIME_ADDRESS). Dfns **SaaS sandbox**의 보내는 지갑 → 같은 org의 다른 지갑. 실행하는 동안 base fee는 14~15 wei였다(거의 빈 테스트넷). 체인 값은 Alchemy Sepolia 노드에서 `eth_getTransactionByHash`·`eth_getTransactionCount`(`latest`·`pending`)로 읽었다.
> 관찰은 이 workspace·sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 온프렘 release·Base·메인넷 혼잡은 보지 않았다.
> Dfns Sign and Broadcast(`POST /wallets/{walletId}/transactions`, `kind` `Transaction` — [문서](https://docs.dfns.co/api-reference/wallets/sign-and-broadcast-transaction))는 수수료·nonce를 직접 정한 거래를 만들려고 시험에서만 썼다. BCM이 쓰는 경로가 아니다.
> 원 기록: `~/Workspace/nonce-test/runs/`(실행마다 폴더, 원 요청·응답 번호 파일)·`fb.out`·`fb2.out`·`dfns.out`·`dfns2.out`·`dfns3.out`·`dfns4.out`·`dfns5.out`·`fb3.out`~`fb6.out`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 지갑·vault id·주소·txHash를 옮기지 않았다.
> 근거: FB-TX-41(R1, 보조 R2)·FB-TX-42(R4, 보조 R3·R5·R6)·FB-TX-43(R11)·DFNS-TX-20(R8, 보조 R7·R16)·DFNS-TX-21(R10, 보조 R9·R12)·DFNS-TX-22(R14, 보조 R13·R15)·DFNS-TX-23(R17, 보조 R15)·DFNS-TX-24(R19)·FB-TX-44(R20, 보조 R21·R22)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (FB) 같은 출발 vault에서 USDC 0.01 거래 3건을 동시에 만듦(스레드 3개), 수수료 지정 없음. 시작 전 출발 주소 nonce `latest` 39·`pending` 39 | 3건 모두 `COMPLETED`(R1·R2) |
| T2 | (FB) `gasPrice` 7 wei(base fee 14 wei의 절반)로 거래 하나를 만듦. 체인에 블록 없이 보인 뒤 수수료 지정 없는 거래 하나를 더 만듦. 4분 지켜본 뒤 정체 거래를 `replaceTxByHash`·`feeLevel` HIGH로 한 번 가속 | 정체 → 뒤 거래도 블록에 못 들어감 → 가속 뒤 함께 들어감(R3~R6) |
| T3 | (Dfns) 같은 지갑에서 USDC 0.01 전송 3건. 사용자 액션 토큰을 먼저 받고 POST만 동시에 보냄. 시작 전 nonce `latest` 35·`pending` 35 | 3건 모두 `Confirmed`(R7·R8) |
| T4 | (Dfns) ETH가 없는 지갑(USDC 0.04, nonce 0)에서 USDC 0.01 전송 | 생성 응답부터 `Failed`(R9) |
| T5 | (Dfns) T3의 지갑에서 T4 지갑으로 ETH 0.0002 전송, `Confirmed` 뒤 T4와 같은 USDC 0.01 전송을 새 `externalId`로 | 둘 다 `Confirmed`(R10) |
| T6 | (FB) ETH 0.00003뿐인 받는 시험 vault(nonce 0)에서 출발 vault 주소로 USDC 0.01. 실패 뒤 출발 vault에서 ETH 0.0002를 넣고 같은 거래를 새 `externalTxId`로 | 첫 거래 `FAILED`, 다시 보낸 거래 `COMPLETED`(R11) |
| T7 | (Dfns) Sign and Broadcast로 USDC 0.01, `maxFeePerGas`·`maxPriorityFeePerGas` 7 wei(base fee 15 wei의 절반), gas 한도 지정 없음 | 생성 응답부터 `Failed`(R12) |
| T8 | (Dfns) T7을 gas 한도 100000을 넣어 다시. 3분 지켜본 뒤 같은 지갑에서 보통 USDC 전송 하나. 4분 지켜본 뒤 정체 거래에 Speed Up(`POST /wallets/{walletId}/transactions/{transactionId}/speed-up`) | 정체 → 뒤 전송도 블록에 못 들어감 → Speed Up 뒤 함께 들어감(R13~R15) |
| T9 | (Dfns) Sign and Broadcast로 `nonce`를 그때 `pending` 값(39)으로 직접 정한 USDC 0.01, 바로 뒤 보통 USDC 전송 | 둘 다 `Confirmed`(R16) |
| T10 | (Dfns) 보통 USDC 전송(nonce 41)을 보내고 바로 Sign and Broadcast로 같은 nonce 41·수수료 2배의 USDC 0.01. 끝난 뒤 보통 전송 하나 더 | 직접 지정 거래 `Confirmed`, 보통 전송 `Failed`, 다음 전송 `Confirmed`(R17·R18) |
| T11 | (Dfns) T8과 같은 방법으로 정체 거래(nonce 45)를 만들고 바로 보통 USDC 전송. 1분 뒤 정체 거래에 Cancel(`POST /wallets/{walletId}/transactions/{transactionId}/cancel`) | 취소 거래·뒤 전송 `Confirmed`, 원 거래 `Failed`(R19) |
| T12 | (FB) T2와 같은 방법으로 정체 거래(nonce 45)와 뒤 거래(46)를 만듦. 1분 뒤 정체 거래에 drop(`POST /v1/transactions/{txId}/drop`, `feeLevel` HIGH). 실패 뒤 `gasPrice` "2"(gwei)로 drop 한 번 더, 또 실패해 `replaceTxByHash` 가속으로 정리 | drop 두 번 모두 `FAILED`(R20·R21) |
| T13 | (FB) 같은 방법으로 정체 거래(nonce 47)와 뒤 거래(48). drop을 `gasPrice` "100"(gwei — 콘솔 Fast 표시 100.099 GWEI와 비슷한 값)으로. 실패 뒤 사용자가 콘솔(Replace stuck transaction → Drop, Fast)에서 drop. 또 실패해 가속으로 정리 | API·콘솔 drop 모두 `FAILED`(R22) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (FB 응답의 nonce) 거래 응답(`GET /v1/transactions/{id}`)의 최상위에 `nonce` 칸(문자열)이 있다. `QUEUED`·`PENDING_SIGNATURE` 응답에는 없었고 txHash가 생긴 첫 `CONFIRMING` 응답부터 있었다. T1·T2·T6의 체인에 나간 거래 8건 모두 그 값이 체인 거래의 nonce와 같았다. `FAILED`(`DROPPED_BY_BLOCKCHAIN`)가 된 정체 거래의 응답에도 원래 nonce(42)가 남았다. |
| R2 | (FB 동시 제출) T1의 3건은 모두 `QUEUED`를 거쳤고 nonce 39·40·41을 빈칸 없이 받았다. 생성 응답이 온 순서(b·a·c)와 nonce 순서(c 39·b 40·a 41)는 달랐다. 39는 블록 12002995, 40·41은 블록 12002996에 들어갔다. 끝난 뒤 nonce `latest` 42·`pending` 42. |
| R3 | (FB 정체) T2의 첫 거래는 생성 약 5초 뒤 `CONFIRMING`(`PENDING_BLOCKCHAIN_CONFIRMATIONS`, 확인 0)과 txHash를 보였고, 체인 노드에는 nonce 42·블록 없음으로 보였다. 이때 출발 주소 nonce `latest` 42·`pending` 43. |
| R4 | (FB 막힌 뒤 거래) 정체 중 만든 두 번째 거래는 기다리지 않았다. 생성 약 2초 뒤 `PENDING_SIGNATURE`, 약 8초 뒤 `CONFIRMING`과 txHash를 보였고 nonce 43이었다. 그 뒤 4분 동안 두 거래 모두 블록에 들어가지 않았고 상태도 `CONFIRMING`(확인 0) 그대로였다(`latest` 42·`pending` 44). |
| R5 | (FB 가속) 정체 거래를 `replaceTxByHash`로 가속하자 새 거래가 `QUEUED` → `CONFIRMING`을 거쳐 nonce 42로 나갔고, 응답에 `replacedTxHash`(정체 거래 hash)가 있었다. 가속 거래(42)와 두 번째 거래(43)가 같은 블록 12003022에 들어가 둘 다 `COMPLETED`(확인 3)가 됐다. 끝난 뒤 nonce `latest` 44·`pending` 44. |
| R6 | (FB 원 정체 거래의 끝) 원 정체 거래는 가속 거래가 `COMPLETED`된 뒤 약 3분 30초(05:27:47Z → 05:31:17Z) 지나 `FAILED`/`DROPPED_BY_BLOCKCHAIN`이 됐다. 그때 체인 노드는 그 hash를 찾지 못했다(`null`). |
| R7 | (Dfns 응답의 nonce) 전송·거래 생성 응답(`Broadcasted`)부터 `details.nonce`(숫자)가 있었고, 체인에 들어간 T3·T5·T8·T9·T10의 전송·거래 11건 모두 체인 거래의 nonce와 같았다. |
| R8 | (Dfns 동시 제출) T3의 3건은 생성 응답부터 `Broadcasted`였고 nonce 35·36·37을 빈칸 없이 받았다. 생성 응답이 온 순서(c·a·b)와 nonce 순서(c 35·a 36·b 37)는 달랐다. 셋 다 블록 12002995에 들어갔다. 끝난 뒤 nonce `latest` 38·`pending` 38. |
| R9 | (Dfns 전파 전 실패) T4는 생성 응답부터 `Failed`·txHash 없음·`reason` "insufficient funds for gas * price + value: have 0 want 78072616229490"이었다. 응답의 `details.nonce`는 그때의 다음 nonce(0)였다. 실패 뒤 그 지갑의 nonce는 `latest` 0·`pending` 0 그대로였다. |
| R10 | (Dfns 실패 뒤 다시 보냄) T5에서 ETH를 받은 뒤 새 `externalId`로 보낸 전송은 nonce 0을 받아 블록 12003007에 들어가 `Confirmed`가 됐다. 끝난 뒤 nonce `latest` 1·`pending` 1. T4의 실패한 전송이 nonce 0을 붙잡아 두지 않았다 — Cancel 없이 다음 전송이 그 nonce를 썼다. |
| R11 | (FB 전파 전 실패) T6의 첫 거래는 생성 약 1초 뒤 `FAILED`/`INSUFFICIENT_FUNDS_FOR_FEE`·txHash 없음이었고 응답에 `nonce` 칸이 없었다. 그 vault의 nonce는 `latest` 0·`pending` 0 그대로였다. ETH를 받은 뒤 다시 보낸 거래는 nonce 0을 받아 블록 12003110에 들어가 `COMPLETED`가 됐다(끝난 뒤 `latest` 1·`pending` 1). |
| R12 | (Dfns 낮은 수수료·gas 한도 없음) T7은 생성 응답부터 `Failed`·txHash 없음·`details.nonce` 없음·`reason` "missing revert data"였다. 그 뒤 T9가 nonce 39(T7 전과 같은 `pending` 값)를 썼다 — T7이 nonce를 쓰지 않았다. |
| R13 | (Dfns 정체) T8의 첫 거래는 생성 응답부터 `Broadcasted`·txHash·`details.nonce` 43(`maxFeePerGas` "7", `gasLimit` "100000")이었다. 그런데 우리 노드는 그 hash를 끝까지(약 12분) 찾지 못했고(`null`), 그동안 nonce `latest` 43·`pending` 43이었다. Dfns 상태는 그동안 `Broadcasted` 그대로였다. |
| R14 | (Dfns 막힌 뒤 전송) 정체 중 보낸 보통 전송은 기다리지 않았다. 생성 응답부터 `Broadcasted`·txHash·nonce 44였다. 우리 노드는 이 hash도 찾지 못했고, 4분 동안 블록에 들어가지 않았다. |
| R15 | (Dfns Speed Up 뒤) 정체 거래에 Speed Up을 부르자 새 거래(`requestBody.kind` `SpeedUpTransaction`)가 nonce 43·`maxFeePerGas` 1000000014로 `Broadcasted`가 됐다. 이 거래(43)와 막혀 있던 전송(44)이 같은 블록 12003169에 들어가 둘 다 `Confirmed`(벤더 `dateConfirmed` 05:56:36Z)가 됐다. 원 정체 거래는 그 뒤 약 5분(06:01:30Z에 처음 봄) 지나 `Failed`·txHash 있음·`reason` "nonce too low: next nonce 45, tx nonce 43"이 됐다. 우리 노드는 원 정체 거래 hash를 찾지 못했다. 끝난 뒤 nonce `latest` 45·`pending` 45. |
| R16 | (Dfns 직접 지정 먼저) T9의 직접 지정 거래는 nonce 39, 바로 뒤 보통 전송은 nonce 40을 받았다. 둘 다 `Confirmed`(블록 12003105·12003106). Dfns 전송이 자기 지갑에서 직접 정해 보낸 nonce를 건너뛰었다. |
| R17 | (Dfns 같은 nonce를 다른 경로가 씀) T10의 보통 전송은 nonce 41·`maxFeePerGas` 1000000015로 `Broadcasted`, 약 1.5초 뒤 만든 직접 지정 거래는 같은 nonce 41·`maxFeePerGas` 2000000030으로 받아들여져 `Broadcasted`가 됐다. 직접 지정 거래가 블록 12003112에 들어가 `Confirmed`(벤더 `dateConfirmed` 05:45:12Z)가 됐고, 보통 전송은 약 2분 30초 뒤(05:47:37Z에 처음 봄) `Failed`·**txHash 있음**·`reason` "nonce too low: next nonce 42, tx nonce 41"이 됐다. 우리 노드는 그 전송의 hash를 찾지 못했다 — 블록에 들어가 revert된 거래가 아니다. |
| R18 | (Dfns 다음 전송) T10 뒤 보통 전송은 nonce 42를 받아 블록 12003125에 들어갔다. |
| R19 | (Dfns Cancel) Cancel은 별도 거래(`requestBody.kind` `CancelTransaction`)로 `Broadcasted`가 됐고 `details`는 nonce 45·받는 곳 = 보낸 지갑 자신·`value` 0·`data` "0x"·`maxFeePerGas` 950000016이었다. 취소 거래(45)와 막혀 있던 뒤 전송(46)이 같은 블록 12003360에 들어가 둘 다 `Confirmed`(벤더 `dateConfirmed` 06:35:00Z)가 됐다. 원 정체 거래는 약 1분 뒤(06:36:02Z에 처음 봄) `Failed`·txHash 있음·`reason` "nonce too low: next nonce 47, tx nonce 45"가 됐고 우리 노드는 그 hash를 찾지 못했다. 원 거래의 USDC는 나가지 않았고 취소 거래의 `fee`는 11400000012000 wei였다. 끝난 뒤 nonce `latest` 47·`pending` 47. |
| R20 | (FB drop — feeLevel HIGH) drop 응답은 `txStatus` SUBMITTED·새 `txId`·`replacedTxHash`(정체 거래 hash)였다. 새 거래는 `operation` TRANSFER·자산 ETH_TEST5·`amount` 0·출발과 목적지가 같은 출발 vault였고 `note`에 "This transaction will cancel a previous transaction: To: (원 받는 주소), asset: USDC_ETH_TEST5_0GER amount: 0.01."이 자동으로 들어갔다. 이 거래는 `QUEUED` 뒤 약 7초 만에 `FAILED`/`INVALID_FEE`가 됐고 txHash가 없었으며 `networkFee`·`fee`가 -1이었다. 원 정체 거래는 `CONFIRMING`(확인 0) 그대로였다. 그때 출발 vault의 ETH는 0.0455(체인 잔액과 Fireblocks `available`이 같음)였다. |
| R21 | (FB drop — gasPrice 2 gwei) 같은 정체 거래에 `gasPrice` "2"로 다시 부른 drop도 같은 모양의 새 거래가 약 10초 만에 `FAILED`/`INVALID_FEE`·txHash 없음이었다. 가속으로 정리하자 가속 거래(45)와 뒤 거래(46)가 같은 블록 12003440에 들어가 `COMPLETED`, 원 정체 거래는 가속 거래 `COMPLETED` 약 2분 30초 뒤 `FAILED`/`DROPPED_BY_BLOCKCHAIN`이 됐다. |
| R22 | (FB drop — gasPrice 100 gwei·콘솔) T13의 API drop(`gasPrice` "100")은 약 10초 만에, 콘솔 drop(Fast)으로 생긴 거래(06:59:43Z 생성, 시험과 다른 사용자가 만듦)는 약 5초 만에 둘 다 같은 모양으로 `FAILED`/`INVALID_FEE`·txHash 없음·`networkFee` -1이었다. 가속으로 정리하자 가속 거래(47)와 뒤 거래(48)가 같은 블록 12003491에 들어갔고, 원 정체 거래는 약 3분 20초 뒤 `DROPPED_BY_BLOCKCHAIN`이 됐다. 끝난 뒤 nonce `latest` 49·`pending` 49. |

## 읽은 것

- R1·R7: 두 벤더 모두 응답에서 거래의 nonce를 읽을 수 있다. Fireblocks는 txHash가 생긴 뒤부터, Dfns는 생성 응답부터다. 블록에 들어간 거래는 그 값이 체인 nonce와 같았다.
- R9·R17: Dfns `details.nonce`는 그 전송이 블록에 들어갔을 때만 "이 전송이 쓴 nonce"다. txHash 없는 `Failed`에는 그때의 다음 nonce가 적혀 있었고 다음 전송이 같은 값을 받아 썼다. 밀려난 전송의 값은 밀어낸 다른 거래가 썼다. 그래서 같은 `details.nonce`를 가진 전송이 둘 이상일 수 있고, 그 nonce를 쓴 것은 블록에 들어간 쪽이다.
- R2·R8: 같은 주소의 동시 제출에서 nonce가 비지 않았다. 요청·응답 순서로 nonce 순서를 짐작할 수 없다.
- R4·R14: 두 벤더 모두 앞 거래가 막혀도 뒤 거래를 바로 서명·전파한다. 결과로 막힌 거래 하나가 그 주소의 뒤 거래를 모두 블록 밖에 붙잡는다. 가속하면 함께 들어간다(R5·R15).
- R6·R15·R17: 밀려난 원 거래의 실패 상태는 대체 거래 확정보다 몇 분 늦게 온다.
- R9·R10·R11·R12: 두 벤더 모두 전파 전 실패는 nonce를 쓰지 않았다.
- R13: Dfns `Broadcasted`·txHash는 우리 노드가 그 거래를 안다는 뜻이 아니었다(base fee보다 낮은 수수료일 때).
- R15·R17: Dfns의 txHash 있는 `Failed`가 블록에 들어가지 않고 같은 nonce의 다른 거래에 밀려난 경우였다. DQ-04 회신(DFNS-ANS-29)의 "txHash가 있으면 채굴된 뒤 revert"와 다르다.
- R19: 취소는 가속과 같은 원리(같은 nonce·더 높은 수수료)다. Dfns Cancel이 이기자 막혀 있던 뒤 전송도 함께 들어갔고, 원 송금의 USDC는 나가지 않았다. 원 거래의 끝 모양은 가속에 밀려날 때와 같았다(txHash 있는 `Failed`, "nonce too low").
- R20·R21·R22: Fireblocks drop은 이 workspace에서 API·콘솔, 수수료 지정 방법과 관계없이 체인에 나가기 전에 `INVALID_FEE`로 실패했다. 원인은 응답에 없다(FQ-27로 문의). 이 workspace에서 막힌 거래를 푼 방법은 가속뿐이었다.
- R16·R17: Dfns 전송의 nonce 배정은 같은 지갑에서 직접 정해 보낸 거래를 건너뛰지만, 이미 배정한 nonce를 다른 경로가 다시 쓰는 것은 막지 않았다. 다른 경로는 nonce를 직접 정한 Sign and Broadcast였다. BCM은 이 경로를 쓰지 않으므로 BCM 안에서는 생기지 않고, 같은 지갑으로 대시보드·다른 API에서 직접 보낼 때만 생긴다. 가속·취소로 원 송금이 밀려나는 것(R15·R19)은 Sign and Broadcast 없이도 생긴다.

## 보지 않은 것

- Fireblocks 정책 거절은 txHash가 없다(사용자 확인 2026-10-27). nonce를 쓰지 않는 것은 가스 부족 실패(R11)와 같은 모양으로 보지만, 거절 뒤 다음 거래의 nonce는 관찰하지 않았다.
- Fireblocks에서 같은 주소를 다른 경로가 함께 쓸 때 — 키를 벤더가 쥐어 바깥에서 같은 nonce를 쓸 경로가 API에 없다.
- 혼잡한 네트워크·메인넷·온프렘 release.
