# 송금 시퀀스 (F3)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml)(출금·내부 이동·송금 조회·송금 운영)과 [asyncapi.yaml](../../api/asyncapi.yaml)(`WITHDRAWAL`·`INTERNAL_TRANSFER`), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 5절, 벤더별 응답 해석은 [vendor-error-handling.md](../../carry/vendor-error-handling.md).
콜드는 이번 작업 범위 밖이다.
DAW-CORE가 보는 참여자 다섯(DAW-CORE·Kafka·BCM·벤더·체인)만 그린 출금 흐름은 [API 흐름 페이지](../../api/flows.html#flow-createWithdrawal)에 있다(정본 [docs/api/sequences.yaml](../../api/sequences.yaml)).

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·벤더에 생겼는지 모름·아무것도 바꾸지 않음 · 빨강 오류 응답·실패·보류. 회색은 한 트랜잭션.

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
    A-->>C: 202 기존 bcTxId
    end
  else 같은 키·다른 내용(다른 흐름 포함)
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 409 IDEMPOTENCY_KEY_REUSED
    end
  else 새 키
    U->>U: 자산·금액 자릿수 확인(틀리면 400)
    U->>D: 그 주소들의 막힘 확인(송금 표)·그 자산 원장 잔고(ledger)
    U->>D: 출금 Pool에서 출발 주소 고르기(account, 아래)
    U->>D: 받는 주소가 BCM 주소인지(account — 계정 주소, 없으면 같은 네트워크의 재고 기본 주소)
    alt 출금 Pool 주소·벤더 지갑 없음 · 받는 주소가 BCM 주소 · 벤더가 하지 않는 송금
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 400 SOURCE_NOT_ALLOWED · DESTINATION_NOT_ALLOWED · UNSUPPORTED_OPERATION
      end
    else
      U->>D: 송금 저장(REQUESTED) — 정지 중이 아닐 때만, ON CONFLICT(externalTxId) DO NOTHING
      alt 저장됨
        rect rgba(46, 160, 67, 0.18)
        A-->>C: 202 bcTxId
        end
      else 0행 — 같은 키로 다시 읽음
        alt 같은 키·같은 내용(동시 요청)
          rect rgba(56, 139, 253, 0.16)
          A-->>C: 202 기존 bcTxId
          end
        else 같은 키·다른 내용
          rect rgba(218, 54, 51, 0.18)
          A-->>C: 409 IDEMPOTENCY_KEY_REUSED
          end
        else 없음(정지 중)
          rect rgba(218, 54, 51, 0.18)
          A-->>C: 503 TRANSFERS_HALTED(아무것도 남기지 않음)
          end
        end
      end
    end
  end
```

- 요청 값: `externalTxId`(영문·숫자와 `-_.:` 1~128자), `network`, `symbol`, `amount`(소수 문자열), `to`, `tid`. `from`은 받지 않는다(400).
- 키 비교가 규칙 확인보다 먼저다. 내용은 네트워크·자산·받는 주소(정규형으로 — EVM은 소문자로 바꿔, Solana는 받은 그대로 대소문자를 가려)·금액(값으로)·`tid`.
- `externalTxId`는 모든 송금 요청(출금·내부 이동)이 한 이름 공간이다(UNIQUE).
- 확인 순서: 형식 → 자산 → 자릿수 → 출발 → 받는 곳.
- 출발 주소 고르기 — 송금 저장과 한 트랜잭션:
  - 출금 Pool 주소(그 (네트워크, 자산)이 매핑된 출금용 은행 계정의 그 네트워크 계정 주소 — account.md 5.9절 계정 주소·계정 매핑 `map_stcd = 'MAPPED'`, 사용자 2026-12-08)마다 마지막 배정 시각이 있다(account가 가짐). 순번을 서버 메모리에 두지 않는다.
  - 고르는 대상: 막히지 않았고 BCM 원장상 그 자산 잔고가 출금액 이상인 주소. 원장은 확정만 반영하므로 대략 거르기다(최종 판정은 벤더). 그 네트워크의 가스 자산(EVM은 ETH, Solana는 SOL) 잔고는 보지 않는다.
  - transfer가 막힌 주소를 정하고 ledger에서 잔고를 읽고, account가 고른다: ① 잠금 없이 대상 주소를 마지막 배정 시각 순서(배정 이력 없음이 먼저)로 읽어 맨 앞 하나와 그 값을 기억한다. ② 조건부 UPDATE(`WHERE 마지막 배정 시각이 ①에서 읽은 값과 같음` — 배정 이력 없음끼리도 같음)로 마지막 배정 시각을 지금으로 바꾼다. ③ 0행이면(그사이 다른 접수가 배정) ①부터 다시 한다.
  - 막힌 주소: 그 주소에서 나간 송금 중 벤더에 생겼는지 모름(응답 없음·근거 없는 거절)·보류가 있거나, 종결되지 않았고 블록 포함도 안 된 송금이 접수 뒤 막힘 기준(설정)을 넘김(제출 전 대기·벤더 승인 대기 포함). 종결된 송금은 보지 않는다.
  - 대상 주소가 없으면(모두 막힘·잔고 모자람) Pool 주소 중 마지막 배정 시각이 가장 오래된 것을 고르고 경보한다. 거절하지 않는다(사용자 2026-10-30·11-02).
  - 배정 시각 갱신은 새 송금 INSERT가 1행일 때만 커밋한다. 받는 곳 오류·정지·같은 키(0행)면 그 트랜잭션을 되돌린다(배정 갱신도 취소). 같은 키 다시 읽기는 그 뒤 새 트랜잭션에서 한다.
  - Pool 주소나 그 벤더 지갑이 없으면(그 조합이 매핑된 출금용 계정이 없음 포함) 400 `SOURCE_NOT_ALLOWED`(reason `SOURCE_NOT_FOUND`).
- 받는 주소가 그 네트워크의 BCM 주소(고객 받는 주소·옴니버스·운영 자금·출금 Pool)면 400 `DESTINATION_NOT_ALLOWED`(reason `INTERNAL_DESTINATION`). BCM 주소는 계정 주소(account.md 5.9절)와, 거기에 없으면 같은 네트워크의 재고 기본 주소(account.md 5.5절 — 연결 전·버린 재고 포함)다. 출발 계정과 서명 자원은 계정 주소에서만 찾는다.
- 그 벤더가 그 송금을 하지 않으면 400 `UNSUPPORTED_OPERATION`.
- 고른 주소(`from`·출발 계정)는 바뀌지 않는다. 잔고가 모자란 주소는 제출 전에 기다린다(4절).
- 송금 저장과 정지 확인은 한 문장이다(정지 행을 못 읽으면 저장하지 않음). `ON CONFLICT (externalTxId) DO NOTHING`이 0행이면 같은 키로 다시 읽어 202·409를 정하고, 없으면 정지로 본다(503). 같은 키를 동시에 넣으면 뒤 요청은 앞 트랜잭션이 끝날 때까지 기다린다.
- 벤더를 부르지 않는다.

## 2. 내부 이동 접수 — `POST /transactions/internal-transfers`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as transfer.usecase
  participant D as DB

  C->>A: POST {externalTxId, tid, network, legs[1~10]}
  A->>U: 내부 이동 접수
  U->>U: 요청 값 확인(틀리면 400)
  U->>D: 같은 externalTxId 송금 읽기
  alt 같은 키·같은 내용
    rect rgba(56, 139, 253, 0.16)
    A-->>C: 202 {externalTxId, 처음 받은 bcTxId}
    end
  else 같은 키·다른 내용(다른 흐름 포함)
    rect rgba(218, 54, 51, 0.18)
    A-->>C: 409 IDEMPOTENCY_KEY_REUSED
    end
  else 새 키
    U->>U: 이동마다 자산·금액 자릿수 확인
    U->>D: 보내는 계정과 이동마다 받는 계정의 용도·그 네트워크 주소·계정 매핑 읽기(account)
    alt 틀림
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 400(이동 단위 오류는 index)
      end
    else
      U->>D: 송금 한 건 저장(REQUESTED, 이동들은 legs) — 정지 중이 아닐 때만, ON CONFLICT(externalTxId) DO NOTHING
      alt 저장됨
        rect rgba(46, 160, 67, 0.18)
        A-->>C: 202 {externalTxId, bcTxId}
        end
      else 0행 — 같은 키로 다시 읽음
        alt 같은 내용(동시 요청)
          rect rgba(56, 139, 253, 0.16)
          A-->>C: 202 {externalTxId, bcTxId}
          end
        else 다른 내용
          rect rgba(218, 54, 51, 0.18)
          A-->>C: 409 IDEMPOTENCY_KEY_REUSED
          end
        else 없음(정지 중)
          rect rgba(218, 54, 51, 0.18)
          A-->>C: 503 TRANSFERS_HALTED(아무것도 남기지 않음)
          end
        end
      end
    end
  end
```

- 요청 하나 = `externalTxId` 하나 = 송금 한 건 = 체인 거래 하나 = `bcTxId` 하나. 이벤트(`INTERNAL_TRANSFER`)는 단계마다 하나이고 이동들은 그 `legs`다(사용자 2026-11-26).
- 요청 값
  - `externalTxId`·`tid`·`network`는 요청에 하나.
  - `legs` 1~10개, 이동마다 `from`·`to`(계정 id)·`symbol`·`amount`.
  - 형식은 출금과 같다.
- 지금은 모든 이동의 `from`이 같아야 한다. 다르면 400 `VALIDATION_FAILED`(`field`에 다른 이동의 `legs[n].from`). 네트워크나 보내는 계정이 다르면 CORE가 요청을 나누고 같은 `tid`를 싣는다.
- 같은 (`to`, `symbol`)의 이동이 둘이면 400 `VALIDATION_FAILED`(`field`에 이동 위치).
- 키 비교가 규칙 확인보다 먼저다(출금과 같다). 내용은 네트워크·`tid`·`legs`(차례, 이동마다 두 계정 id(문자 그대로)·자산·금액(값으로)).
- 접수는 한 덩어리 — 새 키면 접수, 틀리면 전부 거절. 이미 있는 키·같은 내용이면 규칙을 다시 보지 않고 그 `bcTxId`. 다른 내용이면 409(`details.bcTxId`).
- 자산·자릿수는 이동마다 본다. `details`는 틀린 이동 모두(`index` = `legs` 차례). 네트워크가 없으면 모든 이동.
- 계정 쌍은 BCM이 제한하지 않는다(어느 계정끼리 옮겨도 되는지는 CORE·정책 엔진, 2026-11-24). 이동의 보내는 계정과 받는 계정이 같으면 400 `DESTINATION_NOT_ALLOWED`(reason `SAME_ACCOUNT`, `details.index`).
- 출발 계정이 없거나 그 네트워크에 주소나 벤더 지갑이 없거나, 출발 계정에 어느 이동의 (네트워크, 자산)이 매핑돼 있지 않으면 400 `SOURCE_NOT_ALLOWED`(reason `SOURCE_NOT_FOUND`). `details.index`는 매핑 때문이면 그 이동 위치(여러 이동이면 앞 이동), 출발 계정 자체 때문이면 null(사용자 2026-12-08).
- 받는 계정이 없거나 그 네트워크에 주소가 없거나, 받는 계정에 그 이동의 (네트워크, 자산)이 매핑돼 있지 않으면 400 `DESTINATION_NOT_ALLOWED`(reason `DESTINATION_NOT_FOUND`, `details.index`).
- 계정 매핑(account.md 5.9절, `map_stcd = 'MAPPED'`인 것)은 접수할 때만 본다(출금 Pool 고르기도 같다). 접수한 송금은 매핑을 빼도 끝까지 간다(account.md 1.3절, 사용자 2026-12-08).
- 그 벤더가 그 내부 이동을 하지 않으면 400 `UNSUPPORTED_OPERATION`.
- 저장·정지 확인은 출금과 같다(송금 한 건 저장과 정지 확인이 한 문장). 이미 있고 같은 내용이면 저장이 없어 정지 중에도 202다.
- 202 응답은 `{externalTxId, bcTxId}`.
- `tid`는 멱등 키가 아니다(출금과 같다).
- 모든 이동이 함께 끝난다. 실패하면 모두 실패하고, CORE가 새 `externalTxId`로 요청 전체를 다시 보낸다.
- 이동이 둘 이상이면 한 체인 거래로 묶어 보낸다(컨트랙트 묶음 실행 — 설계 전, 보내는 계정이 같아야 함).
- 나중: sweep 이벤트도 같은 모양(`tid`·`externalTxId` null, `legs` 여럿)으로 담을 수 있다(sweep 설계 전).

## 3. 송금 처리 순서 — bcm-executor

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-executor(스케줄)
  participant U as transfer.usecase
  participant D as DB

  loop 주기마다
    X->>U: 송금 처리
    U->>D: 송금 하나 선점(그 행에 내 토큰 저장)
    alt 선점할 송금이 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>X: 끝
      end
    else 선점함
      alt 벤더에 생겼는지 모름(응답 없음·근거 없는 거절) · 레그 하나
        note over U,D: 벤더 송금 조회(6절)
      else 벤더에 생겼는지 모름 · 레그 둘 이상(묶음)
        note over U,D: 벤더 호출 없이 보류(UNKNOWN_OUTCOME, 6절)
      else 새 REQUESTED · 정지 아님
        note over U,D: 출금 잔고 확인 뒤 제출(4절)
      else 제출됨 · 체인에 나감 · 보류
        note over U,D: 상태 확인(5절)
      end
      U->>D: 선점 해제, 다음 실행 시각 정하기
    end
  end
```

- 선점한 송금의 분기: 벤더에 생겼는지 모름 = 제출 기록 뒤 응답이 없거나 근거 없이 거절됨(제출 기록만 남기고 실행기가 멈춘 경우 포함 — 묶음이면 벤더를 부르지 않고 보류), 새 `REQUESTED` = 제출 기록 없음, 보류 = 벤더 쪽 시도가 있는 보류.
- 선점은 조건부 UPDATE 한 문장: `next_run_at`이 지난 것 중 가장 이른 하나를 `FOR UPDATE SKIP LOCKED`로 골라 `lease_token` = 새 값, `next_run_at` = 지금 + 5분. 대상: 종결되지 않은 송금(보류 포함). 정지 중이면 제출 기록이 없는 `REQUESTED`는 빼고, 벤더에 생겼는지 모르는 송금은 넣는다.
- 한 번 선점에 벤더 호출은 하나만 한다.
- 선점 해제와 다음 실행 시각 정하기는 내 토큰일 때만 한다. 다음 실행: 제출 직후·진행 중이면 확인 간격 뒤, 출금 잔고 기다림이면 잔고 확인 간격 뒤, 벤더에 생겼는지 모르면 백오프 뒤, 보류면 보류 확인 간격 뒤, 종결이면 없음.
- 선점 해제는 `lease_token`을 비운다.
- 송금 재확인 요청(7절)은 조건부 UPDATE 한 문장: 조건 종결 아님 · `lease_token` 비어 있음, 바꾸는 것 `next_run_at` = 지금.
- 제출 기록이 있는 송금은 정지와 상관없이 이어 간다(복구·확인).
- 송금은 벤더 종결 상태로만 끝난다. 사람이 닫는 경로는 없다.
- 보류도 보류 확인 간격마다 벤더를 다시 조회한다(5·6절). 등록된 확정·실패·빠짐을 보면 그대로 반영하고 보류를 푼다. 예외: 제출 결과를 모르는 묶음(레그 둘 이상)은 다시 조회하지 않는다(벤더 호출 없음 — 묶음 실행 설계 때 복구 방법을 정함).

### 3.1 상태와 이벤트

| 내부 상태 | 조회 `status` | 이벤트(`WITHDRAWAL`·`INTERNAL_TRANSFER`) | BCM 원장 |
|---|---|---|---|
| `REQUESTED`(접수) | `REQUESTED` | 없음 | 안 씀 |
| `SUBMITTED`(벤더 접수) | `REQUESTED` | 없음 | 안 씀 |
| `BROADCAST`(전파됨 — 벤더가 체인 멤풀에 보냄, 블록 전) | `BROADCAST` | `BROADCAST` | 안 씀 |
| `INCLUDED`(블록 포함) | `CONFIRMED` | `CONFIRMED` | 안 씀 |
| `FINALIZED`(확정) | `FINALIZED` | `FINALIZED` | 보낸 주소 −(내부 이동은 이동마다 받은 주소 + 함께) |
| `FAILED`(근거 있는 실패, 체인에서 빠짐 제외 — 사유 미분류 포함) | `FAILED` | `FAILED`(+`failureReason`) | 안 씀 |
| `DROPPED`(체인에 기록 없이 빠짐) | `DROPPED` | `DROPPED`(+`failureReason` `DROPPED_BY_CHAIN`) | 안 씀 |
| 보류 | 그대로(보류 칸은 운영 조회에만 — `holdReason`·`heldAt`) | 없음 | 안 씀 — 뒤에 벤더 종결을 보면 그 상태로 |

BCM 원장은 확정 때만 쓴다.

- 이벤트는 상태가 바뀌는 트랜잭션에서 아웃박스에 쓴다. 못 본 앞 단계 이벤트도 같은 관찰로 순서대로 함께 낸다(예: 처음 본 것이 확정이면 `BROADCAST`·`CONFIRMED`·`FINALIZED`를 순번대로).
  - 대체 거래를 처음 본 것이 확정이면 `REPLACED`·`CONFIRMED`·`FINALIZED`. 아직 `BROADCAST`를 보내지 않은 송금이 해시 있는 실패로 끝나면 `BROADCAST`(같은 해시·같은 시각)와 `FAILED` 또는 `DROPPED`.
  - 함께 낸 `CONFIRMED`·`FINALIZED`는 `txHash`·`occurredAt`이 같다.
  - 블록 포함을 따로 알리는 벤더(지금 Fireblocks)는 그때 `CONFIRMED`를 내고, 알리지 않는 벤더(지금 Dfns)는 확정을 처음 볼 때 `CONFIRMED`와 `FINALIZED`를 함께 낸다.
- 종결(`FINALIZED`·`FAILED`·`DROPPED`)은 바뀌지 않는다. 내부 `FAILED`·`DROPPED`는 같은 이름의 조회 `status`·이벤트로만 나간다. 상태 변경은 조건부 UPDATE, 전이 기록은 쌓기만.

## 4. 제출

한 번 처리에 벤더 호출은 한 번(3절).

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant P as provider-transfer
  participant V as 벤더

  U->>D: 출금이면 보내는 주소의 그 자산 원장 잔고 읽기(ledger)
  break 원장 잔고 < 출금액 → 보내지 않음
    rect rgba(210, 153, 34, 0.20)
    U-->>U: REQUESTED 그대로, 경보(주소 포함) — 선점 해제·다음 실행(3절)
    end
  end
  U->>D: 시도 기록 저장(벤더 요청 키 trf_id-a1, 보낼 요청 본문 그대로) + 제출 기록 — 커밋
  alt 제출 기록 못 함 → 보내지 않음
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 보내지 않음
    end
  end
  U->>P: 제출(저장한 요청)
  P->>V: 송금 생성(트랜잭션 밖, 호출 시간 한도)
  V-->>P: 응답 / 거절 / 응답 없음
  P-->>U: 만들어짐 / 실패(근거 있음) / 거절(근거 없음) / 응답 없음
  U->>D: 응답 기록 저장
  U->>D: 결과 반영 — 아직 내가 선점 중일 때만
  alt 만들어짐
    rect rgba(46, 160, 67, 0.18)
    U->>D: SUBMITTED(벤더 id 저장)
    end
  else 실패(근거 있음, 예: 정책 차단)
    rect rgba(218, 54, 51, 0.18)
    U->>D: FAILED + 아웃박스 FAILED(failureReason)
    end
  else 거절(근거 없음) · 응답 없음 — 레그 하나
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 다음 선점에서 벤더 송금 조회(6절)
    end
  else 거절(근거 없음) · 응답 없음 — 레그 둘 이상(묶음)
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류(UNKNOWN_OUTCOME) — 다시 보내지도 조회하지도 않음
    end
  else 선점을 잃음(토큰 다름)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 아무것도 바꾸지 않음
    end
  end
```

- 출금 잔고 확인: 제출 기록 전에 보내는 주소의 그 자산 원장 잔고를 읽어 출금액보다 작으면 보내지 않고 `REQUESTED`로 두고 경보한다(주소 포함). 잔고 확인 간격(설정)마다 다시 본다. 주소는 바꾸지 않는다. 그 네트워크의 가스 자산(EVM은 ETH, Solana는 SOL)은 보지 않는다. 내부 이동은 보지 않는다.
- 제출 기록을 못 하는 경우: 정지 중·선점 잃음·이미 기록됨·종결.
- 제출 기록은 조건부 UPDATE 한 문장: 내 토큰이고, `REQUESTED`이고, 제출 기록이 없고, 정지 중이 아닐 때만(정지 행을 같은 문장에서 `FOR SHARE`로 읽음). 이 문장이 성공한 executor만 보낸다.
- 정지 켜기는 정지 행을 바꾸므로 제출 기록과 순서가 정해진다 — 정지가 먼저 커밋되면 제출 기록은 실패한다.
- 제출 기록 뒤에는 다시 보내지 않는다.
- 벤더 요청 키 `<trf_id>-a<n>`을 벤더 요청의 Fireblocks `externalTxId`, Dfns `externalId` 칸에 넣는다. CORE의 `externalTxId`와는 다른 값이다.
- 저장한 요청과 지금 만든 요청이 다르면 보내지 않고 보류.
- 실패·빠짐 뒤 BCM이 새로 보내지 않는다. CORE가 새 키로 다시 요청한다.

## 5. 상태 확인

한 번 처리에 벤더 호출은 한 번(3절).

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant L as ledger.usecase
  participant P as provider-transfer
  participant V as 벤더

  U->>P: 조회(벤더 id)
  P->>V: 벤더 송금 조회
  V-->>P: 벤더 상태
  P-->>U: 진행 중 / 전파됨 / 블록 포함 / 확정 / 실패(근거 있음) / 빠짐(근거 있음) / 다시 확인(시각) / 판단 불가
  U->>D: 응답 기록 저장
  U->>D: 결과 반영 — 아직 내가 선점 중일 때만
  alt 진행 중
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 확인 간격 뒤 다시
    end
  else 전파됨 · 블록 포함
    rect rgba(46, 160, 67, 0.18)
    U->>D: BROADCAST · INCLUDED + 아웃박스(못 본 앞 단계 이벤트도 순서대로 함께)
    end
  else 확정
    rect rgba(46, 160, 67, 0.18)
    U->>D: FINALIZED + 아웃박스 FINALIZED(못 본 앞 단계 이벤트도 순서대로 함께)
    U->>L: 원장 쓰기(같은 트랜잭션)
    end
  else 실패(근거 있음)
    rect rgba(218, 54, 51, 0.18)
    U->>D: FAILED + 아웃박스 FAILED(failureReason)
    end
  else 빠짐(근거 있음)
    rect rgba(218, 54, 51, 0.18)
    U->>D: DROPPED + 아웃박스 DROPPED(DROPPED_BY_CHAIN)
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
- 등록된 근거가 있는 실패만 자동으로 `FAILED`, 등록된 근거가 있는 체인에서 빠짐만 자동으로 `DROPPED`. 체인에 나가기 전 실패는 해시 없이 `FAILED`가 된다.
- 보류: 목록에 없는 상태, 뜻이 미등록인 실패, 확정인데 해시 없음, 해시가 바뀜, 이벤트 시각을 정할 수 없음.
- 이벤트 시각은 벤더 시각이다. provider가 등록된 대체 시각(BCM이 읽은 시각 등)을 주면 그것을 쓴다.
  - Dfns의 체인 전 실패는 벤더가 실패 시각을 주지 않아 BCM이 그 실패를 읽은 시각을 쓴다(다시 읽는 간격만큼 늦을 수 있음).
  - 벤더가 생성 요청을 거절해 실패한 `FAILED`는 BCM이 거절 응답을 받은 시각이다.
- 실패·빠짐은 시도 사슬 전체로 판정한다(열린 시도가 남아 있으면 실패로 정하지 않음).
- 확정은 원장 쓰기·아웃박스와 한 트랜잭션이다. 내부 이동은 이동마다 보낸 주소 −, 받은 주소 + 두 줄.
- 보류된 송금을 다시 조회해 확정·실패·빠짐을 보면 보류를 풀고 같은 트랜잭션에서 반영한다. 판단 불가면 보류 그대로다.
- 반영은 송금 행을 잠그고 한다.

## 6. 벤더에 생겼는지 모름 — 벤더 송금 조회

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant P as provider-transfer
  participant V as 벤더

  U->>P: 벤더 송금 조회(벤더 요청 키, 저장한 요청)
  alt Fireblocks
    P->>V: 벤더 요청 키로 조회
  else Dfns
    P->>V: 저장한 요청을 같은 벤더 요청 키로 다시 보내 조회
  end
  V-->>P: 결과
  P-->>U: 조회됨 / 없음 / 잠시 불가
  U->>D: 응답 기록 저장
  U->>D: 결과 반영 — 아직 내가 선점 중일 때만
  alt 조회됨(하나)
    rect rgba(46, 160, 67, 0.18)
    U->>D: 채택 → SUBMITTED(5절로)
    end
  else 잠시 불가(5xx·429·응답 없음)이고 제출 기록부터 5분 안
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 5초부터 두 배씩(429면 Retry-After 이상) 다시
    end
  else 없음·다른 4xx · 5분 넘음
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류(UNKNOWN_OUTCOME)
    end
  end
```

- 제출 응답이 없거나 근거 없이 거절되면(4절) 새로 만들지 않고 벤더 송금 조회만 한다. 그동안 상태는 그대로이고 이벤트도 없다.
- 보류(`UNKNOWN_OUTCOME`) 뒤에도 보류 확인 간격마다 이 절을 되풀이한다(레그 하나인 송금만).
- Fireblocks: 벤더 요청 키로 조회한다. 같은 벤더 요청 키로 다시 보내지 않는다(400 code 1438, FB-TX-06).
- Dfns: 저장한 요청을 같은 벤더 요청 키로 다시 보내 조회한다. 이미 있으면 기존 송금을 돌려주고 두 번째 송금을 만들지 않는다(DFNS-ANS-30·DFNS-ANS-31). 409면 본문의 원래 송금 id로 송금을 조회한다.
- 조회됨은 응답 칸으로 정한다: 벤더 송금의 벤더 요청 키·네트워크·자산(토큰 계약)·보낸 지갑·받는 주소·금액이 시도와 모두 같은 하나. 하나라도 다르면 채택하지 않고 보류한다. HTTP 상태 코드로 새로 만듦·기존을 가리지 않는다(DFNS-SDK-06).
- 다시 보내기는 벤더가 벤더 요청 키를 영구 멱등으로 보장할 때만 한다(4절 "제출 기록 뒤에는 다시 보내지 않는다"의 예외).
- 위 다시 보내기·조회·응답 칸 대조는 레그 하나인 송금(출금, 이동이 하나인 내부 이동)에만 쓴다(근거가 단건 전송에 대한 회신). 레그가 둘 이상인 묶음은 실행 방식(컨트랙트)의 멱등성과 요청 전체를 대조하는 방법을 정할 때까지, 제출 결과를 모르면 보류(`UNKNOWN_OUTCOME`)한다.
- 5분은 배포 설정이다.

## 7. 입금 처리에서 송금 쪽으로 넘기는 일

**송금 재확인 요청** — 입금 처리가 웹훅에서 송금 관련 알림을 만났을 때

```mermaid
sequenceDiagram
  autonumber
  participant W as bcm-relay(deposit)
  participant U as transfer.port
  participant D as DB

  W->>U: 송금 재확인 요청(벤더 id)
  alt 종결 아님 · lease_token 비어 있음
    rect rgba(46, 160, 67, 0.18)
    U->>D: next_run_at = 지금
    end
  else 선점 중 · 종결
    rect rgba(210, 153, 34, 0.20)
    U-->>W: 아무것도 바꾸지 않음
    end
  end
```

- 웹훅 본문으로 판정하지 않는다. 다음 확인 시각만 당긴다.
- 선점 중인 송금은 건드리지 않는다(선점한 executor가 확인 간격대로 다시 본다).

**내부 이동 도착 확인** — 입금 처리가 보낸·받는 주소가 모두 BCM인 이동을 만났을 때

```mermaid
sequenceDiagram
  autonumber
  participant W as bcm-relay(deposit)
  participant U as transfer.port
  participant D as DB

  W->>U: 내부 이동 도착 확인(network, txHash, from, to, 자산)
  U->>D: 그 txHash의 내부 이동 조회
  alt 있음
    rect rgba(46, 160, 67, 0.18)
    U-->>W: 아무것도 바꾸지 않음
    end
  else 없음 · 같은 from→to·자산의 레그가 있는 열린 내부 이동이 있음
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그 송금에 송금 재확인 요청
    end
  else 둘 다 없음
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류 INTERNAL_RECEIPT
    end
  end
```

- 입금은 만들지 않는다. 블록·레그·금액은 대조하지 않고 도착 관찰도 저장하지 않는다.
- 확정은 보내는 쪽 벤더 상태 기준이다(출금과 같음). 받은 쪽 원장 줄은 확정 때 함께 쓴다(5절).
- 열린 내부 이동은 종결되지 않은 것이다. 송금 재확인 요청은 위와 같다(선점 중이면 그대로).

## 8. 비상 정지 — `GET·POST /admin/transfer-halt`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as transfer.usecase
  participant D as DB

  C->>A: POST {halted, version, operator, reason}
  A->>U: 정지 켜기·끄기
  U->>D: 정지 행 바꾸기 — 읽은 뒤 아무도 안 바꿨을 때만(version 비교)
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

- 정지 중: 새 송금 요청은 503(1·2절), executor는 `REQUESTED`를 제출하지 않음(3절). 추적·복구·입금·BCM 원장 쓰기는 계속.
- 정지 전에 제출 기록을 남긴 송금은 정지 뒤에도 나갈 수 있다.
- 정지가 풀리면 `REQUESTED` 송금은 이어서 제출된다.

## 9. 조회 — 벤더 안 부름

| API | 읽는 것 | 언제 쓰나 |
|---|---|---|
| `GET /transactions/external/{externalTxId}` | 송금 표 | 송금 하나 조회 — 지금 상태 확인(부르는 때는 CORE가 정함), 송금 요청 응답을 못 받았을 때 그 키로 송금이 만들어졌는지 확인(같은 키 재요청도 202·같은 `bcTxId`) |
| `GET /transactions?tid=` | 송금 표 | 그 `tid`의 출금·내부 이동 모두와 상태 확인(`bcTxId` 순, 페이지 없이 한 응답에 모두, 없으면 빈 목록) |
| `GET /admin/transactions`<br>`GET /admin/transactions/{bcTxId}` | 송금·시도 표(운영 — 시도 포함) | 목록: 보류·오래 진행 중인 송금 찾기. 단건: 시도(`attempts`)까지 보는 운영 조회 |
| `GET /admin/transfer-halt` | 정지 행 | 정지 켜기·끄기 전에 `version` 읽기(8절) |

- `GET /admin/transactions`의 커서는 `bcTxId` 순이다. `bcTxId` 순서와 커밋 순서가 다를 수 있어, 커서로 이어 받으면 늦게 커밋된 송금이나 뒤늦게 조건에 맞게 된 송금이 지나간 커서 앞에 생길 수 있다. 빠짐없이 보려면 같은 조건으로 처음부터 다시 읽는다.
