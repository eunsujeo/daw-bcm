# 송금 시퀀스 (F3)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)(출금·내부 이동·송금 조회·송금 운영)과 [asyncapi.yaml](../../api/asyncapi.yaml)(`TRANSFER`·`INTERNAL`), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 5절, 벤더별 응답 해석은 [vendor-error-handling.md](../../carry/vendor-error-handling.md).
콜드는 이번 작업 범위 밖이다.

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·결과 모름·아무것도 바꾸지 않음 · 빨강 오류 응답·실패·보류. 회색은 한 트랜잭션.

## 1. 출금 접수 — `POST /transactions/withdrawals`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as transfer.usecase
  participant D as DB

  C->>A: POST {externalTxId, network, symbol, amount, to, tid}
  A->>U: 출금 접수
  U->>U: 요청 값 확인(틀리면 400)
  U->>D: 같은 externalTxId 송금 읽기
  alt 같은 키·같은 내용
    rect rgba(56, 139, 253, 0.16)
    A-->>C: 202 기존 txId
    end
  else 같은 키·다른 내용(다른 흐름 포함)
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 409 IDEMPOTENCY_KEY_REUSED
    end
  else 새 키
    U->>U: 자산·금액 자릿수 확인(틀리면 400)
    U->>D: 그 네트워크의 출금 Pool 주소 읽기(account)
    U->>D: 받는 주소가 BCM 주소인지(account)
    alt 출금 Pool 없음 · 받는 주소가 BCM 주소
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 400 SOURCE_NOT_ALLOWED · DESTINATION_NOT_ALLOWED
      end
    else
      U->>D: 송금 저장(REQUESTED) — 정지 중이 아닐 때만
      alt 정지 중
        rect rgba(218, 54, 51, 0.18)
        A-->>C: 503 TRANSFERS_HALTED(아무것도 남기지 않음)
        end
      else
        rect rgba(46, 160, 67, 0.18)
        A-->>C: 202 txId
        end
      end
    end
  end
```

- 요청 값: `externalTxId`(영문·숫자와 `-_.:` 1~128자), `network`, `symbol`, `amount`(소수 문자열), `to`, `tid`. `from`은 받지 않는다(400).
- 키 비교가 규칙 확인보다 먼저다. 내용은 네트워크·자산·받는 주소(대소문자 무관)·금액(값으로)·`tid`.
- `externalTxId`는 모든 송금 요청(출금·내부 이동)이 한 이름 공간이다(UNIQUE).
- 확인 순서: 형식 → 자산 → 자릿수 → 출발 → 받는 곳.
- 출금 Pool은 네트워크마다 하나. 잔고는 미리 보지 않는다(모자라면 벤더 판정대로 실패).
- 송금 저장과 정지 확인은 한 문장이다(정지 행을 못 읽으면 저장하지 않음).
- 벤더를 부르지 않는다.

## 2. 내부 이동 접수 — `POST /transactions/internal-transfers`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as transfer.usecase
  participant D as DB

  C->>A: POST {tid, items[1~100]}
  A->>U: 내부 이동 접수
  U->>U: 요청 값 확인(틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션 — 전부 또는 전무
    U->>D: 같은 tid 묶음 읽기
    alt 같은 tid·같은 구성
      rect rgba(56, 139, 253, 0.16)
      A-->>C: 202 기존 txId들(요청 순서)
      end
    else 같은 tid·다른 구성 · 항목 키가 이미 있음
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 409 IDEMPOTENCY_KEY_REUSED
      end
    else 새 tid
      U->>U: 항목마다 자산·자릿수·출발·받는 계정·쌍 확인
      alt 틀린 항목이 있음
        rect rgba(218, 54, 51, 0.18)
        A-->>C: 400(처음 틀린 항목의 코드, 그 코드로 틀린 모든 항목)
        end
      else
        U->>D: 묶음 저장(tid) + 항목마다 송금 저장(REQUESTED) — 정지 중이 아닐 때만
        alt 정지 중
          rect rgba(218, 54, 51, 0.18)
          A-->>C: 503 TRANSFERS_HALTED
          end
        else
          rect rgba(46, 160, 67, 0.18)
          A-->>C: 202 items[{externalTxId, txId}]
          end
        end
      end
    end
  end
```

- 항목: `externalTxId`, `network`, `symbol`, `amount`, `from`·`to`(계정 id). 한 요청 안에 같은 `externalTxId`가 둘이면 400.
- 쌍은 고객용 옴니버스(`CUSTOMER_OMNIBUS`) ↔ 은행 운영 자금(`BANK_TREASURY`)만. 그 밖(고객 받는 주소·출금 Pool이 낀 쌍, 운영 자금끼리, 같은 계정)은 400 `DESTINATION_NOT_ALLOWED`(reason `PAIR_NOT_ALLOWED`).
- 출발 계정이 없거나 그 네트워크에 주소가 없으면 400 `SOURCE_NOT_ALLOWED`(reason `SOURCE_NOT_FOUND`), 받는 계정이 그러면 400 `DESTINATION_NOT_ALLOWED`(reason `DESTINATION_NOT_FOUND`).
- `tid`는 이 경로에서만 묶음 키다(UNIQUE). 동시에 같은 `tid`가 오면 진 쪽은 아무것도 저장하지 않는다.
- 접수 뒤에는 항목마다 따로 진행한다(송금 한 건·체인 거래 한 건·`INTERNAL` 이벤트).

## 3. 송금 진행 — bcm-executor

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-executor(스케줄)
  participant U as transfer.usecase
  participant D as DB

  loop 주기마다
    X->>U: 송금 진행
    U->>D: 송금 하나 선점(그 행에 내 토큰 저장)
    alt 맡을 송금이 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>X: 끝
      end
    else 사람이 닫았고 열린 시도가 남음
      U->>U: 관찰만 — 조회·복구 조회 결과를 기록·경보에만 씀
    else 결과를 모르는 시도가 있음(호출 시작 뒤 결과 없음)
      U->>U: 복구 조회(6절)
    else 호출 시작이 없는 REQUESTED이고 정지 중이 아님
      U->>U: 제출(4절)
    else 제출됨·체인에 나감
      U->>U: 상태 확인(5절)
    end
    U->>D: 맡음 풀기, 다음 실행 시각 정하기
  end
```

- 선점은 조건부 UPDATE 한 문장: `next_run_at`이 지난 것 중 가장 이른 하나를 `FOR UPDATE SKIP LOCKED`로 골라 `lease_token` = 새 값, `next_run_at` = 지금 + 5분. 대상: 열린 송금(보류 아님), 사람이 닫았지만 열린 시도가 남은 송금. 정지 중이면 호출 시작이 없는 `REQUESTED`는 빼고, 결과를 모르는 송금은 넣는다.
- 한 번 선점에 벤더 호출은 하나만 한다.
- 맡음 풀기와 다음 실행 시각 정하기는 내 토큰일 때만 한다. 다음 실행: 제출 직후·진행 중이면 확인 간격 뒤, 결과 모름이면 백오프 뒤, 종결·보류(열린 시도 없음)면 없음.
- 호출 시작이 이미 기록된 송금은 정지와 상관없이 이어 간다(복구·확인).

### 3.1 상태와 이벤트

| 내부 상태 | 조회 `status` | 이벤트(`TRANSFER`·`INTERNAL`) | 원장 |
|---|---|---|---|
| `REQUESTED`(접수) | `REQUESTED` | 없음 | 없음 |
| `SUBMITTED`(벤더 접수) | `REQUESTED` | 없음 | 없음 |
| `BROADCAST`(해시 봄) | `BROADCAST` | `BROADCAST` | 없음 |
| `INCLUDED`(블록 포함) | `CONFIRMED` | `CONFIRMED` | 없음 |
| `FINALIZED`(확정) | `FINALIZED` | `FINALIZED` | 보낸 주소 −(내부 이동은 받은 주소 + 함께) |
| `FAILED`(근거 있는 실패) | `DROPPED` | `DROPPED`(+`failureReason`) | 없음 |
| 보류 | 그대로 + `holdReason`·`heldAt` | 없음 | 없음 |

- 이벤트는 상태가 바뀌는 트랜잭션에서 아웃박스에 쓴다. 건너뛴 단계는 같은 관찰로 이어서 낸다(예: 처음 본 것이 확정이면 `BROADCAST`·`CONFIRMED`·`FINALIZED`를 순번대로).
- 종결(`FINALIZED`·`FAILED`)은 바뀌지 않는다. 상태 변경은 조건부 UPDATE, 전이 기록은 쌓기만.

## 4. 제출 — 벤더 호출 하나

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant P as provider-transfer
  participant V as 벤더

  U->>D: 시도 기록 저장(시도 키 trf_id-a1, 요청 바이트) + 호출 시작 — 커밋
  alt 호출 시작을 못 씀(정지 중·토큰 다름·이미 시작·종결)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 보내지 않고 끝
    end
  end
  U->>P: 제출(저장한 요청)
  P->>V: 송금 생성(트랜잭션 밖, 호출 시간 한도)
  V-->>P: 응답 / 거절 / 응답 없음
  P-->>U: 만들어짐 / 실패(근거 있음) / 거절(근거 없음) / 결과 모름
  U->>D: 응답 기록 저장
  U->>D: 반영 — 내 토큰일 때만
  alt 만들어짐
    rect rgba(46, 160, 67, 0.18)
    U->>D: SUBMITTED(벤더 id 저장)
    end
  else 실패(근거 있음, 예: 정책 차단)
    rect rgba(218, 54, 51, 0.18)
    U->>D: FAILED + 아웃박스 DROPPED(failureReason)
    end
  else 거절(근거 없음)
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류(CREATE_REFUSED)
    end
  else 결과 모름
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 다음 선점에서 복구 조회(6절)
    end
  else lease를 잃음(토큰 다름)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 아무것도 바꾸지 않음
    end
  end
```

- 호출 시작은 조건부 UPDATE 한 문장: 내 토큰이고, `REQUESTED`이고, 호출 시작이 없고, 정지 중이 아닐 때만(정지 행을 같은 문장에서 `FOR SHARE`로 읽음). 이 문장이 성공한 executor만 보낸다.
- 정지 켜기는 정지 행을 바꾸므로, 먼저 시작한 호출 시작과 차례가 정해진다 — 정지가 먼저 커밋되면 호출 시작은 실패한다.
- 호출 시작 뒤에는 다시 보내지 않는다.
- 벤더에는 시도 키 `<trf_id>-a<n>`을 넘긴다(Fireblocks `externalTxId`, Dfns `externalId`).
- 저장한 요청과 지금 만든 요청이 다르면 보내지 않고 보류.
- 실패 뒤 BCM이 새로 보내지 않는다. CORE가 새 키로 다시 요청한다.

## 5. 상태 확인 — 벤더 호출 하나

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant L as ledger.usecase
  participant P as provider-transfer
  participant V as 벤더

  U->>P: 조회(벤더 id)
  P->>V: 송금 조회
  V-->>P: 벤더 상태
  P-->>U: 진행 중 / 해시 봄 / 블록 포함 / 확정 / 실패(근거 있음) / 다시 확인(시각) / 판단 불가
  U->>D: 응답 기록 저장
  U->>D: 반영 — 내 토큰일 때만
  alt 진행 중
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 확인 간격 뒤 다시
    end
  else 해시 봄 · 블록 포함
    rect rgba(46, 160, 67, 0.18)
    U->>D: BROADCAST · INCLUDED + 아웃박스(건너뛴 단계 포함)
    end
  else 확정
    rect rgba(46, 160, 67, 0.18)
    U->>D: FINALIZED + 아웃박스 FINALIZED(건너뛴 단계 포함)
    U->>L: 원장 쓰기(같은 트랜잭션)
    end
  else 실패(근거 있음)
    rect rgba(218, 54, 51, 0.18)
    U->>D: FAILED + 아웃박스 DROPPED(failureReason)
    end
  else 다시 확인(벤더가 기다리라고 함, 예: revert 확인)
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 그 시각에 다시
    end
  else 판단 불가
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류(사유)
    end
  end
```

- 벤더 상태를 무엇으로 읽을지는 provider가 정한다([vendor-error-handling.md](../../carry/vendor-error-handling.md)). core는 벤더 이름으로 나누지 않는다.
- 등록된 근거가 있는 실패만 자동으로 `FAILED`. 체인에 나가기 전 실패는 해시 없이 `FAILED`가 된다.
- 보류: 목록에 없는 상태, 뜻이 미등록인 실패, 확정인데 해시 없음, 해시가 바뀜, 이벤트 시각을 정할 수 없음.
- 이벤트 시각은 벤더 시각이다. provider가 등록된 대체 시각(BCM이 읽은 시각 등)을 주면 그것을 쓴다.
- 실패는 시도 사슬 전체로 판정한다(열린 시도가 남아 있으면 실패로 정하지 않음).
- 확정은 원장 쓰기·아웃박스와 한 트랜잭션이다. 내부 이동은 보낸 주소 −, 받은 주소 + 두 줄.
- 사람이 닫은 송금은 관찰만 한다(3절 첫 분기): 시도의 벤더 id·응답 기록, 사람 판단과 다르면 경보. 송금 상태·보류·이벤트·원장은 바꾸지 않는다.
- 반영은 송금 행을 잠그고 한다. 내부 이동을 확정할 때는 잠금 안에서 저장된 도착 관찰(7절)을 다시 읽어 대조하고, 어긋나면 확정 대신 보류한다.

## 6. 결과 모름 복구

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant P as provider-transfer
  participant V as 벤더

  U->>P: 찾기(시도 키)
  P->>V: 시도 키로 조회(조회로 복구하는 벤더만)
  V-->>P: 결과
  P-->>U: 찾음 / 없음 / 잠시 불가 / 복구 안 함
  U->>D: 응답 기록 저장
  U->>D: 반영 — 내 토큰일 때만
  alt 찾음(하나)
    rect rgba(46, 160, 67, 0.18)
    U->>D: 채택 → SUBMITTED(5절로)
    end
  else 잠시 불가(5xx·429·응답 없음)이고 호출 시작부터 5분 안
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 5초부터 두 배씩(429면 Retry-After 이상) 다시
    end
  else 없음·다른 4xx · 5분 넘음 · 복구 안 함(Dfns)
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류(UNKNOWN_OUTCOME)
    end
  end
```

- 결과를 모르면 다시 보내지 않고 조회만 한다. 그동안 상태는 그대로이고 이벤트도 없다.
- Dfns 제출은 조회로 복구하지 않는다 — 곧바로 보류.
- 5분은 배포 설정이다.

## 7. 입금 앱이 부르는 것

**송금 재확인 요청** — 입금 앱이 웹훅에서 송금 관련 알림을 만났을 때

```mermaid
sequenceDiagram
  autonumber
  participant W as bcm-watcher(deposit)
  participant U as transfer.port
  participant D as DB

  W->>U: 송금 재확인 요청(벤더 id)
  alt 맡은 executor가 없는 열린 송금
    rect rgba(46, 160, 67, 0.18)
    U->>D: next_run_at = 지금
    end
  else 맡은 중 · 종결
    rect rgba(210, 153, 34, 0.20)
    U-->>W: 아무것도 바꾸지 않음
    end
  end
```

- 웹훅 본문으로 판정하지 않는다. 다음 확인 시각만 당긴다.
- 맡은 중인 송금은 건드리지 않는다(맡은 executor가 확인 간격대로 다시 본다).

**내부 이동 도착 기록** — 입금 앱이 보낸·받는 주소가 모두 BCM인 이동을 만났을 때

```mermaid
sequenceDiagram
  autonumber
  participant W as bcm-watcher(deposit)
  participant U as transfer.port
  participant D as DB

  W->>U: 내부 이동 도착 기록(network, txHash, 블록, 레그, from, to, 자산, 금액)
  U->>D: 그 txHash의 내부 이동 찾기 — 송금 행 잠금
  alt 보내는 쪽 블록·레그가 확인됐고 모두 맞음
    rect rgba(46, 160, 67, 0.18)
    U->>D: 도착 기록(대조 끝)
    end
  else 보내는 쪽 블록·레그를 아직 모름
    rect rgba(210, 153, 34, 0.20)
    U->>D: 도착 관찰만 저장 — 보내는 쪽 확인 때 대조(5절)
    end
  else 맞는 내부 이동이 없음 · 확인된 사실과 어긋남
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류
    end
  end
```

- 입금은 만들지 않는다. 확정은 보내는 쪽 거래 기준이고 받은 쪽 원장 줄은 확정 때 함께 쓴다(5절).
- 도착 기록과 확정은 같은 송금 행 잠금으로 차례를 정한다. 이미 종결된 송금에서 어긋남을 찾으면 관찰 기록·경보만 한다(보류를 붙이지 않음).

## 8. 사람이 닫기 — `POST /admin/transactions/{txId}/close`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as transfer.usecase
  participant D as DB
  participant L as ledger.usecase

  C->>A: POST (Idempotency-Key) {outcome: FINALIZED|DROPPED, txHash, operator, reason}
  A->>U: 사람이 닫기
  U->>U: 요청 값 확인(틀리면 400, FINALIZED인데 txHash 없음 포함)
  U->>D: 같은 키의 요청 읽기
  alt 같은 키·같은 내용
    rect rgba(56, 139, 253, 0.16)
    A-->>C: 200 그때 결과
    end
  else 같은 키·다른 내용
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 409 IDEMPOTENCY_KEY_REUSED
    end
  else 새 키 — 한 트랜잭션
    U->>D: 송금이 보류일 때만 종결로 바꿈
    alt 송금 없음 · 보류 아님 · 그사이 바뀜
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 404 NOT_FOUND · 422 UNPROCESSABLE_ENTITY · 409 CONFLICT
      end
    else FINALIZED
      rect rgba(46, 160, 67, 0.18)
      U->>D: 아웃박스 — 안 낸 단계(BROADCAST·CONFIRMED) + FINALIZED(closedBy OPERATOR)
      U->>L: 원장 쓰기
      U->>D: 보류 해결, 요청 기록
      A-->>C: 200 송금(시도 포함)
      end
    else DROPPED
      rect rgba(46, 160, 67, 0.18)
      U->>D: 아웃박스 DROPPED(closedBy OPERATOR, failureReason OPERATOR_CLOSED)
      U->>D: 보류 해결, 요청 기록
      A-->>C: 200 송금(시도 포함)
      end
    end
  end
```

- 보류(`holdReason`이 있는) 송금만 닫는다. 보류 아님은 422 `UNPROCESSABLE_ENTITY`(reason `TRANSFER_NOT_HELD`), 그사이 바뀜은 409 `CONFLICT`(reason `TRANSFER_CHANGED`). 벤더를 부르지 않는다.
- 근거(txHash·블록·사유)와 `operator`를 남긴다. 처리 시각이 이벤트의 `occurredAt`.
- 닫은 뒤에도 열린 시도는 계속 다시 읽고, 사람 판단과 다르면 경보만 한다.

## 9. 비상 정지 — `GET·POST /admin/transfer-halt`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as transfer.usecase
  participant D as DB

  C->>A: POST {halted, version, operator, reason}
  A->>U: 정지 켜기·끄기
  U->>D: 정지 행 바꾸기 — version이 같을 때만
  alt version 다름
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 409 CONFLICT(HALT_VERSION_CHANGED)
    end
  else 이미 그 값
    rect rgba(56, 139, 253, 0.16)
    A-->>C: 200 지금 상태(이력 그대로)
    end
  else
    rect rgba(46, 160, 67, 0.18)
    U->>D: 이력 저장(operator, reason)
    A-->>C: 200 새 상태
    end
  end
```

- 정지 중: 새 송금 요청은 503(1·2절), executor는 `REQUESTED`를 제출하지 않음(3절). 추적·복구·입금·원장·사람 닫기는 계속.
- 정지 전에 호출 시작이 기록된 송금은 정지 뒤에도 나갈 수 있다.
- 정지가 풀리면 `REQUESTED` 송금은 이어서 제출된다.

## 10. 조회 — 벤더 안 부름

| API | 읽는 것 |
|---|---|
| `GET /transactions/{txId}` · `GET /transactions/external/{externalTxId}` | 송금 표 |
| `GET /admin/transactions` · `GET /admin/transactions/{txId}` | 송금·시도 표(운영 — 시도 포함) |
| `GET /admin/transfer-halt` | 정지 행 |
