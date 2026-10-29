# 입금 시퀀스 (F4)

계약은 [docs/api/asyncapi.yaml](../../api/asyncapi.yaml)(`DEPOSIT`)과 [openapi.yaml](../../api/openapi.yaml)(보류 조회), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 2·4절.
수신함 표는 `common`이 가진다. 표 이름은 F4 표 설계 때 정한다.

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·결과 모름·아무것도 바꾸지 않음 · 빨강 오류 응답·거절·보류. 회색은 한 트랜잭션.

## 1. 웹훅 받기 — bcm-webhook

```mermaid
sequenceDiagram
  autonumber
  participant V as 벤더
  participant W as bcm-webhook
  participant U as common.usecase
  participant P as provider-webhook
  participant D as DB

  V->>W: POST 웹훅(원문 바이트, 서명 헤더)
  W->>U: 받기(벤더, 원문 바이트, 헤더)
  U->>P: 서명 확인(원문 바이트 그대로)
  alt 확인할 키를 못 얻음(Fireblocks JWKS 조회 실패)
    rect rgba(210, 153, 34, 0.20)
    W-->>V: 503 — 저장하지 않음, 벤더가 다시 보냄
    end
  else 서명이 틀림 · 서명 헤더 없음/둘 · Dfns timestampSent 5분 초과
    rect rgba(218, 54, 51, 0.18)
    W-->>V: 401 — 저장하지 않음
    end
  else 서명 맞음
    U->>U: 전달 id 읽기(본문의 최상위 id만)
    rect rgba(127, 127, 127, 0.15)
      note over U,D: 한 트랜잭션
      alt 전달 id를 읽음
        U->>D: 수신함에 원문 INSERT(벤더, 전달 id, 원문, 받은 시각) — ON CONFLICT DO NOTHING
      else 전달 id를 못 읽음
        rect rgba(218, 54, 51, 0.18)
        U->>D: 수신함에 원문 INSERT(전달 id 없음), 그 입력 보류
        end
      end
    end
    W-->>V: 200(새로 넣었든 이미 있든)
  end
```

- 서명은 받은 원문 바이트로 확인한다. 다시 직렬화한 본문으로 확인하지 않는다(DFNS-ANS-15).
- Fireblocks: 헤더 `Fireblocks-Webhook-Signature`의 Detached JWS, JWS 헤더 `kid`로 환경별 JWKS 키를 찾는다(RS512, FB-WH-06). 모르는 `kid`면 JWKS를 새로 받아 다시 확인한다. 그래도 키가 없으면 서명이 틀린 것으로 본다.
- Dfns: 헤더 `X-DFNS-WEBHOOK-SIGNATURE: sha256=<hex>` — 원문 바이트의 HMAC-SHA256(webhook secret). `timestampSent`가 5분보다 오래되면 거절한다(DFNS-WH-01).
- 웹훅 앱은 해석하지 않는다. 읽는 것은 서명 확인과 전달 id뿐이다. 해석은 `bcm-watcher`(3절).
- 같은 (벤더, 전달 id)는 한 번만 넣는다(UNIQUE). 다시 온 같은 전달은 200만 돌려준다.
- 수신함 UNIQUE가 거르는 것은 같은 전달 id뿐이다. Dfns 재시도는 시도마다 id가 다를 수 있어(DFNS-WH-04) 같은 사건이 여러 입력으로 들어올 수 있고, 그 중복은 3절의 관찰·전이 키가 거른다.
- 전달 id를 못 읽은 원문도 버리지 않고 넣고, 그 입력을 보류한다(DFNS-WH-04).
- 웹훅 앱은 수신함에 INSERT만 한다(UPDATE·DELETE 권한 없음). 벤더 API·Kafka 자격 증명이 없다.
- 도착 순서에 기대지 않는다(FB-WH-05, DFNS-WH-05). 같은 사건의 판정은 3.4절 표로 한다.

## 2. 놓친 웹훅 회수 — bcm-watcher

### 2.1 Fireblocks — 재전송 요청

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-watcher(간격마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant V as Fireblocks
  participant W as bcm-webhook
  participant D as DB

  X->>U: 놓친 웹훅 회수
  U->>D: 회수 작업 행 선점(lease 토큰, 조건부 UPDATE) + 마지막 성공 창 끝 읽기
  opt 마지막 성공 창 끝이 24시간보다 오래됨
    U-->>U: 경보 — 그 시각부터 지금 − 24시간까지는 이 경로로 못 찾음(4.2절로 넘김)
  end
  U->>P: resend_by_query(statuses 기본 FAILED·ON_HOLD, 창 = 지금 − 24시간 ~ 지금)
  P->>V: POST /webhooks/{id}/notifications/resend_by_query
  alt 202 · 200 total 0
    rect rgba(46, 160, 67, 0.18)
    U->>D: 마지막 성공 창 끝 = 이번 창 끝 저장 + 공백이 있었으면 공백 행 INSERT(내 토큰일 때만, 한 갱신)
    V-->>W: 재전송 웹훅 → 1절
    end
  else 거절 · 429 · 응답 없음 · 깨진 응답
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 다음 주기에 그때의 최근 24시간 창으로 다시
    end
  end
  U->>D: 맡음 풀기(내 토큰일 때만)
```

- 주기마다 늘 최근 24시간 창을 다시 보낸다. 창을 앞으로 옮기는 상태를 두지 않는다. 뒤늦게 실패한 알림도 24시간 안이면 다음 주기에 잡힌다.
- 창은 최근 72시간 안, 한 번에 24시간 이하다(FB-WH-04). 직접 시험 1회에서 창은 알림 `createdAt` 기준이었고 시작과 끝이 같으면 400이었다(FB-WH-12).
- 직접 시험에서 재전송은 원래 전달과 같은 알림 id·같은 원문 바이트로 왔다(FB-WH-10·FB-WH-12 관찰). 수신함 UNIQUE가 같은 알림 id를 거른다.
- 공백 판정은 이번 요청 전에 읽은 마지막 성공 창 끝으로 한다. 24시간보다 오래됐으면 경보하고, 이번 요청이 접수 성공일 때 (마지막 성공 창 끝, 이번 창 시작]을 공백 행으로 넣는다. 공백은 4.2절이 메운다.
- 202는 재전송 접수일 뿐이다. 저장하는 값은 접수에 성공한 요청의 창 끝이다.

### 2.2 Dfns — 실패한 전달 목록

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-watcher(2분마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant V as Dfns
  participant D as DB

  X->>U: 놓친 웹훅 회수
  U->>D: 회수 작업 행 선점(lease 토큰, 조건부 UPDATE)
  loop nextPageToken이 없을 때까지
    U->>P: List Webhook Events(deliveryFailed=true, limit, paginationToken)
    P->>V: GET /webhooks/{id}/events
    V-->>P: items[], nextPageToken
    alt HTTP 오류 · 응답 없음 · 깨진 본문(items 없음 등) · 커서가 잘못됨 · 비었는데 nextPageToken 있음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 끝으로 보지 않음(토큰 유무와 상관없이) — 이번 회수 중단, 경보, 다음 주기에 처음부터
      end
    else 올바른 쪽
      loop 사건마다
        alt 수신함에 같은 id가 없음
          rect rgba(46, 160, 67, 0.18)
          U->>D: 수신함에 INSERT(벤더 Dfns, 전달 id = 사건 id, 목록이 준 본문, 회수 표시) — ON CONFLICT DO NOTHING
          end
        else 이미 있음
          rect rgba(56, 139, 253, 0.16)
          U-->>U: 건너뜀
          end
        end
      end
    end
  end
  U->>D: 맡음 풀기(내 토큰일 때만)
```

- 재시도 중인 전달도 목록에 있다. 끝까지 읽는다(DFNS-WH-05·DFNS-WH-12).
- 끝은 올바른 쪽에 `nextPageToken`이 없을 때뿐이다(`items`가 비어도 됨).
- 이미 원문이 있는 사건은 회수하지 않는다(DFNS-WH-12).
- 회수한 본문은 서명이 없다. 벤더 API로 받은 것이라 서명 확인 없이 넣고 회수 표시를 남긴다.
- Dfns는 실패한 전달을 24시간 안에 최초 포함 총 5회(재시도 최대 4회) 보낸다(DFNS-WH-05). 회수한 사건과 재시도 도착은 전달 id가 다를 수 있어 수신함에서 다 걸러지지 않는다 — 3절의 관찰·전이 키가 거른다.
- 웹훅 사건 기록은 31일 보관된다(DFNS-WH-05). 회수가 30일 넘게 성공하지 못하면 경보하고 사람에게 넘긴다.
- 회수 작업 행은 벤더마다 하나다(UNIQUE). 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다.
- 설정: Fireblocks 회수 간격, Dfns 회수 간격(2분), 쪽 크기.

## 3. 입금 판단 — bcm-watcher

### 3.1 입력 하나 처리

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-watcher(간격마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant T as transfer.port
  participant L as ledger.usecase
  participant D as DB

  X->>U: 입금 판단
  U->>D: 판단 작업 행 선점(lease 토큰, 조건부 UPDATE)
  U->>D: 처리 안 된 입력을 수신함 id 순서로 읽기
  loop 입력마다
    U->>P: 해석(원문)
    opt Fireblocks 관찰이 지금 입금과 다른 블록 · 빠짐
      U->>P: 그 거래 단건 조회(트랜잭션 밖) — 응답으로 판단
    end
    rect rgba(127, 127, 127, 0.15)
      note over U,D: 한 트랜잭션(입력 하나)
      alt 해석 불가 · 다른 workspace/조직 · 모르는 벤더 상태 · 동결
        rect rgba(218, 54, 51, 0.18)
        U->>D: 입력째 보류
        end
      else BCM 지갑에서 나간 거래의 알림
        U->>T: 송금 재확인 요청(벤더 송금 id) — 3.2
      else BCM 주소로 들어온 이동(레그 여럿일 수 있음)
        loop 레그마다
          U->>D: 관찰 INSERT(관찰 키) — ON CONFLICT DO NOTHING
          U->>U: 받는 쪽 가르기(3.2)
          opt 입금
            U->>D: 입금 찾기(3.3) · 단계 전이(3.4)
            opt 전이가 생김
              U->>D: 전이 INSERT(입금, 단계) · 아웃박스에 이벤트
              opt FINALIZED
                U->>L: 원장 쓰기(FINALIZED 이벤트 id, 레그 1개, DEPOSIT_FINALIZED)
              end
            end
          end
        end
      end
      U->>D: 입력 처리 표시(처리 안 됨 · 내 토큰일 때만)
    end
  end
  U->>D: 맡음 풀기(내 토큰일 때만)
```

- 입력 하나가 한 트랜잭션이다. 트랜잭션 안에서는 벤더·체인을 부르지 않는다. 판단은 입력 원문으로 하고, 단건 조회한 입력은 조회 응답으로 한다.
- 판단 작업 행은 하나다. 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다. 처리 표시가 0행이면(토큰을 잃음) 그 트랜잭션을 되돌린다.
- 보류한 입력도 처리 표시를 한다. 보류는 다음 입력을 막지 않는다.
- 도착 순서·벤더 시각으로 관찰의 앞뒤를 가리지 않는다. 판단은 3.4절 표로만 한다.
- 동결(3.4)은 레그 가르기 전에 입력째 보류한다(`SCREENING_HELD`).
- 해석은 `provider-deposit`가 한다. 벤더 상태 해석표는 근거 ID를 단다. 해석 결과는 레그마다 (네트워크, txHash, 레그 키, 블록 번호, 블록 해시, from, to, 자산, 금액 문자열, 벤더 상태, 벤더 시각)이다.
- 레그 키는 Fireblocks `blockchainIndex`, Dfns `index`다(FB-TX-20, DFNS-HIST-07). 번호가 없는 native 최상위 이동은 `top`이다.
- 블록 해시는 Fireblocks만 준다. Dfns는 블록 번호만 비교한다(DFNS-WH-09).
- 벤더 시각: Fireblocks는 거래 `lastUpdated`(FB-TX-13), Dfns는 사건 `timestamp`(DFNS-WH-09). 이벤트 `occurredAt`에만 쓴다.
- 재전송은 처음 만든 원문 그대로 온다(FB-WH-10).
- Fireblocks 관찰이 지금 입금과 블록이 다르거나 빠짐이면, 판단 전에 그 거래를 단건 조회하고(FB-ANS-04) 그 응답을 관찰로 판단한다. 조회가 실패하면 그 입력은 처리하지 않은 채 두고 다음 입력으로 간다. 다음 주기에 다시 한다.

**관찰 키** — UNIQUE(벤더, 관찰 내용). 관찰 내용은 해석 결과의 칸 전부와 방향(`In`·`Out`), 관찰한 지갑이다. 내용이 모두 같은 관찰만 하나로 친다. 같은 사건이 다른 전달 id로 다시 와도(DFNS-WH-04) 관찰은 하나다. 이미 있으면 그 레그는 건너뛴다.

### 3.2 받는 쪽 가르기

레그마다 위에서부터 처음 맞는 줄 하나로 정한다.

| # | 경우 | 처리 |
|---|---|---|
| 1 | 관리 밖 자산(카탈로그에 없거나 고객 대상이 아님, ETH 같은 가스용) | 관찰 기록만. 이벤트·보류 없음. 같은 거래의 다른 레그는 이어서 판단 |
| 2 | 금액 문자열이 카탈로그 자릿수에 정확히 맞지 않음(FB-TX-19) | 관찰 보류 `AMOUNT_PRECISION` |
| 3 | 받는 주소가 BCM 주소가 아님 | 입력째 보류 |
| 4 | 3.3절로 찾은 입금이 없고, 받는 주소가 재고 주소이며 연결 전 입금(3.5) | 연결 전 입금 행을 만들고 입금 보류 `STOCK_PRE_ASSIGN` |
| 5 | 보낸 주소를 모름 | 관찰 보류 `RECEIPT_NO_SENDER` |
| 6 | 보낸 주소도 BCM 주소 | 내부 이동 도착 기록(transfer.md 7절). 입금을 만들지 않음 |
| 7 | 그 밖 | 입금(3.3·3.4) |

- 관리 여부를 먼저 가린다. 관리 밖 레그는 같은 거래의 관리 자산 처리를 막지 않는다.
- Fireblocks는 wallet을 만들지 않은 자산도 vault로 들어온 거래를 만든다(FB-VAULT-12). 1번으로 간다.
- BCM 지갑에서 나간 거래의 알림은 송금 재확인 요청만 한다(transfer.md 7절). 본문 상태로 판정하지 않는다. Fireblocks는 거래 id, Dfns는 `wallet.transfer.*`의 송금 id를 넘긴다. Dfns `wallet.blockchainevent.detected`의 `Out` 사건은 관찰 기록만 한다.
- Fireblocks에서 BCM 지갑끼리 이동하면 받는 vault 쪽에 따로 들어온 거래가 생긴다(FB-TX-28). 6번으로 간다.

### 3.3 입금 찾기 — 입금 하나는 한 거래 안의 이동 하나

1. 같은 (네트워크, txHash, 블록, 레그 키)의 입금이 있으면 그 입금이다. 이동 내용(to, 자산, 금액, from)이 다르면 그 입금 보류 `CONFLICTING_FACTS`.
2. 없으면 같은 (네트워크, txHash)에서 블록이 다르고 이동 내용(to, 자산, 금액, from)이 같은 입금을 찾는다.
   - 없음: 새 입금(`dep_` id)
   - `FINALIZED`가 있음: 먼저 만든 `FINALIZED` 입금 하나 — 3.4의 `FINALIZED`·다른 블록(보류)
   - 아니면 `CONFIRMED`를 먼저, 그 안에서 먼저 만든 것 하나. 그 입금의 블록이 바뀐 것이다(3.4). 고르지 않은 입금은 그대로 둔다.
- 블록은 블록 번호와(있으면) 블록 해시다.
- 입금 행은 지금 블록·레그 키를 가진다. UNIQUE(네트워크, txHash, 블록 번호, 레그 키).
- 받는 계정·풀·주소 역할은 입금을 만들 때 받는 주소에서 읽어 둔다.
- 입금 행은 벤더 거래 id(Fireblocks 거래 `id`)를 가진다.

### 3.4 단계 전이

벤더 상태는 해석표가 넷 중 하나로 읽는다. 해석표에 없는 상태는 입력째 보류다(FB-TX-16, DFNS-TX-10).

| 읽은 상태 | Fireblocks | Dfns |
|---|---|---|
| 블록 포함 | `CONFIRMING` + `blockInfo` + 확인 수 1 이상(FB-TX-35) | 쓰지 않음(`Included`는 오지 않았고 확정 처리 금지, DFNS-CONF-03) |
| 확정 | `COMPLETED` | `wallet.blockchainevent.detected` `Confirmed`(DFNS-CONF-01) |
| 빠짐 | `FAILED`·`CANCELLED`(예: `DROPPED_BY_BLOCKCHAIN`, FB-ANS-01·FB-ANS-02) | 해석표에 없음 |
| 동결 | `REJECTED` + `AUTO_FREEZE`·`FROZEN_MANUALLY`·`REJECTED_AML_SCREENING`(FB-TX-40) | 해석표에 없음 |

- `CONFIRMING`인데 블록 정보가 없거나 확인 수가 0이면 관찰 기록만 한다(FB-TX-35).

| 입금 지금 | 읽은 상태 | 처리 | 이벤트(순번) |
|---|---|---|---|
| 없음 | 블록 포함 | 입금 만들기 `CONFIRMED` | `CONFIRMED`(1) |
| 없음 | 확정 | 입금 만들기 `FINALIZED`, 원장 | `CONFIRMED`(1)·`FINALIZED`(2) |
| 없음 | 빠짐 | 관찰 기록만 | 없음 |
| `CONFIRMED` | 블록 포함(같은 블록) | 없음 | 없음 |
| `CONFIRMED` | 블록 포함(다른 블록) | 블록·레그 키 바꾸기 | 없음 |
| `CONFIRMED` | 확정(다른 블록) | 블록·레그 키 바꾸기, `FINALIZED`, 원장 | `FINALIZED`(2) |
| `CONFIRMED` | 확정 | `FINALIZED`, 원장 | `FINALIZED`(2) |
| `CONFIRMED` | 빠짐 | `DROPPED`(닫힘) | `DROPPED`(2) |
| `FINALIZED` | 블록 포함 · 확정(같은 블록) | 없음 | 없음 |
| `FINALIZED` | 블록 포함 · 확정(다른 블록) | 입금 보류 `REINCLUDED_AFTER_FINAL` | 없음 |
| `FINALIZED` | 빠짐 | 입금 보류 `REVERSED_AFTER_FINAL`·경보 | 없음 |
| `DROPPED` | 블록 포함 · 빠짐 | 관찰 기록만 | 없음 |
| `DROPPED` | 확정 | 입금 보류 `REINCLUDED_AFTER_DROP` | 없음 |

- 전이는 UNIQUE(입금, 단계)다. 같은 단계 전이가 이미 있으면 아무것도 하지 않는다. 같은 사건이 여러 입력으로 오거나(DFNS-WH-04) `COMPLETED`가 여러 번 와도(FB-TX-16) 이벤트·원장은 한 번이다.
- 입금 상태 갱신은 조건부 UPDATE(`WHERE 상태 = 앞 상태`)다. `FINALIZED`·`DROPPED`는 닫힘이고 바뀌지 않는다.
- 처음 본 상태가 확정이면 `CONFIRMED`와 `FINALIZED`를 같은 블록·금액·벤더 시각으로 이어서 넣는다. Dfns 입금은 늘 이렇다.
- 블록만 바뀌면 이벤트를 내지 않는다. 다음 이벤트에 새 블록·레그 키가 실린다.
- 동결은 3.1절에서 입력째 보류한다. 입금을 만들거나 바꾸지 않는다(`CONFIRMED`면 그대로). 원장·이벤트 없음. 같은 거래의 뒤 알림은 막지 않는다(FB-ANS-03).
- 확정 뒤 되돌림·다시 들어감은 이벤트·전이·원장 없이 보류만 한다. 입금은 `FINALIZED` 그대로다.
- `FINALIZED` 전이·아웃박스 이벤트·원장 쓰기는 한 트랜잭션이다(ledger.md 1절). 원장 사유는 `DEPOSIT_FINALIZED`(+), 레그 0.
- 이벤트 칸의 `occurredAt`은 그 단계 관찰의 벤더 시각이다.

### 3.5 연결 전 재고 주소로 들어온 입금

- 판단할 때 받는 주소의 재고가 READY·DISCARDED면 연결 전 입금이다. ASSIGNED면 고객 입금이다(시각을 비교하지 않음).
- 입금 행을 연결 전 표시로 만들고(전이·이벤트·원장 없음) 입금 보류 `STOCK_PRE_ASSIGN`을 건다. 운영자가 수동으로 처리한다.
- 연결 전 입금 행은 이벤트·원장을 내지 않는다. 뒤 관찰은 3.3절로 그 행을 찾고, 열린 보류 때문에 전이하지 않는다. 다른 블록에서 찾았으면 그 행의 블록·레그 키는 같은 트랜잭션에서 바꾼다.
- 재고가 READY면 같은 트랜잭션에서 폐기한다(조건부 UPDATE `WHERE 상태 = READY`). 0행이면(그 사이 연결됨) 연결은 그대로 두고 보류만 한다(account.md 3.6절).

### 3.6 보류

| 사유 | 대상 | 경우 |
|---|---|---|
| `INPUT_UNDECODABLE` | 입력 | 해석 불가 · 다른 workspace/조직 · 받는 주소가 BCM 주소가 아님 · 전달 id 없음(1절) |
| `UNKNOWN_VENDOR_STATUS` | 입력 | 해석표에 없는 벤더 상태 |
| `SCREENING_HELD` | 입력 | 동결 |
| `AMOUNT_PRECISION` | 관찰 | 금액 자릿수 안 맞음 |
| `STOCK_PRE_ASSIGN` | 입금 | 연결 전 재고 주소 입금 |
| `RECEIPT_NO_SENDER` | 관찰 | 보낸 주소 모름 |
| `CONFLICTING_FACTS` | 입금 | 같은 거래·블록·레그 키인데 이동 내용이 다름 |
| `REINCLUDED_AFTER_FINAL` | 입금 | 확정 뒤 다른 블록(블록 포함·확정) |
| `REVERSED_AFTER_FINAL` | 입금 | 확정 뒤 빠짐 |
| `REINCLUDED_AFTER_DROP` | 입금 | 빠진 뒤 확정 |
| `INTERNAL_RECEIPT` | 관찰 | 내부 이동 도착 기록에서 맞는 내부 이동이 없음 · 확인된 사실과 어긋남(transfer.md 7절) |

- 보류는 UNIQUE(사유, 대상)다. 같은 사건이 다시 와도 두 번 보류하지 않는다. 보류는 지우지 않는다(DELETE 권한 없음).
- 입금 보류가 열려 있으면 그 입금의 다음 전이를 하지 않는다. 관찰은 계속 기록한다.
- 보류를 푸는 방법은 나중에 정한다(운영 단계).

## 4. 주기 조회 — bcm-watcher

Fireblocks만 한다.

### 4.1 끝나지 않은 들어온 거래 재조회

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-watcher(간격마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant V as Fireblocks
  participant D as DB

  X->>U: 재조회
  U->>D: 다음 확인 시각이 지난 추적 행을 FOR UPDATE SKIP LOCKED로 골라 다음 확인 시각 = 지금 + 간격
  loop 추적 행마다
    U->>P: 거래 단건 조회(벤더 거래 id)
    P->>V: GET /v1/transactions/{id}
    alt 응답 받음
      rect rgba(46, 160, 67, 0.18)
      U->>D: 수신함에 INSERT(전달 id = 거래 id + 응답 원문 해시, 조회 표시) — ON CONFLICT DO NOTHING
      end
    else 오류 · 429 · 응답 없음 · 깨진 응답
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 다음 확인 시각에 다시
      end
    end
  end
```

- 추적 행: UNIQUE(벤더 거래 id), 다음 확인 시각. 3절이 Fireblocks 들어온 거래를 처음 관찰할 때 만든다(입금이 아직 없어도, 동결로 입력째 보류해도, 내부 이동이어도). 관리 밖 자산만 있는 거래는 만들지 않는다. 그 거래의 벤더 상태가 끝(`COMPLETED`·`FAILED`·`CANCELLED`·`BLOCKED`, FB-TX-16)으로 관찰되면 같은 트랜잭션에서 닫는다.
- 끝나지 않은 들어온 거래는 벤더 거래 id로 단건 조회한다(FB-ANS-04).
- 조회 응답은 웹훅과 같이 수신함에 넣고 3절이 판단한다.
- 설정: 재조회 간격, 한 번에 고르는 수.

### 4.2 Fireblocks 공백 메우기

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-watcher(간격마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant V as Fireblocks
  participant D as DB

  X->>U: 공백 메우기
  U->>D: 회수 작업 행 선점(2.1절과 같은 행) + 메우지 않은 공백 하나 읽기
  loop 다음 쪽이 없을 때까지
    U->>P: 거래 목록(after = 공백 시작 − 겹침, before = 공백 끝)
    P->>V: GET /v1/transactions?after&before&limit
    alt 올바른 쪽
      rect rgba(46, 160, 67, 0.18)
      U->>D: 들어온 거래마다 수신함에 INSERT(전달 id = 거래 id + 응답 원문 해시, 조회 표시) — ON CONFLICT DO NOTHING
      end
    else 오류 · 429 · 응답 없음 · 깨진 쪽
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 이번 메우기 중단, 다음 주기에 그 공백 처음부터
      end
    end
  end
  U->>D: 공백 메움 표시(내 토큰일 때만)
  U->>D: 맡음 풀기(내 토큰일 때만)
```

- 공백 행은 2.1절이 접수 성공 때 넣는다. UNIQUE(벤더, 공백 시작).
- 거래 목록의 창은 거래 생성 시각 기준이다(FB-ANS-04). 공백 시작에서 겹침(설정, 기본 1시간)만큼 앞에서 읽는다. `orderBy`를 쓰지 않는다. limit은 최대 500.
- 끝은 올바른 쪽에 다음 쪽이 없을 때뿐이다. 중간에 멈추면 그 공백을 처음부터 다시 읽는다(수신함 UNIQUE가 거른다).
- 목록에 온 거래는 지금 상태다. 끝나지 않은 거래는 4.1절 추적 행이 쫓는다.
- 설정: 메우기 간격, 쪽 크기, 겹침.

## 5. 보류 조회 — `GET /admin/holds`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as common.usecase
  participant D as DB

  C->>A: GET /admin/holds?network=&reason=&heldBefore=&limit=&order=&cursor=
  A->>U: 보류 목록(조건)
  alt 요청 값이 틀림
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 400 VALIDATION_FAILED
    end
  else
    rect rgba(46, 160, 67, 0.18)
    U->>D: 풀리지 않은 보류(거르기, 보류 id 순서, limit)
    A-->>C: 200 data[] + pagination{nextCursor, hasMore}
    end
  end
```

- 3.6절의 보류만 나온다(입력·관찰·입금). 송금 보류는 송금 조회의 `holdReason`으로 본다.
- 칸: `holdId`, `reason`, `heldAt`, `network`, `txHash`, `address`, `depositId`, `observationId`. 입력 보류는 `network`·`txHash`·`address`·`depositId`·`observationId`가 null이다.
- `network`·`txHash`·`address`는 보류를 걸 때 보류 행에 같이 쓴다.
- 벤더를 부르지 않는다.
