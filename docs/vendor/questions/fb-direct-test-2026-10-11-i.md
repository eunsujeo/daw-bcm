# 기록 — Fireblocks 직접 시험 묶음 I: 소수 18자리 토큰 금액의 `amountInfo` (FQ-22, 2026-10-11)

> M2 금액 관문(FQ-22 — 소수 18자리 금액이 잘리는가, 들어온 거래의 금액)을 묻기 전에 보려고 impl이 만든 계약 시험 `FireblocksAmountObservationTest`(묶음 I, 설계 fb-direct-tests.md 3절 I)를 사용자 지시로 vendor-qa가 impl 창에서 실행했다 — 2026-10-10 18:37:54Z~18:38:49Z(KST 10-11 03:37~03:38), 완료(complete true, gaps 없음). 같은 날 앞선 1회(18:06Z)는 출발 vault에 KRWK 자산 wallet이 없어 송금 전에 멈췄다(자금 이동 없음).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A~H와 같은 workspace), Ethereum Sepolia. 금액 자산은 KRWK 대신 사용자가 출발 vault에 넣은 **`KBKRW_ETH_TEST5_6KCC`**(assetClass FT, `onchain.decimals` 18, ERC20 — KRWK와 다른 컨트랙트, impl이 getAsset으로 읽음)다. 출발 vault 92 → 목적지 vault 106의 EVM 주소로 `ONE_TIME_ADDRESS` 송금 1건. 목적지 vault에는 이 자산 wallet을 만들지 않았다(사용자 결정). 웹훅은 묶음 H의 사용자 콘솔 웹훅, 수신은 사용자 Cloudflare Worker.
> 관찰은 이 workspace·이 시점의 거래 1건이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). KRWK 자체의 관찰은 아니다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/amount/20261010T183754Z-c6409c31/`(manifest.json·i-summary.json·call-001~029 원 요청·응답, `webhook-dump.json` = Worker 저장본 중 이 두 거래의 전달 9건, `receipt/`(chainId.json·receipt.json·rpc.txt) = 공개 RPC 영수증, `jwks-us.json`·`jwks-us.headers.txt` = 서명 검증에 쓴 공개 키 응답 — 빌드 산출물, 커밋하지 않음). vendor-qa가 원 응답의 **본문 텍스트**(JSON 숫자를 부동소수로 읽지 않고)와 Worker 저장본을 직접 읽어 대조했다. workspace id·주소·웹훅 주소는 옮기지 않았다.
> 근거: FB-TX-19(R1, 보조 R2·R3·R4·R5·C2·C6)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가). 이 근거만으로 금액 관문을 열지 않는다(KRWK가 아닌 토큰 1건, 보낸 양 = 받은 양인 경우 — FQ-22).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 결과 |
|---|---|---|
| C1 | `GET /v1/vault/accounts/92/KBKRW_ETH_TEST5_6KCC`(출발 잔액) | 200, available이 금액보다 큼 |
| C2 | `POST /v1/transactions` 본문 `{"operation":"TRANSFER","assetId":"KBKRW_ETH_TEST5_6KCC","source":{"type":"VAULT_ACCOUNT",…},"destination":{"type":"ONE_TIME_ADDRESS",…},"amount":"0.123456789012345678",…}` | 200, 출발 거래 1건(18:38:00Z 응답 기록) |
| C3 | `GET /v1/transactions/{출발 id}` 반복(종료까지) | 모두 200 |
| C4 | `GET /v1/transactions`(목적지 vault 필터) → 같은 txHash의 다른 거래를 찾아 `GET /v1/transactions/{목적지 id}` | 200, 목적지 쪽 거래 1건(source.type `UNKNOWN`) |
| C5 | `GET /v1/webhooks/{id}/notifications?resourceId=…` — 출발·목적지 | 200, 출발 7건·목적지 1건(조회 때) |
| C6 | (시험 밖) 공개 RPC `https://ethereum-sepolia-rpc.publicnode.com`의 `eth_chainId`·`eth_getTransactionReceipt`(2026-10-10 18:39Z 무렵, 원 응답 보관) | chainId 0xaa36a7, status 0x1, 블록 11886375, 로그 1개 |
| C7 | (시험 밖) Worker 저장본을 Cloudflare 관리 API로 받음 | 이 두 거래의 Fireblocks 전달 9건 |
| C8 | (시험 밖) C7의 9건 서명을 US JWKS(200, `cache-control: public, max-age=3600, s-maxage=3600`)로 RS512 검증(묶음 H와 같은 방법) | 아래 R6 |

## 관찰

| # | 관찰 |
|---|---|
| R1 | (출발 거래, 단건 조회 C3) SUBMITTED → PENDING_SIGNATURE → CONFIRMING → COMPLETED. `amountInfo.amount`·`requestedAmount`는 처음부터, `netAmount`는 CONFIRMING부터 문자열 **"0.123456789012345678"**(요청 금액 문자열과 같음, 소수 18자리)이었다. `amountUSD`는 없었다. |
| R2 | (목적지 쪽 거래 C4) 목적지 vault에 이 자산 wallet이 없었는데도 목적지 쪽 거래(source.type `UNKNOWN`, destination.type `VAULT_ACCOUNT`)가 목록·단건에 있었다. `amountInfo`의 amount·requestedAmount·netAmount 모두 "0.123456789012345678", `blockchainIndex` "41". |
| R3 | (영수증 C6) 그 txHash의 로그는 KBKRW 컨트랙트(`0xe64B…8f47`)의 Transfer 1개, logIndex 41, 받는 주소 = 목적지 vault의 EVM 주소, 값 **123456789012345678**(10^18 단위) — R1·R2의 문자열 × 10^18과 정확히 같다. |
| R4 | (deprecated 숫자 필드) 같은 응답·웹훅 본문의 따옴표 없는 JSON 숫자 `amount`·`requestedAmount`·`netAmount`는 모두 **0.12345678901234568**(소수 17자리 — 18번째 자리에서 반올림)이었다(출발 거래의 `netAmount`는 BROADCASTING 전에는 -1). 문자열 `amountInfo`와 다르다. |
| R5 | (웹훅 C7) 출발 거래 7건(transaction.created SUBMITTED → QUEUED → PENDING_SIGNATURE → BROADCASTING → CONFIRMING 확인 0 → CONFIRMING 확인 1 → COMPLETED)과 목적지 쪽 거래 2건(**transaction.created가 CONFIRMING 확인 1**에서 처음 옴 → COMPLETED). 9건 모두 `data.amountInfo`의 문자열이 "0.123456789012345678"(netAmount는 출발 BROADCASTING부터), 같은 알림 id 중복은 없었다. 목적지 쪽 알림은 처음부터 `blockInfo`(블록 11886375)와 `blockchainIndex` "41"이 있었다. |
| R6 | (서명 C8) 9건 모두 detached JWS, 원문 바이트 기준 검증 성공, Legacy 헤더 없음. |

## 읽는 법

- R1·R2·R3: 이 18자리 토큰 거래 한 건에서 `amountInfo`의 문자열은 출발·목적지(외부에서 들어온 쪽 `UNKNOWN`)·웹훅·조회 모두 잘림 없이 18자리였고 체인 Transfer 값과 정확히 같았다. 17자리 값은 **deprecated 숫자 필드**(R4 — 18번째 자리에서 반올림)에서만 보였고 문자열 `amountInfo`는 18자리 그대로였다. FB-TX-14의 "transaction_status_updated webhooks contain only up to 17 digits past the decimal place" 주석(v1 문서 AmountInfo 절의 balances 설명)이 이 현상을 말하는 것인지, 어느 필드에 적용되는지는 이 관찰로 확인되지 않는다. 금액은 `amountInfo` 문자열만 쓴다는 설계(FB-TX-18)와 맞는 관찰이다. 보장은 아니다(FQ-22는 그대로 질문으로 남는다).
- R2: 받는 vault에 그 자산 wallet이 없어도 Fireblocks가 목적지 쪽 거래를 만들었다(묶음 D의 USDC와 같은 모습, 이번은 18자리 토큰). 요청 금액과 받은 금액이 같은 경우다 — 둘이 다를 때 어느 쪽이 오는지는 여전히 모른다.
- R5: 목적지 쪽 거래는 블록에 들어간 뒤(확인 1)에 처음 알려졌다 — 이번 1건의 모습이다.
- 이 기록이 답하지 않은 것: KRWK 컨트랙트 자체, 다른 거래소·외부 지갑에서 들어온 입금, 수수료가 금액에서 빠지는 자산, Base 등 다른 네트워크.
