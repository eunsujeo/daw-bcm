# 계정·주소 시퀀스

표 설계는 5절과 [테이블 관계도](../tables.html)(사용자 결정 반영, 줄인 안 — 확정, 사용자 2026-12-03).
그림과 제약의 `ref`는 계정의 호출자 키 칼럼이다. API 이름은 `externalAccountId`이고, DB 칼럼 이름은 5.1절.

계정(고객·은행)의 주소는 `bcm-scheduler`가 미리 만들어 둔 계정 지갑 재고(설정 composition의 네트워크·자산 전부)에서 연결한다(3절). 발급은 동기이고 벤더를 부르지 않는다(1.2절). 벤더를 부르는 것은 재고 채우기뿐이다.

재고는 미리 만든 벤더 자원과 상태만 갖는다. 어느 계정이 어느 주소를 가졌는지는 계정 주소 표(5.9절, 네트워크마다 주소 하나)에 둔다. 주소 발급 API·입금 판단·송금은 계정 주소를 본다(사용자 2026-12-01).

계정이 어떤 (네트워크, 자산)을 쓰는지는 계정 매핑(5.9절)에 둔다. 매핑 더하기(발급 API)·빼기는 DAW-CORE가 계정마다 요청한다(사용자 2026-12-08).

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

  C->>A: POST {assets: [{network, symbol}, …]}
  A->>U: 고객 계정 발급(accountId, assets)
  U->>U: 본문 확인(assets 1개 이상, 틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 계정 행 잠그기(FOR UPDATE — 고객 계정 아니면 404 ACCOUNT_NOT_FOUND)
    U->>D: public asset 읽기
    U->>D: 요청 조합의 계정 매핑 읽기(UNMAPPED인 것)
    alt 요청 조합 가운데 public asset이 아닌 것이 있음
      rect rgba(218, 54, 51, 0.18)
      U-->>U: 되돌림
      A-->>C: 400 ASSET_NOT_SUPPORTED
      end
    else 요청 조합 가운데 이 계정에서 뺀 것(UNMAPPED)이 있음
      rect rgba(218, 54, 51, 0.18)
      U-->>U: 되돌림
      A-->>C: 409 CONFLICT(MAPPING_REMOVED)
      end
    else 계정 주소가 없고 public asset이 다 있는 `READY` 재고도 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 되돌림, 경보
      A-->>C: 503 ADDRESS_STOCK_UNAVAILABLE(Retry-After)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 계정 주소가 없으면 public asset이 다 있는 `READY` 재고 하나 연결 + 그 재고의 네트워크 주소를 계정 주소로 저장(3.4절)
      U->>D: 요청 조합을 계정 매핑으로 저장(없는 조합만 MAPPED로 넣음, 넣은 조합마다 이력 MAP 한 줄 — 5.9절)
      U->>D: 이 계정의 매핑 × 그 네트워크의 계정 주소 읽기
      A-->>C: 200 items[{network, symbol, address}] — (network, symbol) 순
      end
    end
  end
```

- 본문은 `{"assets": [{"network", "symbol"}, …]}`이고 필수다(사용자 2026-12-08). 없거나 빈 객체·빈 배열이면 400 `VALIDATION_FAILED`(계정 확인보다 먼저), Content-Type은 공통 규칙(415). 형식 세부(같은 조합이 두 번 있을 때 등)는 API 문서(openapi)가 정본이다.
- 요청 조합마다 public asset 목록(`GET /assets`)에 있어야 한다. 하나라도 없으면 400 `ASSET_NOT_SUPPORTED`이고 아무것도 바꾸지 않는다.
- 요청 조합 가운데 이 계정에서 뺀 조합(1.3절 — `UNMAPPED`)이 하나라도 있으면 409 `CONFLICT`(`MAPPING_REMOVED`, `indexes`에 그 조합의 `assets` 번째)이고 아무것도 바꾸지 않는다. 뺀 조합은 그 계정에 다시 더할 수 없다(고객·은행 계정 모두, 사용자 2026-12-10). 400 `ASSET_NOT_SUPPORTED`를 먼저 본다.
- 요청 조합을 계정 매핑(5.9절 `bcm_acnt_ast_m`)에 `MAPPED`로 적는다. 이미 `MAPPED`인 조합은 그대로다(멱등 — 단위는 (계정, 네트워크, 자산)). 새로 넣은 조합마다 매핑 이력(5.9절 `bcm_acnt_ast_l`)에 `MAP` 한 줄을 같은 트랜잭션에 쌓는다(사용자 2026-12-08).
- 매핑을 더하는 것은 이 API를 이 계정에 처음 더하는 조합으로 다시 부르는 것이다. 설정 composition·public asset이 바뀌어도 BCM은 매핑을 바꾸지 않는다(3.5절).
- 응답은 이 계정에 매핑된 조합 전부(이번에 더한 것과 전에 더한 것)에 그 네트워크의 계정 주소(5.9절 — 네트워크마다 주소 하나)를 붙인 것이다. 순서는 주소 조회와 같은 (network, symbol) 오름차순. 매핑 전 입금을 알리는 칸은 두지 않는다(사용자 2026-12-08).
- 재고 고르기는 요청 조합과 상관없다 — 계정 주소가 없을 때 public asset이 다 있는 `READY` 재고 하나를 연결한다(3.4절). 계정 주소는 재고의 네트워크 전부에 생긴다. 주소가 있다는 것과 그 조합이 매핑됐다는 것은 다르다.
- 다시 보내면 같은 계정 주소를 돌려준다. 그 사이 public asset으로 올라온 조합은 매핑을 더해야 나온다.
- 지금 약속은 "자산 목록(`GET /assets`)에서 빠진 조합은 발급·빼기 응답과 주소 조회에서도 빠짐"이다(openapi). public asset 목록에서 내리기 설계 때 다시 본다(5.14절).
- 503이면 트랜잭션을 되돌려 아무것도 바꾸지 않는다. `Retry-After`는 설정값(초)이다.
- 같은 계정의 요청이 동시에 오면 계정 행 잠금으로 하나씩 처리된다.
- 벤더를 부르지 않는다. 주소 발급 이벤트는 없다.

### 1.3 고객 계정 매핑 빼기 — `POST /accounts/{accountId}/addresses/remove` (사용자 2026-12-08)

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST {assets: [{network, symbol}, …]}
  A->>U: 고객 계정 매핑 빼기(accountId, assets)
  U->>U: 본문 확인(발급과 같음, 틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 계정 행 잠그기(FOR UPDATE — 고객 계정 아니면 404 ACCOUNT_NOT_FOUND)
    rect rgba(46, 160, 67, 0.18)
    U->>D: 요청 조합의 매핑을 UNMAPPED로(조건부 UPDATE — MAPPED일 때만, 0행이면 그대로) + 바뀐 조합마다 이력 UNMAP 한 줄
    U->>D: 이 계정에 남은 매핑 × 그 네트워크의 계정 주소 읽기
    A-->>C: 200 items[{network, symbol, address}] — 남은 매핑, (network, symbol) 순
    end
  end
```

- 본문은 발급(1.2절)과 같은 꼴이고 필수다. public asset 목록에 없는 조합도 받는다(`ASSET_NOT_SUPPORTED` 없음). 본문 형식이 틀리면 400 `VALIDATION_FAILED`(계정 확인보다 먼저).
- 매핑이 없는 조합(처음부터 없거나 이미 뺀 것)은 그대로 둔다(멱등).
- 빼기는 되돌릴 수 없다 — 뺀 조합은 그 계정에 다시 더할 수 없다(1.2절 409). 매핑한 적 없는 조합(행 없음)은 빼기 요청에 있어도 `UNMAPPED`가 되지 않는다.
- 뺀 조합의 잔고(빼기 뒤에 확정된 입금 포함)는 그 계정에서 내부 이동으로 옮길 수 없다. 꺼내는 방법은 5.14절 나중 목록.
- 매핑만 뺀다. 계정 주소·재고는 그대로다. 계정 매핑 행을 `UNMAPPED`로 바꾸고(행은 지우지 않음), 바뀐 조합마다 매핑 이력에 `UNMAP` 한 줄을 같은 트랜잭션에 쌓는다(5.9절).
- 이미 만든 입금·접수한 송금은 매핑을 빼도 끝까지 간다(이미 만든 입금·접수한 송금에는 매핑을 쓰지 않는다 — deposit.md 3.2절 '매핑 밖 입금', transfer.md 1·2절).
- 이 흐름은 잔고를 보지 않는다 — 잔고가 남아 있어도 뺀다(사용자 2026-12-08). 그 계정은 뺀 조합으로 내부 이동 출발이 되지 않고, 출금용 계정이면 출금 Pool 고르기에서 빠진다(transfer.md 1·2절).
- 같은 계정의 발급·빼기가 동시에 오면 계정 행 잠금으로 하나씩 처리된다.
- 벤더를 부르지 않는다. 이벤트는 없다.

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
- 출금 Pool은 네트워크마다 출금 주소들의 묶음이다. 출금용 은행 계정(`BANK_WITHDRAWAL_POOL`) 하나는 네트워크마다 그 네트워크의 계정 주소 하나를 그 네트워크 Pool 주소로 낸다(Ethereum·Base는 같은 주소, Solana는 다른 주소 — 은행 계정도 설정 composition의 네트워크 전부에 계정 주소를 받는다, 2.2절). 출금용 계정은 여러 개 만들 수 있다(개수 제약 없음). 마지막 배정 시각은 네트워크 계정 주소마다 두고(transfer.md 1절, 출금 주소 배정 표 — transfer.md 10.7절), 출금 접수 때 transfer의 요청으로 고른다(막힘·원장 잔고 조건은 transfer.md 1절). 고를 대상은 그 (네트워크, 자산)이 매핑된 출금용 계정이다(5.9절 계정 매핑 — transfer.md 1절).
- 은행 계정 정책(두 사람 승인 등)은 BCM 밖에서 한다.
- 요청한 사람은 DAW-CORE가 기록한다. BCM은 요청자를 받지 않는다.
- 목록 `GET /admin/accounts`, 쓸 수 있는 용도 `GET /admin/account-purposes`.

### 2.2 은행 계정 주소 발급 — `POST /admin/accounts/{accountId}/addresses`

고객 계정 발급(1.2절)과 같다(사용자 2026-11-30·12-08). 다른 점은 경로와 계정 종류뿐이다.

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as account.usecase
  participant D as DB

  C->>A: POST {assets: [{network, symbol}, …]}
  A->>U: 은행 계정 발급(accountId, assets)
  U->>U: 본문 확인(assets 1개 이상, 틀리면 400)
  rect rgba(127, 127, 127, 0.15)
    note over U,D: 한 트랜잭션
    U->>D: 계정 행 잠그기(FOR UPDATE — 은행 계정 아니면 404 ACCOUNT_NOT_FOUND)
    U->>D: public asset 읽기
    U->>D: 요청 조합의 계정 매핑 읽기(UNMAPPED인 것)
    alt 요청 조합 가운데 public asset이 아닌 것이 있음
      rect rgba(218, 54, 51, 0.18)
      U-->>U: 되돌림
      A-->>C: 400 ASSET_NOT_SUPPORTED
      end
    else 요청 조합 가운데 이 계정에서 뺀 것(UNMAPPED)이 있음
      rect rgba(218, 54, 51, 0.18)
      U-->>U: 되돌림
      A-->>C: 409 CONFLICT(MAPPING_REMOVED)
      end
    else 계정 주소가 없고 public asset이 다 있는 `READY` 재고도 없음
      rect rgba(210, 153, 34, 0.20)
      U-->>U: 되돌림, 경보
      A-->>C: 503 ADDRESS_STOCK_UNAVAILABLE(Retry-After)
      end
    else
      rect rgba(46, 160, 67, 0.18)
      U->>D: 계정 주소가 없으면 public asset이 다 있는 `READY` 재고 하나 연결 + 그 재고의 네트워크 주소를 계정 주소로 저장(3.4절)
      U->>D: 요청 조합을 계정 매핑으로 저장(없는 조합만 MAPPED로 넣음, 넣은 조합마다 이력 MAP 한 줄 — 5.9절)
      U->>D: 이 계정의 매핑 × 그 네트워크의 계정 주소 읽기
      A-->>C: 200 items[{network, symbol, address}] — (network, symbol) 순
      end
    end
  end
```

- 본문·응답·매핑·멱등·503·동시 요청 규칙은 1.2절과 같다.
- 은행 계정 용도별 자산도 이 칸으로 정한다(예: 출금용 계정은 USDC만 매핑). 용도마다 BCM이 고정하지 않고 DAW-CORE가 요청한다(사용자 2026-12-08).
- 벤더를 부르지 않는다. 주소 발급 이벤트는 없다.

### 2.3 은행 계정 매핑 빼기 — `POST /admin/accounts/{accountId}/addresses/remove` (사용자 2026-12-08)

- 고객 계정 매핑 빼기(1.3절)와 같다. 다른 점은 경로와 계정 종류(은행 계정 아니면 404 `ACCOUNT_NOT_FOUND`)뿐이다.

## 3. 계정 지갑 재고 — bcm-scheduler

계정 하나(고객·은행)가 쓸 주소를 설정 composition(설정 — 첫 배포 값 Ethereum·Base × USDC·KRWK, Solana × USDC — 사용자 2026-12-02, Tron·XRP Ledger는 나중 5.14절)대로 모두 미리 만들어 둔다. 재고 하나 = 계정 하나분. 재고에는 풀·주소 역할이 없고 연결할 때 계정에서 정해진다.

- 재고 하나에 들어가는 것(vault·키·지갑)과 1단계 bulk·2단계로 나누는 것은 벤더마다 다르다 — 벤더별 차이: [vendor-differences.md](../../carry/vendor-differences.md) 2.1절.
- 재고의 자원(vault·키 자원·네트워크 자원·자산 자원)은 늘 재고에 딸린다. 연결(3.4절) 때 그 재고의 네트워크 주소를 계정 주소 표(5.9절)에 넣는다. 자원은 옮기지 않고, 계정 주소의 출처 재고(`stck_no`)로 찾는다(서명할 vault·키).
- 2단계 호출은 3.2·3.3절(호출을 먼저 적어 둠, 벤더 호출 하나, 복구 조회 없음 — 성공을 확인하지 못하면(한도 초과 429 제외) 연결 전 재고는 버리고, 연결된 재고는 새 요청으로 다시·'이미 있음' 거절 때만 한 번 조회).
- 설정 stock composition = 재고마다 만들 (네트워크, 자산). 사람이 설정을 바꿔 배포한다.
- public asset 목록(`bcm_pblc_ast_m`) = DAW-CORE가 계정에 매핑할 수 있는 (네트워크, 자산). backfill이 다 끝난 자산을 scheduler가 넣는다. 늘 설정 composition 안에 있다.
- stock composition(`bcm_stck_cmps_l`) = 재고를 넣을 때 재고마다 적어 둔 (네트워크, 자산) — 그때의 설정 stock composition에 있는 것. 예: (Ethereum, USDC)·(Base, KRWK)·(Solana, USDC). 나중에 설정 composition에 자산을 더해도 stock composition은 바뀌지 않는다 — 더한 자산은 backfill이 채운다(3.5절). 1·2단계 대상과 `READY` 재고 판정은 stock composition만 쓴다.
- `READY` 재고는 stock composition을 다 만든 재고다. 설정 composition에 조합을 더할 때는 3.5절.
- 벤더를 부르는 것은 `bcm-scheduler`뿐이다.

### 3.1 재고 채우기

핵심: 재고(계정 하나에 줄 지갑 묶음)마다 stock composition 가운데 빠진 것을 찾아 벤더에 만든다. 처음엔 bulk로 vault·키와 첫 지갑을 한꺼번에(1단계), 남은 것은 재고마다 하나씩(2단계). 다 차면 `READY` 재고. backfill(새 체인·자산 더하기)도 같은 '빠진 것 하나씩 만들기'다.

#### 한 라운드가 `READY` 재고가 되기까지 — 예

규칙은 아래 절들에 있고, 이것은 설명용 예다. 한 라운드는 여러 주기(주기마다 lease를 새로 잡음)에 걸칠 수 있다. 벤더 값은 Dfns 기준이다(벤더마다 다른 점은 벤더별 차이 2.1·2.2·2.10절).

- 라운드 번호: 새로 넣을 때만 라운드 행을 넣어 받고, `PENDING` 재고를 resume할 때는 새로 받지 않는다(라운드 — 아래 '이 절의 말').
- 때: 5.2절 예 뒤, 재고 105가 `READY` 재고가 된 때. `PENDING` 재고는 없다.
- 세기: 목표 10, 채우기 시작 비율 20%라 기준 2. `READY` 재고는 103·105 두 개라 기준 이하 → 넣는 수 10 − 2 = 8(라운드 최대 수 이하라 그대로). 목표 수는 이 예에서만 10으로 둔다(5.2절 예의 라운드 크기와는 맞추지 않음).

| 순서 | 하는 일 | 이 예의 값 |
|---|---|---|
| ① 넣기(한 트랜잭션) | 라운드 행·재고 행·stock composition·job 행 | 라운드 행 하나 — `rnd_no` 3. 재고 106~113(라운드 안 순번 0~7, 8행 모두 `rnd_no` 3·`PENDING`). stock composition 8 × 5 = 40행. job 2행 — `EVM`·`SOLANA`, 둘 다 `rnd_no` 3, 이름 접두어 `bcm-r3-evm-`·`bcm-r3-sol-`, job id는 보낸 뒤 받음 |
| ② 1단계 bulk 보내기 | job마다 요청을 적어 커밋한 뒤 보내고, 받은 job id를 저장 | 지갑 이름 = 접두어 + 0~7 → `bcm-r3-evm-0`~`bcm-r3-evm-7`, `bcm-r3-sol-0`~`bcm-r3-sol-7` |
| ③ 결과 맞추기 | job이 끝나면(다음 주기부터, 끝날 때까지 주기마다 조회) 결과를 그 job의 예상 이름 전체와 대조해 재고에 맞춤 | 예상 이름 `bcm-r3-evm-2` = 접두어 + 순번 2 → 재고 108(EVM 키·Ethereum 지갑). `bcm-r3-sol-2` → 재고 108(Solana 키·지갑) |
| ④ 2단계 하나씩 | 1단계 자원이 다 있는 재고마다 빠진 것을 만듦 | 재고 108의 EVM 키로 Base 지갑 하나 |
| ⑤ `READY` 재고 | stock composition을 다 만든 재고를 `READY` 재고로 | 재고 108 `PENDING → READY` |

재고 108 하나의 모습(`READY` 뒤) — 주소는 2개(EVM 주소 A, Solana 주소 B), stock composition은 5줄:

| stock composition | 주소 |
|---|---|
| (Ethereum, USDC) | EVM 주소 A |
| (Ethereum, KRWK) | EVM 주소 A |
| (Base, USDC) | EVM 주소 A(Ethereum과 같은 주소 — 같은 EVM 키) |
| (Base, KRWK) | EVM 주소 A |
| (Solana, USDC) | Solana 주소 B |

정상 흐름은 그림으로, 예외는 표로 정리한다. 화살표 글은 짧게 두고 세부는 그림 아래 목록에 둔다.

#### 정상 흐름

```mermaid
sequenceDiagram
  autonumber
  participant X as BCM(bcm-scheduler)
  participant D as DB
  participant V as 벤더

  X->>D: lease 잡기
  X->>D: 모자란 수 세기
  X->>D: 라운드 행·`PENDING` 재고 행 넣기(+ stock composition·bulk job 행) — 커밋
  note over X,V: 1단계 — bulk(벤더마다 다른 점은 벤더별 차이 2.2절)
  X->>D: bulk 요청 적기 — 커밋
  X->>V: bulk 시작
  V-->>X: job id
  X->>D: job id 저장
  note over X,V: 다음 주기부터는 매번 새로 lease를 잡은 뒤 조회
  X->>V: job이 끝났는지 확인·결과 받기
  rect rgba(46, 160, 67, 0.18)
  X->>D: 결과를 재고에 저장(vault·키·지갑·주소)
  end
  note over X,V: 2단계 — 빠진 것 하나씩(3.2절)
  X->>V: 빠진 자원 하나씩 만들기
  X->>D: 다 찬 재고를 `READY` 재고로
  X->>D: backfill·public asset으로 올리기
  X->>D: lease 놓기
```

- 언제 채우나:
  - `bcm-scheduler`가 간격마다 확인한다.
  - 아직 `PENDING` 재고가 있으면 새로 넣지 않고 그 재고의 벤더 job 상태를 보고 resume한다(아직 도는 중이면 다음 주기에 다시).
  - 없으면 `READY` 재고 수가 기준(목표 수 × 채우기 시작 비율) 이하이거나 아래 이어 채우기일 때 목표 수까지 채운다. 처음(재고 0)도 같은 규칙이다.
  - 이어 채우기: 직전 라운드(이 벤더의 가장 큰 `rnd_no`)의 재고 행 수가 라운드 최대 수 이상이고 `READY` 재고 수가 목표 수보다 적으면 기준과 상관없이 새 라운드를 넣는다.
    - 라운드가 하나도 없으면 이어 채우기가 아니다.
    - 재고 행 수는 상태와 상관없이 센다(`DISCARDED` 포함).
    - 지금 설정의 라운드 최대 수로 견준다. 설정을 올리면 이어 채우기가 끊길 수 있고(기준 규칙으로), 내리면 기준과 상관없이 목표까지 다시 이어 채울 수 있다.
    - 직전 라운드가 딱 라운드 최대 수로 목표에 닿았어도, 그 뒤 `READY` 재고 수가 목표 수보다 적어지면 한 번 더 넣는다(그 라운드는 라운드 최대 수보다 작아 다음부터 기준 규칙). 라운드 최대 수가 1이면 기준 없이 늘 이어 채운다.
    - 남은 `PENDING` 재고가 있으면(운영자 처리를 기다리는 재고 포함 — 5.11절) 이어 채우기도 멈춘다.
  - `READY` 재고 수 = 이 벤더의 `READY` 재고 행 수다. public asset이 그 재고에 다 있는지는 보지 않는다(넣은 뒤 설정 composition에 더한 자산이 없는 재고는 ③ 마무리의 backfill이 채운다 — 3.5절).
    - 발급(3.4절)은 그 가운데 public asset이 그 재고에 다 있는 것만 고른다. 그 재고에 있음 = `bcm_ast_rsrc_m`에 행이 있음(그 재고 지갑에 그 자산이 벤더에 만들어짐).
- 겹치지 않게:
  - 이 절의 말:
    - job = 벤더가 bulk 요청을 받아 돌리는 작업. 벤더가 id(job id)를 준다. BCM 쪽 행은 bulk 요청(`bcm_stck_bat_m`)이다.
    - 라운드 = 한 번에 같이 넣은 재고들(과 그 bulk job들) — 라운드 표(`bcm_stck_rnd_m`)의 한 행. 번호 `rnd_no`(라운드 행 번호), 라운드 안 순번 `rnd_seq`. 새로 넣을 때만 라운드 행을 넣는다(`PENDING` 재고를 resume할 때는 넣지 않음).
    - lease 동안 = lease를 잡은 한 번의 실행(새 벤더 호출 시작은 만료 1분 전까지, 저장은 takeover 전까지).
    - 조건부 UPDATE = WHERE에 기대하는 상태·토큰을 넣고, 바뀐 행 수(1/0)로 성공을 가림.
    - 롤백 = 그 트랜잭션에서 쓴 것을 모두 취소. 벤더 쪽에서 이미 일어난 일은 취소되지 않는다 — call 기록으로 이어 간다.
    - 내 토큰 = 이번에 lease를 잡을 때 쓴 값.
    - 반영 = 벤더 응답을 검사해 자원·결과·상태를 DB에 저장.
  - 채우기는 벤더마다 한 번에 하나만 진행한다.
  - lease 잡기: lease는 `bcm_prvd_bndg_m`의 lease 칼럼이다(행이 없으면 만든다).
    - `bcm_prvd_bndg_m`: 5.10절 연결 환경 — 배포 하나에 벤더 하나라 행 하나.
  - lease가 비었거나 만료된 행만 조건부 UPDATE로 새 토큰·만료 시각(now() + 5분)을 쓴다. 잡지 못하면 끝낸다.
  - job id 저장(`bcm_stck_bat_m.vndr_job_id`)·결과 반영·`READY` 재고 표시·lease 놓기는 모두 내 토큰일 때만 한다.
  - 채우기 반영은 lease 토큰 확인과 같은 트랜잭션에서, `PENDING` 재고만 바꾼다. `READY`·`ASSIGNED`·`DISCARDED` 재고는 덮어쓰지 않는다(backfill 반영은 3.5절).
  - 응답 기록은 토큰과 상관없이 남긴다(목록 조회는 예외 — 5.7절).
- 만드는 순서: 넣기 → 1단계 bulk → 2단계 하나씩 → backfill → `READY` 재고 → public asset으로 올리기 → lease 놓기
  - backfill은 그 실행이 시작할 때 `READY`·`ASSIGNED`였던 재고만 본다. 이번 실행에서 `READY`가 된 재고는 다음 실행의 backfill이 본다(3.5절).
  - `PENDING` 재고 행 넣기: 넣는 수는 min(목표 수 − `READY` 재고 수, 라운드 최대 수)다. 진행 중 라운드는 지금처럼 하나라, 목표까지 남은 수는 다음 라운드들이 채운다(위 이어 채우기).
    - 라운드 행을 먼저 넣어 새 라운드 번호 `rnd_no`를 받는다(`RETURNING rnd_no`). 라운드 안 순번 `rnd_seq`는 0부터.
    - 넣는 때의 설정 composition의 (네트워크, 자산)을 재고마다 적어 둔다(`bcm_stck_cmps_l`).
    - 같은 `rnd_no`로 벤더 bulk job 행(`bcm_stck_bat_m`)을 함께 넣어 커밋한다. 넣는 순서는 라운드 행 → 재고 행·stock composition → bulk job 행(한 트랜잭션).
  - 1단계 bulk: 재고 행을 먼저 커밋하고, bulk 요청(call 기록)은 보내기 직전에 따로 커밋한다.
    - call 기록: 요청 바이트·멱등 키·이름 접두어 = 호출 키·첫 전송 시각.
    - call 기록이 있으면 보냈을 수 있다고 본다. 다시 보낼 때는 저장한 요청만 쓴다.
    - 같은 실행 안에서 '보내지 않음'은 보냈다고 보지 않는다(이 절 예외의 '보내지 않음' 규칙).
    - job 상태는 job id가 있으면 다음 주기마다 조회한다.
  - 2단계 하나씩(3.2·3.3절): 1단계 자원이 다 있는 재고마다, stock composition 가운데 1단계가 만들지 않은 빠진 자원마다 호출을 적어 커밋한 뒤 만들고, 자원을 저장한다(내 토큰일 때만, 빠진 자원은 벤더별 차이 2.1절).
  - `READY` 재고: stock composition을 다 만든 재고만 `READY` 재고로 바꾼다(내 토큰·`PENDING` 재고일 때만).
  - backfill(3.5절)은 `READY` 재고 수와 상관없이 같은 실행에서 한다. public asset으로 올리기는 5.8절.
  - lease 놓기는 5.10절 해제(위 내 토큰 규칙, 끊긴 실행은 아래 예외).
- 설정·한도:
  - 확인 간격은 0보다 커야 한다. 아니면 기동을 거절한다.
  - 목표 수는 1 이상이어야 한다. 아니면 기동을 거절한다.
  - 채우기 시작 비율은 10~30%다. 벗어나면 기동을 거절한다.
  - 라운드 최대 수는 1 이상, 벤더 bulk 한 번의 상한 이하여야 한다. 벗어나면 기동을 거절한다(`PENDING` 재고 행을 만들기 전, 상한은 벤더별 차이 2.2절).
  - 설정 stock composition이 0개면 벤더 종류와 상관없이(`local` 포함) 기동을 거절한다(common.md 1절).
  - 설정 composition의 네트워크는 모두 주소 형식(5.5절)을 아는 네트워크여야 한다. 아니면 기동을 거절한다.
  - 설정 composition의 네트워크는 모두 벤더 어댑터가 아는 네트워크여야 한다. 아니면 기동을 거절한다.
  - 설정: 확인 간격, 목표 수(바꿀 수 있음), 라운드 최대 수(바꿀 수 있음, 예 500 — 첫 값은 속도 측정 뒤), 채우기 시작 비율(10~30%), 설정 composition, 발급 503의 `Retry-After`(초), 벤더 호출 timeout.
    - 벤더 호출 timeout: 0보다 크고 1분 미만 — lease 만료 1분 전 규칙, 벗어나면 기동 거절.

#### 1단계 결과 맞추기

- 1단계 bulk 요청(job 수·이름·멱등 키), job 상태, 결과를 받는 방법, 상한은 벤더마다 다르다 — 벤더별 차이: [vendor-differences.md](../../carry/vendor-differences.md) 2.2절(벤더별 1단계 그림도 그곳).
- 결과는 그 job의 예상 이름 전체와 대조해 재고 행에 맞춘다(이름 꼴은 벤더별 차이 2.2절).
- 재고 하나의 1단계 자원이 여러 job에서 오면(벤더별 차이 2.2절) 그 자원이 다 있는 재고만 2단계로 간다. job은 각각 시작·추적한다.
- job 결과가 목록 조회이면 5.7절 목록 조회 규칙대로 한 lease 동안에 첫 페이지부터 끝까지 읽고, 끝까지 읽은 뒤에만 전체 결과로 이름 중복(같은 이름의 서로 다른 자원 id)·누락을 판단하고 반영한다(중간에 429면 읽은 것을 버리고 대기 뒤 첫 페이지부터).

#### 예외

| 경우 | 하는 일 |
|---|---|
| lease를 잡지 못함 | 이번 주기는 끝 |
| 아직 `PENDING` 재고가 있음 | 새로 넣지 않고 그 재고를 resume한다(1·2단계 — 벤더 job이 아직 도는 중이면 다음 주기에 다시 조회) |
| `PENDING` 재고가 없고 `READY` 재고 수가 기준보다 많고 이어 채우기도 아님 | 새로 만들지 않음 — backfill만(3.5절) |
| job id가 없음 — `BULK_START` call 기록도 없음 | 아직 보내지 않은 것 — 정상 흐름대로 처음 보낸다 |
| job 행에 job id가 없고, 같은 호출의 `BULK_START` 응답 기록에 job id가 있음(lease를 잃은 실행자가 받은 응답 등) | 새 토큰 소유자가 그 값으로 저장하고 조회를 이어 간다 |
| call 기록은 있는데 job 행과 그 `BULK_START` 응답 기록 모두에 job id가 없음 | 같은 요청 재전송이 되는 벤더는 그 기한 안에 저장한 요청을 다시 보내고 받은 job id를 저장. 안 되거나 기한이 지나면 다시 보내지 않음 — `PENDING` 재고 그대로, 경보(운영자 처리, 5.11절). 벤더별 차이 2.3절 |
| 벤더 job이 실패·부분 완료·승인 대기 등으로 끝나거나 멈춤 | 실패로 닫지 않음 — 맞추지 못한 재고는 `PENDING` 재고 그대로, 경보(운영자 처리). 정상 완료가 아닌 job의 만들어진 것을 맞추는지는 벤더마다 다름 — 벤더 상태값과 처리는 벤더별 차이 2.3절 |
| '보내지 않음'(provider가 보내지 않은 것이 확실하다고 돌려줌 — 벤더 인증 단계에서 멈춤·보내기 전 시간 초과, 벤더별 차이 2.3절) | 같은 실행에서 같은 call 기록으로 한 번 더 보낸다 — 아래 '보내지 않음' 규칙(사용자 2026-12-11) |
| 한도 초과(429) — 원래 요청의 429(인증 단계 429는 위 '보내지 않음' 줄) | 재고를 버리지 않음 — 이번 lease 동안의 남은 벤더 호출을 멈추고, ③ 마무리의 `READY`로 바꾸기·public asset으로 올리기만 한 뒤 lease를 비우지 않고 대기(3.2절) |
| lease 만료 1분 전 | 새 벤더 호출을 시작하지 않음 — 진행 중 호출을 반영하고 ③ 마무리의 `READY`로 바꾸기·public asset으로 올리기를 한 뒤 일반 해제한다(429면 위 대기 규칙) |
| lease 만료(takeover함) | 다른 scheduler가 새 토큰으로 같은 라운드를 takeover한다 |
| 2단계 `FAILED`(429 제외) | `PENDING`·`READY` 재고는 버림(`DISCARDED` 재고). `ASSIGNED` 재고(backfill)는 '이미 있음'이면 이번 lease 동안 한 번 조회(3.3절), 그 밖에 성공을 확인하지 못하면 다음 lease 때 새 요청(3.2·3.3절) |
| 맞추지 못한 `PENDING` 재고(종결된 job의 미생성분, job 행·`BULK_START` 응답 모두에 id가 없어 자동으로 이어 갈 수 없는 시작 — 벤더별 차이 2.3절) | 운영자 처리(5.11절) |

- 만료 뒤에는 다른 scheduler가 새 토큰으로 같은 라운드를 takeover할 수 있다. takeover한 뒤에는 이전 토큰으로는 라운드·호출 기록 만들기, 결과 반영, lease 놓기를 하지 못한다. 2단계를 도는 중 토큰이 바뀌었으면 다음 호출을 하지 않는다.
- 토큰 확인·해제·429 대기의 만료 시각 쓰기는 토큰만 보고 만료 시각은 보지 않는다(5.10절). 그래서 만료 뒤라도 takeover 전이면 내 토큰으로 하던 저장을 마칠 수 있다(사용자 2026-12-09). 새 벤더 호출은 시작하지 않는다(만료 1분 전 규칙 그대로 — 아래 줄). takeover하면 토큰 확인이 0행 → 롤백.
- 만료 1분 전부터는 새 벤더 호출을 시작하지 않는다(사용자 2026-12-03):
  - 적어 두는 호출(bulk 시작·`CREATE`)은 그 기록을 커밋하기 전에 본다. 커밋했으면 다시 보지 않고 보낸다.
  - 적어 두지 않는 호출(같은 요청 bulk 재전송·'보내지 않음' 뒤 같은 call 기록 다시 보내기·job 조회·목록 조회의 각 페이지)은 보내기 직전에 본다.
  - 진행 중 호출의 결과 반영과 ③ 마무리의 `READY`로 바꾸기·public asset으로 올리기(아래)까지만 하고 일반 해제한 뒤 끝낸다. 남은 일은 다음 주기 실행이 위 takeover 규칙대로 한다. 읽던 목록 조회는 버리고 경보한다(5.7절, 반복되면 5.11절).
  - 429 대기(5.10절)는 따로다 — 429면 5.10절대로 해제하지 않는다. lease 연장은 없다.
- 실행이 중간에 끊겨도(만료 1분 전 경계·429) 벤더 호출이 없는 ③ 마무리의 `READY`로 바꾸기(`PENDING→READY`)와 public asset으로 올리기는 하고 끝낸다(사용자 2026-12-08). backfill은 하지 않는다 — 벤더 호출 없이 자산 행만 넣는 경로(3.5절)까지 backfill 전체를 건너뛴다. public asset으로 올리기는 이미 커밋된 자원으로 5.8절의 두 조건을 조합마다 검사한다. 둘 다 다른 단계처럼 내 토큰일 때만 한다. 만료 1분 전이면 그 뒤 일반 해제, 429면 해제하지 않는다(5.10절 규칙).
  - 1분은 진행 중 호출을 끝낼 여유다. 이것으로 줄이는 것은 정상 진행이 5분을 넘겨 takeover할 때의 겹침이고, 커밋·응답 기록이 늦거나 실행자가 멈추면 그보다 먼저 takeover할 수 있다. 그때 2단계 `CREATE`는 결과 없는 call 기록 규칙(3.2절)으로 간다(`PENDING`·`READY` 재고는 버려질 수 있음, `ASSIGNED` 재고는 다음 lease 때 새 요청 — 지갑이 둘이면 3.3절). bulk 시작은 위 예외 표의 job id 없음 줄대로다(벤더별 차이 2.3절).
- '보내지 않음' — 적어 둔 호출(bulk 시작·`CREATE`)을 보내려 했는데 provider가 보내지 않은 것이 확실하다고 돌려준 경우(벤더 인증 단계에서 멈춤·보내기 전 시간 초과 — 벤더별 차이 2.3절, 사용자 2026-12-11):
  - 응답 기록을 쓰지 않고 재고도 버리지 않는다.
  - 같은 실행에서 같은 call 기록의 저장한 요청을 한 번 더 보낸다(새 call 기록 없음). 인증 단계는 보낼 때마다 새로 하고, 인증 단계와 전송을 합쳐 벤더 호출 timeout 안이다.
  - 인증 단계의 한도 초과(429)였으면 `Retry-After`(모르면 60초)만큼 기다린 뒤 보낸다. 기다린 뒤가 만료 1분 전 경계를 넘으면 기다리지 않고 다시 보내지 못한 것으로 본다.
  - 다시 보내기 직전에 만료 1분 전 경계를 본다 — 넘었으면 보내지 않는다.
  - 다시 보낸 응답은 그 호출의 다른 응답과 같이 다룬다(완료·이미 있음·한도 초과·그 밖 `FAILED` — 3.2절, bulk 시작은 위 예외 표).
  - 다시 보내지 못했거나 다시 보낸 것도 '보내지 않음'이면 경보(`alert=VENDOR_NOT_SENT`, 그 `call_id`를 실음), 이번 lease 동안의 남은 벤더 호출을 멈추고:
    - `CREATE`는 내 토큰으로 잠근 트랜잭션에서 결과 `FAILED`로 닫는다(응답 기록 없음, 재고 상태 그대로). 다음 lease 때 3.2절 429 줄과 같이 재고가 PENDING·READY·ASSIGNED이고 대상 자원이 없으면 새 `CREATE` 하나.
    - bulk 시작은 결과 칸이 없어 결과 없는 call 기록으로 남는다 — 다음 실행은 보냈을 수 있다고 보고 위 예외 표의 job id 없음 줄대로 간다(재전송이 안 되는 벤더는 운영자 처리 — 5.11절, 사용자 2026-12-11).
    - ③ 마무리의 `READY`로 바꾸기·public asset으로 올리기를 한 뒤 일반 해제한다. 마지막으로 받은 '보내지 않음'이 인증 단계 429이고 그만큼 기다리지 않았으면 해제하지 않고 429 대기(lease 만료 = now() + `Retry-After`, 모르면 60초 — `CREATE`의 `FAILED`와 한 트랜잭션, 5.10절).
- 1단계의 한도 초과(429)도 3.2절과 같이 재고를 버리지 않고, 이번 lease 동안의 남은 벤더 호출을 멈춘 뒤 `Retry-After`가 지난 다음 주기에 이어 간다(사용자 2026-12-02). job 상태 조회·지갑 목록 조회(읽기)는 다음 주기에 다시 읽는다. bulk 시작은 새 요청을 만들지 않는다 — bulk는 같은 대상에 둘이 생기는 것을 막는 장치가 없다. bulk 시작의 429(원래 요청의 429 — 인증 단계 429는 '보내지 않음' 규칙)도 보내지 않은 것으로 보지 않고 위 job id 없음 줄대로 간다(같은 요청 재전송이 되는 벤더만 그 기한 안에 다시 보냄 — 벤더별 차이 2.3절).
- 2단계에서 성공을 확인하지 못하면(3.2절) `PENDING`·`READY` 재고는 같은 트랜잭션에서 버리고(`DISCARDED` 재고), `ASSIGNED` 재고(backfill)는 '이미 있음'이면 이번 lease 동안 한 번 조회하고, 그 밖에 성공을 확인하지 못하면 다음 lease 때 새 요청으로 다시 만든다(3.3절). 한도 초과(429)는 버리지 않는다(3.2절).
- 맞추지 못한 `PENDING` 재고(종결된 job의 미생성분, job 행·`BULK_START` 응답 모두에 id가 없어 자동으로 이어 갈 수 없는 시작 — 벤더별 차이 2.3절)는 운영자가 처리한다(2단계 처리는 3.2절): 확인한 job id를 벤더 bulk job 행에 넣어 이어받게 하거나, 그 재고를 `DISCARDED` 재고로 닫는다. 그때까지는 새 라운드(이어 채우기 포함)를 넣지 않는다. `PENDING` 재고가 없어지면 다음 주기에 기준 이하이거나 이어 채우기면 새 라운드를 시작한다. 확인할 것과 푸는 방법은 5.11절.

### 3.2 2단계 벤더 호출 하나 (복구 조회 없음 — 사용자 2026-11-30)

그림은 정상 흐름 하나, 갈래는 아래 표.

#### 정상 흐름

```mermaid
sequenceDiagram
  autonumber
  participant X as BCM(bcm-scheduler)
  participant D as DB
  participant V as 벤더

  X->>D: 호출 적어 두기 — 커밋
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
| 한도 초과(429) | 한 트랜잭션: 응답 기록 + 결과 `FAILED`(재고 상태 그대로) + lease 만료 = now() + `Retry-After`(모르면 60초), 해제 안 함. 이번 lease 동안의 남은 벤더 호출 없이(③ 마무리의 `READY`로 바꾸기·public asset으로 올리기는 함 — 3.1절) 끝 — 대기 뒤 다음 lease 때 재고가 PENDING·READY·ASSIGNED이고 대상 자원이 여전히 없으면 새 요청 |
| 이미 있음(벤더별 차이 2.5절) | `CREATE` 결과는 `FAILED` — `PENDING`·`READY` 재고는 조회 없이 버리고, `ASSIGNED` 재고만 3.3절대로 한 번 조회 |
| 그 밖 `FAILED`(거절·결과 모름·응답 없음·주소 이상) | 결과 `FAILED` — `PENDING`·`READY` 재고면 버림, `ASSIGNED` 재고면 그대로(다음 lease 때 새 요청, 3.3절) |
| '보내지 않음'(벤더 인증 단계에서 멈춤·보내기 전 시간 초과) | 같은 실행에서 같은 call 기록으로 한 번 더. 끝내 못 보내면 결과 `FAILED`(응답 기록 없음, 재고 상태 그대로) — 다음 lease 때 재고가 PENDING·READY·ASSIGNED이고 대상 자원이 없으면 새 요청(3.1절 '보내지 않음' 규칙) |
| 결과 없는 call 기록(호출을 적어 커밋한 뒤 반영 전에 실행자가 죽음) | 다음에 맡은 실행이 저장된 응답 기록으로 판단(아래) |

- call 기록은 요청 바이트·멱등 키다. 생성 호출은 `provider-account`가 저장한 요청으로 트랜잭션 밖에서, 벤더 호출 timeout 안에서 보낸다.
- '보내지 않음'(벤더 인증 단계에서 멈춤·보내기 전 시간 초과)은 3.1절 '보내지 않음' 규칙대로다 — 응답 기록을 쓰지 않고 재고도 버리지 않으며, 같은 실행에서 같은 call 기록으로 한 번 더 보낸다. 끝내 보내지 못하면 그 `CREATE`를 결과 `FAILED`로 닫고(재고 상태 그대로) 다음 lease 때 아래 429 대기 뒤 줄과 같이 새 요청을 보낸다(사용자 2026-12-11).
- 받은 응답이 있으면 응답 기록을 남긴다 — 429는 위 한도 초과 줄처럼 토큰 잠금 뒤 결과·만료와 한 번에 남기고, 토큰을 잃었으면 응답만 남긴다.
- 반영(자원 저장·결과)은 lease 토큰이 내 것일 때만 한다(그 행을 `FOR UPDATE`로 잠가 확인, 5.10절). 자원은 늘 재고에 딸린다(backfill 반영은 3.5절).
- 응답 기록은 lease와 상관없이 남긴다(목록 조회는 예외 — 5.7절).
- 완료는 벤더가 자원과 주소를 돌려주고 주소 검사(5.5절)를 통과한 것만이다. 네트워크 지갑은 형식과 다른 재고 주소와 안 겹침을 본다. 벤더마다 더 보는 것은 벤더별 차이 2.4절. 그 밖은 모두 `FAILED`다. 복구 조회는 하지 않는다.
- provider는 `FAILED` 가운데 '이미 있음'(3.3절 조회 대상)과 한도 초과(HTTP 429, `Retry-After`)를 따로 돌려준다. DB의 `CREATE` 결과는 `DONE`·`FAILED` 둘 그대로다(한도 초과도 `FAILED` — 응답 기록의 `http_status` 429로 가른다). 끝내 보내지 못한 '보내지 않음'의 `FAILED`는 응답 기록이 없고 재고가 그대로인 것이다 — 따로 표시하지 않는다(다음 lease 규칙은 재고 상태와 대상 자원 유무만 본다).
- 한도 초과(429)는 재고를 버리지 않는다(사용자 2026-12-02):
  - 그때의 lease 소유자가 받으면 한 트랜잭션(lease 행을 내 토큰으로 잠근 뒤)에서 `lease_expr_dttm` = now() + `Retry-After`(초, 없으면 60초)를 쓰고 일반 해제를 건너뛴다(5.10절). 같은 트랜잭션에서 그 호출 행이 있으면 응답을 그 행에 남기고, `CREATE`일 때만 결과를 `FAILED`로 닫는다(재고 상태 그대로). 기록하지 않는 bulk job 상태 조회와 목록 조회(끝까지 읽기 전에는 호출 행이 없음, 5.7절)의 429는 lease만 바꾼다. 이번 lease 동안의 남은 벤더 호출(1·2단계·backfill·조회 모두)은 하지 않는다. 그 시각 전에는 어느 scheduler도 lease를 잡지 않는다.
  - 60초는 벤더 문서의 한도 창이다(벤더별 차이 2.8절). `Retry-After` 값은 DB에 두지 않는다.
  - `Retry-After`가 1시간을 넘으면 1시간으로 본다('보내지 않음'의 인증 단계 429 대기도 같다).
  - 토큰을 잃은 실행자가 받은 429는 이미 커밋한 호출 행이 있을 때만 응답 기록으로 남는다(5.10절). 새 소유자가 결과 없는 call 기록을 저장된 429로 닫을 때(아래)는 `Retry-After`를 알 수 없어 now() + 60초로 둔다. 응답이 남기 전·남은 뒤 새 소유자가 먼저 보낸 호출은 이 대기를 지키지 못할 수 있다(지킬 수 있는 범위는 저장된 429를 본 뒤부터).
  - 대기가 끝난 뒤 다음 lease 때, 429로 `FAILED`가 된 대상(끝내 보내지 못한 '보내지 않음'으로 `FAILED`가 된 대상도 — 대기 없이)은 새 호출을 적을 때 그 재고의 그때 상태가 PENDING·READY·ASSIGNED이고(대기 중 DISCARDED가 됐으면 보내지 않음) 그 대상 자원이 여전히 없으면 새 `CREATE` 하나를 보낸다(새 호출 행 — 멱등 키가 있는 벤더는 새 키, 벤더별 차이 2.4절). 한 lease 동안 대상 하나 규칙(5.7절) 안이고, 앞서 lease를 잡았을 때의 호출을 닫는 일은 이 한 번에 세지 않는다.
  - 다시 보낸 응답에도 3.2절 분기를 모두 적용한다(완료·이미 있음·한도 초과·그 밖 `FAILED`). '이미 있음'이면 이 절의 규칙대로 `PENDING`·`READY` 재고는 버리고, `ASSIGNED` 재고는 3.3절 조건으로 한 번 조회한다.
- 429를 버리지 않는 근거는 '429면 처리 안 함'이 아니라 같은 대상에 자원이 둘 생기지 않는 장치다 — 벤더는 같은 대상의 자원을 하나만 두고, 이미 있으면 '이미 있음'으로 거절한다(벤더별 차이 2.5절). 이 장치가 막는 것은 같은 대상의 자원 수이고, 다시 보낸 응답이 또 429·5xx·응답 없음일 수 있다. '이미 있음'이면 이 절의 규칙대로 `PENDING`·`READY` 재고는 버리고 `ASSIGNED` 재고는 3.3절대로 한 번 조회한다. 429 뒤 재전송이 200이었던 직접 시험(벤더별 차이 2.5절)은 참고일 뿐 판단 근거로 쓰지 않는다.
- 이미 있는 자원을 다시 만들 때의 거절('이미 있음', 벤더별 차이 2.5절)도 `FAILED`다. `PENDING`·`READY` 재고는 조회 없이 버리고, `ASSIGNED` 재고만 3.3절대로 한 번 조회한다.
- `PENDING`·`READY` 재고의 `FAILED`(한도 초과 429 제외): 같은 트랜잭션에서 그 재고 행을 `FOR UPDATE`로 잠그고 `PENDING·READY → DISCARDED`(조건부). 발급(3.4절, `READY` 재고일 때만 연결)과 순서가 정해져, 버리기가 먼저면 그 재고는 연결되지 않는다. 연결이 먼저면 `ASSIGNED` 재고 규칙(3.3절)으로 간다. 모자란 재고는 다음 채우기가 새로 만든다.
- 결과 없는 call 기록(호출을 적어 커밋한 뒤 반영 전에 실행자가 죽음)은 다음에 맡은 실행이 저장된 응답 기록으로 판단한다. 저장된 응답에 위 완료 검사(벤더마다 더 보는 것 포함 — 벤더별 차이 2.4절)를 먼저 적용한다. 통과하면 자원과 `DONE`을 함께 저장하고 그 대상은 끝난다. 저장된 응답이 429면 한도 초과로 닫는다(`FAILED`, 재고 그대로) — 그 실행은 남은 벤더 호출 없이(③ 마무리의 `READY`로 바꾸기·public asset으로 올리기는 함 — 3.1절) lease 만료를 now() + 60초로 두고 끝나며, 그 대상은 대기 뒤 다음 lease 때 새 요청. 응답이 없거나 통과하지 못하면 `FAILED`로 닫는다 — `PENDING`·`READY` 재고는 버리고, `ASSIGNED` 재고는 이번 lease 동안 새 요청을 보낸다(3.3절).
- 벤더 지갑 상태 칸은 관찰로만 남기고 판단에 쓰지 않는다.

### 3.3 연결된 재고 backfill의 다시 만들기·'이미 있음' 뒤 조회 (사용자 2026-11-30)

대상: `ASSIGNED` 재고 backfill의 벤더 `CREATE`(무엇이 대상인지는 벤더별 차이 2.6절).

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  note over U,D: lease를 잡을 때마다, 그 재고에 그 조합 자원이 아직 없으면
  U->>V: 새 CREATE(3.2절 — 호출을 적어 커밋한 뒤)
  alt 완료
    U->>D: 자원 저장 — 끝
  else '이미 있음' 거절(벤더별 차이 2.5절)
    U->>P: 그 재고 자원의 그 대상 지갑 조회 — 첫 페이지부터 마지막 페이지까지 한 번에(5.7절 목록 조회 규칙)
    P->>V: 그 대상 지갑 조회 — 지갑 하나 또는 목록(벤더별 차이 2.6절)
    alt 중간에 한도 초과(429)
      U-->>U: 읽은 것을 버림, '이미 있음'을 받은 CREATE는 FAILED 그대로 — 3.2절 대기 시각 기록 → 내 토큰이면 ③ `READY`로 바꾸기·public asset으로 올리기(3.1절) → 해제 없이 끝, 대기 뒤 만들기부터
    else 중간에 그 밖 실패(오류·응답 없음·같은 커서 다시)
      U-->>U: 읽은 것을 버림, 경보 — 다음 lease 때 만들기부터
    else 끝까지 읽음
      U->>D: 한 트랜잭션(내 토큰일 때만): 조회 호출 행(EXIST_FIND) + 페이지마다 응답 행 + 저장하는 조건을 통과하면 자원 저장(끝), 없음·여럿·주소 다름이면 경보만 — 다음 lease 때 만들기부터
    end
  else 한도 초과(429)
    U-->>U: 3.2절 대기 시각 기록 → 내 토큰이면 ③ `READY`로 바꾸기·public asset으로 올리기(3.1절) → 해제 없이 끝 — 대기 뒤 만들기부터
  else 그 밖의 `FAILED`(거절·결과 모름·응답 없음·주소 이상)
    U-->>U: 다음 lease 때 다시
  end
```

- 만들기: 그 재고에 그 조합 자원이 없으면 lease를 잡을 때마다 대상 하나에 새 `CREATE` 하나(멱등 키는 벤더별 차이 2.4절)를 보낸다. 완료면 끝이다.
- '이미 있음' 거절일 때만 이번 lease 동안 조회를 한 번 한다. 조회는 5.7절 목록 조회 규칙대로 첫 페이지부터 끝까지 한 번에 읽고(지갑 하나 조회는 한 쪽), 중간에 실패하면 읽은 것을 버린다. 어떤 거절을 '이미 있음'으로 보는지는 벤더별 차이 2.5절이다(사용자 2026-11-30 규칙). 위험 수용은 5.12절 50번.
- 조회 대상: 그 재고 자원의 그 대상 지갑 — 지갑 하나 조회('이미 있음' 본문의 지갑 id)인지 목록(재고 하나보다 클 수 있음)인지는 벤더별 차이 2.6절.
- 저장하는 조건: 후보가 딱 하나이고, 주소(정규형)가 그 재고의 기존 주소와 같다 — 새 네트워크 지갑이면 같은 형식의 다른 네트워크 자원 주소. 5.5절 주소 검사도 통과해야 한다. 벤더마다 더 보는 것은 벤더별 차이 2.6절.
- 끝까지 읽은 조회는 호출 행·응답 행과 자원 저장(5.5·5.6절 — 새 네트워크 지갑이면 확인한 정규형 주소를 네트워크 자원(`ASSIGNED` 재고면 계정 주소도)에 저장)을 한 트랜잭션으로 커밋한다(채우기 lease가 내 토큰일 때만). '이미 있음'을 받은 `CREATE`의 결과는 `FAILED` 그대로다.
- 없음·여럿·주소 다름(비교할 같은 형식 주소가 없을 때 포함)·조회 실패(429 아닌 오류·응답 없음·같은 커서 다시·만료 1분 전 경계에 이름 — 한 페이지 이상 읽은 뒤면 경보, 5.11절)는 경보만 하고, 다음 lease 때 만들기부터 다시 한다. 조회 중 429면 3.2절 대기 뒤 만들기부터(경보는 5.11절 429 줄). 기다렸다 다시 묻기·만료 판단은 없고, 사람 처리도 없다.
- 지갑이 둘 생기면(앞 요청이 늦게 성공 등) 먼저 완료로 확인된 하나만 재고에 저장한다. 나머지는 응답 기록만 남고 자원으로 저장하지 않는다(그 주소는 누구에게도 주지 않음). 관찰 대상인지는 입금 설계 요구 목록(3.6절).
- `DISCARDED` 재고 자원과 남는 지갑은 지우지 않는다.

### 3.4 재고 연결 — bcm-api(1.2·2.2절 트랜잭션 안)

```mermaid
sequenceDiagram
  autonumber
  participant U as account.usecase
  participant D as DB

  note over U,D: 1.2·2.2절 트랜잭션 — 계정 행은 이미 잠금
  U->>D: 이 벤더의 `READY` 재고 가운데 public asset이 그 재고에 다 있는 것 하나 고르기(재고 번호 `stck_no` 작은 것부터 — ORDER BY stck_no … FOR UPDATE SKIP LOCKED LIMIT 1)
  alt 있음
    rect rgba(46, 160, 67, 0.18)
    U->>D: 재고를 `ASSIGNED` 재고로 — 조건부 UPDATE, `READY` 재고일 때만
    U->>D: 그 재고의 네트워크 주소(5.5절)를 모두 계정 주소로 INSERT(UPDATE 뒤 따로 낸 SQL로 읽음)
    end
  else 없음
    rect rgba(210, 153, 34, 0.20)
    U-->>U: 503(1.2절) — 되돌림, 경보(재고 없음)
    end
  end
```

- 재고가 없으면 503이다. 벤더를 불러 바로 만들지 않는다.
- public asset 목록이 비어 있으면(첫 배포 뒤 처음 public asset으로 올리기 전 — 첫 `READY` 재고가 생기기 전 포함) 요청 조합이 모두 목록 밖이라 1.2절 조합 확인에서 400 `ASSET_NOT_SUPPORTED`다. 전에는 503이었다 — DAW-CORE 약속이 바뀐다(daw-core-agreements.md '주소 발급 동기' 행). 503은 목록에 있는 조합을 요청했는데 계정 주소가 없고 연결할 `READY` 재고가 없을 때만이다.
- 고르는 순서: 재고 번호(`stck_no`) 작은 것부터 — `ORDER BY stck_no … FOR UPDATE SKIP LOCKED LIMIT 1`(사용자 2026-12-02). 다른 발급이 잠근 재고는 건너뛴다.
- 계정 행 잠금, 재고 연결, 계정 주소 INSERT는 한 트랜잭션이다. 잠금 순서는 계정 행 → 재고 행이다. 연결 UPDATE가 0행이면 전체를 되돌린다.
- 계정 주소는 재고 행을 잠근(UPDATE) 뒤 따로 낸 SQL로 그 재고의 네트워크 자원에서 읽는다. 발급·backfill·입금 재판정 트랜잭션은 `READ COMMITTED`다(잠근 뒤 문장이 직전 커밋을 봄). backfill(3.5절)도 재고 행을 잠그고 네트워크 자원을 넣으므로, 연결 전에 커밋된 네트워크는 여기서, 연결 뒤에 더한 네트워크는 backfill이 계정 주소로 넣는다. 연결·backfill 경합 시험에서 backfill이 먼저 커밋한 경우와 연결이 먼저 커밋한 경우를 모두 확인한다.
- 재고 하나는 계정 하나에만 간다 — `READY → ASSIGNED` 조건부 UPDATE는 재고마다 한 번만 성공하고, 연결한 재고는 다른 계정에 다시 연결하지 않는다. 계정 주소 UNIQUE `(ntwk_cd, wllt_addr)`(5.9절)가 한 주소가 두 계정에 붙는 것을 막는다.
- 고르는 재고는 요청 조합과 상관없다 — public asset이 다 있는 `READY` 재고다(재고는 설정 composition 전부를 갖춘 한 가지 모양, 5.12절 38번). 매핑은 1.2절이 연결 뒤에 넣는다.
- 계정 하나에 재고 하나다. 계정 주소가 있는 계정은 재고를 고르지 않는다(계정 행 잠금 아래에서 확인 — 따로 제약을 두지 않는다). backfill이 계정을 찾을 때 계정 주소의 `stck_no`를 쓴다.

### 3.5 설정 composition에 조합을 더할 때

backfill = 설정 composition에 더한 (네트워크, 자산)을 이미 있는 `READY`·`ASSIGNED` 재고에 만들어 채우는 일.

- 설정 composition과 public asset 목록(`GET /assets`)은 따로 둔다. public asset 목록은 설정 composition 안에 있다.
- 조합을 더하는 순서: 설정 composition에 더함 → `bcm-scheduler`가 `READY`·`ASSIGNED` 재고 모두에 빠진 자원을 2단계로 만듦(backfill) → backfill이 다 끝나면 public asset으로 올림. 올리는 방법은 5.8절. 만드는 것은 `bcm-scheduler`뿐이다.
- backfill은 lease를 잡을 때마다 `READY` 재고 수와 상관없이 한다(3.1절 — 끊긴 실행(만료 1분 전 경계·429)에서는 벤더 호출 없는 자산 행 넣기까지 하지 않음). 실행할 때의 설정 composition에 있는데 `READY`·`ASSIGNED` 재고에 없는 조합을 찾아 lease 아래에서 3.2·3.3절로 만든다. 벤더 호출 없이 자산 행만 넣을 수 있는 경우(벤더별 차이 2.7절)는 backfill 반영(재고 상태 확인, 아래)으로 자산 행만 넣는다(5.6절). 넣기 전에 lease 만료 1분 전 경계를 확인하고, 이르렀으면 남은 backfill을 건너뛰고 public asset으로 올리기로 간다(3.1절). 무엇을 어떤 순서로 만드는지는 벤더별 차이 2.7절.
- backfill 순서: `READY` 재고에 빠진 public asset을 먼저 채운다(발급을 막는 재고부터 — 재고 번호 작은 것부터, 재고 하나의 빠진 public asset을 다 채운 뒤 다음 재고). 그다음 나머지(`ASSIGNED` 재고, 아직 public이 아닌 자산).
- 자산 행(5.6절)을 넣는 조건은 벤더별 차이 2.2·2.4·2.7·2.10절.
- 새 네트워크 지갑은 그 재고에 이미 있는 키·vault로만 만든다. 그 네트워크를 만들 키가 재고에 없으면(벤더별 차이 2.7절) 만들지 않고 경보한다(실행 한 번에 네트워크마다 한 줄, 재고 수 실음) — 그 조합은 public asset으로 오르지 않는다(5.8절 ①, 새 키 만들기는 5.14절).
- 환경별 자산을 바꿔 배포할 때는 이전 설정의 `bcm-scheduler`를 모두 멈춘 뒤 새 설정 인스턴스를 띄운다(두 설정을 함께 돌리지 않음, 자산 id 기동 검사는 벤더별 차이 2.9절). 설정 composition을 바꿀 때 `PENDING` 재고는 `READY` 재고가 된 뒤 같은 규칙으로 backfill된다.
- backfill 반영: 그 재고 행을 `FOR UPDATE`로 잠그고 `READY`·`ASSIGNED` 재고일 때만 자원을 더한다(재고에 딸림). 기존 자원은 덮어쓰지 않는다. `DISCARDED` 재고면 응답 기록만 남기고 자원으로 저장하지 않으며 경보한다.
- `ASSIGNED` 재고에 새 네트워크 자원(5.5절)을 넣을 때는 같은 트랜잭션에서 그 재고를 출처로 가진 계정(계정 주소의 `stck_no`로 찾음)에 그 네트워크의 계정 주소 행을 넣는다(그냥 INSERT — 충돌하면 그 트랜잭션을 모두 되돌리고 경보·그 실행은 끝남(5.11절), `CREATE` 응답 원문은 기존 호출 id로 따로 낸 트랜잭션에 남긴다. `EXIST_FIND`면 조회 호출 행·응답 행도 함께 되돌려 남지 않는다. 정상 경로에서는 재고 행 잠금 아래라 생기지 않음). 기존 네트워크에 자산만 더할 때는 계정 주소가 바뀌지 않는다.
- backfill과 public asset으로 올리기는 재고 자원만 다룬다. 계정 매핑(5.9절)은 바꾸지 않는다 — public asset으로 올라온 조합은 DAW-CORE가 계정마다 발급 API로 매핑을 더해야 그 계정에 열린다(사용자 2026-12-08).
- public asset으로 올리기 전에 처음 관찰한 그 조합의 입금은 연결된 계정 주소면 관리 밖 자산(deposit.md 3.2절 1번), 연결 전 재고 주소면 3.6절이다. 올린 뒤에도 그 계정에 매핑되지 않은 조합이면 매핑 밖 입금(관찰 기록·경보, CORE 이벤트 없음 — deposit.md 3.2절 6번)이다.
- 설정 composition에서 조합을 빼는 것은 나중에 정한다. 빼도 BCM은 계정 매핑을 바꾸지 않는다.

### 3.6 연결 전 재고 주소로 들어온 입금 (사용자 2026-11-30)

- 연결 전 재고(`PENDING`·`READY`) 주소로 들어온 입금을 relay가 관찰하면 그 재고를 버린다(`DISCARDED` 재고). public asset으로 오르기 전후, 자산 종류와 상관없이 같다.
- 그 입금은 이벤트 없이 관찰 기록만 남긴다. 처리 방법은 나중에 정한다(운영 설계).
- 경보: 연결 전 재고 주소 입금으로 재고를 버릴 때 운영 경보를 남긴다. 이미 `DISCARDED` 재고 주소에 또 들어온 입금도 경보한다. CORE 이벤트는 없다(사용자 2026-12-02, 5.12절 25번).
- 받는 주소가 계정 주소(5.9절)에 있으면 그 계정의 입금이다. 없을 때만 재고 주소(5.5절)인지 찾아 판단할 때의 재고 상태로 가린다. `PENDING`·`READY`·`DISCARDED` 재고면 연결 전 입금, `ASSIGNED` 재고면(그 사이 연결됨) 계정 주소를 다시 읽고 deposit.md 3.2절 표를 처음부터 적용한다(입금을 만드는 분기에서만 그 계정에 귀속, 시각을 비교하지 않음, deposit.md 3.5절).
- 폐기는 `PENDING·READY → DISCARDED` 조건부 UPDATE 하나다. 연결(`READY → ASSIGNED`, 3.4절)과 겹치면 하나만 성공한다.
  - 폐기가 먼저면 `READY` 재고 전환(`PENDING` 재고일 때만)과 연결(`READY` 재고일 때만)은 0행이라 그 재고는 `READY` 재고·연결로 가지 않는다.
  - 연결이 먼저면 폐기는 0행이고, 계정 주소를 다시 읽어 deposit.md 3.2절 표를 처음부터 적용한다.
- `DISCARDED` 재고의 주소·벤더 자원은 지우지 않는다. 그 주소의 입금 관찰·기록은 계속하고, 다른 계정에 다시 연결하지 않는다.
- 입금 설계 요구 목록으로 넘긴 것(계정·재고 쪽에서는 장치를 더하지 않는다):
  - 주소를 저장하기 전에 도착한 입력을 주소 저장 뒤 어떤 조건에서 다시 판단할지
  - backfill로 `READY` 재고에 더한 주소로 들어온 입금
  - 다른 보류(동결·자릿수·발신자 미상·모르는 벤더 상태)가 먼저 걸린 입력
  - 다른 workspace·조직의 입력
  - relay 입금 판단과 scheduler 주소 저장·`READY` 재고 전환의 순서
  - 같은 (네트워크, txHash, 받는 주소, 자산)을 연결 전 재고 주소일 때와 그 뒤에 관찰한 경우
  - 2단계 남는 지갑(3.3절 — 자원으로 저장하지 않은 지갑) 주소로 들어온 입금을 관찰할지
  - 계정에 매핑되지 않은 (네트워크, 자산)으로 들어온 입금(매핑 밖 입금)·매핑 전에 관찰한 입금 — deposit.md 3.2절 6번과 그 아래 '매핑 밖 입금'에 정함(사용자 2026-12-08). 입금 표 설계 때 '매핑 없을 때 관찰' 기록을 둘 곳을 정한다
  - 매핑 전 입금 처리 — DAW-CORE 요청으로, 설계는 나중(5.14절)
  - Solana 토큰 입금은 체인상 받는 주소가 토큰 계정(ATA 등)이라, 계정 주소·재고 주소 비교는 그 토큰 계정의 소유자(지갑 주소)로 맞춘다. 벤더 웹훅·조회가 지갑 주소와 토큰 계정 중 무엇으로 알려 주는지 확인한다(사용자 2026-12-02)

### 3.7 표

재고·자원·호출 표는 5절(표 설계)이 정본이다.

## 4. 조회 — 벤더 안 부름

자산 목록 `GET /assets`는 [common.md](common.md) 2절.

| API | 읽는 것 |
|---|---|
| `GET /accounts/{id}`<br>`GET /admin/accounts` | 계정 표(공개 경로는 고객 계정만) |
| `GET /accounts/{id}/addresses`<br>`GET /admin/accounts/{id}/addresses` | `MAPPED`인 계정 매핑 × 그 네트워크의 계정 주소(발급하지 않음 — 매핑 전이거나 모두 뺐으면 빈 목록, 공개 경로는 고객 계정만) |
| `GET /admin/account-purposes` | 은행 계정 용도 |

## 5. 표 설계 (사용자 결정 반영 2026-11-27 — 줄인 안, 확정(사용자 2026-12-03))

범위: account 모듈 + `bcm-scheduler`(계정 지갑 재고) + 은행 계정 만들기·은행 계정 주소 발급 + common의 연결 환경·public asset 목록. 코드·DDL은 확정 뒤에 쓴다.

- 이름은 전신식 약어(`bcm_<이름>_m` 지금 값, `_l` 쌓이는 기록), 감사 칼럼 없음.
- 벤더가 준 id·참조 칼럼은 `vndr_`로 시작하고 뜻은 "벤더가 준"으로 시작한다. 벤더가 준 = 값을 벤더가 정한 것(응답으로 받았든 설정으로 넣었든). BCM이 정하는 값(벤더에 보내는 `idmp_key`·`nm_prfx`, BCM 번호 `bat_id` 등)에는 붙이지 않는다(사용자 2026-12-09).
- 길이: 밖 id·코드·네트워크 `VARCHAR(64)`, 벤더 id·주소·job id `VARCHAR(128)`, 자산 기호 `VARCHAR(32)`.
- 값이 늘 수 있는 코드(계정 종류·용도·상태·자원 종류·job 종류·결과)는 CHECK에 묶지 않고 앱이 검사한다(사용자 2026-11-27) — 앱이 검사 = 값이 맞는지 DB CHECK 대신 앱이 저장 전에 확인한다. 자원 종류·job 종류는 provider 어댑터가 검사한다(기능 코드는 값 목록을 두지 않음). 늘지 않는 호출 종류 네 값만 CHECK(5.7절).
- 코드 값은 대문자·밑줄로 적는다. 설정 값을 그대로 적는 `prvd_cd`·`ntwk_mode_cd`만 소문자다.
- 함수·트리거 없음. 상태 변경은 조건부 UPDATE(바뀐 행 수로 판단). 쌓기만 하는 표·칼럼은 INSERT·SELECT 권한만, 바꾸는 칼럼만 칼럼 단위 UPDATE 권한.
- 이 절의 표는 행을 지우지 않는다. FK는 모두 `ON DELETE RESTRICT`, FK 칼럼에는 인덱스(PK·UNIQUE의 왼쪽이면 따로 두지 않음).
- 표 15개(은행 계정 주소 발급 표는 2026-11-30에 뺌, 계정 주소 표는 2026-12-01에, 계정 매핑 표와 매핑 이력 표는 2026-12-08에, 라운드 표는 2026-12-09에 더함). 줄이기 전(16개)과의 비교는 5.13절. 이 밖에 account가 가지는 출금 주소 배정 표(`bcm_addr_asgn_m`)는 transfer.md 10.7절에 있다(2026-12-12 더함).
- 표마다 칼럼 표 아래 "예" 표를 둔다. 예 값은 Dfns 테스트넷 배포, 설정 composition `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA` × `USDC`·`KRWK`와 `SOLANA_DEVNET` × `USDC` 하나로 표끼리 이어진다. 주소·벤더 id는 모양만 맞춘 가짜 값이다. 괄호 값(요청·응답 바이트)은 원문이 정본에 아직 없어 뜻만 적었다. 네트워크 코드는 openapi `NetworkId`를 따른다.
- 시각 칼럼(`…_dttm`)은 모두 `TIMESTAMPTZ`다. 아래 예 시각은 UTC로 적는다(`Z`, 한국 시각 = UTC + 9시간). API 응답 시각도 UTC다.
- DB 세션 시간대는 UTC로 둔다 — 모든 앱의 연결 설정(JVM 기본 시간대 UTC 또는 연결 때 `SET TIME ZONE 'UTC'` — 구현 때 하나로 정함)(사용자 2026-12-09, carry-decisions 1절). 앱 밖 연결(DBA·psql)은 이 규칙 밖이다. 칼럼 뜻의 "(UTC)"는 이 규칙을 가리킨다.

```mermaid
erDiagram
  bcm_acnt_m ||--o{ bcm_acnt_addr_m : "계정 주소(네트워크마다)"
  bcm_acnt_addr_m ||--o{ bcm_acnt_ast_m : "계정 매핑(네트워크의 자산)"
  bcm_acnt_m ||--o{ bcm_acnt_ast_l : "매핑 이력"
  bcm_ntwk_rsrc_m ||--o| bcm_acnt_addr_m : "출처(stck_no, ntwk_cd, wllt_addr)"
  bcm_stck_m ||--|{ bcm_stck_cmps_l : "stock composition"
  bcm_stck_rnd_m ||--|{ bcm_stck_m : "라운드의 재고"
  bcm_stck_rnd_m ||--|{ bcm_stck_bat_m : "라운드의 bulk 요청"
  bcm_stck_m ||--o{ bcm_acnt_rsrc_m : "vault·키"
  bcm_acnt_rsrc_m ||--o{ bcm_ntwk_rsrc_m : "네트워크 지갑(같은 재고)"
  bcm_ntwk_rsrc_m ||--o{ bcm_ast_rsrc_m : "자산"
  bcm_stck_m |o--o{ bcm_vndr_call_l : "2단계 호출"
  bcm_stck_bat_m |o--o{ bcm_vndr_call_l : "bulk 호출"
  bcm_vndr_call_l ||--o{ bcm_vndr_rsp_l : "응답"
  bcm_vndr_call_l |o--o{ bcm_vndr_call_l : "ref_call_id"
```

- 호출 하나의 대상은 재고(2단계)와 벤더 bulk job 중 하나다(5.7절 CHECK).
- 연결 환경(`bcm_prvd_bndg_m`)·public asset 목록(`bcm_pblc_ast_m`)은 다른 표와 FK가 없다.

시퀀스: 이름 붙은 시퀀스 없음 — identity만(`rnd_no`·`stck_no`·`bat_id`·`rsrc_id`·`call_id`·`rsp_id`·`hist_no`).

기능별 표 — 그 기능이 읽거나 쓰는 표(사용자 2026-11-30)

| 기능 | 표 |
|---|---|
| 계정 만들기 | `bcm_acnt_m` |
| 주소 발급(고객·은행) | `bcm_acnt_m`<br>`bcm_pblc_ast_m`<br>`bcm_acnt_addr_m`<br>`bcm_stck_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_ast_rsrc_m`<br>`bcm_acnt_ast_m`<br>`bcm_acnt_ast_l` |
| 매핑 빼기(고객·은행) | `bcm_acnt_m`<br>`bcm_acnt_ast_m`<br>`bcm_acnt_ast_l`<br>`bcm_acnt_addr_m` |
| 재고 채우기 | `bcm_prvd_bndg_m`<br>`bcm_stck_rnd_m`<br>`bcm_stck_m`<br>`bcm_stck_cmps_l`<br>`bcm_stck_bat_m`<br>`bcm_acnt_rsrc_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_ast_rsrc_m`<br>`bcm_vndr_call_l`<br>`bcm_vndr_rsp_l`<br>`bcm_pblc_ast_m` |
| backfill(새 체인·자산 더하기) | `bcm_prvd_bndg_m`<br>`bcm_stck_m`<br>`bcm_acnt_rsrc_m`<br>`bcm_ntwk_rsrc_m`<br>`bcm_ast_rsrc_m`<br>`bcm_acnt_addr_m`<br>`bcm_vndr_call_l`<br>`bcm_vndr_rsp_l`<br>`bcm_pblc_ast_m` |
| 자산 목록 조회 | `bcm_pblc_ast_m` |

흐름 — 기능마다 무엇·왜와 덩어리(쉬운 요약). 단계마다 실행 순서대로의 동작 줄 — `조회`·`저장`(표 하나, `→` 뒤는 돌아오는 것)·`벤더`(보냄 → 돌아옴)·`메모`(그림의 메모 — 갈림 등)·`커밋`(앞 경계 — 단계 처음·벤더·커밋 — 뒤 첫 잠금(FOR UPDATE) 줄부터, 잠금 줄이 없으면 경계부터 여기까지 한 트랜잭션). 상태 바꾸기는 `READY→ASSIGNED`처럼 붙여 쓴다. 동작 줄은 정상 흐름만 적는다 — 갈래(한도 초과 429·결과 없는 앞 call 기록·'이미 있음'·그 밖 `FAILED`·충돌)는 덩어리 옆 절(3.1·3.2 예외 표, 3.3·3.5절)에 있다. 주소 발급은 단계가 바뀌어도 ① 계정 잠그기부터 ③ 응답 조회 뒤 커밋까지 한 트랜잭션이다. "내 토큰"은 이 실행자가 lease를 잡을 때 받은 값이다(5.10절). 규칙은 덩어리 옆 절에만 있다.

계정 만들기 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: DAW-CORE 계정 하나에 BCM 계정 하나를 만드는 일
- 왜: 주소 발급·송금이 이 계정 id로 움직이고, 같은 요청을 다시 받아도 같은 계정을 돌려주려고

① 만들기 — 1.1·2.1절
- **계정 넣기:** 같은 ref가 없으면 새 계정을 넣고, 있으면 그 계정을 돌려준다(용도가 다르면 거절)
  - 저장 `bcm_acnt_m` — 새 행(acnt_id, 종류, ext_acnt_id, 용도), 같은 ext_acnt_id가 있으면 건너뜀 → 넣은 행 수(1이면 201)
  - 커밋 — 한 문장(INSERT)
  - 조회 `bcm_acnt_m` — 0행이면 ext_acnt_id가 같은 행 → 그 계정(종류·용도가 같으면 200, 다르면 409)

주소 발급(고객·은행) — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 계정에 미리 만들어 둔 계정 지갑 재고 하나(지갑 묶음)를 연결하고(처음만), 요청한 (네트워크, 자산)을 계정에 매핑해 그 주소를 돌려주는 일
- 왜: 벤더를 부르지 않고 바로 답하려고(재고 하나는 계정 하나에만 간다), 계정마다 쓸 자산은 DAW-CORE가 정하므로

① 확인 — 1.2·2.2절
- **계정 잠그기:** 같은 계정 요청이 동시에 와도 하나씩 처리하게 계정 행을 잠근다
  - 조회 `bcm_acnt_m` — acnt_id 행 잠금(FOR UPDATE) → 계정 행(경로의 계정 종류가 아니면 404)
- **요청 조합 확인:** 요청한 (네트워크, 자산)이 모두 public asset인지 본다
  - 조회 `bcm_pblc_ast_m` — public (네트워크, 자산) → 요청 조합이 다 있으면 계속(하나라도 없으면 되돌리고 400 ASSET_NOT_SUPPORTED)
- **뺀 조합 확인:** 요청 조합 가운데 이 계정에서 뺀 것이 있는지 본다
  - 조회 `bcm_acnt_ast_m` — 이 계정의 요청 조합 가운데 map_stcd UNMAPPED인 행 → 없으면 계속(하나라도 있으면 되돌리고 409 CONFLICT MAPPING_REMOVED)
- **이미 받은 주소 찾기:** 전에 발급했으면 새 재고를 연결하지 않고 그 주소를 그대로 쓴다
  - 조회 `bcm_acnt_addr_m` — 이 계정의 계정 주소 → 네트워크마다 주소(있으면 재고를 고르지 않음)
  - 메모 — 다음: 계정 주소가 있으면 ② 재고 연결을 건너뛰고 ③ 답하기 / 없으면 ② 줄 수 있는 재고 고르기

② 재고 연결(처음만) — 3.4절
- **줄 수 있는 재고 고르기:** 바로 줄 수 있는 재고 하나를 고른다(`READY` 재고 가운데 public asset이 그 재고에 다 있는 것)
  - 조회 `bcm_pblc_ast_m` — public (네트워크, 자산) → public asset 목록(예: (Ethereum, USDC)·(Base, KRWK)·(Solana, USDC) — 비어 있으면 ① 요청 조합 확인에서 이미 400)
  - 조회 `bcm_ast_rsrc_m` — public asset이 그 재고에 다 있는 재고 → 후보
  - 조회 `bcm_stck_m` — 후보 가운데 `READY` 재고 하나(stck_no 작은 것부터, FOR UPDATE SKIP LOCKED) → stck_no(없으면 되돌리고 503)
- **계정에 연결:** 그 재고를 `ASSIGNED` 재고로 바꾸고 그 주소를 계정 주소로 적는다
  - 저장 `bcm_stck_m` — stck_stcd READY→ASSIGNED와 chng_dttm을 함께(조건부 UPDATE, `READY` 재고일 때만) → 바뀐 행 1(0이면 전체 되돌림)
  - 조회 `bcm_ntwk_rsrc_m` — 그 재고의 네트워크마다 주소(UPDATE 뒤 따로 낸 SQL) → (ntwk_cd, wllt_addr) 줄들
  - 저장 `bcm_acnt_addr_m` — 그 주소들을 이 계정의 계정 주소로 네트워크마다 한 행(INSERT … SELECT)

③ 매핑·답하기 — 1.2절
- **매핑 넣기:** 이 계정에 없는 요청 조합을 계정 매핑에 MAPPED로 넣고, 넣은 조합은 이력에 남긴다(이미 MAPPED면 그대로)
  - 저장 `bcm_acnt_ast_m` — 요청 조합마다 새 행(acnt_id, ntwk_cd, tkn_smbl, map_stcd MAPPED), 같은 행이 있으면 그대로(INSERT … ON CONFLICT DO NOTHING RETURNING) → 넣은 조합
  - 저장 `bcm_acnt_ast_l` — 넣은 조합마다 MAP 한 줄(act_cd, req_id, act_dttm — 위와 한 문장 WITH … INSERT)
- **주소 목록 만들기:** 이 계정에 매핑된 조합마다 그 네트워크의 계정 주소를 붙여 돌려준다
  - 조회 `bcm_acnt_ast_m` — 이 계정의 매핑(map_stcd MAPPED) → (network, symbol) 줄들
  - 조회 `bcm_acnt_addr_m` — 이 계정의 네트워크별 주소 → 줄마다 주소를 붙여 (network, symbol) 오름차순으로 응답 목록 구성
  - 커밋 — 계정 잠그기부터 한 트랜잭션(400·409·503이면 되돌림), 커밋 뒤 200 반환

매핑 빼기(고객·은행) — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: 계정에 매핑한 (네트워크, 자산)을 빼는 일(주소·재고는 그대로)
- 왜: 계정마다 쓸 자산은 DAW-CORE가 정하므로, 매핑을 거두는 것도 DAW-CORE 요청으로만 하려고

① 빼기 — 1.3·2.3절
- **계정 잠그기:** 같은 계정의 발급·빼기가 동시에 와도 하나씩 처리하게 계정 행을 잠근다
  - 조회 `bcm_acnt_m` — acnt_id 행 잠금(FOR UPDATE) → 계정 행(경로의 계정 종류가 아니면 404)
- **매핑 빼기:** 요청 조합의 매핑을 UNMAPPED로 바꾸고, 바뀐 조합은 이력에 남긴다(MAPPED가 아니면 그대로)
  - 저장 `bcm_acnt_ast_m` — 요청 조합의 map_stcd MAPPED→UNMAPPED(조건부 UPDATE … WHERE map_stcd = 'MAPPED' RETURNING) → 바뀐 조합(0개여도 그대로)
  - 저장 `bcm_acnt_ast_l` — 바뀐 조합마다 UNMAP 한 줄(act_cd, req_id, act_dttm — 위와 한 문장 WITH … INSERT)

② 답하기 — 1.3절
- **남은 매핑 돌려주기:** 이 계정에 남은 매핑마다 그 네트워크의 계정 주소를 붙여 돌려준다
  - 조회 `bcm_acnt_ast_m` — 이 계정의 남은 매핑(map_stcd MAPPED) → (network, symbol) 줄들
  - 조회 `bcm_acnt_addr_m` — 이 계정의 네트워크별 주소 → 줄마다 주소를 붙여 (network, symbol) 오름차순으로 응답 목록 구성
  - 커밋 — 계정 잠그기부터 한 트랜잭션, 커밋 뒤 200 반환

재고 채우기 — `bcm-scheduler`, 정해진 간격마다
- 무엇: 계정 하나에 줄 지갑 묶음을 미리 만들어 두는 일
- 왜: 벤더에서 주소 만들기가 오래 걸려, 발급 때 바로 주려고
- 핵심: 재고(계정 하나에 줄 지갑 묶음)마다 stock composition 가운데 빠진 것을 찾아 벤더에 만든다. 처음엔 bulk로 vault·키와 첫 지갑을 한꺼번에(1단계), 남은 것은 재고마다 하나씩(2단계). 다 차면 `READY` 재고. backfill(새 체인·자산 더하기)도 같은 '빠진 것 하나씩 만들기'다.

① 준비 — 3.1절
- **lease 잡기:** scheduler가 여러 대여도 같은 일을 겹쳐 하지 않게 DB에 "지금 내가 맡았다" 표시(lease)를 한다
  - 저장 `bcm_prvd_bndg_m` — lease_tkn·lease_expr_dttm(now() + 5분), 조건부 UPDATE(비었거나 만료일 때만) → 바뀐 행 1이면 lease를 잡음(이때 쓴 토큰이 이번 실행의 내 토큰), 0이면 이번 주기 끝
  - 커밋 — 한 문장(조건부 UPDATE)
- **모자란 수 세기:** `READY` 재고 수가 기준 이하이거나 이어 채우기일 때 채운다
  - 조회 `bcm_stck_m` — `PENDING` 재고와 `READY` 재고 → `PENDING` 재고(있으면 새로 넣지 않고 resume)·`READY` 재고 수
  - 메모 — 기준 = 목표 수 × 채우기 시작 비율(설정)
  - 메모 — 다음: `PENDING` 재고가 있으면 → 새로 넣지 않고, 그 재고의 벤더 job 상태를 보고 resume(아직 도는 중이면 다음 주기에 다시) — 만들 재고 자리 넣기를 건너뛰고 ② 벤더에 만들기
  - 조회 `bcm_stck_rnd_m` — `PENDING` 재고가 없고 `READY` 재고 수가 기준보다 많고 목표 수보다 적을 때만: 직전 라운드(이 벤더의 가장 큰 rnd_no) → 그 rnd_no(없으면 이어 채우기 아님)
  - 조회 `bcm_stck_m` — 그 rnd_no의 재고 행 수(상태 상관없이) → 라운드 최대 수 이상이면 이어 채우기
  - 메모 — `PENDING` 재고가 없고, `READY` 재고 수가 기준보다 많고 이어 채우기도 아니면 → 새로 만들지 않음, ③ 마무리(backfill·public asset으로 올리기·lease 놓기)
  - 메모 — 기준 이하거나 이어 채우기면(`READY` 재고 수가 목표 수보다 적을 때) → 만들 재고 자리 넣기(목표 수까지, 한 라운드는 라운드 최대 수까지)
- **만들 재고 자리 넣기:** 넣는 수(min(목표 수 − `READY` 재고 수, 라운드 최대 수))만큼 `PENDING` 재고를 넣는다(한 트랜잭션)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지(다른 scheduler가 takeover하지 않았는지): lease에 적힌 토큰이 내 것인 행을 잠금(커밋까지 takeover하지 못함) → 1행이면 계속 / 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 저장 `bcm_stck_rnd_m` — 라운드 행(prvd_cd, frst_reg_dttm — INSERT … RETURNING rnd_no) → 이번 라운드의 rnd_no
  - 저장 `bcm_stck_m` — `PENDING` 재고 행(min(목표 수 − `READY` 재고 수, 라운드 최대 수), 그 rnd_no, rnd_seq 0·1·2…)
  - 저장 `bcm_stck_cmps_l` — 재고마다 (네트워크, 자산)을 적어 둠(넣는 때의 설정 composition 그대로 — 설정 composition이 Ethereum·Base × USDC·KRWK, Solana × USDC(5개)면 5행)
  - 저장 `bcm_stck_bat_m` — 이번 라운드의 bulk job 행(rnd_no, bat_knd_cd, nm_prfx — job 수는 벤더별 차이 2.2절, 아직 벤더에 보내기 전)
  - 커밋

② 벤더에 만들기 — 3.1·3.2절
- **한꺼번에 만들기:** 1단계 — vault·키와 첫 지갑을 벤더에 한 번에 요청하고(bulk), 요청은 보내기 전에 적어 둔다(끊겨도 같은 요청으로 이어 가려고)
  - 조회 `bcm_stck_bat_m` — 이 라운드의 job 행과 vndr_job_id → 있으면 상태 조회로(아래 받아 적기), 없으면 아래
  - 조회 `bcm_vndr_call_l` — 그 job의 시작 요청(BULK_START) → 없음(있으면 새 요청을 만들지 않음 — 3.1절 예외 표)
  - 조회 `bcm_stck_m` — 이 라운드 재고의 stck_no·rnd_seq → 요청의 이름·개수
  - 조회 `bcm_stck_cmps_l` — stock composition → 요청의 대상(벤더별 차이 2.2절)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 저장 `bcm_vndr_call_l` — BULK_START 행(req_body·idmp_key·req_dttm, 이름 접두어가 든 요청)
  - 커밋 — 보내기 직전(lease 만료 1분 전 경계에 이르지 않았는지 확인한 뒤 — 3.1절)
  - 벤더 — bulk 시작(저장한 요청) → job id(429·응답 없음은 3.1절 예외 표)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 롤백하고(결과는 저장 안 함) 응답 원문만 따로 저장한 뒤 이번 실행을 끝냄
  - 저장 `bcm_vndr_rsp_l` — 응답 원문(lease_tkn)
  - 저장 `bcm_stck_bat_m` — vndr_job_id(비었을 때만 — WHERE vndr_job_id IS NULL)
  - 커밋
- **만든 것 받아 적기:** 벤더가 만든 지갑·주소를 재고에 저장한다
  - 조회 `bcm_stck_bat_m` — vndr_job_id·nm_prfx → job id와 이름 접두어
  - 조회 `bcm_vndr_call_l` — 같은 job의 BULK_START → 호출 번호(BULK_FIND가 가리킬 것)
  - 벤더 — job 상태 조회(다음 주기부터 job id가 있으면 그 주기에 새로 lease를 잡은 뒤 조회하며, 보내기 직전에 만료 1분 전 경계를 확인 — 3.1절) → job 상태(정상 완료·그 밖 — 3.1절 예외 표, 벤더 상태값은 벤더별 차이 2.2·2.3절)
  - 벤더 — job 결과 받기(따로 조회하는 벤더는 목록을 첫 페이지부터 마지막 페이지까지 — 5.7절, 페이지마다 보내기 직전에 lease 만료 1분 전 확인 — 3.1절, 벤더별 차이 2.2절) → 자원·주소
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 롤백하고(결과는 저장 안 함) 이번 실행을 끝냄(목록 조회는 읽은 것을 응답 기록 없이 전부 버림)
  - 저장 `bcm_vndr_call_l` — BULK_FIND 행(ref_call_id = 그 BULK_START, 끝까지 읽은 뒤)
  - 저장 `bcm_vndr_rsp_l` — 결과 응답 원문(페이지마다)
  - 조회 `bcm_stck_m` — 이 라운드 전체의 stck_no·rnd_seq·그때 상태 → 예상 이름 전체(이름 꼴은 벤더별 차이 2.2절)와 대조, `PENDING` 재고에만 반영(3.1절 — 그사이 버려진 재고는 다시 연결하지 않음, 3.6절)
  - 조회 `bcm_stck_cmps_l` — 그 stock composition → 방금 만든 네트워크의 자산
  - 저장 `bcm_acnt_rsrc_m` — 재고마다 vault·키(벤더별 차이 2.10절)
  - 저장 `bcm_ntwk_rsrc_m` — 1단계가 만든 네트워크마다 지갑과 기본 주소
  - 저장 `bcm_ast_rsrc_m` — 1단계에서 지갑이 생긴 네트워크의 자산 행을 함께 넣는 벤더면 stock composition 자산의 행(벤더 호출 없음, 벤더별 차이 2.2절)
  - 저장 `bcm_stck_bat_m` — job master key id(vndr_mstr_key_ref — 쓰는 벤더만)
  - 커밋
- **나머지 하나씩 만들기:** 2단계 — 빠진 것 하나씩 만들기(처음 채우기의 남은 것과 backfill이 같은 방식): 한꺼번에 못 만든 것을 재고마다 따로 요청한다
  - 조회 `bcm_acnt_rsrc_m` — 이 재고의 vault·키 → 한꺼번에 만든 자원(벤더별 차이 2.1절)
  - 조회 `bcm_ntwk_rsrc_m` — 이 재고의 네트워크 지갑 → 한꺼번에 만든 자원이 모두 있는 재고만 하나씩 만들기로(1단계 자원이 여러 job에서 오면 모두)
  - 조회 `bcm_stck_cmps_l` — 이 stock composition → 한꺼번에 못 만든 대상(벤더별 차이 2.1절)
  - 조회 `bcm_ast_rsrc_m` — 이미 준비된 자산 → 아직 없는 대상
  - 조회 `bcm_vndr_call_l` — 이 대상의 결과 없는 앞 call 기록 → 없음(있으면 3.2절 '결과 없는 call 기록'대로 먼저 처리)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 저장 `bcm_vndr_call_l` — CREATE 행(stck_no·ntwk_cd·tkn_smbl·req_body·idmp_key)
  - 커밋 — 보내기 직전(lease 만료 1분 전 경계에 이르지 않았는지 확인한 뒤 — 3.1절)
  - 벤더 — 만들기(저장한 요청 — 벤더별 차이 2.4절) → 자원·주소(429·`FAILED`는 3.2절 예외 표)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 롤백하고(결과는 저장 안 함) 응답 원문만 따로 저장한 뒤 이번 실행을 끝냄
  - 저장 `bcm_vndr_rsp_l` — 응답 원문(lease_tkn)
  - 조회 `bcm_stck_m` — 재고 행 잠금(FOR UPDATE) → 그때 `PENDING` 재고면 반영(이미 `DISCARDED` 재고면 5.7절 '결과 쓰기')
  - 조회 `bcm_ntwk_rsrc_m` — 같은 재고·네트워크 기본 주소 → 자산 지갑 주소를 따로 돌려주는 벤더면 응답 주소와 대조(벤더별 차이 2.4절)
  - 저장 `bcm_ntwk_rsrc_m` — 새 네트워크 지갑이면 그 네트워크 행(3.2절 완료 검사 — 벤더마다 더 보는 것은 벤더별 차이 2.4절)
  - 저장 `bcm_ast_rsrc_m` — 완료된 대상의 자산 행(넣는 조건·vndr_ast_id는 벤더별 차이 2.4·2.10절)
  - 저장 `bcm_vndr_call_l` — rslt_dvcd DONE과 rslt_dttm을 함께(rslt_dvcd가 비었을 때만)
  - 커밋

③ 마무리 — 3.1절·5.8절
- **`READY`로 바꾸기:** stock composition을 다 만든 재고를 `READY` 재고로 바꾼다
  - 메모 — 실행이 중간에 끊겨도(만료 1분 전 경계·429) `READY`로 바꾸기와 자산 목록 갱신은 하고 끝냄 — backfill(벤더 호출 없이 자산 행만 넣기 포함)만 건너뜀(3.1절)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 조회 `bcm_stck_cmps_l` — `PENDING` stock composition → 재고마다 stock composition
  - 조회 `bcm_ast_rsrc_m` — 목록의 (네트워크, 자산)이 다 있는지 → 다 찬 재고
  - 저장 `bcm_stck_m` — 다 찬 재고만 PENDING→READY와 chng_dttm·rdy_dttm을 함께(조건부 UPDATE)
  - 커밋
- **자산 목록 갱신:** 모든 재고에 준비된 (네트워크, 자산)을 public asset으로 올린다(backfill을 마친 뒤 — 끊긴 실행은 backfill 없이)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 조회 `bcm_pblc_ast_m` — 설정 composition에 있는데 아직 public asset으로 올리지 않은 (네트워크, 자산) → 올릴 후보
  - 조회 `bcm_stck_m` — `READY`·`ASSIGNED` 재고 → 대상 재고 번호들
  - 조회 `bcm_ast_rsrc_m` — 후보마다 `READY`·`ASSIGNED` 재고 전부에 준비됐는지 → 올릴 (네트워크, 자산)(그런 재고가 하나도 없으면 올리지 않음)
  - 저장 `bcm_pblc_ast_m` — 올릴 (네트워크, 자산)(INSERT, 이미 있으면 건너뜀)
  - 커밋
- **lease 놓기:** 다른 scheduler가 맡을 수 있게 표시를 지운다
  - 저장 `bcm_prvd_bndg_m` — lease_tkn·lease_expr_dttm 비우기(조건부 UPDATE, 내 토큰일 때만 — 429로 멈춘 실행은 비우지 않음)
  - 커밋 — 한 문장(조건부 UPDATE)

backfill(새 체인·자산 더하기) — `bcm-scheduler`, 재고 채우기와 같은 실행에서
- 무엇: 설정 composition에 네트워크·자산을 더하면 이미 있는 재고에 빠진 것을 채우고 public asset으로 올리는 일
- 왜: public asset이 된 조합은 DAW-CORE가 어느 계정에든 바로 매핑할 수 있으므로, 재고에 모두 준비된 뒤에 열려고

① 찾기 — 3.5절
- **빠진 재고 찾기:** 재고 채우기의 2단계 뒤 같은 실행(lease)에서 backfill하고, `READY` 재고 전환·public asset으로 올리기·해제는 그 뒤에 한다(이번 실행에서 `READY`가 된 재고는 다음 실행에서). `READY` 재고와 `ASSIGNED` 재고 가운데 새 자산이 없는 것을 찾는다 — `READY` 재고에 빠진 public asset부터(3.5절)
  - 조회 `bcm_stck_m` — `READY`·`ASSIGNED` 재고 → 재고 번호들
  - 조회 `bcm_ast_rsrc_m` — 실행할 때의 설정 composition에 있는데 그 재고에 없는 (네트워크, 자산) → backfill할 재고와 빠진 (네트워크, 자산)
  - 조회 `bcm_pblc_ast_m` — public (네트워크, 자산) → backfill 순서: `READY` 재고에 빠진 public asset 먼저(재고 번호 작은 것부터 재고 하나씩 다 채움), 그다음 나머지(`ASSIGNED` 재고, 아직 public이 아닌 자산)

② 채우기 — 3.2·3.3·3.5절
- **벤더에 만들기:** 빠진 것 하나씩 만들기(처음 채우기의 남은 것과 backfill이 같은 방식) — 빠진 지갑이 있으면 재고마다 벤더에 요청하고, 요청은 보내기 전에 적어 둔다
  - 조회 `bcm_acnt_rsrc_m` — 그 재고의 vault·키 → 빠진 지갑을 만들 vault·키
  - 조회 `bcm_ntwk_rsrc_m` — 그 재고의 그 네트워크 지갑 → 3.5절에 따라 이번에 만들 대상(무엇을 어떤 순서로 — 벤더별 차이 2.7절, 벤더 호출 없이 자산 행만 넣을 수 있으면 그것만)
  - 메모 — 다음: 벤더 호출 없이 자산 행만 넣을 수 있으면(벤더별 차이 2.7절) lease 만료 1분 전 경계를 확인한 뒤 벤더 호출 없이 재고에 저장(자산 행만, 3.5절 — 경계에 이르렀으면 남은 backfill을 건너뛰고 ③ public asset으로 올리기로, 3.1절) / 아니면 아래 CREATE
  - 조회 `bcm_vndr_call_l` — 이 대상의 결과 없는 앞 call 기록 → 없음(있으면 3.2절 '결과 없는 call 기록'대로 먼저 처리)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 저장 `bcm_vndr_call_l` — CREATE 행(멱등 키를 쓰는 벤더만 새 idmp_key)
  - 커밋 — 보내기 직전(lease 만료 1분 전 경계에 이르지 않았는지 확인한 뒤 — 3.1절)
  - 벤더 — 만들기(저장한 요청) → 자원·주소(완료 이외의 응답은 3.2절 예외 표)
- **재고에 저장:** 빠진 자원을 재고에 더하고, `ASSIGNED` 재고에 새 네트워크가 생기면 계정 주소도 넣는다
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 반영, 0행이면 롤백하고(결과는 저장 안 함) 응답 원문만 따로 저장한 뒤 이번 실행을 끝냄
  - 저장 `bcm_vndr_rsp_l` — CREATE 응답 원문
  - 조회 `bcm_stck_m` — 그 재고 행 잠금(FOR UPDATE) → `READY`·`ASSIGNED` 재고일 때만 저장(`DISCARDED` 재고면 3.5절)
  - 조회 `bcm_ntwk_rsrc_m` — 같은 재고·같은 네트워크의 기본 주소 → 자산 지갑 주소를 따로 돌려주는 벤더면 응답 주소와 대조(벤더별 차이 2.4절)
  - 저장 `bcm_ntwk_rsrc_m` — 새 네트워크 지갑이면 그 네트워크 행(3.2절 완료 검사 — 벤더마다 더 보는 것은 벤더별 차이 2.4절)
  - 저장 `bcm_ast_rsrc_m` — 그 대상의 자산 행(넣는 조건·vndr_ast_id는 벤더별 차이 2.4·2.7·2.10절)
  - 조회 `bcm_acnt_addr_m` — 새 네트워크이고 `ASSIGNED` 재고면 출처 재고 번호(stck_no)로 그 계정 → 계정 id
  - 저장 `bcm_acnt_addr_m` — 새 네트워크의 계정 주소 한 줄(충돌은 3.5절)
  - 저장 `bcm_vndr_call_l` — rslt_dvcd DONE과 rslt_dttm을 함께(rslt_dvcd가 비었을 때만)
  - 커밋
- **'이미 있음' 뒤 조회:** `ASSIGNED` 재고의 CREATE가 '이미 있음'이면 그 lease 동안 한 번 조회해 찾은 지갑을 재고에 저장한다(3.3절 — `PENDING`·`READY` 재고는 조회 없이 버림)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 롤백하고 응답 원문만 따로 저장한 뒤 이번 실행을 끝냄
  - 저장 `bcm_vndr_rsp_l` — '이미 있음' CREATE 응답 원문
  - 조회 `bcm_stck_m` — 그 재고 행 잠금(FOR UPDATE) → `ASSIGNED` 재고면 버리지 않고 조회로
  - 저장 `bcm_vndr_call_l` — 그 CREATE의 rslt_dvcd FAILED와 rslt_dttm
  - 커밋
  - 벤더 — 그 대상 지갑 조회(지갑 하나 또는 목록 끝까지 — 벤더별 차이 2.6절) → 지갑들(중간에 실패하면 읽은 것을 버림, 3.3절)
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 롤백하고(아무것도 저장 안 함) 이번 실행을 끝냄
  - 저장 `bcm_vndr_call_l` — EXIST_FIND 행(ref_call_id = 그 CREATE)
  - 저장 `bcm_vndr_rsp_l` — 페이지마다 응답 원문
  - 조회 `bcm_stck_m` — 그 재고 행 잠금(FOR UPDATE) → `ASSIGNED` 재고일 때만 저장
  - 조회 `bcm_ntwk_rsrc_m` — 그 재고의 같은 주소 형식 네트워크 주소 → 후보(키·네트워크가 같은 지갑 딱 하나)의 주소와 대조, 다른 재고 주소·지갑 id와 안 겹침(5.5절)
  - 저장 `bcm_ntwk_rsrc_m` — 조건을 통과하면 그 네트워크 행(못 맞추면 경보만, 호출·응답 행은 남음)
  - 저장 `bcm_ast_rsrc_m` — 그 대상의 자산 행
  - 조회 `bcm_acnt_addr_m` — 출처 재고 번호(stck_no)로 그 계정 → 계정 id
  - 저장 `bcm_acnt_addr_m` — 새 네트워크의 계정 주소 한 줄(충돌이면 이 트랜잭션 전부 되돌림 — 3.5절)
  - 커밋

③ public asset으로 올리기 — 5.8절
- **자산 목록 갱신:** `READY` 재고와 이미 `ASSIGNED` 재고 모두에 준비되면 그 자산을 public asset으로 올린다
  - 조회 `bcm_prvd_bndg_m` — 아직 내 lease인지: lease 토큰이 내 것인 행 잠금(FOR UPDATE) → 1행이면 계속, 0행이면 이 트랜잭션을 롤백(아무것도 저장 안 함)하고 이번 실행을 끝냄
  - 조회 `bcm_pblc_ast_m` — 설정 composition에 있는데 아직 public asset으로 올리지 않은 (네트워크, 자산) — 재고 채우기 ③ 자산 목록 갱신과 같은 한 번 → 올릴 후보
  - 조회 `bcm_stck_m` — `READY`·`ASSIGNED` 재고 → 대상 재고 번호들
  - 조회 `bcm_ast_rsrc_m` — 후보마다 `READY`·`ASSIGNED` 재고 전부에 준비됐는지 → 올릴 (네트워크, 자산)(그런 재고가 하나도 없으면 올리지 않음)
  - 저장 `bcm_pblc_ast_m` — 올릴 (네트워크, 자산)(INSERT, 이미 있으면 건너뜀)
  - 커밋

자산 목록 조회 — `bcm-api`, DAW-CORE가 요청할 때
- 무엇: DAW-CORE가 쓸 수 있는 네트워크·자산 목록을 돌려주는 일
- 왜: 주소 발급·송금 접수·입금이 같은 목록을 쓰므로, DAW-CORE도 같은 것을 보게 하려고

① 읽어 돌려주기 — common.md 2절
- **public asset 목록 읽기:** 설정 composition 안의 public asset에 자릿수·토큰 주소를 붙여 돌려준다
  - 조회 `bcm_pblc_ast_m` — 설정 composition 안의 public (네트워크, 자산) → 목록(자릿수·토큰 주소는 저장소 카탈로그 파일에서)

### 5.1 계정 — `bcm_acnt_m`

목적: 고객·은행 계정. 한 행 = 계정 하나.
이 표가 없으면: 계정 만들기 멱등과 발급·송금·입금의 계정 확인을 하지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `acnt_id` | `VARCHAR(64)` | NOT NULL | 계정 id(`acc_` + 26자) — PK |
| `acnt_typ_cd` | `VARCHAR(64)` | NOT NULL | 계정 종류 — 아래 표, 앱이 검사(DB CHECK 없음) |
| `ext_acnt_id` | `VARCHAR(128)` | NOT NULL | API `externalAccountId`(1~128자) |
| `acnt_pps_cd` | `VARCHAR(64)` | NOT NULL | 용도 코드(고객은 `CUSTOMER_DEPOSIT`) |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |

계정 종류(`acnt_typ_cd`):

| 값 | 뜻 |
|---|---|
| `CUSTOMER` | 고객 계정 |
| `BANK` | 은행 계정(옴니버스·운영 자금·출금 Pool) |

- PK `acnt_id`
- UNIQUE `(ext_acnt_id)` — `externalAccountId` 하나에 계정 하나(고객·은행 통틀어).
- CHECK `char_length(ext_acnt_id) >= 1` — 빈 문자열 막기.
- 풀·주소 역할은 용도 코드에서 정해져 칼럼이 없다.
- 만든 뒤 바뀌지 않는다. 권한: `frst_reg_dttm`만 UPDATE(행 잠금 `FOR UPDATE`에 필요), DELETE 없음.
- 쓰기 `bcm-api`. 읽기 `bcm-api`·`bcm-executor`·`bcm-relay`.

예

| acnt_id | acnt_typ_cd | ext_acnt_id | acnt_pps_cd | frst_reg_dttm |
|---|---|---|---|---|
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `CUSTOMER` | `user-1001` | `CUSTOMER_DEPOSIT` | 2026-11-30 00:30Z |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `BANK` | `customer-omnibus-1` | `CUSTOMER_OMNIBUS` | 2026-11-29 23:00Z |
| `acc_01k71v6ct0fh6sn2sz5regrjtt` | `BANK` | `bank-treasury-1` | `BANK_TREASURY` | 2026-11-29 23:05Z |

### 5.2 계정 지갑 재고 — `bcm_stck_m`, stock composition — `bcm_stck_cmps_l`, 라운드 — `bcm_stck_rnd_m`

목적: 계정 하나에 줄, 미리 만든 지갑 묶음과 그 상태. 한 행 = 계정 하나분.
이 표가 없으면: 발급할 재고를 고르지 못하고, 한 재고가 두 계정에 가는 것을 막지 못하고, 연결 전 재고 주소의 입금을 가리지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` identity | NOT NULL | 재고 번호 — PK |
| `prvd_cd` | `VARCHAR(64)` | NOT NULL | 벤더 |
| `stck_stcd` | `VARCHAR(64)` | NOT NULL | 상태 — 아래 표, 앱이 검사(DB CHECK 없음) |
| `rnd_no` | `BIGINT` | NOT NULL | 라운드 번호 — FK `bcm_stck_rnd_m` |
| `rnd_seq` | `INTEGER` | NOT NULL | 라운드 안 자리 번호(0부터) |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |
| `chng_dttm` | `TIMESTAMPTZ` | NOT NULL | 상태 바뀐 시각(UTC) |
| `rdy_dttm` | `TIMESTAMPTZ` | NULL | `READY`가 된 시각(UTC) |

재고 상태(`stck_stcd`):

| 값 | 뜻 |
|---|---|
| `PENDING` | 벤더에 만드는 중 |
| `READY` | stock composition을 다 만듦, 아직 계정에 안 줌 |
| `ASSIGNED` | 계정에 줌 |
| `DISCARDED` | 버림 |

- PK `stck_no`
- UNIQUE `(rnd_no, rnd_seq)` — 라운드 안 자리 하나에 재고 하나.
- FK `rnd_no` → `bcm_stck_rnd_m` — UNIQUE 왼쪽이라 인덱스 따로 없음.
- 부분 인덱스 `(prvd_cd, stck_no) WHERE stck_stcd = 'READY'` — 발급 고르기. `(prvd_cd) WHERE stck_stcd = 'PENDING'` — 채우는 중 찾기.
- 상태 바꾸기는 모두 조건부 UPDATE.
- 권한: `stck_stcd`·`chng_dttm`·`rdy_dttm`만 UPDATE — `rdy_dttm`은 `bcm-scheduler`만(PENDING→READY).
- 쓰기 `bcm-scheduler`·`bcm-api`·`bcm-relay`. 읽기 같음.

예

| stck_no | prvd_cd | stck_stcd | rnd_no | rnd_seq | frst_reg_dttm | chng_dttm | rdy_dttm |
|---|---|---|---|---|---|---|---|
| 101 | `dfns` | `ASSIGNED` | 1 | 0 | 2026-11-30 00:00Z | 2026-11-30 01:00Z | 2026-11-30 00:02Z |
| 102 | `dfns` | `ASSIGNED` | 1 | 1 | 2026-11-30 00:00Z | 2026-11-30 01:30Z | 2026-11-30 00:02Z |
| 103 | `dfns` | `READY` | 1 | 2 | 2026-11-30 00:00Z | 2026-11-30 00:02Z | 2026-11-30 00:02Z |
| 104 | `dfns` | `DISCARDED` | 1 | 3 | 2026-11-30 00:00Z | 2026-11-30 00:02Z | NULL |
| 105 | `dfns` | `PENDING` | 2 | 0 | 2026-11-30 02:00Z | 2026-11-30 02:00Z | NULL |

- 101은 고객 계정 `user-1001`, 102는 옴니버스 계정에 연결됐다(5.9절 예). 104는 2단계(Base 지갑) 호출이 `FAILED`라 `DISCARDED` 재고다(5.7절 예의 호출 8).

세 번호(`stck_no`·`rnd_no`·`rnd_seq`) — 예 표와 재고 채우기 예의 값

그림 1 — 라운드 = 한 번에 같이 넣은 재고들과 그 bulk 요청들(왼쪽에서 오른쪽으로 시간 순)

| | 라운드 1 | 라운드 2 | 라운드 3 |
|---|---|---|---|
| 때(UTC) | 2026-11-30 00:00Z | 2026-11-30 02:00Z | 재고 105가 `READY`가 된 뒤 |
| 그때 상황 | 처음 채우기 — 재고 0 | 모자란 만큼 — 이 예는 1개 | `READY` 2개(103·105) ≤ 기준 2 → 8개 |
| `rnd_no` — 라운드 행 번호 | 1 | 2 | 3 |
| bulk 요청 `bat_id`(Dfns는 2개) | 1 `EVM` · 2 `SOLANA` | 3 `EVM` · 4 `SOLANA` | 5 `EVM` · 6 `SOLANA` |
| 재고 `stck_no`(`rnd_seq`) | 101(0) · 102(1) · 103(2) · 104(3) | 105(0) | 106(0) ~ 113(7) |

그림 2 — 라운드 3 안: 지갑 이름 끝 숫자 = `rnd_seq`, 그 칸의 재고 = `stck_no`

| `rnd_seq` | 0 | 1 | **2** | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| 재고 `stck_no` | 106 | 107 | **108** | 109 | 110 | 111 | 112 | 113 |
| bulk 5 `EVM` 지갑 | `…evm-0` | `…evm-1` | **`bcm-r3-evm-2`** | `…evm-3` | `…evm-4` | `…evm-5` | `…evm-6` | `…evm-7` |
| bulk 6 `SOLANA` 지갑 | `…sol-0` | `…sol-1` | **`bcm-r3-sol-2`** | `…sol-3` | `…sol-4` | `…sol-5` | `…sol-6` | `…sol-7` |

- 읽는 법: 벤더 지갑 이름 `bcm-r3-evm-2`(접두어 `bcm-r3-evm-` + 2) → `rnd_seq` 2 → 재고 108. `…`는 같은 접두어(`bcm-r3-evm-`·`bcm-r3-sol-`)다.

- `stck_no` = 재고 하나의 고유 번호(계정에 줄 단위).
- `rnd_no` = 같이 만든 묶음(라운드) 번호 — 라운드 표(`bcm_stck_rnd_m`)의 행 번호, 재고 행·bulk 요청 행이 FK로 가리킴.
- `rnd_seq` = 묶음 안 자리 번호 — 벤더 지갑 이름 끝 숫자(이름 = 접두어 + `rnd_seq`, Dfns·로컬 벤더 — Fireblocks는 vault 이름에 `stck_no`, 벤더별 차이 2.10절).

`bcm_stck_cmps_l` — stock composition

목적: 재고를 넣을 때의 stock composition — 설정이 바뀌어도 이 재고는 이대로 만들고 `READY`를 판정한다. 한 행 = 재고 하나의 (네트워크, 자산) 하나.
이 표가 없으면: 채우기 중 설정이 바뀌면 `PENDING` 재고의 만들 대상과 `READY` 판정이 흔들린다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — PK(1), FK `bcm_stck_m` |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(2) |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 — PK(3) |

- PK `(stck_no, ntwk_cd, tkn_smbl)` — 재고 하나에 조합마다 한 줄.
- 재고 행과 같은 트랜잭션에 넣는다.
- 쌓기만 — INSERT·SELECT만.
- 쓰기·읽기 `bcm-scheduler`.

예(재고 101의 다섯 줄 — 102~105도 같은 다섯 줄)

| stck_no | ntwk_cd | tkn_smbl |
|---|---|---|
| 101 | `ETHEREUM_SEPOLIA` | `USDC` |
| 101 | `ETHEREUM_SEPOLIA` | `KRWK` |
| 101 | `BASE_SEPOLIA` | `USDC` |
| 101 | `BASE_SEPOLIA` | `KRWK` |
| 101 | `SOLANA_DEVNET` | `USDC` |

`bcm_stck_rnd_m` — 라운드

목적: 한 번에 같이 넣은 재고들과 그 bulk 요청들(라운드). 한 행 = 라운드 하나.
이 표가 없으면: 재고 행과 bulk 요청 행이 같은 라운드인지 FK로 묶이지 않고, 라운드 번호를 내줄 곳이 따로 있어야 한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `rnd_no` | `BIGINT` identity | NOT NULL | 라운드 번호 — PK |
| `prvd_cd` | `VARCHAR(64)` | NOT NULL | 벤더 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |

- PK `rnd_no`
- 라운드 행 → 재고 행·stock composition → bulk 요청 행 순서로 한 트랜잭션에 넣는다(`INSERT … RETURNING rnd_no`). 라운드마다 재고 1개 이상, bulk 요청은 종류마다 하나(1개 이상).
- 재고 행의 `prvd_cd`와 같은 값.
- 쌓기만 — INSERT·SELECT만.
- 쓰기·읽기 `bcm-scheduler`.

예(재고 채우기 예의 라운드 3이 생기기 전)

| rnd_no | prvd_cd | frst_reg_dttm |
|---|---|---|
| 1 | `dfns` | 2026-11-30 00:00Z |
| 2 | `dfns` | 2026-11-30 02:00Z |

### 5.3 벤더 bulk job — `bcm_stck_bat_m`

목적: 벤더에 보낸 bulk 요청 하나(벤더 쪽 이름은 job). 한 행 = bulk 요청 하나.
이 표가 없으면: 응답을 잃은 bulk를 이어받지 못하고, 이름으로 결과를 재고에 맞추지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `bat_id` | `BIGINT` identity | NOT NULL | bulk 요청 번호 — BCM이 매김, PK |
| `rnd_no` | `BIGINT` | NOT NULL | 라운드 번호 — FK `bcm_stck_rnd_m` |
| `bat_knd_cd` | `VARCHAR(64)` | NOT NULL | bulk 종류 — provider 어댑터가 검사 |
| `nm_prfx` | `VARCHAR(128)` | NOT NULL | 이름 접두어(호출 키) |
| `vndr_job_id` | `VARCHAR(128)` | NULL | 벤더가 준 job id — 보낸 뒤 받음 |
| `vndr_mstr_key_ref` | `VARCHAR(128)` | NULL | 벤더가 준 job master key id — 쓰는 벤더만 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |

- PK `bat_id`
- UNIQUE `(rnd_no, bat_knd_cd)` — 라운드에 bulk 종류마다 하나.
- UNIQUE `(nm_prfx)` — 접두어는 요청마다 다르다.
- FK `rnd_no` → `bcm_stck_rnd_m` — UNIQUE 왼쪽이라 인덱스 따로 없음. 라운드 행과 같은 트랜잭션에 넣는다.
- `vndr_job_id`는 비었을 때만 한 번 쓴다(조건부 UPDATE).
- 쓰기·읽기 `bcm-scheduler`.

예(채우기 라운드마다 `EVM`·`SOLANA` 두 줄 — 같은 `rnd_no`)

| bat_id | rnd_no | bat_knd_cd | nm_prfx | vndr_job_id | vndr_mstr_key_ref | frst_reg_dttm |
|---|---|---|---|---|---|---|
| 1 | 1 | `EVM` | `bcm-r1-evm-` | `bwj-01kx1-g0001-e0000000000000j1` | `key-01kx1-g0001-e000000000master` | 2026-11-30 00:00Z |
| 2 | 1 | `SOLANA` | `bcm-r1-sol-` | `bwj-01kx1-g0001-s0000000000000j2` | `key-01kx1-g0001-s000000000master` | 2026-11-30 00:00Z |
| 3 | 2 | `EVM` | `bcm-r2-evm-` | NULL | NULL | 2026-11-30 02:00Z |
| 4 | 2 | `SOLANA` | `bcm-r2-sol-` | NULL | NULL | 2026-11-30 02:00Z |

- job 1·2의 지갑 이름은 `bcm-r1-evm-0`~`bcm-r1-evm-3`·`bcm-r1-sol-0`~`bcm-r1-sol-3`이고, 같은 번호끼리 재고 101~104(`rnd_seq` 0~3)에 맞춘다(3.1절). job마다 master key가 따로다. 채우기 라운드 2(job 3·4)는 `BULK_START` 응답을 아직 받지 않았다. job id 모양은 정본에 없어 임의로 적었다.

이 표를 쓰는 규칙:

- 다시 시작한 실행자는 `PENDING` 재고와 그 순번을 그대로 takeover해 resume한다.

### 5.4 vault·키 자원 — `bcm_acnt_rsrc_m`

목적: 재고의 벤더 vault·키. 한 행 = vault 하나 또는 키 하나.
이 표가 없으면: 2단계를 어느 vault·키로 만들지 모르고, 다른 재고의 키로 만든 지갑이 섞이는 것을 막지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `rsrc_id` | `BIGINT` identity | NOT NULL | 자원 번호 — PK |
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — FK `bcm_stck_m` |
| `rsrc_knd_cd` | `VARCHAR(64)` | NOT NULL | 자원 종류 — provider 어댑터가 검사 |
| `vndr_ref` | `VARCHAR(128)` | NOT NULL | 벤더가 준 vault id·키 id |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |

- PK `rsrc_id`
- UNIQUE `(stck_no, rsrc_knd_cd)` — 재고 하나에 자원 종류마다 하나.
- UNIQUE `(vndr_ref)` — 벤더 vault·키 하나는 재고 하나에만.
- UNIQUE `(rsrc_id, stck_no)` — 네트워크 자원 복합 FK의 대상.
- 넣기만 — INSERT·SELECT만.
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`·`bcm-executor`.

예

| rsrc_id | stck_no | rsrc_knd_cd | vndr_ref | frst_reg_dttm |
|---|---|---|---|---|
| 1 | 101 | `EVM_KEY` | `key-01kx1-s0101-e000000000000evm` | 2026-11-30 00:01Z |
| 2 | 101 | `SOLANA_KEY` | `key-01kx1-s0101-s00000000000sola` | 2026-11-30 00:01Z |
| 3 | 102 | `EVM_KEY` | `key-01kx1-s0102-e000000000000evm` | 2026-11-30 00:01Z |
| 4 | 102 | `SOLANA_KEY` | `key-01kx1-s0102-s00000000000sola` | 2026-11-30 00:01Z |

### 5.5 네트워크 자원 — `bcm_ntwk_rsrc_m`

목적: 재고의 네트워크별 지갑과 기본 주소. 한 행 = 재고 하나의 네트워크 하나.
이 표가 없으면: 2단계 지갑을 만들 곳과 재고 주소가 없어, 연결·입금의 재고 찾기·주소 중복 막기를 하지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — PK(1) |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(2) |
| `acnt_rsrc_id` | `BIGINT` | NOT NULL | 만든 vault·키 — FK(같은 재고의 것만) |
| `vndr_ref` | `VARCHAR(128)` | NULL | 벤더가 준 지갑 id — 쓰는 벤더만 |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 기본 주소 — 정규형(EVM 소문자) |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |

- PK `(stck_no, ntwk_cd)` — 재고 하나에 네트워크마다 하나.
- FK `(acnt_rsrc_id, stck_no)` → `bcm_acnt_rsrc_m (rsrc_id, stck_no)` — 같은 재고의 vault·키만. 인덱스 `(acnt_rsrc_id, stck_no)`.
- UNIQUE `(ntwk_cd, wllt_addr)` — 네트워크 주소 하나는 재고 하나에만(같은 재고의 다른 네트워크는 같은 주소 가능).
- 부분 UNIQUE `(vndr_ref) WHERE vndr_ref IS NOT NULL` — 벤더 지갑 id 하나는 행 하나에만.
- UNIQUE `(stck_no, ntwk_cd, wllt_addr)` — 계정 주소 복합 FK의 대상.
- CHECK `wllt_addr !~ '\s'` — 주소에 공백 없음.
- 넣기만 — INSERT·SELECT만.
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`·`bcm-api`·`bcm-relay`·`bcm-executor`.

예

| stck_no | ntwk_cd | acnt_rsrc_id | vndr_ref | wllt_addr | frst_reg_dttm |
|---|---|---|---|---|---|
| 101 | `ETHEREUM_SEPOLIA` | 1 | `wa-01kx1-s0101-e00000000000eths` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 2026-11-30 00:01Z |
| 101 | `BASE_SEPOLIA` | 1 | `wa-01kx1-s0101-e00000000000base` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 2026-11-30 00:02Z |
| 101 | `SOLANA_DEVNET` | 2 | `wa-01kx1-s0101-s00000000000sola` | `AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe` | 2026-11-30 00:01Z |
| 102 | `ETHEREUM_SEPOLIA` | 3 | `wa-01kx1-s0102-e00000000000eths` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 2026-11-30 00:01Z |
| 102 | `BASE_SEPOLIA` | 3 | `wa-01kx1-s0102-e00000000000base` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 2026-11-30 00:02Z |
| 102 | `SOLANA_DEVNET` | 4 | `wa-01kx1-s0102-s00000000000sola` | `zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ` | 2026-11-30 00:01Z |

- Ethereum 지갑은 1단계 EVM bulk, Base 지갑은 같은 EVM 키로 2단계에서 만들어 주소가 같다. Solana 지갑은 1단계 Solana bulk에서 Solana 키로 만들어 주소가 다르다(base58).

이 표를 쓰는 규칙:

- UNIQUE `(ntwk_cd, wllt_addr)` 위반: 2단계면 `FAILED`(3.2절), 1단계 bulk 결과면 충돌한 재고만 저장하지 않고 `PENDING` 재고로 둔다 — 그 `BULK_FIND` 응답 기록과 경보가 남는다(5.11절).

### 5.6 자산 자원 — `bcm_ast_rsrc_m`

목적: 재고에 이 (네트워크, 자산)이 준비됐다는 표시. 한 행 = 재고 하나의 (네트워크, 자산) 하나.
이 표가 없으면: `READY` 판정·backfill 대상 찾기·public asset 올리기·발급 고르기를 하지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `stck_no` | `BIGINT` | NOT NULL | 재고 번호 — PK(1) |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(2) |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 — PK(3) |
| `vndr_ast_id` | `VARCHAR(128)` | NULL | 벤더가 준 자산 id — 쓰는 벤더만 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |

- PK `(stck_no, ntwk_cd, tkn_smbl)` — 재고 하나에 조합마다 하나.
- FK `(stck_no, ntwk_cd)` → `bcm_ntwk_rsrc_m` — PK 왼쪽이라 인덱스 따로 없음.
- 주소 칸이 없다 — 재고 주소는 네트워크 자원 한 곳.
- 인덱스 `(ntwk_cd, tkn_smbl, vndr_ast_id)` — 기동 검사용.
- 넣기만 — INSERT·SELECT만, 덮어쓰지 않음(`ON CONFLICT DO NOTHING`).
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`·`bcm-api`.

예(재고 101·102의 다섯 줄씩 — Dfns라 `vndr_ast_id` NULL)

| stck_no | ntwk_cd | tkn_smbl | vndr_ast_id | frst_reg_dttm |
|---|---|---|---|---|
| 101 | `ETHEREUM_SEPOLIA` | `USDC` | NULL | 2026-11-30 00:01Z |
| 101 | `ETHEREUM_SEPOLIA` | `KRWK` | NULL | 2026-11-30 00:01Z |
| 101 | `BASE_SEPOLIA` | `USDC` | NULL | 2026-11-30 00:02Z |
| 101 | `BASE_SEPOLIA` | `KRWK` | NULL | 2026-11-30 00:02Z |
| 101 | `SOLANA_DEVNET` | `USDC` | NULL | 2026-11-30 00:01Z |
| 102 | `ETHEREUM_SEPOLIA` | `USDC` | NULL | 2026-11-30 00:01Z |
| 102 | `ETHEREUM_SEPOLIA` | `KRWK` | NULL | 2026-11-30 00:01Z |
| 102 | `BASE_SEPOLIA` | `USDC` | NULL | 2026-11-30 00:02Z |
| 102 | `BASE_SEPOLIA` | `KRWK` | NULL | 2026-11-30 00:02Z |
| 102 | `SOLANA_DEVNET` | `USDC` | NULL | 2026-11-30 00:01Z |

이 표를 쓰는 규칙:

- 주소 검사(앱이 검사, 결과는 저장하지 않음, 사용자 2026-11-30): 자산 지갑 주소를 따로 돌려주는 벤더는 생성 응답(또는 `EXIST_FIND` 단일 항목)의 주소가 같은 재고·네트워크의 `bcm_ntwk_rsrc_m.wllt_addr`(5.5절)와 다르면(정규형으로 비교) `FAILED`다(3.2절, 벤더별 차이 2.4·2.6절). 자산마다 주소가 달라도 되게 하려면 이 검사와 함께 계정 주소의 단위(이 설계에서는 네트워크마다 하나)·입금의 재고 찾기(5.5절 기본 주소)도 다시 본다.
- 기동 검사(벤더 자산 id를 쓰는 벤더의 배포, `bcm-api`·`bcm-scheduler` — common.md 1절, 벤더별 차이 2.9절): 설정 composition의 조합마다 `EXISTS (… WHERE ntwk_cd = ? AND tkn_smbl = ? AND vndr_ast_id IS DISTINCT FROM 기동할 때 대응의 자산 id)`이면 기동 거절.

### 5.7 벤더 호출 — `bcm_vndr_call_l`, 응답 — `bcm_vndr_rsp_l`

`bcm_vndr_call_l`

목적: 벤더 call 기록 — 보내기 전 커밋한 요청 바이트·멱등 키, 끝까지 읽은 목록 조회, `CREATE`의 결과. 한 행 = 호출 하나.
이 표가 없으면: bulk 재전송·takeover, 결과 없는 call 기록 판단, 연결된 재고의 다시 만들기를 하지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `call_id` | `BIGINT` identity | NOT NULL | 호출 번호 — PK |
| `call_knd_cd` | `VARCHAR(64)` | NOT NULL | 호출 종류 — 아래 표 |
| `stck_no` | `BIGINT` | NULL | 2단계 호출 대상(자원이 생기기 전 기록) — FK `bcm_stck_m` |
| `bat_id` | `BIGINT` | NULL | bulk 대상 요청 — FK `bcm_stck_bat_m` |
| `ntwk_cd` | `VARCHAR(64)` | NULL | 2단계 대상 네트워크 |
| `tkn_smbl` | `VARCHAR(32)` | NULL | 2단계 대상 자산(지갑만 만드는 호출은 NULL) |
| `ref_call_id` | `BIGINT` | NULL | 조회가 가리키는 앞 호출 — FK 자기 표 |
| `req_body` | `BYTEA` | NOT NULL | 보낸(보낼) 요청 바이트(경로 인자까지) — 재전송은 이것만 |
| `idmp_key` | `VARCHAR(128)` | NULL | 벤더 멱등 키 — 쓰는 벤더만 |
| `req_dttm` | `TIMESTAMPTZ` | NOT NULL | 커밋 시각(UTC, 첫 전송 기준) |
| `rslt_dvcd` | `VARCHAR(64)` | NULL | `CREATE` 결과 — 아래 표, NULL이면 결과 없는 call 기록 |
| `rslt_dttm` | `TIMESTAMPTZ` | NULL | 결과를 쓴 시각(UTC) |

호출 종류(`call_knd_cd`):

| 값 | 뜻 |
|---|---|
| `BULK_START` | 1단계 bulk 시작 |
| `BULK_FIND` | bulk 결과·지갑 목록 조회(끝까지 읽은 한 번) |
| `CREATE` | 2단계 만들기 |
| `EXIST_FIND` | `ASSIGNED` 재고 backfill의 '이미 있음' 뒤 조회 |

결과(`rslt_dvcd`):

| 값 | 뜻 |
|---|---|
| `DONE` | 완료 |
| `FAILED` | 실패(한도 초과 429·끝내 보내지 못한 '보내지 않음' 포함) |

- PK `call_id`
- CHECK `call_knd_cd IN ('BULK_START', 'BULK_FIND', 'CREATE', 'EXIST_FIND')` — 늘지 않는 네 값.
- CHECK `(call_knd_cd IN ('BULK_START', 'BULK_FIND')) = (bat_id IS NOT NULL)` — bulk 호출만 bulk 요청이 있다.
- CHECK `(call_knd_cd IN ('CREATE', 'EXIST_FIND')) = (stck_no IS NOT NULL)` — 2단계 호출만 재고가 있다.
- CHECK `call_knd_cd NOT IN ('CREATE', 'EXIST_FIND') OR ntwk_cd IS NOT NULL` — 2단계는 네트워크가 꼭 있다.
- CHECK `(call_knd_cd IN ('BULK_FIND', 'EXIST_FIND')) = (ref_call_id IS NOT NULL)` — 조회만 앞 호출을 가리킨다.
- CHECK `call_knd_cd = 'CREATE' OR rslt_dvcd IS NULL` — 결과는 `CREATE`에만.
- CHECK `(rslt_dvcd IS NULL) = (rslt_dttm IS NULL)` — 결과와 시각은 함께.
- 부분 UNIQUE `(idmp_key) WHERE idmp_key IS NOT NULL` — 멱등 키 하나는 호출 하나에만.
- 부분 UNIQUE `(bat_id) WHERE call_knd_cd = 'BULK_START'` — bulk 요청 하나에 `BULK_START` 하나.
- 인덱스 `(stck_no, ntwk_cd, tkn_smbl, call_id)` — 대상의 마지막 호출. `(bat_id)`, `(ref_call_id)`.
- 권한: `rslt_dvcd`·`rslt_dttm`만 UPDATE, 한 번만(`WHERE rslt_dvcd IS NULL`).
- 쓰기·읽기 `bcm-scheduler`.

예(일부 — 호출 6·7은 102·103의 Base 지갑 `CREATE`로 `DONE`)

| call_id | call_knd_cd | stck_no | bat_id | ntwk_cd | tkn_smbl | ref_call_id | req_body | idmp_key | req_dttm | rslt_dvcd | rslt_dttm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `BULK_START` | NULL | 1 | NULL | NULL | NULL | `{"network":"EthereumSepolia","count":4,"name":"bcm-r1-evm-"}` | NULL | 2026-11-30 00:00Z | NULL | NULL |
| 2 | `BULK_START` | NULL | 2 | NULL | NULL | NULL | `{"network":"SolanaDevnet","count":4,"name":"bcm-r1-sol-"}` | NULL | 2026-11-30 00:00Z | NULL | NULL |
| 3 | `BULK_FIND` | NULL | 1 | NULL | NULL | 1 | (job 지갑 목록 조회) | NULL | 2026-11-30 00:01Z | NULL | NULL |
| 4 | `BULK_FIND` | NULL | 2 | NULL | NULL | 2 | (job 지갑 목록 조회) | NULL | 2026-11-30 00:01Z | NULL | NULL |
| 5 | `CREATE` | 101 | NULL | `BASE_SEPOLIA` | NULL | NULL | `{"network":"BaseSepolia","signingKey":{"id":"key-01kx1-s0101-e000000000000evm"}}` | NULL | 2026-11-30 00:02Z | `DONE` | 2026-11-30 00:02Z |
| 8 | `CREATE` | 104 | NULL | `BASE_SEPOLIA` | NULL | NULL | `{"network":"BaseSepolia","signingKey":{"id":"key-01kx1-s0104-e000000000000evm"}}` | NULL | 2026-11-30 00:02Z | `FAILED` | 2026-11-30 00:02Z |

이 표를 쓰는 규칙:

- 참조는 같은 대상만: `BULK_FIND`는 같은 job의 `BULK_START`, `EXIST_FIND`는 같은 (재고, 네트워크, 자산)의 `CREATE`. 앱이 넣기 전에 대조한다.
- 같은 요청 재전송(멱등 키를 쓰는 벤더)은 새 호출 행 없이 그 호출의 응답만 더한다.
- 결과 쓰기(3.2절): `DONE`은 자원 저장과 같은 트랜잭션. `FAILED`는 그 재고 행을 `FOR UPDATE`로 잠그고 `PENDING·READY → DISCARDED`(조건부)까지 함께 한다 — 한도 초과(응답 429)의 `FAILED`는 재고를 바꾸지 않는다(사용자 2026-12-02). 끝내 보내지 못한 '보내지 않음'의 `FAILED`(응답 기록 없음)도 재고를 바꾸지 않는다(3.1절, 사용자 2026-12-11). `ASSIGNED` 재고면 상태 그대로(3.3절). 재고 행을 잠갔을 때 이미 `DISCARDED` 재고면 자원을 저장하지 않고 `FAILED`로 닫는다(응답 기록·경보만, 3.5절 — 복원·재전송 대상 아님).
- `CREATE`는 대상((재고, 네트워크, 자산) — 네트워크 지갑은 자산 NULL)마다 한 lease 동안 하나다. 그 대상 자원이 아직 없고 이번 lease 동안 그 대상에 아직 보내지 않았으면 보낸다 — 처음 만들기와 `ASSIGNED` 재고 backfill의 다시 만들기(3.3절) 모두. 앞서 lease를 잡았을 때 결과 없는 call 기록은 이번 실행이 먼저 닫고(3.2절), `FAILED`로 닫았고 재고가 `ASSIGNED` 재고이며 대상 자원이 여전히 없을 때만 같은 실행에서 새 `CREATE` 하나를 보낸다(저장된 응답이 429면 보내지 않고 대기 — 3.2절). `PENDING`·`READY` 재고는 실패하면 버리므로 다시 만들지 않는다 — 한도 초과(429)·끝내 보내지 못한 '보내지 않음'으로 `FAILED`가 된 대상은 예외로, (429는 대기 뒤) 다음 lease 때 그 재고가 그때 PENDING·READY·ASSIGNED이고 자원이 여전히 없으면 새 `CREATE` 하나(3.2절).
- 목록 조회 규칙(job 결과 목록 `BULK_FIND`, '이미 있음' 뒤 조회 `EXIST_FIND` — 부작용 없는 읽기, 사용자 2026-12-03):
  - 한 lease 동안에 첫 페이지부터 마지막 페이지(다음 커서 없음)까지 한 번에 읽는다.
  - 중간에 429·오류·응답 없음·같은 커서가 다시 나오거나 lease 토큰을 잃으면 읽은 것을 버리고 아무것도 저장·판단하지 않는다. 실패 종류는 대기·경보만 정한다 — 429면 3.2절대로 lease만 바꾸고(now() + `Retry-After`, 모르면 60초) 남은 벤더 호출을 멈추고, 그 밖은 경보.
  - 다시 시작은 다음 lease 때(429면 대기 뒤) `BULK_FIND`는 첫 페이지부터, `EXIST_FIND`는 3.3절대로 만들기부터.
  - 끝까지 읽은 뒤에만 한 트랜잭션(채우기 lease 내 토큰 확인)에 호출 행 하나(요청 바이트는 첫 페이지 요청)와 페이지마다 응답 행을 넣고, 그 전체로 판단한다(이름 중복·누락 3.1절, 저장하는 조건 3.3절).
- bulk job 상태 조회(주기마다)는 기록하지 않고, 종결 상태의 결과·지갑 목록만 `BULK_FIND`로 남긴다(사용자 2026-11-27 추천대로).

`bcm_vndr_rsp_l`

목적: 받은 벤더 응답 원문. 한 행 = 응답 하나(호출 하나에 여럿일 수 있음).
이 표가 없으면: 결과 없는 call 기록을 저장된 응답으로 판단하지 못하고, lease를 잃은 실행자가 받은 job id를 이어 쓰지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `rsp_id` | `BIGINT` identity | NOT NULL | 응답 번호 — PK |
| `call_id` | `BIGINT` | NOT NULL | 호출 번호 — FK `bcm_vndr_call_l` |
| `http_status` | `INTEGER` | NOT NULL | 받은 응답의 상태(응답이 없으면 행 없음) |
| `rsp_body` | `BYTEA` | NULL | 받은 원문 |
| `lease_tkn` | `VARCHAR(64)` | NOT NULL | 받을 때의 채우기 lease 토큰 |
| `rcv_dttm` | `TIMESTAMPTZ` | NOT NULL | DB에 넣은 시각(UTC, DB가 찍음) |

- PK `rsp_id`
- 인덱스 `(call_id, rsp_id)`.
- 쌓기만 — INSERT·SELECT만(같은 요청 재전송·목록 페이지마다 응답 여럿).
- 쓰기·읽기 `bcm-scheduler`.

예

| rsp_id | call_id | http_status | rsp_body | lease_tkn | rcv_dttm |
|---|---|---|---|---|---|
| 1 | 1 | 200 | `{"id":"bwj-01kx1-g0001-e0000000000000j1","status":"Pending"}` | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:00Z |
| 2 | 2 | 200 | `{"id":"bwj-01kx1-g0001-s0000000000000j2","status":"Pending"}` | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:00Z |
| 3 | 3 | 200 | (EVM job 지갑 목록 — `bcm-r1-evm-0`~`bcm-r1-evm-3`의 키·지갑·주소) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:01Z |
| 4 | 4 | 200 | (Solana job 지갑 목록 — `bcm-r1-sol-0`~`bcm-r1-sol-3`의 키·지갑·주소) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:01Z |
| 5 | 5 | 200 | (Base 지갑 — id `wa-01kx1-s0101-e00000000000base`, 주소 `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c`) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:02Z |
| 8 | 8 | 500 | (오류 원문) | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:02Z |

### 5.8 public asset 목록 — `bcm_pblc_ast_m`

목적: DAW-CORE가 계정에 매핑할 수 있는 (네트워크, 자산). 한 행 = 조합 하나.
이 표가 없으면: backfill이 다 끝난 조합만 열어 주는 것을 지키지 못한다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(1) |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 — PK(2) |
| `open_dttm` | `TIMESTAMPTZ` | NOT NULL | public asset으로 올린 시각(UTC) |

- PK `(ntwk_cd, tkn_smbl)` — 조합 하나에 한 행.
- 자릿수·토큰 주소는 저장소 카탈로그 파일에서 읽는다(표에 없음).
- 넣기만 — INSERT·SELECT만(빼기는 나중).
- 쓰기 `bcm-scheduler`. 읽기 `bcm-scheduler`·`bcm-api`·`bcm-relay`.

예(첫 `READY` 재고가 생긴 00:02Z에 다섯 조합을 올림)

| ntwk_cd | tkn_smbl | open_dttm |
|---|---|---|
| `ETHEREUM_SEPOLIA` | `USDC` | 2026-11-30 00:02Z |
| `ETHEREUM_SEPOLIA` | `KRWK` | 2026-11-30 00:02Z |
| `BASE_SEPOLIA` | `USDC` | 2026-11-30 00:02Z |
| `BASE_SEPOLIA` | `KRWK` | 2026-11-30 00:02Z |
| `SOLANA_DEVNET` | `USDC` | 2026-11-30 00:02Z |

이 표를 쓰는 규칙:

- 올리기(사용자 2026-11-27 확정 — 표 + scheduler 자동): `bcm-scheduler`가 backfill을 마친 실행 안에서(끊긴 실행 — 만료 1분 전 경계·429 — 은 backfill 없이, 내 토큰일 때 이미 커밋된 자원으로 — 3.1절), 설정 composition에 있고 이 표에 없는 조합마다 두 조건을 확인하고 `INSERT … ON CONFLICT DO NOTHING`: ① `READY`·`ASSIGNED` 재고 중 그 조합 자산 자원이 없는 것이 없음, ② 그 조합 자산 자원이 있는 `READY`·`ASSIGNED` 재고가 하나 이상 있음. 처음 배포는 첫 재고가 `READY` 재고가 된 뒤에야 올라간다(②).

### 5.9 계정 주소 — `bcm_acnt_addr_m` (사용자 2026-12-01), 계정 매핑 — `bcm_acnt_ast_m`·매핑 이력 — `bcm_acnt_ast_l` (사용자 2026-12-08)

목적: 계정이 가진 주소. 한 행 = 계정 하나의 네트워크 하나(주소 하나).
이 표가 없으면: 발급 응답·입금 계정 귀속·송금 출발 주소가 계정의 주소를 찾을 곳이 없다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `acnt_id` | `VARCHAR(64)` | NOT NULL | 계정 id — PK(1), FK `bcm_acnt_m` |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(2) |
| `wllt_addr` | `VARCHAR(128)` | NOT NULL | 계정 주소 — 정규형(EVM 소문자) |
| `stck_no` | `BIGINT` | NOT NULL | 출처 재고 — 서명할 vault·키를 찾는 길 |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC, 연결 또는 backfill) |

- PK `(acnt_id, ntwk_cd)` — 계정 하나에 네트워크마다 주소 하나.
- UNIQUE `(ntwk_cd, wllt_addr)` — 네트워크 주소 하나는 계정 하나에만(입금 주소 찾기도 이 인덱스).
- FK `(stck_no, ntwk_cd, wllt_addr)` → `bcm_ntwk_rsrc_m` — 출처 재고의 그 주소와 같아야 한다. 인덱스 `(stck_no)`.
- CHECK `wllt_addr !~ '\s'` — 주소에 공백 없음.
- 쌓기만 — INSERT·SELECT만(주소는 바뀌지 않음).
- 쓰기 `bcm-api`·`bcm-scheduler`. 읽기 `bcm-api`·`bcm-scheduler`·`bcm-relay`·`bcm-executor`.

예(재고 101은 고객 계정, 102는 옴니버스 계정 — 5.2·5.5절과 이어짐)

| acnt_id | ntwk_cd | wllt_addr | stck_no | frst_reg_dttm |
|---|---|---|---|---|
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 101 | 2026-11-30 01:00Z |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c` | 101 | 2026-11-30 01:00Z |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe` | 101 | 2026-11-30 01:00Z |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 102 | 2026-11-30 01:30Z |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b` | 102 | 2026-11-30 01:30Z |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ` | 102 | 2026-11-30 01:30Z |

- 운영 자금 계정(`acc_01k71v6ct0fh6sn2sz5regrjtt`)은 아직 발급하지 않아 행이 없다. 발급 응답은 `MAPPED`인 계정 매핑(아래 `bcm_acnt_ast_m`)마다 그 네트워크의 주소를 붙인 줄이다 — 아래 예에서 고객 계정은 세 줄(Base KRWK는 `UNMAPPED`라 빠짐), 옴니버스 계정은 네 줄(Ethereum KRWK는 `UNMAPPED`라 빠짐).
- 은행 계정 주소 발급 표(`bcm_addr_isu_m`)는 2026-11-30에 뺐다(5.13절).

이 표를 쓰는 규칙:

- 잠금: backfill은 재고 행을 잠근 뒤 이 표에 넣는다. FK 확인이 계정 행에 KEY SHARE 잠금을 걸어 같은 계정의 발급 트랜잭션(계정 행 `FOR UPDATE`)이 끝나길 기다린다. 이미 연결된 계정의 발급은 재고 행을 잠그지 않아 서로 기다리지 않는다.
- 서명 경로(`bcm-executor`): 출발 (계정, 네트워크) → 이 표의 `stck_no` → vault·키 자원(5.4절)·네트워크 자원(5.5절). 벤더마다 쓰는 값은 벤더별 차이 2.10절.

`bcm_acnt_ast_m` — 계정 매핑

목적: 계정마다 DAW-CORE가 요청한 (네트워크, 자산)과 지금 매핑됐는지. 한 행 = 계정 하나의 조합 하나.
이 표가 없으면: 계정마다 다른 자산을 열 수 없다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `acnt_id` | `VARCHAR(64)` | NOT NULL | 계정 id — PK(1), FK `bcm_acnt_addr_m` |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 — PK(2), FK `bcm_acnt_addr_m` |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 — PK(3) |
| `map_stcd` | `VARCHAR(64)` | NOT NULL | 매핑 상태 — 아래 표, 앱이 검사(DB CHECK 없음) |

매핑 상태(`map_stcd`):

| 값 | 뜻 |
|---|---|
| `MAPPED` | 지금 매핑됨 |
| `UNMAPPED` | 뺐음(행은 남김) |

- PK `(acnt_id, ntwk_cd, tkn_smbl)` — 계정 하나에 조합마다 한 행.
- FK `(acnt_id, ntwk_cd)` → `bcm_acnt_addr_m` — 계정 주소가 있는 네트워크만 매핑.
- public asset 목록과는 FK가 없다.
- 행을 지우지 않는다 — 빼기는 `UNMAPPED`로.
- 더하기·빼기는 계정 행 잠금 아래, 바뀐 행만 같은 문장으로 이력에 한 줄.
- 권한: `bcm-api`에 INSERT·SELECT·`map_stcd` UPDATE(DELETE 없음), `bcm-relay`에 SELECT만.
- 쓰기 `bcm-api`. 읽기 `bcm-api`·`bcm-relay`.

예(고객 계정은 네 조합 가운데 Base KRWK를 뺐고 Ethereum KRWK는 매핑하지 않아 행이 없음, 옴니버스 계정은 다섯 조합 가운데 Ethereum KRWK를 뺌 — 위 계정 주소 예, 아래 이력 예와 이어짐)

| acnt_id | ntwk_cd | tkn_smbl | map_stcd |
|---|---|---|---|
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `USDC` | `MAPPED` |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `USDC` | `MAPPED` |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `KRWK` | `UNMAPPED` |
| `acc_01k71t2ysefh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `USDC` | `MAPPED` |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `USDC` | `MAPPED` |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `KRWK` | `UNMAPPED` |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `USDC` | `MAPPED` |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `KRWK` | `MAPPED` |
| `acc_01k71v4at0fh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `USDC` | `MAPPED` |

- 고객 계정 주소로 들어온 Ethereum KRWK 입금(행 없음)·Base KRWK 입금(`UNMAPPED`)과 옴니버스 계정 주소로 들어온 Ethereum KRWK 입금(`UNMAPPED`)은 매핑 밖 입금(기록·경보, 3.5절)이다.
- 고객 계정은 Ethereum KRWK를 발급으로 더할 수 있고 Base KRWK는 더할 수 없다(409).

이 표를 쓰는 규칙:

- `UNMAPPED` 행은 `MAPPED`로 돌아가지 않는다 — 발급은 없는 조합만 넣고(`ON CONFLICT DO NOTHING`), `map_stcd`를 바꾸는 문장은 빼기의 `MAPPED`→`UNMAPPED` 조건부 UPDATE 하나다. 발급의 409 판단은 계정 행 잠금 아래 요청 조합의 `UNMAPPED` 행을 읽어 정한다 — 같은 계정의 빼기·더하기는 계정 행 잠금으로 하나씩 처리된다.
- "지금 매핑"을 읽는 곳(발급 응답·주소 조회·매핑 빼기 응답·입금 판단·송금 접수·출금 Pool 고르기)은 모두 `map_stcd = 'MAPPED'` 조건으로 읽는다. 부분 인덱스는 두지 않는다 — 읽기는 PK 왼쪽 `(acnt_id, …)`로 계정마다다.

`bcm_acnt_ast_l` — 매핑 이력(관리용)

목적: 계정 매핑의 더하기·빼기마다 한 줄 쌓는 관리용 기록. 한 행 = 매핑 바뀜 하나. 서비스는 읽지 않는다.
이 표가 없으면: 언제 매핑·해지됐는지 운영·대사·CORE 문의에 답할 수 없다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `hist_no` | `BIGINT` identity | NOT NULL | 이력 번호 — PK |
| `acnt_id` | `VARCHAR(64)` | NOT NULL | 계정 id — FK `bcm_acnt_m` |
| `ntwk_cd` | `VARCHAR(64)` | NOT NULL | 네트워크 코드 |
| `tkn_smbl` | `VARCHAR(32)` | NOT NULL | 자산 기호 |
| `act_cd` | `VARCHAR(64)` | NOT NULL | 동작 — 아래 표 |
| `req_id` | `VARCHAR(64)` | NOT NULL | 요청 번호(`X-Request-Id`, 참고 값) |
| `act_dttm` | `TIMESTAMPTZ` | NOT NULL | 바뀐 시각(UTC, 순서 판단에 쓰지 않음) |

동작(`act_cd`):

| 값 | 뜻 |
|---|---|
| `MAP` | 매핑 더함 |
| `UNMAP` | 매핑 뺌 |

- PK `hist_no`
- `act_cd`는 CHECK 없음 — 값은 두 문장의 상수뿐.
- 인덱스 `(acnt_id)` — FK.
- 같은 계정 안 순서는 `hist_no`로 본다.
- 실제로 바뀐 것만 쌓는다 — 계정 매핑 변경과 같은 문장.
- 쌓기만 — `bcm-api`에 INSERT만.
- 쓰기 `bcm-api`. 지금 읽는 앱은 없다(운영 조회는 나중).

예(위 계정 매핑 예까지 — 고객 계정 Base KRWK가 매핑 → 해지로 두 줄, 옴니버스 Ethereum KRWK 해지 한 줄)

| hist_no | acnt_id | ntwk_cd | tkn_smbl | act_cd | req_id | act_dttm |
|---|---|---|---|---|---|---|
| 1 | `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `KRWK` | `MAP` | `req-20261130-0001` | 2026-11-30 01:00Z |
| 2 | `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `USDC` | `MAP` | `req-20261130-0001` | 2026-11-30 01:00Z |
| 3 | `acc_01k71t2ysefh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `USDC` | `MAP` | `req-20261130-0001` | 2026-11-30 01:00Z |
| 4 | `acc_01k71t2ysefh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `USDC` | `MAP` | `req-20261130-0001` | 2026-11-30 01:00Z |
| 5 | `acc_01k71v4at0fh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `KRWK` | `MAP` | `req-20261130-0002` | 2026-11-30 01:30Z |
| 6 | `acc_01k71v4at0fh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `USDC` | `MAP` | `req-20261130-0002` | 2026-11-30 01:30Z |
| 7 | `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `KRWK` | `MAP` | `req-20261130-0002` | 2026-11-30 01:30Z |
| 8 | `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `USDC` | `MAP` | `req-20261130-0002` | 2026-11-30 01:30Z |
| 9 | `acc_01k71v4at0fh6sn2sz5regrjtt` | `SOLANA_DEVNET` | `USDC` | `MAP` | `req-20261130-0002` | 2026-11-30 01:30Z |
| 10 | `acc_01k71t2ysefh6sn2sz5regrjtt` | `BASE_SEPOLIA` | `KRWK` | `UNMAP` | `req-20261201-0001` | 2026-12-01 09:00Z |
| 11 | `acc_01k71v4at0fh6sn2sz5regrjtt` | `ETHEREUM_SEPOLIA` | `KRWK` | `UNMAP` | `req-20261203-0001` | 2026-12-03 08:00Z |

이 표를 쓰는 규칙:

- 요청 본문·멱등 키는 두지 않는다 — 주소 발급·빼기 요청에 멱등 키가 없다.
- 서비스 표나 이력 표 하나만 따로 고치지 않는다(수기 정정 포함).
- `req_id`는 그 요청의 `X-Request-Id`(CORE가 보낸 값, 없으면 BCM이 만든 UUID — 응답 `meta.requestId`와 같음)이고 유일하지 않다. `act_dttm`은 그 트랜잭션의 now()다.

### 5.10 연결 환경·채우기 lease — `bcm_prvd_bndg_m` (common)

목적: 이 DB가 붙은 벤더 연결 환경과 채우기 lease. 행은 하나뿐(배포 하나에 벤더 하나).
이 표가 없으면: 다른 환경 설정으로 떠 다른 테넌트에 재고를 만들 수 있고, scheduler 둘이 같은 bulk를 보낼 수 있다.

| 칼럼 | 타입 | NULL | 뜻 |
|---|---|---|---|
| `bndg_no` | `SMALLINT` | NOT NULL | 연결 환경 번호(늘 1) — PK |
| `prvd_cd` | `VARCHAR(64)` | NOT NULL | provider — `dfns`·`fireblocks`·`local`(개발 전용) |
| `api_env` | `VARCHAR(256)` | NOT NULL | API 환경 |
| `vndr_tnnt_id` | `VARCHAR(128)` | NOT NULL | 벤더가 준 테넌트 id — 설정으로 넣음 |
| `ntwk_mode_cd` | `VARCHAR(64)` | NOT NULL | `testnet`·`mainnet` |
| `frst_reg_dttm` | `TIMESTAMPTZ` | NOT NULL | 처음 기록 시각(UTC) |
| `lease_tkn` | `VARCHAR(64)` | NULL | 채우기 lease 소유자의 토큰 |
| `lease_expr_dttm` | `TIMESTAMPTZ` | NULL | lease 만료 시각(UTC, 잡은 때 + 5분) |

- PK `bndg_no`
- CHECK `bndg_no = 1` — 행은 하나뿐.
- CHECK `(lease_tkn IS NULL) = (lease_expr_dttm IS NULL)` — 토큰과 만료 시각은 함께.
- 네 값(provider·API 환경·테넌트·네트워크 모드)은 바꾸지 않는다. 권한: `bcm-scheduler`에 lease 두 칼럼만 UPDATE, `bcm-executor`는 SELECT만, DELETE 없음.
- lease 잡기·놓기는 조건부 UPDATE, 결과 반영은 이 행을 `FOR UPDATE`로 잠가 토큰 확인.
- 쓰기·읽기 `bcm-api`·`bcm-scheduler`(기동 때), 읽기 `bcm-executor`(기동 때 provider·API 환경 대조, 행이 없으면 뜨지 않음 — 사용자 2026-12-12), lease는 `bcm-scheduler`.

예(행은 하나뿐 — lease를 잡은 동안, 해제 뒤에는 lease 두 칼럼이 NULL)

| bndg_no | prvd_cd | api_env | vndr_tnnt_id | ntwk_mode_cd | frst_reg_dttm | lease_tkn | lease_expr_dttm |
|---|---|---|---|---|---|---|---|
| 1 | `dfns` | `https://dfns-api.onprem.example` | `or-01kx0-test0-e00000000000test` | `testnet` | 2026-11-29 23:00Z | `7f3c2a10-0000-4000-8000-000000000001` | 2026-11-30 00:05Z |

이 표를 쓰는 규칙:

- `prvd_cd = local`이고 `ntwk_mode_cd = mainnet`이면 이 행을 처음 기록하기 전에 기동 거절(common.md 1절).
- DB 하나에 행 하나(배포 하나에 벤더 하나라 채우기 lease도 하나). 기동 때 `INSERT … (1, …) ON CONFLICT DO NOTHING` 뒤 그 행을 다시 읽어 provider를 포함한 네 값을 설정과 대조한다(동시에 처음 뜬 앱도 남은 한 행과 대조).
- 로컬 벤더는 다시 올릴 때마다 새 인스턴스 id를 준다. 순서: BCM 앱을 모두 멈춤 → 새 id를 설정의 테넌트 id 값으로(기동 때 `vndr_tnnt_id`와 대조) → 띄우면 위 대조에서 기동 거절 → 개발 DB를 비우고 띄운다(사용자 2026-12-03).
- lease 잡기: `UPDATE … SET lease_tkn = 새 토큰, lease_expr_dttm = … WHERE bndg_no = 1 AND (lease_tkn IS NULL OR lease_expr_dttm < now())`, 1행이면 잡음.
- 라운드·호출 기록 만들기와 결과 반영 트랜잭션은 첫 문장으로 `SELECT … FROM bcm_prvd_bndg_m WHERE bndg_no = 1 AND lease_tkn = 내 토큰 FOR UPDATE`를 한다. 1행이면 커밋까지 행이 잠겨 새 실행자의 lease 잡기 UPDATE가 기다린다. 0행이면 되돌린다(이미 커밋한 호출 행이 있으면 응답 기록만 따로 남김 — 목록 조회는 전부 버림, 5.7절).
- 해제: `UPDATE … SET lease_tkn = NULL, lease_expr_dttm = NULL WHERE bndg_no = 1 AND lease_tkn = 내 토큰`.
- 만료 1분 전부터는 새 벤더 호출을 시작하지 않고, 진행 중 호출을 반영하고 ③ 마무리의 `READY`로 바꾸기·public asset으로 올리기를 한 뒤 위 해제로 끝낸다(3.1절, 사용자 2026-12-03·12-08). 벤더 호출 timeout는 1분 미만이다(기동 검사).
- 한도 초과(429, 3.2절)로 멈출 때는 해제하지 않고 `UPDATE … SET lease_expr_dttm = now() + Retry-After(모르면 60초, 1시간 상한) WHERE bndg_no = 1 AND lease_tkn = 내 토큰`을 한다 — 429를 직접 받은 모든 경우(1·2단계·backfill·조회)에 같다. 호출 행이 있으면 그 응답 기록과, `CREATE`면 `FAILED`와도 한 트랜잭션이다(결과 칸은 `CREATE`에만, 5.7절). 인증 단계 429('보내지 않음', 3.1절)는 응답 기록 없이 `CREATE`면 `FAILED`와 만료 쓰기를 한 트랜잭션에서 한다. 그 시각까지 어느 scheduler도 lease를 잡지 않는다(사용자 2026-12-02). 멈춘 뒤에도 ③ 마무리의 `READY`로 바꾸기·public asset으로 올리기는 내 토큰으로 한다(3.1절, 사용자 2026-12-08).

### 5.11 보류·수동 처리와 푸는 방법

API로 열지 BCM 안 도구로 둘지는 정하지 않는다(사용자 2026-11-27). 아래는 무엇을 확인하고 어떤 행이 어떻게 바뀌는지만. 푸는 방법은 재고 버리기와 job id 넣기 둘뿐이다. 운영자 처리를 기다리는 `PENDING` 재고가 남아 있는 동안은 새 라운드(이어 채우기 포함)를 넣지 않는다(3.1절).

| 멈춤 | 확인할 것 | 푸는 방법(바뀌는 행) |
|---|---|---|
| bulk 시작 응답 유실(job의 `BULK_START` 행이 있는데 `vndr_job_id` 없음, 그 응답 기록에도 job id 없음 — 응답 기록에 있으면 scheduler가 자동으로 복원, `BULK_START` 행이 없으면 아직 안 보낸 것이라 3.1절 정상 흐름대로 첫 전송. 같은 요청 재전송이 되는 벤더는 그 기한이 지난 뒤에만 이 줄(기한 안에는 scheduler가 다시 보냄) — 3.1절, 벤더별 차이 2.3절) | 벤더에 그 job(이름 접두어)의 자원이 생겼는지 — 재전송이 안 되는 벤더에서 그 `call_id`로 `alert=VENDOR_NOT_SENT` 경보가 났고 그 뒤 다시 보낸 적이 없으면 보내지 않은 것이 확실(3.1절 '보내지 않음', 사용자 2026-12-11) | job id를 확인했으면 넣기: `bcm_stck_bat_m.vndr_job_id`(`WHERE vndr_job_id IS NULL`) → 다음 주기에 이어받음. 안 생겼거나 job id를 확인하지 못하면 그 job의 재고를 `PENDING→DISCARDED`(뒤에 생긴 자원은 연결하지 않음 — 벤더 자원은 지우지 않음) |
| 벤더 job이 정상 완료가 아님(실패·부분 완료·승인 대기 등 — 벤더별 차이 2.3절) | 벤더 콘솔의 job 상태·승인, 남은 재고 번호의 자원이 없는지 | 이어질 수 있으면(승인 등) 자동으로 이어짐. 끝내 못 맞춘 재고는 `PENDING→DISCARDED` |
| bulk 결과 주소가 다른 재고 주소와 겹침(그 재고만 `PENDING` 재고, 5.5절) | 두 재고의 벤더 자원과 주소 | 그 재고 `PENDING→DISCARDED` |
| job 결과 목록을 한 lease 동안에 끝까지 읽지 못함(lease 만료 1분 전 규칙으로 같은 job에서 반복, 3.1절 — 결과가 목록인 벤더, 벤더별 차이 2.2절) | 경보로 페이지 수·응답 시간 | 먼저 줄인 라운드 최대 수를 scheduler에 적용한 뒤 그 job의 `PENDING` 재고를 `PENDING→DISCARDED`(벤더 자원은 지우지 않음) — 다음 채우기(기준 이하이거나 이어 채우기 — 3.1절)가 줄인 크기로 새 라운드를 만든다 |
| job은 정상 완료인데 이름으로 못 맞춘 재고 | scheduler가 그 job 결과 전체(벤더별 차이 2.2절)를 대조했는지 | 맞춘 재고는 scheduler가 반영한다. 운영자가 바꿀 수 있는 것은 끝내 못 맞춘 `PENDING` 재고의 `PENDING→DISCARDED`뿐(자원을 손으로 저장하지 않음) |
| 벤더 한도 초과(429) — 2단계·backfill·조회·bulk job 조회(3.1·3.2절). job id 없는 bulk 시작의 429는 이 줄이 아니다 — 위 'bulk 시작 응답 유실' 줄 | 경보만(계속 나면 한도·라운드 최대 수·확인 간격 설정) | scheduler가 재고를 버리지 않고 대기(lease 만료 = now() + `Retry-After`, 모르면 60초) 뒤 다음 lease 때 이어 간다 — `CREATE`의 429는 새 생성 요청, 목록 조회는 5.7절대로 다시 시작(`BULK_FIND` 첫 페이지부터, `EXIST_FIND` 만들기부터). 사람이 바꿀 행 없음 |
| 2단계 `FAILED`(거절·결과 모름·응답 없음·주소 이상 — 한도 초과 429 제외, 위 줄) — `PENDING`·`READY` 재고 | 경보만(원인 확인) | scheduler가 같은 트랜잭션에서 그 재고를 `PENDING·READY→DISCARDED`(3.2절). 다음 채우기가 새 재고를 만든다. 사람이 바꿀 행 없음 |
| 같은 경우 — `ASSIGNED` 재고 backfill 중 | 없음(계속 실패하면 경보만) | scheduler가 다음 lease 때 그 조합만 새 요청으로 다시 만들고, '이미 있음' 거절이면 한 번 조회해 딱 하나·주소 같음일 때 저장한다(3.3절). 그동안 그 조합은 public asset으로 오르지 않는다(5.8절 ①). 사람 처리 없음 |
| backfill 응답이 `DISCARDED` 재고로 옴 | 없음(응답 기록·경보만) | 할 일 없음 |
| `EXIST_FIND` 목록을 한 lease 동안 끝까지 읽지 못함(lease 만료 1분 전 규칙, 3.1절 — 목록이 재고 하나보다 큰 벤더, 벤더별 차이 2.6절) | 경보만(읽은 페이지 수 실음) | 풀 방법 없음 — 다음 lease 때 만들기부터 되풀이. 그동안 그 조합은 public asset으로 오르지 않는다. 계속되면 조회 방법을 다시 정한다 |
| backfill 중 계정 주소 INSERT가 깨짐(충돌·그 재고를 출처로 가진 계정이 하나가 아님, 3.5절 — 정상 경로에는 없음) | 경보(`FILL_ERROR`, 그 실행이 거기서 끝남) | 풀 방법 없음 — lease마다 되풀이되고 backfill 순서에서 그 뒤 재고·조합도 처리되지 않는다. 계정 주소 행의 원인을 확인한다(운영 설계 때) |
| backfill할 네트워크의 키가 재고에 없음(3.5절) | 경보만(실행 한 번에 네트워크마다 한 줄, 재고 수 실음) | 풀 방법 없음 — 새 키 만들기(5.14절)를 설계할 때. 그동안 그 조합은 public asset으로 오르지 않는다 |
| 연결 전 재고 주소(PENDING·READY·DISCARDED)로 들어온 입금 — 자산·public asset 목록과 상관없이(3.6절) | 경보(폐기할 때·이미 `DISCARDED` 재고 주소 입금 때, 3.6절). 입금 관찰 기록은 입금 설계, 처리 방법은 나중(운영 설계) | 재고는 relay가 자동으로 `PENDING·READY→DISCARDED`(이미 `ASSIGNED` 재고면 계정 주소로 deposit.md 3.2절 표를 처음부터). 풀 것 없음 — 다시 연결하지 않음 |
| 연결할 `READY` 재고 없음(503) | 채우기·backfill 진행·위 멈춤들 | 채우기나 backfill이 끝나면 저절로 풀림 |

- `DISCARDED` 재고의 벤더 자원은 지우지 않는다(BCM은 지갑을 지우지 않음). `DISCARDED` 재고는 다시 연결하지 않으므로 그 주소가 계정에 붙지 않는다.
- 버리기·job id 넣기는 조건부 UPDATE라 바뀐 행이 0이면 아무것도 하지 않는다.
- bulk 시작 응답 유실 줄의 job id 넣기와 그 job의 재고 버리기는 같은 트랜잭션에서 job 행(`bcm_stck_bat_m`)을 먼저 잠근 뒤(`SELECT … FOR UPDATE`) 결정한다. 버리기 전에 `vndr_job_id`와 그 `BULK_START` 호출의 응답 기록에 job id가 없음을 다시 확인하고, 넣기 전에 그 job에 `PENDING` 재고가 남았음을 확인한다. 재고 버리기의 운영자 기록은 지금 두지 않는다(사용자 2026-11-27 추천대로 — 경보·로그).

### 5.12 사용자 결정(2026-11-27·11-30·12-01·12-02·12-03·12-07·12-08·12-09·12-10·12-11)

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
11. 출금 주소의 마지막 배정 시각은 송금 표 설계에서 → 정함(사용자 2026-12-12): 출금 주소 배정 표 `bcm_addr_asgn_m`(transfer.md 10.7절).
12. Dfns HD 파생 경로는 Dfns HD 결정 때(마스터 키 id만 벤더 bulk 작업 표에).
13. 연결 전 재고(PENDING·READY) 주소로 들어온 입금은 자산·공개 목록과 상관없이 그 재고를 버리고 입금은 기록만(사용자 2026-11-30, 3.6절). 결정 목록 2절 줄을 고쳤다.
14. 2단계 복구 조회 없음(사용자 2026-11-30, 3.2·3.3절): 완료로 확인되지 않으면(한도 초과 429 제외 — 24번 · 끝내 보내지 못한 '보내지 않음' — 49번) 연결 전 재고는 버리고, 연결된 재고 보강은 다음 선점에서 새 요청으로 성공할 때까지 다시(계속 실패하면 경보만), 지갑이 둘 생기면 먼저 확인된 하나만 붙이고 나머지는 기록만. 결정 목록 2절 줄을 고쳤다.
15. 연결된 재고 보강의 '이미 있음' 뒤 조회(사용자 2026-11-30, 3.3절): Fireblocks 1026·Dfns '이미 있음' 400(벤더별 차이 2.5절)이면 그 선점에서 그 vault·키의 그 네트워크(자산) 지갑을 한 번 조회, 딱 하나이고 주소가 기존 주소와 같으면 붙임, 아니면 경보만·다음 선점에서 다시. 기다렸다 다시 묻기·만료 판단·사람 처리 없음. 호출 종류 `EXIST_FIND` 하나를 더함.
16. 자산 행에 Fireblocks asset id 칼럼 `vndr_ast_id`(Dfns NULL), 기동 때 환경별 자산 대응과 다른 행이 있으면 기동 거절(사용자 2026-11-30, 5.6절·common.md 1절).
17. 벤더 호출 결과는 호출 행 두 칼럼(`rslt_dvcd`·`rslt_dttm`)에 둔다 — 요청 칼럼은 바꾸지 않고 두 칼럼만 칼럼 권한으로 한 번 쓴다(`WHERE rslt_dvcd IS NULL`). 결과 표를 따로 두지 않는다(사용자 2026-11-30 '추천대로'). 결정 목록 8절 줄에 이 예외를 덧붙였다.
18. 채우기 lease는 연결 환경 행 두 칼럼(`lease_tkn`·`lease_expr_dttm`)에 둔다 — 연결 환경 다섯 값은 바꾸지 않고 두 칼럼만 `bcm-scheduler`에 UPDATE 권한. lease 표를 따로 두지 않는다(사용자 2026-11-30 '추천대로').
19. 계정 주소를 재고와 분리 — 네트워크 단위(사용자 2026-12-01 '추천대로 네트워크 단위로'). 계정 주소 표 `bcm_acnt_addr_m`(5.9절)을 더하고 재고 행의 `acnt_id`·`asgn_dttm`과 그 CHECK·부분 UNIQUE를 뺐다(바뀜 — 처음은 재고 행에 연결 칼럼). 재고는 벤더 자원과 상태만, 발급·입금·송금은 계정 주소를 본다. 상태 `ASSIGNED`는 남긴다. 계정 하나에 재고 하나는 계정 행 잠금 아래 앱 규칙으로 지킨다(3.4절).
20. 첫 배포 재고 구성 체인은 EVM(Ethereum·Base)과 Solana(사용자 2026-12-02): Ethereum·Base × USDC·KRWK, Solana × USDC(KRWK는 우리가 만든 ERC-20 테스트 토큰이라 Solana에 없음), USDT는 범위 밖. Tron·XRP Ledger는 나중(5.14절). 근거 정리 [chain-support-survey.md](../chain-support-survey.md).
21. Fireblocks 1단계 bulk 시작 응답을 잃고 첫 전송 뒤 24시간이 지나면 이름 조회로 맞추지 않는다 — Dfns와 같이 다시 보내지 않고 PENDING 그대로·경보, 운영자 처리(사용자 2026-12-02 '추천대로', 3.1절·5.11절). 24시간 안 같은 Idempotency-Key 재전송과 작업 Success 때 이름으로 재고 행을 맞추는 것은 그대로.
22. 발급이 연결할 READY 재고는 재고 번호(`stck_no`) 작은 것부터 고른다 — `ORDER BY stck_no … FOR UPDATE SKIP LOCKED LIMIT 1`(사용자 2026-12-02, 3.4절).
23. 보강(3.3·3.5절, ASSIGNED 재고 계정 주소 덧붙이기, 연결·보강 경합 시험)은 첫 배포 전에 만들고 테스트넷에서 시험(사용자 2026-12-02, 만드는 단계는 progress.md). 채우기·연결·발급과 공개 목록(첫 READY 뒤 올림)은 그 전에 만든다. 표 설계는 그대로.
24. 재고 채우기의 벤더 한도 초과(429)는 재고를 버리지 않는다(사용자 2026-12-02, 3.1·3.2절): `CREATE` 결과는 `FAILED`(값 둘 그대로)·재고 상태 그대로, 그 선점의 남은 벤더 호출을 멈추고 lease 만료를 지금 + `Retry-After`(모르면 60초)로 둔 뒤 대기 뒤 선점에서 그 재고가 지금 PENDING·READY·ASSIGNED이고 자원이 없으면 새 요청(Fireblocks 새 Idempotency-Key, 대기 중 DISCARDED면 보내지 않음). 목록 조회 부분은 26번으로 바뀜. 근거는 중복 방지 장치(FB-VAULT-03·DFNS-WALLET-07) — 다시 보내 '이미 있음'이면 지금 규칙대로 PENDING·READY 버림. bulk 시작은 새 요청을 만들지 않는다.
25. 연결 전 재고(PENDING·READY) 주소 입금으로 재고를 버릴 때 운영 경보를 남긴다. 이미 DISCARDED인 재고 주소에 또 들어온 입금도 경보한다(사용자 2026-12-02, 3.6절). CORE 이벤트는 없고, 폐기만 하고 처리는 운영 설계로 미룬 11-30 결정은 그대로다(알림만 더함). 칼럼 추가 없음.
26. 목록 조회(Dfns 작업 지갑 목록 `BULK_FIND`, '이미 있음' 뒤 조회 `EXIST_FIND`)는 부작용 없는 읽기라 이어 읽지 않고, 한 선점 안에서 첫 쪽부터 끝까지 한 번에 읽는다(사용자 2026-12-03, 24번의 목록 부분을 대신함, 5.7절). 중간에 실패하면 읽은 것을 버리고 다음 선점(429면 대기 뒤)에서 다시 시작한다 — `BULK_FIND`는 첫 쪽부터, `EXIST_FIND`는 만들기부터(3.3절). 끝까지 읽은 뒤에만 호출 행 하나와 쪽마다 응답 행을 넣고 판단한다.
27. 채우기 lease(선점 + 5분, 연장 없음)는 만료 1분 전부터 새 벤더 호출(bulk 시작·작업 조회·목록 조회·`CREATE`)을 시작하지 않고, 진행 중 호출 반영 뒤 일반 해제한다(사용자 2026-12-03, 3.1·5.10절 — 해제 전 ③ 마무리는 31번). 남은 일은 다음 주기 선점이 이어받는다. 넘겨받을 때 앞선 `CREATE`의 결과가 기록되기 전에 다음 실행자가 그 시도를 빈 시도로 처리하거나 같은 대상에 다시 보낼 가능성을 줄인다. 벤더 호출 시간 한도는 1분 미만(기동 검사). 429 대기는 따로(해제 안 함). 1분은 진행 중 호출을 끝낼 여유이고, 커밋·응답 기록 지연이나 멈춤으로 그보다 먼저 넘겨받으면 2단계 `CREATE`는 결과가 빈 시도 규칙(3.2절), bulk 시작은 3.1절 벤더별 규칙 그대로다.
28. 로컬 벤더는 세 번째 provider `local`(개발 전용, 별도 저장소, architecture.md 1절)이다(사용자 2026-12-03, 5.10절). 네트워크 코드는 테스트넷 코드·`ntwk_mode_cd` `testnet` 그대로, `local`이면서 `mainnet`이면 연결 환경을 처음 기록하기 전에 기동 거절. 다시 올리면 BCM 앱을 멈추고 새 인스턴스 id를 설정의 `tnnt_id`로 넣어 띄운다 — 기동 대조에서 거절되면 개발 DB를 비운다. 개발용 provider였던 `fake`를 대신한다. 칼럼·CHECK는 그대로.
29. 자산 자원(`bcm_ast_rsrc_m`)의 주소 칸 `wllt_addr`를 뺀다(사용자 2026-12-03, 5.6절 — 4번을 바꿈). 자산 자원은 그 재고에 그 (네트워크, 자산)이 준비됐다는 표시(+ Fireblocks `vndr_ast_id`)뿐이고 재고 주소는 네트워크 자원 한 곳이다. 함께 뺀 것: UNIQUE `(ntwk_cd, tkn_smbl, wllt_addr)`, 그 표의 공백 CHECK. Fireblocks 토큰 wallet 주소가 기본 주소와 다르면 완료 아님은 저장 없이 검사로 남긴다. `bcm_acnt_rsrc_m`의 이름은 '계정 자원'에서 'vault·키 자원'으로(물리 이름 그대로). 세 표(네트워크 자원·자산 자원·계정 주소)는 합치지 않는다.
30. 회차 칼럼 이름에서 `bat_`를 뗀다(사용자 2026-12-07, 이름만 — 뜻·규칙·제약 모양 그대로): `bat_grp_no` → `rnd_no`(회차 번호, 재고·벤더 bulk 작업 두 표), `bat_idx` → `rnd_seq`(회차 안 순번), 시퀀스 `bcm_stck_grp_sq` → `bcm_stck_rnd_sq`. `bat_`는 벤더 bulk 작업(`bat_id`·`bat_knd_cd`)에만 남는다. → 2026-12-09 시퀀스를 없앰(45번).
31. 선점이 끊겨도(만료 1분 전 경계·429) 벤더 호출이 없는 ③ 마무리의 완성 표시(PENDING→READY)와 서비스 올리기는 하고 끝낸다(사용자 2026-12-08, 3.1·5.8·5.10절). 보강은 하지 않는다(Dfns의 벤더 호출 없는 자산 행 넣기 포함), 올리기는 이미 커밋된 자원으로 두 조건을 검사한다. 만료 1분 전이면 그 뒤 일반 해제, 429면 해제하지 않음(27·24번 그대로). 칼럼 추가 없음.
32. 모자란 수 세기는 완성 재고(READY) 수만 센다 — 예외 없앰(사용자 2026-12-08, 3.1절). 넣은 뒤 구성에 더한 자산이 없는 재고는 같은 실행의 보강이 채운다(끊기면 다음 실행 — 31번). 발급 고르기(3.4절 — 서비스 중인 자산이 그 재고에 다 있는 완성 재고만)는 그대로. 칼럼 추가 없음.
33. 보강 순서: 완성 재고(READY)에 빠진 서비스 중인 자산을 먼저 채운다(발급을 막는 재고부터 — 재고 번호 작은 것부터 재고 하나씩 다 채움), 그다음 나머지(계정에 준 재고, 아직 서비스 전인 자산)(사용자 2026-12-08, 3.5절). 표·칼럼 추가 없음.
34. 연결 환경의 `dply_mdl_cd`(배포 모델)를 뺀다(사용자 2026-12-08, 5.10절) — 연결 환경 대조는 provider·API 환경·테넌트·네트워크 모드 네 값, 설정 `DFNS_DEPLOYMENT_MODEL`은 어댑터 설정으로만. 환경별 자산 근거 범위(배포 모델을 넣을지)는 그 설계 때 정한다(5.14절).
35. 벤더 bulk 작업 종류 `bat_knd_cd` 값(사용자 2026-12-08, 5.3절): `DFNS_EVM`·`DFNS_SOLANA`·`FIREBLOCKS_VAULT`·`LOCAL_EVM`·`LOCAL_SOLANA` — 대문자·밑줄(`call_knd_cd`와 같은 꼴), 앱 검사(DB CHECK에 묶지 않음). 로컬 값은 로컬 API 정본이 생기면 맞춘다.
36. 코드 값에서 벤더 이름을 뺀다(사용자 2026-12-08, 5.3·5.4절 — 35번의 값을 바꿈, 로컬 값은 Dfns와 같음) — 벤더는 재고 행(`bcm_stck_m.prvd_cd`, `rnd_no`·`stck_no`로 이어짐)과 연결 환경(`bcm_prvd_bndg_m`, 배포 하나에 벤더 하나)이 알려 준다. `bat_knd_cd`는 `EVM`·`SOLANA`(Dfns·로컬 벤더)·`VAULT`(Fireblocks), `rsrc_knd_cd`는 `EVM_KEY`·`SOLANA_KEY`(Dfns·로컬 벤더)·`VAULT`(Fireblocks). 값 목록은 벤더별 차이 2.10절.
37. 설정 stock composition이 0개면 벤더 종류와 상관없이(`local` 포함) 기동을 거절한다(사용자 2026-12-08, common.md 1절 — 전에는 실제 벤더만 적혀 있었음).
38. 계정별 (네트워크, 자산) 매핑(사용자 2026-12-08, 1.2·1.3·2.2·2.3·3.4·3.5·5.9절, 정리본 [bcm-restrictions-review.md](../bcm-restrictions-review.md) 8절): 발급 요청 본문 `assets` 필수(없거나 `{}`면 400), 매핑 더하기는 발급 API를 다시 부름·빼기는 새 API, 둘 다 DAW-CORE가 계정마다 요청한다. 설정 composition·public asset이 바뀌어도 BCM은 매핑을 바꾸지 않는다. 표 `bcm_acnt_ast_m` 하나를 더한다(5.9절 — 11-27·11-30에 뺀 발급 기록 표 자리). 은행 계정 용도별 자산도 같은 칸이다. 발급이 연결할 재고는 그대로다 — public asset이 다 있는 `READY` 재고(재고는 설정 composition 전부를 갖춘 한 가지 모양, 3.4절).
39. 계정 매핑을 서비스 표와 관리용 이력 표로 나눈다(사용자 2026-12-08, 5.9절 — 38번의 표 모양을 바꿈): 서비스 표 `bcm_acnt_ast_m`은 지금 매핑만(시각 칼럼 없음, 빼기는 DELETE — 서비스가 해지 시각을 쓰는 곳이 없음), 이력 표 `bcm_acnt_ast_l`은 실제로 바뀐 더하기·빼기마다 `MAP`·`UNMAP` 한 줄(요청 번호 `req_id`, INSERT만, 같은 문장으로 서비스 표와 함께). 입금 판단은 관찰한 때의 서비스 표만 본다.
40. 매핑 관련 확인 여섯(사용자 2026-12-08 '추천대로'): 잔고가 남은 조합도 매핑 빼기를 막지 않음(1.3절), 매핑 밖·매핑 전 입금은 관찰 기록 + 경보(보류 없음)와 매핑 뒤 처음 관찰한 입금은 입금(deposit.md 3.2절), 내부 이동 출발 매핑 거절에 `details.index`(transfer.md 2절), 이력 번호 이름 `hist_no`(전신 DDL), `req_id`는 둠. 두 표의 칼럼을 확정했다(5.9절).
41. 재고는 설정 composition 전체 세트를 미리 전부 만든다(사용자 2026-12-08). 계정이 요청한 자산의 wallet만 요청할 때 만드는 안은 발급·매핑 때 벤더 호출(새 네트워크 — DFNS-WALLET-07, Fireblocks 토큰 wallet — FB-VAULT-14)이 생겨 하지 않는다. 계정 하나 = 벤더 그릇(Fireblocks vault 하나 / Dfns 계열 키) 하나는 지금 설계 그대로. 쓰지 않을 wallet이 남는 비용은 받아들인다.
42. 계정 매핑 해지는 행을 지우지 않고 상태로 남긴다(사용자 2026-12-09, 5.9절 — 39번의 'DELETE'를 바꿈): `bcm_acnt_ast_m`에 `map_stcd`(`MAPPED`·`UNMAPPED`, 앱 검사), 더하기는 없는 조합만 넣기(48번에서 바뀜), 빼기는 `MAPPED`일 때만 `UNMAPPED`로, 실제로 바뀐 것만 이력 한 줄. "지금 매핑" 읽기는 모두 `MAPPED` 조건. 시각은 이력 표에만. 계정 해지(회원 탈퇴 등)는 새 상태·API 없이 CORE가 그 계정의 모든 조합을 빼는 것으로 하고, 재고·주소는 다른 계정에 다시 주지 않는다.
43. DB 세션 시간대는 UTC로 둔다(모든 앱의 연결 설정, 사용자 2026-12-09, 5절 머리). 모든 `…_dttm` 칼럼 뜻에 "(UTC)"를 단다.
44. 벤더가 준 id·참조 칼럼은 `vndr_`로 시작한다(사용자 2026-12-09, 5절 머리): `bcm_stck_bat_m.job_id` → `vndr_job_id`, `mstr_key_ref` → `vndr_mstr_key_ref`. BCM이 정해 벤더에 보내는 값에는 붙이지 않는다. 연결 환경 `tnnt_id` → `vndr_tnnt_id`(벤더가 정한 org·workspace·인스턴스 id — 설정으로 넣어도 벤더가 준 값).
45. 라운드 표 `bcm_stck_rnd_m`을 더한다(사용자 2026-12-09, 5.2절): 칼럼 `rnd_no`(identity PK)·`prvd_cd`·`frst_reg_dttm`. `bcm_stck_m.rnd_no`·`bcm_stck_bat_m.rnd_no`는 이 표를 가리키는 FK다(전에는 FK 없이 같은 번호로만 이어진 N:N). 이름 붙은 시퀀스 `bcm_stck_rnd_sq`는 없앤다 — 라운드 행 번호가 `rnd_no`다. 라운드 행 → 재고 행·stock composition → bulk 요청 행을 한 트랜잭션에 넣는다. 이름 접두어(`bcm-r{rnd_no}-`)·resume·takeover 규칙은 그대로.
46. lease 만료 뒤라도 takeover 전이면 내 토큰으로 하던 저장을 마칠 수 있다 — 지금 동작(토큰 확인·해제·429 대기의 만료 시각 쓰기가 토큰만 봄)을 글로 적음, 새 벤더 호출은 시작하지 않음(사용자 2026-12-09, 3.1·5.10절). 칼럼 추가 없음.
47. 한 라운드 크기를 설정 라운드 최대 수로 막는다(사용자 2026-12-09, 3.1절): 넣는 수 = min(목표 수 − `READY` 재고 수, 라운드 최대 수). 라운드 최대 수는 1 이상·벤더 bulk 한 번의 상한 이하(벗어나면 기동 거절, 목표 수는 1 이상만), 첫 값은 속도 측정 뒤(문서 값은 예). 직전 라운드의 재고 행 수가 라운드 최대 수 이상이고 `READY` 재고 수가 목표 수보다 적으면 기준과 상관없이 이어 채운다. 칼럼 추가 없음. 운영자 처리를 기다리는 `PENDING` 재고가 남으면 이어 채우기도 멈춰 `READY`가 목표보다 훨씬 적은 채로 멈출 수 있다(예: 목표 10,000·상한 500이면 약 2,500) — 받아들인다(사용자 2026-12-09). 경보가 울리고 운영자가 그 재고를 버리면 다시 채운다.
48. 계정에서 뺀 (네트워크, 자산)은 그 계정에 다시 더할 수 없다(사용자 2026-12-10, 1.2·1.3·2.2·5.9절 — 42번의 더하기 문장을 바꿈): 고객·은행 계정 모두. 발급 요청에 뺀 조합이 하나라도 있으면 409 `CONFLICT`(`MAPPING_REMOVED`, `indexes`)이고 요청 전체를 바꾸지 않는다. 처음 더하는 다른 조합은 그대로 된다. 조합을 모두 뺀 계정을 따로 구분하지 않는다. 발급의 저장은 `INSERT … ON CONFLICT DO NOTHING`. CORE 협의 전 계약 변경이다(daw-core-agreements.md).
49. 재고 채우기의 '보내지 않음'(provider가 보내지 않은 것이 확실 — 벤더 인증 단계에서 멈춤·보내기 전 시간 초과)은 같은 실행에서 같은 call 기록으로 한 번 더 보낸다(사용자 2026-12-11, 3.1절). 끝내 못 보내면 경보(`call_id` 실음)·남은 벤더 호출 멈춤 — `CREATE`는 결과 `FAILED`·재고 그대로로 닫아 다음 lease 때 새 요청, bulk 시작은 결과 없는 call 기록으로 남아 다음 실행이 3.1절 job id 없음 줄대로(재전송이 안 되는 벤더는 운영자 처리, 5.11절). 표에 '보내지 않음' 값을 더하지 않는다.
50. `ASSIGNED` 재고 backfill의 '이미 있음' 뒤 조회(3.3절)를 직접 시험 근거의 '이미 있음' 판정(벤더별 차이 2.5절)으로 시작하는 위험을 받아들인다(사용자 2026-12-11, 기록은 carry-decisions.md 9절). 판정이 틀려도 하는 일은 조회 한 번이고 못 찾으면 경보만이다.
51. '이미 있음' 뒤 조회는 '이미 있음' 본문이 지갑 id를 주는 벤더(Dfns)면 그 지갑 하나만 조회한다(사용자 2026-12-11, 벤더별 차이 2.6절) — 목록 전체를 읽지 않아 한 lease 안에 못 끝내는 일·목록 원문이 쌓이는 일이 없다. 지갑 id를 주지 않는 벤더는 목록 조회(5.7절).

새 네트워크·토큰을 더하는 순서 사실 확인(사용자 2026-11-30 — 정하지 않음): [account-stock-compare.md](account-stock-compare.md).

### 5.13 줄이기 앞뒤 비교 (사용자 2026-11-27 "표마다 이게 없으면 지금 무엇이 잘못되나")

| | 줄이기 전 | 줄인 뒤 |
|---|---|---|
| 표 수 | 16 | 15(2026-11-30 은행 계정 주소 발급 표를 빼 11, 2026-12-01 계정 주소 표를 더해 12, 2026-12-08 계정 매핑 표·매핑 이력 표를 더해 14, 2026-12-09 라운드 표를 더해 15) |
| 뺀 것 | | `bcm_vndr_rslv_l`(실패 풀기) — 풀기·다시 막기 장치 전체 |
| 합친 것 | | `bcm_vndr_rslt_l` → `bcm_vndr_call_l` 결과 두 칼럼 · `bcm_lease_m` → `bcm_prvd_bndg_m` lease 두 칼럼 · `bcm_stck_bat_l` → `bcm_stck_m.rnd_no`·`rnd_seq` |

표마다:

| 표 | 남김·합침·뺌 | 한 줄 이유 |
|---|---|---|
| `bcm_acnt_m` | 남김 | 계정 멱등·404 |
| `bcm_stck_m` | 남김(+회차 두 칼럼, 연결 칼럼 `acnt_id`·`asgn_dttm` 뺌 2026-12-01) | 재고 상태 — 발급할 READY 고르기, 재고 하나는 한 번만 연결(`READY → ASSIGNED`), 연결 전 입금 판단 |
| `bcm_acnt_addr_m` | 더함(2026-12-01) | 계정이 가진 주소(네트워크마다 하나) — 발급 응답·입금 귀속·송금 출발 주소, 주소가 두 계정에 붙지 않게 |
| `bcm_acnt_ast_m` | 더함(2026-12-08) | 계정마다 DAW-CORE가 요청한 (네트워크, 자산) — 발급 응답·주소 조회·매핑 밖 입금·송금 접수 |
| `bcm_acnt_ast_l` | 더함(2026-12-08) | 매핑·해지 이력(관리용) — 운영·대사·CORE 문의 |
| `bcm_stck_cmps_l` | 남김 | 사용자 결정 2(3절대로) |
| `bcm_stck_rnd_m` | 더함(2026-12-09) | 라운드 번호를 내주고 재고·bulk 요청이 FK로 가리킴 — `bcm_stck_bat_l` 합침 때 뺀 것과 다름: 연결표가 아니라 라운드 자체(5.12절 45번) |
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
| `bcm_addr_isu_m` | 뺌(2026-11-30) | 은행 계정 발급이 고객과 같은 방식(목록 전부 자동)이 되어 발급 기록이 필요 없다 — 2026-12-08 계정 매핑 표(`bcm_acnt_ast_m`)가 그 자리를 대신함 |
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

- 설정 composition에서 조합 빼기·public asset 목록에서 내리기(3.5절).
- 운영 화면용 재고 조회(상태별 수, 멈춘 재고 목록) — 대시보드 조회 API를 정할 때(사용자 2026-11-27).
- 벤더 응답 원문 보관 기간·지우기 — 운영 전에 DBA와(송금 벤더 응답도 같음 — transfer.md 10.10절 결정 7).
- 파티셔닝 — 1억 행이 넘는 표가 생기면.
- 집금(sweep) 설계 때 모을 곳(옴니버스 계정)을 어떻게 정할지 — 옴니버스가 여럿일 수 있다(사용자 2026-11-30).
- Tron(USDT)·XRP Ledger를 설정 composition에 더하기 — 조사 [chain-support-survey.md](../chain-support-survey.md)(사용자 2026-12-02).
- Dfns 온프렘 HSM에서 Solana bulk(HD, Ed25519 hardened 전용) 동작 확인 — 온프렘 시험 때, 안 되면 Solana 지갑을 하나씩 만드는 경로([chain-support-survey.md](../chain-support-survey.md))(사용자 2026-12-02).
- 이미 쓰는 재고에 키가 다른 체인을 더할 때(Dfns 새 키 만들기) — 지금 backfill(3.5절)은 기존 키로 지갑만 더한다(사용자 2026-12-02).
- 재고가 아닌 출처의 계정 주소(Dfns HD 파생·AA 등) — 계정 주소 표의 출처 칸(지금 `stck_no` NOT NULL)을 그때 정한다(사용자 2026-12-01).
- 매핑 전 입금 처리 — DAW-CORE 요청으로, DAW-CORE가 그 입금을 아는 조회 경로 포함, 설계는 나중(첫 배포 전에 필요한지 사용자 확인 — 사용자 2026-12-08).
- 온체인 대사에서 매핑 전 입금이 관찰 기록으로 설명되게(사용자 2026-12-08).
- 입금 판단에 매핑 시각 기준이 필요해지면 매핑 이력(`bcm_acnt_ast_l`)으로 한다 — 지금은 관찰한 때의 계정 매핑만 본다. 이력의 순서는 `hist_no`로 본다(사용자 2026-12-08).
- 매핑 빼기 뒤 그 조합에 남은 잔고·빼기 뒤에 확정된 입금의 잔고를 꺼내는 방법 — 사용자 확인(뺀 조합은 다시 더할 수 없고 내부 이동 출발도 안 됨, 사용자 2026-12-10).
- 매핑 이력 운영 조회 API와 조합별 조회 인덱스 — 운영 설계 때(사용자 2026-12-08).
- 라운드 표의 다른 칼럼(넣은 재고 수·끝난 시각 등) — 필요해지면(사용자 2026-12-09).
- public asset 목록에서 내린 조합의 매핑이 발급 응답·주소 조회에 나오는지 — 지금 약속은 "응답에서 빠짐"(openapi), 목록에서 내리기 설계 때 다시 본다(사용자 2026-12-08).
- 은행 계정 목록(`GET /admin/accounts`)의 부분 인덱스(`acnt_typ_cd = 'BANK'`) — 은행 계정이 많아져 목록이 느려지면(사용자 2026-12-11).
- 환경별 자산 근거 범위를 설계할 때 Dfns 배포 모델(AWS-Native·Baseline)을 범위에 넣을지 — 넣으면 어댑터 설정 `DFNS_DEPLOYMENT_MODEL`과 대조(5.12절 34번).

### 5.15 CORE와 맞춰 본 것 (DAW-CORE 테이블 관계도 `docs/vendor/bcm.html`, 2026-11-06 저장본 — 지금과 다를 수 있음, 칼럼 글과 그림 스크립트 안의 표 설명을 봄)

CORE 계약을 바꾸지 않았다. 아래는 맞춰 본 결과와 CORE와 이야기할 것의 목록이다.

- 칼럼 이름을 CORE에 맞춤(사용자 2026-11-30): `reg_dttm`→`frst_reg_dttm`, `isu_dttm`→`iss_dttm`, `addr`→`wllt_addr`(`bcm_ntwk_rsrc_m`), `call_dttm`→`req_dttm`, `rslt_cd`→`rslt_dvcd`.

| CORE 표 | BCM 쪽 | 맞춰 본 것 |
|---|---|---|
| `daw_cst_m`(`cst_id` 시퀀스, `cstno` 계정계 고객번호) | `bcm_acnt_m.ext_acnt_id` | `externalAccountId` 설명의 예가 "CORE의 고객 번호"라 `cstno`가 들어올 자리로 맞는다. CORE가 `cst_id`·`cstno` 중 무엇을 보낼지는 CORE가 정한다. BCM `accountId`를 담을 칼럼이 CORE 고객 표에 보이지 않는다 — 주소 발급·조회 경로에 `accountId`가 필요하다(목록 1) |
| `daw_cust_dpst_addr_m`(`cstno`·`blkc_ntwk_dvcd`·`dpst_addr`·`addr_stcd` 발급됨·폐기됨) | `bcm_acnt_addr_m`(계정·네트워크·주소, 5.9절), 주소 발급 응답(조합마다 한 줄) | 같은 모양이다 — (계정, 네트워크)마다 주소 하나(결정 19). BCM 응답은 (네트워크, 자산)마다 한 줄이라 CORE는 네트워크로 합쳐 담는다. BCM에는 주소를 바꾸거나 폐기하는 API가 없어 CORE의 `폐기됨`은 BCM이 알려 주지 않는다(목록 2) |
| `daw_wllt_m`(회사지갑·고객옴니버스, 네트워크, `wllt_addr`, `vault_ref`) | 은행 계정(`BANK_TREASURY`·`CUSTOMER_OMNIBUS` 등) + 운영 주소 발급 | 주소는 운영 주소 발급·목록으로 받는다. `vault_ref`(벤더 볼트 id)는 BCM이 밖에 주지 않는다(벤더 자원은 BCM 안, 5.4절). 내부 이동 요청의 `from`·`to`는 BCM `accountId`라 CORE 지갑 표에 `accountId`가 필요해 보인다(목록 3) |
| `daw_coin_ntwk_m`(`cntr_addr`·`dcml_cnt`·`tkn_smbl`)·`daw_blkc_ntwk_m`(`ntwk_cd` 등) | `GET /assets`(`network`·`symbol`·`decimals`·`contract`), 서비스 목록 | 같은 사실(토큰 주소 — EVM 컨트랙트·Solana mint, 자릿수)을 양쪽이 갖는다. BCM 쪽 정본은 저장소 카탈로그이고 CORE는 `GET /assets`로 맞출 수 있다. 네트워크 id(`ETHEREUM_SEPOLIA` 꼴)와 CORE `blkc_ntwk_dvcd`의 대응은 CORE가 둔다(목록 4) |
| `daw_untrk_tkn_rfnd_l`(`dpst_tx_hash`·`dpst_log_idx`·`src_addr`·`rcv_addr`·`tkn_cntr_addr`·`qty`·`onch_dcml_cnt`) | 목록 밖 자산 입금은 이벤트 없음(asyncapi), BCM 안 관찰 기록(입금 설계) | 저장본의 표 설명(그림 스크립트 안의 설명 글)은 "감지·적재하지 않고, 요청이 오면 어드민이 체인 조회로 검증한 뒤 돌려보낸다"이다. 그래서 이 값을 BCM이 줄 필요는 저장본에서 나오지 않는다. 반환 송금을 BCM으로 할지는 BCM 운영 설계의 "대상 밖 토큰 오입금 돌려주기"와 함께(목록 5) |
| 수량 칼럼(`qty` 최소단위 정수 — 예: `daw_susp_l.qty`)과 자릿수 `daw_coin_ntwk_m.dcml_cnt`(온체인 decimals) | 금액은 실제 값의 소수 문자열, 서비스 중인 (네트워크, 자산)의 자릿수는 `GET /assets`의 `decimals` | 서비스 중인 (네트워크, 자산)의 온체인 수량은 CORE가 `dcml_cnt`(= `decimals`)로 바꿔 담을 수 있다. 비취급 토큰(`daw_untrk_tkn_rfnd_l.onch_dcml_cnt`)과 CORE 코인 원장 단위가 BCM 자릿수와 같다고는 보지 않았다 |

CORE와 이야기할 것(계약 변경 아님 — 목록만):
1. CORE 고객 표에 BCM `accountId`를 둘 곳.
2. CORE 입금 주소의 `폐기됨` 상태는 BCM이 만들지 않는다(BCM 주소는 바뀌지 않음).
3. CORE 지갑 표의 `vault_ref`는 BCM이 주지 않는다. 대신 은행 계정 `accountId`를 둘 곳.
4. 네트워크·자산 카탈로그는 `GET /assets`를 따를지.
5. 비취급 토큰 반환 — CORE 저장본은 어드민이 체인 조회로 검증한다고 적고 있다. CORE가 BCM 쪽 기록(목록 밖 입금 관찰)이 따로 필요하다고 할 때에만 BCM 운영 조회로 줄지 운영 설계 때 논의한다.
6. 별단 키 — 저장본 `daw_susp_l`의 표 설명은 `UNIQUE (coin_ntwk_id, tx_hash)`(같은 온체인 입금의 중복 별단 차단)이다. BCM은 한 거래에서 BCM 주소로 들어온 이동마다 따로 `bcTxId`·이벤트를 낸다. 같은 거래에서 같은 (네트워크, 자산)(같은 `coin_ntwk_id`)의 두 입금이 모두 별단이 되면 그 키로는 두 번째 건을 따로 기록할 수 없다 — 레그별 반환·귀속을 어떻게 가를지 CORE와 확인.
