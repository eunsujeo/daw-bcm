# 기록 — 직접 시험: 배포 안 한 Safe 계산 주소에 Dfns 주소 감시 (2026-11-04)

> Dfns 문서의 주소 감시 조건 "The address must already exist on chain"([Create Address Watch](https://docs.dfns.co/api-reference/address-watches/create-address-watch), 2026-11-04 확인)이 체인 활동 없는 계산 주소를 막는지 보고, 그 주소로 들어온 입금이 감시에 보이는지 보려고 사용자 지시(2026-11-04, Dfns sandbox 실호출 허가)로 impl 세션이 실행했다. 같은 시험에서 Safe 주소를 공식(CREATE2)으로 직접 계산한 값과 팩토리 `eth_call` 값을 비교했다.
> 실행: 2026-11-04 03:35:08Z(첫 RPC 요청)~03:37:34Z(마지막 감시 조회). Worker 저장본은 끝난 뒤 내려받음.
> 환경: Base Sepolia(chainId 84532), Dfns SaaS sandbox. 입금은 Fireblocks 테스트넷 workspace의 시험 vault 92에서 보냄. 온프렘·메인넷은 보지 않았다.
> 계정 재료: SafeProxyFactory v1.5.0 `0x14F2…5e7b`, SafeL2 v1.5.0 `0xEdd1…7C7e`, 주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키(주인 1명·threshold 1), SafeModuleSetup `0x2dd6…5b47`로 Safe4337Module `0x75cf…c226`을 모듈·fallback handler로, saltNonce 2026110401(새 값).
> 웹훅 수신: 사용자 Cloudflare Worker. Dfns는 기존 웹훅(구독 `*`). 시험이 만들거나 지우지 않았다.
> 관찰은 이 sandbox·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T0335*`~`20261104T0337*`(실행마다 폴더)·`runs/dwatch-kv/webhook-dump.json`(Worker 저장본 7건)·`state.json`의 `DWATCH`, 시험 코드 `dwatch.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·웹훅 주소는 기록하지 않았다.
> 시험 2(입금 먼저, 감시 나중 — 사용자 승인 2026-11-04, 쓰기 2건): 실행 2026-11-04 03:52:28Z(첫 RPC 요청)~04:04:21Z(마지막 응답). 새 계산 주소(saltNonce 2026110402, 다른 재료는 같음). 원 기록 `runs/20261104T0352*`~`20261104T0404*`·`runs/dwatch2-kv/webhook-dump.json`(Worker 저장본 6건, 모두 Fireblocks)·`state.json`의 `DWATCH2`, 같은 시험 코드(`KEY=DWATCH2 SALT=2026110402`).
> 시험 3(감시 전 입금이 있는 주소에 새 입금 — 사용자 승인 2026-11-04, 쓰기 1건): 실행 2026-11-04 04:10:58Z(첫 기록된 요청)~04:12:55Z(마지막 응답), 시험 2 주소. 원 기록 `runs/20261104T0410*`~`20261104T0412*`·`runs/dwatch3-kv/webhook-dump.json`(Worker 저장본 7건, 빈 구간 확인 `runs/dwatch-gap-kv/webhook-dump.json` 0건)·`state.json`의 `DWATCH2`(`dep1`·`dep2`), 같은 시험 코드.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 주소 계산 둘 — ① 공식: `salt = keccak256(keccak256(initializer) ++ saltNonce)`, `주소 = keccak256(0xff ++ 팩토리 ++ salt ++ keccak256(proxyCreationCode ++ uint256(singleton)))`의 끝 20바이트. `proxyCreationCode`는 팩토리의 `proxyCreationCode()`를 `eth_call`로 읽음 ② 팩토리 `createProxyWithNonce(singleton, initializer, saltNonce)`를 `eth_call` | R1 |
| T2 | 그 주소의 체인 상태 — `eth_getCode`·`eth_getTransactionCount`·`eth_getBalance`·USDC `balanceOf`(블록 54207212) | R1 |
| T3 | `POST /address-watches` `{"network":"BaseSepolia","address":<T1 주소>}`(03:35:14Z) | R2 |
| T4 | 감시 조회(입금 전) — `GET /address-watches/{id}`·`/assets`·`/history`·`/blockchain-events` | R3 |
| T5 | 입금 — vault 92 → 그 주소 USDC 0.01(`ONE_TIME_ADDRESS`). 계정은 배포하지 않음 | 거래 `0xb9cd…6e27`, 블록 54207310(03:35:30Z), logIndex 0, 뒤에도 `eth_getCode` `0x` |
| T6 | 감시 조회(입금 약 2분 뒤) — T4와 같음 | R4 |
| T7 | Worker 저장본 받기(`fetch-webhook-kv.py --since 2026-11-04T03:35`) — 7건(Fireblocks 6, Dfns 1) | R5 |
| T8 | (시험 2) 새 계산 주소 — T1·T2와 같은 방법(블록 54212413) | R6 |
| T9 | (시험 2) 입금 먼저 — vault 92 → 그 주소 USDC 0.01 | 거래 `0x5179…fa17`, 블록 54212475(03:52:43Z), logIndex 0, 뒤에도 `eth_getCode` `0x` |
| T10 | (시험 2) 입금 블록 약 70초 뒤 `POST /address-watches`(요청 03:53:52.687Z) | R7 |
| T11 | (시험 2) 감시 조회 셋 — 감시 생성 약 5초·2분·10분 뒤(마지막 조회 시작 04:04:17Z) | R8 |
| T12 | (시험 2) Worker 저장본 받기(`--since 2026-11-04T03:52`) — 6건 | R9 |
| T13 | (시험 3) 새 입금 전 감시 조회(감시 생성 약 17분 뒤) | R10 |
| T14 | (시험 3) vault 92 → 시험 2 주소 USDC 0.01 한 번 더 | 거래 `0xf734…1d5e`, 블록 54218032(04:11:15Z), logIndex 0, 뒤에도 `eth_getCode` `0x` |
| T15 | (시험 3) 새 입금 약 90초 뒤 감시 조회 | R11 |
| T16 | (시험 3) Worker 저장본 받기(`--since 2026-11-04T04:10`) — 7건 | R12 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (주소 계산) 공식 직접 계산과 팩토리 `eth_call`이 같은 주소 `0xdcFd1137CC8e081f7887c115DFaA0384018cEADE`를 냈다. 감시 전 그 주소는 코드 `0x`, nonce 0, ETH 0, USDC 0이었다. |
| R2 | (감시 만들기) 200 — `status` `Active`, `network` `BaseSepolia`, `address`는 소문자로, `dateCreated` 03:35:16.098Z. 오류 없음. |
| R3 | (입금 전 조회) `assets`는 Native SepoliaETH 잔고 "0" 하나, `history`·`blockchain-events`는 빈 목록. |
| R4 | (입금 뒤 조회, 계정 없음 그대로) `assets`에 USDC(`kind` `Erc20`, 컨트랙트 `0x036c…cf7e`) 잔고 "10000"(체인 `balanceOf`와 같음)이 더해졌다. `history`에 한 줄 — `direction` `In`, `status` `Confirmed`, `blockNumber` 54207310, `txHash` = T5, `index` "0"(= logIndex), `kind` `Erc20Transfer`, `from` = vault 92 주소, `value` "10000", `timestamp` = 블록 시각. `blockchain-events`는 빈 목록이었다(11-02 R10과 같음). |
| R5 | (웹훅) Dfns `address_watch.blockchain_event.transfer.confirmed` 1건, `deliveryAttempt` 1, 사건 `date` 03:35:34.249Z, Worker 수신 03:35:34.313Z(블록 뒤 약 4초). `data.blockchainEvent`는 R4 이력 줄과 같은 칸·값, `data.addressWatch`는 R2와 같다. |
| R6 | (시험 2 주소) 공식 직접 계산과 팩토리 `eth_call`이 같은 주소 `0x0f29bD9893c892E5f2877bc54068543d71076606`를 냈다. 입금 전 코드 `0x`, nonce 0, ETH 0, USDC 0. |
| R7 | (시험 2 감시 만들기) 200 — `status` `Active`, `dateCreated` 03:53:53.056Z. 이때 그 주소의 체인 USDC 잔고는 10000이었다. |
| R8 | (시험 2 감시 전 입금) 세 번 모두 `assets`는 Native SepoliaETH 잔고 "0" 하나(USDC 없음), `history`·`blockchain-events`는 빈 목록이었다. 같은 때 체인 `balanceOf`는 10000. |
| R9 | (시험 2 웹훅) Dfns 웹훅은 오지 않았다(04:04Z까지). 저장본 6건은 T9 송금의 Fireblocks 알림이다. |
| R10 | (시험 3 새 입금 전) R8과 같았다 — `assets`는 Native "0"만, `history`·`blockchain-events`는 빈 목록. 체인 USDC 10000. |
| R11 | (시험 3 새 입금 뒤) `assets`의 USDC 잔고는 "20000"으로 체인 `balanceOf`(20000, 감시 전 입금 10000 포함)와 같았다. `history`에는 새 입금 한 줄(`blockNumber` 54218032, `txHash` = T14, `index` "0", `value` "10000")만 있었고 감시 전 입금(T9)은 나오지 않았다. `blockchain-events`는 빈 목록. |
| R12 | (시험 3 웹훅) Dfns `address_watch.blockchain_event.transfer.confirmed` 1건 — T14 거래(`index` "0", `value` "10000"), `deliveryAttempt` 1, 사건 `date` 04:11:19.158Z, Worker 수신 04:11:19.227Z(블록 뒤 약 4초). 감시 전 입금(T9)의 웹훅은 오지 않았다. 나머지 6건은 T14 송금의 Fireblocks 알림이다. |

## 정리하지 않은 것
- 1회 관찰이다. "must already exist on chain"이 무엇을 뜻하는지는 이 시험으로 알 수 없다 — 이번에는 체인 활동 없는 주소도 받아들여졌다.
- 감시 전 입금은 이력에 감시 생성 약 19분 뒤 조회까지 나오지 않았다(R8·R10·R11). 웹훅은 Worker 저장본 03:52Z~04:12Z 전체(R9·R12, 그 사이 04:04Z~04:10Z 저장본은 0건)에 없었다. 더 오래 지나 이력이 채워지는지는 보지 않았다.
- 시험 3은 새 입금 뒤 잔고가 체인 잔고와 맞았다(R11). 다음 입금 없이 잔고가 맞춰지는 때가 있는지는 보지 않았다.
- 계정을 배포한 뒤 같은 감시가 이어지는지, 계정이 보내는 출금이 이력에 나오는지는 보지 않았다.
- 시험 뒤 남은 것(그대로 둠 — 사용자 결정 2026-11-04): 주소 감시 `aw-01k6i-a04bk-edh857o3siv8aeel`·`aw-01k6i-b273v-ekhpcd990gpptjoi`(둘 다 Active), 계산 주소의 USDC — 첫째(시험 1) 0.01, 둘째(시험 2·3) 0.02(R11)(계정 미배포, 꺼내지 않음).
