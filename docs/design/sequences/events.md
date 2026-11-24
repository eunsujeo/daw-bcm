# 이벤트 시퀀스 — 발행·처리 확인 (F3)

계약은 [docs/api/asyncapi.yaml](../../api/asyncapi.yaml)(BCTX 이벤트)과 [openapi.yaml](../../api/openapi.yaml)의 `POST /events/{eventId}/ack`.
아웃박스 표는 `common`이 가진다. 표 이름은 F3 표 설계 때 정한다.

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·벤더에 생겼는지 모름·아무것도 바꾸지 않음 · 빨강 오류 응답.

## 1. 아웃박스에 쓰기

- 상태가 바뀌는 트랜잭션에서 아웃박스에 이벤트 행을 넣는다(송금 `bcm-executor`·입금 `bcm-relay`).
- 행: 이벤트 id(`evt_`), BCTX id, 순번(`bctxSeq`), 본문(JSONB), 만든 시각, 보낸 시각, 처리 확인 시각, 처리 확인 요청 번호, 마지막 발행 시각.
- UNIQUE(이벤트 id), UNIQUE(BCTX id, 순번).
- 본문은 넣을 때 정하고 바꾸지 않는다. 다시 보낼 때도 같은 본문이다.

## 2. 발행 — bcm-relay

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
  participant U as common.usecase
  participant K as Kafka
  participant D as DB

  X->>U: 발행
  U->>D: 발행 작업 행 선점(lease 토큰, 조건부 UPDATE)
  U->>D: 보낼 행 고르기 — BCTX마다 안 보낸 가장 앞 순번 하나, 그 앞 순번은 보낸 것만(아웃박스 id 순서, limit)
  U->>K: 보내기(키 bctxId, 값 본문)
  alt Kafka 확인
    rect rgba(46, 160, 67, 0.18)
    U->>D: 보낸 시각·마지막 발행 시각 저장(내 토큰일 때만)
    end
  else 실패 · 시간 초과
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 그 행은 다음 주기에 다시
    end
  end
  U->>D: 선점 해제(내 토큰일 때만)
```

- 한 번에 BCTX마다 하나만 보낸다. 앞 순번이 Kafka 확인을 받은 뒤에만 다음 순번을 고른다.
- 보낸 시각을 저장하기 전에 멈추면 다음 주기에 같은 행을 다시 보낸다. 받는 쪽은 `eventId`로 거른다.
- 발행 작업 행은 하나다. 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다.
- 토픽 설정(파티션 1 등)은 asyncapi.yaml을 따른다. 프로듀서는 `acks=all`, 멱등 켬.
- 설정: 발행 간격, 한 번에 고르는 수.

## 3. 처리 확인 받기 — `POST /events/{eventId}/ack`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as common.usecase
  participant D as DB

  C->>A: POST /events/{eventId}/ack {}
  alt Content-Type이 없거나 application/json이 아님(공통 규칙 — charset 같은 파라미터는 받음)
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 415 — 아무것도 바꾸지 않음
    end
  else 본문이 빈 JSON 객체가 아님
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 400 VALIDATION_FAILED — 아무것도 바꾸지 않음
    end
  else
    A->>U: 처리 확인(eventId, 요청 번호)
    U->>D: 처리 확인 시각 = 지금, 요청 번호 = 이 요청(처리 확인 시각이 없는 행만, 조건부 UPDATE)
    U->>D: 그 행 읽기
    alt 행 없음(형식이 틀린 id 포함)
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 404 EVENT_NOT_FOUND — 아무것도 바꾸지 않음
      end
    else 이번에 확인함
      rect rgba(46, 160, 67, 0.18)
      A-->>C: 200 eventId·bctxId·bctxSeq·ackedAt·ackRequestId
      end
    else 이미 확인됨
      rect rgba(56, 139, 253, 0.18)
      A-->>C: 200 처음 확인의 ackedAt·ackRequestId
      end
    end
  end
```

- 이벤트 하나씩. 본문은 빈 JSON 객체 `{}`다. Content-Type은 공통 규칙대로 `application/json`(파라미터 허용)이 아니거나 없으면 415, 그다음 본문이 없거나 객체가 아니거나 칸이 있으면 400이다. 둘 다 저장 전에 거른다.
- 요청 번호는 그 요청의 `X-Request-Id`(없으면 BCM이 만든 값)다.
- 이미 확인된 행은 그대로 둔다(처음 확인 시각·요청 번호 유지). 다시 보내도 200이고 `data`는 처음 확인의 값, `meta.requestId`와 응답 헤더는 이번 요청의 값이다. 동시에 온 첫 확인 둘도 조건부 UPDATE라 하나만 남는다.
- 아웃박스에 없는 id(형식이 틀린 것 포함)는 404 `EVENT_NOT_FOUND`다.
- 아직 보내지 않은 행의 확인도 받는다.
- 순서를 강제하지 않는다(같은 BCTX의 앞 순번 확인이 없어도 받는다).
- 벤더를 부르지 않는다.

## 4. 확인 없는 이벤트 — bcm-relay

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
  participant U as common.usecase
  participant K as Kafka
  participant D as DB

  X->>U: 확인 없는 이벤트 점검
  U->>D: 보낸 행 중 처리 확인 시각이 없고 마지막 발행 시각이 확인 기한보다 오래된 것 — BCTX마다 가장 앞 순번 하나(limit)
  U-->>U: 경보(건수, 가장 오래된 eventId)
  U->>K: 같은 본문으로 다시 보내기(키 bctxId)
  alt Kafka 확인
    rect rgba(46, 160, 67, 0.18)
    U->>D: 마지막 발행 시각 저장(내 토큰일 때만)
    end
  else 실패
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 다음 주기에 다시
    end
  end
```

- 확인 기한이 지난 이벤트는 같은 `eventId`·같은 본문으로 다시 보낸다. 확인이 올 때까지 기한마다 되풀이한다.
- 다시 보낼 때도 BCTX마다 확인 없는 가장 앞 순번 하나만 고른다. 그 순번이 확인되면 다음 순번이 고를 대상이 된다.
- 다시 보낸 복사본은 같은 BCTX의 다음 순번보다 늦게 갈 수 있다.
- 이 점검은 2절의 발행 작업 행 lease 아래에서 한다.
- 설정: 확인 기한(DAW-CORE와 협의), 점검 간격, 한 번에 고르는 수.
