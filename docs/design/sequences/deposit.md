# 입금 시퀀스

계약은 [docs/api/asyncapi.yaml](../../api/asyncapi.yaml)(`DEPOSIT`), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 2·4절.
수신함 표는 `common`이 가진다. 표 이름은 F4 표 설계 때 정한다.

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·벤더에 생겼는지 모름·아무것도 바꾸지 않음 · 빨강 오류 응답·거절·보류. 회색은 한 트랜잭션.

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
- 웹훅 앱은 해석하지 않는다. 읽는 것은 서명 확인과 전달 id뿐이다. 해석은 `bcm-relay`(3절).
- 같은 (벤더, 전달 id)는 한 번만 넣는다(UNIQUE). 다시 온 같은 전달은 200만 돌려준다.
- 수신함 UNIQUE가 거르는 것은 같은 전달 id뿐이다. Dfns 재시도는 시도마다 id가 다를 수 있어(DFNS-WH-04) 같은 사건이 여러 입력으로 들어올 수 있고, 그 중복은 3절의 관찰·전이 키가 거른다.
- 전달 id를 못 읽은 원문도 버리지 않고 넣고, 그 입력을 보류한다(DFNS-WH-04).
- 웹훅 앱은 수신함에 INSERT만 한다(UPDATE·DELETE 권한 없음). 벤더 API·Kafka 자격 증명이 없다.
- 도착 순서에 기대지 않는다(FB-WH-05, DFNS-WH-05). 같은 사건의 판정은 3.4절 표로 한다.

## 2. 놓친 웹훅 회수 — bcm-relay

### 2.1 Fireblocks — 재전송 요청

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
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
  U->>D: 선점 해제(내 토큰일 때만)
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
  participant X as bcm-relay(2분마다)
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
  U->>D: 선점 해제(내 토큰일 때만)
```

- 재시도 중인 전달도 목록에 있다. 끝까지 읽는다(DFNS-WH-05·DFNS-WH-12).
- 끝은 올바른 쪽에 `nextPageToken`이 없을 때뿐이다(`items`가 비어도 됨).
- 이미 원문이 있는 사건은 회수하지 않는다(DFNS-WH-12).
- 회수한 본문은 서명이 없다. 벤더 API로 받은 것이라 서명 확인 없이 넣고 회수 표시를 남긴다.
- Dfns는 실패한 전달을 24시간 안에 최초 포함 총 5회(재시도 최대 4회) 보낸다(DFNS-WH-05). 회수한 사건과 재시도 도착은 전달 id가 다를 수 있어 수신함에서 다 걸러지지 않는다 — 3절의 관찰·전이 키가 거른다.
- 웹훅 사건 기록은 31일 보관된다(DFNS-WH-05). 회수가 30일 넘게 성공하지 못하면 경보하고 사람에게 넘긴다.
- 회수 작업 행은 벤더마다 하나다(UNIQUE). 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다.
- 설정: Fireblocks 회수 간격, Dfns 회수 간격(2분), 쪽 크기.

## 3. 입금 판단 — bcm-relay

### 3.1 입력 하나 처리

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant T as transfer.usecase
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
                U->>U: 원장 줄 모으기(입금 id, 레그 0, DEPOSIT_FINALIZED)
              end
            end
          end
        end
      end
      U->>D: 입력 처리 표시(처리 안 됨 · 내 토큰일 때만)
      opt 모은 원장 줄이 있음
        U->>L: 원장 쓰기 — 입력 하나에 한 번, 트랜잭션 끝
      end
    end
  end
  U->>D: 선점 해제(내 토큰일 때만)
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

레그마다 위에서부터 처음 맞는 줄 하나로 정한다. 받는 주소가 연결 전 재고 주소이고 보낸 주소가 BCM 주소로 확인되지 않으면 표보다 먼저 3.5절로 간다(자산·서비스 목록과 상관없이). 보낸 주소가 BCM 주소면 표를 위에서부터 적용한다.

| # | 경우 | 처리 |
|---|---|---|
| 1 | 관리 밖 자산(그 네트워크의 자산 목록(`GET /assets`)에 없음, 가스 자산(EVM은 ETH, Solana는 SOL) 포함) | 관찰 기록만. 이벤트·보류 없음. 같은 거래의 다른 레그는 이어서 판단 |
| 2 | 금액 문자열이 카탈로그 자릿수에 정확히 맞지 않음(FB-TX-19) | 관찰 보류 `AMOUNT_PRECISION` |
| 3 | 받는 주소가 BCM 주소가 아님 | 입력째 보류 |
| 4 | 보낸 주소를 모름 | 관찰 보류 `RECEIPT_NO_SENDER` |
| 5 | 보낸 주소도 BCM 주소 | 내부 이동 도착 확인(transfer.md 7절). 입금을 만들지 않음. '없음'을 받으면 관찰 보류 `INTERNAL_RECEIPT`(3.6절) |
| 6 | 그 밖 | 입금(3.3·3.4). 3.3절에서 이어지는 입금이 없는데 매핑 밖이면(아래 '매핑 밖 입금') 입금을 만들지 않고 관찰 기록(경보는 아래 '매핑 밖 입금'). 이벤트·원장 없음(사용자 2026-12-08) |

- 관리 여부를 먼저 가린다. 관리 밖 레그는 같은 거래의 관리 자산 처리를 막지 않는다.
- 받는 주소는 계정 주소(account.md 5.9절, (네트워크, 주소))에서 먼저 찾는다 — 있으면 그 계정의 주소이고 입금(6번)의 계정 귀속도 이것이다(사용자 2026-12-01). 없을 때만 BCM 재고 주소인지와 재고 상태를 네트워크 기본 주소(account.md 5.5절)로 찾는다 — 자산 행이 아직 없는 재고도 찾혀 이 절 첫 문장(연결 전 재고)으로 간다.
- 연결된 계정 주소로 자산 목록에 열리기 전에 처음 관찰한 입금(재고 보강 중, account.md 3.5절)도 1번이다(연결 전 재고 주소는 이 절 첫 문장의 조건대로). 기록만 남고 운영자가 처리한다(운영 설계).
- 같은 (네트워크, txHash, 받는 주소, 자산)을 목록에 열리기 전에 하나라도 관찰했으면, 그 네 값이 같은 레그는 열린 뒤에 처음 관찰한 것도 모두 1번이다(블록·레그 키가 바뀌어도, 한 거래가 같은 주소로 같은 자산을 여러 번 보내도). 그런 관찰이 없으면 지금 목록으로 판단한다.
- 매핑 밖 입금(6번, 사용자 2026-12-08)
  - 매핑을 읽는 때: 받는 주소가 계정 주소이고 3.3절 1·2번으로 이어지는 입금이 없는 레그는, 2·4·6번 줄에서 끝나면(2·4번 관찰 보류, 6번의 3.4절 '관찰 기록만' 포함) 관찰할 때 그 계정의 계정 매핑(account.md 5.9절, `map_stcd = 'MAPPED'`)을 읽는다. 그 (네트워크, 자산)이 매핑돼 있지 않으면 같은 트랜잭션에 그 네 값((네트워크, txHash, 받는 주소, 자산))을 '매핑 없을 때 관찰'로 기록한다. 보류·관찰 기록 처리는 그대로다. 1번(목록 기준 기록이 따로 있음)·5번(내부 이동 도착 확인 — 입금이 아님)은 매핑을 읽지 않는다.
  - 입력째 보류할 때(3.1절)도 우리 workspace·조직의 입력이고 네 값을 읽은 레그가 위 조건(계정 주소, 이어지는 입금 없음, 매핑 없음)이면 같은 기록을 남긴다.
  - 입금을 막는 때: 6번에서 이어지는 입금이 없고, 지금 매핑이 없거나 그 네 값의 '매핑 없을 때 관찰' 기록이 있으면 매핑 밖이다. 그 기록이 있는 네 값은 매핑을 더한 뒤에 다시 관찰해도 매핑 밖이다.
  - 이미 있는 입금(3.3절 1·2번으로 찾음)에는 매핑을 쓰지 않는다. 이미 만든 입금은 매핑을 빼도 끝까지 가고, 그 입금에 이어지는 관찰은 '매핑 없을 때 관찰'로 기록하지 않는다.
  - 기준은 관찰이다(벤더 시각으로 앞뒤를 가리지 않음 — 3.1절). 그런 기록이 없으면 지금 매핑으로 판단한다 — 체인에는 매핑 전에 들어왔어도 BCM이 매핑 뒤에 처음 본 입금은 입금이 된다(사용자 2026-12-08).
  - 기록 꼴은 관찰 기록 + 경보다(3.6절 보류 사유·보류 목록 없음 — 사용자 2026-12-08). 경보는 그 네 값의 '매핑 없을 때 관찰' 기록을 처음 남길 때 한 번이다. 매핑 전 입금 처리는 나중에 DAW-CORE 요청으로 한다(account.md 5.14절).
- 우리 workspace·조직의 입력을 입력째 보류할 때(3.1절 — 동결·모르는 벤더 상태 등)도 네 값을 읽은 레그가 목록에 열리기 전 조합이면, 그 네 값을 열리기 전에 관찰했다는 기록을 같은 트랜잭션에 남긴다. 보류는 그대로다. 다른 workspace·조직의 입력으로는 이 기록을 남기지 않는다.
- Fireblocks는 wallet을 만들지 않은 자산도 vault로 들어온 거래를 만든다(테스트넷 관찰, FB-VAULT-15). 토큰 wallet을 만들었는지와 상관없이 이 절 첫 문장과 표 순서대로 간다.
- BCM 지갑에서 나간 거래의 알림은 송금 재확인 요청만 한다(transfer.md 7절). 본문 상태로 판정하지 않는다. Fireblocks는 거래 id, Dfns는 `wallet.transfer.*`의 송금 id를 넘긴다. Dfns `wallet.blockchainevent.detected`의 `Out` 사건은 관찰 기록만 한다.
- Fireblocks 테스트넷에서 한 vault가 같은 workspace 다른 vault의 USDC 주소로 보내자(목적지 `ONE_TIME_ADDRESS`) 받는 vault 쪽에 따로 들어온 거래가 생겼다(FB-TX-28). 이런 들어온 거래를 관찰하면 이 절 첫 문장과 표 순서대로 간다(1~4번에 걸리지 않고 보낸 주소도 BCM으로 확인되면 5번).

### 3.3 입금 찾기 — 입금 하나는 한 거래 안의 이동 하나

1. 같은 (네트워크, txHash, 블록, 레그 키)의 입금이 있으면 그 입금이다. 이동 내용(to, 자산, 금액, from)이 다르면 그 입금 보류 `CONFLICTING_FACTS`.
2. 없으면 같은 (네트워크, txHash)에서 블록이 다르고 이동 내용(to, 자산, 금액, from)이 같은 입금을 찾는다.
   - 없음: 새 입금(`dep_` id) — 매핑 밖이면 만들지 않음(3.2절 6번)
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
| 블록 포함 | `CONFIRMING` + `blockInfo` + 확인 수 1 이상(FB-TX-35) | `wallet.blockchain_event.transfer.included` `Included`(온프렘 설정, DQ-38 회신 · DFNS-CONF-03) |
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

- Dfns에서 블록 포함 알림을 켜지 않은 환경은 확정 알림만 받으므로 입금이 늘 `CONFIRMED`(1)·`FINALIZED`(2)를 함께 낸다(두 이벤트의 `occurredAt`·금액이 같다). 켠 환경에서 블록 포함을 먼저 보면 `CONFIRMED`, 확정 때 `FINALIZED`를 따로 낸다(확정을 먼저 보면 위 표대로 함께).
- 블록이 바뀌어 새 블록에서 다시 보이지 않은 입금은 `CONFIRMED`로 오래 남을 수 있다. 계속 다시 확인해 결과가 나면 `FINALIZED` 또는 `DROPPED`를 내고, 오래 남으면 경보하고 사람이 벤더 쪽을 확인한다.

- 전이는 UNIQUE(입금, 단계)다. 같은 단계 전이가 이미 있으면 아무것도 하지 않는다. 같은 사건이 여러 입력으로 오거나(DFNS-WH-04) `COMPLETED`가 여러 번 와도(FB-TX-16) 이벤트·원장은 한 번이다.
- 입금 상태 갱신은 조건부 UPDATE(`WHERE 상태 = 앞 상태`)다. `FINALIZED`·`DROPPED`는 닫힘이고 바뀌지 않는다.
- 처음 본 상태가 확정이면 `CONFIRMED`와 `FINALIZED`를 같은 블록·금액·벤더 시각으로 이어서 넣는다. `Included`를 켜지 않은 Dfns 입금은 늘 이렇다.
- 블록만 바뀌면 입금 행의 블록·레그 키만 갱신하고 이벤트를 내지 않는다.
- 동결은 3.1절에서 입력째 보류한다. 입금을 만들거나 바꾸지 않는다(`CONFIRMED`면 그대로). 원장·이벤트 없음. 같은 거래의 뒤 알림은 막지 않는다(FB-ANS-03).
- 확정 뒤 되돌림·다시 들어감은 이벤트·전이·원장 없이 보류만 한다. 입금은 `FINALIZED` 그대로다.
- `FINALIZED` 전이·아웃박스 이벤트·원장 쓰기는 한 트랜잭션이다(ledger.md 1절). 원장 사유는 `DEPOSIT_FINALIZED`(+), 레그 0. 레그마다 원장을 부르지 않고, 입력 하나의 확정 줄을 모아 트랜잭션 끝에 한 번 부른다(ledger.md 1절 잠금 순서).
- 이벤트 칸의 `occurredAt`은 그 단계 관찰의 벤더 시각이다.

### 3.5 연결 전 재고 주소로 들어온 입금 (사용자 2026-11-30)

- 보낸 주소가 BCM 주소로 확인되지 않은 이동만 해당한다(보낸 주소를 모름 포함). 보낸 주소가 BCM 주소면 3.5절을 건너뛰고 3.2절 표를 위에서부터 적용한다.
- 받는 주소가 계정 주소(account.md 5.9절)에 없고 재고 주소일 때만 해당한다. 판단할 때 그 재고가 PENDING·READY·DISCARDED면 연결 전 입금이다. ASSIGNED면(그 사이 연결됨) 계정 주소를 다시 읽고 3.2절 표를 처음부터 적용한다(시각을 비교하지 않음). 입금을 만드는 분기(6번)에서만 그 계정(고객·은행)에 귀속한다.
- 연결 전 입금은 관찰 기록만 남긴다. 입금 행·전이·이벤트·원장·보류를 만들지 않는다. 처리 방법은 나중에 정한다(운영 설계).
- 재고가 PENDING·READY면 같은 트랜잭션에서 폐기한다(조건부 UPDATE `WHERE 상태 IN (PENDING, READY)`). 0행이면 재고 상태를 다시 읽어 ASSIGNED면(그 사이 연결됨) 계정 주소를 다시 읽고 3.2절 표를 처음부터 적용하고, DISCARDED면 관찰 기록만 남긴다.
- 버린 재고 주소로 뒤에 들어온 입금도 같은 규칙이다(관찰 기록 계속, account.md 3.6절).
- 주소 저장 전 입금, 다른 보류가 먼저 걸린 입력, relay·scheduler 차례 등은 F4 입금 표 설계에서 정한다(account.md 3.6절 요구 목록).

### 3.6 보류

| 사유 | 대상 | 경우 |
|---|---|---|
| `INPUT_UNDECODABLE` | 입력 | 해석 불가 · 다른 workspace/조직 · 받는 주소가 BCM 주소가 아님 · 전달 id 없음(1절) |
| `UNKNOWN_VENDOR_STATUS` | 입력 | 해석표에 없는 벤더 상태 |
| `SCREENING_HELD` | 입력 | 동결 |
| `AMOUNT_PRECISION` | 관찰 | 금액 자릿수 안 맞음 |
| `RECEIPT_NO_SENDER` | 관찰 | 보낸 주소 모름 |
| `CONFLICTING_FACTS` | 입금 | 같은 거래·블록·레그 키인데 이동 내용이 다름 |
| `REINCLUDED_AFTER_FINAL` | 입금 | 확정 뒤 다른 블록(블록 포함·확정) |
| `REVERSED_AFTER_FINAL` | 입금 | 확정 뒤 빠짐 |
| `REINCLUDED_AFTER_DROP` | 입금 | 빠진 뒤 확정 |
| `INTERNAL_RECEIPT` | 관찰 | 내부 이동 도착 확인에서 그 txHash의 내부 이동도, 같은 보낸·받는 주소·자산의 열린 내부 이동도 없음 — transfer는 '없음'만 돌려주고 입금 처리가 남긴다(transfer.md 7절) |

- 보류는 UNIQUE(사유, 대상)다. 같은 사건이 다시 와도 두 번 보류하지 않는다. 보류는 지우지 않는다(DELETE 권한 없음).
- 입금 보류가 열려 있으면 그 입금의 다음 전이를 하지 않는다. 관찰은 계속 기록한다.
- 보류를 사람이 확인·처리하는 방법은 운영 설계에서 정한다.

## 4. 주기 조회 — bcm-relay

### 4.1 오래 끝나지 않은 들어온 거래 재조회

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
  participant U as deposit.usecase
  participant P as provider-deposit
  participant V as 벤더
  participant D as DB

  X->>U: 재조회
  U->>D: 다음 확인 시각이 지난 추적 행을 FOR UPDATE SKIP LOCKED로 골라 다음 확인 시각 = 지금 + 간격
  loop 추적 행마다
    alt Fireblocks
      U->>P: 거래 단건 조회(벤더 거래 id)
      P->>V: GET /v1/transactions/{id}
    else Dfns
      U->>P: 받는 지갑 이력에서 그 txHash의 들어온 행 모두 찾기
      P->>V: GET /wallets/{walletId}/history?direction=In(최신순, 마지막 쪽까지)
    end
    alt 찾음(Dfns는 찾은 행마다)
      rect rgba(46, 160, 67, 0.18)
      U->>D: 수신함에 INSERT(전달 id = 추적 키 + 넣는 원문 해시, 조회 표시) — ON CONFLICT DO NOTHING
      end
    else 못 찾음 · 오류 · 429 · 응답 없음 · 깨진 응답
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 다음 확인 시각에 다시
      end
    end
  end
```

- 추적 행: UNIQUE(추적 키), 다음 확인 시각. 추적 키는 Fireblocks 거래 id, Dfns (지갑 id, txHash)다.
- 3절이 끝나지 않은 들어온 거래를 처음 관찰할 때 만든다(입금이 아직 없어도, 동결로 입력째 보류해도, 내부 이동이어도). 관리 밖 자산만 있는 거래와, 처음 관찰 때 매핑 밖(3.2절 '매핑 밖 입금')인 레그만 있는 거래는 만들지 않는다. 첫 다음 확인 시각은 관찰 시각 + 오래됨 기준이다.
- 넣는 원문: Fireblocks는 단건 조회 응답, Dfns는 찾은 행 하나. 전달 id의 해시도 그 원문의 해시다.
- 닫기는 같은 트랜잭션에서 한다.
  - Fireblocks: 그 거래의 벤더 상태가 끝으로 관찰되면(`COMPLETED`·`FAILED`·`CANCELLED`·`BLOCKED`, FB-TX-16).
  - Dfns: 그 (지갑, txHash)의 `Confirmed`를 관찰했고, 3절 판단 뒤 그 (지갑, txHash)에 보류 없이 `CONFIRMED`로 남은 입금이 없을 때. 입금 대응은 3.3절 결과를 쓴다.
- Dfns 이력은 `Included`·`Confirmed` 행을 함께 준다(DFNS-ANS-16). 찾은 행을 하나씩 수신함에 넣고, 어느 입금에 대응하는지는 3.3절이 정한다(레그 번호가 바뀌어도).
- Dfns 이력 끝은 올바른 쪽에 `nextPageToken`이 없을 때뿐이다. 오류·깨진 쪽이면 이번 조회를 멈추고 다음 확인 시각에 처음부터 읽는다.
- 조회 응답은 웹훅과 같이 수신함에 넣고 3절이 판단한다.
- 추적 행이 만든 뒤 경보 기준(네트워크별, 오래됨 기준보다 김)을 넘도록 닫히지 않으면 경보한다(BCM 안 기록·로그).
- 설정: 오래됨 기준(네트워크별), 경보 기준(네트워크별), 재조회 간격, 한 번에 고르는 수.

### 4.2 Fireblocks 공백 메우기

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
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
  U->>D: 선점 해제(내 토큰일 때만)
```

- 공백 행은 2.1절이 접수 성공 때 넣는다. UNIQUE(벤더, 공백 시작).
- 거래 목록의 창은 거래 생성 시각 기준이다(FB-ANS-04). 공백 시작에서 겹침(설정, 기본 1시간)만큼 앞에서 읽는다. `orderBy`를 쓰지 않는다. limit은 최대 500.
- 끝은 올바른 쪽에 다음 쪽이 없을 때뿐이다. 중간에 멈추면 그 공백을 처음부터 다시 읽는다(수신함 UNIQUE가 거른다).
- 목록에 온 거래는 지금 상태다. 끝나지 않은 거래는 4.1절 추적 행이 쫓는다.
- 설정: 메우기 간격, 쪽 크기, 겹침.
