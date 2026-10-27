# 계정·주소 시퀀스 (F1)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml), 구조는 [architecture.md](../architecture.md), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 3절.
표 이름은 F1 표 설계 때 정한다. 그림의 "계정 표"·"발급 표"는 역할 이름이다.

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·결과 불명·아무것도 바꾸지 않음 · 빨강 오류 응답·거절·실패. 회색은 한 트랜잭션.

## 1. 고객 계정

### 1.1 고객 계정 만들기 — `POST /accounts`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST /accounts {ref}
  A->>U: 고객 계정 만들기(ref)
  U->>U: ref 확인(틀리면 400)
  U->>U: 계정 id = acc_ + UUIDv7
  U->>D: 계정 INSERT … ON CONFLICT (종류, ref) DO NOTHING
  alt 새로 들어감
    rect rgba(46, 160, 67, 0.18)
    A-->>C: 201 새 계정
    end
  else 같은 (CUSTOMER, ref)가 이미 있음
    rect rgba(56, 139, 253, 0.16)
    U->>D: 그 계정 읽기
    A-->>C: 200 기존 계정(멱등)
    end
  end
```

- ref 확인이 틀리면 400 `VALIDATION_FAILED`. 종류는 늘 CUSTOMER, 용도는 늘 고객 입금용이다.
- 벤더를 부르지 않는다. 벤더 자원은 첫 주소 발급 때 만든다.
- 동시 요청도 UNIQUE `(종류, ref)`가 하나만 남긴다.
- 계정은 만든 뒤 바뀌지 않는다. 조회 `GET /accounts/{accountId}`는 고객 계정만 — 은행 계정 id는 404.

### 1.2 고객 계정 주소 발급 접수 — `POST /accounts/{accountId}/addresses`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST {symbol, networks[]}
  A->>U: 고객 계정 발급 요청(accountId, symbol, networks)
  U->>U: 요청 값 확인(틀리면 400)
  U->>U: 중복 네트워크 합침
  U->>D: 계정 읽기 — 없거나 고객 계정이 아니면 404 ACCOUNT_NOT_FOUND
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 이 요청의 (계정, 네트워크, 자산) 발급 읽기
    alt 새로 만들 조합 중 하나라도 발급 가능 목록에 없음
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 400 ASSET_NOT_SUPPORTED(아무것도 만들지 않음 — 기존 발급의 상태도 주지 않음, 여기서 끝)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 없는 발급만 INSERT(PENDING) ON CONFLICT DO NOTHING
      U->>D: 발급 상태 읽기(새 발급은 PENDING)
      A-->>C: 202 items[{network, symbol, issuanceStatus, address, addressStatus, failureReason}]
      end
    end
  end
```

- 요청 값 확인: 요청 본문(JSON)의 `symbol`, `networks` 1~20개. 틀리면 400 `VALIDATION_FAILED`(계정 확인보다 먼저).
- 중복 네트워크는 하나로 합친다 — 처음 나온 순서, 응답 항목도 이 순서.
- 동시에 같은 발급이 와도 `ON CONFLICT DO NOTHING`이 하나만 남긴다. 여러 네트워크는 네트워크 이름 순으로 넣어 교착을 막는다. 기존 발급은 발급 가능 목록에서 빠졌어도 그대로 둔다.
- 발급 상태 읽기는 DB의 발급 행을 읽는 것이다(벤더 안 부름). 새로 넣은 발급은 늘 `PENDING`, 이미 있던 발급은 그사이 `bcm-executor`가 진행한 결과(`PENDING`·`ISSUED`·`FAILED`)다.
- 진행은 `bcm-executor`가 뒤에서 한다(3절). 다시 요청하지 않아도 끝까지 진행된다.
- 같은 요청을 다시 보내면 지금 상태를 돌려줄 뿐이다 — 끝난(`ISSUED`·`FAILED`) 발급을 다시 진행하거나 이벤트를 새로 만들지 않는다. 이벤트를 놓친 CORE는 같은 요청으로 `issuanceStatus`를 맞춘다.

## 2. 은행 계정

### 2.1 은행 계정 만들기 — `POST /admin/accounts`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST /admin/accounts {ref, purpose, operator}
  A->>U: 은행 계정 만들기(ref, purpose, operator)
  U->>U: 요청 값 확인 · 은행 용도인지(틀리면 400)
  U->>U: 계정 id = acc_ + UUIDv7
  U->>D: 계정 INSERT(operator 기록) … ON CONFLICT DO NOTHING
  alt 새로 들어감
    rect rgba(46, 160, 67, 0.18)
    A-->>C: 201 새 계정
    end
  else 들어가지 않음
    U->>D: 같은 (BANK, ref) 계정 읽기
    alt 있고 용도가 같음
      rect rgba(56, 139, 253, 0.16)
      A-->>C: 200 기존 계정(멱등 — 처음 operator 그대로)
      end
    else 있고 용도가 다름
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 409 CONFLICT(PURPOSE_MISMATCH)
      end
    else 없음 — 배포에 하나뿐인 용도(옴니버스)가 이미 다른 ref로 있음
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 409 CONFLICT(OMNIBUS_ALREADY_EXISTS)
      end
    end
  end
```

- 요청 값 확인: 요청 본문(JSON)의 `ref`·`purpose`·`operator`(틀리면 400 `VALIDATION_FAILED`). 은행 용도는 용도 목록에서 `accountTypes`에 `BANK`가 있는 코드다.
- 벤더를 부르지 않는다.
- 동시 요청도 UNIQUE `(종류, ref)`가 하나만 남긴다. 배포에 하나뿐인 용도(옴니버스)는 부분 UNIQUE로 막는다.
- 출금 Pool은 계정 수가 아니라 주소가 네트워크마다 하나다 — 주소 표의 (계정, 용도) FK + 부분 UNIQUE로 막는다(3절 진행에서 주소를 공개할 때).
- 은행 계정에 붙는 정책(두 사람 승인 등)은 BCM 밖(CORE)에서 한다. BCM은 `operator`를 기록만 한다.
- 목록 `GET /admin/accounts`, 쓸 수 있는 용도 `GET /admin/account-purposes`.

### 2.2 은행 계정 주소 발급 접수 — `POST /admin/accounts/{accountId}/addresses`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST {symbol, networks[], operator}
  A->>U: 은행 계정 발급 요청(accountId, symbol, networks, operator)
  U->>U: 요청 값 확인(틀리면 400)
  U->>U: 중복 네트워크 합침
  U->>D: 계정 읽기 — 없거나 은행 계정이 아니면 404 ACCOUNT_NOT_FOUND
  alt 콜드 계정
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 422 UNPROCESSABLE_ENTITY(PURPOSE_MISMATCH — 콜드 주소는 등록만, 9절)
    end
  else
    rect rgba(127, 127, 127, 0.15)
      note over U,D: 한 트랜잭션
      U->>D: 이 요청의 (계정, 네트워크, 자산) 발급 읽기
      alt 새로 만들 조합 중 하나라도 발급 가능 목록에 없음
        rect rgba(218, 54, 51, 0.18)
        A-->>C: 400 ASSET_NOT_SUPPORTED(아무것도 만들지 않음, 여기서 끝)
        end
      else
        rect rgba(46, 160, 67, 0.18)
        U->>D: 없는 발급만 INSERT(PENDING, operator) ON CONFLICT DO NOTHING
        U->>D: 발급 상태 읽기(새 발급은 PENDING)
        A-->>C: 202 items[{network, symbol, issuanceStatus, address, addressStatus, failureReason}]
        end
      end
    end
  end
```

- 요청 값 확인: 요청 본문(JSON)의 `symbol`, `networks` 1~20개, `operator`. 콜드 계정은 422 `UNPROCESSABLE_ENTITY`(`PURPOSE_MISMATCH`).
- 진행·이벤트는 3절, 요청 값 확인 뒤 흐름·재요청 규칙은 1.2절과 같다. 재요청의 `operator`가 달라도 처음 기록을 유지한다.
- 이벤트를 놓쳤으면 이 경로로 같은 요청을 다시 보낸다 — 공개 경로는 은행 계정에 404.

## 3. 주소 발급 진행 — bcm-executor, 백그라운드(고객·은행 공통)

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-executor(스케줄)
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  loop 주기마다
    X->>U: 발급 진행
    U->>D: 진행할 단계 하나 선점(lease 잡기)
    alt 선점할 것이 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>X: 끝
      end
    else 선점함
      U->>U: 한 단계(4절 — 벤더 호출은 여기서만) 또는 복구 조회(5절)
      alt 자산 단계가 끝나 발급이 ISSUED가 됨
        rect rgba(46, 160, 67, 0.18)
        note over U,D: 반영과 같은 트랜잭션
        U->>D: 발급 ISSUED + 주소 공개
        U->>D: common 아웃박스 INSERT — ADDRESS_ISSUED(발급마다 하나)
        end
      else 발급이 FAILED가 됨(4·5·7절)
        rect rgba(218, 54, 51, 0.18)
        note over U,D: 반영과 같은 트랜잭션
        U->>D: 발급 FAILED + 사유
        U->>D: common 아웃박스 INSERT — ADDRESS_ISSUE_FAILED(발급마다 하나)
        end
      else 아직 끝나지 않음
        U-->>X: 다음 주기에 다음 단계
      end
    end
  end
```

- **선점하는 것은 "단계" 하나다.** 발급 하나는 계정 단계(Fireblocks vault·Dfns 키) → 네트워크 단계(Dfns 지갑) → 자산 단계(Fireblocks 자산 wallet) 행으로 나뉘고, executor는 그중 지금 진행할 수 있는 행 하나를 맡는다.
- **lease = 그 단계를 맡은 표시와 만료 시각.** 단계 행에 "맡은 executor·토큰·만료 시각(기본 5분 뒤)"을 적는다. 만료 전에는 다른 executor가 그 단계를 잡지 못한다. 맡은 executor가 죽으면 만료 뒤 다른 executor가 잡는다.
- **선점은 UPDATE 한 문장이다.** 조건은 "어떤 행을 잡을 수 있나"(WHERE)일 뿐이고, 하는 일은 늘 같다 — lease를 내 것으로 적는다. 잡을 수 있는 행: `PENDING`이거나 복구 대기이고, lease가 비었거나 만료됐고, 백오프 시각이 지났고, 상위 단계가 끝난 것. 그중 가장 오래된 것 하나(`FOR UPDATE SKIP LOCKED`로 고름). 바뀐 행이 0이면 잡을 것이 없다.
- 토큰은 선점할 때마다 새로 만든다. 반영할 때 토큰이 내 것인지 다시 보므로, lease가 만료돼 다른 executor가 잡은 뒤 늦게 끝난 쪽은 아무것도 바꾸지 못한다(4·5절).
- 단계는 계정 → 네트워크 → 자산 순서다. 하위 단계는 상위가 끝나야 진행한다. 단계마다 벤더를 부를지는 provider가 정한다(core는 벤더 이름으로 나누지 않는다).
- 이벤트는 발급이 끝 상태가 되는 그 트랜잭션에서만 아웃박스에 쓴다 — 발급마다 하나. Kafka로 보내는 것은 `bcm-watcher`의 릴레이다.
- 같은 계정·네트워크의 여러 자산(Dfns는 네트워크 지갑 하나)이 같은 주소면 자산마다 이벤트가 따로 나간다.

| provider | 계정 단계 | 네트워크 단계 | 자산 단계 |
|---|---|---|---|
| Fireblocks | vault 만들기 | 호출 없음 | 자산 wallet 만들기 → 주소 |
| Dfns | 키 만들기 | 그 키로 네트워크 지갑 만들기 → 주소 | 호출 없음(네트워크 지갑 주소) |
| fake | 호출 없음 | 호출 없음 | 메모리에서 주소 |

## 4. 한 단계 — 시도 기록 먼저 커밋 → 벤더 호출 → 응답 기록 → 반영

`bcm-executor` 안에서 돈다(3절).

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  U->>D: 시도 기록 INSERT(요청 바이트·멱등 키) — 커밋
  U->>P: 실행(저장한 요청)
  P->>V: 생성 호출(트랜잭션 밖, 호출 시간 한도)
  V-->>P: 응답 / 거절 / 응답 없음
  P-->>U: 완료(자원·주소) / 거절 / 결과 불명
  U->>D: 응답 기록 INSERT(lease와 상관없이 남김)
  U->>D: 반영 — 조건부 UPDATE(lease 토큰이 내 것일 때만)
  alt 완료
    rect rgba(46, 160, 67, 0.18)
    U->>D: 벤더 자원 기록 + 단계 완료(자산 단계면 주소 확정, 공개)
    end
  else 결과 불명(응답 없음·깨진 응답·문서에 없는 4xx)
    rect rgba(210, 153, 34, 0.20)
    U->>D: 복구 대기 + 백오프(5절)
    end
  else 거절(문서에 있는 거절만)
    rect rgba(218, 54, 51, 0.18)
    U->>D: 실패(VENDOR_REJECTED) + 하위 단계 실패(7절)
    end
  else lease를 잃음(토큰 다름)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 아무것도 바꾸지 않음 — 응답 기록만 남는다
    end
  end
```

- 장애 구간: 시도 커밋 뒤 보내기 전에 죽으면 다음 선점이 그 시도를 결과 불명으로 보고 복구한다. 벤더 처리 뒤 기록 전에 죽어도 같다.
- 벤더 주소가 형식에 안 맞으면 결과 불명으로 보고 복구 조회로 간다.
- 벤더 지갑 상태 칸은 관찰로만 남기고 판단에 쓰지 않는다.

## 5. 응답 유실 복구 — 조회로

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  U->>D: 복구 대기 단계 선점(백오프 지남)
  U->>D: 조회 시도 기록 INSERT — 커밋
  U->>P: 찾기(대상 — 시도 키·이름)
  P->>V: 목록·조회
  V-->>P: 결과
  P-->>U: 찾음 / 없음 / 애매 / 모름
  U->>D: 응답 기록 INSERT
  U->>D: 반영 — 조건부 UPDATE(lease 토큰이 내 것일 때만). 아래는 모두 이 트랜잭션 안
  alt lease를 잃음(토큰 다름)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 아무것도 바꾸지 않음 — 채택·실패·새 시도 모두 하지 않는다
    end
  else 찾음(하나 — 계정 단계 자원이 여럿이면 규칙대로 하나 고르고 나머지는 경보)
    rect rgba(46, 160, 67, 0.18)
    U->>D: 채택 → 단계 완료
    end
  else 없음
    rect rgba(210, 153, 34, 0.20)
    U->>D: 목록 반영 지연(약 3초)을 넘긴 뒤 새 시도(새 멱등 키)
    end
  else 애매(주소 단계 후보 여럿)·모순
    rect rgba(218, 54, 51, 0.18)
    U->>D: 실패(OUTCOME_UNCERTAIN)
    end
  else 모름(응답 없음·빈 주소)
    rect rgba(210, 153, 34, 0.20)
    U->>D: 복구 대기 유지 + 백오프
    end
  end
```

- "없음"은 안 만들어졌다는 증거가 아니다 — 만든 직후 목록에 늦게 보일 수 있어 바로 다시 만들지 않는다.
- 생성에 멱등이 없는 벤더(Dfns, 다른 키의 Fireblocks)는 다시 만들기 전에 반드시 조회한다. Fireblocks 자산 wallet은 다시 만들면 1026으로 거절되므로 조회로 이어받는다.
- Dfns 같은 키·같은 네트워크 지갑을 다시 만들면 오류 코드 없는 400이 온다 — "이미 있음"과 구분할 수 없어 결과 불명으로 보고 다시 조회한다.
- 시도 한도에 닿으면 실패(EXPIRED).

## 6. 동시 진행 — bcm-executor 인스턴스 둘

```mermaid
sequenceDiagram
  autonumber
  participant X1 as bcm-executor 1
  participant X2 as bcm-executor 2
  participant D as DB
  participant V as 벤더

  X1->>D: 단계 선점(토큰 t1)
  X1->>V: 생성 호출
  X2->>D: 같은 단계 선점 — 조건부 UPDATE 0행(t1의 lease)
  X2-->>X2: 다른 단계로
  V-->>X1: 응답 없음
  X1->>D: 복구 대기 + 백오프(토큰 t1 대조)
  note over X1,X2: 백오프 뒤
  X2->>D: 선점(토큰 t2)
  X2->>V: 조회(5절)
  V-->>X2: 찾음
  X2->>D: 완료 + 주소 공개 + 아웃박스 ADDRESS_ISSUED(토큰 t2 대조, 한 트랜잭션)
```

- 같은 대상에 벤더 호출이 겹치지 않는다. 인스턴스가 죽으면 lease가 끝난 뒤(기본 5분) 다른 인스턴스가 이어받는다.
- 늦게 끝난 인스턴스는 토큰이 달라 아무것도 바꾸지 못한다(4·5절) — 이벤트가 두 번 생기지 않는다.

## 7. 실패와 공개 원인

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB

  U->>D: 계정 단계 실패(예: 시도 한도 → EXPIRED)
  U->>D: 열린 하위 단계 실패(상위 실패)
  U->>D: 영향받은 발급마다 FAILED + 이유 + 아웃박스 ADDRESS_ISSUE_FAILED — 한 번만(이미 끝난 발급은 그대로)
  note over U,D: 실패 뒤 같은 계정의 새 네트워크 요청이 접수됨
  U->>D: 하위 단계 선점 — 상위가 실패면 벤더 호출 없이 실패 + 아웃박스 ADDRESS_ISSUE_FAILED
```

- 사유는 넷: `VENDOR_REJECTED` · `OUTCOME_UNCERTAIN` · `EXPIRED` · `ADDRESS_CONFLICT`(그 주소가 이미 다른 계정 것 — UNIQUE `(network, address)`). 이벤트의 `failureReason`과 발급 응답의 `failureReason`으로 나간다(표시·운영용 분류).

## 8. 기동 — 카탈로그·연결 환경·환경별 자산

```mermaid
sequenceDiagram
  autonumber
  participant App as 앱(bcm-api·bcm-executor)
  participant F as 저장소 파일(카탈로그·환경별 자산)
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  App->>App: 설정으로 provider 하나 고름(BCM_PROVIDER)
  App->>F: 카탈로그 읽기·검사
  App->>D: 연결 환경 읽기(없으면 처음 기록)
  App->>App: 설정의 연결 환경 다섯 값과 대조 — 다르면 기동 거절
  App->>F: 환경별 자산 읽기(벤더 서면 회신 근거)
  App->>App: 발급 가능 = 고객 대상 카탈로그 ∩ 환경별 자산 — 실제 벤더인데 0개면 기동 거절(fake는 카탈로그 그대로)
  opt bcm-executor만(벤더 자격 증명이 있는 앱)
    App->>P: 카탈로그 자산이 벤더에 있는지
    P->>V: 자산 조회(벤더에 따라 호출 없음)
    P-->>App: 확인 / 모르는 자산 / 모름 — 확인이 아니면 기동 거절
  end
```

- 어긋나면 뜨지 않는다. 카탈로그 검사는 DB에 쓰기 전에 끝난다.
- 연결 환경 행은 고치지 않는다 — 앱 DB 계정에 UPDATE 권한이 없다.

## 9. 콜드 주소 등록 — `POST /admin/accounts/{accountId}/cold-address-requests`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST (Idempotency-Key) {operator, operation: ADD|DEACTIVATE, network, address, reason}
  A->>U: 콜드 주소 요청
  U->>U: JSON 모양 확인
  U->>U: 계정 있음(아니면 404)
  U->>U: 콜드 계정인지(아니면 422)
  U->>U: 키·요청 값 확인(틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 요청 INSERT … ON CONFLICT (키) DO NOTHING
    alt 들어가지 않음 — 같은 키가 이미 있음(동시 요청 포함)
      U->>D: 기존 요청 읽기
      alt 내용이 같음(계정·operation·network·정규형 주소·operator·reason)
        rect rgba(56, 139, 253, 0.16)
        A-->>C: 200 기존 요청
        end
      else 내용이 다름
        rect rgba(218, 54, 51, 0.18)
        A-->>C: 409 CONFLICT(REQUEST_CONTENT_MISMATCH)
        end
      end
    else 들어감 — 이 요청만 주소를 바꾼다
      rect rgba(46, 160, 67, 0.18)
      alt ADD
        U->>D: 콜드 주소 INSERT(활성)
        opt 이미 어떤 계정에 등록된 주소(같은 계정·비활성 주소 포함, UNIQUE (network, address))
          rect rgba(218, 54, 51, 0.18)
          U-->>C: 되돌림(요청 행도 남지 않음) → 409 ADDRESS_ALREADY_OWNED
          end
        end
      else DEACTIVATE
        U->>D: 조건부 UPDATE — 이 계정·network·주소이고 활성일 때만 비활성으로
        opt 0행(없음·다른 계정·이미 비활성)
          rect rgba(218, 54, 51, 0.18)
          U-->>C: 되돌림(요청 행도 남지 않음) → 422 COLD_ADDRESS_NOT_ACTIVE
          end
        end
      end
      A-->>C: 201 새 요청
      end
    end
  end
```

- 확인 순서는 계약대로 JSON 모양 → 계정(404) → 콜드 용도(422 `UNPROCESSABLE_ENTITY`·`PURPOSE_MISMATCH`) → `Idempotency-Key`·요청 본문 값(`operator`·`reason`·`operation`·`network`·`address`, 400 `VALIDATION_FAILED`). 주소는 정규형(EVM 소문자)으로 저장한다.
- 벤더를 부르지 않는다. 콜드는 다른 워크스페이스라 BCM에서는 등록된 외부 주소다.

## 10. 조회 — 벤더 안 부름

### 10.1 발급 가능 자산 — `GET /assets`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase

  C->>A: GET /assets?limit=&order=&cursor=
  A->>U: 발급 가능 목록(페이지)
  U->>U: 쿼리 값 확인(틀리면 400)
  U->>U: 기동 때 만든 목록에서 (network, symbol) 순·방향대로, 커서 다음부터 limit개
  A-->>C: 200 data[{network, symbol, decimals, kind, contract}] + pagination{nextCursor, hasMore} + meta{requestId}
```

- 목록 = 고객 대상 카탈로그 ∩ 환경별 자산(8절 기동). DB도 벤더도 부르지 않는다.
- 쿼리: `limit` 1~500(기본 200), `order` `asc`·`desc`(기본 `asc`), `cursor`는 앞 응답의 `nextCursor`. 형식·범위 오류, 깨진 커서, 다른 방향의 커서는 400 `VALIDATION_FAILED`.
- 주소 발급 접수의 400 판단(새 조합이 목록에 있는가)과 같은 목록이다. CORE는 어떤 (네트워크, 자산)으로 발급을 요청할 수 있는지, 금액 자릿수(`decimals`)를 여기서 본다.

### 10.2 그 밖의 조회

| API | 읽는 것 |
|---|---|
| `GET /accounts/{id}` · `GET /admin/accounts` | 계정 표(공개 경로는 고객 계정만) |
| `GET /accounts/{id}/addresses` · `GET /admin/accounts/{id}/addresses` | 발급이 끝난 주소만(발급을 진행하지 않음) |
| `GET /admin/account-purposes` | 은행 계정 용도 |
| `GET /admin/accounts/{id}/cold-addresses` · `GET /admin/cold-address-requests/{id}` | 콜드 주소·요청 |
