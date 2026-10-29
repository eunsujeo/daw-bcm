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
  alt 서명이 틀림 · 서명 헤더 없음/둘 · Dfns timestampSent 5분 초과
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
- Fireblocks: 헤더 `Fireblocks-Webhook-Signature`의 Detached JWS, JWS 헤더 `kid`로 환경별 JWKS 키를 찾는다(RS512, FB-WH-06).
- Dfns: 헤더 `X-DFNS-WEBHOOK-SIGNATURE: sha256=<hex>` — 원문 바이트의 HMAC-SHA256(webhook secret). `timestampSent`가 5분보다 오래되면 거절한다(DFNS-WH-01).
- 웹훅 앱은 해석하지 않는다. 읽는 것은 서명 확인과 전달 id뿐이다. 해석은 `bcm-watcher`(3절).
- 같은 (벤더, 전달 id)는 한 번만 넣는다(UNIQUE). 다시 온 같은 전달은 200만 돌려준다.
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
  U->>D: 회수 작업 행 선점(lease 토큰, 조건부 UPDATE) + 직전 창 끝 읽기
  alt 직전 창 끝이 72시간보다 오래됨
    rect rgba(210, 153, 34, 0.20)
    U->>U: 경보 — 창 시작을 72시간 안으로 당김(빠진 구간은 주기 조회 4절이 메움)
    end
  end
  U->>P: resend_by_query(statuses 기본 FAILED·ON_HOLD, 창 = 직전 창 끝 ~ 지금, 24시간 이하)
  P->>V: POST /webhooks/{id}/notifications/resend_by_query
  V-->>P: 202 · 200 total 0
  U->>D: 창 끝 저장(내 토큰일 때만)
  V-->>W: 재전송 웹훅(같은 알림 id·같은 원문 바이트) → 1절
```

- 창은 알림 `createdAt` 기준이고 양 끝을 포함한다. 시작과 끝이 같으면 400이라 보내지 않는다(FB-WH-12).
- 창은 최근 72시간 안, 한 번에 24시간 이하다(FB-WH-04). 24시간보다 긴 공백은 24시간씩 나눠 보낸다.
- 재전송은 원래 전달과 같은 알림 id·같은 원문 바이트로 온다(FB-WH-08). 수신함의 UNIQUE가 중복을 거른다.
- 재전송 도착은 최대 약 58초 늦을 수 있다. 다음 창은 직전 창 끝에서 이어서 시작한다(겹쳐도 UNIQUE가 거름).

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
    alt 쪽이 비었거나 깨짐(nextPageToken은 있음) · 커서가 잘못됨
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 끝으로 보지 않음 — 이번 회수 중단, 경보, 다음 주기에 처음부터
      end
    else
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

- 재시도 중인 전달도 목록에 있다. 끝까지 읽는다(DFNS-WH-09).
- 이미 원문이 있는 사건은 회수하지 않는다(DFNS-WH-12).
- 회수한 본문은 서명이 없다. 벤더 API로 받은 것이라 서명 확인 없이 넣고 회수 표시를 남긴다.
- Dfns는 실패한 전달을 24시간 안에 최대 5회 다시 보낸다(DFNS-WH-07). 회수와 재시도 도착이 겹쳐도 UNIQUE가 거른다.
- 회수 작업 행은 벤더마다 하나다(UNIQUE). 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다.
- 설정: Fireblocks 회수 간격, Dfns 회수 간격(2분), 쪽 크기.
