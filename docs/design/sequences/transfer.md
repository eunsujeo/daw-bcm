# 송금 시퀀스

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
    U->>D: 출금 Pool 후보 주소·벤더 지갑 읽기(account)
    U->>D: 받는 주소가 BCM 주소인지(account — 계정 주소, 없으면 같은 네트워크의 재고 기본 주소)
    U->>D: 후보 주소들의 막힘 확인(송금 표)·그 자산 원장 잔고(ledger)·출발 주소 배정(account, 아래)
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
  - transfer가 막힌 주소를 정하고 ledger에서 잔고를 읽고, account가 고른다: ① 잠금 없이 대상 주소를 마지막 배정 시각 순서(배정 이력 없음이 먼저)로 읽어 맨 앞 하나와 그 값을 기억한다. ② 한 문장(`INSERT … ON CONFLICT DO UPDATE … WHERE 마지막 배정 시각이 ①에서 읽은 값과 같음` — 배정 이력 없음끼리도 같음)으로 마지막 배정 시각을 지금으로 바꾼다. ③ 0행이면(그사이 다른 접수가 배정) 트랜잭션을 되돌리고 새 트랜잭션에서 ①부터 다시 한다. 배정은 받는 곳 확인 뒤에 한다.
  - 막힌 주소: 그 주소에서 나간 송금 중 벤더에 생겼는지 모름(응답 없음·근거 없는 거절)·보류가 있거나, 종결되지 않았고 블록 포함도 안 된 송금이 접수 뒤 막힘 기준(설정)을 넘김(제출 전 대기·벤더 승인 대기 포함). 종결된 송금은 보지 않는다.
  - 대상 주소가 없으면(모두 막힘·잔고 모자람) Pool 주소 중 마지막 배정 시각이 가장 오래된 것을 고르고 경보한다. 거절하지 않는다(사용자 2026-10-30·11-02).
  - 배정 시각 갱신은 새 송금 INSERT가 1행일 때만 커밋한다. 정지·같은 키(0행)면 그 트랜잭션을 되돌린다(배정 갱신도 취소). 같은 키 다시 읽기는 그 뒤 새 트랜잭션에서 한다.
  - Pool 주소나 그 벤더 지갑이 없으면(그 조합이 매핑된 출금용 계정이 없음 포함) 400 `SOURCE_NOT_ALLOWED`(reason `SOURCE_NOT_FOUND`).
- 받는 주소가 그 네트워크의 BCM 주소(고객 받는 주소·옴니버스·운영 자금·출금 Pool)면 400 `DESTINATION_NOT_ALLOWED`(reason `INTERNAL_DESTINATION`). BCM 주소는 계정 주소(account.md 5.9절)와, 거기에 없으면 같은 네트워크의 재고 기본 주소(account.md 5.5절 — 연결 전·버린 재고 포함)다. 출발 계정과 서명 자원은 계정 주소에서만 찾는다.
- 그 벤더가 그 송금을 하지 않으면 400 `UNSUPPORTED_OPERATION` — 지금 쓰는 벤더(Dfns·로컬)에는 이 경우가 없다.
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
- 지금은 이동 하나만 받는다. 이동이 둘 이상이면 400 `UNSUPPORTED_OPERATION`(같은 키 확인이 먼저 — 이미 있는 키면 그 규칙대로, 자산·자릿수 확인 뒤, 출발 계정 확인 앞 — 사용자 2026-12-12). 둘 이상을 한 체인 거래로 묶어 보내기는 나중 목록(10.12절).
- 집금(sweep)은 DAW-CORE에 알리지 않는다(architecture.md 1절).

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
      alt 벤더에 생겼는지 모름(응답 없음·근거 없는 거절)
        note over U,D: 벤더 송금 조회(6절)
      else 새 REQUESTED · 정지 아님
        note over U,D: 출금 잔고 확인 뒤 제출(4절)
      else 제출됨 · 체인에 나감 · 보류
        note over U,D: 상태 확인(5절)
      end
      U->>D: 선점 해제, 다음 실행 시각 정하기
    end
  end
```

- 선점한 송금의 분기: 벤더에 생겼는지 모름 = 제출 기록 뒤 응답이 없거나 근거 없이 거절됨(제출 기록만 남기고 실행기가 멈춘 경우 포함), 새 `REQUESTED` = 제출 기록 없음, 보류 = 벤더 쪽 시도가 있는 보류.
- 선점은 조건부 UPDATE 한 문장: `next_run_dttm`이 지난 것 중 가장 이른 하나를 `FOR UPDATE SKIP LOCKED`로 골라 `lease_tkn` = 새 값, `next_run_dttm` = 지금 + 5분. 대상: 종결되지 않은 송금(보류 포함). 정지 중이면 제출 기록이 없는 `REQUESTED`는 빼고, 벤더에 생겼는지 모르는 송금은 넣는다.
- 한 번 선점에 벤더 호출은 하나만 한다.
- 선점 해제와 다음 실행 시각 정하기는 내 토큰일 때만 한다. 다음 실행: 제출 직후·진행 중이면 확인 간격 뒤, 출금 잔고 기다림이면 잔고 확인 간격 뒤, 벤더에 생겼는지 모르면 백오프 뒤, 보류면 보류 확인 간격 뒤, 종결이면 없음.
- 선점 해제는 `lease_tkn`을 비운다.
- 송금 재확인 요청(7절)은 조건부 UPDATE 한 문장: 조건 종결 아님 · `lease_tkn` 비어 있음, 바꾸는 것 `next_run_dttm` = 지금.
- 제출 기록이 있는 송금은 정지와 상관없이 이어 간다(복구·확인). 예외: 찾기가 곧 같은 요청 다시 보내기인 벤더(Dfns·로컬)는 정지 중 찾지 않는다(6절, 바뀜(사용자 2026-12-12)).
- 송금은 벤더 종결 상태로만 끝난다. 사람이 닫는 경로는 없다.
- 보류도 보류 확인 간격마다 벤더를 다시 조회한다(5·6절). 등록된 확정·실패·빠짐을 보면 그대로 반영하고 보류를 푼다.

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
  - 블록 포함을 따로 알리는 벤더(Fireblocks)는 그때 `CONFIRMED`를 내고, 알리지 않는 벤더(Dfns)는 확정을 처음 볼 때 `CONFIRMED`와 `FINALIZED`를 함께 낸다. 지금 포트에는 블록 포함이 없다 — 그 벤더를 더할 때 포트·판정과 함께 더한다.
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
  else 거절(근거 없음) · 응답 없음
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 다음 선점에서 벤더 송금 조회(6절)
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
- 저장한 요청과 지금 만든 요청이 다르면 보내지 않고 보류(`REQUEST_CHANGED`).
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
  P-->>U: 진행 중 / 전파됨 / 블록 포함(지금 포트에 없음) / 확정 / 실패(근거 있음) / 빠짐(근거 있음) / 다시 확인(지금 포트에 없음) / 판단 불가 / 다시 읽기 실패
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
  else 다시 확인(벤더가 기다리라고 함 — 지금 쓰는 벤더 없음)
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 그 시각에 다시
    end
  else 판단 불가
    rect rgba(218, 54, 51, 0.18)
    U->>D: 보류(사유)
    end
  else 다시 읽기 실패(2xx 아님·응답 없음)
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 확인 간격 뒤 다시
    end
  end
```

- 다시 읽기 실패는 판단하지 않고 그대로 둔다. 429가 아닌 4xx는 응답을 기록하고 경보(`TRANSFER_STATUS_REJECTED`, 송금 id·HTTP 상태)를 낸다.
- 벤더 상태를 무엇으로 읽을지는 provider가 정한다([vendor-error-handling.md](../../carry/vendor-error-handling.md)). core는 벤더 이름으로 나누지 않는다.
- 등록된 근거가 있는 실패만 자동으로 `FAILED`, 등록된 근거가 있는 체인에서 빠짐만 자동으로 `DROPPED`. 체인에 나가기 전 실패는 해시 없이 `FAILED`가 된다.
- 보류: 목록에 없는 상태, 뜻이 미등록인 실패, 확정인데 해시 없음, 해시가 바뀜, 이벤트 시각을 정할 수 없음.
- 이벤트 시각은 벤더 시각이다. provider가 등록된 대체 시각(BCM이 읽은 시각 등)을 주면 그것을 쓴다.
  - Dfns의 체인 전 실패는 벤더가 실패 시각을 주지 않아 BCM이 그 실패를 읽은 시각을 쓴다(다시 읽는 간격만큼 늦을 수 있음).
  - 벤더가 생성 요청을 거절해 실패한 `FAILED`는 BCM이 거절 응답을 받은 시각이다.
- 실패·빠짐은 시도 사슬 전체로 판정한다(열린 시도가 남아 있으면 실패로 정하지 않음).
- 확정은 원장 쓰기·아웃박스와 한 트랜잭션이다. 내부 이동은 이동마다 보낸 주소 −, 받은 주소 + 두 줄.
- 보류된 송금을 다시 조회해 확정·실패·빠짐을 보면 보류를 풀고 같은 트랜잭션에서 반영한다. 판단 불가면 보류 그대로다.
- 보류 중 진행 중 응답은 상태·이벤트를 바꾸지 않는다. 처음 본 해시는 시도에 남긴다.
- 반영은 송금 행을 잠그고 한다.

## 6. 벤더에 생겼는지 모름 — 벤더 송금 조회

```mermaid
sequenceDiagram
  autonumber
  participant U as transfer.usecase
  participant D as DB
  participant P as provider-transfer
  participant V as 벤더

  alt 정지 중 · 찾기가 다시 보내기인 벤더
    rect rgba(210, 153, 34, 0.20)
    U->>D: 찾지 않고 그대로 — 확인 간격(보류면 보류 확인 간격) 뒤 다시
    end
  else 그 밖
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
      U->>D: 그대로 — 5초부터 두 배씩(429면 Retry-After 이상, 5분 끝까지만) 다시
      end
    else 없음·다른 4xx · 5분 넘음
      rect rgba(218, 54, 51, 0.18)
      U->>D: 보류(UNKNOWN_OUTCOME)
      end
    end
  end
```

- 제출 응답이 없거나 근거 없이 거절되면(4절) 새로 만들지 않고 벤더 송금 조회만 한다. 그동안 상태는 그대로이고 이벤트도 없다.
- 보류(`UNKNOWN_OUTCOME`) 뒤에도 보류 확인 간격마다 이 절을 되풀이한다. 찾기가 다시 보내기인 벤더에서는 보류 중 찾기로 처음 제출이 늦게 만들어질 수 있다.
- 정지 중에는 찾기가 다시 보내기인 벤더(Dfns·로컬)의 찾기를 하지 않는다. 송금은 그대로 두고 다음 확인 때 다시 보며, 정지가 풀리면 이어 간다. 찾기가 순수 조회인 벤더(Fireblocks)는 정지와 상관없이 찾는다. 이 차이는 벤더 포트가 알린다(바뀜(사용자 2026-12-12)).
- 정지 확인은 찾기 직전 한 문장: 내 토큰이고 정지 행을 `FOR SHARE`로 읽어 정지 아님(10.8절). 정지가 먼저 커밋되면 찾지 않는다.
- Fireblocks: 벤더 요청 키로 조회한다. 같은 벤더 요청 키로 다시 보내지 않는다(400 code 1438, FB-TX-06).
- Dfns: 저장한 요청을 같은 벤더 요청 키로 다시 보내 조회한다. 이미 있으면 기존 송금을 돌려주고 두 번째 송금을 만들지 않는다(DFNS-ANS-30·DFNS-ANS-31). 같은 요청에 409면 그 키에 다른 요청이 있는 것이라 없음이다.
- 조회됨은 응답 칸으로 정한다: 벤더 송금의 벤더 요청 키·네트워크·자산(토큰 계약)·보낸 지갑·받는 주소·금액이 시도와 모두 같은 하나. 하나라도 다르면 채택하지 않고 보류한다. HTTP 상태 코드로 새로 만듦·기존을 가리지 않는다(DFNS-SDK-06).
- 다시 보내기는 벤더가 벤더 요청 키를 영구 멱등으로 보장할 때만 한다(4절 "제출 기록 뒤에는 다시 보내지 않는다"의 예외).
- 정지 중에는 5분 창의 보류도 하지 않는다(정지가 풀린 뒤 첫 찾기에서 판단).
- 5분은 배포 설정이다.

## 7. 입금 처리에서 송금 쪽으로 넘기는 일

**송금 재확인 요청** — 입금 처리가 웹훅에서 송금 관련 알림을 만났을 때

```mermaid
sequenceDiagram
  autonumber
  participant W as bcm-relay(deposit)
  participant U as transfer.usecase
  participant D as DB

  W->>U: 송금 재확인 요청(벤더 id)
  alt 종결 아님 · lease_tkn 비어 있음
    rect rgba(46, 160, 67, 0.18)
    U->>D: next_run_dttm = 지금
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
  participant U as transfer.usecase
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
    U-->>W: 없음 — 입금 처리가 입금 쪽 보류 INTERNAL_RECEIPT(deposit.md 3.6절)
    end
  end
```

- 입금은 만들지 않는다. 블록·레그·금액은 대조하지 않고 도착 관찰도 저장하지 않는다.
- transfer는 입금 표에 쓰지 않는다. 보류 `INTERNAL_RECEIPT`는 '없음'을 받은 입금 처리가 남긴다.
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
- 그 제출 응답을 잃어 찾기가 필요해지면, 찾기가 다시 보내기인 벤더는 정지가 풀릴 때까지 찾지 않는다(6절). 그 송금은 이미 나갔어도 정지가 풀릴 때까지 `REQUESTED`로 남고 이벤트·원장 반영이 없다.
- 정지 전에 찾기 확인을 마친 찾기 한 번은 정지 뒤에도 나갈 수 있다(벤더 호출 시간 한도 안).
- 정지가 풀리면 `REQUESTED` 송금은 이어서 제출된다.

## 9. 조회 — 벤더 안 부름

| API | 읽는 것 | 언제 쓰나 |
|---|---|---|
| `GET /transactions/external/{externalTxId}` | 송금 표 | 송금 하나 조회 — 지금 상태 확인(부르는 때는 CORE가 정함), 송금 요청 응답을 못 받았을 때 그 키로 송금이 만들어졌는지 확인(같은 키 재요청도 202·같은 `bcTxId`) |
| `GET /transactions?tid=` | 송금 표 | 그 `tid`의 출금·내부 이동 모두와 상태 확인(`bcTxId` 순, 페이지 없이 한 응답에 모두, 없으면 빈 목록) |
| `GET /admin/transactions`<br>`GET /admin/transactions/{bcTxId}` | 송금·시도 표(운영 — 시도 포함) | 목록: 보류·오래 진행 중인 송금 찾기. 단건: 시도(`attempts`)까지 보는 운영 조회 |
| `GET /admin/transfer-halt` | 정지 행 | 정지 켜기·끄기 전에 `version` 읽기(8절) |

- `GET /admin/transactions`의 커서는 `bcTxId` 순이다. `bcTxId` 순서와 커밋 순서가 다를 수 있어, 커서로 이어 받으면 늦게 커밋된 송금이나 뒤늦게 조건에 맞게 된 송금이 지나간 커서 앞에 생길 수 있다. 빠짐없이 보려면 같은 조건으로 처음부터 다시 읽는다.

## 10. 표 설계 (확정 — 사용자 2026-12-12)

범위: 송금 표 일곱(송금·이동·시도·벤더 응답·상태 기록·정지·정지 이력)과 출금 주소 배정 표 하나(account가 가짐). 아웃박스·발행 작업 표는 common이 가진다(events.md 5절).

- 이름·길이·코드 값·권한·시간대 규칙은 account.md 5절 머리와 같다 — 전신식 약어(`_m` 지금 값, `_l` 쌓이는 기록), 감사 칼럼 없음, 함수·트리거 없음, 값이 늘 수 있는 코드는 CHECK 없이 앱이 검사, DB 세션 시간대 UTC.
- 금액 칼럼(`amt`)은 `NUMERIC`(정밀도·자릿수 지정 없음)이고 실제 값(예 `12.75`)이다(ledger.md 4절과 같음). 자릿수는 접수 때 카탈로그 자릿수로 검사한다.
- 이 절의 표는 행을 지우지 않는다. FK는 모두 `ON DELETE RESTRICT`, FK 칼럼에는 인덱스(PK·UNIQUE의 왼쪽이면 따로 두지 않음). 예외: 송금의 보내는 주소 FK에는 열린 송금만 담는 부분 인덱스(10.10절 결정 9).
- 종결 상태는 `FINALIZED`·`FAILED`·`DROPPED` 셋이고 늘지 않는다. 이 셋은 CHECK·부분 인덱스 조건에 쓴다. '열린 송금' = 종결이 아닌 송금(보류 포함).
- 칼럼 표의 "없으면" 칸 = 그 칼럼이 없으면 지금 무엇이 잘못되나.
- 집금·가스 송금은 이 표들을 같이 쓴다(sweep.md 9절 10번). 집금에만 필요한 칸·표는 집금을 만들 때 더한다 — 모양은 10.9절.
- 예 값은 account.md 5절 예와 이어진다. 출금 Pool 계정 `acc_01k71v3zt0fh6sn2sz5regrjtt`와 그 주소 둘(`0x5a5a…`·`5Hq3…`)은 이 절 예에서 더한 값이다. id·해시·벤더 id는 모양만 맞춘 가짜 값이다.

```mermaid
erDiagram
  bcm_acnt_addr_m ||--o{ bcm_trf_m : "보내는 주소의 송금"
  bcm_trf_m ||--|{ bcm_trf_leg_l : "송금의 이동"
  bcm_trf_m ||--o{ bcm_trf_atmp_m : "송금의 벤더 시도"
  bcm_trf_atmp_m ||--o{ bcm_trf_rsp_l : "시도의 벤더 응답"
  bcm_trf_m ||--o{ bcm_trf_trns_l : "송금의 상태 기록"
  bcm_acnt_addr_m ||--o| bcm_addr_asgn_m : "출금 Pool 주소의 마지막 배정"
```

- 계정 주소(`bcm_acnt_addr_m`)는 account 표다(account.md 5.9절). 정지 행·정지 이력(`bcm_trf_hlt_m`·`bcm_trf_hlt_l`)은 다른 표와 잇지 않는다.

시퀀스: 이름 붙은 시퀀스 없음 — identity는 응답 번호(`bcm_trf_rsp_l.rsp_id`)·상태 기록 번호(`bcm_trf_trns_l.trns_id`) 둘.

기능별 표 — 그 기능이 읽거나 쓰는 표

| 기능 | 표 |
|---|---|
| 출금 접수 | `bcm_trf_m`<br>`bcm_trf_leg_l`<br>`bcm_trf_hlt_m`<br>`bcm_addr_asgn_m`<br>`bcm_acnt_m`<br>`bcm_acnt_ast_m`<br>`bcm_acnt_addr_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_addr_bal_m` |
| 내부 이동 접수 | `bcm_trf_m`<br>`bcm_trf_leg_l`<br>`bcm_trf_hlt_m`<br>`bcm_acnt_m`<br>`bcm_acnt_ast_m`<br>`bcm_acnt_addr_m`<br>`bcm_ntwk_rsrc_m` |
| 송금 선점 | `bcm_trf_m`<br>`bcm_trf_hlt_m` |
| 제출 | `bcm_trf_m`<br>`bcm_trf_leg_l`<br>`bcm_addr_bal_m`<br>`bcm_acnt_addr_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_trf_atmp_m`<br>`bcm_trf_hlt_m`<br>`bcm_trf_rsp_l`<br>`bcm_trf_trns_l`<br>`bcm_evnt_otbx_l` |
| 상태 확인 | `bcm_trf_atmp_m`<br>`bcm_trf_rsp_l`<br>`bcm_trf_m`<br>`bcm_trf_trns_l`<br>`bcm_evnt_otbx_l`<br>`bcm_trf_leg_l`<br>`bcm_addr_bal_m`<br>`bcm_addr_bal_l` |
| 벤더 송금 조회 | `bcm_trf_atmp_m`<br>`bcm_trf_rsp_l`<br>`bcm_trf_leg_l`<br>`bcm_trf_m`<br>`bcm_trf_trns_l` |
| 송금 재확인 요청 | `bcm_trf_atmp_m`<br>`bcm_trf_m` |
| 내부 이동 도착 확인 | `bcm_trf_atmp_m`<br>`bcm_trf_m`<br>`bcm_trf_leg_l` |
| 비상 정지 | `bcm_trf_hlt_m`<br>`bcm_trf_hlt_l` |
| 송금 조회(DAW-CORE) | `bcm_trf_m`<br>`bcm_trf_leg_l`<br>`bcm_trf_atmp_m`<br>`bcm_acnt_addr_m`<br>`bcm_acnt_m` |

흐름 — 기능마다 무엇·왜와 덩어리. 동작 줄의 꼴은 account.md 5절 '흐름'과 같다. 아웃박스 쓰기의 순번 규칙은 events.md 5절, 원장 쓰기는 ledger.md 4절.

출금 접수 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 출금 요청을 받아 출금 Pool에서 보내는 주소를 고르고 송금 한 건(`REQUESTED`)을 남기는 일
- 왜: 같은 요청이 두 번 와도 송금이 하나만 생기고, 막히지 않고 잔고 되는 Pool 주소를 돌아가며 쓰게

① 같은 키 확인 — 1절
- **같은 키 읽기:** 요청의 `externalTxId`로 이미 받은 송금을 읽어 내용을 비교한다
  - 조회 `bcm_trf_m` — ext_tx_id(UNIQUE) → 송금 행(없으면 새 키)
  - 조회 `bcm_trf_leg_l` — 그 송금의 이동 → 자산·금액·받는 주소(같은 내용이면 202 기존 bcTxId, 다르면 409)

② 보내는 주소 고르기·받는 곳 확인 — 1절
- **후보 주소 읽기:** 그 (네트워크, 자산)이 매핑된 출금용 계정의 그 네트워크 주소와 벤더 지갑을 읽는다
  - 조회 `bcm_acnt_m` — 용도 `BANK_WITHDRAWAL_POOL` → 출금용 계정 id
  - 조회 `bcm_acnt_ast_m` — (계정, 네트워크, 자산)의 map_stcd = MAPPED → 매핑된 계정
  - 조회 `bcm_acnt_addr_m` — (계정, 네트워크) → 주소·출처 재고
  - 조회 `bcm_ntwk_rsrc_m` — (재고, 네트워크) → 벤더 지갑(없으면 후보 아님 — 후보가 없으면 400 SOURCE_NOT_ALLOWED)
- **막힌 주소·잔고 거르기:** 후보 주소마다 열린 송금과 원장 잔고를 본다(잠그지 않음)
  - 조회 `bcm_trf_m` — 그 네트워크·후보 주소의 열린 송금(부분 인덱스) → 막힌 주소(벤더에 생겼는지 모름·보류·막힘 기준 넘음)
  - 조회 `bcm_addr_bal_m` — (네트워크, 주소, 자산) → 잔고(행이 없으면 0)
- **받는 곳 확인:** 받는 주소가 그 네트워크의 BCM 주소인지 본다
  - 조회 `bcm_acnt_addr_m` — (네트워크, 받는 주소) UNIQUE → 있으면 400 DESTINATION_NOT_ALLOWED
  - 조회 `bcm_ntwk_rsrc_m` — (네트워크, 받는 주소) UNIQUE(재고 기본 주소, 버린 재고 포함) → 있으면 400 DESTINATION_NOT_ALLOWED
- **배정:** 받는 곳 확인 뒤, 남은 주소 중 마지막 배정 시각이 가장 오래된 하나를 조건부로 배정한다(배정 이력 없음이 먼저, 남은 주소가 없으면 Pool 주소 전체에서 고르고 경보)
  - 조회 `bcm_addr_asgn_m` — 후보 주소들의 last_asgn_dttm → 맨 앞 하나와 그 값(행 없음 = 이력 없음)
  - 저장 `bcm_addr_asgn_m` — INSERT … ON CONFLICT (ntwk_cd, wllt_addr) DO UPDATE SET last_asgn_dttm = now() WHERE 대상 행의 last_asgn_dttm(표 이름을 붙여 씀 — excluded와 겹침) IS NOT DISTINCT FROM 읽은 값(이력 없음이면 NULL) → 1행(배정) / 0행(그사이 다른 접수가 배정 — 충돌 행 잠금이 남으므로 트랜잭션을 되돌리고 새 트랜잭션에서 배정부터 다시)

③ 저장 — 1절
- **송금 저장:** 정지가 아닐 때만 송금 행과 이동 행을 넣는다(배정과 한 트랜잭션)
  - 저장 `bcm_trf_m` — INSERT … SELECT … WHERE 정지 아님 ON CONFLICT (ext_tx_id) DO NOTHING — trf_stcd REQUESTED, next_run_dttm now(), frst_reg_dttm·stts_chng_dttm now() → 1행(저장) / 0행
  - 조회 `bcm_trf_hlt_m` — 같은 문장에서 정지 행을 FOR SHARE로 → 정지 중이면 0행
  - 저장 `bcm_trf_leg_l` — 1행일 때 (trf_id, 0, 자산, 금액, 받는 주소)
  - 커밋 — 0행이면 되돌림(배정도 취소 — 같은 키·정지일 때뿐), 새 트랜잭션에서 같은 키를 다시 읽어 202·409, 없으면 503

내부 이동 접수 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 내부 이동 요청 하나를 송금 한 건(`REQUESTED`)과 이동들로 남기는 일
- 왜: 요청 하나 = 송금 한 건 = `bcTxId` 하나로, 같은 요청이 두 번 와도 하나만 생기게

① 같은 키 확인 — 2절
- **같은 키 읽기:** 출금 접수와 같다
  - 조회 `bcm_trf_m` — ext_tx_id(UNIQUE) → 송금 행(없으면 새 키)
  - 조회 `bcm_trf_leg_l` — 그 송금의 이동들(leg_no 순) → 내용 비교(받는 계정은 받는 주소의 계정으로)

② 계정·주소 확인 — 2절
- **보내는·받는 계정 읽기:** 보내는 계정과 이동마다 받는 계정의 그 네트워크 주소·매핑을 읽는다
  - 조회 `bcm_acnt_m` — 계정 있음 → 없으면 400
  - 조회 `bcm_acnt_addr_m` — (계정, 네트워크) → 주소·출처 재고(없으면 400)
  - 조회 `bcm_acnt_ast_m` — 이동마다 (계정, 네트워크, 자산)의 MAPPED → 아니면 400
  - 조회 `bcm_ntwk_rsrc_m` — 보내는 주소의 (재고, 네트워크) → 벤더 지갑(없으면 400 SOURCE_NOT_ALLOWED)

③ 저장 — 2절
- **송금 저장:** 출금 접수와 같고 이동을 요청의 legs 순서대로 넣는다
  - 저장 `bcm_trf_m` — 출금 접수와 같은 문장(보내는 주소 = 보내는 계정의 그 네트워크 주소) → 1행 / 0행
  - 조회 `bcm_trf_hlt_m` — 같은 문장에서 FOR SHARE → 정지 중이면 0행
  - 저장 `bcm_trf_leg_l` — 이동마다 (trf_id, legs 위치, 자산, 금액, 받는 계정의 그 네트워크 주소)
  - 커밋 — 0행이면 되돌림, 새 트랜잭션에서 다시 읽어 202·409, 없으면 503

송금 선점 — `bcm-executor`, 주기마다
- 무엇: 다음 실행 시각이 지난 열린 송금 하나에 내 토큰을 쓰고, 처리 뒤 토큰을 비우는 일
- 왜: 여러 executor가 같은 송금을 함께 처리해 두 번 보내지 않게

① 선점 — 3절
- **하나 고르기:** 다음 실행 시각이 지난 열린 송금 중 가장 이른 하나에 내 토큰을 쓴다
  - 조회 `bcm_trf_hlt_m` — 정지 값 → 정지 중이면 제출 기록 없는 REQUESTED는 빼고 고름
  - 저장 `bcm_trf_m` — lease_tkn = 새 값, next_run_dttm = now() + 5분 WHERE trf_id = (열림 AND next_run_dttm ≤ now() ORDER BY next_run_dttm LIMIT 1 FOR UPDATE SKIP LOCKED) → 선점한 행(없으면 끝)
  - 커밋

② 해제 — 3절
- **해제·다음 실행:** 처리 뒤 내 토큰일 때만 토큰을 비우고 다음 실행 시각을 정한다
  - 저장 `bcm_trf_m` — lease_tkn = NULL, next_run_dttm = 다음 실행(종결이면 그대로 NULL) WHERE lease_tkn = 내 토큰 → 0행이면 아무것도 안 함
  - 커밋

제출 — `bcm-executor`, 선점한 새 `REQUESTED`
- 무엇: 시도와 제출 기록을 커밋한 뒤 벤더에 송금을 만들고 결과를 반영하는 일
- 왜: 제출 기록 하나로 한 executor만 보내고, 보낸 요청을 그대로 남겨 벤더에 생겼는지 모를 때 같은 요청으로 찾게

① 잔고 확인 — 4절
- **출금 잔고 확인:** 출금이면 보내는 주소의 그 자산 원장 잔고를 본다(내부 이동은 보지 않음)
  - 조회 `bcm_trf_leg_l` — 이동 → 자산·금액·받는 주소
  - 조회 `bcm_addr_bal_m` — (네트워크, 보내는 주소, 자산) → 잔고 < 금액이면 보내지 않음(REQUESTED 그대로·경보, 잔고 확인 간격 뒤 다시)

② 시도·제출 기록 — 4절
- **서명 경로 읽기:** 보내는 주소에서 벤더 지갑을 찾는다
  - 조회 `bcm_acnt_addr_m` — (네트워크, 보내는 주소) → 출처 재고
  - 조회 `bcm_ntwk_rsrc_m` — (재고, 네트워크) → 벤더 지갑 id
- **시도·제출 기록:** 시도 행과 제출 기록을 한 트랜잭션에 커밋한다
  - 저장 `bcm_trf_m` — sbmt_dttm = now() WHERE lease_tkn = 내 토큰 AND trf_stcd = REQUESTED AND sbmt_dttm IS NULL AND 정지 아님 → 0행이면 되돌림(보내지 않음)
  - 조회 `bcm_trf_hlt_m` — 같은 문장에서 FOR SHARE → 정지 중이면 0행
  - 저장 `bcm_trf_atmp_m` — (trf_id, 1, 보낼 요청 본문 — 벤더 요청 키 trf_id-a1 포함, now())
  - 커밋

③ 보내기·반영 — 4절
- **보내기·응답 기록:** 저장한 요청 본문 그대로 벤더에 송금을 만들고(트랜잭션 밖) 받은 응답을 그대로 남긴다(선점과 상관없이)
  - 벤더 — 송금 생성 → 만들어짐 / 실패(근거 있음) / 거절(근거 없음) / 응답 없음
  - 저장 `bcm_trf_rsp_l` — (trf_id, 1, SUBMIT, HTTP 상태, 원문, now()) — 응답이 없으면 행 없음
  - 커밋
- **결과 반영:** 내 토큰일 때만 한 트랜잭션에 반영한다
  - 저장 `bcm_trf_m` — 만들어짐 SUBMITTED / 실패 FAILED·fail_rsn_cd(정하지 못하면 NULL)·stts_chng_dttm·next_run_dttm NULL WHERE lease_tkn = 내 토큰 → 0행이면 되돌림(아무것도 안 바꿈). 모름은 바꾸지 않음
  - 저장 `bcm_trf_atmp_m` — 만들어짐이면 vndr_trf_id·vndr_stcd
  - 저장 `bcm_trf_trns_l` — 바뀌었으면 바뀐 뒤 상태·보류 한 줄
  - 저장 `bcm_evnt_otbx_l` — FAILED면 이벤트 한 행(순번은 events.md 5절)
  - 커밋

상태 확인 — `bcm-executor`, 선점한 제출됨·체인에 나감·보류
- 무엇: 벤더 송금 상태를 읽어 송금 상태·이벤트·원장에 반영하는 일
- 왜: 벤더 종결로만 송금이 끝나고, 확정 금액만 원장에 들어가게

① 조회 — 5절
- **벤더 조회:** 시도의 벤더 id로 송금을 읽는다
  - 조회 `bcm_trf_atmp_m` — 시도의 vndr_trf_id·vndr_stcd·tx_hash
  - 벤더 — 벤더 id로 송금 조회 → 벤더 상태(진행 중·전파됨·블록 포함·확정·실패·빠짐·다시 확인·판단 불가)
- **응답 기록:** 벤더 상태나 판단이 앞 응답과 다를 때만 남긴다
  - 저장 `bcm_trf_rsp_l` — (trf_id, 시도, STATUS, HTTP 상태, 원문, now()) — 벤더 상태·판단이 같으면 넣지 않음
  - 커밋

② 반영 — 5절
- **상태 바꾸기:** 내 토큰일 때만 한 트랜잭션에 송금·시도·기록·이벤트·원장을 함께 바꾼다
  - 저장 `bcm_trf_m` — 새 trf_stcd·stts_chng_dttm(조회 status가 바뀔 때)·보류 풀기(hold_rsn_cd·held_dttm NULL) 또는 보류(이미 보류면 바꾸지 않음), 종결이면 fail_rsn_cd·next_run_dttm NULL WHERE lease_tkn = 내 토큰 AND 열림 → 0행이면 되돌림
  - 저장 `bcm_trf_atmp_m` — vndr_stcd, 처음 본 tx_hash(앞서 본 해시와 다르면 바꾸지 않고 보류 TX_HASH_CHANGED)
  - 저장 `bcm_trf_trns_l` — 바뀌었으면 바뀐 뒤 상태·보류 한 줄
  - 저장 `bcm_evnt_otbx_l` — 못 본 앞 단계부터 순번대로(BROADCAST·CONFIRMED·FINALIZED 등)
  - 조회 `bcm_trf_leg_l` — 확정이면 이동 → 원장 줄(출금 보낸 주소 −, 내부 이동은 이동마다 보낸 주소 −·받은 주소 +)
  - 저장 `bcm_addr_bal_m` — 확정이면 원장 쓰기(ledger, 트랜잭션 끝에 한 번)
  - 저장 `bcm_addr_bal_l` — 확정이면 원장 줄
  - 커밋

벤더 송금 조회 — `bcm-executor`, 선점한 벤더에 생겼는지 모르는 송금
- 무엇: 제출 응답이 없거나 근거 없이 거절된 송금을 같은 벤더 요청 키로 찾는 일
- 왜: 벤더에 생겼는지 모를 때 새로 만들지 않고 찾아서, 돈이 두 번 나가지 않게

① 조회 — 6절
- **요청 대조:** 지금 만든 요청이 저장한 요청과 다르면 찾지 않고 보류(`REQUEST_CHANGED`)
- **벤더에서 찾기:** 저장한 시도로 벤더 송금을 찾는다
  - 조회 `bcm_trf_atmp_m` — 시도 번호(벤더 요청 키 trf_id-a1)·req_body
  - 벤더 — Fireblocks는 벤더 요청 키로 조회, Dfns는 저장한 요청을 같은 키로 다시 보냄 → 조회됨 / 없음 / 잠시 불가
- **응답 기록:** 받은 응답을 남긴다
  - 저장 `bcm_trf_rsp_l` — (trf_id, 1, FIND, HTTP 상태, 원문, now())
  - 커밋

② 반영 — 6절
- **채택·보류:** 응답 칸을 시도와 대조해 반영한다(내 토큰일 때만)
  - 조회 `bcm_trf_leg_l` — 자산·금액·받는 주소(응답 칸 대조)
  - 저장 `bcm_trf_m` — 조회됨 SUBMITTED(보류였으면 풀기) / 없음·5분 넘음 hold_rsn_cd UNKNOWN_OUTCOME·held_dttm(이미 보류면 바꾸지 않음) WHERE lease_tkn = 내 토큰 → 0행이면 되돌림. 잠시 불가는 바꾸지 않음(해제 때 백오프 — 다음 간격은 sbmt_dttm부터 지난 시간으로 계산하고 5분 끝까지만, 칼럼 없음, 보류 중이면 보류 확인 간격)
  - 저장 `bcm_trf_atmp_m` — 조회됨이면 vndr_trf_id·vndr_stcd
  - 저장 `bcm_trf_trns_l` — 바뀌었으면 바뀐 뒤 상태·보류 한 줄
  - 커밋

송금 재확인 요청 — `bcm-relay`, 입금 처리가 웹훅에서 송금 관련 알림을 만났을 때
- 무엇: 그 벤더 id 송금의 다음 실행 시각을 지금으로 당기는 일
- 왜: 웹훅을 받으면 상태 확인 간격을 기다리지 않고 곧 확인하게(웹훅 본문으로는 판정하지 않음)

① 당기기 — 7절
- **다음 실행 당기기:** 선점 중이 아니고 열린 송금만 바꾼다
  - 조회 `bcm_trf_atmp_m` — vndr_trf_id(부분 UNIQUE) → trf_id(없으면 끝)
  - 저장 `bcm_trf_m` — next_run_dttm = now() WHERE trf_id AND 열림 AND lease_tkn IS NULL → 0행이면 아무것도 안 함

내부 이동 도착 확인 — `bcm-relay`, 입금 처리가 보낸·받는 주소가 모두 BCM인 이동을 만났을 때
- 무엇: 그 이동이 BCM이 낸 내부 이동인지 찾아 송금 재확인 요청을 하거나 '없음'을 돌려주는 일
- 왜: BCM 주소 사이 이동이 기록 없이 지나가지 않게

① 찾기 — 7절
- 한 문장(같은 스냅샷)으로 아래 둘을 함께 본다.
- **txHash로 찾기:** 그 txHash의 내부 이동이 있으면 끝
  - 조회 `bcm_trf_atmp_m` — tx_hash(인덱스) → trf_id들
  - 조회 `bcm_trf_m` — 그 송금이 그 네트워크의 내부 이동인지 → 있으면 아무것도 안 함
- **열린 내부 이동 찾기:** 같은 보낸 주소·받는 주소·자산의 열린 내부 이동에 송금 재확인 요청
  - 조회 `bcm_trf_m` — (네트워크, 보낸 주소)의 열린 내부 이동(부분 인덱스)
  - 조회 `bcm_trf_leg_l` — 그 송금들의 (받는 주소, 자산) 이동 → 있으면 그 송금, 없으면 '없음'(입금 처리가 보류 INTERNAL_RECEIPT — deposit.md 3.6절)
  - 저장 `bcm_trf_m` — 찾은 송금에 송금 재확인 요청과 같은 조건부 UPDATE

비상 정지 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 정지 값을 버전 비교로 바꾸고 이력을 남기는 일
- 왜: 새 송금 접수와 제출을 멈추고, 누가 언제 왜 바꿨는지 남게

① 읽기 — 8절
- **정지 읽기:** 지금 값과 최근 이력
  - 조회 `bcm_trf_hlt_m` — 지금 값·버전
  - 조회 `bcm_trf_hlt_l` — 최근 20개(ver_no 내림차순)

② 바꾸기 — 8절
- **정지 바꾸기:** 읽은 버전이 그대로이고 값이 다를 때만 바꾼다
  - 저장 `bcm_trf_hlt_m` — hlt_yn = 새 값, ver_no = ver_no + 1 WHERE ver_no = 요청 version AND hlt_yn <> 새 값 → 1행 / 0행(다시 읽어 버전이 다르면 409, 같으면 이미 그 값 200)
  - 저장 `bcm_trf_hlt_l` — 1행일 때 (새 버전, 새 값, operator, reason, now())
  - 커밋

송금 조회(DAW-CORE) — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: `externalTxId`나 `tid`로 출금·내부 이동을 읽어 돌려주는 일
- 왜: CORE가 송금 상태와 요청 응답을 못 받은 송금을 확인하게(9절)

① 읽기 — 9절
- **송금 읽기:** 출금·내부 이동만(집금·가스 송금은 빼고)
  - 조회 `bcm_trf_m` — ext_tx_id(UNIQUE) 또는 tid(인덱스, trf_id 순) AND trf_typ_cd IN (WITHDRAWAL, INTERNAL_TRANSFER)
  - 조회 `bcm_trf_leg_l` — 이동(leg_no 순)
  - 조회 `bcm_trf_atmp_m` — 시도의 tx_hash → txHash(대체된 해시는 가속을 만들 때)
  - 조회 `bcm_acnt_addr_m` — 보내는·받는 주소의 계정 id(받는 주소가 BCM 주소가 아니면 null)
  - 조회 `bcm_acnt_m` — 계정 용도 → 풀(fromPool·toPool)

### 10.1 송금 — `bcm_trf_m`

목적: 송금 한 건의 지금 상태. 한 행 = 송금 하나(출금·내부 이동 요청 하나 = 체인 거래 하나 = `bcTxId` 하나).
이 표가 없으면: 같은 요청을 두 번 받아 돈이 두 번 나가는 것을 막지 못하고, 선점·제출 기록·상태를 둘 곳이 없다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `trf_id` | `VARCHAR(64)` | NOT NULL | 송금 id(`trf_` + 26자, 응답·이벤트의 `bcTxId`) — PK | CORE와 원장 내역이 송금을 가리킬 id가 없다 |
| `trf_typ_cd` | `VARCHAR(64)` | NOT NULL | 송금 종류 — 아래 표, 앱이 검사(DB CHECK 없음) | 응답·이벤트의 `type`·`kind`와 원장 사유를 가르지 못한다 |
| `ext_tx_id` | `VARCHAR(128)` | NOT NULL | DAW-CORE 멱등 키(`externalTxId`, 출금·내부 이동이 한 이름 공간) — UNIQUE | 같은 요청을 다시 받으면 송금이 하나 더 생겨 돈이 두 번 나간다 |
| `tid` | `VARCHAR(64)` | NOT NULL | DAW-CORE 거래 id(`tid`, 멱등 키 아님) | `GET /transactions?tid=`와 이벤트에 실을 값이 없다 |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — FK `bcm_acnt_addr_m` | 어느 체인의 송금인지 모른다 |
| `src_addr` | `VARCHAR(128)` | NOT NULL | 보내는 주소 — FK `bcm_acnt_addr_m`, 정규형(EVM 소문자) | 서명할 지갑·원장에서 뺄 주소·막힌 주소를 모른다 |
| `trf_stcd` | `VARCHAR(64)` | NOT NULL | 내부 상태 — 아래 표, 앱이 검사(DB CHECK 없음) | 다음에 할 일(제출·상태 확인·끝)과 조회 `status`를 모른다 |
| `fail_rsn_cd` | `VARCHAR(64)` | NULL | 실패 사유(`failureReason`) — `FAILED`·`DROPPED`일 때만(`DROPPED`는 늘 `DROPPED_BY_CHAIN`, `FAILED`는 정하지 못하면 NULL), 앱이 검사 | CORE가 실패 원인을 받지 못한다 |
| `hold_rsn_cd` | `VARCHAR(64)` | NULL | 보류 사유(`holdReason`) — 보류 중일 때만, 값은 vendor-error-handling.md, 앱이 검사 | 판단할 수 없어 멈춘 송금을 운영이 찾지 못하고, 막힌 주소를 가리지 못한다 |
| `held_dttm` | `TIMESTAMPTZ` | NULL | 보류된 시각(UTC, `heldAt`) | 오래된 보류를 고르지 못한다 |
| `sbmt_dttm` | `TIMESTAMPTZ` | NULL | 제출 기록 시각(UTC) — 값이 있으면 제출 기록 있음 | 한 executor만 보내게 막지 못하고, 정지 중에 이어 갈 송금·다시 보내면 안 되는 송금·벤더에 생겼는지 모름 5분의 기준을 모른다 |
| `lease_tkn` | `VARCHAR(64)` | NULL | 선점 토큰(처리 중인 executor) | 두 executor가 같은 송금을 함께 바꾼다 |
| `next_run_dttm` | `TIMESTAMPTZ` | NULL | 다음 실행 시각(UTC) — 종결이면 NULL, 선점 중이면 선점 만료 | 무엇을 언제 다시 볼지, 선점이 언제 풀리는지 모른다 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 접수 시각(UTC, `createdAt`) | 막힘 기준(접수 뒤 경과)과 `createdAt`을 모른다 |
| `stts_chng_dttm` | `TIMESTAMPTZ` | NOT NULL | 조회 `status`가 지금 값이 된 시각(UTC, `statusChangedAt` — 보류로는 바뀌지 않음) | 응답의 `statusChangedAt`을 채우지 못한다 |

송금 종류(`trf_typ_cd`):

| 값 | 뜻 |
|---|---|
| `WITHDRAWAL` | 출금 — 이동 하나, 받는 주소는 바깥 주소 |
| `INTERNAL_TRANSFER` | 내부 이동 — 이동 1~10개, 받는 주소는 계정 주소 |

내부 상태(`trf_stcd`):

| 값 | 뜻 |
|---|---|
| `REQUESTED` | 접수 — 제출 기록 없음, 또는 제출 기록 뒤 벤더에 생겼는지 모름 |
| `SUBMITTED` | 벤더 접수 |
| `BROADCAST` | 전파됨(블록 전) |
| `INCLUDED` | 블록 포함 |
| `FINALIZED` | 확정 — 종결 |
| `FAILED` | 근거 있는 실패 — 종결 |
| `DROPPED` | 체인에 기록 없이 빠짐 — 종결 |

- PK `trf_id`.
- UNIQUE `(ext_tx_id)` — 같은 키 접수는 하나(`ON CONFLICT (ext_tx_id) DO NOTHING`).
- FK `(ntwk_cd, src_addr)` → `bcm_acnt_addr_m` UNIQUE `(ntwk_cd, wllt_addr)` — BCM 계정 주소에서만 보낸다. 인덱스는 아래 열린 송금 부분 인덱스(결정 9).
- CHECK `(trf_stcd IN ('FINALIZED', 'FAILED', 'DROPPED')) = (next_run_dttm IS NULL)` — 종결이면 다음 실행 없음, 열려 있으면(보류 포함) 늘 있음.
- CHECK `fail_rsn_cd IS NULL OR trf_stcd IN ('FAILED', 'DROPPED')` — 실패 사유는 실패·빠짐에만.
- CHECK `trf_stcd <> 'DROPPED' OR fail_rsn_cd IS NOT NULL` — 빠짐은 사유가 늘 있다(`FAILED`는 사유를 정하지 못하면 NULL — 계약 `failureReason` null).
- CHECK `(hold_rsn_cd IS NULL) = (held_dttm IS NULL)` — 보류 사유와 시각은 함께.
- CHECK `hold_rsn_cd IS NULL OR trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')` — 종결된 송금은 보류가 없다.
- CHECK `trf_stcd = 'REQUESTED' OR sbmt_dttm IS NOT NULL` — `REQUESTED` 밖은 제출 기록이 있다.
- 인덱스 `(tid, trf_id)` — `GET /transactions?tid=`(`bcTxId` 순).
- 부분 인덱스 `(ntwk_cd, src_addr) WHERE trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')` — 막힌 주소·열린 내부 이동 찾기.
- 부분 인덱스 `(next_run_dttm) WHERE trf_stcd NOT IN ('FINALIZED', 'FAILED', 'DROPPED')` — 선점.
- 권한: `bcm-api`에 SELECT·INSERT. `bcm-executor`에 SELECT와 `trf_stcd`·`fail_rsn_cd`·`hold_rsn_cd`·`held_dttm`·`sbmt_dttm`·`lease_tkn`·`next_run_dttm`·`stts_chng_dttm` UPDATE. `bcm-relay`에 SELECT와 `next_run_dttm` UPDATE(송금 재확인 요청). DELETE 없음.
- 쓰기 `bcm-api`·`bcm-executor`·`bcm-relay`. 읽기 같음.

예(출금 확정 하나, 내부 이동 전파됨 하나, 벤더에 생겼는지 모름으로 보류된 Solana 출금 하나)

| trf_id | trf_typ_cd | ext_tx_id | tid | ntwk_cd | src_addr | trf_stcd | fail_rsn_cd | hold_rsn_cd | held_dttm | sbmt_dttm | lease_tkn | next_run_dttm | frst_reg_dttm | stts_chng_dttm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `trf_01k7m1a2b3fh6sn2sz5regrjtt` | `WITHDRAWAL` | `wd-20261215-0001` | `tid-20261215-0001` | `ETHEREUM_SEPOLIA` | `0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a` | `FINALIZED` | NULL | NULL | NULL | 2026-12-15 01:00:05Z | NULL | NULL | 2026-12-15 01:00:01Z | 2026-12-15 01:03:10Z |
| `trf_01k7m3c4d5fh6sn2sz5regrjtt` | `INTERNAL_TRANSFER` | `it-20261215-0002` | `tid-20261215-0002` | `ETHEREUM_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | `BROADCAST` | NULL | NULL | NULL | 2026-12-15 02:00:04Z | NULL | 2026-12-15 02:01:30Z | 2026-12-15 02:00:02Z | 2026-12-15 02:00:30Z |
| `trf_01k7m5e6f7fh6sn2sz5regrjtt` | `WITHDRAWAL` | `wd-20261215-0003` | `tid-20261215-0003` | `SOLANA_DEVNET` | `5Hq3n8vJYxT7aB2cD4eF6gH8jK1mN3pQ5rS7tU9vW2xZ` | `REQUESTED` | NULL | `UNKNOWN_OUTCOME` | 2026-12-15 03:05:06Z | 2026-12-15 03:00:06Z | NULL | 2026-12-15 03:20:06Z | 2026-12-15 03:00:02Z | 2026-12-15 03:00:02Z |

- `0x5a5a…`·`5Hq3…`는 출금 Pool 계정의 Ethereum·Solana 주소, `0x8b1e…`는 옴니버스 계정의 주소다. 셋째 줄은 제출 응답이 없어 5분 동안 벤더 송금 조회를 하다 보류됐고, 보류 확인 간격(예 15분)마다 다시 조회한다.

이 표를 쓰는 규칙:

- 상태·보류·제출 기록·선점 해제는 모두 조건부 UPDATE 한 문장이고 바뀐 행 수로 판단한다(0행이면 그 트랜잭션을 되돌리거나 아무것도 하지 않음). 조건은 흐름의 동작 줄대로 — 선점 뒤 바꾸기는 `lease_tkn = 내 토큰`, 종결 쪽 바꾸기는 열림, 제출 기록은 `REQUESTED`·제출 기록 없음·정지 아님.
- 선점 만료는 `next_run_dttm`이다(선점 때 now() + 5분). 멈춘 executor의 송금은 그 시각이 지나면 다른 executor가 선점한다. `lease_tkn`은 그대로 남아 송금 재확인 요청이 건드리지 않는다.
- 종결은 바뀌지 않는다 — 종결 쪽으로 바꾸는 문장은 모두 '열림'을 조건에 둔다.
- 보류는 보류가 아닐 때만 쓴다 — 보류 중에 다시 판단 불가·없음을 봐도 `hold_rsn_cd`·`held_dttm`(처음 보류된 시각, `heldAt`)은 그대로이고 상태 기록도 넣지 않는다. 선점한 뒤 읽은 송금 행이 이미 보류면 보류 쓰기를 보내지 않는다(선점 중에는 나만 바꿈) — 반영 문장의 0행은 '선점 잃음' 하나의 뜻이다.
- 벤더에 생겼는지 모름 = `REQUESTED`이고 `sbmt_dttm`이 있는 송금(그 시도에 벤더 id 없음). 막힌 주소는 이것과 보류, 그리고 `SUBMITTED`·`BROADCAST`(블록 포함 전)·제출 기록 전 `REQUESTED` 중 `frst_reg_dttm`이 막힘 기준보다 오래된 송금이 있는 주소다.
- 접수는 송금 행·이동 행·배정 갱신을 한 트랜잭션에 넣는다. 정지 확인은 송금 INSERT 문장 안에서 정지 행을 `FOR SHARE`로 읽는다.

### 10.2 송금 이동 — `bcm_trf_leg_l`

목적: 송금의 이동들(이벤트·응답의 `legs`). 한 행 = 이동 하나.
이 표가 없으면: 내부 이동 묶음의 이동 1~10개를 둘 곳이 없고, 확정 때 원장 줄을 만들지 못한다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `trf_id` | `VARCHAR(64)` | NOT NULL | 송금 id — PK(1), FK `bcm_trf_m` | 어느 송금의 이동인지 모른다 |
| `leg_no` | `INTEGER` | NOT NULL | 이동 위치(0부터, 요청·이벤트 `legs` 순서, 원장 내역의 `leg_no`) — PK(2) | 이동 순서와 원장 줄을 가르지 못한다 |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 | 무엇을 보내는지 모른다 |
| `amt` | `NUMERIC` | NOT NULL | 금액 — 실제 값(끝자리 0을 뗀 값) | 얼마를 보내는지 모른다 |
| `rcv_addr` | `VARCHAR(128)` | NOT NULL | 받는 주소 — 정규형(EVM 소문자, Solana 받은 그대로). 내부 이동은 받는 계정의 그 네트워크 주소 | 어디로 보내는지, 도착 확인이 어느 이동인지 모른다 |

- PK `(trf_id, leg_no)`.
- FK `trf_id` → `bcm_trf_m`. PK 왼쪽이라 인덱스 따로 없음.
- CHECK `leg_no BETWEEN 0 AND 9` — 이동은 1~10개.
- CHECK `amt > 0`.
- CHECK `rcv_addr !~ '\s'` — 주소에 공백 없음.
- 받는 계정 칼럼은 없다 — 내부 이동의 받는 계정은 `rcv_addr`의 계정 주소(account.md 5.9절 UNIQUE `(ntwk_cd, wllt_addr)`)로 찾는다(결정 4).
- 쌓기만 — 송금 행과 같은 트랜잭션에 넣고 바꾸지 않는다.
- 권한: `bcm-api`에 SELECT·INSERT, `bcm-executor`·`bcm-relay`에 SELECT.
- 쓰기 `bcm-api`. 읽기 `bcm-api`·`bcm-executor`·`bcm-relay`.

예(위 송금 셋의 이동)

| trf_id | leg_no | tkn_smbl | amt | rcv_addr |
|---|---|---|---|---|
| `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 0 | `USDC` | `250` | `0x8ba1f109551bd432803012645ac136ddd64dba72` |
| `trf_01k7m3c4d5fh6sn2sz5regrjtt` | 0 | `USDC` | `40` | `0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a` |
| `trf_01k7m5e6f7fh6sn2sz5regrjtt` | 0 | `USDC` | `12.75` | `3vZ8kQ2mN5pR7tW9xY1aB4cD6eF8gH2jK4mN6pQ8rS1T` |

- 내부 이동은 옴니버스에서 출금 Pool 주소로 USDC 40을 채운다(이동 하나). 받는 계정은 `0x5a5a…`의 계정 주소에서 찾는다.

### 10.3 송금 시도 — `bcm_trf_atmp_m`

목적: 벤더에 보낸(보낼) 요청과 벤더 쪽 송금. 한 행 = 시도 하나(지금은 송금마다 시도 1).
이 표가 없으면: 벤더에 생겼는지 모를 때 같은 요청·같은 벤더 요청 키로 찾지 못하고, 벤더 id·txHash를 둘 곳이 없다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `trf_id` | `VARCHAR(64)` | NOT NULL | 송금 id — PK(1), FK `bcm_trf_m` | 어느 송금의 시도인지 모른다 |
| `atmp_no` | `INTEGER` | NOT NULL | 시도 번호(1부터, 벤더 요청 키 `<trf_id>-a<n>`의 n) — PK(2) | 벤더 요청 키를 만들지 못한다 |
| `req_body` | `BYTEA` | NOT NULL | 보낸(보낼) 요청 바이트 — 벤더 요청 키 포함, 다시 보내기·대조는 이것만 | 벤더에 생겼는지 모를 때 같은 요청으로 찾지 못하고, 저장한 요청과 다른 요청을 보내도 모른다 |
| `vndr_trf_id` | `VARCHAR(128)` | NULL | 벤더가 준 송금 id(Dfns 전송 id·Fireblocks 거래 id) | 상태 확인과 송금 재확인 요청이 벤더 송금을 찾지 못한다 |
| `vndr_stcd` | `VARCHAR(64)` | NULL | 벤더가 준 마지막 상태 값(그대로) | 상태 확인 응답을 바뀔 때만 남길 기준이 없다 |
| `tx_hash` | `VARCHAR(128)` | NULL | 체인 거래 해시(벤더 응답에서, 처음 본 값) | 이벤트·응답의 `txHash`, 내부 이동 도착 확인, 해시 바뀜 판단을 못 한다 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 시도를 기록한 시각(UTC, 제출 기록과 같은 트랜잭션) | 시도가 언제 생겼는지 모른다 |

- PK `(trf_id, atmp_no)`.
- FK `trf_id` → `bcm_trf_m`. PK 왼쪽이라 인덱스 따로 없음.
- CHECK `atmp_no >= 1`.
- 부분 UNIQUE `(vndr_trf_id) WHERE vndr_trf_id IS NOT NULL` — 벤더 송금 하나는 시도 하나에만(송금 재확인 요청도 이 인덱스).
- 부분 인덱스 `(tx_hash) WHERE tx_hash IS NOT NULL` — 내부 이동 도착 확인. UNIQUE 아님 — 송금끼리 txHash가 같아도 된다.
- 벤더 요청 키 칼럼은 없다 — `trf_id`와 `atmp_no`로 만든다(결정 5).
- 권한: `bcm-executor`에 SELECT·INSERT와 `vndr_trf_id`·`vndr_stcd`·`tx_hash` UPDATE. `bcm-api`·`bcm-relay`에 SELECT.
- 쓰기 `bcm-executor`. 읽기 `bcm-executor`·`bcm-api`·`bcm-relay`.

예(위 송금 셋의 시도 — Dfns, 요청 본문은 줄임)

| trf_id | atmp_no | req_body | vndr_trf_id | vndr_stcd | tx_hash | frst_reg_dttm |
|---|---|---|---|---|---|---|
| `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 1 | `{"kind":"Erc20","contract":"0x1c7d4b196cb0c7b01d743fbc6116a902379c7238","to":"0x8ba1f109551bd432803012645ac136ddd64dba72","amount":"250000000","externalId":"trf_01k7m1a2b3fh6sn2sz5regrjtt-a1"}` | `xfr-01kx2-a0001-e000000000000001` | `Confirmed` | `0x3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f` | 2026-12-15 01:00:05Z |
| `trf_01k7m3c4d5fh6sn2sz5regrjtt` | 1 | `{"kind":"Erc20","contract":"0x1c7d4b196cb0c7b01d743fbc6116a902379c7238","to":"0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a","amount":"40000000","externalId":"trf_01k7m3c4d5fh6sn2sz5regrjtt-a1"}` | `xfr-01kx2-a0002-e000000000000002` | `Broadcasted` | `0x9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f7a9c1e3b5d7f9a1c` | 2026-12-15 02:00:04Z |
| `trf_01k7m5e6f7fh6sn2sz5regrjtt` | 1 | `{"kind":"Spl","mint":"4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU","to":"3vZ8kQ2mN5pR7tW9xY1aB4cD6eF8gH2jK4mN6pQ8rS1T","amount":"12750000","externalId":"trf_01k7m5e6f7fh6sn2sz5regrjtt-a1","createDestinationAccount":true}` | NULL | NULL | NULL | 2026-12-15 03:00:06Z |

이 표를 쓰는 규칙:

- 시도 행은 제출 기록(`bcm_trf_m.sbmt_dttm`)과 같은 트랜잭션에 넣는다. 시도 행이 있으면 제출 기록이 있다.
- `req_body`는 바꾸지 않는다(UPDATE 권한 없음). Dfns 벤더 송금 조회는 이 바이트를 그대로 다시 보낸다.
- `tx_hash`는 처음 본 값만 쓴다(`WHERE tx_hash IS NULL`). 다른 해시를 보면 바꾸지 않고 송금을 보류(`TX_HASH_CHANGED`)한다.

### 10.4 송금 벤더 응답 — `bcm_trf_rsp_l`

목적: 송금 판단에 쓴 벤더 응답 원문. 한 행 = 응답 하나.
이 표가 없으면: 실패·보류·채택 판단의 근거가 된 벤더 원문을 다시 볼 수 없어, 보류를 조사하거나 판단을 되짚을 수 없다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `rsp_id` | `BIGINT` identity | NOT NULL | 응답 번호 — PK | 응답 행을 가리킬 키가 없다 |
| `trf_id` | `VARCHAR(64)` | NOT NULL | 송금 id — FK `bcm_trf_atmp_m` | 어느 송금의 응답인지 모른다 |
| `atmp_no` | `INTEGER` | NOT NULL | 시도 번호 — FK `bcm_trf_atmp_m` | 어느 시도의 응답인지 모른다 |
| `rsp_knd_cd` | `VARCHAR(64)` | NOT NULL | 응답 종류 — 아래 표, 앱이 검사(DB CHECK 없음) | 제출·찾기·상태 확인 중 어느 호출의 응답인지 모른다 |
| `http_status` | `INTEGER` | NOT NULL | 받은 응답의 HTTP 상태(응답이 없으면 행 없음) | 거절·성공을 원문만으로 가려야 한다 |
| `rsp_body` | `BYTEA` | NULL | 받은 원문(본문이 없으면 NULL) | 판단 근거를 다시 볼 수 없다 |
| `rcv_dttm` | `TIMESTAMPTZ` | NOT NULL | DB에 넣은 시각(UTC, DB가 찍음) | 어떤 응답이 먼저였는지 모른다 |

응답 종류(`rsp_knd_cd`):

| 값 | 뜻 |
|---|---|
| `SUBMIT` | 제출 응답 — 늘 넣음 |
| `FIND` | 벤더 송금 조회 응답 — 늘 넣음 |
| `STATUS` | 상태 확인 응답 — 벤더 상태나 판단이 앞과 다를 때만 넣음 |

- PK `rsp_id`.
- FK `(trf_id, atmp_no)` → `bcm_trf_atmp_m`. 인덱스 `(trf_id, atmp_no, rsp_id)`.
- 쌓기만 — `bcm-executor`에 INSERT만(같은 문장에서 쓰는 RETURNING 없음).
- 원문은 그대로 넣는다(가리는 칸 없음 — 벤더 응답 본문에 BCM 비밀 값이 없음, 결정 7).
- 쓰기 `bcm-executor`. 지금 읽는 앱은 없다(운영 조회는 나중).

예(위 출금 확정과 내부 이동의 응답 둘씩 — 원문은 줄임)

| rsp_id | trf_id | atmp_no | rsp_knd_cd | http_status | rsp_body | rcv_dttm |
|---|---|---|---|---|---|---|
| 1 | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 1 | `SUBMIT` | 200 | `{"id":"xfr-01kx2-a0001-e000000000000001","status":"Pending",…}` | 2026-12-15 01:00:06Z |
| 2 | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | 1 | `STATUS` | 200 | `{"id":"xfr-01kx2-a0001-e000000000000001","status":"Confirmed","txHash":"0x3d5f…",…}` | 2026-12-15 01:03:10Z |
| 3 | `trf_01k7m3c4d5fh6sn2sz5regrjtt` | 1 | `SUBMIT` | 200 | `{"id":"xfr-01kx2-a0002-e000000000000002","status":"Pending",…}` | 2026-12-15 02:00:05Z |
| 4 | `trf_01k7m3c4d5fh6sn2sz5regrjtt` | 1 | `STATUS` | 200 | `{"id":"xfr-01kx2-a0002-e000000000000002","status":"Broadcasted","txHash":"0x9a1c…",…}` | 2026-12-15 02:00:30Z |

- 셋째 Solana 출금은 제출 응답이 없었고(행 없음) 벤더 송금 조회가 5분 동안 잠시 불가(응답 없음)여서 행이 없다.

### 10.5 송금 상태 기록 — `bcm_trf_trns_l`

목적: 송금 상태·보류가 바뀔 때마다 바뀐 뒤 값을 쌓는 줄. 한 행 = 바뀜 하나.
이 표가 없으면: 이벤트로 나가지 않는 바뀜(`SUBMITTED`·보류·보류 풀림)이 언제 있었는지 남지 않아, 송금이 어떤 길로 지금 상태가 됐는지 되짚을 수 없다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `trns_id` | `BIGINT` identity | NOT NULL | 상태 기록 번호 — PK | 같은 시각의 바뀜 순서를 모른다 |
| `trf_id` | `VARCHAR(64)` | NOT NULL | 송금 id — FK `bcm_trf_m` | 어느 송금의 기록인지 모른다 |
| `trf_stcd` | `VARCHAR(64)` | NOT NULL | 바뀐 뒤 내부 상태 | 무엇으로 바뀌었는지 모른다 |
| `hold_rsn_cd` | `VARCHAR(64)` | NULL | 바뀐 뒤 보류 사유(NULL이면 보류 아님) | 보류·보류 풀림을 남기지 못한다 |
| `trns_dttm` | `TIMESTAMPTZ` | NOT NULL | 바뀐 시각(UTC, 그 트랜잭션의 now()) | 언제 바뀌었는지 모른다 |

- PK `trns_id`.
- FK `trf_id` → `bcm_trf_m`. 인덱스 `(trf_id, trns_id)`.
- 쌓기만 — `bcm-executor`에 INSERT만.
- 접수(`REQUESTED`)는 줄이 없다 — 송금 행의 `frst_reg_dttm`. 송금 재확인 요청(다음 실행 당기기)·선점·해제도 줄이 없다.
- 쓰기 `bcm-executor`. 지금 읽는 앱은 없다(운영 조회는 나중).
- 벤더 응답(`bcm_trf_rsp_l`)과는 시각으로 맞춘다 — 같은 송금에서 `trns_dttm` 바로 앞의 `rcv_dttm` 응답(없을 수 있음, 근거 응답 번호 칼럼 없음 — 결정 8).

예(위 송금 셋)

| trns_id | trf_id | trf_stcd | hold_rsn_cd | trns_dttm |
|---|---|---|---|---|
| 1 | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | `SUBMITTED` | NULL | 2026-12-15 01:00:06Z |
| 2 | `trf_01k7m1a2b3fh6sn2sz5regrjtt` | `FINALIZED` | NULL | 2026-12-15 01:03:10Z |
| 3 | `trf_01k7m3c4d5fh6sn2sz5regrjtt` | `SUBMITTED` | NULL | 2026-12-15 02:00:05Z |
| 4 | `trf_01k7m3c4d5fh6sn2sz5regrjtt` | `BROADCAST` | NULL | 2026-12-15 02:00:30Z |
| 5 | `trf_01k7m5e6f7fh6sn2sz5regrjtt` | `REQUESTED` | `UNKNOWN_OUTCOME` | 2026-12-15 03:05:06Z |

- 출금 확정은 Dfns가 블록 포함을 따로 알리지 않아 `SUBMITTED` 다음 바로 `FINALIZED`다(아웃박스에는 `BROADCAST`·`CONFIRMED`·`FINALIZED` 세 행 — events.md 5절 예).

### 10.6 비상 정지 — `bcm_trf_hlt_m`, 정지 이력 — `bcm_trf_hlt_l`

`bcm_trf_hlt_m`

목적: 송금 비상 정지의 지금 값. 행은 하나뿐.
이 표가 없으면: 접수와 제출이 정지를 같은 순서로 보지 못해, 정지가 커밋된 뒤에도 새 송금이 제출될 수 있다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `hlt_no` | `SMALLINT` | NOT NULL | 행 번호 — PK, 늘 1 | 행이 둘 생길 수 있다 |
| `hlt_yn` | `BOOLEAN` | NOT NULL | 정지 중인가(`halted`) | 정지 값을 둘 곳이 없다 |
| `ver_no` | `BIGINT` | NOT NULL | 지금 버전(`version`, 처음 1, 바꿀 때마다 1씩) | 두 운영자가 동시에 바꿀 때 앞 변경을 덮어쓴다 |

- PK `hlt_no`, CHECK `hlt_no = 1` — 행은 하나.
- CHECK `ver_no >= 1`.
- 행은 DDL이 넣는다(`(1, false, 1)`).
- 권한: `bcm-api`에 SELECT와 `hlt_yn`·`ver_no` UPDATE. `bcm-executor`에 SELECT와 `hlt_no` UPDATE(`FOR SHARE` 잠금에 필요 — CHECK로 값은 바뀌지 않음). INSERT·DELETE 없음.
- 쓰기 `bcm-api`. 읽기 `bcm-api`·`bcm-executor`.

예(정지했다가 푼 뒤 — 아래 이력 예와 이어짐)

| hlt_no | hlt_yn | ver_no |
|---|---|---|
| 1 | false | 3 |

`bcm_trf_hlt_l`

목적: 정지 값이 바뀔 때마다 쌓는 이력(`history`·`lastChange`). 한 행 = 바뀜 하나.
이 표가 없으면: 누가 언제 왜 정지했는지 남지 않는다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `ver_no` | `BIGINT` | NOT NULL | 바뀐 뒤 버전 — PK | 이력 순서와 `lastChange`를 모른다 |
| `hlt_yn` | `BOOLEAN` | NOT NULL | 바뀐 뒤 값 | 켰는지 풀었는지 모른다 |
| `oprt_id` | `VARCHAR(64)` | NOT NULL | 바꾼 운영자(`operator`, 공백 없는 1~64자) | 누가 바꿨는지 모른다 |
| `chng_rsn` | `VARCHAR(500)` | NOT NULL | 사유(`reason`, 1~500자) | 왜 바꿨는지 모른다 |
| `chng_dttm` | `TIMESTAMPTZ` | NOT NULL | 바뀐 시각(UTC, `changedAt`) | 언제 바꿨는지 모른다 |

- PK `ver_no`. CHECK `ver_no >= 2` — 처음 상태(버전 1)는 이력이 없다.
- 정지 행 UPDATE와 같은 트랜잭션에 넣는다. 버전은 정지 행 UPDATE의 결과 값이라 겹치지 않는다.
- 쌓기만 — `bcm-api`에 INSERT·SELECT.
- 쓰기·읽기 `bcm-api`.

예

| ver_no | hlt_yn | oprt_id | chng_rsn | chng_dttm |
|---|---|---|---|---|
| 2 | true | `ops-01` | 벤더 장애 공지 — 송금 중지 | 2026-12-14 09:00Z |
| 3 | false | `ops-01` | 벤더 복구 확인 — 송금 재개 | 2026-12-14 11:30Z |

### 10.7 출금 주소 배정 — `bcm_addr_asgn_m`

목적: 출금 Pool 주소마다 마지막으로 출금에 배정된 시각(account가 가짐 — account.md 2.1절 출금 Pool). 한 행 = 한 번이라도 배정된 Pool 주소 하나.
이 표가 없으면: 출금 접수가 Pool 주소를 돌아가며 고르지 못하고, 동시 접수 둘이 같은 주소를 고른다.

| 칼럼 | 타입 | NULL | 뜻 | 없으면 |
|---|---|---|---|---|
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(1), FK `bcm_acnt_addr_m` | 네트워크가 다른 같은 주소 문자열(Ethereum·Base)의 배정이 섞인다 |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 출금 Pool 주소 — PK(2), FK `bcm_acnt_addr_m`, 정규형 | 어느 주소의 배정인지 모른다 |
| `last_asgn_dttm` | `TIMESTAMPTZ` | NOT NULL | 마지막 배정 시각(UTC) | 가장 오래 쉰 주소를 고르지 못하고, 동시 배정을 조건부 UPDATE로 가리지 못한다 |

- PK `(ntwk_cd, wllt_addr)`.
- FK `(ntwk_cd, wllt_addr)` → `bcm_acnt_addr_m` UNIQUE `(ntwk_cd, wllt_addr)`. PK라 인덱스 따로 없음.
- 행이 없으면 배정 이력 없음 — 고를 때 가장 먼저다. 배정은 한 문장: INSERT … ON CONFLICT DO UPDATE … WHERE 마지막 배정 시각이 읽은 값과 같음(이력 없음으로 읽었는데 그사이 행이 생기면 0행).
- 계정 주소 표(account.md 5.9절)에 칼럼으로 두지 않는다 — 그 표는 쌓기만이다.
- DDL은 account 파일(`02_account.sql`)에 둔다.
- 권한: `bcm-api`에 SELECT·INSERT·`last_asgn_dttm` UPDATE. DELETE 없음.
- 쓰기·읽기 `bcm-api`.

예(위 출금 둘을 배정한 뒤)

| ntwk_cd | wllt_addr | last_asgn_dttm |
|---|---|---|
| `ETHEREUM_SEPOLIA` | `0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a` | 2026-12-15 01:00:01Z |
| `SOLANA_DEVNET` | `5Hq3n8vJYxT7aB2cD4eF6gH8jK1mN3pQ5rS7tU9vW2xZ` | 2026-12-15 03:00:02Z |

### 10.8 동시성

- 선점: 선점 문장 하나가 `FOR UPDATE SKIP LOCKED`로 열린 송금 하나를 골라 `lease_tkn`·`next_run_dttm`을 쓴다. 선점 뒤 모든 바꾸기는 `lease_tkn = 내 토큰` 조건부 UPDATE다. 선점을 잃은 executor는 0행을 보고 아무것도 바꾸지 않는다.
- 제출 기록: 조건부 UPDATE 한 문장(내 토큰·`REQUESTED`·제출 기록 없음·정지 행 `FOR SHARE`에서 정지 아님). 정지 켜기(정지 행 UPDATE)와 순서가 정해진다 — 정지가 먼저 커밋되면 0행.
- 접수: 송금 INSERT 문장 하나가 정지 행을 `FOR SHARE`로 읽고 `ON CONFLICT (ext_tx_id) DO NOTHING`. 같은 키 동시 접수는 뒤 문장이 앞 트랜잭션 끝까지 기다렸다가 0행.
- 배정: 잠금 없이 읽고 INSERT … ON CONFLICT DO UPDATE … WHERE 읽은 값과 같음 한 문장. 0행이어도 충돌 행 잠금이 남으므로 트랜잭션을 되돌리고 새 트랜잭션에서 다시 고른다(배정 앞에 쓴 것이 없음). 받는 곳 확인 뒤에 하므로 되돌리는 일은 같은 키·정지뿐이다.
- 상태 반영 트랜잭션의 잠금 순서: 송금 행(조건부 UPDATE) → 시도 행 → 상태 기록·아웃박스(INSERT) → 원장 잔고(키 순서, 마지막 — ledger.md 4.1절). 같은 송금은 선점으로 한 executor만 바꾼다.
- 송금 재확인 요청: 조건부 UPDATE(열림·`lease_tkn IS NULL`) 하나. 선점 중인 송금은 바꾸지 않는다.
- 데드락·직렬화 실패로 되돌려진 반영은 다음 선점에서 다시 한다(벤더를 다시 읽음).
- 다시 보내는 찾기 확인: `SELECT … FROM bcm_trf_m t, (SELECT 1 FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE) h WHERE t.trf_id = … AND t.lease_tkn = …` 한 문장, 커밋 뒤 벤더 호출. 정지가 먼저 커밋되면 찾지 않는다. 확인을 먼저 마친 찾기 한 번은 정지 뒤에도 나갈 수 있다(남는 기록 없음, 벤더 호출 시간 한도 안).
- 정지 확인 문장의 꼴: 제출 기록은 `UPDATE bcm_trf_m t … FROM (SELECT 1 FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE) h WHERE …`, 접수는 `INSERT … SELECT … FROM bcm_trf_hlt_m WHERE hlt_no = 1 AND NOT hlt_yn FOR SHARE ON CONFLICT (ext_tx_id) DO NOTHING`. 정지 UPDATE가 진행 중이면 그 커밋을 기다린 뒤 새 값으로 다시 평가해 0행이 된다. 구현 때 필수 시험: 두 세션으로 정지가 먼저 커밋 → 제출 기록·접수 0행·찾기 확인 거짓, 제출 기록·접수·찾기 확인이 먼저 → 정지 UPDATE가 그 커밋을 기다림.
- 벤더 호출 시간 한도는 선점 만료(5분)보다 짧다(기동 때 검사 — account.md 5.10절과 같은 방식). 호출이 만료를 넘기면 다른 executor가 같은 송금을 선점할 수 있다.
- 트랜잭션 격리는 `READ COMMITTED`.

### 10.9 집금이 이 표를 쓰는 길

집금·가스 송금은 송금 표를 같이 쓴다(sweep.md 9절 10번). 아래 칸·표는 집금을 만들 때 더한다(결정 10). 지금 표는 이것을 막지 않는다.

| sweep.md 8절에 적은 것 | 집금을 만들 때 |
|---|---|
| 종류에 집금·가스 송금 값 | `trf_typ_cd`에 `SWEEP`·`GAS_FILL`(앱 검사라 DDL 바뀜 없음) |
| DAW-CORE 키 없이 저장 | `ext_tx_id`·`tid`를 NULL 허용으로 바꾸고 CHECK `(ext_tx_id IS NULL) = (tid IS NULL)`, 종류와의 짝은 앱 검사. UNIQUE `(ext_tx_id)`는 NULL끼리 부딪히지 않는다 |
| 집금과 가스 송금을 잇는 값 | `bcm_trf_m`에 `gas_trf_id`(가스 송금 id, 자기 표 FK, 부분 UNIQUE) |
| 보내는·받는 계정·주소·자산·금액 | 지금 칸 그대로 — `src_addr`, 이동 하나(`rcv_addr`·`tkn_smbl`·`amt`) |
| 열린 집금이 (네트워크, 보내는 주소, 자산)마다 하나, 연속 실패 횟수와 한도 뒤 다시 만들기 | 집금 상태 표 하나 — (네트워크, 주소, 자산) PK, 열린 집금 송금 id(조건부 UPDATE로 비어 있을 때만 채움), 연속 실패 횟수. 한도 뒤 다시 만들기는 운영이 횟수를 0으로 바꾸는 길(운영 설계 때) |
| 가스 자산(자산 목록 밖) | 이동의 `tkn_smbl`은 CHECK 없음 — 가스 자산 기호를 그대로 받는다 |
| 집금 작업자가 종류로 선점 | 선점 부분 인덱스를 `(trf_typ_cd, next_run_dttm)`으로 |
| 가스 송금 상태 읽기·그 주소·자산의 미종결 송금 찾기 | `gas_trf_id`로 읽기, 열린 송금 부분 인덱스 `(ntwk_cd, src_addr)` + 이동 |
| 이벤트 없이 끝남 | 아웃박스를 쓰지 않는다(표 바뀜 없음) |
| DAW-CORE 조회가 집금·가스를 뺌 | 조회 조건 `trf_typ_cd IN ('WITHDRAWAL', 'INTERNAL_TRANSFER')`(지금 흐름에 이미 있음) |
| 권한 | `bcm-scheduler`에 송금·이동 INSERT, 정지 행 SELECT와 `hlt_no` UPDATE(`FOR SHARE`용 — 결정 11) |

### 10.10 결정

| n | 결정 | 확정 |
|---|---|---|
| 1 | 송금 표는 일곱(송금·이동·시도·벤더 응답·상태 기록·정지·정지 이력)이고, 출금 주소 배정 표 하나는 account가 가진다. 아웃박스·발행 작업 표는 common(events.md 5절) | 확정(사용자 2026-12-12) |
| 2 | 송금 보류는 송금 행의 칸(`hold_rsn_cd`·`held_dttm`)이다. 따로 보류 표를 두지 않는다(`/admin/holds`의 열린 보류는 입금 쪽 보류) | 확정(사용자 2026-12-12) |
| 3 | 송금 보류를 푸는 길은 벤더 재조회뿐이다(사람이 푸는 API 없음) | 확정(사용자 2026-12-12) |
| 4 | 이동 표에 받는 계정 칼럼을 두지 않고, 송금 표에 보내는 계정 칼럼을 두지 않는다. 계정은 주소의 계정 주소(UNIQUE `(ntwk_cd, wllt_addr)`)로 찾는다 | 확정(사용자 2026-12-12) |
| 5 | 시도 표는 지금 둔다(지금은 송금마다 시도 1). 벤더 요청 키 칼럼은 두지 않는다(`trf_id`·`atmp_no`로 만듦) | 확정(사용자 2026-12-12) |
| 6 | 운영 조회 전용 칸(시도 종류·엔티티 모양·벤더 문구·정책 결정)은 지금 두지 않는다 | 확정(사용자 2026-12-12) |
| 7 | 벤더 응답은 원문 전체를 넣고 가리는 칸이 없다. 상태 확인 응답은 벤더 상태·판단이 바뀔 때만 넣는다. 지우지 않는다(보관 기간·지우기는 운영 전에 DBA와) | 확정(사용자 2026-12-12) |
| 8 | 상태 기록 표(바뀐 뒤 상태·보류)를 둔다. 키는 identity 번호 하나, 근거 응답 번호는 싣지 않는다 | 확정(사용자 2026-12-12) |
| 9 | 송금의 보내는 주소 FK `(ntwk_cd, src_addr)`에는 전체 인덱스 대신 열린 송금 부분 인덱스만 둔다(account.md 5절 머리 'FK 칼럼에는 인덱스'의 예외) | 확정(사용자 2026-12-12) |
| 10 | 집금 칸·표(`gas_trf_id`, 집금 상태 표, `ext_tx_id`·`tid` NULL 허용)는 집금을 만들 때 더한다. 모양은 10.9절 | 확정(사용자 2026-12-12) |
| 11 | 정지 행은 DDL이 넣는다. `bcm-executor`의 `FOR SHARE`를 위해 `hlt_no` UPDATE 권한을 준다(CHECK `hlt_no = 1`이라 값은 못 바꿈) | 확정(사용자 2026-12-12) |
| 12 | `tid` 조회 인덱스는 `(tid, trf_id)`다 | 확정(사용자 2026-12-12) |
| 13 | 내부 이동 도착 확인에서 송금이 없으면 transfer는 '없음'만 돌려주고, 보류 `INTERNAL_RECEIPT`는 입금 처리가 입금 쪽 보류로 남긴다(앞선 7절 그림 — transfer가 보류를 씀 — 을 바꿈) | 확정(사용자 2026-12-12) |
| 14 | 상태 확인 간격(웹훅이 앞당김)·잔고 확인 간격·보류 확인 간격은 `bcm-executor` 설정 값, 막힘 기준은 `bcm-api` 설정 값(`bcm.transfer-block-after`)이고 첫 배포 전에 정한다. 상태 확인 간격은 '웹훅을 놓쳤을 때 늦어짐의 상한'으로 정한다(선점 중이거나 벤더 id 저장 전의 웹훅은 놓침) | 확정(사용자 2026-12-12), 바뀜(사용자 2026-12-12 — 막힘 기준은 `bcm-api` 설정) |

### 10.11 줄이기 앞뒤 비교

| | 전신 | 확정 |
|---|---|---|
| 송금 관련 표 수 | 약 20(송금·시도·전이·보낸 이동·묶음·자동 가속·재확인·벤더 조회·revert 확인·받는 쪽 관찰·닫기 관찰·운영 요청·속도 제한·lease·내부 이동 도착 4·정지 2 등) | 8(송금·이동·시도·응답·상태 기록·정지·정지 이력·배정) + common 2(아웃박스·발행 작업) |
| 송금 칼럼 | 32(감사 4 포함) | 15 |
| 시도 칼럼 | 45(감사 4 포함) | 7 |
| 전이 기록 칼럼 | 19 + 감사 | 5 |
| 뺀 것 | | 요청 해시(내용은 칼럼으로 비교), 행 버전(조건부 UPDATE), 소수 자릿수·최소 단위 금액(실제 값 NUMERIC), 감사 칼럼, 시도의 lease·가속·수수료 상한·revert 칸, 전이의 체인 관찰 칸, 송금 묶음 표(`tid`는 칼럼) |
| 바꾼 것 | | 보내는 계정 칼럼 → 주소 FK(결정 4), 벤더 요청 키 칼럼 → 계산(결정 5), 전용 lease 표 → 송금 행 선점·발행 작업 행 |
| 더한 것 | | 출금 주소 배정(마지막 배정 시각 — 사용자 2026-11-02) |

전신에서 가져오지 않은 것:

| 장치 | 이유 |
|---|---|
| 자동 가속 표·가속 칸 | 가속은 나중 — 시도 행을 더하는 길만 열어 둔다 |
| revert 확인·받는 쪽 관찰·닫기 관찰 표 | 판단은 벤더 상태로만(5절), 사람 닫기 없음 |
| 내부 이동 도착 대조 표 4개 | 도착 확인은 대조 없이 송금 재확인 요청만(7절, 사용자 2026-11-02) |
| 운영 요청 표·속도 제한 표 | 운영은 처음부터 다시 설계(나중) |
| 공용 lease 표 | 선점은 송금 행, 발행은 발행 작업 행 하나 |

### 10.12 나중 목록

- 가속(RBF) — 시도 행 `SPEED_UP`·대체된 txHash(`replacedTxHashes` = 다른 시도의 `tx_hash`)·`REPLACED`, 시도 종류 칸. 시도 표에 행을 더하는 길로.
- 가스 대납(paymaster·벤더 수수료 대납) — 송금 수수료 설계와 함께. 시도의 요청 본문·엔티티 모양으로 담을 수 있는지 그때 본다.
- 묶음 실행(이동 둘 이상을 한 체인 거래로) — 설계 전. 그때 접수의 400 `UNSUPPORTED_OPERATION`을 풀고 실행 방식·멱등·응답 대조(요청 전체)를 정한다.
- 운영 조회(`GET /admin/transactions`·단건) — 시도 종류·엔티티 모양·벤더 문구·정책 결정 칸, `(ntwk_cd, stts_chng_dttm)`·보류 목록 인덱스. 운영 설계 때(결정 6).
- 집금 칸·표 — 10.9절(결정 10).
- 벤더 응답 보관 기간·지우기 — 운영 전에 DBA와(결정 7).
- Fireblocks 어댑터 — 제출에 벤더 자산 id가 필요하면 `bcm-executor`에 `bcm_ast_rsrc_m` SELECT.
- 콜드 출금(등록된 외부 주소) — 콜드 작업 때.
- 송금 `purpose` 칸(bcm-restrictions-review.md의 후보) — 명세에 넣기로 하면 송금 표에 칼럼 하나, 같은 내용 비교에 넣을지 그때 정한다.
