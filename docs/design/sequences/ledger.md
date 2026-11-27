# 원장 시퀀스 (F2)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)의 `/ledger/*`, 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 6절.
원장은 확정만 담는다. 보내는 중인 금액은 원장이 아니다.

그림 분기의 색: 초록 정상 진행 · 빨강 오류 응답·되돌림.

## 표

| 표 | 칼럼 | 키·제약 |
|---|---|---|
| 주소별 잔고 | 네트워크, 주소, 자산, 풀, 주소 역할, 잔고 | PK(네트워크, 주소, 자산) |
| 원장 내역 | 번호, 이벤트 id, 레그(이벤트 `legs` 차례), 네트워크, 주소, 자산, 계정 id, 풀, 주소 역할, 증감, 사유, 발생 시각 | PK 번호, UNIQUE(이벤트 id, 레그, 사유), 쌓기만 |
| 원장 번호 발급 행 | 마지막 번호 | 행 하나 |

- 잔고 = 그 주소 내역의 증감 합(확정 입금 합 − 확정 송금 합, 내부 이동 포함).
- 잔고·증감은 실제 값(NUMERIC, 예 `10.5`)으로 저장한다. 최소 단위 정수·소수 자리 칸은 두지 않는다.
- 풀은 `CUSTOMER`·`BANK`. 주소 역할은 고객 `DEPOSIT`·`OMNIBUS`, 은행 `TREASURY`·`WITHDRAWAL_POOL`.
- 위 칼럼은 초안이다(원장 표 설계 때 정함). API는 자산을 `symbol`로, 사유 대신 `kind`(이벤트 `kind` 값, 들어옴·나감은 `delta` 부호)로 주고 주소 역할은 싣지 않는다.

## 1. 원장 쓰기 — 확정 때 함께 기록

예: 내부 이동(옴니버스 → 운영 자금 25)이 확정될 때.

```mermaid
sequenceDiagram
  autonumber
  participant E as bcm-executor(transfer)
  participant L as ledger.usecase
  participant D as DB

  E->>E: 벤더 조회 결과 확정
  note over E,D: 한 트랜잭션
  E->>D: 송금 상태 FINALIZED
  E->>D: 아웃박스에 확정 이벤트
  E->>L: 원장 쓰기(이벤트 id, 레그마다 줄 2개)
  L->>D: 잔고 더하기(키 순서) — 옴니버스 −25 · 운영 자금 +25
  L->>D: 원장 번호 발급 행에서 번호 2개 받기(커밋까지 행을 잡음)
  L->>D: 내역 1056 옴니버스 −25(leg 0, INTERNAL_FINALIZED_OUT) · 1057 운영 자금 +25(leg 0, INTERNAL_FINALIZED_IN)
  alt 같은 (이벤트 id, leg, 사유)가 이미 있음
    rect rgba(218, 54, 51, 0.18)
    L-->>E: 이미 반영됨 — 트랜잭션 되돌림
    end
  else
    rect rgba(46, 160, 67, 0.18)
    L-->>E: 끝
    E->>D: 커밋
    end
  end
  opt 반영 뒤 잔고가 음수
    L-->>L: 커밋 뒤 경보(막지 않음)
  end
```

- 다른 확정도 같은 방식이다: 출금 확정(`bcm-executor`), 입금 확정(F4 `bcm-relay`). 입금·출금은 레그마다 줄이 하나다. 원장 `leg`는 이벤트 `legs`의 차례(0부터)다. 내부 이동은 같은 `leg`에 두 줄 — 보낸 쪽 `INTERNAL_FINALIZED_OUT`(−)·받는 쪽 `INTERNAL_FINALIZED_IN`(+), 사유로 가른다(사용자 2026-11-26).
- 줄: 네트워크, 주소, 자산, 금액(+·−), 사유.
- 사유: `DEPOSIT_FINALIZED`(+) · `TRANSFER_FINALIZED`(보낸 주소 −) · `INTERNAL_FINALIZED_OUT`(−) · `INTERNAL_FINALIZED_IN`(+).
- 번호는 원장 번호 발급 행을 조건부 UPDATE로 늘려 받는다. 번호 순서 = 커밋 순서.
- 원장 번호 발급 행은 원장 쓰기의 마지막 단계에서 잡는다: 잔고 행을 (네트워크, 주소, 자산) 순서로 더한 뒤, 줄 수만큼 번호를 한 번에 받고, 내역을 넣고 커밋한다.
- 확정 트랜잭션 안에서는 벤더·체인 같은 바깥 호출을 하지 않는다. 검증은 트랜잭션 전에 끝낸다.
- 확정 기능의 한 메서드가 상태 변경·원장·아웃박스를 함께 쓴다.
- (이벤트 id, 레그, 사유)는 UNIQUE다.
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

## 3. 풀 잔고 조회 — `GET /ledger/pool-balances`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant L as ledger.usecase
  participant D as DB

  C->>A: GET /ledger/pool-balances
  A->>L: 풀 잔고
  note over L,D: 한 읽기 트랜잭션(REPEATABLE READ)
  L->>D: 원장 번호 발급 행의 마지막 번호 → N
  L->>D: 주소별 잔고를 풀·네트워크·자산별로 더하기
  A-->>C: 200 lastLedgerNo=N, data[]
```

- 원장 번호 발급 행과 주소별 잔고를 같은 스냅샷에서 읽는다. 잔고는 N까지 반영한 값이다.
- 대사용 조회(풀 잔고·내역)는 주 서버에서 읽는다.

## 4. 대사 — CORE가 한다

1. CORE가 자기 풀 잔고와 처리한 이벤트를 한 스냅샷으로 읽는다.
2. 풀 잔고를 조회한다. `lastLedgerNo` = N.
3. 내역을 `after`로 N까지 이어 읽어, 1의 스냅샷에서 처리하지 않은 `eventId`의 줄을 찾는다(미처리 확정).
4. 풀·네트워크·자산별로: CORE 풀 잔고 == BCM 풀 잔고 − 미처리 확정의 `delta` 합.
5. 미처리 확정 중 `occurredAt`에서 정한 시간(CORE와 협의)이 지난 줄은 불일치로 경보한다.

- BCM 쪽 확인·미확인 경보는 events.md 3·4절.

- N은 처음 설계의 "네트워크별 반영 블록(워터마크 A)" 자리다. 블록 대신 원장 번호로 경계를 정한다.
