# 계정·주소 시퀀스 (F1)

표 설계는 5절과 [테이블 관계도](../tables.html)(사용자 결정 반영, 줄인 안 — 확정, 사용자 2026-12-03).
그림과 제약의 `ref`는 계정의 호출자 키 칼럼이다. API 이름은 `externalAccountId`이고, DB 칼럼 이름은 5.1절.

계정(고객·은행)의 주소는 `bcm-scheduler`가 미리 만들어 둔 계정 지갑 재고(재고 구성의 네트워크·자산 전부)에서 연결한다(3절). 발급은 동기이고 벤더를 부르지 않는다(1.2절). 벤더를 부르는 것은 재고 채우기뿐이다.

재고는 미리 만든 벤더 자원과 상태만 갖는다. 어느 계정이 어느 주소를 가졌는지는 계정 주소 표(5.9절, 네트워크마다 주소 하나)에 둔다. 주소 발급 API·입금 판단·송금은 계정 주소를 본다(사용자 2026-12-01).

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
  U->>D: 계정 저장(같은 ref가 있으면 건너뜀)
  alt 새로 들어감
    rect rgba(46, 160, 67, 0.18)
    A-->>C: 201 새 계정
    end
  else 같은 ref가 이미 있음
    U->>D: 그 계정 읽기
    alt 고객 계정
      rect rgba(56, 139, 253, 0.16)
      A-->>C: 200 기존 계정(멱등)
      end
    else 은행 계정
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 409 CONFLICT(PURPOSE_MISMATCH)
      end
    end
  end
```

- `externalAccountId` 확인이 틀리면 400 `VALIDATION_FAILED`. 종류는 늘 CUSTOMER, 용도는 늘 고객 입금용이다.
- 벤더를 부르지 않는다.
- 고객·은행 계정을 통틀어 ref 하나에 계정 하나다. 은행 계정이 쓰는 ref로 만들면 409 `CONFLICT`(`PURPOSE_MISMATCH`)이고 아무것도 바꾸지 않는다.
- 동시 요청도 UNIQUE `(ext_acnt_id)`가 하나만 남긴다.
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
    alt 계정 주소가 없고 서비스 중인 자산이 모두 준비된 READY 재고도 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 되돌림, 경보
      A-->>C: 503 ADDRESS_STOCK_UNAVAILABLE(Retry-After)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 계정 주소가 없으면 서비스 중인 자산이 모두 준비된 READY 재고 하나 연결 + 그 재고의 네트워크 주소를 계정 주소로 저장(3.4절)
      U->>D: 계정 주소 × 그 네트워크의 서비스 목록 자산 읽기
      A-->>C: 200 items[{network, symbol, address}] — (network, symbol) 순
      end
    end
  end
```

- 본문은 없거나 빈 JSON 객체다. 본문이 있으면 Content-Type 공통 규칙(415), 빈 객체가 아니면 400 `VALIDATION_FAILED`(계정 확인보다 먼저).
- 응답은 서비스 목록(`GET /assets`)의 모든 조합이다. 순서는 주소 조회와 같은 (network, symbol) 오름차순.
- 자산별 발급 기록을 두지 않는다. 응답은 계정 주소(5.9절 — 네트워크마다 주소 하나)마다 그 네트워크의 서비스 목록 자산을 한 줄씩 붙인 것이다. 주소는 계정 주소다.
- 다시 보내면 같은 계정 주소를 돌려준다. 그 사이 서비스 목록에 올라온 조합도 함께 나온다(F1b — 올리기 전에 보강이 끝나 있고, 새 네트워크의 계정 주소는 보강 때 넣었다, 3.5절). F1만으로는 첫 READY 뒤 서비스 목록이 그대로다.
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

  C->>A: POST /admin/accounts {externalAccountId, purpose}
  A->>U: 은행 계정 만들기(externalAccountId, purpose)
  U->>U: 요청 값 확인 · 은행 용도인지(틀리면 400)
  U->>U: 계정 id = acc_ + UUIDv7
  U->>D: 계정 저장(이미 있으면 건너뜀)
  alt 새로 들어감
    rect rgba(46, 160, 67, 0.18)
    A-->>C: 201 새 계정
    end
  else 들어가지 않음
    U->>D: 같은 ref 계정 읽기(고객·은행)
    alt 있고 용도가 같음
      rect rgba(56, 139, 253, 0.16)
      A-->>C: 200 기존 계정(멱등)
      end
    else 있고 용도가 다름(고객 계정 포함)
      rect rgba(218, 54, 51, 0.18)
      A-->>C: 409 CONFLICT(PURPOSE_MISMATCH)
      end
    end
  end
```

- 요청 값 확인: 요청 본문(JSON)의 `externalAccountId`·`purpose`(틀리면 400 `VALIDATION_FAILED`). 은행 용도는 용도 목록에서 `accountTypes`에 `BANK`가 있는 코드다.
- 벤더를 부르지 않는다.
- 고객·은행 계정을 통틀어 ref 하나에 계정 하나다. 고객 계정이 쓰는 ref면 용도가 다르므로 409 `CONFLICT`(`PURPOSE_MISMATCH`)다.
- 동시 요청도 UNIQUE `(ext_acnt_id)`가 하나만 남긴다.
- 같은 용도 계정 개수는 제한하지 않는다(옴니버스도 여러 개). 개수 정책은 DAW-CORE가 한다.
- 출금 Pool은 네트워크마다 출금 주소들의 묶음이다. 출금용 은행 계정(`BANK_WITHDRAWAL_POOL`) 하나는 네트워크마다 그 네트워크의 계정 주소 하나를 그 네트워크 Pool 주소로 낸다(Ethereum·Base는 같은 주소, Solana는 다른 주소 — 은행 계정도 재고 구성의 네트워크 전부에 계정 주소를 받는다, 2.2절). 출금용 계정은 여러 개 만들 수 있다(개수 제약 없음). 마지막 배정 시각은 네트워크 계정 주소마다 두고(transfer.md 1절, 결정 11번 — F3 표 설계), 출금 접수 때 transfer의 요청으로 고른다(막힘·원장 잔고 조건은 transfer.md 1절).
- 은행 계정 정책(두 사람 승인 등)은 BCM 밖에서 한다.
- 요청한 사람은 DAW-CORE가 기록한다. BCM은 요청자를 받지 않는다.
- 목록 `GET /admin/accounts`, 쓸 수 있는 용도 `GET /admin/account-purposes`.

### 2.2 은행 계정 주소 발급 — `POST /admin/accounts/{accountId}/addresses`

고객 계정 발급(1.2절)과 같다(사용자 2026-11-30). 다른 점은 경로와 계정 종류뿐이다.

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST (본문 없음 또는 {})
  A->>U: 은행 계정 발급(accountId)
  U->>U: 본문 확인(있으면 빈 객체만, 틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 계정 행 잠그기(FOR UPDATE — 은행 계정 아니면 404 ACCOUNT_NOT_FOUND)
    alt 계정 주소가 없고 서비스 중인 자산이 모두 준비된 READY 재고도 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 되돌림, 경보
      A-->>C: 503 ADDRESS_STOCK_UNAVAILABLE(Retry-After)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 계정 주소가 없으면 서비스 중인 자산이 모두 준비된 READY 재고 하나 연결 + 그 재고의 네트워크 주소를 계정 주소로 저장(3.4절)
      U->>D: 계정 주소 × 그 네트워크의 서비스 목록 자산 읽기
      A-->>C: 200 items[{network, symbol, address}] — (network, symbol) 순
      end
    end
  end
```

- 본문·응답·멱등·503·동시 요청 규칙은 1.2절과 같다.
- 서비스 목록에서 빠진 조합은 응답에서도 빠진다(고객과 같음).
- 벤더를 부르지 않는다. 주소 발급 이벤트는 없다.

## 3. 계정 지갑 재고 — bcm-scheduler

단계(사용자 2026-12-02): F1은 재고 채우기·재고 연결·주소 발급(고객·은행)과 서비스 목록(첫 READY 뒤 올림)까지. 보강(3.3·3.5절, ASSIGNED 재고 계정 주소 덧붙이기, 연결·보강 경합 시험)은 F1 바로 다음 단계 F1b로, 첫 배포 전에 만들고 테스트넷에서 시험한다. 표 설계는 보강을 받을 수 있게 그대로다.

계정 하나(고객·은행)가 쓸 주소를 재고 구성(네트워크·자산 목록, 지금 Ethereum·Base × USDC·KRWK, Solana × USDC — 사용자 2026-12-02, Tron·XRP Ledger는 나중 5.14절)대로 모두 미리 만들어 둔다. 재고 하나 = 계정 하나분. 재고에는 풀·주소 역할이 없고 연결할 때 계정에서 정해진다.

| 벤더 | 재고 하나에 들어가는 것 | 1단계 — bulk | 2단계 — 빠진 것 하나씩 |
|---|---|---|---|
| Fireblocks | vault 하나(기본 자산 Ethereum·Base·Solana) + 토큰 wallet(USDC 3·KRWK 2) | bulk vault(기본 자산 전부) | vault마다 토큰 wallet 만들기 |
| Dfns | EVM 키와 Ethereum·Base 지갑, Solana 키와 Solana 지갑 | Ethereum bulk·Solana bulk(같은 회차 안 순번끼리 짝) | EVM 키로 Base 지갑 만들기 |

- 재고의 자원(vault·키 자원·네트워크 자원·자산 자원)은 늘 재고에 딸린다. 연결(3.4절) 때 그 재고의 네트워크 주소를 계정 주소 표(5.9절)에 넣는다. 자원은 옮기지 않고, 계정 주소의 출처 재고(`stck_no`)로 찾는다(서명할 vault·키).
- 2단계 호출은 3.2·3.3절(시도 기록, 벤더 호출 하나, 복구 조회 없음 — 완료 아니면(한도 초과 429 제외) 연결 전 재고는 버리고, 연결된 재고는 새 요청으로 다시·'이미 있음' 거절 때만 한 번 조회).
- 재고 행을 넣을 때 그때의 재고 구성(네트워크·자산 목록)을 행에 고정한다. 1·2단계 대상과 READY 판정은 행의 구성만 쓴다(설정이 바뀌어도 만드는 중인 재고(PENDING)는 그 구성대로).
- READY는 행에 고정한 구성이 다 찬 재고다. 재고 구성에 조합을 더할 때는 3.5절.
- 벤더를 부르는 것은 `bcm-scheduler`뿐이다.

### 3.1 재고 채우기

핵심: 재고(계정 하나에 줄 지갑 묶음)마다 갖출 (네트워크, 자산) 가운데 빠진 것을 찾아 벤더에 만든다. 처음엔 bulk로 vault·키와 첫 지갑을 한꺼번에(1단계), 남은 것은 재고마다 하나씩(2단계). 다 차면 READY. 새 체인·자산 더하기(보강, F1b)도 같은 '빠진 것 하나씩 만들기'다.

정상 흐름(두 벤더 공통)과 벤더별 1단계는 그림으로, 예외는 표로 정리한다. 화살표 글은 짧게 두고 세부는 그림 아래 목록에 둔다.

#### 정상 흐름

```mermaid
sequenceDiagram
  autonumber
  participant X as BCM(bcm-scheduler)
  participant D as DB
  participant V as 벤더

  X->>D: lease 잡기
  X->>D: 모자란 수 세기
  X->>D: PENDING 재고 행 넣기(+ 갖출 목록·bulk 작업 행) — 커밋
  note over X,V: 1단계 — bulk(벤더마다 다른 점은 아래 그림)
  X->>D: bulk 요청 적기 — 커밋
  X->>V: bulk 시작
  V-->>X: 작업 id
  X->>D: 작업 id 저장
  note over X,V: 다음 주기부터는 매번 새로 lease를 잡은 뒤 조회
  X->>V: 작업이 끝났는지 확인·결과 받기
  rect rgba(46, 160, 67, 0.18)
  X->>D: 결과를 재고에 붙이기(vault·키·지갑·주소)
  end
  note over X,V: 2단계 — 빠진 것 하나씩(3.2절)
  X->>V: 빠진 자원 하나씩 만들기
  X->>D: 다 찬 재고 READY
  X->>D: 보강(F1b)·서비스 목록 올리기
  X->>D: lease 놓기
```

- 언제 채우나:
  - `bcm-scheduler`가 간격마다 확인한다.
  - 아직 만드는 중인 재고(PENDING)가 있으면 새로 넣지 않고 그 재고의 벤더 작업 상태를 보고 이어서 처리한다(아직 도는 중이면 다음 주기에 다시).
  - 없으면 바로 줄 수 있는 재고가 기준(목표 수 × 채우기 시작 비율) 이하일 때만 목표 수까지 채운다. 처음(재고 0)도 같은 규칙이다.
  - 바로 줄 수 있는 재고는 3.4절이 고를 수 있는 것이다 — READY 재고 가운데 서비스 중인 자산이 모두 준비된 것만 센다.
    - 준비됨: 그 재고 지갑에 그 자산이 벤더에 만들어져 `bcm_ast_rsrc_m`에 행이 있음.
    - 예: 서비스 목록이 (Ethereum, USDC)·(Base, KRWK)면 두 자산이 모두 준비된 재고만 센다. 하나라도 없는 재고는 발급에 쓸 수 없으므로 세지 않는다(보강이 채움).
    - 아직 서비스에 올린 자산이 없으면(서비스 목록이 빔) 따질 자산이 없으므로 READY 재고를 모두 센다.
- 겹치지 않게:
  - 채우기는 벤더마다 한 번에 하나만 진행한다.
  - lease 잡기: 채우기 작업 행은 연결 환경 행의 lease 칼럼이다(행이 없으면 만든다).
    - 연결 환경 행: 5.10절 — 배포 하나에 벤더 하나라 하나.
  - 선점: lease가 비었거나 만료된 행만 조건부 UPDATE로 새 토큰·만료 시각(지금 + 5분)을 쓴다. 선점하지 못하면 끝낸다.
  - 작업 id 저장(`bcm_stck_bat_m.job_id`)·결과 반영·READY·lease 놓기는 모두 내 토큰일 때만 한다.
  - 채우기 반영은 채우기 작업 행의 토큰 확인과 같은 트랜잭션에서, 상태 PENDING인 재고만 바꾼다. READY·ASSIGNED·DISCARDED 재고는 덮어쓰지 않는다(보강 반영은 3.5절).
  - 응답 기록은 토큰과 상관없이 남긴다(목록 조회는 예외 — 5.7절).
- 만드는 순서: 넣기 → 1단계 bulk → 2단계 하나씩 → READY → 보강·서비스 올리기 → lease 놓기
  - PENDING 재고 행 넣기: 넣는 수는 목표 수 − 바로 줄 수 있는 재고 수다.
    - 새 회차 번호 `rnd_no`(시퀀스), 회차 안 순번 `rnd_seq` 0부터.
    - 지금 재고 구성을 갖출 목록(`bcm_stck_cmps_l`)으로 행에 고정한다.
    - 같은 `rnd_no`로 벤더 bulk 작업 행(`bcm_stck_bat_m`)을 함께 넣어 커밋한다.
  - 1단계 bulk: 재고 행을 먼저 커밋하고, bulk 요청 기록(시도)은 보내기 직전에 따로 커밋한다.
    - 시도: 요청 바이트·멱등 키·이름 접두어 = 시도 키·첫 전송 시각.
    - 시도가 있으면 보냈을 수 있다고 본다. 다시 보낼 때는 저장한 요청만 쓴다.
    - 작업 상태는 작업 id가 있으면 다음 주기마다 조회한다.
  - 2단계 하나씩(3.2·3.3절): 1단계 자원이 다 있는 재고마다, 재고 행에 고정한 갖출 목록에서 1단계가 만들지 않은 빠진 자원마다 시도 기록을 커밋한 뒤 만들고, 자원을 저장한다(내 토큰일 때만).
    - 빠진 자원: Fireblocks 토큰 wallet, Dfns bulk 밖 네트워크 지갑 — 지금 Base.
  - READY: 재고 구성(갖출 목록)이 다 찬 재고만 바꾼다(내 토큰·상태 PENDING일 때만).
  - 보강(3.5절, F1b)은 READY 수와 상관없이 같은 선점에서 한다. 서비스 목록 올리기는 5.8절.
  - lease 놓기는 5.10절 해제(위 내 토큰 규칙, 끊긴 선점은 아래 예외).
- 설정·한도:
  - 목표 수는 1 이상, 벤더 bulk 한 번의 상한 이하여야 한다. 넘으면 기동을 거절한다(PENDING 행을 만들기 전).
    - 상한: Fireblocks 10,000 — FB-VAULT-08, Dfns count 1~1,000,000 — DFNS-WALLET-06, 온프렘 마스터 키당 파생 키 1,000,000 — DFNS-ANS-01.
  - 설정: 확인 간격, 목표 수(바꿀 수 있음), 채우기 시작 비율(10~30%), 재고 구성(네트워크·자산 목록), 발급 503의 `Retry-After`(초), 벤더 호출 시간 한도.
    - 벤더 호출 시간 한도: 1분 미만 — lease 만료 1분 전 규칙, 넘으면 기동 거절.

#### 벤더별 1단계

```mermaid
sequenceDiagram
  autonumber
  participant X as BCM(bcm-scheduler)
  participant D as DB
  participant V as 벤더

  alt Fireblocks — vault bulk 하나
    X->>V: vault bulk 시작(이름 nm_prfx-stck_no, 기본 자산 함께)
    X->>V: 작업 상태 — Success면 결과의 vault
    X->>D: 이름을 맞춰 vault id·기본 자산 주소 저장
  else Dfns — EVM·Solana 작업 둘
    loop 작업마다(Ethereum, Solana)
      X->>V: 접두어로 지갑 bulk 시작
      X->>V: 작업 상태 — Completed면 지갑 목록(쪽 끝까지)
      X->>D: 이름을 맞춰 키·지갑·주소·마스터 키 id 저장
    end
  end
```

- Fireblocks: vault bulk 요청은 `names` = `nm_prfx`-`stck_no`, `baseAssetIds` = 재고 구성의 기본 자산이다. 요청에 Idempotency-Key를 넣는다. 이름은 벤더 유일 키가 아니라(FB-VAULT-02·FB-VAULT-09) 시도마다 다른 접두어를 넣는다. Success면 작업 결과의 vault를 이름으로 재고 행에 맞춘다.
- 결과는 그 작업의 예상 이름 전체와 대조해 재고 행에 맞춘다 — Fireblocks는 `nm_prfx`-`stck_no`, Dfns는 그 작업 회차(`rnd_no`)의 재고마다 `nm_prfx` + `rnd_seq`(번호는 Dfns가 0부터 붙인다).
- Fireblocks 토큰 wallet은 bulk에 넣을 수 없어 2단계에서 만든다(FB-VAULT-14).
- Dfns: Ethereum bulk와 Solana bulk가 각각의 시도다(요청은 네트워크·count·이름 접두어). Dfns bulk 시작에는 멱등 키가 없다. bulk 작업마다 마스터 키를 새로 만들고 지갑 이름은 접두어 뒤에 0부터 번호가 붙는다(DFNS-WALLET-22). 재고 행은 (EVM 시도, 회차 안 순번 `rnd_seq`)와 (Solana 시도, 회차 안 순번 `rnd_seq`)로 두 지갑에 짝지어진다 — Ethereum 작업과 Solana 작업의 같은 번호(같은 `rnd_no`·같은 `rnd_seq`)를 한 재고로 묶는다. 두 쪽 1단계 자원이 다 있는 재고만 2단계로 간다. 두 bulk 작업은 각각 시작·추적한다(그림의 반복은 작업마다라는 뜻 — 한 작업이 끝나야 다음을 시작하는 것이 아님). 두 쪽 자원이 모두 필요한 때는 그 재고가 2단계로 갈 때다.
- Dfns 작업 지갑 목록은 5.7절 목록 조회 규칙대로 한 선점 안에서 첫 쪽부터 끝까지 읽고, 끝까지 읽은 뒤에만 전체 결과로 이름 중복(같은 이름의 서로 다른 지갑 id)·누락을 판단하고 반영한다(중간에 429면 읽은 것을 버리고 대기 뒤 첫 쪽부터).
- Dfns Base 지갑은 2단계에서 EVM 키로 만든다(같은 주소 DFNS-WALLET-23).

#### 예외

| 경우 | 하는 일 |
|---|---|
| lease를 잡지 못함 | 이번 주기는 끝 |
| 아직 만드는 중인 재고(PENDING)가 있음 | 새로 넣지 않고 그 재고를 이어서 처리한다(1·2단계 — 벤더 작업이 아직 도는 중이면 다음 주기에 다시 조회) |
| 만드는 중인 재고(PENDING)가 없고 바로 줄 수 있는 재고가 기준보다 많음 | 새로 만들지 않음 — 보강만(3.5절) |
| 작업 id가 없음 — 시작 시도 기록도 없음 | 아직 보내지 않은 것 — 정상 흐름대로 처음 보낸다(5.3절) |
| 작업 행에 작업 id가 없고, 같은 시도의 시작 응답 기록에 작업 id가 있음(lease를 잃은 실행자가 받은 응답 등) | 새 토큰 소유자가 그 값으로 저장하고 조회를 이어 간다 |
| 시도는 있는데 작업 행과 그 시작 응답 기록 모두에 작업 id가 없음 — Fireblocks, 첫 전송 뒤 24시간 안 | 저장한 요청을 같은 Idempotency-Key로 다시 보내고 받은 작업 id를 저장 |
| 같은 경우 — Fireblocks 24시간 지남, Dfns(보냈는지 모름) | 다시 보내지 않음 — PENDING 그대로, 경보(운영자 처리, 5.11절) |
| Fireblocks 작업 Error·Canceled·Pending Approval | 실패로 닫지 않음 — 재고 행은 PENDING 그대로, 경보(운영자 판단). 뒤에 Success가 되면 작업 결과의 vault를 이름으로 맞춘다 |
| Dfns 작업 PartiallyCompleted·Failed | 만들어진 지갑만 맞춰 저장, 나머지는 PENDING 그대로, 경보 |
| 한도 초과(429) | 재고를 버리지 않음 — 이번 선점의 남은 벤더 호출을 멈추고, ③ 마무리의 완성 표시·서비스 올리기만 한 뒤 lease를 비우지 않고 대기(3.2절) |
| lease 만료 1분 전 | 새 벤더 호출을 시작하지 않음 — 진행 중 호출을 반영하고 ③ 마무리의 완성 표시·서비스 올리기를 한 뒤 일반 해제한다(429면 위 대기 규칙) |
| lease 만료(넘겨받음) | 다른 scheduler가 새 토큰으로 같은 회차를 이어받는다 |
| 2단계 완료 아님(429 제외) | PENDING·READY 재고는 버림(DISCARDED). ASSIGNED 재고(보강)는 '이미 있음'이면 그 선점에서 한 번 조회(3.3절), 그 밖의 완료 아님이면 다음 선점에서 새 요청(3.2·3.3절) |
| 맞추지 못한 PENDING 재고(종결된 작업의 미생성분, 작업 행·시작 응답 모두에 id가 없어 자동으로 이어 갈 수 없는 시작 — Dfns 또는 Fireblocks 첫 전송 뒤 24시간 지남) | 운영자 처리(5.11절) |

- 만료 뒤에는 다른 scheduler가 새 토큰으로 같은 회차를 이어받는다. 이전 토큰으로는 회차·시도 생성, 결과 반영, 선점 해제를 하지 못한다. 2단계를 도는 중 토큰이 바뀌었으면 다음 호출을 하지 않는다.
- 만료 1분 전부터는 새 벤더 호출을 시작하지 않는다(사용자 2026-12-03):
  - 시도 행을 만드는 호출(bulk 시작·`CREATE`)은 시도 기록을 커밋하기 전에 본다. 커밋했으면 다시 보지 않고 보낸다.
  - 시도 행이 없는 호출(같은 키 bulk 재전송·작업 조회·목록 조회의 각 쪽)은 보내기 직전에 본다.
  - 진행 중 호출의 결과 반영과 ③ 마무리의 완성 표시·서비스 올리기(아래)까지만 하고 일반 해제한 뒤 끝낸다. 남은 일은 다음 주기 선점이 위 이어받기 규칙대로 한다. 읽던 목록 조회는 버리고 경보한다(5.7절, 반복되면 5.11절).
  - 429 대기(5.10절)는 따로다 — 429면 지금처럼 해제하지 않는다. lease 연장은 없다.
- 선점이 끊겨도(만료 1분 전 경계·429) 벤더 호출이 없는 ③ 마무리의 완성 표시(PENDING→READY)와 서비스 올리기는 하고 끝낸다(사용자 2026-12-08). 보강은 하지 않는다 — Dfns가 벤더 호출 없이 자산 행만 넣는 경로(3.5절)까지 보강 전체를 건너뛴다. 서비스 올리기는 이미 커밋된 자원으로 5.8절의 두 조건을 조합마다 검사한다. 둘 다 지금처럼 내 토큰일 때만 한다. 만료 1분 전이면 그 뒤 일반 해제, 429면 해제하지 않는다(지금 규칙).
  - 1분은 진행 중 호출을 끝낼 여유다. 이것으로 줄이는 것은 정상 진행이 5분을 넘겨 넘겨받을 때의 겹침이고, 커밋·응답 기록이 늦거나 실행자가 멈추면 그보다 먼저 넘겨받을 수 있다. 그때 2단계 `CREATE`는 결과가 빈 시도 규칙(3.2절)으로 간다(PENDING·READY 재고는 버려질 수 있음, ASSIGNED는 다음 선점에서 새 요청 — 지갑이 둘이면 3.3절). bulk 시작은 위 벤더별 규칙(Fireblocks 24시간 안 같은 키 재전송, Dfns 다시 보내지 않고 PENDING·경보)이다.
- Fireblocks: 같은 Idempotency-Key 재전송은 첫 전송 뒤 24시간 안에서만 한다(FB-IDEMP-01). 그 뒤에도 작업 id가 없으면 Dfns와 같이 다시 보내지 않고 PENDING 그대로·경보, 운영자가 처리한다(5.11절 — 사용자 2026-12-02, 이름 조회 복구 뺌).
- Dfns bulk 시작은 응답을 잃으면 다시 보내지 않고 경보한다(같은 접두어 지갑들이 생겼는지는 운영자가 본다).
- 1단계의 한도 초과(429)도 3.2절과 같이 재고를 버리지 않고, 이번 선점의 남은 벤더 호출을 멈춘 뒤 `Retry-After`가 지난 다음 주기에 이어 간다(사용자 2026-12-02). 작업 상태 조회·지갑 목록 조회(읽기)는 다음 주기에 다시 읽는다. bulk 시작은 새 요청을 만들지 않는다 — bulk는 같은 대상에 둘이 생기는 것을 막는 장치가 없다(이름은 유일 키가 아님 FB-VAULT-09). Fireblocks는 지금 규칙대로 24시간 안 같은 Idempotency-Key로 다시 보낸다(첫 응답 429가 저장돼 다시 돌아오는지는 확인 못 함 — 24시간이 지나면 작업 id 없음 분기로 PENDING·경보). Dfns bulk 시작은 429여도 보내지 않은 것으로 보지 않는다 — 지금대로 다시 보내지 않고 PENDING·경보(운영자 처리, 5.11절).
- 2단계가 완료 아니면(3.2절) PENDING·READY 재고는 같은 트랜잭션에서 버리고(DISCARDED), ASSIGNED 재고(보강)는 '이미 있음'이면 그 선점에서 한 번 조회하고, 그 밖의 완료 아님이면 다음 선점에서 새 요청으로 다시 만든다(3.3절). 한도 초과(429)는 버리지 않는다(3.2절).
- 맞추지 못한 PENDING 재고(종결된 작업의 미생성분, 작업 행·시작 응답 모두에 id가 없어 자동으로 이어 갈 수 없는 시작 — Dfns 또는 Fireblocks 첫 전송 뒤 24시간 지남)는 운영자가 처리한다(2단계 처리는 3.2절): 확인한 작업 id를 벤더 bulk 작업 행에 넣어 이어받게 하거나, 그 재고를 DISCARDED로 닫는다. PENDING이 없어지면 다음 주기에 새 회차를 시작한다. 확인할 것과 푸는 방법은 5.11절.

### 3.2 2단계 벤더 호출 하나 (복구 조회 없음 — 사용자 2026-11-30)

그림은 정상 흐름 하나, 갈래는 아래 표.

#### 정상 흐름

```mermaid
sequenceDiagram
  autonumber
  participant X as BCM(bcm-scheduler)
  participant D as DB
  participant V as 벤더

  X->>D: 시도 기록 — 커밋
  X->>V: 만들기(저장한 요청)
  V-->>X: 자원·주소
  X->>D: 응답 기록
  rect rgba(46, 160, 67, 0.18)
  X->>D: 자원 저장 + 결과 DONE
  end
```

#### 예외

호출 결과를 반영할 때는 토큰을 먼저 확인한다. 토큰이 다르면 응답만 기록하고 끝낸다(아래 다른 줄은 내 토큰일 때).

| 경우 | 하는 일 |
|---|---|
| lease를 잃음(토큰 다름) | 아무것도 바꾸지 않음(응답 기록만 남음) |
| 한도 초과(429) | 한 트랜잭션: 응답 기록 + 결과 `FAILED`(재고 상태 그대로) + lease 만료 = 지금 + `Retry-After`(모르면 60초), 해제 안 함. 이번 선점의 남은 벤더 호출 없이(③ 마무리의 완성 표시·서비스 올리기는 함 — 3.1절) 끝 — 대기 뒤 선점에서 재고가 PENDING·READY·ASSIGNED이고 대상 자원이 여전히 없으면 새 요청 |
| 이미 있음(Fireblocks 1026, Dfns 오류 코드 없는 400) | `CREATE` 결과는 `FAILED`(완료 아님) — PENDING·READY 재고는 조회 없이 버리고, ASSIGNED 재고만 3.3절대로 한 번 조회 |
| 그 밖 완료 아님(거절·결과 모름·응답 없음·주소 이상) | 결과 `FAILED` — PENDING·READY면 재고 버림, ASSIGNED면 그대로(다음 선점에서 새 요청, 3.3절) |
| 결과가 빈 시도(시도 커밋 뒤 반영 전에 실행자가 죽음) | 다음 선점이 저장된 응답 기록으로 판단(아래) |

- 시도 기록은 요청 바이트·멱등 키다. 생성 호출은 `provider-account`가 저장한 요청으로 트랜잭션 밖에서, 벤더 호출 시간 한도 안에서 보낸다.
- 받은 응답이 있으면 응답 기록을 남긴다 — 429는 위 한도 초과 줄처럼 토큰 잠금 뒤 결과·만료와 한 번에 남기고, 토큰을 잃었으면 응답만 남긴다.
- 반영(자원 저장·결과)은 채우기 작업 행의 lease 토큰이 내 것일 때만 한다(그 행을 `FOR UPDATE`로 잠가 확인, 5.10절). 자원은 늘 재고에 딸린다(보강 반영은 3.5절).
- 응답 기록은 lease와 상관없이 남긴다(목록 조회는 예외 — 5.7절).
- 완료는 벤더가 자원과 주소를 돌려주고 주소 검사(5.5절)를 통과한 것만이다. 네트워크 지갑(Fireblocks 기본 자산 wallet, Dfns 지갑)은 형식과 다른 재고 주소와 안 겹침을 보고, Dfns는 응답에 지갑 id가 있고 응답의 `network`·`signingKey.id`가 저장한 요청과 같음도 본다(DFNS-WALLET-10). Fireblocks 토큰 wallet은 여기에 같은 재고·같은 네트워크 기본 주소와 같음을 더 본다. 그 밖은 모두 완료 아님이다. 복구 조회는 하지 않는다.
- provider는 완료 아님 가운데 '이미 있음'(3.3절 조회 대상)과 한도 초과(HTTP 429, `Retry-After`)를 따로 돌려준다. DB의 `CREATE` 결과는 `DONE`·`FAILED` 둘 그대로다(한도 초과도 `FAILED` — 응답 기록의 `http_status` 429로 가른다).
- 한도 초과(429)는 재고를 버리지 않는다(사용자 2026-12-02):
  - 지금 소유자가 받으면 한 트랜잭션(채우기 작업 행을 내 토큰으로 잠근 뒤)에서 `lease_expr_dttm` = 지금 + `Retry-After`(초, 없으면 60초)를 쓰고 일반 해제를 건너뛴다(5.10절). 같은 트랜잭션에서 그 호출 행이 있으면 응답을 그 행에 남기고, `CREATE`일 때만 결과를 `FAILED`로 닫는다(재고 상태 그대로). 기록하지 않는 bulk 작업 상태 조회와 목록 조회(끝까지 읽기 전에는 호출 행이 없음, 5.7절)의 429는 lease만 바꾼다. 그 선점의 남은 벤더 호출(1·2단계·보강·조회 모두)은 하지 않는다. 그 시각 전에는 어느 scheduler도 선점하지 않는다.
  - 60초는 두 벤더 문서의 한도 창이다(Dfns 60초 창, Fireblocks 분 단위 — [Dfns Rate Limits](https://docs.dfns.co/api-reference/rate-limits), [Fireblocks Rate Limiting](https://developers.fireblocks.com/reference/rate-limiting)). `Retry-After` 값은 DB에 두지 않는다.
  - 토큰을 잃은 실행자가 받은 429는 이미 커밋한 호출 행이 있을 때만 응답 기록으로 남는다(5.10절). 새 소유자가 결과가 빈 시도를 저장된 429로 닫을 때(아래)는 `Retry-After`를 알 수 없어 지금 + 60초로 둔다. 응답이 남기 전·남은 뒤 새 소유자가 먼저 보낸 호출은 이 대기를 지키지 못할 수 있다(지킬 수 있는 범위는 저장된 429를 본 뒤부터).
  - 대기가 끝난 뒤 선점에서, 429로 `FAILED`가 된 대상은 새 시도를 만들 때 그 재고의 지금 상태가 PENDING·READY·ASSIGNED이고(대기 중 DISCARDED가 됐으면 보내지 않음) 그 대상 자원이 여전히 없으면 새 `CREATE` 하나를 보낸다(새 시도 행, Fireblocks는 새 Idempotency-Key — 같은 키는 24시간 첫 응답을 돌려줌 FB-IDEMP-01). 선점 하나에 대상 하나 규칙(5.7절) 안이고, 앞 선점의 시도를 닫는 일은 이 한 번에 세지 않는다.
  - 다시 보낸 응답에도 3.2절 분기를 모두 적용한다(완료·이미 있음·한도 초과·그 밖 완료 아님). '이미 있음'이면 지금 규칙대로 PENDING·READY 재고는 버리고, ASSIGNED는 3.3절 조건으로 한 번 조회한다.
- 429를 버리지 않는 근거는 '429면 처리 안 함'이 아니라 같은 대상에 자원이 둘 생기지 않는 장치다 — Fireblocks는 같은 vault·asset id의 wallet(기본 자산·토큰) 하나라 이미 있으면 1026(FB-VAULT-03), Dfns는 같은 기존 `signingKey.id`·네트워크의 지갑 하나(DFNS-WALLET-07)라 이미 있으면 오류 코드 없는 400(DFNS-WALLET-11 — 원 본문 미확인이라 다른 400과 가를 수 없음, 3.3절과 같은 조건). 이 장치가 막는 것은 같은 대상의 자원 수이고, 다시 보낸 응답이 또 429·5xx·응답 없음일 수 있다. 새 키 만들기·HD 파생(Dfns)은 이 범위 밖이다(5.14절). '이미 있음'이면 지금 규칙대로 PENDING·READY 재고는 버리고 ASSIGNED는 3.3절대로 한 번 조회한다. 429 뒤 재전송이 200이었던 직접 시험(FB-VAULT-22·FB-VAULT-23·DFNS-WALLET-26)은 참고일 뿐 판단 근거로 쓰지 않는다.
- 이미 있는 자원을 다시 만들 때의 거절 — Fireblocks 1026(FB-VAULT-03), Dfns 같은 키·네트워크로 다시 만들 때 SaaS sandbox에서 본 오류 코드 없는 400(DFNS-WALLET-11, direct-test — 원 본문 미확인) — 도 완료 아님이다. PENDING·READY 재고는 조회 없이 버리고, ASSIGNED 재고만 3.3절대로 한 번 조회한다.
- PENDING·READY 재고의 완료 아님(한도 초과 429 제외): 같은 트랜잭션에서 그 재고 행을 `FOR UPDATE`로 잠그고 `PENDING·READY → DISCARDED`(조건부). 발급(3.4절, READY일 때만 연결)과 차례가 정해져, 버리기가 먼저면 그 재고는 연결되지 않는다. 연결이 먼저면 ASSIGNED 규칙(3.3절)으로 간다. 모자란 재고는 다음 채우기가 새로 만든다.
- 결과가 빈 시도(시도 커밋 뒤 반영 전에 실행자가 죽음)는 다음 선점이 저장된 응답 기록으로 판단한다. 저장된 응답에 위 완료 검사를 먼저 적용하고, Fireblocks 자산 wallet은 요청 asset id가 지금 대응과 같은지도 본다. 통과하면 자원과 `DONE`을 함께 저장하고 그 대상은 끝난다. 저장된 응답이 429면 한도 초과로 닫는다(`FAILED`, 재고 그대로) — 그 선점은 남은 벤더 호출 없이(③ 마무리의 완성 표시·서비스 올리기는 함 — 3.1절) lease 만료를 지금 + 60초로 두고 끝나며, 그 대상은 대기 뒤 선점에서 새 요청. 응답이 없거나 통과하지 못하면 완료 아님으로 닫는다 — PENDING·READY는 버리고, ASSIGNED는 그 선점에서 지금 id로 새 요청을 보낸다(3.3절).
- 벤더 지갑 상태 칸은 관찰로만 남기고 판단에 쓰지 않는다.

### 3.3 연결된 재고 보강의 다시 만들기·'이미 있음' 뒤 조회 (사용자 2026-11-30) (F1b — F1 다음 단계, 첫 배포 전)

대상: ASSIGNED 재고 보강(새 네트워크 지갑, 기존 네트워크 토큰 — Fireblocks 토큰 wallet 포함).

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  note over U,D: 채우기 작업 선점마다, 그 재고에 그 조합 자원이 아직 없으면
  U->>V: 새 CREATE(3.2절 — 시도 기록 커밋 뒤, Fireblocks만 새 Idempotency-Key)
  alt 완료
    U->>D: 자원 저장 — 끝
  else '이미 있음' 거절(Fireblocks 1026, Dfns 오류 코드 없는 400)
    U->>P: 그 vault·키의 그 네트워크(자산) 지갑 조회 — 첫 쪽부터 마지막 쪽까지 한 번에(5.7절 목록 조회 규칙)
    P->>V: Fireblocks 자산 wallet 주소 목록 / Dfns 지갑 목록(그 키·네트워크)
    alt 중간에 한도 초과(429)
      U-->>U: 읽은 것을 버림, 1026을 받은 CREATE는 FAILED 그대로 — 3.2절 대기 시각 기록 → 내 토큰이면 ③ 완성 표시·서비스 올리기(3.1절) → 해제 없이 끝, 대기 뒤 만들기부터
    else 중간에 그 밖 실패(오류·응답 없음·같은 커서 다시)
      U-->>U: 읽은 것을 버림, 경보 — 다음 선점에서 만들기부터
    else 끝까지 읽음
      U->>D: 한 트랜잭션(내 토큰일 때만): 조회 호출 행(EXIST_FIND) + 쪽마다 응답 행 + 붙이는 조건을 통과하면 자원 저장(끝), 없음·여럿·주소 다름이면 경보만 — 다음 선점에서 만들기부터
    end
  else 한도 초과(429)
    U-->>U: 3.2절 대기 시각 기록 → 내 토큰이면 ③ 완성 표시·서비스 올리기(3.1절) → 해제 없이 끝 — 대기 뒤 만들기부터
  else 그 밖의 완료 아님(거절·결과 모름·응답 없음·주소 이상)
    U-->>U: 다음 선점에서 다시
  end
```

- 만들기: 그 재고에 그 조합 자원이 없으면 선점마다 대상 하나에 새 `CREATE` 하나(Fireblocks는 새 Idempotency-Key, Dfns는 멱등 키 없음)를 보낸다. 완료면 끝이다.
- '이미 있음' 거절일 때만 그 선점에서 조회를 한 차례 한다. 조회는 5.7절 목록 조회 규칙대로 첫 쪽부터 끝까지 한 번에 읽고, 중간에 실패하면 읽은 것을 버린다. Fireblocks는 1026(FB-VAULT-03)이다. Dfns는 ASSIGNED 보강 `CREATE`의 오류 코드 없는 400이면 조회한다(사용자 2026-11-30 규칙 — 같은 키·같은 네트워크 재생성이 SaaS sandbox에서 오류 코드 없는 400이었고 원 본문은 확인하지 않아 다른 400과 가를 수 없다, DFNS-WALLET-11).
- 조회 대상: Fireblocks는 그 재고의 vault id와 요청 바이트의 asset id로 자산 wallet 주소 목록을 마지막 페이지까지(FB-VAULT-04). Dfns는 지갑 목록을 끝까지 읽어 그 재고의 키(`signingKey.id`)·대상 네트워크의 지갑(DFNS-WALLET-03·DFNS-WALLET-10).
- 붙이는 조건: 후보가 딱 하나이고, 주소(정규형)가 그 재고의 기존 주소와 같다 — 같은 네트워크 기본 주소(토큰 wallet), 또는 같은 형식의 다른 네트워크 자원 주소(새 EVM 네트워크). Dfns는 지갑 id도 있어야 한다(5.5절). 5.5절 주소 검사와 3.5절 asset id 대조도 통과해야 한다. Fireblocks는 조회 응답의 주소 항목 `assetId`가 요청한 asset id와 같아야 한다(FB-SDK-04 — 같은 네트워크 다른 토큰도 같은 주소를 쓴다, FB-VAULT-20·FB-VAULT-21).
- 끝까지 읽은 조회는 호출 행·응답 행과 자원 저장(5.5·5.6절 — 새 네트워크 지갑이면 확인한 정규형 주소를 네트워크 자원(ASSIGNED면 계정 주소도)에 저장, Fireblocks 토큰 wallet이면 주소는 대조에만 쓰고 자산 행에는 주소가 없다)을 한 트랜잭션으로 커밋한다(채우기 lease가 내 토큰일 때만). 1026을 받은 `CREATE`의 결과는 `FAILED` 그대로다.
- 없음·여럿·주소 다름(비교할 같은 형식 주소가 없을 때 포함)·조회 실패(429 아닌 오류·응답 없음·같은 커서 다시)는 경보만 하고, 다음 선점에서 만들기부터 다시 한다. 조회 중 429면 3.2절 대기 뒤 만들기부터(경보는 5.11절 429 줄). 기다렸다 다시 묻기·만료 판단은 없고, 사람 처리도 없다.
- 지갑이 둘 생기면(앞 요청이 늦게 성공 등) 먼저 완료로 확인된 하나만 재고에 붙인다. 나머지는 응답 기록만 남고 자원으로 저장하지 않는다(그 주소는 누구에게도 주지 않음). 관찰 대상인지는 F4 요구 목록(3.6절).
- 버린 재고 자원과 남는 지갑은 지우지 않는다.

### 3.4 재고 연결 — bcm-api(1.2·2.2절 트랜잭션 안)

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB

  note over U,D: 1.2·2.2절 트랜잭션 — 계정 행은 이미 잠금
  U->>D: 이 벤더의 READY 재고 중 서비스 목록의 자산 행이 다 있는 것 하나 고르기(재고 번호 `stck_no` 작은 것부터 — ORDER BY stck_no … FOR UPDATE SKIP LOCKED LIMIT 1)
  alt 있음
    rect rgba(46, 160, 67, 0.18)
    U->>D: 재고 ASSIGNED(조건부 UPDATE — 상태 READY일 때만)
    U->>D: 그 재고의 네트워크 주소(5.5절)를 모두 계정 주소로 INSERT(UPDATE 뒤 따로 낸 SQL로 읽음)
    end
  else 없음
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 503(1.2절) — 되돌림, 경보(재고 없음)
    end
  end
```

- 재고가 없으면 503이다. 벤더를 불러 바로 만들지 않는다.
- 서비스 목록이 비어 있으면 재고를 고르지 않고 503이다(첫 READY 전환 뒤 처음 서비스에 올리기 전).
- 고르는 순서: 재고 번호(`stck_no`) 작은 것부터 — `ORDER BY stck_no … FOR UPDATE SKIP LOCKED LIMIT 1`(사용자 2026-12-02). 다른 발급이 잠근 재고는 건너뛴다.
- 계정 행 잠금, 재고 연결, 계정 주소 INSERT는 한 트랜잭션이다. 잠금 순서는 계정 행 → 재고 행이다. 연결 UPDATE가 0행이면 전체를 되돌린다.
- 계정 주소는 재고 행을 잠근(UPDATE) 뒤 따로 낸 SQL로 그 재고의 네트워크 자원에서 읽는다. 발급·보강·입금 재판정 트랜잭션은 `READ COMMITTED`다(잠근 뒤 문장이 직전 커밋을 봄). 보강(3.5절)도 재고 행을 잠그고 네트워크 자원을 넣으므로, 연결 전에 커밋된 네트워크는 여기서, 연결 뒤에 더한 네트워크는 보강이 계정 주소로 넣는다. F1 경합 시험에서 보강이 먼저 커밋한 경우와 연결이 먼저 커밋한 경우를 모두 확인한다.
- 재고 하나는 계정 하나에만 간다 — `READY → ASSIGNED` 조건부 UPDATE는 재고마다 한 번만 성공하고, 연결한 재고는 다른 계정에 다시 연결하지 않는다. 계정 주소 UNIQUE `(ntwk_cd, wllt_addr)`(5.9절)가 한 주소가 두 계정에 붙는 것을 막는다.
- 계정 하나에 재고 하나다. 계정 주소가 있는 계정은 재고를 고르지 않는다(계정 행 잠금 아래에서 확인 — 따로 제약을 두지 않는다). 보강이 계정을 찾을 때 계정 주소의 `stck_no`를 쓴다.

### 3.5 재고 구성에 조합을 더할 때 (F1b — F1 다음 단계, 첫 배포 전)

- 재고 구성과 서비스 목록(`GET /assets`)은 따로 둔다. 서비스 목록은 재고 구성 안에 있다.
- 조합을 더하는 순서: 재고 구성에 더함 → `bcm-scheduler`가 READY·ASSIGNED 재고 모두에 빠진 자원을 2단계로 만듦(보강) → 보강이 다 끝나면 서비스 목록에 올림. 올리는 방법은 5.8절. 만드는 것은 `bcm-scheduler`뿐이다.
- 보강은 채우기 작업 선점마다 READY 수와 상관없이 한다(3.1절 — 끊긴 선점(만료 1분 전 경계·429)에서는 벤더 호출 없는 Dfns 자산 행 넣기까지 하지 않음). 지금 재고 구성에 있는데 READY·ASSIGNED 재고에 없는 조합을 찾아 채우기 작업 lease 아래에서 3.2·3.3절로 만든다. Dfns는 그 재고에 그 네트워크 지갑이 이미 있으면 벤더를 부르지 않고 아래 보강 반영(재고 상태 확인)으로 자산 행만 넣는다(5.6절). 넣기 전에 lease 만료 1분 전 경계를 확인하고, 이르렀으면 남은 보강을 건너뛰고 서비스 올리기로 간다(3.1절). 지갑이 없을 때만 3.2·3.3절로 만든다. Fireblocks는 그 vault에 그 네트워크 자원(기본 자산 wallet 주소)이 없으면 먼저 기본 자산 wallet을 3.2·3.3절로 만들어 네트워크 자원을 저장하고, 그 뒤 토큰 wallet을 만든다.
- Fireblocks 자산 행(5.6절)은 지금 환경별 자산 대응의 asset id로 보낸 호출의 완료로만 넣는다(요청 바이트의 asset id와 대조). 대응이 바뀌기 전 asset id로 보낸 호출은 완료여도 자산 행을 넣지 않고 응답 기록만 남는다. Dfns 자산 행은 그 재고에 그 네트워크 지갑이 있고 지금 재고 구성에 그 조합이 있으면 넣는다(벤더 호출 없음).
- 재고 구성에 있는 조합의 환경별 asset id는 바꾸지 않는다. 자산 행에 저장한 asset id(5.6절)와 다르면 기동을 거절한다(사용자 2026-11-30). 환경별 자산을 바꿔 배포할 때는 이전 설정의 `bcm-scheduler`를 모두 멈춘 뒤 새 설정 인스턴스를 띄운다(두 설정을 함께 돌리지 않음). 바꿔야 하면 조합 빼기(아래, 나중)와 함께 정한다. 구성을 바꿀 때 PENDING이던 재고는 READY가 된 뒤 같은 규칙으로 보강된다.
- 보강 반영: 그 재고 행을 `FOR UPDATE`로 잠그고 상태가 READY·ASSIGNED일 때만 자원을 더한다(재고에 딸림). 기존 자원은 덮어쓰지 않는다. DISCARDED면 응답 기록만 남기고 자원으로 붙이지 않으며 경보한다.
- ASSIGNED 재고에 새 네트워크 자원(5.5절)을 넣을 때는 같은 트랜잭션에서 그 재고를 출처로 가진 계정(계정 주소의 `stck_no`로 찾음)에 그 네트워크의 계정 주소 행을 넣는다(그냥 INSERT — 충돌하면 자원과 계정 주소를 함께 되돌리고 경보, 받은 응답 원문은 기존 호출 id로 따로 낸 트랜잭션에 남긴다 — `EXIST_FIND` 응답은 쪽마다 이미 저장돼 있어 다시 남기지 않는다. 정상 경로에서는 재고 행 잠금 아래라 생기지 않음). 기존 네트워크에 자산만 더할 때는 계정 주소가 바뀌지 않는다.
- 서비스 목록에 올리기 전에 처음 관찰한 그 조합의 입금은 연결된 계정 주소면 관리 밖 자산(deposit.md 3.2절 1번), 연결 전 재고 주소면 3.6절이다.
- 재고 구성에서 조합을 빼는 것은 나중에 정한다.

### 3.6 연결 전 재고 주소로 들어온 입금 (사용자 2026-11-30)

- 연결 전 재고(PENDING·READY) 주소로 들어온 입금을 relay가 관찰하면 그 재고를 버린다(DISCARDED). 서비스 목록에 오르기 전후, 자산 종류와 상관없이 같다.
- 그 입금은 이벤트 없이 관찰 기록만 남긴다. 처리 방법은 나중에 정한다(운영 설계).
- 경보: 연결 전 재고 주소 입금으로 재고를 버릴 때 운영 경보를 남긴다. 이미 DISCARDED인 재고 주소에 또 들어온 입금도 경보한다. CORE 이벤트는 없다(사용자 2026-12-02, 5.12절 25번).
- 받는 주소가 계정 주소(5.9절)에 있으면 그 계정의 입금이다. 없을 때만 재고 주소(5.5절)인지 찾아 판단할 때의 재고 상태로 가린다. PENDING·READY·DISCARDED면 연결 전 입금, ASSIGNED면(그 사이 연결됨) 계정 주소를 다시 읽고 deposit.md 3.2절 표를 처음부터 적용한다(입금을 만드는 분기에서만 그 계정에 귀속, 시각을 비교하지 않음, deposit.md 3.5절).
- 폐기는 `PENDING·READY → DISCARDED` 조건부 UPDATE 하나다. 연결(`READY → ASSIGNED`, 3.4절)과 겹치면 하나만 성공한다.
  - 폐기가 먼저면 READY 전환(PENDING일 때만)과 연결(READY일 때만)은 0행이라 그 재고는 READY·연결로 가지 않는다.
  - 연결이 먼저면 폐기는 0행이고, 계정 주소를 다시 읽어 deposit.md 3.2절 표를 처음부터 적용한다.
- 버린 재고의 주소·벤더 자원은 지우지 않는다. 그 주소의 입금 관찰·기록은 계속하고, 다른 계정에 다시 연결하지 않는다.
- F4 입금 설계 요구 목록으로 넘긴 것(F1에서는 장치를 더하지 않는다):
  - 주소를 저장하기 전에 도착한 입력을 주소 저장 뒤 어떤 조건에서 다시 판단할지
  - 보강으로 READY 재고에 더한 주소로 들어온 입금
  - 다른 보류(동결·자릿수·발신자 미상·모르는 벤더 상태)가 먼저 걸린 입력
  - 다른 workspace·조직의 입력
  - relay 입금 판단과 scheduler 주소 저장·READY 전환의 차례
  - 같은 (네트워크, txHash, 받는 주소, 자산)을 연결 전 재고 주소일 때와 그 뒤에 관찰한 경우
  - 2단계 남는 지갑(3.3절 — 자원으로 저장하지 않은 지갑) 주소로 들어온 입금을 관찰할지
  - Solana 토큰 입금은 체인상 받는 주소가 토큰 계정(ATA 등)이라, 계정 주소·재고 주소 비교는 그 토큰 계정의 소유자(지갑 주소)로 맞춘다. 벤더 웹훅·조회가 지갑 주소와 토큰 계정 중 무엇으로 알려 주는지 확인한다(사용자 2026-12-02)

### 3.7 표

재고·자원·호출 표는 5절(F1 표 설계)이 정본이다.

## 4. 조회 — 벤더 안 부름

자산 목록 `GET /assets`는 [common.md](common.md) 2절.

| API | 읽는 것 |
|---|---|
| `GET /accounts/{id}`<br>`GET /admin/accounts` | 계정 표(공개 경로는 고객 계정만) |
| `GET /accounts/{id}/addresses`<br>`GET /admin/accounts/{id}/addresses` | 계정 주소 × 그 네트워크의 서비스 목록 자산(발급하지 않음 — 발급 전이면 빈 목록, 공개 경로는 고객 계정만) |
| `GET /admin/account-purposes` | 은행 계정 용도 |

## 5. F1 표 설계 (사용자 결정 반영 2026-11-27 — 줄인 안, 확정(사용자 2026-12-03))

F1 = account 모듈 + `bcm-scheduler`(계정 지갑 재고) + 은행 계정 만들기·은행 계정 주소 발급 + common의 연결 환경·서비스 목록. 코드·DDL은 확정 뒤에 쓴다.

- 이름은 전신식 약어(`bcm_<이름>_m` 지금 값, `_l` 쌓이는 기록), 감사 칼럼 없음.
- 길이: 밖 id·코드·네트워크 `VARCHAR(64)`, 벤더 id·주소·작업 id `VARCHAR(128)`, 자산 기호 `VARCHAR(32)`.
- 값이 늘 수 있는 코드(계정 종류·용도·상태·자원 종류·결과)는 CHECK에 묶지 않고 앱이 검사한다(사용자 2026-11-27). 늘지 않는 호출 종류 네 값만 CHECK(5.7절).
- 함수·트리거 없음. 상태 변경은 조건부 UPDATE(바뀐 행 수로 판단). 쌓기만 하는 표·칼럼은 INSERT·SELECT 권한만, 바꾸는 칼럼만 칼럼 단위 UPDATE 권한.
- F1 표는 행을 지우지 않는다. FK는 모두 `ON DELETE RESTRICT`(지우지 않는 데이터), FK 칼럼에는 인덱스(PK·UNIQUE의 왼쪽이면 따로 두지 않음).
- 표 12개(은행 계정 주소 발급 표는 2026-11-30에 뺌, 계정 주소 표는 2026-12-01에 더함). 줄이기 전(16개)과의 비교는 5.13절.
- 표마다 칼럼 표 아래 "예" 표를 둔다. 예 값은 Dfns 테스트넷 배포, 재고 구성 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA` × `USDC`·`KRWK`와 `SOLANA_DEVNET` × `USDC` 하나로 표끼리 이어진다. 주소·벤더 id는 모양만 맞춘 가짜 값이다. 괄호 값(작업 종류·자원 종류)은 코드 이름이 정본에 아직 없어 뜻만 적었다. 네트워크 코드는 openapi `NetworkId`를 따른다.

```mermaid
erDiagram
  bcm_acnt_m ||--o{ bcm_acnt_addr_m : "계정 주소(네트워크마다)"
  bcm_ntwk_rsrc_m ||--o| bcm_acnt_addr_m : "출처(stck_no, ntwk_cd, wllt_addr)"
  bcm_stck_m ||--o{ bcm_stck_cmps_l : "갖출 목록(넣을 때 고정)"
  bcm_stck_m }o--o{ bcm_stck_bat_m : "같은 rnd_no(FK 없음)"
  bcm_stck_m ||--o{ bcm_acnt_rsrc_m : "vault·키"
  bcm_acnt_rsrc_m ||--o{ bcm_ntwk_rsrc_m : "네트워크 지갑(같은 재고)"
  bcm_ntwk_rsrc_m ||--o{ bcm_ast_rsrc_m : "자산"
  bcm_stck_m |o--o{ bcm_vndr_call_l : "2단계 호출"
  bcm_stck_bat_m |o--o{ bcm_vndr_call_l : "bulk 호출"
  bcm_vndr_call_l ||--o{ bcm_vndr_rsp_l : "응답"
```

- 호출 하나의 대상은 재고(2단계)와 벤더 bulk 작업 중 하나다(5.7절 CHECK).
- 연결 환경(`bcm_prvd_bndg_m`)·서비스 목록(`bcm_pblc_ast_m`)은 다른 표와 FK가 없다.

기능별 표 — 그 기능이 읽거나 쓰는 표(사용자 2026-11-30)

| 기능 | 표 |
|---|---|
| 계정 만들기 | `bcm_acnt_m` |
| 주소 발급(고객·은행) | `bcm_acnt_m`<br>`bcm_acnt_addr_m`<br>`bcm_stck_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_ast_rsrc_m`<br>`bcm_pblc_ast_m` |
| 재고 채우기 | `bcm_prvd_bndg_m`<br>`bcm_stck_m`<br>`bcm_stck_cmps_l`<br>`bcm_stck_bat_m`<br>`bcm_acnt_rsrc_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_ast_rsrc_m`<br>`bcm_vndr_call_l`<br>`bcm_vndr_rsp_l`<br>`bcm_pblc_ast_m` |
| 새 체인·자산 더하기 | `bcm_prvd_bndg_m`<br>`bcm_stck_m`<br>`bcm_acnt_rsrc_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_ast_rsrc_m`<br>`bcm_acnt_addr_m`<br>`bcm_vndr_call_l`<br>`bcm_vndr_rsp_l`<br>`bcm_pblc_ast_m` |
| 자산 목록 조회 | `bcm_pblc_ast_m` |

흐름 — 기능마다 무엇·왜와 덩어리(쉬운 요약). 단계마다 실행 순서대로의 동작 줄 — `조회`·`저장`(표 하나, `→` 뒤는 돌아오는 것)·`벤더`(보냄 → 돌아옴)·`메모`(그림의 메모 — 갈림 등)·`커밋`(앞 경계 — 단계 처음·벤더·커밋 — 뒤 첫 잠금(FOR UPDATE) 줄부터, 잠금 줄이 없으면 경계부터 여기까지 한 트랜잭션). 상태 바꾸기는 `READY→ASSIGNED`처럼 붙여 쓴다. 동작 줄은 정상 흐름만 적는다 — 갈래(한도 초과 429·결과가 빈 앞 시도·'이미 있음'·그 밖 완료 아님·충돌)는 덩어리 옆 절(3.1·3.2 예외 표, 3.3·3.5절)에 있다. 주소 발급은 단계가 바뀌어도 ① 계정 잠그기부터 ③ 응답 조회 뒤 커밋까지 한 트랜잭션이다. "내 토큰"은 이 실행자가 lease를 선점할 때 받은 값이다(5.10절). 규칙은 덩어리 옆 절에만 있다.

계정 만들기 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: DAW-CORE 계정 하나에 BCM 계정 하나를 만드는 일
- 왜: 주소 발급·송금이 이 계정 id로 움직이고, 같은 요청을 다시 받아도 같은 계정을 돌려주려고

① 만들기 — 1.1·2.1절
- **계정 넣기:** 같은 ref가 없으면 새 계정을 넣고, 있으면 그 계정을 돌려준다(용도가 다르면 거절)
  - 저장 `bcm_acnt_m` — 새 행(acnt_id, 종류, ext_acnt_id, 용도), 같은 ext_acnt_id가 있으면 건너뜀 → 넣은 행 수(1이면 201)
  - 커밋 — 한 문장(INSERT)
  - 조회 `bcm_acnt_m` — 0행이면 ext_acnt_id가 같은 행 → 그 계정(종류·용도가 같으면 200, 다르면 409)

주소 발급(고객·은행) — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 계정에 미리 만들어 둔 계정 지갑 재고 하나(지갑 묶음)를 붙이고 그 주소를 돌려주는 일
- 왜: 벤더를 부르지 않고 바로 답하려고(재고 하나는 계정 하나에만 간다)

① 확인 — 1.2·2.2절
- **계정 잠그기:** 같은 계정 요청이 동시에 와도 하나씩 처리하게 계정 행을 잠근다
  - 조회 `bcm_acnt_m` — acnt_id 행 잠금(FOR UPDATE) → 계정 행(경로의 계정 종류가 아니면 404)
- **이미 받은 주소 찾기:** 전에 발급했으면 새 재고를 붙이지 않고 그 주소를 그대로 쓴다
  - 조회 `bcm_acnt_addr_m` — 이 계정의 계정 주소 → 네트워크마다 주소(있으면 재고를 고르지 않음)
  - 메모 — 다음: 계정 주소가 있으면 ② 재고 붙이기를 건너뛰고 ③ 답하기 / 없으면 ② 줄 수 있는 재고 고르기

② 재고 붙이기(처음만) — 3.4절
- **줄 수 있는 재고 고르기:** 바로 줄 수 있는 재고 하나를 고른다(서비스 중인 자산이 모두 준비된 READY)
  - 조회 `bcm_pblc_ast_m` — 서비스 중인 (네트워크, 자산) → 서비스 목록(예: (Ethereum, USDC)·(Base, KRWK)·(Solana, USDC) — 비어 있으면 고르지 않고 503)
  - 조회 `bcm_ast_rsrc_m` — 서비스 중인 자산이 모두 준비된 재고 → 후보
  - 조회 `bcm_stck_m` — 후보 가운데 READY 재고 하나(stck_no 작은 것부터, FOR UPDATE SKIP LOCKED) → stck_no(없으면 되돌리고 503)
- **계정에 붙이기:** 그 재고를 "계정에 줌"(ASSIGNED)으로 바꾸고 그 주소를 계정 주소로 적는다
  - 저장 `bcm_stck_m` — stck_stcd READY→ASSIGNED와 chng_dttm을 함께(조건부 UPDATE, READY일 때만) → 바뀐 행 1(0이면 전체 되돌림)
  - 조회 `bcm_ntwk_rsrc_m` — 그 재고의 네트워크마다 주소(UPDATE 뒤 따로 낸 SQL) → (ntwk_cd, wllt_addr) 줄들
  - 저장 `bcm_acnt_addr_m` — 그 주소들을 이 계정의 계정 주소로 네트워크마다 한 행(INSERT … SELECT)

③ 답하기 — 1.2절
- **주소 목록 만들기:** 계정 주소마다 그 네트워크의 서비스 자산을 붙여 돌려준다
  - 조회 `bcm_acnt_addr_m` — 이 계정의 네트워크별 주소 → 주소 줄들
  - 조회 `bcm_pblc_ast_m` — 그 네트워크의 서비스 자산 → (network, symbol) — 주소마다 한 줄씩 붙여 (network, symbol) 오름차순으로 응답 목록 구성
  - 커밋 — 계정 잠그기부터 한 트랜잭션(503이면 되돌림), 커밋 뒤 200 반환

재고 채우기 — `bcm-scheduler`, 정해진 간격마다
- 무엇: 계정 하나에 줄 지갑 묶음을 미리 만들어 두는 일
- 왜: 벤더에서 주소 만들기가 오래 걸려, 발급 때 바로 주려고
- 핵심: 재고(계정 하나에 줄 지갑 묶음)마다 갖출 (네트워크, 자산) 가운데 빠진 것을 찾아 벤더에 만든다. 처음엔 bulk로 vault·키와 첫 지갑을 한꺼번에(1단계), 남은 것은 재고마다 하나씩(2단계). 다 차면 READY. 새 체인·자산 더하기(보강, F1b)도 같은 '빠진 것 하나씩 만들기'다.

① 준비 — 3.1절
- **일할 scheduler 하나 정하기:** scheduler가 여러 대여도 같은 일을 겹쳐 하지 않게 DB에 "지금 내가 한다" 표시(lease)를 한다
  - 저장 `bcm_prvd_bndg_m` — lease_tkn·lease_expr_dttm(지금 + 5분), 조건부 UPDATE(비었거나 만료일 때만) → 바뀐 행 1이면 선점(이때 쓴 토큰이 이번 실행의 내 토큰), 0이면 이번 주기 끝
  - 커밋 — 한 문장(조건부 UPDATE)
- **모자란 수 세기:** 바로 줄 수 있는 재고가 기준 이하일 때만 채운다
  - 조회 `bcm_stck_m` — PENDING 재고와 READY 재고 → 만드는 중인 재고(PENDING — 있으면 새로 넣지 않고 이어서 처리)·READY 재고
  - 조회 `bcm_pblc_ast_m` — 서비스 중인 (네트워크, 자산) → 서비스 목록
  - 조회 `bcm_ast_rsrc_m` — READY 재고 가운데 서비스 중인 자산이 모두 준비된 것만 센다 → 바로 줄 수 있는 재고 수
  - 메모 — 예: 서비스 목록이 (Ethereum, USDC)·(Base, KRWK)면 두 자산이 모두 준비된 재고만 센다. 하나라도 없는 재고는 발급에 쓸 수 없으므로 세지 않는다(보강이 채움)
  - 메모 — 아직 서비스에 올린 자산이 없으면(서비스 목록이 빔) 따질 자산이 없으므로 READY 재고를 모두 센다
  - 메모 — 기준 = 목표 수 × 채우기 시작 비율(설정)
  - 메모 — 다음: 만드는 중인 재고(PENDING)가 있으면 → 새로 넣지 않고, 그 재고의 벤더 작업 상태를 보고 이어서 처리(아직 도는 중이면 다음 주기에 다시) — 만들 재고 자리 넣기를 건너뛰고 ② 벤더에 만들기
  - 메모 — 없고, 바로 줄 수 있는 재고가 기준보다 많으면 → 새로 만들지 않음, ③ 마무리(보강·서비스 올리기·lease 놓기)
  - 메모 — 기준 이하면 → 만들 재고 자리 넣기(목표 수까지)
- **만들 재고 자리 넣기:** 모자란 수만큼 "만드는 중" 재고를 넣는다(한 트랜잭션)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 되돌리고 끝
  - 저장 `bcm_stck_m` — PENDING 행(목표 수 − 바로 줄 수 있는 재고 수, 새 rnd_no(시퀀스), rnd_seq 0·1·2…)
  - 저장 `bcm_stck_cmps_l` — 재고마다 갖출 목록(지금 설정 그대로 고정 — 지금 재고 구성이면 5행)
  - 저장 `bcm_stck_bat_m` — 이번 회차의 bulk 작업 행(rnd_no, bat_knd_cd, nm_prfx — 지금 구성이면 Fireblocks 1개, Dfns EVM·Solana 2개, 아직 벤더에 보내기 전)
  - 커밋

② 벤더에 만들기 — 3.1·3.2절
- **한꺼번에 만들기:** 1단계 — vault·키와 첫 지갑을 벤더에 한 번에 요청하고(bulk), 요청은 보내기 전에 적어 둔다(끊겨도 같은 요청으로 이어 가려고)
  - 조회 `bcm_stck_bat_m` — 이 회차의 작업 행과 job_id → 있으면 상태 조회로(아래 받아 적기), 없으면 아래
  - 조회 `bcm_vndr_call_l` — 그 작업의 시작 요청(BULK_START) → 없음(있으면 새 요청을 만들지 않음 — 3.1절 예외 표)
  - 조회 `bcm_stck_m` — 이 회차 재고의 stck_no·rnd_seq → 요청의 이름·개수
  - 조회 `bcm_stck_cmps_l` — 넣을 때 고정한 갖출 목록 → 요청의 대상(Fireblocks 기본 자산, Dfns 네트워크)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 되돌리고 끝
  - 저장 `bcm_vndr_call_l` — BULK_START 행(req_body·idmp_key·req_dttm, 이름 접두어가 든 요청)
  - 커밋 — 보내기 직전(lease 만료 1분 전 경계에 이르지 않았는지 확인한 뒤 — 3.1절)
  - 벤더 — bulk 시작(저장한 요청) → 작업 id(429·응답 없음은 3.1절 예외 표)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 되돌리고 기존 호출의 응답만 따로 저장한 뒤 끝
  - 저장 `bcm_vndr_rsp_l` — 응답 원문(lease_tkn)
  - 저장 `bcm_stck_bat_m` — job_id(비었을 때만 — WHERE job_id IS NULL)
  - 커밋
- **만든 것 받아 적기:** 벤더가 만든 지갑·주소를 재고에 붙인다
  - 조회 `bcm_stck_bat_m` — job_id·nm_prfx → 작업 id와 이름 접두어
  - 조회 `bcm_vndr_call_l` — 같은 작업의 BULK_START → 호출 번호(BULK_FIND가 가리킬 것)
  - 벤더 — 작업 상태 조회(다음 주기부터 작업 id가 있으면 그 주기에 새로 lease를 잡은 뒤 조회하며, 보내기 직전에 만료 1분 전 경계를 확인 — 3.1절) → Fireblocks는 Success 결과의 vault, Dfns는 Completed 상태(429·그 밖 상태는 3.1절 예외 표)
  - 벤더 — Dfns는 작업 지갑 목록 조회(첫 쪽부터 마지막 쪽까지 — 5.7절, 쪽마다 보내기 직전에 lease 만료 1분 전 확인 — 3.1절) → 지갑·키·주소
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 되돌리고 끝(목록 조회는 읽은 것 전부 버림)
  - 저장 `bcm_vndr_call_l` — BULK_FIND 행(ref_call_id = 그 BULK_START, 끝까지 읽은 뒤)
  - 저장 `bcm_vndr_rsp_l` — 결과 응답 원문(쪽마다)
  - 조회 `bcm_stck_m` — 이 회차 전체의 stck_no·rnd_seq·지금 상태 → 예상 이름 전체(nm_prfx-stck_no, nm_prfx + rnd_seq)와 대조, 상태 PENDING인 재고에만 반영(3.1절 — 그사이 버려진 재고는 다시 연결하지 않음, 3.6절)
  - 조회 `bcm_stck_cmps_l` — 그 재고에 고정한 갖출 목록 → 방금 만든 네트워크의 자산
  - 저장 `bcm_acnt_rsrc_m` — 재고마다 vault(Fireblocks) 또는 EVM·Solana 키(Dfns)
  - 저장 `bcm_ntwk_rsrc_m` — 네트워크마다 지갑과 기본 주소(Fireblocks 기본 자산, Dfns Ethereum·Solana 지갑)
  - 저장 `bcm_ast_rsrc_m` — Dfns는 지갑이 생긴 네트워크의 갖출 목록 자산 행(벤더 호출 없음)
  - 저장 `bcm_stck_bat_m` — Dfns 작업의 마스터 키 id(mstr_key_ref)
  - 커밋
- **나머지 하나씩 만들기:** 2단계 — 빠진 것 하나씩 만들기(처음 채우기의 남은 것과 보강이 같은 방식): 한꺼번에 못 만든 것을 재고마다 따로 요청한다
  - 조회 `bcm_acnt_rsrc_m` — 이 재고의 vault·키 → 한꺼번에 만든 자원(Fireblocks vault, Dfns EVM·Solana 키)
  - 조회 `bcm_ntwk_rsrc_m` — 이 재고의 네트워크 지갑 → 한꺼번에 만든 자원이 모두 있는 재고만 하나씩 만들기로(Dfns는 Ethereum·Solana 둘 다)
  - 조회 `bcm_stck_cmps_l` — 이 재고의 갖출 목록 → 한꺼번에 못 만든 대상(Fireblocks 토큰 wallet, Dfns Base 지갑)
  - 조회 `bcm_ast_rsrc_m` — 이미 준비된 자산 → 아직 없는 대상
  - 조회 `bcm_vndr_call_l` — 이 대상의 결과가 빈 앞 시도 → 없음(있으면 3.2절 '결과가 빈 시도'대로 먼저 처리)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 되돌리고 끝
  - 저장 `bcm_vndr_call_l` — CREATE 행(stck_no·ntwk_cd·tkn_smbl·req_body·idmp_key)
  - 커밋 — 보내기 직전(lease 만료 1분 전 경계에 이르지 않았는지 확인한 뒤 — 3.1절)
  - 벤더 — 만들기(저장한 요청 — Fireblocks 토큰 wallet, Dfns Base 지갑) → 자원·주소(429·완료 아님은 3.2절 예외 표)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 되돌리고 기존 호출의 응답만 따로 저장한 뒤 끝
  - 저장 `bcm_vndr_rsp_l` — 응답 원문(lease_tkn)
  - 조회 `bcm_stck_m` — 재고 행 잠금(FOR UPDATE) → 지금 상태 PENDING이면 반영(이미 DISCARDED면 5.7절 '결과 쓰기')
  - 조회 `bcm_ntwk_rsrc_m` — 같은 재고·네트워크 기본 주소 → Fireblocks 토큰 wallet 주소와 대조
  - 저장 `bcm_ntwk_rsrc_m` — Dfns Base 지갑(EVM 키 재사용)이면 새 네트워크 행(3.2절 완료 검사 — 지갑 id가 있고 응답의 network·signingKey.id가 저장한 요청과 같을 때)
  - 저장 `bcm_ast_rsrc_m` — 완료된 대상의 자산 행(Fireblocks 토큰 wallet은 요청 바이트의 asset id가 지금 대응과 같을 때 그 값을 vndr_ast_id로, Dfns Base 지갑은 그 네트워크의 갖출 목록 자산)
  - 저장 `bcm_vndr_call_l` — rslt_dvcd DONE과 rslt_dttm을 함께(rslt_dvcd가 비었을 때만)
  - 커밋

③ 마무리 — 3.1절·5.8절
- **완성 표시:** 갖출 목록이 다 찬 재고를 "완성"(READY)으로 바꾼다
  - 메모 — 선점이 끊겨도(만료 1분 전 경계·429) 완성 표시와 자산 목록 갱신은 하고 끝냄 — 보강(Dfns 자산 행만 넣기 포함)만 건너뜀(3.1절)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속
  - 조회 `bcm_stck_cmps_l` — PENDING 재고의 갖출 목록 → 재고마다 갖출 (네트워크, 자산)
  - 조회 `bcm_ast_rsrc_m` — 목록의 (네트워크, 자산)이 다 있는지 → 다 찬 재고
  - 저장 `bcm_stck_m` — 다 찬 재고만 PENDING→READY와 chng_dttm·rdy_dttm을 함께(조건부 UPDATE)
  - 커밋
- **자산 목록 갱신:** 모든 재고에 준비된 (네트워크, 자산)을 서비스 목록에 올린다(보강을 마친 뒤 — 끊긴 선점은 보강 없이)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 되돌리고 끝
  - 조회 `bcm_pblc_ast_m` — 재고 구성에 있는데 아직 서비스에 올리지 않은 (네트워크, 자산) → 올릴 후보
  - 조회 `bcm_stck_m` — READY·ASSIGNED 재고 → 대상 재고 번호들
  - 조회 `bcm_ast_rsrc_m` — 후보마다 READY·ASSIGNED 재고 전부에 준비됐는지 → 올릴 (네트워크, 자산)(그런 재고가 하나도 없으면 올리지 않음)
  - 저장 `bcm_pblc_ast_m` — 올릴 (네트워크, 자산)(INSERT, 이미 있으면 건너뜀)
  - 커밋
- **"내가 한다" 표시 지우기:** 다음 차례가 일할 수 있게 표시를 지운다
  - 저장 `bcm_prvd_bndg_m` — lease_tkn·lease_expr_dttm 비우기(조건부 UPDATE, 내 토큰일 때만 — 429로 멈춘 선점은 비우지 않음)
  - 커밋 — 한 문장(조건부 UPDATE)

새 체인·자산 더하기 — `bcm-scheduler`, 재고 채우기와 같은 차례(F1b)
- 무엇: 재고 구성에 네트워크·자산을 더하면 이미 있는 재고에 빠진 것을 채우고 서비스에 올리는 일
- 왜: 서비스 중인 자산은 모든 계정에 바로 열리므로, 재고에 모두 준비된 뒤에 열려고

① 찾기 — 3.5절
- **빠진 재고 찾기:** 재고 채우기의 READY 전환 뒤 같은 선점(lease)에서 보강하고, 서비스 올리기·해제는 그 뒤에 한다. READY 재고와 계정에 준 재고 가운데 새 자산이 없는 것을 찾는다
  - 조회 `bcm_stck_m` — READY·ASSIGNED 재고 → 재고 번호들
  - 조회 `bcm_ast_rsrc_m` — 지금 재고 구성에 있는데 그 재고에 없는 (네트워크, 자산) → 보강할 재고와 빠진 (네트워크, 자산)

② 채우기 — 3.2·3.3·3.5절
- **벤더에 만들기:** 빠진 것 하나씩 만들기(처음 채우기의 남은 것과 보강이 같은 방식) — 빠진 지갑이 있으면 재고마다 벤더에 요청하고, 요청은 보내기 전에 적어 둔다
  - 조회 `bcm_acnt_rsrc_m` — 그 재고의 vault·키 → 빠진 지갑을 만들 vault·키
  - 조회 `bcm_ntwk_rsrc_m` — 그 재고의 그 네트워크 지갑 → 3.5절에 따라 이번에 만들 대상(Fireblocks는 기본 자산 wallet이 있으면 빠진 토큰 wallet, 없으면 기본 자산 wallet부터, Dfns는 지갑이 없을 때만 — 있으면 벤더 호출 없이 자산 행만)
  - 메모 — 다음: Dfns가 그 네트워크 지갑을 이미 가졌으면 lease 만료 1분 전 경계를 확인한 뒤 벤더 호출 없이 재고에 붙이기(자산 행만, 3.5절 — 경계에 이르렀으면 남은 보강을 건너뛰고 ③ 서비스 올리기로, 3.1절) / 아니면 아래 CREATE
  - 조회 `bcm_vndr_call_l` — 이 대상의 결과가 빈 앞 시도 → 없음(있으면 3.2절 '결과가 빈 시도'대로 먼저 처리)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 되돌리고 끝
  - 저장 `bcm_vndr_call_l` — CREATE 행(Fireblocks만 새 idmp_key)
  - 커밋 — 보내기 직전(lease 만료 1분 전 경계에 이르지 않았는지 확인한 뒤 — 3.1절)
  - 벤더 — 만들기(저장한 요청) → 자원·주소(완료 이외의 응답은 3.2절 예외 표)
- **재고에 붙이기:** 빠진 자원을 재고에 더하고, 계정에 준 재고에 새 네트워크가 생기면 계정 주소도 넣는다
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 되돌리고 기존 호출의 응답만 따로 저장한 뒤 끝
  - 저장 `bcm_vndr_rsp_l` — CREATE 응답 원문
  - 조회 `bcm_stck_m` — 그 재고 행 잠금(FOR UPDATE) → READY·ASSIGNED일 때만 붙임(DISCARDED면 3.5절)
  - 조회 `bcm_ntwk_rsrc_m` — Fireblocks 토큰 wallet이면 같은 재고·같은 네트워크의 기본 주소 → 응답 주소와 대조
  - 저장 `bcm_ntwk_rsrc_m` — 새 네트워크 지갑(Fireblocks 기본 자산 wallet, Dfns 지갑)이면 그 네트워크 행(3.2절 완료 검사 — Dfns는 지갑 id가 있고 응답의 network·signingKey.id가 저장한 요청과 같을 때)
  - 저장 `bcm_ast_rsrc_m` — Fireblocks 토큰 wallet이면 그 자산 행(요청 바이트의 asset id가 지금 대응과 같을 때 그 값을 vndr_ast_id로), Dfns 지갑이면 그 네트워크의 빠졌던 자산 행
  - 조회 `bcm_acnt_addr_m` — 새 네트워크이고 ASSIGNED면 출처 재고 번호(stck_no)로 그 계정 → 계정 id
  - 저장 `bcm_acnt_addr_m` — 새 네트워크의 계정 주소 한 줄(충돌은 3.5절)
  - 저장 `bcm_vndr_call_l` — rslt_dvcd DONE과 rslt_dttm을 함께(rslt_dvcd가 비었을 때만)
  - 커밋

③ 서비스에 올리기 — 5.8절
- **자산 목록 갱신:** READY 재고와 이미 계정에 준 재고 모두에 준비되면 그 자산을 서비스 목록에 올린다
  - 조회 `bcm_prvd_bndg_m` — 아직 내 차례인지: 내 토큰(선점할 때 받은 값)과 같은 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 되돌리고 끝
  - 조회 `bcm_pblc_ast_m` — 재고 구성에 있는데 아직 서비스에 올리지 않은 (네트워크, 자산) — 재고 채우기 ③ 자산 목록 갱신과 같은 한 번 → 올릴 후보
  - 조회 `bcm_stck_m` — READY·ASSIGNED 재고 → 대상 재고 번호들
  - 조회 `bcm_ast_rsrc_m` — 후보마다 READY·ASSIGNED 재고 전부에 준비됐는지 → 올릴 (네트워크, 자산)(그런 재고가 하나도 없으면 올리지 않음)
  - 저장 `bcm_pblc_ast_m` — 올릴 (네트워크, 자산)(INSERT, 이미 있으면 건너뜀)
  - 커밋

자산 목록 조회 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: DAW-CORE가 쓸 수 있는 네트워크·자산 목록을 돌려주는 일
- 왜: 주소 발급·송금 접수·입금이 같은 목록을 쓰므로, DAW-CORE도 같은 것을 보게 하려고

① 읽어 돌려주기 — common.md 2절
- **서비스 목록 읽기:** 서비스 중인 자산 전부에 자릿수·토큰 주소를 붙여 돌려준다
  - 조회 `bcm_pblc_ast_m` — 서비스 중인 (네트워크, 자산) 전부 → 목록(자릿수·토큰 주소는 저장소 카탈로그 파일에서)

### 5.1 계정 — `bcm_acnt_m`

목적: 고객·은행 계정. 한 행이 계정 하나.
이 표가 없으면: 같은 `externalAccountId`로 다시 만들 때 같은 계정을 돌려주지 못하고, 주소 발급·송금·입금이 계정을 확인하지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `acnt_id` | `VARCHAR(64)` | NOT NULL | 계정 id(`acc_` + 26자), PK |
| `acnt_typ_cd` | `VARCHAR(64)` | NOT NULL | `CUSTOMER` · `BANK`(앱 검사) |
| `ext_acnt_id` | `VARCHAR(128)` | NOT NULL | API `externalAccountId`(1~128자) — 이름 확정(사용자 2026-11-27) |
| `acnt_pps_cd` | `VARCHAR(64)` | NOT NULL | 용도 코드(고객은 늘 `CUSTOMER_DEPOSIT`). 풀·주소 역할은 코드의 용도 목록에서 정해져 칼럼을 두지 않는다 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |

- UNIQUE `(ext_acnt_id)` — 고객·은행 계정을 통틀어 `externalAccountId`(DAW-CORE 키) 하나에 계정 하나(사용자 2026-11-30). 다른 종류 계정이 쓰는 키로 만들면 409 `PURPOSE_MISMATCH`. 멱등과 동시 요청(1.1·2.1절).
- CHECK: `char_length(ext_acnt_id) >= 1` — 빈 문자열 막기.
- 만든 뒤 바뀌지 않는다. 앱은 UPDATE 문을 쓰지 않는다. PostgreSQL `SELECT … FOR UPDATE`(1.2·2.2절 계정 행 잠금)는 그 표 한 칼럼 이상의 UPDATE 권한이 필요해 `bcm-api`에 `frst_reg_dttm` 한 칼럼만 UPDATE 권한을 준다. DELETE 권한은 없다.
- 쓰기 `bcm-api`. 읽기 `bcm-api`·`bcm-executor`(송금 계정 확인)·`bcm-relay`(입금 계정).

예

| acnt_id | acnt_typ_cd | ext_acnt_id | acnt_pps_cd | frst_reg_dttm |
|---|---|---|---|---|
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `CUSTOMER` | `user-1001` | `CUSTOMER_DEPOSIT` | 2026-11-30 09:30+09 |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `BANK` | `customer-omnibus-1` | `CUSTOMER_OMNIBUS` | 2026-11-30 08:00+09 |
| `acc_01k71v6ct0fh6sn2sz5regrjtt` | `BANK` | `bank-treasury-1` | `BANK_TREASURY` | 2026-11-30 08:05+09 |

### 5.2 계정 지갑 재고 — `bcm_stck_m`, 갖출 목록(넣을 때 고정) — `bcm_stck_cmps_l`

목적: 계정 하나에 연결할, 미리 만든 지갑 묶음(Ethereum·Base·Solana 주소의 출처)과 그 상태. 한 행 = 계정 하나분. 주소는 네트워크 자원(5.5절)에, 어느 계정에 연결됐는지는 계정 주소 표(5.9절)에 둔다.
이 표가 없으면: 발급이 연결할 READY 재고를 고르지 못하고, 재고 하나가 두 계정에 연결되는 것을 막지 못하고(`READY → ASSIGNED`는 한 번만), 입금이 연결 전 재고 주소인지(PENDING·READY·DISCARDED) 가리지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` identity | NOT NULL | 재고 번호, PK. Fireblocks vault 이름의 번호 부분(전체 이름은 5.3절 `nm_prfx`) |
| `prvd_cd` | `VARCHAR(64)` | NOT NULL | 벤더 |
| `stck_stcd` | `VARCHAR(64)` | NOT NULL | `PENDING` · `READY` · `ASSIGNED` · `DISCARDED`(앱 검사) |
| `rnd_no` | `BIGINT` | NOT NULL | 채우기 회차 번호 — 같이 만든 재고들과 그 bulk 작업들을 잇는 번호(job id는 보낸 뒤에야 받아서 먼저 정함, 채우기 한 번에 시퀀스 `bcm_stck_rnd_sq` 값 하나) |
| `rnd_seq` | `INTEGER` | NOT NULL | 회차 안 순번 — 벤더 지갑 이름 끝 번호와 맞춰 결과를 이 재고에 붙임(0부터, Dfns는 EVM·Solana 두 작업이 같은 번호) |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |
| `chng_dttm` | `TIMESTAMPTZ` | NOT NULL | 상태 바뀐 시각 |
| `rdy_dttm` | `TIMESTAMPTZ` | NULL | READY 된 시각 |

- UNIQUE `(rnd_no, rnd_seq)` — 같은 채우기 회차 안 순번 하나에 재고 하나(이름으로 결과를 맞출 때). 다른 회차는 같은 순번을 쓴다.
- 상태 바꾸기는 모두 조건부 UPDATE: `PENDING→READY`(scheduler, lease 토큰 확인과 같은 트랜잭션), `READY→ASSIGNED`(api, 3.4절), `PENDING·READY→DISCARDED`(relay 연결 전 입금 3.6절, scheduler 2단계 실패 5.7절, 운영 처리 5.11절). 그 밖의 칼럼은 바꾸지 않는다(칼럼 권한: `stck_stcd`·`chng_dttm`·`rdy_dttm`만 UPDATE). 연결된 계정·시각은 계정 주소 표(5.9절)에 있다(사용자 2026-12-01 — 재고 행의 `acnt_id`·`asgn_dttm`과 그 CHECK·부분 UNIQUE를 뺌).
- 부분 인덱스: READY 고르기 `(prvd_cd, stck_no) WHERE stck_stcd = 'READY'`, 채우는 중 `(prvd_cd) WHERE stck_stcd = 'PENDING'`.
- `rnd_no`는 앱이 시퀀스에서 하나 받아 그 채우기의 재고 행·벤더 bulk 작업 행에 같이 쓴다(사용자 정의 함수 없음 — 시퀀스뿐). `bcm-scheduler`에 그 시퀀스의 `USAGE` 권한.
- 쓰기 `bcm-scheduler`·`bcm-api`·`bcm-relay`. 읽기 같음.

예

| stck_no | prvd_cd | stck_stcd | rnd_no | rnd_seq | frst_reg_dttm | chng_dttm | rdy_dttm |
|---|---|---|---|---|---|---|---|
| 101 | `dfns` | `ASSIGNED` | 1 | 0 | 2026-11-30 09:00+09 | 2026-11-30 10:00+09 | 2026-11-30 09:02+09 |
| 102 | `dfns` | `ASSIGNED` | 1 | 1 | 2026-11-30 09:00+09 | 2026-11-30 10:30+09 | 2026-11-30 09:02+09 |
| 103 | `dfns` | `READY` | 1 | 2 | 2026-11-30 09:00+09 | 2026-11-30 09:02+09 | 2026-11-30 09:02+09 |
| 104 | `dfns` | `DISCARDED` | 1 | 3 | 2026-11-30 09:00+09 | 2026-11-30 09:02+09 | NULL |
| 105 | `dfns` | `PENDING` | 2 | 0 | 2026-11-30 11:00+09 | 2026-11-30 11:00+09 | NULL |

- 101은 고객 계정 `user-1001`, 102는 옴니버스 계정에 연결됐다(5.9절 예). 104는 2단계(Base 지갑) 호출이 완료 아님이라 버린 재고다(5.7절 예의 호출 8).

`bcm_stck_cmps_l` — 갖출 목록, 넣을 때 고정(3절, 사용자 2026-11-27 추천대로 둠)

목적: 재고를 넣을 때 고정한 갖출 목록 — 설정이 바뀌어도 이 재고는 이 목록대로 만들고 READY를 판정한다. 한 행이 재고 하나의 (네트워크, 자산) 하나.
이 표가 없으면: 채우기 중 설정이나 실행자가 바뀌면 만드는 중인 재고(PENDING)의 1·2단계 대상과 READY 판정을 행의 구성으로 지키지 못한다(3절).

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — PK(1), FK `bcm_stck_m` |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드(`ETHEREUM_SEPOLIA` 등) — PK(2) |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호(`USDC`·`KRWK`) — PK(3) |

- 재고 행과 같은 트랜잭션에 넣는다. 쌓기만 한다. 쓰기·읽기 `bcm-scheduler`.

예(재고 101의 다섯 줄 — 102~105도 같은 다섯 줄)

| stck_no | ntwk_cd | tkn_smbl |
|---|---|---|
| 101 | `ETHEREUM_SEPOLIA` | `USDC` |
| 101 | `ETHEREUM_SEPOLIA` | `KRWK` |
| 101 | `BASE_SEPOLIA` | `USDC` |
| 101 | `BASE_SEPOLIA` | `KRWK` |
| 101 | `SOLANA_DEVNET` | `USDC` |

### 5.3 벤더 bulk 작업 — `bcm_stck_bat_m`

목적: 1단계 bulk 요청(Fireblocks vault bulk, Dfns Ethereum·Solana bulk 각각). 한 행이 벤더 bulk 요청 하나(job 하나).
이 표가 없으면: 응답을 잃은 bulk를 이어받지 못하고, 이름(재고 번호·접두어 + N)으로 결과를 재고에 맞추지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `bat_id` | `BIGINT` identity | NOT NULL | 벤더 bulk 작업 번호 — PK |
| `rnd_no` | `BIGINT` | NOT NULL | 채우기 회차 번호 — 같이 만든 재고들과 그 bulk 작업들을 잇는 번호(job id는 보낸 뒤에야 받아서 먼저 정함). 재고 행과 같은 트랜잭션에 넣어 늘 짝이 있음 — FK 없음 |
| `bat_knd_cd` | `VARCHAR(64)` | NOT NULL | 작업 종류(provider가 정함 — Fireblocks vault, Dfns EVM·Solana) |
| `nm_prfx` | `VARCHAR(128)` | NOT NULL | 이름 접두어(시도 키). Dfns 지갑 이름은 접두어 + N, Fireblocks vault 이름은 `접두어-재고 번호` |
| `job_id` | `VARCHAR(128)` | NULL | 벤더 작업 id(받으면 한 번만 씀 — `WHERE job_id IS NULL`) |
| `mstr_key_ref` | `VARCHAR(128)` | NULL | Dfns 작업 마스터 키 id |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |

- UNIQUE `(rnd_no, bat_knd_cd)` — 같은 채우기 회차에 bulk 종류마다 하나(Fireblocks는 하나, Dfns는 EVM·Solana 둘까지).
- UNIQUE `(nm_prfx)` — 이름 접두어는 모든 작업에서 하나씩 다르다.
- 작업의 재고는 `bcm_stck_m.rnd_no`가 같은 재고들이고, 순번은 그 재고의 `rnd_seq`다.
- 작업 행은 PENDING 재고 행·재고 구성 행과 같은 트랜잭션에 넣는다(3.1절 정상 흐름 "PENDING 재고 행 넣기"). 다시 시작한 실행자는 만드는 중인 재고(PENDING)와 그 순번을 그대로 이어받아 이어서 처리한다.
- 시작 호출(`BULK_START`, 5.7절)은 작업마다 보내기 직전에 따로 커밋한다. 시작 호출이 없는 작업은 아직 보내지 않은 것이다.
- 쓰기·읽기 `bcm-scheduler`.

예(채우기 회차마다 Dfns EVM bulk·Solana bulk 두 줄 — 같은 `rnd_no`)

| bat_id | rnd_no | bat_knd_cd | nm_prfx | job_id | mstr_key_ref | frst_reg_dttm |
|---|---|---|---|---|---|---|
| 1 | 1 | (Dfns EVM bulk) | `bcm-g1-evm-` | `bwj-01kx1-g0001-e0000000000000j1` | `key-01kx1-g0001-e000000000master` | 2026-11-30 09:00+09 |
| 2 | 1 | (Dfns Solana bulk) | `bcm-g1-sol-` | `bwj-01kx1-g0001-s0000000000000j2` | `key-01kx1-g0001-s000000000master` | 2026-11-30 09:00+09 |
| 3 | 2 | (Dfns EVM bulk) | `bcm-g2-evm-` | NULL | NULL | 2026-11-30 11:00+09 |
| 4 | 2 | (Dfns Solana bulk) | `bcm-g2-sol-` | NULL | NULL | 2026-11-30 11:00+09 |

- 작업 1·2의 지갑 이름은 `bcm-g1-evm-0`~`bcm-g1-evm-3`·`bcm-g1-sol-0`~`bcm-g1-sol-3`이고, 같은 번호끼리 재고 101~104(`rnd_seq` 0~3)에 맞춘다(3.1절). 작업마다 마스터 키가 따로다. 채우기 회차 2(작업 3·4)는 시작 응답을 아직 받지 않았다. 작업 id 모양은 정본에 없어 임의로 적었다.

### 5.4 vault·키 자원 — `bcm_acnt_rsrc_m`

목적: 재고의 벤더 vault·키(Fireblocks vault, Dfns EVM secp256k1·Solana ed25519 키). 한 행이 vault 하나 또는 키 하나.
이 표가 없으면: 2단계(토큰 wallet·Base 지갑)를 어느 vault·키로 만들지 모르고, 다른 재고의 키로 만든 지갑이 이 재고에 붙는 것을 DB가 막지 못한다(5.5절 복합 FK).

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `rsrc_id` | `BIGINT` identity | NOT NULL | vault·키 자원 번호 — PK |
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — FK `bcm_stck_m` |
| `rsrc_knd_cd` | `VARCHAR(64)` | NOT NULL | 자원 종류(provider가 정함) |
| `vndr_ref` | `VARCHAR(128)` | NOT NULL | vault id · 키 id |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |

- UNIQUE `(stck_no, rsrc_knd_cd)` — 재고 하나에 자원 종류마다 하나(Fireblocks vault 하나, Dfns EVM 키 하나·Solana 키 하나).
- UNIQUE `(vndr_ref)` — 벤더 vault·키 하나는 재고 하나에만(배포 하나에 벤더 하나).
- UNIQUE `(rsrc_id, stck_no)` — 5.5절 복합 FK의 대상(`rsrc_id`만으로도 유일).
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`·`bcm-executor`(서명할 vault·지갑).

예

| rsrc_id | stck_no | rsrc_knd_cd | vndr_ref | frst_reg_dttm |
|---|---|---|---|---|
| 1 | 101 | (Dfns EVM 키) | `key-01kx1-s0101-e000000000000evm` | 2026-11-30 09:01+09 |
| 2 | 101 | (Dfns Solana 키) | `key-01kx1-s0101-s00000000000sola` | 2026-11-30 09:01+09 |
| 3 | 102 | (Dfns EVM 키) | `key-01kx1-s0102-e000000000000evm` | 2026-11-30 09:01+09 |
| 4 | 102 | (Dfns Solana 키) | `key-01kx1-s0102-s00000000000sola` | 2026-11-30 09:01+09 |

### 5.5 네트워크 자원 — `bcm_ntwk_rsrc_m`

목적: 재고의 네트워크별 지갑(Fireblocks vault의 기본 자산, Dfns 지갑)과 기본 주소(가스). 한 행이 재고 하나의 네트워크 하나.
이 표가 없으면: 2단계 지갑을 어느 지갑·키에서 만들지와 토큰 wallet 주소를 맞춰 볼 기본 주소가 없고, 한 네트워크 주소가 두 재고에 붙는 것을 막지 못하고, 연결 때 계정 주소(5.9절)로 옮길 주소가 없다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — PK(1) |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드(`ETHEREUM_SEPOLIA` 등) — PK(2) |
| `acnt_rsrc_id` | `BIGINT` | NOT NULL | 만든 vault·키 — FK `(acnt_rsrc_id, stck_no)` → `bcm_acnt_rsrc_m (rsrc_id, stck_no)`(같은 재고의 vault·키만) |
| `vndr_ref` | `VARCHAR(128)` | NULL | Dfns 지갑 id. Fireblocks는 NULL(기본 자산 id는 환경별 자산 대응에서 읽음) |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 기본 주소(가스용), 정규형(EVM 소문자, Solana base58 그대로) |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |

- UNIQUE `(ntwk_cd, wllt_addr)` — 한 네트워크의 주소 하나는 재고 하나에만. 같은 재고의 다른 네트워크는 같은 주소를 쓸 수 있다(EVM 키 하나의 Ethereum·Base). 위반하면:
  - 2단계 → 완료 아님(3.2절).
  - 1단계 bulk 결과 → 충돌한 재고만 저장하지 않고 PENDING으로 둔다. 그 `BULK_FIND` 응답 기록과 경보가 남는다(5.11절).
- 부분 UNIQUE `(vndr_ref) WHERE vndr_ref IS NOT NULL` — Dfns 지갑 id 하나는 행 하나에만. Fireblocks 행은 NULL이라 이 제약 밖이다.
- UNIQUE `(stck_no, ntwk_cd, wllt_addr)` — 계정 주소의 복합 FK 대상(5.9절, PK만으로도 유일).
- CHECK `wllt_addr !~ '\s'` — 주소에 공백 없음.
- 인덱스 `(acnt_rsrc_id, stck_no)`(FK).
- 재고 주소는 이 표 한 곳에 둔다 — 자산 자원(5.6절)에는 주소가 없다(사용자 2026-12-03). Fireblocks 토큰 wallet 주소는 이 주소와 같아야 완료다(5.6절).
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`(이어받기·2단계)·`bcm-api`(연결 때 계정 주소로 옮김 3.4절, 송금 받는 주소가 BCM 재고 주소인지 transfer.md 1절)·`bcm-relay`(계정 주소에 없는 받는 주소로 재고 찾기 — 연결 전·버린 재고 판단)·`bcm-executor`(서명할 Dfns 지갑 id).
- 입금 판단(deposit.md 3.2절): 받는 주소는 계정 주소(5.9절)에서 먼저 찾는다. 없을 때만 이 표의 기본 주소로 BCM 재고 주소인지와 그 재고 상태를 찾는다. 자산 행이 아직 없는 재고(1단계만 끝난 PENDING 등)도 여기서 찾힌다. 그 뒤 발신 분기는 deposit.md 3.2절을 따르고, 보낸 주소가 BCM 주소로 확인되지 않을 때만 연결 전 재고 규칙(3.6절)을 적용한다.

예

| stck_no | ntwk_cd | acnt_rsrc_id | vndr_ref | wllt_addr | frst_reg_dttm |
|---|---|---|---|---|---|
| 101 | `ETHEREUM_SEPOLIA` | 1 | `wa-01kx1-s0101-e00000000000eths` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 2026-11-30 09:01+09 |
| 101 | `BASE_SEPOLIA` | 1 | `wa-01kx1-s0101-e00000000000base` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 2026-11-30 09:02+09 |
| 101 | `SOLANA_DEVNET` | 2 | `wa-01kx1-s0101-s00000000000sola` | `AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe` | 2026-11-30 09:01+09 |
| 102 | `ETHEREUM_SEPOLIA` | 3 | `wa-01kx1-s0102-e00000000000eths` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 2026-11-30 09:01+09 |
| 102 | `BASE_SEPOLIA` | 3 | `wa-01kx1-s0102-e00000000000base` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 2026-11-30 09:02+09 |
| 102 | `SOLANA_DEVNET` | 4 | `wa-01kx1-s0102-s00000000000sola` | `zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ` | 2026-11-30 09:01+09 |

- Ethereum 지갑은 1단계 EVM bulk, Base 지갑은 같은 EVM 키로 2단계에서 만들어 주소가 같다. Solana 지갑은 1단계 Solana bulk에서 Solana 키로 만들어 주소가 다르다(base58).

### 5.6 자산 자원 — `bcm_ast_rsrc_m`

목적: 재고에 이 (네트워크, 자산)이 준비됐다는 표시(Fireblocks는 asset id도). 한 행이 재고 하나의 (네트워크, 자산) 하나. 주소는 네트워크 자원(5.5절) 한 곳에 둔다(사용자 2026-12-03).
이 표가 없으면: READY 판정, 보강할 조합 찾기, 서비스 목록 올리기 조건, 발급할 재고 고르기(서비스 중인 자산이 모두 준비된 READY)를 하지 못한다.

- 넣는 때: Fireblocks는 토큰 wallet을 만든 것 — 정상 생성, 또는 기존 wallet을 붙임(3.3절 `EXIST_FIND`). 응답·조회의 주소는 저장하지 않고 아래 주소 검사에만 쓴다. Dfns는 네트워크 지갑이 생기면 함께 넣는다(벤더 호출 없음). Fireblocks는 지금 대응의 asset id로 보낸 호출의 완료로만 넣는다(3.5절). 벤더 자산 id는 환경별 자산 대응에서 읽는다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — PK(1) |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드(`ETHEREUM_SEPOLIA` 등) — PK(2) |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호(`USDC`·`KRWK`) — PK(3) |
| `vndr_ast_id` | `VARCHAR(128)` | NULL | Fireblocks asset id(사용자 2026-11-30) — 완료한 `CREATE`, 또는 기존 wallet을 붙인 `EXIST_FIND`(3.3절)의 요청 바이트 asset id. 둘 다 지금 환경별 대응과 같아야 넣는다. Dfns는 NULL |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |

- FK `(stck_no, ntwk_cd)` → `bcm_ntwk_rsrc_m`(PK 왼쪽이라 인덱스 따로 없음).
- 주소 칸이 없다(사용자 2026-12-03, 5.12절 29번). 재고 주소는 네트워크 자원(5.5절), 계정 쪽(발급 응답·입금 귀속·송금)은 계정 주소(5.9절)를 쓴다.
- 주소 검사(앱 검사, 저장하지 않음, 사용자 2026-11-30): Fireblocks 토큰 wallet 생성 응답(또는 `EXIST_FIND` 단일 항목)의 주소가 같은 재고·네트워크의 `bcm_ntwk_rsrc_m.wllt_addr`(5.5절)와 다르면(정규형으로 비교) 완료 아님이다(3.2절, 테스트넷 관찰 FB-VAULT-20·FB-VAULT-21에서는 같았음). 자산마다 주소가 달라도 되게 하려면 이 검사와 함께 계정 주소의 단위(지금 네트워크마다 하나)·입금의 재고 찾기(5.5절 기본 주소)도 다시 본다.
- 인덱스 `(ntwk_cd, tkn_smbl, vndr_ast_id)` — 기동 검사용.
- 기동 검사(Fireblocks 배포, `bcm-api`·`bcm-scheduler` — common.md 1절): 재고 구성의 조합마다 `EXISTS (… WHERE ntwk_cd = ? AND tkn_smbl = ? AND vndr_ast_id IS DISTINCT FROM 지금 대응의 asset id)`이면 기동 거절.
- 덮어쓰지 않는다(`ON CONFLICT DO NOTHING`). 보강 반영은 재고 행 `FOR UPDATE` 뒤 READY·ASSIGNED일 때만(3.5절).
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`(READY 판정·보강·서비스 목록 올리기)·`bcm-api`(발급할 READY 재고 고르기, 3.4절).

예(재고 101·102의 다섯 줄씩 — Dfns라 `vndr_ast_id` NULL)

| stck_no | ntwk_cd | tkn_smbl | vndr_ast_id | frst_reg_dttm |
|---|---|---|---|---|
| 101 | `ETHEREUM_SEPOLIA` | `USDC` | NULL | 2026-11-30 09:01+09 |
| 101 | `ETHEREUM_SEPOLIA` | `KRWK` | NULL | 2026-11-30 09:01+09 |
| 101 | `BASE_SEPOLIA` | `USDC` | NULL | 2026-11-30 09:02+09 |
| 101 | `BASE_SEPOLIA` | `KRWK` | NULL | 2026-11-30 09:02+09 |
| 101 | `SOLANA_DEVNET` | `USDC` | NULL | 2026-11-30 09:01+09 |
| 102 | `ETHEREUM_SEPOLIA` | `USDC` | NULL | 2026-11-30 09:01+09 |
| 102 | `ETHEREUM_SEPOLIA` | `KRWK` | NULL | 2026-11-30 09:01+09 |
| 102 | `BASE_SEPOLIA` | `USDC` | NULL | 2026-11-30 09:02+09 |
| 102 | `BASE_SEPOLIA` | `KRWK` | NULL | 2026-11-30 09:02+09 |
| 102 | `SOLANA_DEVNET` | `USDC` | NULL | 2026-11-30 09:01+09 |

### 5.7 벤더 호출 — `bcm_vndr_call_l`, 응답 — `bcm_vndr_rsp_l`

`bcm_vndr_call_l`

목적: 벤더 호출 시도(`BULK_START`·`CREATE`는 보내기 전 커밋한 요청 바이트·멱등 키)·끝까지 읽은 목록 조회(5.7절)와 `CREATE`의 결과. 한 행이 호출 하나(목록 조회는 끝까지 읽은 조회 한 번).
이 표가 없으면: bulk 같은 요청 재전송·이어받기(3.1절), 2단계 결과가 빈 시도의 판단(3.2절), 연결된 재고의 다시 만들기 대상(3.3절)을 알 수 없다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `call_id` | `BIGINT` identity | NOT NULL | 호출 번호 — PK |
| `call_knd_cd` | `VARCHAR(64)` | NOT NULL | `BULK_START` · `BULK_FIND`(작업의 종결 결과·지갑 목록) · `CREATE`(2단계) · `EXIST_FIND`(ASSIGNED 보강 `CREATE`의 '이미 있음' 뒤 조회, 3.3절) |
| `stck_no` | `BIGINT` | NULL | 2단계 대상 재고, FK `bcm_stck_m` |
| `bat_id` | `BIGINT` | NULL | bulk 대상 작업, FK `bcm_stck_bat_m` |
| `ntwk_cd` | `VARCHAR(64)` | NULL | 2단계 대상 네트워크 |
| `tkn_smbl` | `VARCHAR(32)` | NULL | 2단계 대상 자산(네트워크 자원만 만드는 호출 — Dfns 키 재사용 지갑, Fireblocks 보강의 기본 자산 wallet — 은 NULL) |
| `ref_call_id` | `BIGINT` | NULL | `BULK_FIND`가 보는 `BULK_START`, `EXIST_FIND`가 보는 `CREATE`. FK 자기 표 |
| `req_body` | `BYTEA` | NOT NULL | 보낸(보낼) 요청 바이트 — 경로 인자(Fireblocks vault id·asset id 등)까지 포함, 재전송은 이것만 |
| `idmp_key` | `VARCHAR(128)` | NULL | 멱등 키(Fireblocks). 없는 벤더 호출은 NULL |
| `req_dttm` | `TIMESTAMPTZ` | NOT NULL | 커밋 시각(`BULK_START`·`CREATE`는 보내기 전 — 첫 전송 기준, Fireblocks 24시간. 목록 조회는 끝까지 읽은 뒤) |
| `rslt_dvcd` | `VARCHAR(64)` | NULL | `CREATE`의 결과: `DONE` · `FAILED`(완료 아님 — 한도 초과 429 포함, 3.2절). NULL이면 아직 반영 전 |
| `rslt_dttm` | `TIMESTAMPTZ` | NULL | 결과를 쓴 시각 |

- CHECK — 호출 종류는 늘지 않는 네 값이라 CHECK에 적는다:
  - `call_knd_cd IN ('BULK_START', 'BULK_FIND', 'CREATE', 'EXIST_FIND')` — 종류는 이 넷뿐
  - `(call_knd_cd IN ('BULK_START', 'BULK_FIND')) = (bat_id IS NOT NULL)` — bulk 호출만 bulk 작업이 있다
  - `(call_knd_cd IN ('CREATE', 'EXIST_FIND')) = (stck_no IS NOT NULL)` — 2단계 호출만 재고가 있다(그래서 대상은 bulk 작업과 재고 중 하나)
  - `call_knd_cd NOT IN ('CREATE', 'EXIST_FIND') OR ntwk_cd IS NOT NULL` — 2단계는 네트워크가 꼭 있음(네트워크 자원만 만드는 호출만 `tkn_smbl` NULL)
  - `(call_knd_cd IN ('BULK_FIND', 'EXIST_FIND')) = (ref_call_id IS NOT NULL)` — 조회 호출만 앞 호출을 가리킨다
  - `call_knd_cd = 'CREATE' OR rslt_dvcd IS NULL` — 결과는 `CREATE`에만 쓴다
  - `(rslt_dvcd IS NULL) = (rslt_dttm IS NULL)` — 결과와 결과 시각은 함께 있거나 함께 없다
- 참조는 같은 대상만: `BULK_FIND`는 같은 작업의 `BULK_START`, `EXIST_FIND`는 같은 (재고, 네트워크, 자산)의 `CREATE`. 앱이 넣기 전에 대조한다.
- 부분 UNIQUE `(idmp_key) WHERE idmp_key IS NOT NULL` — 멱등 키 하나는 호출 하나에만. 멱등 키가 없는 호출(Dfns)은 NULL이라 이 제약 밖이다.
- 부분 UNIQUE `(bat_id) WHERE call_knd_cd = 'BULK_START'` — 작업 하나에 시작 호출 하나(`BULK_FIND`는 여럿이어도 된다). 같은 Idempotency-Key 재전송은 새 호출 행 없이 그 호출의 응답만 더한다.
- 인덱스: `(stck_no, ntwk_cd, tkn_smbl, call_id)`(대상의 마지막 시도), `(bat_id)`, `(ref_call_id)`.
- 요청 칼럼은 바꾸지 않는다. `rslt_dvcd`·`rslt_dttm` 두 칼럼만 UPDATE 권한을 주고 `WHERE rslt_dvcd IS NULL`로 한 번만 쓴다(채우기 lease 확인과 같은 트랜잭션).
- 결과 쓰기(3.2절): `DONE`은 자원 저장과 같은 트랜잭션. `FAILED`는 그 재고 행을 `FOR UPDATE`로 잠그고 `PENDING·READY → DISCARDED`(조건부)까지 함께 한다 — 한도 초과(응답 429)의 `FAILED`는 재고를 바꾸지 않는다(사용자 2026-12-02). ASSIGNED면 상태 그대로(3.3절). 재고 행을 잠갔을 때 이미 DISCARDED면 자원을 붙이지 않고 `FAILED`로 닫는다(응답 기록·경보만, 3.5절 — 복원·재전송 대상 아님).
- `CREATE`는 대상((재고, 네트워크, 자산) — 네트워크 지갑은 자산 NULL)마다 선점 하나에 하나다. 그 대상 자원이 아직 없고 이번 선점에서 그 대상에 아직 보내지 않았으면 보낸다 — 처음 만들기와 ASSIGNED 재고 보강의 다시 만들기(3.3절) 모두. 앞 선점의 결과가 빈 시도는 이번 선점이 먼저 닫고(3.2절), `FAILED`로 닫았고 재고가 ASSIGNED이며 대상 자원이 여전히 없을 때만 같은 선점에서 새 `CREATE` 하나를 보낸다(저장된 응답이 429면 보내지 않고 대기 — 3.2절). PENDING·READY 재고는 실패하면 버리므로 다시 만들지 않는다 — 한도 초과(429)로 `FAILED`가 된 대상은 예외로, 대기 뒤 선점에서 그 재고가 지금 PENDING·READY·ASSIGNED이고 자원이 여전히 없으면 새 `CREATE` 하나(3.2절).
- 목록 조회 규칙(Dfns 작업 지갑 목록 `BULK_FIND`, F1b `EXIST_FIND` — 부작용 없는 읽기, 사용자 2026-12-03):
  - 한 선점 안에서 첫 쪽부터 마지막 쪽(다음 커서 없음)까지 한 번에 읽는다.
  - 중간에 429·오류·응답 없음·같은 커서가 다시 나오거나 lease 토큰을 잃으면 읽은 것을 버리고 아무것도 저장·판단하지 않는다. 실패 종류는 대기·경보만 정한다 — 429면 3.2절대로 lease만 바꾸고(지금 + `Retry-After`, 모르면 60초) 남은 벤더 호출을 멈추고, 그 밖은 경보.
  - 다시 시작은 다음 선점(429면 대기 뒤)에서 `BULK_FIND`는 첫 쪽부터, `EXIST_FIND`는 3.3절대로 만들기부터.
  - 끝까지 읽은 뒤에만 한 트랜잭션(채우기 lease 내 토큰 확인)에 호출 행 하나(요청 바이트는 첫 쪽 요청)와 쪽마다 응답 행을 넣고, 그 전체로 판단한다(이름 중복·누락 3.1절, 붙이는 조건 3.3절).
- bulk 작업 상태 조회(주기마다)는 기록하지 않고, 종결 상태의 결과·지갑 목록만 `BULK_FIND`로 남긴다(사용자 2026-11-27 추천대로).

예(일부 — 호출 6·7은 102·103의 Base 지갑 `CREATE`로 `DONE`)

| call_id | call_knd_cd | stck_no | bat_id | ntwk_cd | tkn_smbl | ref_call_id | req_body | idmp_key | req_dttm | rslt_dvcd | rslt_dttm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `BULK_START` | NULL | 1 | NULL | NULL | NULL | `{"network":"EthereumSepolia","count":4,"name":"bcm-g1-evm-"}` | NULL | 2026-11-30 09:00+09 | NULL | NULL |
| 2 | `BULK_START` | NULL | 2 | NULL | NULL | NULL | `{"network":"SolanaDevnet","count":4,"name":"bcm-g1-sol-"}` | NULL | 2026-11-30 09:00+09 | NULL | NULL |
| 3 | `BULK_FIND` | NULL | 1 | NULL | NULL | 1 | (작업 지갑 목록 조회) | NULL | 2026-11-30 09:01+09 | NULL | NULL |
| 4 | `BULK_FIND` | NULL | 2 | NULL | NULL | 2 | (작업 지갑 목록 조회) | NULL | 2026-11-30 09:01+09 | NULL | NULL |
| 5 | `CREATE` | 101 | NULL | `BASE_SEPOLIA` | NULL | NULL | `{"network":"BaseSepolia","signingKey":{"id":"key-01kx1-s0101-e000000000000evm"}}` | NULL | 2026-11-30 09:02+09 | `DONE` | 2026-11-30 09:02+09 |
| 8 | `CREATE` | 104 | NULL | `BASE_SEPOLIA` | NULL | NULL | (재고 104 키로 Base 지갑 만들기) | NULL | 2026-11-30 09:02+09 | `FAILED` | 2026-11-30 09:02+09 |

`bcm_vndr_rsp_l`

목적: 받은 벤더 응답 원문. 한 행이 응답 하나(호출 하나에 여럿일 수 있음).
이 표가 없으면: 결과가 빈 시도를 저장된 응답으로 판단하지 못하고(3.2절), lease를 잃은 실행자가 받은 작업 id를 이어받지 못한다(3.1절).

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `rsp_id` | `BIGINT` identity | NOT NULL | 응답 번호 — PK |
| `call_id` | `BIGINT` | NOT NULL | 호출 번호 — FK `bcm_vndr_call_l` |
| `http_status` | `INTEGER` | NOT NULL | 받은 응답의 상태(응답이 없으면 행을 넣지 않음) |
| `rsp_body` | `BYTEA` | NULL | 받은 원문 |
| `lease_tkn` | `VARCHAR(64)` | NOT NULL | 받을 때의 채우기 lease 토큰(lease를 잃어도 남김 — 목록 조회는 끝까지 읽고 내 토큰일 때만 넣음, 5.7절) |
| `rcv_dttm` | `TIMESTAMPTZ` | NOT NULL | 응답 행을 DB에 넣는 시각(INSERT 때 DB가 찍음) |

- 인덱스 `(call_id, rsp_id)`. 쌓기만 한다(호출 하나에 응답이 여럿 — bulk 같은 키 재전송, 목록 조회의 쪽마다).
- 두 표 쓰기·읽기 `bcm-scheduler`.

예

| rsp_id | call_id | http_status | rsp_body | lease_tkn | rcv_dttm |
|---|---|---|---|---|---|
| 1 | 1 | 200 | `{"id":"bwj-01kx1-g0001-e0000000000000j1","status":"Pending"}` | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:00+09 |
| 2 | 2 | 200 | `{"id":"bwj-01kx1-g0001-s0000000000000j2","status":"Pending"}` | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:00+09 |
| 3 | 3 | 200 | (EVM 작업 지갑 목록 — `bcm-g1-evm-0`~`bcm-g1-evm-3`의 키·지갑·주소) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:01+09 |
| 4 | 4 | 200 | (Solana 작업 지갑 목록 — `bcm-g1-sol-0`~`bcm-g1-sol-3`의 키·지갑·주소) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:01+09 |
| 5 | 5 | 200 | (Base 지갑 — id `wa-01kx1-s0101-e00000000000base`, 주소 `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c`) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:02+09 |
| 8 | 8 | 500 | (오류 원문) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:02+09 |

### 5.8 서비스 목록 — `bcm_pblc_ast_m`

목적: DAW-CORE가 쓸 수 있게 서비스 중인 (네트워크, 자산). 한 행이 조합 하나.
이 표가 없으면: 보강이 다 끝난 조합만 `GET /assets`·고객 발급·송금 접수·입금 관리 여부에 여는 것(3.5절)을 지키지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드(`ETHEREUM_SEPOLIA` 등) — PK(1) |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호(`USDC`·`KRWK`) — PK(2) |
| `open_dttm` | `TIMESTAMPTZ` | NOT NULL | 서비스에 올린 시각 |

- 올리기(사용자 2026-11-27 확정 — 표 + scheduler 자동): `bcm-scheduler`가 보강을 마친 선점 안에서(끊긴 선점 — 만료 1분 전 경계·429 — 은 보강 없이, 내 토큰일 때 이미 커밋된 자원으로 — 3.1절), 재고 구성에 있고 이 표에 없는 조합마다 두 조건을 확인하고 `INSERT … ON CONFLICT DO NOTHING`: ① READY·ASSIGNED 재고 중 그 조합 자산 자원이 없는 것이 없음, ② 그 조합 자산 자원이 있는 READY·ASSIGNED 재고가 하나 이상 있음. 처음 배포는 첫 재고가 READY가 된 뒤에야 올라간다(②).
- 자릿수·토큰 주소(`contract` — EVM 컨트랙트, Solana mint)는 저장소 카탈로그 파일에서 읽는다(표에 두지 않음).
- 빼기는 나중(3.5절).
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`(올릴 조합 찾기)·`bcm-api`(자산 목록·발급·송금 접수)·`bcm-relay`(입금 관리 여부).

예(첫 READY가 생긴 09:02에 다섯 조합을 올림)

| ntwk_cd | tkn_smbl | open_dttm |
|---|---|---|
| `ETHEREUM_SEPOLIA` | `USDC` | 2026-11-30 09:02+09 |
| `ETHEREUM_SEPOLIA` | `KRWK` | 2026-11-30 09:02+09 |
| `BASE_SEPOLIA` | `USDC` | 2026-11-30 09:02+09 |
| `BASE_SEPOLIA` | `KRWK` | 2026-11-30 09:02+09 |
| `SOLANA_DEVNET` | `USDC` | 2026-11-30 09:02+09 |

### 5.9 계정 주소 — `bcm_acnt_addr_m` (사용자 2026-12-01)

목적: 계정이 가진 주소. 한 행이 계정 하나의 네트워크 하나(주소 하나). 재고는 벤더 자원과 상태만 갖고, 어느 계정이 어느 주소를 가졌는지는 이 표에 둔다.
이 표가 없으면: 발급 응답·입금 계정 귀속·송금 출발 주소가 계정의 주소를 찾을 곳이 없다(재고 행에는 연결 칼럼이 없음).

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `acnt_id` | `VARCHAR(64)` | NOT NULL | 계정 id — PK(1), FK `bcm_acnt_m` |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드(`ETHEREUM_SEPOLIA` 등) — PK(2) |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 그 네트워크의 계정 주소, 정규형(EVM 소문자, Solana base58 그대로) |
| `stck_no` | `BIGINT` | NOT NULL | 출처 재고 — 서명할 vault·키를 찾는 길 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(연결 또는 보강) |

- PK `(acnt_id, ntwk_cd)` — 계정 하나에 네트워크마다 주소 하나. `acnt_id` FK는 PK 왼쪽이라 인덱스 따로 없음.
- UNIQUE `(ntwk_cd, wllt_addr)` — 한 네트워크의 주소 하나는 계정 하나에만. 입금 판단의 받는 주소 찾기도 이 인덱스.
- FK `(stck_no, ntwk_cd, wllt_addr)` → `bcm_ntwk_rsrc_m (stck_no, ntwk_cd, wllt_addr)` — 계정 주소는 출처 재고의 그 네트워크 주소와 같아야 한다(다른 재고·다른 주소를 넣지 못함 — 서명 키와 주소가 어긋나지 않게).
- CHECK `wllt_addr !~ '\s'` — 주소에 공백 없음.
- 인덱스 `(stck_no)` — 복합 FK, 보강 때 재고로 계정 찾기.
- 쌓기만 한다. 계정 주소는 바뀌지 않는다. INSERT·SELECT 권한만(UPDATE·DELETE 없음).
- 넣는 곳 둘:
  - 연결(3.4절, `bcm-api`) — 재고 `READY → ASSIGNED` UPDATE 뒤 그 재고의 네트워크 자원 전부를 `INSERT … SELECT`.
  - 보강(3.5절, `bcm-scheduler`) — ASSIGNED 재고에 새 네트워크 자원을 넣는 트랜잭션에서 그 네트워크 한 줄(그냥 INSERT — 충돌하면 보강 전체를 되돌리고 경보).
- 계정 하나에 재고 하나 — 제약을 따로 두지 않는다. 발급은 계정 행 잠금 아래에서 계정 주소가 없을 때만 재고를 연결한다(3.4절). 재고 하나가 계정 하나에만 가는 것은 `READY → ASSIGNED` 조건부 UPDATE다(5.2절).
- 잠금: 보강은 재고 행을 잠근 뒤 이 표에 넣는다. FK 확인이 계정 행에 KEY SHARE 잠금을 걸어 같은 계정의 발급 트랜잭션(계정 행 `FOR UPDATE`)이 끝나길 기다린다. 이미 연결된 계정의 발급은 재고 행을 잠그지 않아 서로 기다리지 않는다.
- 서명 경로(`bcm-executor`): 출발 (계정, 네트워크) → 이 표의 `stck_no` → vault·키 자원(5.4절)·네트워크 자원(Dfns 지갑 id, 5.5절). Fireblocks asset id는 환경별 자산 대응에서 읽는다.
- 쓰기 `bcm-api`(연결)·`bcm-scheduler`(보강). 읽기 `bcm-api`(발급·주소 조회)·`bcm-scheduler`(보강할 계정 찾기)·`bcm-relay`(입금 계정 귀속)·`bcm-executor`(송금 출발 주소·서명 경로). 송금 접수(`bcm-api`)는 받는 주소가 BCM 주소인지 이 표와 재고 기본 주소(5.5절)로 본다(transfer.md 1절).
- CORE `daw_cust_dpst_addr_m`과 같은 모양((계정, 네트워크, 주소) — 5.15절).

예(재고 101은 고객 계정, 102는 옴니버스 계정 — 5.2·5.5절과 이어짐)

| acnt_id | ntwk_cd | wllt_addr | stck_no | frst_reg_dttm |
|---|---|---|---|---|
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 101 | 2026-11-30 10:00+09 |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 101 | 2026-11-30 10:00+09 |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe` | 101 | 2026-11-30 10:00+09 |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 102 | 2026-11-30 10:30+09 |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 102 | 2026-11-30 10:30+09 |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ` | 102 | 2026-11-30 10:30+09 |

- 운영 자금 계정(`acc_01k71v6ct0fh6sn2sz5regrjtt`)은 아직 발급하지 않아 행이 없다. 발급 응답은 행마다 그 네트워크의 서비스 목록 자산(5.8절 — Ethereum·Base는 USDC·KRWK, Solana는 USDC)을 붙여 다섯 줄이다.
- 은행 계정 주소 발급 표(`bcm_addr_isu_m`)는 2026-11-30에 뺐다(5.13절).

### 5.10 연결 환경·채우기 lease — `bcm_prvd_bndg_m` (common)

목적: 이 DB가 붙은 벤더 연결 환경(provider·API 환경·배포 모델·테넌트·네트워크 모드)과 채우기 lease. 행은 하나뿐(배포 하나에 벤더 하나).
이 표가 없으면: 다른 벤더 환경의 설정으로 떠서 다른 테넌트에 재고를 만들 수 있고(common.md 1절), scheduler 둘이 같은 bulk 작업을 동시에 보내거나 lease를 잃은 실행자가 결과를 덮어쓴다(3.1절).

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `bndg_no` | `SMALLINT` | NOT NULL | PK, CHECK `bndg_no = 1` — 행은 하나뿐 |
| `prvd_cd` | `VARCHAR(64)` | NOT NULL | provider — `dfns` · `fireblocks` · `local`(개발 전용 로컬 벤더) |
| `api_env` | `VARCHAR(256)` | NOT NULL | API 환경(Fireblocks 지역, Dfns API host) |
| `dply_mdl_cd` | `VARCHAR(64)` | NOT NULL | 배포 모델 |
| `tnnt_id` | `VARCHAR(128)` | NOT NULL | Fireblocks workspace id · Dfns org id · 로컬 벤더 인스턴스 id |
| `ntwk_mode_cd` | `VARCHAR(64)` | NOT NULL | `testnet` · `mainnet` |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각 |
| `lease_tkn` | `VARCHAR(64)` | NULL | 채우기 lease 지금 소유 토큰(선점마다 새로) |
| `lease_expr_dttm` | `TIMESTAMPTZ` | NULL | lease 만료 시각(선점 + 5분) |

- DB 하나에 행 하나(배포 하나에 벤더 하나라 채우기 lease도 하나). 기동 때 `INSERT … (1, …) ON CONFLICT DO NOTHING` 뒤 그 행을 다시 읽어 provider를 포함한 다섯 값을 설정과 대조한다(동시에 처음 뜬 앱도 남은 한 행과 대조).
- `prvd_cd = local`이고 `ntwk_mode_cd = mainnet`이면 이 행을 처음 기록하기 전에 기동 거절(common.md 1절).
- 로컬 벤더는 다시 올릴 때마다 새 인스턴스 id를 준다. 순서: BCM 앱을 모두 멈춤 → 새 id를 설정의 `tnnt_id` 값으로 → 띄우면 위 대조에서 기동 거절 → 개발 DB를 비우고 띄운다(사용자 2026-12-03).
- 다섯 값은 바꾸지 않는다. `bcm-scheduler`에만 `lease_tkn`·`lease_expr_dttm` 두 칼럼의 UPDATE 권한을 준다. DELETE 권한은 없다.
- CHECK `(lease_tkn IS NULL) = (lease_expr_dttm IS NULL)` — 토큰과 만료 시각은 함께 있거나 함께 없다.
- 선점: `UPDATE … SET lease_tkn = 새 토큰, lease_expr_dttm = … WHERE bndg_no = 1 AND (lease_tkn IS NULL OR lease_expr_dttm < now())`, 1행이면 선점.
- 회차·시도 만들기와 결과 반영 트랜잭션은 첫 문장으로 `SELECT … FROM bcm_prvd_bndg_m WHERE bndg_no = 1 AND lease_tkn = 내 토큰 FOR UPDATE`를 한다. 1행이면 커밋까지 행이 잠겨 새 실행자의 선점 UPDATE가 기다린다. 0행이면 되돌린다(이미 커밋한 호출 행이 있으면 응답 기록만 따로 남김 — 목록 조회는 전부 버림, 5.7절).
- 해제: `UPDATE … SET lease_tkn = NULL, lease_expr_dttm = NULL WHERE bndg_no = 1 AND lease_tkn = 내 토큰`.
- 만료 1분 전부터는 새 벤더 호출을 시작하지 않고, 진행 중 호출을 반영하고 ③ 마무리의 완성 표시·서비스 올리기를 한 뒤 위 해제로 끝낸다(3.1절, 사용자 2026-12-03·12-08). 벤더 호출 시간 한도는 1분 미만이다(기동 검사).
- 한도 초과(429, 3.2절)로 멈출 때는 해제하지 않고 `UPDATE … SET lease_expr_dttm = now() + Retry-After(모르면 60초) WHERE bndg_no = 1 AND lease_tkn = 내 토큰`을 한다 — 429를 직접 받은 모든 경우(1·2단계·보강·조회)에 같다. 호출 행이 있으면 그 응답 기록과, `CREATE`면 `FAILED`와도 한 트랜잭션이다(결과 칸은 `CREATE`에만, 5.7절). 그 시각까지 어느 scheduler도 선점하지 않는다(사용자 2026-12-02). 멈춘 뒤에도 ③ 마무리의 완성 표시·서비스 올리기는 내 토큰으로 한다(3.1절, 사용자 2026-12-08).
- 쓰기·읽기 `bcm-api`·`bcm-scheduler`(기동 때), lease는 `bcm-scheduler`.

예(행은 하나 — 선점 중과 해제 뒤)

| bndg_no | prvd_cd | api_env | dply_mdl_cd | tnnt_id | ntwk_mode_cd | frst_reg_dttm | lease_tkn | lease_expr_dttm |
|---|---|---|---|---|---|---|---|---|
| 1 | `dfns` | `https://dfns-api.onprem.example` | (온프렘) | `or-01kx0-test0-e00000000000test` | `testnet` | 2026-11-30 08:00+09 | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 09:05+09 |
| 1 | `dfns` | `https://dfns-api.onprem.example` | (온프렘) | `or-01kx0-test0-e00000000000test` | `testnet` | 2026-11-30 08:00+09 | NULL | NULL |

### 5.11 보류·수동 처리와 푸는 방법

API로 열지 BCM 안 도구로 둘지는 정하지 않는다(사용자 2026-11-27). 아래는 무엇을 확인하고 어떤 행이 어떻게 바뀌는지만. 푸는 방법은 재고 버리기와 작업 id 넣기 둘뿐이다.

| 멈춤 | 확인할 것 | 푸는 방법(바뀌는 행) |
|---|---|---|
| Dfns bulk 시작 응답 유실(작업의 `BULK_START` 행이 있는데 `job_id` 없음, 그 응답 기록에도 작업 id 없음 — 응답 기록에 있으면 scheduler가 자동으로 복원, `BULK_START` 행이 없으면 아직 안 보낸 것이라 5.3절대로 첫 전송, 3.1절) | 벤더에 그 접두어 지갑들이 생겼는지 | 생겼으면 확인한 작업 id 넣기: `bcm_stck_bat_m.job_id`(`WHERE job_id IS NULL`) → 다음 주기에 이어받음. 안 생겼으면 그 작업의 재고를 `PENDING→DISCARDED` |
| Fireblocks bulk 시작 응답 유실, 첫 전송 뒤 24시간 지남(`job_id` 없음, 그 응답 기록에도 작업 id 없음 — 24시간 안에는 scheduler가 같은 키·요청으로 재전송하고 응답에서 작업 id를 확인하면 저장한다 — 첫 응답이 오류면 같은 오류가 돌아올 수 있고(FB-IDEMP-01) 끝내 id를 얻지 못하면 이 줄로 온다, 3.1절. 사용자 2026-12-02: 이름 조회 복구 뺌) | 벤더에 그 bulk 작업(vault 이름 `접두어-재고 번호`)이 생겼는지 | 작업 id를 확인했으면 넣기: `bcm_stck_bat_m.job_id`(`WHERE job_id IS NULL`) → 다음 주기에 이어받음. 안 생겼거나 작업 id를 확인하지 못하면 그 작업의 재고를 `PENDING→DISCARDED`(뒤에 생긴 vault는 연결하지 않음 — 벤더 자원은 지우지 않음) |
| Fireblocks 작업 Error·Canceled·Pending Approval | 벤더 콘솔의 작업 상태·승인 | 승인되면 자동으로 이어짐. 끝내 실패면 그 재고 `PENDING→DISCARDED` |
| bulk 결과 주소가 다른 재고 주소와 겹침(그 재고만 PENDING, 5.5절) | 두 재고의 벤더 자원과 주소 | 그 재고 `PENDING→DISCARDED` |
| Dfns 작업 PartiallyCompleted·Failed(만든 지갑만 맞춤) | 남은 재고 번호의 지갑이 없는지 | 남은 재고 `PENDING→DISCARDED` |
| Dfns 작업 지갑 목록을 한 선점 안에 끝까지 읽지 못함(lease 만료 1분 전 규칙으로 같은 작업에서 반복, 3.1절) | 경보로 쪽 수·응답 시간 | 먼저 줄인 목표 수를 scheduler에 적용한 뒤 그 작업의 PENDING 재고를 `PENDING→DISCARDED`(벤더 자원은 지우지 않음) — 다음 채우기가 줄인 크기로 새 회차를 만든다 |
| 작업은 Success·Completed인데 이름(재고 번호·접두어 + N)으로 못 맞춘 재고 | scheduler가 Fireblocks는 그 작업 응답의 `vaultAccounts`를, Dfns는 작업 지갑 목록의 모든 페이지를 대조했는지 | 맞춘 재고는 scheduler가 반영한다. 운영자가 바꿀 수 있는 것은 끝내 못 맞춘 PENDING 재고의 `PENDING→DISCARDED`뿐(자원을 손으로 붙이지 않음) |
| 벤더 한도 초과(429) — 2단계·보강·조회·bulk 작업 조회(3.1·3.2절). 작업 id 없는 bulk 시작의 429는 이 줄이 아니다 — Dfns는 바로 위 'Dfns bulk 시작 응답 유실' 줄, Fireblocks는 24시간 안 같은 키 재전송 뒤에도 id가 없으면 'Fireblocks bulk 시작 응답 유실' 줄 | 경보만(계속 나면 한도·목표 수·확인 간격 설정) | scheduler가 재고를 버리지 않고 대기(lease 만료 = 지금 + `Retry-After`, 모르면 60초) 뒤 선점에서 이어 간다 — `CREATE`의 429는 새 생성 요청, 목록 조회는 5.7절대로 다시 시작(`BULK_FIND` 첫 쪽부터, `EXIST_FIND` 만들기부터). 사람이 바꿀 행 없음 |
| 2단계 완료 아님(거절·결과 모름·응답 없음·주소 이상 — 한도 초과 429 제외, 위 줄) — PENDING·READY 재고 | 경보만(원인 확인) | scheduler가 같은 트랜잭션에서 그 재고를 `PENDING·READY→DISCARDED`(3.2절). 다음 채우기가 새 재고를 만든다. 사람이 바꿀 행 없음 |
| 같은 경우 — ASSIGNED 재고 보강 중 | 없음(계속 실패하면 경보만) | scheduler가 다음 선점에서 그 조합만 새 요청으로 다시 만들고, '이미 있음' 거절이면 한 번 조회해 딱 하나·주소 같음일 때 붙인다(3.3절). 그동안 그 조합은 서비스 목록에 오르지 않는다(5.8절 ①). 사람 처리 없음 |
| 보강 응답이 DISCARDED 재고로 옴 | 없음(응답 기록·경보만) | 할 일 없음 |
| 연결 전 재고 주소(PENDING·READY·DISCARDED)로 들어온 입금 — 자산·서비스 목록과 상관없이(3.6절) | 경보(폐기할 때·이미 DISCARDED 주소 입금 때, 3.6절). 입금 관찰 기록은 F4, 처리 방법은 나중(운영 설계) | 재고는 relay가 자동으로 `PENDING·READY→DISCARDED`(이미 ASSIGNED면 계정 주소로 deposit.md 3.2절 표를 처음부터). F1에서 풀 것 없음 — 다시 연결하지 않음 |
| 연결할 READY 재고 없음(503) | 채우기 진행·위 멈춤들 | 채우기가 끝나면 저절로 풀림 |

- 버린 재고(DISCARDED)의 벤더 자원은 지우지 않는다(BCM은 지갑을 지우지 않음). 버린 재고는 다시 연결하지 않으므로 그 주소가 계정에 붙지 않는다.
- 버리기·작업 id 넣기는 조건부 UPDATE라 바뀐 행이 0이면 아무것도 하지 않는다.
- bulk 시작 응답 유실(Dfns·Fireblocks 두 줄)의 작업 id 넣기와 그 작업의 재고 버리기는 같은 트랜잭션에서 작업 행(`bcm_stck_bat_m`)을 먼저 잠근 뒤(`SELECT … FOR UPDATE`) 결정한다. 버리기 전에 `job_id`와 그 시작 호출의 응답 기록에 작업 id가 없음을 다시 확인하고, 넣기 전에 그 작업에 PENDING 재고가 남았음을 확인한다. 재고 버리기의 운영자 기록은 지금 두지 않는다(사용자 2026-11-27 추천대로 — 경보·로그).

### 5.12 사용자 결정(2026-11-27·11-30·12-01·12-02·12-03·12-07)

결정:
1. `externalAccountId`의 DB 칼럼은 `ext_acnt_id`.
2. 재고 구성 고정 표는 3절대로 둔다(`bcm_stck_cmps_l`).
3. 공개 목록은 표 + scheduler 자동 올림.
4. 자산별 주소 칸을 둔다(2026-11-30 바꿈 — 처음은 칸 없음). 지금 값은 같은 네트워크 주소와 같아야 하고, Fireblocks가 다르게 주면 완료 아님(3.2절). → 2026-12-03 칸을 뺌(29번).
5. bulk 칼럼은 재고 행에서 뺀다(줄이기에서 벤더 bulk 작업 표 하나 + 재고 행 두 칼럼으로 바꿈, 5.13절).
6. 상태 값 CHECK 없음(앱 검사) — 결정 목록 8절 줄을 정리했다.
7. 옴니버스 하나 규칙은 없앤다 — 같은 용도 계정 개수를 제한하지 않는다(사용자 2026-11-30, 처음 결정은 부분 UNIQUE).
8. 계정 종류는 앱 검사.
9. bulk 작업 상태 조회는 종결 결과·지갑 목록만 기록(이름 조회는 2026-12-02에 뺌 — 21번).
10. 재고 버리기의 운영자 기록은 지금 두지 않음.
11. 출금 주소의 마지막 배정 시각은 송금 표 설계(F3)에서.
12. Dfns HD 파생 경로는 Dfns HD 결정 때(마스터 키 id만 벤더 bulk 작업 표에).
13. 연결 전 재고(PENDING·READY) 주소로 들어온 입금은 자산·공개 목록과 상관없이 그 재고를 버리고 입금은 기록만(사용자 2026-11-30, 3.6절). 결정 목록 2절 줄을 고쳤다.
14. 2단계 복구 조회 없음(사용자 2026-11-30, 3.2·3.3절): 완료로 확인되지 않으면(한도 초과 429 제외 — 24번) 연결 전 재고는 버리고, 연결된 재고 보강은 다음 선점에서 새 요청으로 성공할 때까지 다시(계속 실패하면 경보만), 지갑이 둘 생기면 먼저 확인된 하나만 붙이고 나머지는 기록만. 결정 목록 2절 줄을 고쳤다.
15. 연결된 재고 보강의 '이미 있음' 뒤 조회(사용자 2026-11-30, 3.3절): Fireblocks 1026·Dfns 오류 코드 없는 400이면 그 선점에서 그 vault·키의 그 네트워크(자산) 지갑을 한 번 조회, 딱 하나이고 주소가 기존 주소와 같으면 붙임, 아니면 경보만·다음 선점에서 다시. 기다렸다 다시 묻기·만료 판단·사람 처리 없음. 호출 종류 `EXIST_FIND` 하나를 더함.
16. 자산 행에 Fireblocks asset id 칼럼 `vndr_ast_id`(Dfns NULL), 기동 때 환경별 자산 대응과 다른 행이 있으면 기동 거절(사용자 2026-11-30, 5.6절·common.md 1절).
17. 벤더 호출 결과는 호출 행 두 칼럼(`rslt_dvcd`·`rslt_dttm`)에 둔다 — 요청 칼럼은 바꾸지 않고 두 칼럼만 칼럼 권한으로 한 번 쓴다(`WHERE rslt_dvcd IS NULL`). 결과 표를 따로 두지 않는다(사용자 2026-11-30 '추천대로'). 결정 목록 8절 줄에 이 예외를 덧붙였다.
18. 채우기 lease는 연결 환경 행 두 칼럼(`lease_tkn`·`lease_expr_dttm`)에 둔다 — 연결 환경 다섯 값은 바꾸지 않고 두 칼럼만 `bcm-scheduler`에 UPDATE 권한. lease 표를 따로 두지 않는다(사용자 2026-11-30 '추천대로').
19. 계정 주소를 재고와 분리 — 네트워크 단위(사용자 2026-12-01 '추천대로 네트워크 단위로'). 계정 주소 표 `bcm_acnt_addr_m`(5.9절)을 더하고 재고 행의 `acnt_id`·`asgn_dttm`과 그 CHECK·부분 UNIQUE를 뺐다(바뀜 — 처음은 재고 행에 연결 칼럼). 재고는 벤더 자원과 상태만, 발급·입금·송금은 계정 주소를 본다. 상태 `ASSIGNED`는 남긴다. 계정 하나에 재고 하나는 계정 행 잠금 아래 앱 규칙으로 지킨다(3.4절).
20. 첫 배포(F1) 재고 구성 체인은 EVM(Ethereum·Base)과 Solana(사용자 2026-12-02): Ethereum·Base × USDC·KRWK, Solana × USDC(KRWK는 우리가 만든 ERC-20 테스트 토큰이라 Solana에 없음), USDT는 범위 밖. Tron·XRP Ledger는 나중(5.14절). 근거 정리 [chain-support-survey.md](../chain-support-survey.md).
21. Fireblocks 1단계 bulk 시작 응답을 잃고 첫 전송 뒤 24시간이 지나면 이름 조회로 맞추지 않는다 — Dfns와 같이 다시 보내지 않고 PENDING 그대로·경보, 운영자 처리(사용자 2026-12-02 '추천대로', 3.1절·5.11절). 24시간 안 같은 Idempotency-Key 재전송과 작업 Success 때 이름으로 재고 행을 맞추는 것은 그대로.
22. 발급이 연결할 READY 재고는 재고 번호(`stck_no`) 작은 것부터 고른다 — `ORDER BY stck_no … FOR UPDATE SKIP LOCKED LIMIT 1`(사용자 2026-12-02, 3.4절).
23. 보강(3.3·3.5절, ASSIGNED 재고 계정 주소 덧붙이기, 연결·보강 경합 시험)은 F1 다음 단계 F1b — 첫 배포 전에 만들고 테스트넷에서 시험(사용자 2026-12-02). F1은 채우기·연결·발급과 공개 목록(첫 READY 뒤 올림). 표 설계는 그대로.
24. 재고 채우기의 벤더 한도 초과(429)는 재고를 버리지 않는다(사용자 2026-12-02, 3.1·3.2절): `CREATE` 결과는 `FAILED`(값 둘 그대로)·재고 상태 그대로, 그 선점의 남은 벤더 호출을 멈추고 lease 만료를 지금 + `Retry-After`(모르면 60초)로 둔 뒤 대기 뒤 선점에서 그 재고가 지금 PENDING·READY·ASSIGNED이고 자원이 없으면 새 요청(Fireblocks 새 Idempotency-Key, 대기 중 DISCARDED면 보내지 않음). 목록 조회 부분은 26번으로 바뀜. 근거는 중복 방지 장치(FB-VAULT-03·DFNS-WALLET-07) — 다시 보내 '이미 있음'이면 지금 규칙대로 PENDING·READY 버림. bulk 시작은 새 요청을 만들지 않는다.
25. 연결 전 재고(PENDING·READY) 주소 입금으로 재고를 버릴 때 운영 경보를 남긴다. 이미 DISCARDED인 재고 주소에 또 들어온 입금도 경보한다(사용자 2026-12-02, 3.6절). CORE 이벤트는 없고, 폐기만 하고 처리는 운영 설계로 미룬 11-30 결정은 그대로다(알림만 더함). 칼럼 추가 없음.
26. 목록 조회(Dfns 작업 지갑 목록 `BULK_FIND`, F1b `EXIST_FIND`)는 부작용 없는 읽기라 이어 읽지 않고, 한 선점 안에서 첫 쪽부터 끝까지 한 번에 읽는다(사용자 2026-12-03, 24번의 목록 부분을 대신함, 5.7절). 중간에 실패하면 읽은 것을 버리고 다음 선점(429면 대기 뒤)에서 다시 시작한다 — `BULK_FIND`는 첫 쪽부터, `EXIST_FIND`는 만들기부터(3.3절). 끝까지 읽은 뒤에만 호출 행 하나와 쪽마다 응답 행을 넣고 판단한다.
27. 채우기 lease(선점 + 5분, 연장 없음)는 만료 1분 전부터 새 벤더 호출(bulk 시작·작업 조회·목록 조회·`CREATE`)을 시작하지 않고, 진행 중 호출 반영 뒤 일반 해제한다(사용자 2026-12-03, 3.1·5.10절 — 해제 전 ③ 마무리는 31번). 남은 일은 다음 주기 선점이 이어받는다. 넘겨받을 때 앞선 `CREATE`의 결과가 기록되기 전에 다음 실행자가 그 시도를 빈 시도로 처리하거나 같은 대상에 다시 보낼 가능성을 줄인다. 벤더 호출 시간 한도는 1분 미만(기동 검사). 429 대기는 따로(해제 안 함). 1분은 진행 중 호출을 끝낼 여유이고, 커밋·응답 기록 지연이나 멈춤으로 그보다 먼저 넘겨받으면 2단계 `CREATE`는 결과가 빈 시도 규칙(3.2절), bulk 시작은 3.1절 벤더별 규칙 그대로다.
28. 로컬 벤더는 세 번째 provider `local`(개발 전용, 별도 저장소, architecture.md 1절)이다(사용자 2026-12-03, 5.10절). 네트워크 코드는 테스트넷 코드·`ntwk_mode_cd` `testnet` 그대로, `local`이면서 `mainnet`이면 연결 환경을 처음 기록하기 전에 기동 거절. 다시 올리면 BCM 앱을 멈추고 새 인스턴스 id를 설정의 `tnnt_id`로 넣어 띄운다 — 기동 대조에서 거절되면 개발 DB를 비운다. 개발용 provider였던 `fake`를 대신한다. 칼럼·CHECK는 그대로.
29. 자산 자원(`bcm_ast_rsrc_m`)의 주소 칸 `wllt_addr`를 뺀다(사용자 2026-12-03, 5.6절 — 4번을 바꿈). 자산 자원은 그 재고에 그 (네트워크, 자산)이 준비됐다는 표시(+ Fireblocks `vndr_ast_id`)뿐이고 재고 주소는 네트워크 자원 한 곳이다. 함께 뺀 것: UNIQUE `(ntwk_cd, tkn_smbl, wllt_addr)`, 그 표의 공백 CHECK. Fireblocks 토큰 wallet 주소가 기본 주소와 다르면 완료 아님은 저장 없이 검사로 남긴다. `bcm_acnt_rsrc_m`의 이름은 '계정 자원'에서 'vault·키 자원'으로(물리 이름 그대로). 세 표(네트워크 자원·자산 자원·계정 주소)는 합치지 않는다.
30. 회차 칼럼 이름에서 `bat_`를 뗀다(사용자 2026-12-07, 이름만 — 뜻·규칙·제약 모양 그대로): `bat_grp_no` → `rnd_no`(회차 번호, 재고·벤더 bulk 작업 두 표), `bat_idx` → `rnd_seq`(회차 안 순번), 시퀀스 `bcm_stck_grp_sq` → `bcm_stck_rnd_sq`. `bat_`는 벤더 bulk 작업(`bat_id`·`bat_knd_cd`)에만 남는다.
31. 선점이 끊겨도(만료 1분 전 경계·429) 벤더 호출이 없는 ③ 마무리의 완성 표시(PENDING→READY)와 서비스 올리기는 하고 끝낸다(사용자 2026-12-08, 3.1·5.8·5.10절). 보강은 하지 않는다(Dfns의 벤더 호출 없는 자산 행 넣기 포함), 올리기는 이미 커밋된 자원으로 두 조건을 검사한다. 만료 1분 전이면 그 뒤 일반 해제, 429면 해제하지 않음(27·24번 그대로). 칼럼 추가 없음.

새 네트워크·토큰을 더하는 순서 사실 확인(사용자 2026-11-30 — 정하지 않음): [account-stock-compare.md](account-stock-compare.md).

### 5.13 줄이기 앞뒤 비교 (사용자 2026-11-27 "표마다 이게 없으면 지금 무엇이 잘못되나")

| | 줄이기 전 | 줄인 뒤 |
|---|---|---|
| 표 수 | 16 | 12(2026-11-30 은행 계정 주소 발급 표를 빼 11, 2026-12-01 계정 주소 표를 더해 12) |
| 뺀 것 | | `bcm_vndr_rslv_l`(실패 풀기) — 풀기·다시 막기 장치 전체 |
| 합친 것 | | `bcm_vndr_rslt_l` → `bcm_vndr_call_l` 결과 두 칼럼 · `bcm_lease_m` → `bcm_prvd_bndg_m` lease 두 칼럼 · `bcm_stck_bat_l` → `bcm_stck_m.rnd_no`·`rnd_seq` |

표마다:

| 표 | 남김·합침·뺌 | 한 줄 이유 |
|---|---|---|
| `bcm_acnt_m` | 남김 | 계정 멱등·404 |
| `bcm_stck_m` | 남김(+회차 두 칼럼, 연결 칼럼 `acnt_id`·`asgn_dttm` 뺌 2026-12-01) | 재고 상태 — 발급할 READY 고르기, 재고 하나는 한 번만 연결(`READY → ASSIGNED`), 연결 전 입금 판단 |
| `bcm_acnt_addr_m` | 더함(2026-12-01) | 계정이 가진 주소(네트워크마다 하나) — 발급 응답·입금 귀속·송금 출발 주소, 주소가 두 계정에 붙지 않게 |
| `bcm_stck_cmps_l` | 남김 | 사용자 결정 2(3절대로) |
| `bcm_stck_bat_m` | 남김 | 작업 id·이름 접두어로 bulk를 이어받음 — Dfns는 재고 하나에 bulk 작업이 둘이라 재고 칼럼으로 못 둠 |
| `bcm_stck_bat_l` | 합침 | 작업의 재고 목록은 재고 행의 `rnd_no`로 충분, 번호는 재고 하나에 하나 |
| `bcm_acnt_rsrc_m` | 남김 | 다른 재고의 키·vault로 만든 지갑이 붙지 않게 하는 복합 FK의 대상(주소 안전) |
| `bcm_ntwk_rsrc_m` | 남김 | 주소와 UNIQUE(네트워크, 주소) — 주소가 두 계정에 붙지 않게 |
| `bcm_ast_rsrc_m` | 남김(+Fireblocks asset id 칼럼 2026-11-30, 자산 주소 칼럼은 2026-11-30에 더했다가 2026-12-03에 뺌) | READY 판정·보강·공개 목록 조건, asset id가 바뀐 채 옛 wallet을 완료로 세지 않게(기동 검사) |
| `bcm_vndr_call_l` | 남김(+결과 칼럼) | 보내기 전 요청 기록(목록 조회는 끝까지 읽은 조회 기록) — bulk 같은 요청 재전송, 2단계 결과가 빈 시도·다시 만들 대상 판단 |
| `bcm_vndr_rsp_l` | 남김 | 호출 하나에 응답이 여럿(bulk 재전송), lease를 잃은 실행자의 작업 id·완료 응답 복원, 남는 지갑 기록 |
| `bcm_vndr_rslt_l` | 합침 | 시도 하나에 결과 하나라 호출 행 칼럼으로 충분 |
| `bcm_vndr_rslv_l` | 뺌 | PENDING·READY 재고의 실패는 버리면 되고, ASSIGNED 보강 실패는 scheduler가 새 요청으로 다시 만든다(3.3절) — 사람이 풀 것이 없다 |
| `bcm_lease_m` | 합침 | 배포 하나에 벤더 하나라 lease도 하나 — 연결 환경 행에 두 칼럼 |
| `bcm_pblc_ast_m` | 남김 | 사용자 결정 3 |
| `bcm_addr_isu_m` | 뺌(2026-11-30) | 은행 계정 발급이 고객과 같은 방식(목록 전부 자동)이 되어 발급 기록이 필요 없다 |
| `bcm_prvd_bndg_m` | 남김(+lease 칼럼) | 다른 테넌트에 재고를 만들거나 다른 환경 주소가 섞이지 않게 |

205 리뷰(r1~r6)에서 더한 장치:

| 장치 | 남김·뺌 | 이유 |
|---|---|---|
| 계정 행 잠금용 `frst_reg_dttm` UPDATE 권한(r1) | 남김 | PostgreSQL `FOR UPDATE` 요건 |
| 연결 환경 한 행 PK(r1) | 남김 | 동시 첫 기동에도 환경 하나 |
| 재고 구성 고정 표(r1) | 남김 | 사용자 결정 2 |
| 네트워크 자원 복합 FK(r1) | 남김 | 주소 안전 |
| scheduler 읽기 권한(r1) | 남김 | 이어받기·보강에 필요 |
| 호출 결과·풀기를 쌓기만 하는 표로 분리(r1) | 결과는 호출 행 칼럼으로 합침, 풀기는 뺌 | 위 표 |
| 공개 목록 조건 ②(r1) | 남김 | 재고 0일 때 빈 목록이 열리지 않게 |
| Fireblocks 자산 id를 재고마다 두지 않음(r1) | 바뀜(2026-11-30 결정 16) | 자산 행에 asset id를 둠 — 기동 검사로 id 변경을 막음 |
| `BULK_FIND`·이름 조회 기록(r1) | 남김(이름 조회는 2026-12-02에 뺌 — 5.12절 21번) | bulk 복구 근거 |
| lease 행 `FOR UPDATE`(r1) | 남김(연결 환경 행으로) | lease를 잃은 실행자가 덮어쓰지 않게 |
| `NOT_FOUND`는 반영 지연 뒤 조회만(r2) | 뺌(2026-11-30) | 2단계 복구 조회를 뺌 |
| 호출 종류별 대상 CHECK(r2·r3·r6) | 남김 | 대상 없는 호출 기록을 막음 |
| 회차·순번을 재고와 같은 트랜잭션(r2) | 남김(재고 행 칼럼으로) | 재시작 때 이어받기 |
| 작업당 `BULK_START` 하나(r2) | 남김 | 같은 작업을 두 번 시작하지 않게 |
| 실패 풀기 뒤 조회·다시 막기(r3~r5) | 뺌 | 풀기 장치를 뺌 |
| bulk 결과 주소 충돌은 그 재고만 PENDING(r3) | 남김 | 주소 안전 |
| `rcv_dttm`은 DB INSERT 시각(r5) | 남김(기록 시각) | 반영 지연 판정이 없어져 판단에 쓰지 않음 |

2단계 복구 장치 없애기(사용자 2026-11-30)에서 뺀 것:

| 장치 | 이유 |
|---|---|
| 복구 조회 호출 `FIND`와 그 참조 | 완료로 확인되지 않으면 버리거나(연결 전) 새 요청(연결됨). 연결된 재고의 '이미 있음' 뒤 한 번 조회만 `EXIST_FIND`로 남김(보충 2026-11-30, 3.3절) |
| 결과 `NOT_FOUND`·`VENDOR_REJECTED`·`OUTCOME_UNCERTAIN`·`EXPIRED`·`ADDRESS_CONFLICT` | 결과는 `DONE`·`FAILED` 둘로 충분 — 원인은 응답 기록·경보 |
| 반영 지연·시도 한도·응답 시간 한도(응답 유실 뒤 복구 여부를 정하던 대기·만료 기준)·'응답 없음' 응답 행 | 조회로 '없음'을 판단하지 않음. 벤더 호출 하나의 호출 시간 한도는 그대로 둔다(3.2절) |
| 복구 후보 대조(Dfns 네트워크·signingKey, Fireblocks vault·자산 id) | 연결 전 재고는 조회하지 않음. `EXIST_FIND`의 대조(딱 하나·주소 같음)만 남김(3.3절) |
| 결과 쓰기 때 응답 다시 읽기·새 `CREATE` 때 직전 응답 확인 | 늦은 완료는 남는 지갑으로 기록만(3.3절) |

### 5.14 나중 목록

- 재고 구성에서 조합 빼기·서비스 목록에서 내리기(3.5절).
- 운영 화면용 재고 조회(상태별 수, 멈춘 재고 목록) — 대시보드 조회 API를 정할 때(사용자 2026-11-27).
- 벤더 응답 원문 보관 기간·지우기(DBA와) — 송금 표 설계 때 함께.
- 파티셔닝 — 1억 행이 넘는 표가 생기면.
- 집금(sweep) 설계 때 모을 곳(옴니버스 계정)을 어떻게 정할지 — 옴니버스가 여럿일 수 있다(사용자 2026-11-30).
- Tron(USDT)·XRP Ledger를 재고 구성에 더하기 — 조사 [chain-support-survey.md](../chain-support-survey.md)(사용자 2026-12-02).
- Dfns 온프렘 HSM에서 Solana bulk(HD, Ed25519 hardened 전용) 동작 확인 — 온프렘 시험 때, 안 되면 Solana 지갑을 하나씩 만드는 경로([chain-support-survey.md](../chain-support-survey.md))(사용자 2026-12-02).
- 이미 쓰는 재고에 키가 다른 체인을 더할 때(Dfns 새 키 만들기) — 지금 보강(3.5절)은 기존 키로 지갑만 더한다(사용자 2026-12-02).
- 재고가 아닌 출처의 계정 주소(Dfns HD 파생·AA 등) — 계정 주소 표의 출처 칸(지금 `stck_no` NOT NULL)을 그때 정한다(사용자 2026-12-01).

### 5.15 CORE와 맞춰 본 것 (DAW-CORE 테이블 관계도 `docs/vendor/bcm.html`, 2026-11-06 저장본 — 지금과 다를 수 있음, 칼럼 글과 그림 스크립트 안의 표 설명을 봄)

CORE 계약을 바꾸지 않았다. 아래는 맞춰 본 결과와 CORE와 이야기할 것의 목록이다.

- 칼럼 이름을 CORE에 맞춤(사용자 2026-11-30): `reg_dttm`→`frst_reg_dttm`, `isu_dttm`→`iss_dttm`, `addr`→`wllt_addr`(`bcm_ntwk_rsrc_m`), `call_dttm`→`req_dttm`, `rslt_cd`→`rslt_dvcd`.

| CORE 표 | BCM 쪽 | 맞춰 본 것 |
|---|---|---|
| `daw_cst_m`(`cst_id` 시퀀스, `cstno` 계정계 고객번호) | `bcm_acnt_m.ext_acnt_id` | `externalAccountId` 설명의 예가 "CORE의 고객 번호"라 `cstno`가 들어올 자리로 맞는다. CORE가 `cst_id`·`cstno` 중 무엇을 보낼지는 CORE가 정한다. BCM `accountId`를 담을 칼럼이 CORE 고객 표에 보이지 않는다 — 주소 발급·조회 경로에 `accountId`가 필요하다(목록 1) |
| `daw_cust_dpst_addr_m`(`cstno`·`blkc_ntwk_dvcd`·`dpst_addr`·`addr_stcd` 발급됨·폐기됨) | `bcm_acnt_addr_m`(계정·네트워크·주소, 5.9절), 주소 발급 응답(조합마다 한 줄) | 같은 모양이다 — (계정, 네트워크)마다 주소 하나(결정 19). BCM 응답은 (네트워크, 자산)마다 한 줄이라 CORE는 네트워크로 합쳐 담는다. BCM에는 주소를 바꾸거나 폐기하는 API가 없어 CORE의 `폐기됨`은 BCM이 알려 주지 않는다(목록 2) |
| `daw_wllt_m`(회사지갑·고객옴니버스, 네트워크, `wllt_addr`, `vault_ref`) | 은행 계정(`BANK_TREASURY`·`CUSTOMER_OMNIBUS` 등) + 운영 주소 발급 | 주소는 운영 주소 발급·목록으로 받는다. `vault_ref`(벤더 볼트 id)는 BCM이 밖에 주지 않는다(벤더 자원은 BCM 안, 5.4절). 내부 이동 요청의 `from`·`to`는 BCM `accountId`라 CORE 지갑 표에 `accountId`가 필요해 보인다(목록 3) |
| `daw_coin_ntwk_m`(`cntr_addr`·`dcml_cnt`·`tkn_smbl`)·`daw_blkc_ntwk_m`(`ntwk_cd` 등) | `GET /assets`(`network`·`symbol`·`decimals`·`contract`), 서비스 목록 | 같은 사실(토큰 주소 — EVM 컨트랙트·Solana mint, 자릿수)을 양쪽이 갖는다. BCM 쪽 정본은 저장소 카탈로그이고 CORE는 `GET /assets`로 맞출 수 있다. 네트워크 id(`ETHEREUM_SEPOLIA` 꼴)와 CORE `blkc_ntwk_dvcd`의 대응은 CORE가 둔다(목록 4) |
| `daw_untrk_tkn_rfnd_l`(`dpst_tx_hash`·`dpst_log_idx`·`src_addr`·`rcv_addr`·`tkn_cntr_addr`·`qty`·`onch_dcml_cnt`) | 목록 밖 자산 입금은 이벤트 없음(asyncapi), BCM 안 관찰 기록(F4) | 저장본의 표 설명(그림 스크립트 안의 설명 글)은 "감지·적재하지 않고, 요청이 오면 어드민이 체인 조회로 검증한 뒤 돌려보낸다"이다. 그래서 이 값을 BCM이 줄 필요는 저장본에서 나오지 않는다. 반환 송금을 BCM으로 할지는 BCM 운영 설계의 "대상 밖 토큰 오입금 돌려주기"와 함께(목록 5) |
| 수량 칼럼(`qty` 최소단위 정수 — 예: `daw_susp_l.qty`)과 자릿수 `daw_coin_ntwk_m.dcml_cnt`(온체인 decimals) | 금액은 실제 값의 소수 문자열, 서비스 중인 (네트워크, 자산)의 자릿수는 `GET /assets`의 `decimals` | 서비스 중인 (네트워크, 자산)의 온체인 수량은 CORE가 `dcml_cnt`(= `decimals`)로 바꿔 담을 수 있다. 비취급 토큰(`daw_untrk_tkn_rfnd_l.onch_dcml_cnt`)과 CORE 코인 원장 단위가 BCM 자릿수와 같다고는 보지 않았다 |

CORE와 이야기할 것(계약 변경 아님 — 목록만):
1. CORE 고객 표에 BCM `accountId`를 둘 곳.
2. CORE 입금 주소의 `폐기됨` 상태는 BCM이 만들지 않는다(BCM 주소는 바뀌지 않음).
3. CORE 지갑 표의 `vault_ref`는 BCM이 주지 않는다. 대신 은행 계정 `accountId`를 둘 곳.
4. 네트워크·자산 카탈로그는 `GET /assets`를 따를지.
5. 비취급 토큰 반환 — CORE 저장본은 어드민이 체인 조회로 검증한다고 적고 있다. CORE가 BCM 쪽 기록(목록 밖 입금 관찰)이 따로 필요하다고 할 때에만 BCM 운영 조회로 줄지 운영 설계 때 논의한다.
6. 별단 키 — 저장본 `daw_susp_l`의 표 설명은 `UNIQUE (coin_ntwk_id, tx_hash)`(같은 온체인 입금의 중복 별단 차단)이다. BCM은 한 거래에서 BCM 주소로 들어온 이동마다 따로 `bcTxId`·이벤트를 낸다. 같은 거래에서 같은 (네트워크, 자산)(같은 `coin_ntwk_id`)의 두 입금이 모두 별단이 되면 그 키로는 두 번째 건을 따로 기록할 수 없다 — 레그별 반환·귀속을 어떻게 가를지 CORE와 확인.
