# 계정·주소 시퀀스 (F1)

계약은 [docs/api/openapi.yaml](../../api/openapi.yaml), 구조는 [architecture.md](../architecture.md), 예외 목록은 [carry-edge-cases.md](../../carry/carry-edge-cases.md) 3절.
표 이름은 F1 표 설계 때 정한다. 그림의 "계정 표"·"발급 표"·"재고"는 역할 이름이다.
그림과 제약의 `ref`는 계정의 호출자 키 칼럼 초안이다. API 이름은 `externalAccountId`이고, DB 칼럼 이름은 F1 표 설계 때 정한다.

계정(고객·은행)의 주소는 `bcm-scheduler`가 미리 만들어 둔 주소 재고(재고 구성의 네트워크·자산 전부)에서 연결한다(3절). 발급은 동기이고 벤더를 부르지 않는다(1.2절). 벤더를 부르는 것은 재고 채우기뿐이다.

그림 분기의 색: 초록 정상 진행 · 파랑 이미 있음(멱등, 정상) · 노랑 대기·벤더에 생겼는지 모름·아무것도 바꾸지 않음 · 빨강 오류 응답·거절·실패. 회색은 한 트랜잭션.

## 1. 고객 계정

### 1.1 고객 계정 만들기 — `POST /accounts`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST /accounts {externalAccountId}
  A->>U: 고객 계정 만들기(externalAccountId)
  U->>U: externalAccountId 확인(틀리면 400)
  U->>U: 계정 id = acc_ + UUIDv7
  U->>D: 계정 저장(같은 (CUSTOMER, ref)가 있으면 건너뜀)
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

- `externalAccountId` 확인이 틀리면 400 `VALIDATION_FAILED`. 종류는 늘 CUSTOMER, 용도는 늘 고객 입금용이다.
- 벤더를 부르지 않는다.
- 동시 요청도 UNIQUE `(종류, ref)`가 하나만 남긴다.
- 계정은 만든 뒤 바뀌지 않는다. 조회 `GET /accounts/{accountId}`는 고객 계정만 — 은행 계정 id는 404.

### 1.2 고객 계정 주소 발급 — `POST /accounts/{accountId}/addresses`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST (본문 없음 또는 {})
  A->>U: 고객 계정 발급(accountId)
  U->>U: 본문 확인(있으면 빈 객체만, 틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 계정 행 잠그기(FOR UPDATE — 고객 계정 아니면 404 ACCOUNT_NOT_FOUND)
    alt 계정에 재고가 없고 공개 목록 조합이 다 있는 READY 재고도 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 되돌림, 경보
      A-->>C: 503 ADDRESS_STOCK_UNAVAILABLE(Retry-After)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 계정에 재고가 없으면 공개 목록 조합이 다 있는 READY 재고 하나 연결(3.4절)
      U->>D: 연결된 재고의 주소 중 공개 목록 조합 읽기
      A-->>C: 200 items[{network, symbol, address}] — (network, symbol) 순
      end
    end
  end
```

- 본문은 없거나 빈 JSON 객체다. 본문이 있으면 Content-Type 공통 규칙(415), 빈 객체가 아니면 400 `VALIDATION_FAILED`(계정 확인보다 먼저).
- 응답은 공개 목록(`GET /assets`)의 모든 조합이다. 순서는 주소 조회와 같은 (network, symbol) 오름차순.
- 고객 계정은 자산별 발급 기록을 두지 않는다. 계정의 주소는 연결된 재고의 자원 중 공개 목록 조합이다.
- 다시 보내면 같은 재고의 주소를 돌려준다. 그 사이 공개 목록에 올라온 조합도 함께 나온다(올리기 전에 보강이 끝나 있다, 3.5절).
- 503이면 트랜잭션을 되돌려 아무것도 바꾸지 않는다. `Retry-After`는 설정값(초)이다.
- 같은 계정의 요청이 동시에 오면 계정 행 잠금으로 차례가 정해진다.
- 벤더를 부르지 않는다. 주소 발급 이벤트는 없다.

## 2. 은행 계정

### 2.1 은행 계정 만들기 — `POST /admin/accounts`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST /admin/accounts {externalAccountId, purpose, operator}
  A->>U: 은행 계정 만들기(externalAccountId, purpose, operator)
  U->>U: 요청 값 확인 · 은행 용도인지(틀리면 400)
  U->>U: 계정 id = acc_ + UUIDv7
  U->>D: 계정 저장(operator 기록, 이미 있으면 건너뜀)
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
    else 옴니버스가 이미 다른 ref로 있음
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 409 CONFLICT(OMNIBUS_ALREADY_EXISTS)
      end
    end
  end
```

- 요청 값 확인: 요청 본문(JSON)의 `externalAccountId`·`purpose`·`operator`(틀리면 400 `VALIDATION_FAILED`). 은행 용도는 용도 목록에서 `accountTypes`에 `BANK`가 있는 코드다.
- 벤더를 부르지 않는다.
- 동시 요청도 UNIQUE `(종류, ref)`가 하나만 남긴다. 배포에 하나뿐인 용도(옴니버스)는 부분 UNIQUE로 막는다.
- 출금 Pool은 네트워크마다 출금 주소들의 묶음이다. 출금용 은행 계정(`BANK_WITHDRAWAL_POOL`) 하나가 그 네트워크의 Pool 주소 하나다. 출금용 계정은 여러 개 만들 수 있다(개수 제약 없음). 출금 주소마다 마지막 배정 시각을 두고, 출금 접수 때 transfer의 요청으로 고른다(막힘·원장 잔고 조건은 transfer.md 1절).
- 은행 계정 정책(두 사람 승인 등)은 BCM 밖에서 한다. BCM은 `operator`를 기록만 한다.
- 목록 `GET /admin/accounts`, 쓸 수 있는 용도 `GET /admin/account-purposes`.

### 2.2 은행 계정 주소 발급 — `POST /admin/accounts/{accountId}/addresses`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST {symbol, networks[], operator}
  A->>U: 은행 계정 발급(accountId, symbol, networks, operator)
  U->>U: 요청 값 확인(틀리면 400)
  U->>U: 중복 네트워크 합침
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 계정 행 잠그기(FOR UPDATE — 은행 계정 아니면 404 ACCOUNT_NOT_FOUND)
    U->>D: 이 요청의 (계정, 네트워크, 자산) 발급 읽기
    alt 새 조합 중 하나라도 공개 목록(GET /assets)에 없음
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 400 ASSET_NOT_SUPPORTED
      end
    else 계정에 재고가 없고 공개 목록 조합이 다 있는 READY 재고도 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 되돌림, 경보
      A-->>C: 503 ADDRESS_STOCK_UNAVAILABLE(Retry-After)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 계정에 재고가 없으면 공개 목록 조합이 다 있는 READY 재고 하나 연결(3.4절)
      U->>D: 새 조합 발급 저장(주소, operator)
      A-->>C: 200 items[{network, symbol, address}]
      end
    end
  end
```

- 은행 계정은 지금 모양(자산 하나 + 네트워크들)을 유지한다. 운영 API 검토 때 다시 본다.
- 요청 값 확인: 요청 본문(JSON)의 `symbol`, `networks` 1~20개, `operator`. 틀리면 400 `VALIDATION_FAILED`(계정 확인보다 먼저).
- 중복 네트워크는 하나로 합친다 — 처음 나온 순서, 응답 항목도 이 순서.
- 새 조합 발급은 네트워크 이름 순으로 INSERT한다(`ON CONFLICT DO NOTHING`). 이미 받은 조합은 공개 목록에서 빠졌어도 그 주소를 돌려준다. 재요청의 `operator`가 달라도 처음 기록을 유지한다.
- 503이면 트랜잭션을 되돌려 아무것도 바꾸지 않는다. `Retry-After`는 설정값(초)이다.
- 같은 은행 계정의 요청이 동시에 오면 계정 행 잠금으로 차례가 정해진다.
- 벤더를 부르지 않는다. 주소 발급 이벤트는 없다.

## 3. 주소 재고 — bcm-scheduler

계정 하나(고객·은행)가 쓸 주소를 재고 구성(네트워크·자산 목록, 지금 USDC Ethereum·Base·Solana, USDT Ethereum·Tron)대로 모두 미리 만들어 둔다. 재고 하나 = 계정 하나분. 재고에는 풀·주소 역할이 없고 연결할 때 계정에서 정해진다.

| 벤더 | 재고 하나에 들어가는 것 | 1단계 — bulk | 2단계 — 하나씩 |
|---|---|---|---|
| Fireblocks | vault 하나(기본 자산 Ethereum·Base·Solana·Tron) + 토큰 wallet(USDC 3·USDT 2) | bulk vault(기본 자산 전부) | vault마다 토큰 wallet 만들기 |
| Dfns | EVM 키와 Ethereum·Base·Tron 지갑, Solana 키와 Solana 지갑 | Ethereum bulk·Solana bulk(같은 묶음 안 번호끼리 짝) | EVM 키로 Base·Tron 지갑 만들기 |

- 재고의 자원은 계정 자원과 같은 모양(계정 자원·네트워크 자원·자산 주소)으로 두고 늘 재고에 딸린다. 계정은 재고 하나에 연결되고(3.4절), 계정의 주소는 연결된 재고의 자원이다. 연결 때 자원을 옮기지 않는다.
- 2단계 호출은 3.2·3.3절(시도 기록, 벤더 호출 하나, 결과 모름은 조회로 복구).
- 재고 행을 넣을 때 그때의 재고 구성(네트워크·자산 목록)을 행에 고정한다. 1·2단계 대상과 READY 판정은 행의 구성만 쓴다(설정이 바뀌어도 진행 중 묶음은 그대로).
- READY는 행에 고정한 구성이 다 찬 재고다. 재고 구성에 조합을 더할 때는 3.5절.
- 벤더를 부르는 것은 `bcm-scheduler`뿐이다.

### 3.1 재고 채우기

```mermaid
sequenceDiagram
  autonumber
  participant X as bcm-scheduler(간격마다)
  participant U as account.usecase
  participant D as DB
  participant V as 벤더

  X->>U: 재고 채우기(벤더마다)
  U->>D: 채우기 작업 행 선점(없으면 만들기, 비었거나 만료된 lease만 — 조건부 UPDATE)
  alt 선점 못 함
    U-->>X: 끝
  else 진행 중 채우기가 있음(PENDING 재고 묶음)
    U->>U: 그 묶음을 이어 간다(아래 1·2단계)
  else READY가 기준보다 많음
    U->>U: 새 묶음 없음(아래 보강만)
  else 기준 이하
    U->>D: PENDING 재고 행 넣기(목표 수 − READY 수, 묶음 안 번호 0부터, 지금 재고 구성을 행에 고정) — 커밋
  end
  note over U,V: 1단계 — bulk
  alt Fireblocks
    alt 시도 없음
      U->>D: bulk 시도 기록(요청 바이트·멱등 키·첫 전송 시각) — 커밋
      U->>V: bulk vault 작업 시작(names = 재고 번호, baseAssetIds = 재고 구성의 기본 자산)
      V-->>U: 작업 id
      U->>D: 작업 id 저장(내 토큰일 때만)
    else 작업 id 없음, 첫 전송 뒤 24시간 안
      U->>V: 저장한 요청 다시 보냄(같은 Idempotency-Key)
      V-->>U: 작업 id
      U->>D: 작업 id 저장(내 토큰일 때만)
    else 작업 id 없음, 24시간 지남
      rect rgba(210, 153, 34, 0.20)
      U->>V: 이름(재고 번호)으로 vault 조회 → 맞춘 행만 반영, 나머지는 PENDING·경보
      end
    end
    U->>V: 작업 상태 조회(작업 id가 있으면, 다음 주기마다)
    alt Success
      rect rgba(46, 160, 67, 0.18)
      U->>D: 이름으로 재고 행을 맞춰 vault id·기본 자산 주소 저장
      end
    else Error · Canceled · Pending Approval
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 재고 행은 PENDING 그대로, 경보 — 운영자 판단
      end
    end
  else Dfns
    loop bulk 종류마다(Ethereum, Solana) — 따로 시도
      alt 그 종류의 시도 없음
        U->>D: 그 종류의 bulk 시도 기록(요청 바이트·이름 접두어 = 시도 키) — 커밋
        U->>V: bulk 지갑 작업 시작(네트워크, count, 이름 접두어)
        V-->>U: 작업 id
        U->>D: 작업 id 저장(내 토큰일 때만)
      else 시도는 있는데 작업 id 없음(보냈는지 모름)
        rect rgba(210, 153, 34, 0.20)
        U-->>U: 다시 보내지 않음 — PENDING 그대로, 경보
        end
      end
      U->>V: 작업 상태 조회(작업 id가 있으면, 다음 주기마다)
      alt Completed
        rect rgba(46, 160, 67, 0.18)
        U->>V: 작업의 지갑 목록(페이지 전부)
        U->>D: 그 시도의 접두어 + 이름 번호(N)로 재고 행을 맞춰 키·지갑·주소·마스터 키 id 저장
        end
      else PartiallyCompleted · Failed
        rect rgba(210, 153, 34, 0.20)
        U->>D: 만들어진 지갑만 맞춰 저장, 나머지는 PENDING 그대로, 경보
        end
      end
    end
  end
  note over U,V: 2단계 — 하나씩(1단계 자원이 다 있는 재고마다, 3.2·3.3절)
  loop 빠진 자원마다(Fireblocks 토큰 wallet, Dfns Base·Tron 지갑)
    U->>V: 만들기(시도 기록 커밋 뒤)
    U->>D: 자원 저장(내 토큰일 때만)
  end
  U->>D: 재고 구성이 다 찬 재고만 READY(내 토큰·상태 PENDING일 때만)
  U->>U: 보강(3.5절) — READY 수와 상관없이 같은 선점에서
  U->>D: 선점 해제(내 토큰일 때만)
```

- `bcm-scheduler`가 간격마다 확인한다. 진행 중 묶음이 있으면 이어 가고, 없으면 READY가 기준(목표 수 × 채우기 시작 비율) 이하일 때만 목표 수까지 채운다. 처음(재고 0)도 같은 규칙이다.
- 채우기는 벤더마다 한 번에 하나만 진행한다.
- 채우기 작업 행은 벤더마다 하나(UNIQUE)이고, 없으면 `ON CONFLICT DO NOTHING`으로 만든다. 선점: lease가 비었거나 만료된 행만 조건부 UPDATE로 새 토큰·만료 시각(지금 + 5분)을 쓴다. 선점하지 못하면 끝낸다.
- 만료 뒤에는 다른 scheduler가 새 토큰으로 같은 묶음을 이어받는다. 이전 토큰으로는 묶음·시도 생성, 결과 반영, 선점 해제를 하지 못한다. 2단계를 도는 중 토큰이 바뀌었으면 다음 호출을 하지 않는다.
- 채우기 반영은 채우기 작업 행의 토큰 확인과 같은 트랜잭션에서, 상태 PENDING인 재고만 바꾼다. READY·ASSIGNED·DISCARDED 재고는 덮어쓰지 않는다(보강 반영은 3.5절). 응답 기록은 토큰과 상관없이 남긴다.
- 재고 행을 먼저 커밋하고, bulk 시도 기록(요청 바이트·멱등 키·첫 전송 시각)은 보내기 직전에 따로 커밋한다. 시도가 있으면 보냈을 수 있다고 본다. 다시 보낼 때는 저장한 요청만 쓴다.
- Dfns는 Ethereum bulk와 Solana bulk가 각각의 시도다. 재고 행은 (EVM 시도, 묶음 안 번호)와 (Solana 시도, 묶음 안 번호)로 두 지갑에 짝지어지고, 두 쪽 1단계 자원이 다 있는 재고만 2단계로 간다.
- Fireblocks: 같은 Idempotency-Key 재전송은 첫 전송 뒤 24시간 안에서만 한다(FB-IDEMP-01). 그 뒤에는 이름(재고 번호)으로 vault를 조회해 맞추고(FB-VAULT-04), 맞출 수 없으면 PENDING 그대로·경보.
- Fireblocks 작업이 Error·Canceled·Pending Approval이면 실패로 닫지 않는다. 뒤늦게 만들어진 vault도 이름으로 맞춘다.
- Fireblocks 토큰 wallet은 bulk에 넣을 수 없어 2단계에서 만든다(FB-VAULT-14). 재생성의 1026은 조회로 이어받는다(3.3절).
- Dfns: bulk 작업은 묶음마다 마스터 키를 새로 만들고 지갑 이름은 접두어 뒤에 0부터 번호가 붙는다(DFNS-WALLET-22). Ethereum 묶음과 Solana 묶음의 같은 번호를 한 재고로 묶는다.
- Dfns bulk 시작에는 멱등 키가 없다. 시작 요청을 보낸 뒤 응답을 잃으면 다시 보내지 않고 경보한다(같은 접두어 묶음이 생겼는지는 운영자가 본다).
- Dfns Base·Tron 지갑은 EVM 키로 만든다(Base는 같은 주소 DFNS-WALLET-23, Tron은 DFNS-WALLET-25).
- 작업 id가 저장되지 않았어도 같은 시도의 시작 응답 기록에 작업 id가 있으면(lease를 잃은 실행자의 응답 등) 새 토큰 소유자가 그 값으로 저장하고 조회를 이어 간다.
- 2단계 자원이 실패(3.2절)하면 그 재고는 다시 만들지 않고 운영 처리를 기다린다.
- 맞추지 못한 PENDING 재고(종결된 작업의 미생성분, 응답을 잃은 시작, 2단계 자원 실패)는 운영자가 처리한다: 확인한 작업 id를 묶음에 넣어 이어받게 하거나, 그 재고를 DISCARDED로 닫는다. PENDING이 없어지면 다음 주기에 새 묶음을 시작한다. 운영 처리 방법은 운영 단계에서 정한다.
- 설정: 확인 간격, 목표 수(바꿀 수 있음), 채우기 시작 비율(10~30%), 재고 구성(네트워크·자산 목록), 발급 503의 `Retry-After`(초).

### 3.2 2단계 벤더 호출 하나

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  U->>D: 시도 기록 저장(요청 바이트·멱등 키) — 커밋
  U->>P: 실행(저장한 요청)
  P->>V: 생성 호출(트랜잭션 밖, 호출 시간 한도)
  V-->>P: 응답 / 거절 / 응답 없음
  P-->>U: 완료(자원·주소) / 거절 / 결과 모름
  U->>D: 응답 기록 저장
  U->>D: 반영 — 채우기 작업 행이 내 토큰일 때만
  alt 완료
    rect rgba(46, 160, 67, 0.18)
    U->>D: 자원 저장(늘 재고에 딸림, 보강 반영은 3.5절)
    end
  else 결과 모름
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그대로 — 다음 주기에 복구 조회(3.3절)
    end
  else 거절(문서에 있는 거절만)
    rect rgba(218, 54, 51, 0.18)
    U->>D: 자원 실패(VENDOR_REJECTED) — 운영 처리, 경보
    end
  else lease를 잃음(토큰 다름)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 아무것도 바꾸지 않음
    end
  end
```

- 반영은 채우기 작업 행의 `lease_token`이 내 것일 때만 한다(조건부 UPDATE 한 문장으로 확인).
- 응답 기록은 lease와 상관없이 남긴다.
- 시도 커밋 뒤 응답 기록 전에 죽으면 다음 주기가 결과 모름으로 보고 복구한다.
- 형식에 안 맞는 벤더 주소는 결과 모름.
- 벤더 지갑 상태 칸은 관찰로만 남기고 판단에 쓰지 않는다.

### 3.3 응답 유실 복구

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  opt 결과를 모르는 시도에 응답 기록이 없음(장애 구간)
    U->>D: "응답 없음" 응답 기록 저장
  end
  U->>D: 조회 시도 기록 저장 — 커밋
  U->>P: 벤더 지갑 조회(시도 키·이름)
  P->>V: 목록·조회
  V-->>P: 결과
  P-->>U: 조회됨 / 없음 / 애매 / 모름
  U->>D: 응답 기록 저장
  U->>D: 반영 — 채우기 작업 행이 내 토큰일 때만
  alt lease를 잃음(토큰 다름)
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 아무것도 바꾸지 않음
    end
  else 조회됨(여럿이면 규칙대로 하나 채택, 나머지 경보)
    rect rgba(46, 160, 67, 0.18)
    U->>D: 채택 → 자원 저장(3.2절 완료와 같음)
    end
  else 없음 — 반영 지연 뒤 시작한 조회
    rect rgba(210, 153, 34, 0.20)
    U->>D: 그 시도는 끝남 — 다음 주기에 새 시도(새 멱등 키)
    end
  else 없음 — 반영 지연 전에 시작한 조회
    rect rgba(210, 153, 34, 0.20)
    U->>D: 생성 호출의 응답 기록 시각 + 반영 지연 뒤 다시 조회
    end
  else 애매(주소 후보 여럿)·모순
    rect rgba(218, 54, 51, 0.18)
    U->>D: 자원 실패(OUTCOME_UNCERTAIN) — 운영 처리, 경보
    end
  else 모름(응답 없음·빈 주소)
    rect rgba(210, 153, 34, 0.20)
    U->>D: 백오프 뒤 다음 주기에 다시
    end
  end
```

- 새 시도는 "생성 호출의 응답 기록 시각 + 반영 지연(약 3초)" 뒤에 시작한 조회가 "없음"일 때만 한다. 생성 호출의 응답 기록이 없으면 먼저 "응답 없음" 기록을 남기고 그 시각을 기준으로 쓴다.
- 다시 만들기 전에 늘 조회한다. Fireblocks 자산 wallet 재생성의 1026은 조회로 이어받는다.
- Dfns 지갑 재생성의 오류 코드 없는 400은 결과 모름.
- 시도 한도에 닿으면 자원 실패(EXPIRED) — 운영 처리, 경보.
- 받은 주소가 이미 다른 재고의 주소면(UNIQUE `(network, address)` 위반) 자원 실패(ADDRESS_CONFLICT) — 저장하지 않고 운영 처리, 경보.
- 이 절은 bulk 시작에는 쓰지 않는다(bulk 복구는 3.1절).

### 3.4 재고 연결 — bcm-api(1.2·2.2절 트랜잭션 안)

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB

  note over U,D: 1.2·2.2절 트랜잭션 — 계정 행은 이미 잠금
  U->>D: 이 벤더의 READY 재고 중 공개 목록 조합의 자산 주소가 다 있는 것 하나 고르기(FOR UPDATE SKIP LOCKED)
  alt 있음
    rect rgba(46, 160, 67, 0.18)
    U->>D: 재고 ASSIGNED + 계정 연결 + 연결 시각(조건부 UPDATE — 상태 READY일 때만)
    end
  else 없음
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 503(1.2절) — 되돌림, 경보(재고 없음)
    end
  end
```

- 재고가 없으면 503이다. 벤더를 불러 바로 만들지 않는다.
- 계정 행 잠금, 재고 연결(은행 계정은 발급 저장까지)은 한 트랜잭션이다. 잠금 순서는 계정 행 → 재고 행이다. 연결 UPDATE가 0행이면 전체를 되돌린다. 연결한 재고는 다른 계정에 다시 연결하지 않는다.
- 계정 하나에 재고 하나다. 이미 연결된 계정은 고르지 않는다.

### 3.5 재고 구성에 조합을 더할 때

- 재고 구성과 공개 목록(`GET /assets`)은 따로 둔다. 공개 목록은 재고 구성 안에 있다.
- 조합을 더하는 순서: 재고 구성에 더함 → `bcm-scheduler`가 READY·ASSIGNED 재고 모두에 빠진 자원을 2단계로 만듦(보강) → 보강이 다 끝나면 공개 목록에 올림. 올리는 방법(설정·표)은 F1 표 설계 때 정한다. 만드는 것은 `bcm-scheduler`뿐이다.
- 보강은 채우기 작업 선점마다 READY 수와 상관없이 한다(3.1절). 지금 재고 구성에 있는데 READY·ASSIGNED 재고에 없는 조합을 찾아 채우기 작업 lease 아래에서 3.2·3.3절로 만든다. 구성을 바꿀 때 PENDING이던 재고는 READY가 된 뒤 같은 규칙으로 보강된다.
- 보강 반영: 그 재고 행을 `FOR UPDATE`로 잠그고 상태가 READY·ASSIGNED일 때만 자원을 더한다(재고에 딸림 — 연결과 상관없음). 기존 자원은 덮어쓰지 않는다. DISCARDED면 응답 기록만 남기고 자원으로 붙이지 않으며 경보한다.
- 공개 목록에 올리기 전에 처음 관찰한 그 조합의 입금은 3.6절.
- 재고 구성에서 조합을 빼는 것은 나중에 정한다.

### 3.6 연결 전 재고 주소·목록에 열리기 전 조합으로 들어온 입금

- 공개 목록에 열리기 전에 처음 관찰한 조합의 입금은 재고 상태와 상관없이 관리 밖 자산으로 기록만 하고 운영자가 처리한다(deposit.md 3.2절 1번, 운영 설계). 재고는 폐기하지 않는다(상태 그대로).
- 아래는 공개 목록 조합이 연결 전 재고 주소로 들어온 입금이다(같은 (네트워크, txHash, 받는 주소, 자산)의 열리기 전 관찰이 없는 것 — 있으면 위 줄).
- 이벤트를 내지 않고 BCM에 기록한다. 운영자가 어드민에서 조회해 수동으로 처리하고, 그 재고는 폐기한다(DISCARDED, 다시 연결하지 않음).
- 연결 전 입금: 입금을 판단할 때 재고가 READY·DISCARDED인 것. ASSIGNED면 고객 입금이다(시각을 비교하지 않음, deposit.md 3.5절).
- READY 재고를 폐기하는 갱신과 연결하는 갱신은 둘 다 조건부 UPDATE(상태 READY일 때만)라 하나만 성공한다.
- 폐기가 0행이고 재고가 이미 ASSIGNED면 상태·계정 연결은 그대로 두고(다른 계정에 다시 연결하지 않음), 그 입금만 수동 처리 대상으로 기록한다.

### 3.7 표 초안 — 주소 재고

고객 계정의 자산별 발급 기록 표는 필요 없다(1.2절). 은행 계정 발급 기록은 2.2절. 재고 머리 표와 재고 구성 표. 재고의 자원(vault·키, 네트워크 지갑, 자산 주소)은 계정 자원 표들에 두고 재고 번호에 딸리게 한다. 계정의 주소는 재고 머리 표의 계정 id로 찾는다(계정 자원 표는 F1 표 설계 때 정한다).

| 칼럼 | 타입 | 뜻 |
|---|---|---|
| 재고 번호 | `BIGINT` identity, PK | Fireblocks vault 이름 |
| 묶음 안 번호 | `INTEGER` | Dfns 지갑 이름 번호(0부터) |
| 벤더 | `VARCHAR(64)` | |
| 상태 | `VARCHAR(64)` | `PENDING` · `READY` · `ASSIGNED` · `DISCARDED` |
| 작업 id | `VARCHAR(128)` NULL | Fireblocks bulk 작업 id |
| EVM 작업 id · Solana 작업 id | `VARCHAR(128)` NULL | Dfns bulk 작업 id |
| 시도 id | `BIGINT` NULL | Fireblocks bulk 시도 기록(요청 바이트·멱등 키·첫 전송 시각) |
| EVM 시도 id · Solana 시도 id | `BIGINT` NULL | Dfns bulk 시도 기록(요청 바이트·이름 접두어) |
| 계정 id | `VARCHAR(64)` NULL | 연결된 계정, 계정 표 FK(`ON DELETE RESTRICT`) |
| 만든·바뀐 시각 | `TIMESTAMPTZ` NOT NULL | |
| 준비된·연결된 시각 | `TIMESTAMPTZ` NULL | |

- 재고 번호·묶음 안 번호·벤더·상태·만든·바뀐 시각은 NOT NULL.
- 넣을 때 고정한 구성은 재고 구성 표에 행으로 둔다: (재고 번호, 네트워크, 자산), PK 셋 다. 재고 행과 같은 트랜잭션에 넣는다.
- 부분 UNIQUE: (계정 id) WHERE 계정 id IS NOT NULL.
- 계정 자원 표들의 벤더 자원 id UNIQUE가 한 자원이 두 재고·계정에 쓰이지 않게 막는다.
- 부분 인덱스: READY 고르기 (벤더, 재고 번호) WHERE 상태 = READY, 채우는 중 (벤더) WHERE 상태 = PENDING.
- 상태 값은 앱이 검사한다.

## 4. 조회 — 벤더 안 부름

자산 목록 `GET /assets`는 [common.md](common.md) 2절.

| API | 읽는 것 |
|---|---|
| `GET /accounts/{id}`<br>`GET /admin/accounts` | 계정 표(공개 경로는 고객 계정만) |
| `GET /accounts/{id}/addresses` | 연결된 재고의 주소 중 공개 목록 조합(발급하지 않음 — 발급 전이면 빈 목록) |
| `GET /admin/accounts/{id}/addresses` | 은행 계정 발급 기록의 주소(발급하지 않음) |
| `GET /admin/account-purposes` | 은행 계정 용도 |
