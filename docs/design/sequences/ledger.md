# 원장 시퀀스 (F2)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)의 `/ledger/*`, 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 6절.
원장은 확정만 담는다. 보내는 중인 금액은 원장이 아니다.

그림 분기의 색: 초록 정상 진행 · 빨강 오류 응답·되돌림.

## 표

| 표 | 칼럼 | 키·제약 |
|---|---|---|
| 주소별 잔고 | 네트워크, 주소, 자산, 풀, 주소 역할, 잔고 | PK(네트워크, 주소, 자산) |
| 원장 내역 | 이벤트 id, 레그(이벤트 `legs` 차례), 네트워크, 주소, 자산, 계정 id, 풀, 주소 역할, 증감, 사유, 발생 시각 | UNIQUE(이벤트 id, 레그, 사유), 쌓기만. PK는 원장 표 설계 때 |

- 잔고 = 그 주소 내역의 증감 합(확정 입금 합 − 확정 송금 합, 내부 이동 포함).
- 잔고·증감은 실제 값(NUMERIC, 예 `10.5`)으로 저장한다. 최소 단위 정수·소수 자리 칸은 두지 않는다.
- 풀은 `CUSTOMER`·`BANK`. 주소 역할은 고객 `DEPOSIT`·`OMNIBUS`, 은행 `TREASURY`·`WITHDRAWAL_POOL`.
- 위 칼럼은 초안이다(원장 표 설계 때 정함). DAW-CORE에는 풀 잔고만 준다(2절). 원장 내역은 BCM 안 추적용이다(운영 조회는 운영 설계 때).
- 원장 표 설계 때 반영할 것: 집금은 이벤트가 없다. 내역의 멱등 키는 이벤트 id 자리에 집금 id도 받는다(사용자 2026-12-11, [sweep.md](sweep.md) 6절).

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
  L->>D: 내역 옴니버스 −25(leg 0, INTERNAL_FINALIZED_OUT) · 운영 자금 +25(leg 0, INTERNAL_FINALIZED_IN)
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
- 잔고 행은 (네트워크, 주소, 자산) 순서로 더한 뒤 내역을 넣고 커밋한다.
- 확정 트랜잭션 안에서는 벤더·체인 같은 바깥 호출을 하지 않는다. 검증은 트랜잭션 전에 끝낸다.
- 확정 기능의 한 메서드가 상태 변경·원장·아웃박스를 함께 쓴다.
- (이벤트 id, 레그, 사유)는 UNIQUE다.
- 내역 표는 쌓기만 한다(UPDATE·DELETE 권한 없음).

## 2. 풀 잔고 조회 — `GET /ledger/pool-balances`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant L as ledger.usecase
  participant D as DB

  C->>A: GET /ledger/pool-balances
  A->>L: 풀 잔고
  L->>D: 주소별 잔고를 풀·네트워크·자산별로 더하기
  A-->>C: 200 data[]
```

- 조회할 때의 주소별 잔고(커밋된 확정까지)로 계산한다.
- 풀 잔고 조회는 주 서버에서 읽는다.

## 3. 대사 — CORE가 한다

1. CORE가 자기 풀 잔고와 풀 잔고 조회 결과를 풀·네트워크·자산별로 비교한다.
2. 다르면 이벤트가 오는 중일 수 있다. 잠시 뒤 다시 비교해 계속 다르면 불일치다.

- 놓친 이벤트는 ack 확인 기한 경보가 잡는다(events.md 3·4절).
