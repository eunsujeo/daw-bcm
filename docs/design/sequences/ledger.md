# 원장 시퀀스 (F2, 잔고 조회 API는 F3)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)의 `/ledger/*`, 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 6절.
원장은 확정만 담는다. 보내는 중인 금액은 원장이 아니다.

그림 분기의 색: 초록 정상 진행 · 빨강 오류 응답·되돌림.

## 1. 원장 쓰기 — 확정하는 기능이 같은 트랜잭션에서 부른다

송금 확정(F3 `bcm-executor`, 사람이 닫기는 `bcm-api`)과 입금 확정(F4 `bcm-watcher`)이 부른다.

```mermaid
sequenceDiagram
  autonumber
  participant F as 확정하는 기능(transfer·deposit)
  participant L as ledger.usecase
  participant D as DB

  note over F,D: 한 트랜잭션 — 확정 상태 변경·아웃박스 이벤트와 함께
  F->>L: 원장 쓰기(이벤트 id, 레그들)
  L->>D: 카운터 행에서 번호 받기(커밋까지 행을 잡음)
  loop 레그마다
    L->>D: 잔고에 금액 더하고 이 줄 번호를 마지막 번호로 → 반영 뒤 잔고
    L->>D: 내역 저장(번호, 이벤트 id, 레그, 금액, 반영 뒤 잔고, 사유, 발생 시각)
  end
  alt 같은 (이벤트 id, 레그)가 이미 있음
    rect rgba(218, 54, 51, 0.18)
    L-->>F: 이미 반영됨 — 트랜잭션 되돌림
    end
  else
    rect rgba(46, 160, 67, 0.18)
    L-->>F: 끝
    F->>D: 커밋
    end
  end
  opt 반영 뒤 잔고가 음수
    L-->>L: 커밋 뒤 경보(막지 않음)
  end
```

- 레그: 네트워크, 주소, 자산, 금액(+·−), 사유.
- 사유: `DEPOSIT_FINALIZED`(+) · `TRANSFER_FINALIZED`(보낸 주소 −) · `INTERNAL_FINALIZED_OUT`(−) · `INTERNAL_FINALIZED_IN`(+).
- 번호는 카운터 행을 조건부 UPDATE로 늘려 받는다. 번호 순서 = 커밋 순서.
- 확정 기능의 한 메서드가 상태 변경·원장·아웃박스를 함께 쓴다.
- (이벤트 id, 레그)는 UNIQUE다.
- 내역 표는 쌓기만 한다(UPDATE·DELETE 권한 없음).

## 2. 이력 조회 — `GET /ledger/entries`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant L as ledger.usecase
  participant D as DB

  C->>A: GET /ledger/entries?after=&from=&to=&network=&address=&limit=
  A->>L: 이력(조건)
  alt 요청 값이 틀림
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 400
    end
  else
    rect rgba(46, 160, 67, 0.18)
    L->>D: 번호가 after보다 큰 내역(거르기, 번호 오름차순, limit)
    L->>D: 주소의 계정·용도 읽기
    A-->>C: 200 data[] + pagination{lastLedgerNo, hasMore}
    end
  end
```

- CORE는 마지막으로 읽은 번호를 `after`로 보내 이어 읽는다. 받은 줄이 있으면 다음 `after`는 `lastLedgerNo`, 빈 페이지면 앞의 `after` 그대로.
- `hasMore=false`면 지금 커밋된 줄까지 다 읽은 것이다. 거르기 없이 읽으면 번호에 빈칸이 없다.

## 3. 잔고 조회 — `GET /ledger/balances` (API는 F3)

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant L as ledger.usecase
  participant D as DB
  participant T as transfer

  C->>A: GET /ledger/balances?network=&address=&asset=&accountId=&pool=&addressRole=&cursor=
  A->>L: 잔고(조건)
  alt 요청 값이 틀림(아래)
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 400
    end
  else
    rect rgba(46, 160, 67, 0.18)
    L->>D: 잔고 행 읽기(계정 주소로 거르기, 네트워크·주소·자산 순, 커서)
    L->>T: 이 페이지 주소·자산의 나가는 중 금액
    T->>D: 열린 송금 금액 합
    A-->>C: 200 data[{…, balance, lastLedgerNo, available, locked}] + pagination{nextCursor, hasMore}
    end
  end
```

- 400: address·asset만 있고 network 없음, 깨진 커서, 커서의 거르기가 요청과 다름.
- `balance`는 지금 잔고, `lastLedgerNo`는 그 잔고에 반영한 마지막 원장 번호. CORE는 그 번호까지 반영한 자기 잔고와 비교한다.
- 페이지 전체가 같은 시점은 아니다(줄마다 비교). 읽는 도중 새로 생긴 잔고 줄은 다음 조회에서 나온다.
- 잔고 행은 1절 원장 쓰기가 같은 트랜잭션에서 바꾼다(잔고와 마지막 번호를 함께).
- `locked`(나가는 중)는 조회 시각의 열린 송금 합(원장 아님). `available` = `balance` − `locked`(음수일 수 있음). 열린 송금: 벤더 호출을 시작했고 `FINALIZED`·`DROPPED`가 아닌 것(보류 포함).
- 나가는 중 금액은 `ledger`가 포트를 정의하고 `transfer`가 구현한다.
