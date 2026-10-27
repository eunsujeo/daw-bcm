# 원장 시퀀스 (F2, 잔고 조회 API는 F3)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)의 `/ledger/*`, 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 6절.
원장은 확정만 담는다 — 보내는 중인 금액은 원장이 아니다.

## 1. 원장 쓰기 — 확정하는 기능이 같은 트랜잭션에서 부른다

송금 확정(F3 `bcm-sender`, 사람이 닫기는 `bcm-api`)과 입금 확정(F4 `bcm-watcher`)이 부른다.

```mermaid
sequenceDiagram
  autonumber
  participant F as 확정하는 기능(transfer·deposit)
  participant L as ledger.usecase
  participant D as DB

  note over F,D: 한 트랜잭션 — 확정 상태 변경·아웃박스 이벤트와 함께
  F->>L: 원장 쓰기(이벤트 id, 레그들 [(network, address, asset, delta, reason)])
  L->>D: 카운터 행 조건부 UPDATE(번호 += 레그 수) RETURNING — 커밋까지 이 행을 잡아 번호 순서 = 커밋 순서
  loop 레그마다
    L->>D: 잔고 행 UPSERT(balance += delta) RETURNING 반영 뒤 잔고
    L->>D: 내역 INSERT(번호, 이벤트 id, 레그, delta, 반영 뒤 잔고, reason, 발생 시각)
  end
  alt (이벤트 id, 레그)가 이미 있음 — UNIQUE 위반
    L-->>F: 이미 반영됨 — 같은 확정을 두 번 처리한 것, 트랜잭션을 되돌림
  else 정상
    L-->>F: 끝
  end
  F->>D: 커밋
  opt 반영 뒤 잔고가 음수
    L-->>L: 커밋 뒤 경보(막지 않음)
  end
```

- 이벤트에 원장 줄이 빠지지 않게, 확정 기능의 한 메서드가 상태 변경·원장·아웃박스를 함께 쓴다(시험으로 지킴).
- 내역 표는 쌓기만 한다 — 앱 DB 계정에 UPDATE·DELETE 권한이 없다.
- 레그 사유: `DEPOSIT_FINALIZED`(+) · `TRANSFER_FINALIZED`(보낸 주소 −) · `INTERNAL_FINALIZED_OUT`(−) · `INTERNAL_FINALIZED_IN`(+). 콜드 주소 줄은 없다.
- 카운터 행 하나가 확정 쓰기를 줄 세운다. 확정 처리량이 이것으로 막히면 그때 다시 본다.

## 2. 이력 조회 — `GET /ledger/entries`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant L as ledger.usecase
  participant D as DB

  C->>A: GET /ledger/entries?watermark=&after=&from=&to=&network=&address=&limit=
  A->>L: 이력(조건)
  L->>D: 지금의 N = 카운터 값(커밋된 것)
  alt watermark가 N보다 큼 · after가 watermark보다 큼
    A-->>C: 400
  else
    L->>L: 조회 경계 W = 요청 watermark, 비었으면 N
    L->>D: 내역 — after < 번호 ≤ W, 거르기, 번호 오름차순, limit
    L->>D: 주소의 계정·용도 읽기(account)
    A-->>C: 200 data[] + pagination{watermark: W, lastLedgerNo, hasMore}
  end
```

- 카운터는 원장과 같은 트랜잭션에서 늘어서, 되돌린 트랜잭션의 번호는 쓰이지 않는다. N 이하에는 커밋된 줄이 빈칸 없이 이어진다. 응답 번호가 띄엄띄엄인 것은 거르기 때문이다.
- CORE는 `watermark=N`을 고정하고 `after`로 페이지를 넘긴다. 끝은 `hasMore=false`.

## 3. 잔고 조회 — `GET /ledger/balances` (API는 F3)

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant L as ledger.usecase
  participant D as DB
  participant T as transfer(OutgoingInFlight 구현)

  C->>A: GET /ledger/balances?watermark=&network=&address=&asset=&accountId=&pool=&addressRole=&cursor=
  A->>L: 잔고(조건)
  L->>D: 지금의 N(커밋된 카운터 값)
  alt watermark가 N보다 큼 · address·asset만 있고 network 없음 · 커서가 있는데 watermark 없음 · 커서의 경계·거르기가 요청과 다름
    A-->>C: 400
  else
    L->>L: 조회 경계 W = 요청 watermark, 비었으면 N
    L->>D: 주소·자산별 W까지 내역의 잔고 + account 주소로 거르기, (network, address, asset) 오름차순, 커서(W·거르기를 담음)
    L->>T: 나가는 중 금액(이 페이지의 주소·자산들) — ledger.port, transfer가 구현
    T->>D: 열린 송금 금액 합(벤더 호출을 시작했고 FINALIZED·DROPPED가 아닌 것, 보류 포함)
    A-->>C: 200 data[{…, balance(W 기준), inFlightOut}] + pagination{watermark: W, nextCursor}
  end
```

- `balance`는 조회 경계 W 기준, `inFlightOut`은 조회 시각의 값이다(원장 아님).
- 잔고 행(1절 UPSERT)은 지금 잔고라 W 기준 조회에는 쓰지 않는다. W까지 내역에서 주소·자산마다 W 이하 마지막 줄의 "반영 뒤 잔고"를 읽으면 합을 다시 구하지 않아도 된다(F2 표 설계 때 정함).
