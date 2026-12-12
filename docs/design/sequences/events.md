# 이벤트 시퀀스 — 발행·처리 확인

계약은 [docs/api/asyncapi.yaml](../../api/asyncapi.yaml)(BCTX 이벤트)과 [openapi.yaml](../../api/openapi.yaml)의 `POST /events/{eventId}/ack`.
아웃박스·발행 작업 표는 `common`이 가진다(5절).

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·벤더에 생겼는지 모름·아무것도 바꾸지 않음 · 빨강 오류 응답.

## 1. 아웃박스에 쓰기

- 상태가 바뀌는 트랜잭션에서 아웃박스에 이벤트 행을 넣는다(송금 `bcm-executor`·입금 `bcm-relay`).
- 행: 이벤트 id(`evt_`), BCTX id, 순번(발행 순서 — BCM 안에서만 쓰고 이벤트에는 싣지 않음), 본문(JSONB), 만든 시각, 보낸 시각, 처리 확인 시각, 처리 확인 요청 번호.
- UNIQUE(이벤트 id), UNIQUE(BCTX id, 순번).
- 본문은 넣을 때 정하고 바꾸지 않는다. 발행 결과를 몰라 다시 보낼 때도 같은 본문이다.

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
  U->>K: 보내기(키 bcTxId, 값 본문)
  alt Kafka 확인
    rect rgba(46, 160, 67, 0.18)
    U->>D: 보낸 시각 저장(내 토큰일 때만)
    end
  else 실패 · 시간 초과
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 그 행은 다음 주기에 다시
    end
  end
  U->>D: 선점 해제(내 토큰일 때만)
```

- 한 번에 BCTX마다 하나만 보낸다. 앞 순번이 Kafka 확인을 받은 뒤에만 다음 순번을 고른다.
- 보내기에 실패하면(시간 초과 포함) 이번 주기는 거기서 끝나고, 다음 주기에 그 행부터 다시 보낸다.
- lease 만료 전에 보내기를 끝낼 수 없으면(지난 시간 + 보내기 시간 한도 ≥ lease) 새로 보내지 않는다.
- 보낸 시각을 저장하기 전에 멈추면 다음 주기에 같은 행을 다시 보낸다. 받는 쪽은 `eventId`로 거른다.
- 발행 작업 행은 하나다. 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다.
- 토픽 이름은 `<env>.bcm.bctx-events.v1`이다. `<env>`는 배포 설정 값이고(값 목록은 정하지 않음), 하나의 Kafka를 여러 환경이 함께 쓸 수 있다.
- 토픽은 운영이 미리 만든다. 설정(BCM이 요구하는 최소 조건, 사용자 2026-11-25): 파티션 1, replication factor 3, `min.insync.replicas=2`, `unclean.leader.election.enable=false`, 보존 기간 7일 이상. 프로듀서는 `acks=all`, 멱등 켬.
  - 확인할 것(은행 인프라): 브로커가 3대 이상인지, 위 토픽 설정을 지원하는지, 보존 7일 이상을 둘 수 있는지.
- 설정: 발행 간격, 한 번에 고르는 수, 발행 작업 lease 만료, 보내기 시간 한도(lease보다 짧음 — 기동 때 검사), 토픽의 `<env>`(기본값 없음).
- 보내기 시간 한도는 프로듀서가 기다리는 시간 전체다 — 프로듀서의 메타데이터 기다림과 전달 시간 한도의 합이 그 안이어야 한다(기동 때 검사). 실패로 끝난 레코드가 버퍼에 남아 다른 relay가 다시 보낸 뒤에 뒤늦게 나가지 않게.

## 3. 처리 확인 받기 — `POST /events/{eventId}/ack`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as common.usecase
  participant D as DB

  C->>A: POST /events/{eventId}/ack (본문 없음 또는 {})
  alt 본문이 있는데 Content-Type이 없거나 application/json이 아님(공통 규칙 — charset 같은 파라미터는 받음)
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 415 — 아무것도 바꾸지 않음
    end
  else 본문이 있는데 빈 JSON 객체가 아님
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
      A-->>C: 200 eventId·ackedAt
      end
    else 이미 확인됨
      rect rgba(56, 139, 253, 0.18)
      A-->>C: 200 처음 확인의 ackedAt
      end
    end
  end
```

- 이벤트 하나씩. 본문은 없거나 빈 JSON 객체 `{}`다. 본문이 없으면 Content-Type을 보지 않는다. 본문이 있으면 Content-Type이 공통 규칙대로 `application/json`(파라미터 허용)이 아니거나 없을 때 415, 그다음 객체가 아니거나 칸이 있으면 400이다. 둘 다 저장 전에 거른다.
- 요청 번호는 그 요청의 `X-Request-Id`(없으면 BCM이 만든 값)다.
- 이미 확인된 행은 그대로 둔다(처음 확인 시각·요청 번호 유지). 다시 보내도 200이고 `ackedAt`은 처음 확인한 시각이다. 처음 확인한 요청의 번호는 응답에 싣지 않고, `meta.requestId`와 응답 헤더는 이번 요청의 값이다. 동시에 온 첫 확인 둘도 조건부 UPDATE라 하나만 남는다.
- 아웃박스에 없는 id(형식이 틀린 것 포함)는 404 `EVENT_NOT_FOUND`다.
- 아직 보내지 않은 행의 확인도 받는다.
- 순서와 상관없이 받는다.
- 벤더를 부르지 않는다.

## 4. 확인 없는 이벤트 — bcm-relay

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-relay(간격마다)
  participant U as common.usecase
  participant D as DB

  X->>U: 확인 없는 이벤트 점검
  U->>D: 보낸 행 중 처리 확인 시각이 없고 보낸 시각이 확인 기한보다 오래된 것 — 건수, 가장 오래된 eventId
  alt 있음
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 경보(건수, 가장 오래된 eventId)
    end
  end
```

- 확인 기한이 지난 이벤트는 경보만 한다. 다시 보내지 않는다.
- 점검은 읽기만 한다(행을 바꾸지 않음).
- 설정: 확인 기한(DAW-CORE와 협의), 점검 간격.

## 5. 표 설계 (확정 — 사용자 2026-12-12)

범위: common의 표 둘 — 아웃박스와 발행 작업 행.

- 이름·길이·권한·시간대 규칙은 account.md 5절 머리와 같다 — 전신식 약어, 감사 칼럼 없음, 함수·트리거 없음, DB 세션 시간대 UTC.
- 이 절의 표는 행을 지우지 않는다(보관·지우기는 나중 목록). FK는 없다 — BCTX id는 송금·입금 표 둘 중 하나를 가리키고, common은 그 기능에 의존하지 않는다.
- 칼럼 표의 "없으면" 칸 = 그 칼럼이 없으면 지금 무엇이 잘못되나.
- 예 값은 transfer.md 10절 예(출금 확정·내부 이동 전파됨)와 이어진다. 이벤트 id는 모양만 맞춘 가짜 값이다.

시퀀스: 이름 붙은 시퀀스 없음 — identity도 없음.

기능별 표 — 그 기능이 읽거나 쓰는 표

| 기능 | 표 |
|---|---|
| 이벤트 발행 | `bcm_evnt_pbls_m`<br>`bcm_evnt_otbx_l` |
| 처리 확인 받기 | `bcm_evnt_otbx_l` |
| 확인 없는 이벤트 점검 | `bcm_evnt_otbx_l` |

흐름 — 기능마다 무엇·왜와 덩어리. 동작 줄의 꼴은 account.md 5절 '흐름'과 같다. 아웃박스에 쓰기는 상태를 바꾸는 기능(transfer.md 10절 제출·상태 확인, 입금)의 트랜잭션 안에서 한다.

이벤트 발행 — `bcm-relay`, 발행 간격마다
- 무엇: 아웃박스에서 BCTX마다 안 보낸 가장 앞 이벤트를 골라 Kafka에 보내고 보낸 시각을 남기는 일
- 왜: 상태가 바뀐 트랜잭션이 커밋된 이벤트만, BCTX마다 순번대로 나가게

① 선점 — 2절
- **발행 작업 선점:** 발행 작업 행에 내 토큰을 쓴다
  - 저장 `bcm_evnt_pbls_m` — lease_tkn = 새 값, lease_expr_dttm = now() + 만료 WHERE lease_tkn IS NULL OR lease_expr_dttm < now() → 1행(선점) / 0행(끝)
  - 커밋

② 보내기 — 2절
- **보낼 행 고르기:** BCTX마다 안 보낸 가장 앞 순번 하나를 고른다
  - 조회 `bcm_evnt_otbx_l` — pbls_dttm IS NULL인 행 중 BCTX마다 가장 작은 evnt_seq(부분 인덱스), evnt_id 순, 한 번에 고르는 수만큼 → 보낼 행
- **보내기·보낸 시각:** 행마다 Kafka에 보내고 확인을 받으면 보낸 시각을 쓴다
  - 메모 — Kafka에 보냄(키 bcTxId, 값 본문 그대로) → 확인 / 실패·시간 초과(그 행은 다음 주기에 다시)
  - 저장 `bcm_evnt_otbx_l` — pbls_dttm = now() WHERE evnt_id AND pbls_dttm IS NULL AND 발행 작업 행이 내 토큰 → 0행이면 아무것도 안 함
  - 커밋

③ 해제 — 2절
- **선점 해제:** 내 토큰일 때만 비운다
  - 저장 `bcm_evnt_pbls_m` — lease_tkn·lease_expr_dttm = NULL WHERE lease_tkn = 내 토큰
  - 커밋

처리 확인 받기 — `bcm-api`, DAW-CORE가 `POST /events/{eventId}/ack`를 보낼 때
- 무엇: 이벤트 하나에 처음 처리 확인 시각과 요청 번호를 남기는 일
- 왜: CORE가 처리한 이벤트와 아직 처리하지 않은 이벤트를 BCM이 가려 확인 기한 경보를 내게

① 확인 — 3절
- **처리 확인 쓰기:** 처리 확인 시각이 없는 행만 바꾸고 그 행을 읽는다
  - 저장 `bcm_evnt_otbx_l` — ack_dttm = now(), ack_rqst_id = 요청 번호 WHERE evnt_id AND ack_dttm IS NULL → 1행(이번에 확인) / 0행
  - 조회 `bcm_evnt_otbx_l` — evnt_id(PK) → ack_dttm(행이 없으면 404 EVENT_NOT_FOUND, 0행이었으면 처음 확인 시각)
  - 커밋

확인 없는 이벤트 점검 — `bcm-relay`, 점검 간격마다
- 무엇: 보낸 지 확인 기한이 지나도록 처리 확인이 없는 이벤트를 세어 경보하는 일
- 왜: CORE가 이벤트를 놓친 것을 알아채게(다시 보내지 않음)

① 점검 — 4절
- **세기:** 읽기만 한다
  - 조회 `bcm_evnt_otbx_l` — pbls_dttm < now() − 확인 기한 AND ack_dttm IS NULL(부분 인덱스) → 건수, 가장 오래된 evnt_id
  - 메모 — 있으면 경보(건수, 가장 오래된 evnt_id)

### 5.1 아웃박스 — `bcm_evnt_otbx_l`

목적: Kafka로 보낼 BCTX 이벤트. 한 행 = 이벤트 하나.
이 표가 없으면: 상태 바꾸기와 이벤트 보내기가 한 트랜잭션이 아니어서, 상태는 바뀌었는데 이벤트가 빠지거나 커밋되지 않은 상태의 이벤트가 나간다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `evnt_id` | `VARCHAR(64)` | NOT NULL | 이벤트 id(`evt_` + 26자, `eventId`) — PK | 받는 쪽이 같은 이벤트를 거르지 못하고, 처리 확인이 어느 이벤트인지 모른다 |
| `bctx_id` | `VARCHAR(64)` | NOT NULL | BCTX id(송금 `trf_`·입금 `dep_`, 이벤트의 `bcTxId`·Kafka 키) | BCTX마다 순서대로 보내지 못한다 |
| `evnt_seq` | `INTEGER` | NOT NULL | 그 BCTX 안 순번(1부터, 발행 순서 — 이벤트에는 싣지 않음) | 앞 단계 이벤트보다 뒤 단계 이벤트가 먼저 나갈 수 있다 |
| `evnt_body` | `JSONB` | NOT NULL | 이벤트 본문(넣을 때 정하고 바꾸지 않음) | 다시 보낼 때 같은 본문을 보내지 못한다 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 넣은 시각(UTC, 상태를 바꾼 트랜잭션의 now()) | 발행이 얼마나 밀렸는지 모른다 |
| `pbls_dttm` | `TIMESTAMPTZ` | NULL | 보낸 시각(UTC, Kafka 확인 뒤) — NULL이면 안 보냄 | 보낸 것과 안 보낸 것을 가리지 못해 같은 이벤트를 끝없이 보내거나 빠뜨린다 |
| `ack_dttm` | `TIMESTAMPTZ` | NULL | 처리 확인 시각(UTC, 처음 확인 — `ackedAt`) | 처리 확인 응답과 확인 기한 경보를 못 한다 |
| `ack_rqst_id` | `VARCHAR(64)` | NULL | 처음 처리 확인 요청의 요청 번호(`X-Request-Id`, 없으면 BCM이 만든 값) | 처리 확인이 어느 요청으로 왔는지 CORE 기록과 맞춰 보지 못한다 |

- PK `evnt_id`.
- UNIQUE `(bctx_id, evnt_seq)` — BCTX 안 순번은 하나. 순번은 상태를 바꾸는 트랜잭션 안에서 그 BCTX의 마지막 순번 + 1(그 BCTX 행이 잠겨 있어 겹치지 않음, 겹치면 오류로 되돌림).
- CHECK `evnt_seq >= 1`.
- CHECK `(ack_dttm IS NULL) = (ack_rqst_id IS NULL)` — 확인 시각과 요청 번호는 함께.
- 부분 인덱스 `(bctx_id, evnt_seq) WHERE pbls_dttm IS NULL` — 보낼 행 고르기.
- 부분 인덱스 `(pbls_dttm) WHERE pbls_dttm IS NOT NULL AND ack_dttm IS NULL` — 확인 없는 이벤트 점검.
- `pbls_dttm`·`ack_dttm`은 한 번만 쓴다(`WHERE … IS NULL`).
- 권한: `bcm-executor`에 SELECT·INSERT(송금), `bcm-relay`에 SELECT·INSERT(입금)와 `pbls_dttm` UPDATE, `bcm-api`에 SELECT와 `ack_dttm`·`ack_rqst_id` UPDATE. DELETE 없음.
- 쓰기 `bcm-executor`·`bcm-relay`·`bcm-api`. 읽기 같음.

예(transfer.md 10절의 출금 확정 — Dfns라 확정을 처음 볼 때 세 단계를 함께, 내부 이동 전파됨)

| evnt_id | bctx_id | evnt_seq | evnt_body | frst_reg_dttm | pbls_dttm | ack_dttm | ack_rqst_id |
|---|---|---|---|---|---|---|---|
| `evt_01k7m2a0b1fh6sn2sz5regrjtt` | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 1 | `{"eventId":"evt_01k7m2a0b1fh6sn2sz5regrjtt","kind":"WITHDRAWAL","status":"BROADCAST",…}` | 2026-12-15 01:03:10Z | 2026-12-15 01:03:11Z | 2026-12-15 01:03:12Z | `req-20261215-0101` |
| `evt_01k7m2a0b2fh6sn2sz5regrjtt` | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 2 | `{"eventId":"evt_01k7m2a0b2fh6sn2sz5regrjtt","kind":"WITHDRAWAL","status":"CONFIRMED",…}` | 2026-12-15 01:03:10Z | 2026-12-15 01:03:12Z | 2026-12-15 01:03:13Z | `req-20261215-0102` |
| `evt_01k7m2a0b3fh6sn2sz5regrjtt` | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 3 | `{"eventId":"evt_01k7m2a0b3fh6sn2sz5regrjtt","kind":"WITHDRAWAL","status":"FINALIZED",…}` | 2026-12-15 01:03:10Z | 2026-12-15 01:03:13Z | NULL | NULL |
| `evt_01k7m4c0d1fh6sn2sz5regrjtt` | `trf_01k7m3c4d5fh6sn2sz5regrjtt` | 1 | `{"eventId":"evt_01k7m4c0d1fh6sn2sz5regrjtt","kind":"INTERNAL_TRANSFER","status":"BROADCAST",…}` | 2026-12-15 02:00:30Z | 2026-12-15 02:00:31Z | NULL | NULL |

- 출금의 세 행은 한 트랜잭션에 넣었지만 한 주기에 BCTX마다 하나씩 나가 보낸 시각이 다르다.

### 5.2 발행 작업 — `bcm_evnt_pbls_m`

목적: 발행 작업의 lease. 행은 하나뿐.
이 표가 없으면: 여러 `bcm-relay`가 같은 행을 동시에 골라 같은 이벤트를 여러 번 보낸다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `pbls_no` | `SMALLINT` | NOT NULL | 행 번호 — PK, 늘 1 | 행이 둘 생길 수 있다 |
| `lease_tkn` | `VARCHAR(64)` | NULL | 발행 중인 실행자의 토큰 | 누가 발행 중인지 모른다 |
| `lease_expr_dttm` | `TIMESTAMPTZ` | NULL | lease 만료 시각(UTC) | 멈춘 실행자의 lease를 넘겨받지 못한다 |

- PK `pbls_no`, CHECK `pbls_no = 1` — 행은 하나.
- CHECK `(lease_tkn IS NULL) = (lease_expr_dttm IS NULL)` — 토큰과 만료는 함께.
- 행은 DDL이 넣는다(`(1, NULL, NULL)`).
- 선점·만료·토큰 규칙은 account.md 3.1절의 채우기 작업과 같다.
- 권한: `bcm-relay`에 SELECT와 `lease_tkn`·`lease_expr_dttm` UPDATE.
- 쓰기·읽기 `bcm-relay`.

예(발행 중일 때)

| pbls_no | lease_tkn | lease_expr_dttm |
|---|---|---|
| 1 | `5b1e9c20-0000-4000-8000-000000000003` | 2026-12-15 01:04:13Z |

### 5.3 결정

| n | 결정 | 확정 |
|---|---|---|
| 1 | 아웃박스 표 이름은 `bcm_evnt_otbx_l`, 발행 작업 표는 `bcm_evnt_pbls_m`이다 | 확정(사용자 2026-12-12) |
| 2 | 아웃박스에 FK가 없다(BCTX id는 송금·입금 어느 쪽이든) | 확정(사용자 2026-12-12) |
| 3 | 보낼 행의 순서는 `evnt_id` 순(같은 BCTX 안은 순번)이다. 아웃박스 번호 칼럼(identity)은 두지 않는다 | 확정(사용자 2026-12-12) |
| 4 | 발행 실패 횟수·마지막 오류 칸은 두지 않는다. 실패한 행은 다음 주기에 다시 보내고, 밀림은 `frst_reg_dttm`으로 본다 | 확정(사용자 2026-12-12) |
| 5 | 발행 작업 행은 DDL이 넣는다 | 확정(사용자 2026-12-12) |

### 5.4 줄이기 앞뒤 비교

| | 전신 | 확정 |
|---|---|---|
| 표 | 아웃박스 + 공용 lease 표 | 아웃박스 + 발행 작업 행 |
| 아웃박스 칼럼 | 17 + 감사 | 8 |
| 뺀 것 | | 입금 id·입금 순번·BCTX 종류·단계·분류·메시지 키·소수 자릿수·발행 상태 코드·토픽·발행자·토큰·실패 횟수·마지막 오류·다음 시도 시각 |
| 더한 것 | | 처리 확인 시각·요청 번호(사용자 2026-11-25 처리 확인) |

### 5.5 나중 목록

- 아웃박스 보관·지우기(처리 확인된 오래된 행) — 운영 전에 DBA와.
- BCTX 사이 발행을 나눠 빠르게(파티션 늘리기) — 토픽 파티션이 1인 동안은 필요 없다.
