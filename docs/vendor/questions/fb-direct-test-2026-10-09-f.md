# 기록 — Fireblocks 직접 시험 묶음 F: vault 사이 USDC 이동과 목적지 기준 거래 목록 (FQ-15, 2026-10-09)

> M2 착수(2026-10-09)로 impl이 만든 계약 시험 `FireblocksWebhookOrderObservationTest`(묶음 F)를 사용자가 실행했다 — 2026-10-09 14:34:45Z~15:06:58Z(KST 23:34~10-10 00:06), 완료(complete true).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A~E와 같은 workspace). 수집 방식은 원 HTTP 요청·응답 그대로(raw-http). 네트워크 Ethereum Sepolia, 자산 USDC_ETH_TEST5_0GER, 금액 0.01, 3회(간격 30초), 관찰 창 30분.
> 시험의 원래 목적은 웹훅 순서(FQ-04)도 함께 보는 것이었으나, 웹훅을 받는 다른 서비스의 DB를 조회할 수 없어(조회한 DB의 콜백 테이블이 0건 — 수신 서버와 다른 DB로 보임) 웹훅 쪽 관찰은 없다. FQ-04는 이 기록으로 답하지 않는다.
> 관찰은 이 workspace·이 시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/order/20261009T143445Z-7945c50f/`(manifest.json·f-summary.json·call-001~102, 빌드 산출물, 커밋하지 않음). vendor-qa가 원 호출 기록을 직접 읽어 아래 값을 집계했다. workspace id·주소·키는 옮기지 않았다.
> 근거: FB-TX-09(R1, 보조 C2·C4)·FB-TX-11(R3, 보조 C3·C5)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | `POST /v1/vault/accounts` + `POST /v1/vault/accounts/{id}/USDC_ETH_TEST5_0GER` | 200 — 목적지 vault 106과 USDC 자산 wallet |
| C2 | `POST /v1/transactions` 3회 — 출발 vault에서 vault 106으로(`source`·`destination` 모두 `VAULT_ACCOUNT`) | 모두 200, 거래 1b22081c-…, 9b0f1e51-…, 1895b5e7-… |
| C3 | 출발 거래 상태 조회(`GET /v1/transactions/{id}`, 7회) | 세 거래 모두 COMPLETED(subStatus CONFIRMED, 확인 3) |
| C4 | `GET /v1/transactions?destType=VAULT_ACCOUNT&destId=106&after=…&before=…&limit=500`, 30분 동안 88차례 | 모두 200, 차례마다 끝까지 수집 |
| C5 | (시험 밖) 공개 RPC `https://ethereum-sepolia-rpc.publicnode.com`(`eth_chainId` 0xaa36a7, Sepolia)의 `eth_getTransactionReceipt` — C2 세 거래의 txHash. impl 조회 2026-10-09T17:50:40Z~17:50:41Z(폴더 이름은 시작, rpc.txt는 끝), 원 응답 메인 작업 트리 `bcm-provider/build/contract/fireblocks/order/receipts-20261009T175040Z/`(chainId.json·receipt-*.json·rpc.txt, 빌드 산출물, 커밋하지 않음). vendor-qa도 같은 endpoint로 따로 조회해 같은 값을 보았다(원 응답 미보관). | 모두 영수증 있음, 블록 11877979·11877982·11877985, 각 거래에 USDC 컨트랙트 Transfer 로그 1개 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | C4의 88차례 모두에 C2의 세 거래가 **같은 id**로 나왔고(각 88회), 그 밖의 거래는 0건이었다. 세 행 모두 source.type `VAULT_ACCOUNT`, destination.type `VAULT_ACCOUNT`, operation `TRANSFER`, assetId USDC_ETH_TEST5_0GER, status COMPLETED였다. |
| R2 | 출발 거래 상태 변화(조회 시각 기준, 3번째 거래): QUEUED → CONFIRMING(PENDING_BLOCKCHAIN_CONFIRMATIONS, 확인 0) → COMPLETED(CONFIRMED, 확인 3), 요청 뒤 약 64초. 1번째 거래는 첫 조회부터 COMPLETED, 2번째 거래는 첫 조회가 CONFIRMING이라 그 앞 상태를 보지 못했다(세 건을 다 보낸 뒤부터 조회). |
| R3 | C3의 완료 응답 세 건에서 `index`는 모두 0, `blockchainIndex`는 "24"·"34"·"47"이었다. C5 영수증의 Transfer 로그 logIndex가 각각 24·34·47로 같았고, 블록 안 거래 순번(transactionIndex 13·15·14)과는 달랐다. 응답 `blockInfo.blockHeight`는 영수증의 블록 번호와 같았다. 응답에 `logIndex` 필드는 없었다. |

## 읽는 법

- R1: vault 사이 이동은 C4 조건(목적지 vault 필터·지정한 창·88차례)의 목록에 출발 거래와 같은 id로 나타났고, 그 목록에 다른 id의 거래는 보이지 않았다 — 별도 거래가 생기지 않았다는 증명은 아니다. 묶음 D(fb-direct-test-2026-10-07-fq17.md R1)에서는 `ONE_TIME_ADDRESS`(주소)로 보냈을 때 목적지 쪽 목록에 다른 id·source.type `UNKNOWN`의 거래가 있었다 — 목적지를 `VAULT_ACCOUNT`로 지정한 F와 주소로 지정한 D에서 목적지 쪽 목록의 모습이 달랐다(원인은 이 관찰로 알 수 없다, 각 1회 관찰).
- R1: 목적지 기준 목록 조회로 vault 사이 이동을 찾을 수 있었다. 외부에서 들어온 입금을 같은 방식으로 빠짐없이 찾을 수 있는지(FQ-15의 보장)는 이 시험으로 알 수 없다.
- R2: 묶음 C의 Ethereum Sepolia USDC(fb-direct-test-2026-10-07-fq06-07-12.md R2)와 비교하면 CONFIRMING·COMPLETED와 마지막 확인 수 3은 같았고, 관찰된 중간 단계는 달랐다.
- R3: 이번 ERC-20(USDC) 전송 세 건에서는 `blockchainIndex`가 체인의 Transfer 로그 logIndex와 같았다(3/3). 한 거래에 우리 주소로 가는 Transfer 로그가 여럿일 때의 값과 거래 나뉨, native 전송의 값은 보지 않았다.
- 이 시험이 답하지 않은 것: 웹훅 전달 순서(FQ-04), 외부(다른 workspace·외부 지갑)에서 들어온 입금의 모습, 목록 조회의 누락·중복 보장.
