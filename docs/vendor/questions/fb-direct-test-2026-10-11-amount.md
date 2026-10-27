# 기록 — Fireblocks 직접 시험 다시 읽기: 들어온 거래와 웹훅의 금액 표기 (M2 금액 관문, 2026-10-11)

> M2 금액 관문(설계 m2-events.md 금액 줄 — `amountInfo.amount × 10^decimals`가 정확히 정수일 때만 최소 단위로 바꾼다)에 필요한 사실을 새 실행 없이 이미 있는 원 기록에서 다시 읽었다. vendor-qa가 2026-10-11(KST) 원 응답을 직접 읽고, 공개 Sepolia RPC로 영수증 하나를 다시 조회했다.
> 읽은 원 기록(메인 작업 트리, 빌드 산출물, 커밋하지 않음):
> - 묶음 D 2단계 `bcm-provider/build/contract/fireblocks/deposit/20261007T003612Z-e0ae6bc5/`(fb-direct-test-2026-10-07-fq17.md — 목적지 vault로 거른 거래 목록 응답 call-002, 2026-10-07T00:36:17Z).
> - 묶음 H `bcm-provider/build/contract/fireblocks/lastupdated/20261010T162224Z-2d669695/webhook-dump.json`(fb-direct-test-2026-10-10-h.md — Worker가 받은 Webhooks v2 원문).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A~H와 같은 workspace), Ethereum Sepolia, USDC_ETH_TEST5_0GER(decimals 6 — FB-ASSET-05). KRWK(decimals 18) 거래는 원 기록에 없다.
> 관찰은 이 workspace의 거래 두 건(묶음 D의 목적지 쪽 거래 1건, 묶음 H의 거래 1건)이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 근거 ID는 아직 없다 — 이 기록을 출처로 등록한 근거는 없고, FB-TX-33(명세 근거)의 메모가 R4를 관찰 참고로 가리킬 뿐이다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | (원 기록) 묶음 D 2단계 call-002 — `GET /v1/transactions?…&destType=VAULT_ACCOUNT&destId=…`(목적지 vault 필터) | 200, 목적지 쪽 거래 1건(source.type `UNKNOWN`, destination.type `VAULT_ACCOUNT`, COMPLETED/CONFIRMED, 확인 3) |
| C2 | 공개 RPC `https://ethereum-sepolia-rpc.publicnode.com`의 `eth_chainId`·`eth_getTransactionReceipt` — C1 거래의 txHash(2026-10-10 17:40Z 무렵 첫 조회, 17:46:30Z 다시 조회해 원 응답 보관 — 메인 작업 트리 `bcm-provider/build/contract/fireblocks/deposit/receipts-20261010/`(chainId.json·receipt-d-stage2.json·rpc.txt, 빌드 산출물, 커밋하지 않음)) | chainId 0xaa36a7(Sepolia). status 0x1, 블록 11859428, 로그 1개(USDC Transfer) |
| C3 | (원 기록) 묶음 H Worker 저장본 — 서로 다른 알림 7건(재전송분 제외)의 `data` | 모두 같은 거래 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | C1의 `UNKNOWN` 출발 거래: `amountInfo` = {amount "0.01", requestedAmount "0.01", netAmount "0.01", amountUSD "0.00999946"}, deprecated 숫자 필드 amount·netAmount·requestedAmount는 JSON 숫자 0.01, `blockchainIndex` "11". |
| R2 | C2 영수증: 그 txHash의 Transfer 로그는 logIndex 11, 값 10000(USDC 최소 단위, decimals 6 → 0.01). R1의 `amountInfo.amount` "0.01" × 10^6 = 10000과 같고 `blockchainIndex` "11"과 logIndex가 같았다. |
| R3 | C3의 7건 모두 `amountInfo.amount` "0.01", `requestedAmount` "0.01"(SUBMITTED부터), `netAmount` "0.01"(BROADCASTING부터). 금액 문자열은 모두 지수 표기·부호·천 단위 구분자·뒤쪽 0 없이 소수점 표기였다. |
| R4 | C3의 같은 웹훅 원문에서 `feeInfo.networkFee`는 문자열 "0.00005464400109288"(소수 17자리, BROADCASTING·CONFIRMING 확인 0)과 "0.000053847000861552"(소수 18자리, CONFIRMING 확인 1·COMPLETED), `feeInfo.feeUSD`는 소수 29·30자리 문자열이었다. 같은 알림의 deprecated 숫자 필드 `fee`·`networkFee`는 따옴표 없는 JSON 숫자 리터럴 0.00005464400109288·0.000053847000861552(소수점 표기)였다. |

## 읽는 법

- R1·R2: 외부에서 들어온 것으로 보이는 거래(source `UNKNOWN`)에서 `amountInfo.amount`가 체인의 실제 Transfer 값과 같았다(1건). 다만 이 거래는 같은 workspace의 다른 vault가 ONE_TIME_ADDRESS로 0.01을 보낸 것이라 요청 금액과 받은 금액이 같은 경우다 — 둘이 다를 때 어느 쪽이 나오는지는 이 관찰로 알 수 없다. 문서는 amount를 "requested amount"라고만 한다(FB-TX-14).
- R3: 이번 두 거래의 금액 문자열은 지수 표기 없는 소수였다 — 표기 규칙의 보장은 아니다(문서·OpenAPI는 string까지).
- R4: Webhooks v2 원문의 문자열 필드에 소수 18자리 값이 실제로 실렸다(수수료). 이것은 수수료(FeeInfo) 필드의 관찰이라, 문서의 "`transaction_status_updated` webhooks contain only up to 17 digits past the decimal place when reporting balances"(FB-TX-14 — AmountInfo 절의 주석)가 `amountInfo.amount`에 적용되는지는 이 관찰로 판단하지 않는다. 18자리 **금액**은 아직 본 적이 없다. "0.00005464400109288"은 끝 0이 빠진 18자리 값인지 17자리에서 잘린 값인지 이 관찰로 가를 수 없다. deprecated 숫자 필드는 JSON 숫자라 일반 JSON 파서가 부동소수로 읽으면 자릿수를 잃을 수 있다 — 금액에는 쓰지 않는다(OpenAPI: "Deprecated - please use the `amountInfo` field for accuracy").
- 이 기록이 답하지 않은 것: KRWK(18자리) 금액의 표기·잘림, 요청 금액과 받은 금액이 다른 외부 입금, `netAmount`가 `amount`와 다른 경우.
