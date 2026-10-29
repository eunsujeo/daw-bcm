# 기록 — 직접 시험: Fireblocks 들어온 거래 createdAt과 블록 시각(2026-10-30)

> 연결 전 재고 주소 입금을 블록 시각으로 가릴 수 있는지 보려고 사용자 지시(2026-10-30 '시험 후 결정')로 돌렸다. 새 송금은 하지 않았고 읽기만 했다.
> 실행: 저장소 밖 스크립트(`fbtime.py`, Fireblocks REST·Sepolia RPC 읽기). 실행자는 조율 세션이다. 2026-10-29T23:08:46Z~23:09:21Z.
> 환경: Fireblocks **테스트넷 workspace**(API 환경 US). 대상은 2026-10-27 nonce 시험에서 출발 vault가 받는 vault 주소로 보낸 USDC 거래(목적지 `ONE_TIME_ADDRESS`).
> 관찰은 이 workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/20261029T230846Z-fb-blocktime/`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거: 등록하지 않음(설계는 시각을 쓰지 않기로 함 — 사용자 결정 2026-10-30).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| B1 | 그 시험 로그의 txHash 14개마다 `GET /v1/transactions?txHash=` | 11개에 거래가 있었고 3개는 영수증 없음(R1) |
| B2 | 같은 txHash의 영수증 → `eth_getBlockByNumber` 블록 `timestamp` | (R1) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | 받는 vault 쪽 들어온 거래(`source.type` UNKNOWN, `destination.type` VAULT_ACCOUNT) 10건의 `createdAt`은 블록 `timestamp`보다 25.8~28.5초 늦었다. 거래 객체의 시각 칸은 `createdAt`·`lastUpdated`뿐이었고, 블록 쪽은 `blockInfo.blockHeight`·`blockHash`만 있었다. |

## 읽은 것

- `createdAt`은 블록 시각이 아니다. 들어온 거래 객체에는 블록 시각 칸이 없다.
