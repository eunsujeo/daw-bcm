# 원장 시퀀스 (F2)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)의 `/ledger/*`, 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 6절.
원장은 확정만 담는다. 보내는 중인 금액은 원장이 아니다.

그림 분기의 색: 초록 정상 진행 · 빨강 오류 응답·되돌림.

## 표

표 설계는 4절이다(초안 — 사용자 확정 전). 주소별 잔고 `bcm_addr_bal_m`과 원장 내역 `bcm_addr_bal_l` 둘이다.

- 잔고 = 그 주소 내역의 증감 합(확정 입금 합 − 확정 송금 합, 내부 이동·집금 포함).
- 잔고·증감은 실제 값(NUMERIC, 예 `10.5`)으로 저장한다. 최소 단위 정수·소수 자리 칸은 두지 않는다.
- 풀은 `CUSTOMER`·`BANK`. 주소 역할은 고객 `DEPOSIT`·`OMNIBUS`, 은행 `TREASURY`·`WITHDRAWAL_POOL`. 둘 다 주소의 계정 용도에서 정해지고 표에 칼럼이 없다(4.3절 결정 3).
- DAW-CORE에는 풀 잔고만 준다(2절). 원장 내역은 BCM 안 추적용이다(운영 조회는 운영 설계 때).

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
  E->>L: 원장 쓰기(BCTX id, 레그마다 줄 2개)
  L->>D: 잔고 더하기(키 순서) — 옴니버스 −25 · 운영 자금 +25
  L->>D: 내역 옴니버스 −25(leg 0, INTERNAL_FINALIZED_OUT) · 운영 자금 +25(leg 0, INTERNAL_FINALIZED_IN)
  alt 같은 (BCTX id, leg, 사유)가 이미 있음
    rect rgba(218, 54, 51, 0.18)
    L-->>E: 이미 반영됨 — 경보 · 트랜잭션 되돌림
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

- 다른 확정도 같은 방식이다: 출금 확정·집금 확정(`bcm-executor`), 입금 확정(`bcm-relay`). 입금·출금은 레그마다 줄이 하나다. 원장 `leg`는 송금·입금 행의 레그 차례(0부터, 이벤트 `legs`의 차례와 같음, 집금은 0)다. 내부 이동은 같은 `leg`에 두 줄 — 보낸 쪽 `INTERNAL_FINALIZED_OUT`(−)·받는 쪽 `INTERNAL_FINALIZED_IN`(+), 사유로 가른다(사용자 2026-11-26).
- 집금은 이벤트가 없다([sweep.md](sweep.md) 6절). 레그 0에 두 줄 — 입금 주소 `SWEEP_FINALIZED_OUT`(−)·옴니버스 주소 `SWEEP_FINALIZED_IN`(+).
- 줄: 네트워크, 주소, 자산, 금액(+·−), 사유.
- 사유: `DEPOSIT_FINALIZED`(+) · `TRANSFER_FINALIZED`(보낸 주소 −) · `INTERNAL_FINALIZED_OUT`(−) · `INTERNAL_FINALIZED_IN`(+) · `SWEEP_FINALIZED_OUT`(−) · `SWEEP_FINALIZED_IN`(+).
- 원장 쓰기는 트랜잭션 하나에 한 번, 그 트랜잭션의 다른 쓰기(상태 바꾸기·아웃박스·송금 재확인 요청 등)가 끝난 뒤 부른다. 입금은 입력 하나의 확정 줄을 모아 부른다(deposit.md 3.1절).
- 잔고는 (네트워크, 주소, 자산) 키마다 그 트랜잭션 줄들의 증감을 합쳐 키 오름차순으로 키마다 한 문장씩 더한다. 그 뒤 내역을 줄마다 넣고 커밋한다. 예: 레그 둘인 내부 이동(옴니버스 → 운영 자금 25, 옴니버스 → 출금 Pool 10)은 옴니버스 −35 한 문장, 운영 자금 +25·출금 Pool +10 각 한 문장, 내역 네 줄.
- 확정 트랜잭션은 `READ COMMITTED`다. 데드락·직렬화 실패로 되돌려진 확정은 다음 주기에 다시 한다(송금·입력이 처리 안 된 채 남음, 연속이면 경보 — carry-edge-cases.md 7절).
- 확정 트랜잭션 안에서는 벤더·체인 같은 바깥 호출을 하지 않는다. 검증은 트랜잭션 전에 끝낸다.
- 확정 기능의 한 메서드가 상태 변경·원장·아웃박스를 함께 쓴다. 집금은 아웃박스가 없다.
- (BCTX id, 레그, 사유)는 내역의 PK다. 집금의 BCTX id는 그 집금 송금의 id다.
- PK가 겹치면(정상 흐름에 없음) 경보하고 트랜잭션을 되돌린다. 송금·입력은 처리 안 된 채 남아 다음 주기에 같은 결과면 다시 경보한다(사람이 봄). 보류 장치는 더하지 않는다.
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
  L->>D: 주소별 잔고를 계정 용도·네트워크·자산별로 더하기(계정 주소·계정과 함께 읽음)
  L->>L: 계정 용도 → 풀로 바꿔 다시 더하기
  A-->>C: 200 data[]
```

- 조회할 때의 주소별 잔고(커밋된 확정까지)로 계산한다.
- 응답 금액은 끝 0·지수 표기 없는 소수 문자열로 바꾼다(`NUMERIC`은 넣은 소수 자리를 그대로 둠 — 예 `11.00` → `"11"`). 시험으로 값을 단언한다.
- 풀 잔고 조회는 주 서버에서 읽는다.

## 3. 대사 — CORE가 한다

1. CORE가 자기 풀 잔고와 풀 잔고 조회 결과를 풀·네트워크·자산별로 비교한다.
2. 다르면 이벤트가 오는 중일 수 있다. 잠시 뒤 다시 비교해 계속 다르면 불일치다.

- 놓친 이벤트는 ack 확인 기한 경보가 잡는다(events.md 3·4절).

## 4. 표 설계 (초안 — 사용자 확정 전)

범위: ledger 모듈의 표 둘 — 주소별 잔고와 원장 내역. 코드·DDL은 확정 뒤에 쓴다.

- 이름·길이·코드 값·권한·시간대 규칙은 account.md 5절 머리와 같다 — 전신식 약어(`_m` 지금 값, `_l` 쌓이는 기록), 감사 칼럼 없음, 함수·트리거 없음, 값이 늘 수 있는 코드는 CHECK 없이 앱이 검사, DB 세션 시간대 UTC.
- 금액 칼럼(`bal_amt`·`dlt_amt`)은 `NUMERIC`(정밀도·자릿수 지정 없음)이고 실제 값(예 `10.5`)이다. 자릿수는 앱이 카탈로그 자릿수로 검사한다(4.3절 결정 5).
- 이 절의 표는 행을 지우지 않는다. FK는 모두 `ON DELETE RESTRICT`, FK 칼럼에는 인덱스(PK·UNIQUE의 왼쪽이면 따로 두지 않음). 예외: 내역의 FK 칼럼에는 인덱스를 두지 않는다(4.3절 결정 8).
- 표 2개. 풀·주소 역할·계정 칼럼은 없다 — 주소의 계정(account.md 5.9절)과 그 계정 용도(account.md 5.1절)에서 정해지고, 둘 다 바뀌지 않는다(4.3절 결정 3).
- 칼럼 표의 "없으면" 칸 = 그 칼럼이 없으면 지금 무엇이 잘못되나.
- 예 값은 account.md 5절 예(고객 계정 `user-1001`·옴니버스 계정의 주소)와 이어진다. BCTX id는 모양만 맞춘 가짜 값이다. 운영 자금·출금 Pool 계정은 그 예에서 아직 주소가 없어 내부 이동·출금 줄은 예에 없다.

```mermaid
erDiagram
  bcm_acnt_addr_m ||--o{ bcm_addr_bal_m : "주소의 자산별 잔고"
  bcm_addr_bal_m ||--|{ bcm_addr_bal_l : "잔고의 내역"
```

- 계정 주소(`bcm_acnt_addr_m`)는 account 표다(account.md 5.9절).

시퀀스: 이름 붙은 시퀀스 없음 — identity도 없음.

기능별 표 — 그 기능이 읽거나 쓰는 표

| 기능 | 표 |
|---|---|
| 원장 쓰기(확정 때) | `bcm_addr_bal_m`<br>`bcm_addr_bal_l` |
| 주소 잔고 읽기 | `bcm_addr_bal_m` |
| 풀 잔고 조회 | `bcm_addr_bal_m`<br>`bcm_acnt_addr_m`<br>`bcm_acnt_m` |

흐름 — 기능마다 무엇·왜와 덩어리. 동작 줄의 꼴은 account.md 5절 '흐름'과 같다. 원장 쓰기는 확정 기능의 트랜잭션 안에서 돈다 — 그 트랜잭션의 상태 바꾸기·아웃박스는 transfer.md·deposit.md·sweep.md에 있다.

원장 쓰기(확정 때) — `bcm-executor`(출금·내부 이동·집금 확정)·`bcm-relay`(입금 확정), 확정 기능이 부를 때
- 무엇: 확정된 이동마다 주소별 잔고에 증감을 더하고 내역 줄을 쌓는 일
- 왜: 출금 주소 고르기·제출 전 확인·집금 고르기·풀 잔고가 확정 금액만 보게, 같은 확정을 두 번 반영하지 않게

① 잔고·내역 쓰기 — 1절
- **잔고 더하기:** 그 트랜잭션의 줄들을 (네트워크, 주소, 자산) 키마다 합쳐 잔고에 더한다(키 순서 — 반대 방향 확정 둘이 서로 기다려 멈추지 않게, 트랜잭션의 다른 쓰기가 끝난 뒤 한 번)
  - 저장 `bcm_addr_bal_m` — 키마다 한 문장: 새 행(ntwk_cd, wllt_addr, tkn_smbl, bal_amt = 합친 증감), 있으면 bal_amt + 합친 증감(INSERT … ON CONFLICT DO UPDATE … RETURNING bal_amt, 키 오름차순) → 반영 뒤 잔고(행은 커밋까지 잠김)
  - 메모 — 반영 뒤 잔고가 음수면 커밋 뒤 경보(막지 않음)
- **내역 넣기:** 줄마다 내역 한 줄을 넣는다
  - 저장 `bcm_addr_bal_l` — 줄마다 (bctx_id, leg_no, rsn_cd, ntwk_cd, wllt_addr, tkn_smbl, dlt_amt, frst_reg_dttm now()) → 넣은 행 수(PK가 겹치면 오류 — 경보 · 트랜잭션 전체 되돌림)
  - 커밋 — 확정 기능의 트랜잭션(상태 바꾸기·아웃박스와 함께)

주소 잔고 읽기 — `bcm-api`(출금 접수의 주소 고르기)·`bcm-executor`(제출 전 확인), transfer가 부를 때
- 무엇: 한 주소의 한 자산 확정 잔고를 돌려주는 일
- 왜: 출금 Pool 주소 고르기와 제출 전 확인이 확정 잔고로 판단하게(transfer.md 2·4절)

① 읽기 — 4.1절
- **잔고 읽기:** 잠그지 않고 커밋된 잔고를 읽는다
  - 조회 `bcm_addr_bal_m` — (ntwk_cd, wllt_addr, tkn_smbl) → bal_amt(행이 없으면 0)

풀 잔고 조회 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 풀·네트워크·자산별로 주소 잔고를 더해 돌려주는 일
- 왜: DAW-CORE가 자기 풀 잔고와 비교하게(3절)

① 더해 돌려주기 — 2절
- **풀 잔고 더하기:** 주소 잔고를 계정 용도·네트워크·자산별로 더하고, 앱이 용도를 풀로 바꿔 다시 더한다(한 SQL — JOIN·GROUP BY)
  - 조회 `bcm_addr_bal_m` — 주소별 잔고 전부 → (ntwk_cd, wllt_addr, tkn_smbl, bal_amt)
  - 조회 `bcm_acnt_addr_m` — (ntwk_cd, wllt_addr)로 주소의 계정 → acnt_id
  - 조회 `bcm_acnt_m` — 계정 용도 → (acnt_pps_cd, ntwk_cd, tkn_smbl)별 잔고 합, 앱이 용도 → 풀로 바꿔 (풀, 네트워크, 자산)별로 합침

### 4.1 주소별 잔고 — `bcm_addr_bal_m`

목적: BCM 주소마다 자산별 확정 잔고. 한 행 = (네트워크, 주소, 자산) 하나.
이 표가 없으면: 출금 주소 고르기·제출 전 확인·풀 잔고 조회가 매번 끝없이 쌓이는 내역을 다 더해야 하고, 같은 주소를 바꾸는 확정끼리 줄 세울 행이 없다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(1), FK `bcm_acnt_addr_m` | 네트워크가 다른 같은 주소 문자열(Ethereum·Base)의 잔고가 섞인다 |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 주소 — PK(2), FK `bcm_acnt_addr_m`, 정규형(EVM 소문자) | 출금·집금이 그 주소에서 나갈 수 있는지 모른다 |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 — PK(3) | 한 주소의 USDC·KRWK 잔고가 섞인다 |
| `bal_amt` | `NUMERIC` | NOT NULL | 잔고 — 그 주소·자산 내역 증감의 합(실제 값, 음수일 수 있음) | 잔고를 볼 때마다 내역 전체를 더해야 한다 |

- PK `(ntwk_cd, wllt_addr, tkn_smbl)` — 주소·자산마다 한 행.
- FK `(ntwk_cd, wllt_addr)` → `bcm_acnt_addr_m` UNIQUE `(ntwk_cd, wllt_addr)` — BCM 계정 주소의 잔고만. PK 왼쪽이라 인덱스 따로 없음.
- 잔고 행은 그 주소·자산의 첫 내역 줄과 같은 트랜잭션에 생긴다(`INSERT … ON CONFLICT DO UPDATE`).
- `bal_amt` CHECK 없음 — 음수도 반영하고 커밋 뒤 경보(1절).
- 권한: `bcm-executor`·`bcm-relay`에 INSERT·SELECT·`bal_amt` UPDATE(DELETE 없음), `bcm-api`에 SELECT.
- 쓰기 `bcm-executor`·`bcm-relay`. 읽기 `bcm-api`·`bcm-executor`(`bcm-relay`의 SELECT는 `RETURNING`·`ON CONFLICT DO UPDATE`용 — 권한 줄).

예(아래 내역 예 여섯 줄을 반영한 뒤)

| ntwk_cd | wllt_addr | tkn_smbl | bal_amt |
|---|---|---|---|
| `BASE_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | `KRWK` | `1000` |
| `ETHEREUM_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | `USDC` | `25` |
| `ETHEREUM_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | `USDC` | `100` |
| `SOLANA_DEVNET` | `AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe` | `USDC` | `30.5` |

- `0x3c5e…`·`AyYJ…`는 고객 계정 `user-1001`의 주소, `0x8b1e…`는 옴니버스 계정의 주소다(account.md 5.9절 예). 넷 다 풀 `CUSTOMER`라 풀 잔고는 `CUSTOMER`의 Base KRWK 1000·Ethereum USDC 125·Solana USDC 30.5다.

이 표를 쓰는 규칙:

- 잠금 순서의 단위는 트랜잭션이다. 한 트랜잭션이 바꾸는 잔고 행은 키마다 증감을 합쳐 (ntwk_cd, wllt_addr, tkn_smbl) 오름차순으로 키마다 한 문장씩 더한다(같은 키를 한 문장에 두 번 넣지 않음 — `ON CONFLICT DO UPDATE`는 같은 행을 두 번 바꾸지 못함). 원장 쓰기는 트랜잭션 끝에 한 번이라 잔고 행은 늘 마지막에 잠긴다.
- 더하기는 읽은 값에 더해 쓰지 않고 한 문장(`bal_amt = bal_amt + 증감`)이다. 확정 트랜잭션은 `READ COMMITTED`다. 같은 주소를 바꾸는 출금·내부 이동·집금 확정(`bcm-executor`)과 입금 확정(`bcm-relay`)은 그 행 잠금으로 하나씩 반영된다 — 뒤 트랜잭션은 앞 트랜잭션의 커밋을 기다렸다가 커밋된 값에 더한다. 첫 행을 동시에 넣으면 뒤 문장이 기다렸다가 더하기로 바뀐다.
- 데드락·직렬화 실패로 되돌려진 확정은 다음 주기에 다시 한다(1절).
- 잔고 = 내역 합: 잔고를 바꾸는 곳은 원장 쓰기 한 메서드뿐이고, 같은 트랜잭션에서 그 줄들을 내역에 넣는다(잔고에 더한 값 = 그 키 내역 줄들의 합). 내역은 UPDATE·DELETE 권한이 없고 잔고 행은 DELETE 권한이 없다. 시험: 같은 주소에 확정 여럿을 동시에 반영한 뒤(레그 둘인 입금 입력과 반대 키 순서의 집금 함께, 레그 둘 이상 내부 이동 포함) 주소마다 잔고와 내역 합 대조.
- 읽기(주소 잔고 읽기·풀 잔고 조회)는 잠그지 않는다 — 커밋된 확정까지만 본다.

### 4.2 원장 내역 — `bcm_addr_bal_l`

목적: 잔고를 바꾼 확정마다 쌓는 줄. 한 행 = 확정된 이동 하나의 한 쪽(보낸 주소 또는 받은 주소).
이 표가 없으면: 같은 확정을 두 번 반영하는 것을 막지 못하고, 잔고가 어느 확정들로 이루어졌는지 추적·대사할 수 없다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `bctx_id` | `VARCHAR(64)` | NOT NULL | 이 줄을 만든 BCTX id(입금 `dep_`·송금 `trf_`, 집금은 그 송금 id) — PK(1) | 같은 확정을 두 번 반영해도 막지 못하고, 줄에서 입금·송금 행으로 갈 길이 없다 |
| `leg_no` | `INTEGER` | NOT NULL | 레그 — 송금·입금 행의 레그 차례(0부터, 이벤트 `legs` 차례와 같음, 입금·출금·집금은 0) — PK(2) | 묶음 내부 이동의 레그마다 줄을 가르지 못한다 |
| `rsn_cd` | `VARCHAR(64)` | NOT NULL | 사유 — 아래 표, 앱이 검사(DB CHECK 없음) — PK(3) | 같은 레그의 보낸 쪽·받는 쪽(내부 이동·집금) 두 줄을 가르지 못한다 |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — FK `bcm_addr_bal_m` | 어느 잔고의 줄인지 모른다 |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 주소 — FK `bcm_addr_bal_m`, 정규형(EVM 소문자) | 어느 잔고의 줄인지 모른다 |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 — FK `bcm_addr_bal_m` | 어느 잔고의 줄인지 모른다 |
| `dlt_amt` | `NUMERIC` | NOT NULL | 증감 — 실제 값, 들어옴 +·나감 − | 잔고와 내역 합을 맞춰 볼 수 없다 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC, 확정 트랜잭션의 now()) | 언제 반영됐는지 볼 수 없고, 일마감이 기준 시각을 쓸 수 없다(쌓인 행에 나중에 채울 수 없음) |

사유(`rsn_cd`):

| 값 | 뜻 |
|---|---|
| `DEPOSIT_FINALIZED` | 입금 확정 — 받은 주소 + |
| `TRANSFER_FINALIZED` | 출금 확정 — 보낸 주소 − |
| `INTERNAL_FINALIZED_OUT` | 내부 이동 확정 — 보낸 주소 − |
| `INTERNAL_FINALIZED_IN` | 내부 이동 확정 — 받은 주소 + |
| `SWEEP_FINALIZED_OUT` | 집금 확정 — 입금 주소 − |
| `SWEEP_FINALIZED_IN` | 집금 확정 — 옴니버스 주소 + |

- PK `(bctx_id, leg_no, rsn_cd)` — 같은 확정의 같은 쪽은 한 줄.
- FK `(ntwk_cd, wllt_addr, tkn_smbl)` → `bcm_addr_bal_m`. 인덱스 없음 — 잔고 행은 지우지도 키를 바꾸지도 않아 FK 검사에 쓰이지 않고, 지금 읽는 곳이 없다(결정 8).
- `dlt_amt` CHECK 없음 — 부호는 사유로 앱이 검사한다(사유 값이 늘 수 있음).
- 쌓기만 — `bcm-executor`·`bcm-relay`에 INSERT만.
- 쓰기 `bcm-executor`·`bcm-relay`. 지금 읽는 앱은 없다(운영 조회·대사는 나중).

예(고객 계정 입금 셋, 옴니버스 입금 하나, 집금 하나)

| bctx_id | leg_no | rsn_cd | ntwk_cd | wllt_addr | tkn_smbl | dlt_amt | frst_reg_dttm |
|---|---|---|---|---|---|---|---|
| `dep_01k72a1b2cfh6sn2sz5regrjtt` | 0 | `DEPOSIT_FINALIZED` | `ETHEREUM_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | `USDC` | `100` | 2026-12-01 02:00Z |
| `dep_01k72a3d4efh6sn2sz5regrjtt` | 0 | `DEPOSIT_FINALIZED` | `SOLANA_DEVNET` | `AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe` | `USDC` | `30.5` | 2026-12-01 03:00Z |
| `dep_01k72a5f6gfh6sn2sz5regrjtt` | 0 | `DEPOSIT_FINALIZED` | `BASE_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | `KRWK` | `1000` | 2026-12-01 04:00Z |
| `trf_01k72b7h8jfh6sn2sz5regrjtt` | 0 | `SWEEP_FINALIZED_OUT` | `ETHEREUM_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | `USDC` | `-100` | 2026-12-01 06:00Z |
| `trf_01k72b7h8jfh6sn2sz5regrjtt` | 0 | `SWEEP_FINALIZED_IN` | `ETHEREUM_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | `USDC` | `100` | 2026-12-01 06:00Z |
| `dep_01k72c9k0mfh6sn2sz5regrjtt` | 0 | `DEPOSIT_FINALIZED` | `ETHEREUM_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | `USDC` | `25` | 2026-12-01 07:00Z |

- 집금(`trf_01k72b…`)은 고객 입금 주소 Ethereum USDC 100을 옴니버스로 모았다 — 같은 레그 0에 두 줄. 그 뒤 들어온 입금 25는 다음 집금이 모은다.

이 표를 쓰는 규칙:

- 줄을 넣는 곳은 원장 쓰기 한 메서드뿐이다. 확정 기능(출금·내부 이동·집금은 `bcm-executor`, 입금은 `bcm-relay`)이 상태 바꾸기·아웃박스와 같은 트랜잭션에서 부른다.
- PK가 겹치면 경보하고 그 트랜잭션 전체를 되돌린다(1절 — 다음 주기에 같으면 다시 경보, 사람이 봄). 확정 기능의 조건부 상태 바꾸기(`FINALIZED`는 BCTX마다 한 번)가 먼저 막으므로 정상 흐름에는 없다.
- 확정 아닌 단계·보류·실패·빠짐·가스 송금·수수료는 줄이 없다.

### 4.3 사용자 결정 (확정 전 — 추천안으로 적음)

1. 내역 키의 첫 칸은 BCTX id(`bctx_id` — 입금·송금 id, 집금은 그 송금 id). 이벤트 id 자리에 집금 id를 넣는 안(사용자 2026-11-26·12-11)을 바꾼다. 확정(`FINALIZED`)은 BCTX마다 한 번이라 키가 막는 것은 같다.
2. 내역 PK는 (BCTX id, 레그, 사유) 그대로다. 번호 칼럼(identity)은 두지 않는다.
3. 풀·주소 역할·계정 칼럼은 잔고·내역 어디에도 두지 않는다. 풀 잔고 조회는 계정 주소·계정과 JOIN하고 앱이 용도 → 풀로 바꾼다.
4. 집금 사유 이름은 `SWEEP_FINALIZED_OUT`·`SWEEP_FINALIZED_IN`.
5. 금액 칼럼 타입은 `NUMERIC`(정밀도·자릿수 지정 없음).
6. 집금 고르기 인덱스(잔고가 기준 금액 이상인 행을 (네트워크, 자산)으로 찾음, sweep.md 8절)는 집금을 만들 때 더한다.
7. 내역에 발생 시각(벤더 시각)·반영 뒤 잔고 칼럼은 두지 않는다. 발생 시각은 BCTX id로 입금·송금 행에서 찾는다.
8. 내역의 FK 칼럼 `(ntwk_cd, wllt_addr, tkn_smbl)`에 인덱스를 두지 않는다(account.md 5절 머리 'FK 칼럼에는 인덱스'의 예외). 주소별 내역 조회·잔고 = 내역 합 대조를 만들 때 더한다.

### 4.4 줄이기 앞뒤 비교

| | 초안(이 문서 '표' 절, 2026-11-27) | 이 안 |
|---|---|---|
| 표 수 | 2 | 2 |
| 주소별 잔고 칼럼 | 네트워크, 주소, 자산, 풀, 주소 역할, 잔고(6) | `ntwk_cd`, `wllt_addr`, `tkn_smbl`, `bal_amt`(4) |
| 원장 내역 칼럼 | 이벤트 id, 레그, 네트워크, 주소, 자산, 계정 id, 풀, 주소 역할, 증감, 사유, 발생 시각(11) | `bctx_id`, `leg_no`, `rsn_cd`, `ntwk_cd`, `wllt_addr`, `tkn_smbl`, `dlt_amt`, `frst_reg_dttm`(8) |
| 뺀 것 | | 풀·주소 역할·계정 id(결정 3), 발생 시각(결정 7) |
| 바꾼 것 | | 이벤트 id → BCTX id(결정 1), UNIQUE → PK(결정 2) |
| 더한 것 | | 기록 시각 `frst_reg_dttm`, FK 둘(잔고 → 계정 주소, 내역 → 잔고) |

전신(ADR-0053)에서 가져오지 않은 것:

| 장치 | 이유 |
|---|---|
| 원장 번호·번호 발급 행(`bcm_ldgr_cntr_m`) | CORE 이어 읽기가 없어 읽는 곳이 없다(사용자 2026-11-27) |
| 주소별 줄 번호·잔고 행의 마지막 줄 번호·마지막 반영 BCTX | 잔고 = 내역 합은 같은 메서드·같은 트랜잭션·권한으로 지킨다 |
| 반영 뒤 잔고·체인 레그 번호·이벤트 순번 | 읽는 곳이 없다 — 체인 쪽 값은 BCTX id로 입금·송금 행에서 찾는다 |
| 최소 단위 정수 잔고와 자릿수 칸 | 잔고·증감은 실제 값(NUMERIC) |
| 내역 가드 트리거 | 트리거 없음 — 권한(내역 INSERT만) |

### 4.5 나중 목록

- 집금 고르기 인덱스와 `bcm-scheduler`의 잔고 SELECT 권한 — 집금을 만들 때(결정 6).
- 운영 중 잔고 = 내역 합 대조(쿼리·주기·경보) — 일마감·대사 설계 때.
- 일마감 — 나중(없앰 아님). 기준 시각은 일마감 설계 때 정한다(`frst_reg_dttm`은 트랜잭션 시작 시각이라 커밋 순서와 다를 수 있음).
- 온체인 대사 — 내역의 BCTX id로 입금·송금의 txHash·블록을 찾는다. 주소별 잔고 API도 그때.
- 원장 내역 운영 조회 API와 내역의 `(ntwk_cd, wllt_addr, tkn_smbl)` 인덱스 — 운영 설계·대사 때(결정 8).
- 콜드 주소(등록된 외부 주소)의 원장 — 콜드 작업 때(잔고 FK는 지금 계정 주소만).
- 0원 입금이 확정될 수 있는지(`dlt_amt` 0) — 입금 표 설계 때.
- 잔고 행의 바뀐 시각 칼럼 — 운영 조회가 필요해지면.
- 내역 파티셔닝·보관 — 1억 행이 넘으면.

### 4.6 확정 뒤 함께 고칠 문서

- deposit.md 3.1절 그림의 "원장 줄 모으기(입금 id …)" — 결정 1을 받지 않으면(이벤트 id 유지) 이벤트 id로 되돌림.
- sweep.md 6절(멱등 키·사유 이름)·8절 원장 표 줄·9절 14번·11절 ledger.md 줄 — 결정 1·4.
- carry-edge-cases.md 6절 둘째 줄 "(이벤트 id, 레그, 사유) … **제약** UNIQUE" — BCTX id·PK로(결정 1·2).
- carry-decisions.md 5절 첫 줄(멱등 키) — 바뀜으로(결정 1·2). 1절 "안쪽은 최소 단위 정수" 줄 — 원장 금액은 `NUMERIC` 실제 값으로 바뀜(결정 5).
- daw-core-agreements.md 묶음 송금 줄의 "(UNIQUE 이벤트 id·leg·사유)" — BCM 안쪽 키라 CORE 계약은 아니다. 결정 1·2에 맞춰 글만 고친다.
- bcm-restrictions-review.md 원장 키 문장 둘("(이벤트 id, 레그, 사유)") — 결정 1·2.
- progress.md — 원장 표 확정 기록.
