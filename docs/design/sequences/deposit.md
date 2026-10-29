# 입금 시퀀스 (F4)

계약은 [docs/api/asyncapi.yaml](../../api/asyncapi.yaml)(`DEPOSIT`)과 [openapi.yaml](../../api/openapi.yaml)(보류 조회), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 2·4절.
수신함 표는 `common`이 가진다. 표 이름은 F4 표 설계 때 정한다.
3절(입금 판단)·4절(주기 조회)·5절(보류 조회)은 이어서 쓴다.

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
- 도착 순서에 기대지 않는다(FB-WH-05, DFNS-WH-05). 같은 사건의 판정은 3절에서 벤더 시각으로 가린다.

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
  U->>D: 회수 작업 행 선점(lease 토큰, 조건부 UPDATE) + 마지막 접수 성공 시각 읽기
  opt 마지막 접수 성공 시각이 24시간보다 오래됨
    U-->>U: 경보 — 그 시각부터 지금 − 24시간까지는 이 경로로 못 찾음(4절로 넘김)
  end
  U->>P: resend_by_query(statuses 기본 FAILED·ON_HOLD, 창 = 지금 − 24시간 ~ 지금)
  P->>V: POST /webhooks/{id}/notifications/resend_by_query
  alt 202 · 200 total 0
    rect rgba(46, 160, 67, 0.18)
    U->>D: 마지막 접수 성공 시각 저장(내 토큰일 때만)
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
- 공백 판정은 이번 요청 전에 읽은 마지막 접수 성공 시각으로 한다. 24시간보다 오래됐으면 그 구간의 놓친 알림은 이 경로로 못 찾으므로 경보하고, 그 구간은 주기 조회(4절)로 메우도록 4절에서 정한다.
- 202는 재전송 접수일 뿐이다. 저장하는 시각은 접수 성공 시각이다.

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
