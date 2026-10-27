# 모듈 구조 (2026-10-27)

## 1. 모듈

```
apps/      bcm-api · bcm-webhook · bcm-executor · bcm-watcher       요청 받기·응답 만들기·조립·스케줄
features/  common · account · ledger · transfer · deposit           기능마다 유스케이스·규칙·DB 저장
provider/  provider-account · provider-transfer · provider-deposit  벤더 어댑터(SDK는 이 셋 안에만)
           provider-webhook                                         웹훅 서명 확인만(SDK 없음)
```

- 앱 넷 — 나누는 기준: 누가 부르나 / 무엇을 쥐고 있나. 앱끼리는 DB로만 잇는다.
- 앱 이름은 하는 일로, 기능 모듈 이름은 업무 용어로 짓는다 — 앱 `bcm-executor`(벤더에 만드는 일)와 기능 `transfer`(송금 전체)를 헷갈리지 않게.
- 벤더에 무언가를 만드는 일(지갑·주소 만들기, 송금 제출)은 `bcm-executor`만 한다. `bcm-api`는 벤더를 부르지 않는다.
- 백그라운드 앱(`bcm-executor`·`bcm-watcher`)은 일 종류마다 작업자와 스레드 수(설정)를 따로 둔다. 스레드는 한 번에 일 하나만 선점한다.
- 기능 모듈은 기능 단계마다 더한다. 지금은 `common`만 있다.
- 기능 순서는 의존 방향(아래부터)을 따른다 — 단계마다 그 기능이 쓰는 모듈이 이미 있어서, 완료한 기능을 뒤 단계에서 다시 열지 않는다.

| 단계 | 더하는 모듈 | 범위 |
|---|---|---|
| S0 뼈대 | 앱 넷 · `common` | |
| F1 계정·주소 | `account` · `provider-account` | 계정·주소 발급(비동기 — `bcm-api` 접수, `bcm-executor` 진행), 자산 카탈로그·기동 대조·`GET /assets`(`common`), 아웃박스(`common`)와 Kafka 릴레이(`bcm-watcher`) — 주소 발급 이벤트. 완료 조건에 동시성 시험(동시 선점, 접수와 작업 마치기 엇갈림) |
| F2 원장 | `ledger` | 원장 쓰기(확정한 기능이 같은 트랜잭션에 부름)·이력 조회 API. 나가는 중 금액 포트는 정의만 |
| F3 송금 | `transfer` · `provider-transfer` | 콜드 주소 등록(`account`, 콜드 송금에 필요), 접수·제출·추적·닫기·정지, 나가는 중 금액 구현과 잔고 조회 API, 입금이 부를 포트 둘(송금 재확인 요청·내부 이동 도착 기록) |
| F4 입금 | `deposit` · `provider-deposit` · `provider-webhook` | 웹훅 수신·해석·입금 판단·주기 조회(이벤트 발행 장치는 F1에서 만든 것을 씀) |
| F5 운영 | (기능 모듈 안) | 보류 목록 등 첫 배포 운영 API 중 앞 단계에 없는 것 |

벤더 공통 코드(SDK 클라이언트·설정)는 처음엔 `provider-account`에 두고, 다른 provider 모듈과 실제로 겹칠 때 뗄지 정한다.

### 의존 방향

```
deposit ─▶ transfer ─▶ ledger ─▶ account ─▶ common
               └──────────────────▲
```

- 아래로만 의존한다. Gradle이 막으므로 순환은 컴파일되지 않는다.
- `provider-X`는 기능 `X`의 벤더 포트를 구현한다. 기능 모듈은 provider를 모른다.
- `provider-webhook`은 `common`의 서명 확인 포트만 구현한다. 웹훅 해석기는 입금의 관찰 타입을 만들므로 `provider-deposit`에 둔다 — `provider-webhook`에 두면 웹훅 앱에 `deposit`부터 아래 기능이 모두 딸려 온다.

| 앱 | 의존 |
|---|---|
| bcm-api | account · ledger · transfer(벤더 모듈 없음) |
| bcm-webhook | common · provider-webhook |
| bcm-executor | account · transfer · provider-account · provider-transfer |
| bcm-watcher | deposit · provider-deposit · Kafka |

### 기능 모듈 안

```
transfer/
  usecase/      public    앱이 부를 수 있는 것은 여기뿐(유스케이스와 요청·결과 값)
  port/         public    provider가 구현하는 벤더 포트, 아래 기능이 정의하고 이 기능이 구현하는 포트
  (그 밖)       internal  규칙·상태 판정·표·쿼리 — 모듈 밖에서 컴파일되지 않는다
```

- 패키지는 `com.whatto.bcm.<기능>`, 앱은 `com.whatto.bcm.app.<앱>`. 앱은 기능 패키지를 훑지 않고 필요한 설정을 이름으로 가져온다.
- 규칙 코드와 DB 코드는 같은 모듈이라 컴파일러가 나누지 않는다. 저장소는 용도별로 작게 나눈다.

## 2. 경계 규칙

1. 그 데이터의 표를 가진 기능이 그 코드를 갖는다.
2. 다른 기능의 것이 필요하면 아래 방향만 쓴다. 위 기능의 값이 필요하면 아래 기능이 포트를 정의하고 위 기능이 구현한다.
3. 두 기능이 같은 것을 바꿔야 하면 신호다 — 아래 기능으로 내리거나 새 기능 모듈로 뗀다.
4. `usecase`·`port`에 public이 새로 생기면 리뷰에서 본다. 경계가 바뀌는 곳은 여기뿐이다.

나중 기능이 들어갈 곳:

| 나중 기능 | 들어갈 곳 |
|---|---|
| 수동·자동 가속, 미제출 닫기, 감시 끝, 받는 쪽 후보 운영, 출금 Pool 채우기 | `transfer` |
| 일일 마감 | `ledger`("보내는 중" 값은 잔고와 같은 포트) |
| Dfns HD 지갑 | `provider-account` |
| 입금 AML 동결 | `deposit` |
| 온체인 대사 | 새 기능 모듈 `reconcile`(맨 위) + 새 앱 |
| 가스 대납(paymaster), sweep 묶음 송금 | `transfer` 예정 — 송금 판정·원장에 닿을 수 있어 F3 설계 때 다시 확인 |

## 3. 유스케이스별 참조

첫 배포 범위만. 화살표의 기능 이름은 그 기능의 `usecase`(앱에서) 또는 public 포트(기능끼리)를 부른다는 뜻이다.

### 계정·주소 (bcm-api)

**고객 계정 만들기·조회** `POST /accounts` · `GET /accounts/{id}`

```
bcm-api ─▶ account.usecase ─ 계정 표(멱등 (CUSTOMER, ref))
```

**주소 발급 요청(비동기)** `POST /accounts/{id}/addresses` — 은행 계정 `POST /admin/accounts/{id}/addresses`도 같은 흐름

```
bcm-api ─▶ account.usecase ─ 없는 발급만 INSERT … ON CONFLICT DO NOTHING → 202 + 항목마다 issuanceStatus(벤더 안 부름)
```

**주소 발급 진행** — `bcm-executor`가 뒤에서

```
bcm-executor(스케줄) ─▶ account.usecase
                          ├─ 계정 작업 하나 선점(토큰, 조건부 UPDATE) — 한 번에 벤더 호출 하나
                          ├─ 시도 기록 먼저 커밋
                          ├─▶ account.port.WalletPort ◀── provider-account ── 벤더 API(트랜잭션 밖)
                          └─ 반영(lease 토큰 대조) — 끝나면 한 트랜잭션에 발급 상태 + 주소 공개 + common 아웃박스(ADDRESS_ISSUED·ADDRESS_ISSUE_FAILED)
```

**주소·계정 용도 목록** `GET .../addresses` · `GET /admin/account-purposes`

```
bcm-api ─▶ account.usecase ─ 주소 표(벤더 안 부름)
```

**발급 가능 자산** `GET /assets`

```
bcm-api ─▶ common.usecase ─ 자산 카탈로그 ∩ 환경별 자산(기동 때 만든 목록)
```

**은행 계정 만들기·목록** `POST·GET /admin/accounts`

```
bcm-api ─▶ account.usecase ─ 계정 표(멱등 (BANK, ref))
```

**콜드 주소 등록·목록·요청 조회** `/admin/.../cold-address...` — F3(콜드 송금과 함께)

```
bcm-api ─▶ account.usecase ─ 콜드 주소 표(등록된 외부 주소, 벤더 안 부름)
```

### 송금 접수 (bcm-api) — 벤더를 부르지 않는다

**출금** `POST /transactions/withdrawals`

```
bcm-api ─▶ transfer.usecase
              ├─ 멱등 키(externalTxId) 비교 — 규칙 검사보다 먼저
              ├─ 정지 행 확인(정지 중이면 503)
              ├─▶ account ─ 출금 Pool 찾기, 받는 주소가 BCM·콜드 주소인지
              └─ 송금 행 INSERT → 202 + txId
```

**내부 이동(배열)** `POST /transactions/internal-transfers` — 같은 흐름, 계정 id끼리(고객 ↔ 은행), 전부 또는 전무

**콜드 송금** `POST /transactions/cold-transfers` — 같은 흐름, 콜드 주소 등록·활성 확인

**송금 조회** `GET /transactions/{txId}` · `GET /transactions/external/{externalTxId}`

```
bcm-api ─▶ transfer.usecase ─ 송금 표 읽기
```

### 웹훅 수신 (bcm-webhook)

```
벤더 ─▶ bcm-webhook ─▶ common.usecase
                         ├─▶ common.port 서명 확인 ◀── provider-webhook ─ 받은 원문 바이트로
                         └─ 수신함 표에 원문 INSERT → 200
```

해석은 하지 않는다. 송금 알림까지 입금 앱이 해석한다.

### 송금 처리 (bcm-executor) — 서명 권한은 이 앱만

**제출**

```
bcm-executor(스케줄) ─▶ transfer.usecase
                          ├─ 제출할 송금 선점(FOR UPDATE SKIP LOCKED)
                          ├─ "호출 시작" 기록 먼저 커밋(시도 키 <trf_id>-a<n>)
                          ├─▶ transfer.port.TransferPort ◀── provider-transfer ── 벤더 API(트랜잭션 밖)
                          └─ 결과 저장(성공·실패·결과 모름)
```

**추적·확정** — 다음 확인 시각이 된 시도, 또는 입금 앱이 깨운 시도

```
bcm-executor(스케줄) ─▶ transfer.usecase
                          ├─▶ TransferPort 조회 ◀── provider-transfer
                          ├─ 판정: 진행 / 확정 / 실패 / 판단 불가 → 보류(common)
                          └─ 확정·실패면 한 트랜잭션에
                                ├─ 송금 상태 조건부 UPDATE
                                ├─▶ ledger ─ 원장 변동(확정만)
                                └─▶ common ─ 아웃박스 행 INSERT
```

결과 모름 복구(다시 보내지 않고 조회로)와 Dfns revert 대기도 이 흐름 안에 있다.

### 입금 처리 (bcm-watcher) — Kafka 발행은 이 앱만

**웹훅 해석 → 입금 판단**

```
bcm-watcher(스케줄) ─▶ deposit.usecase
                         ├─ 수신함(common)에서 안 읽은 원문 선점
                         ├─▶ deposit.port 웹훅 해석기 ◀── provider-deposit ─ 벤더 본문 → 중립 관찰
                         ├─ 관리 대상 자산이 아니면 관찰만 기록하고 끝
                         ├─ 보낸·받는 주소가 모두 BCM → transfer 포트 "내부 이동 도착 기록"(입금을 만들지 않음, 안 맞으면 보류)
                         ├─ 송금 관련 알림 → transfer 포트 "송금 재확인 요청"(다음 확인을 지금으로)
                         └─ 입금이면 한 트랜잭션에
                               ├─ 입금 상태(CONFIRMED, 확정이면 FINALIZED까지)
                               ├─▶ ledger ─ 원장 변동(FINALIZED만)
                               └─▶ common ─ 아웃박스 행 INSERT
```

**주기 조회·놓친 웹훅 회수**

```
bcm-watcher(스케줄) ─▶ deposit.usecase
                         ├─▶ deposit.port.DepositPort ◀── provider-deposit ── 벤더 API
                         └─ 위 "입금 판단"과 같은 처리로
```

**이벤트 발행**

```
bcm-watcher(스케줄, Kafka 코드는 이 앱 안) ─▶ common.usecase ─ 안 보낸 아웃박스 행 선점 → Kafka(토픽은 행의 종류대로: BCTX·주소 발급) → 보냄 표시
```

아웃박스는 세 앱(api·executor·watcher)이 쓰고, 보내는 것은 이 앱뿐이다. F1에서 주소 발급 이벤트와 함께 만든다.

### 원장 (bcm-api)

**잔고** `GET /ledger/balances`

```
bcm-api ─▶ ledger.usecase
              ├─ 잔고 표 + account 주소(accountId·pool·addressRole로 거르기)
              └─▶ ledger.port.OutgoingInFlight ◀── transfer가 구현 — 그 페이지 주소들의 열린 송금 합
```

`transfer`가 원장을 쓰려고 `ledger`에 의존하므로, `ledger`는 포트만 정의하고 `transfer`가 구현한다.

**이력** `GET /ledger/entries`

```
bcm-api ─▶ ledger.usecase ─ 원장 변동 표 + account 주소
```

### 운영 (bcm-api)

| API | 참조 |
|---|---|
| 보류 목록 `GET /admin/holds` | `common.usecase` — 사실만, "멈춤" 판단은 CORE |
| 사람이 닫기 `POST /admin/transactions/{txId}/close` | `transfer.usecase` — 벤더 안 부름, 확정이면 `ledger`·`common`(아웃박스·보류 해결)에 같은 트랜잭션으로 씀 |
| 비상 정지 `GET·POST /admin/transfer-halt` | `transfer.usecase` — 정지 행 조건부 UPDATE |
| 송금 목록·단건 `GET /admin/transactions(/{txId})` | `transfer.usecase` — 송금·시도 표 읽기 |

## 4. 앱별 벤더 자격 증명

| 앱 | 벤더 호출 | 이유 |
|---|---|---|
| bcm-api | 없음 | 요청 받기만 — 주소 발급도 접수만 하고 진행은 `bcm-executor` |
| bcm-webhook | 없음(서명 확인 키만) | 받아서 넣기만 |
| bcm-executor | 지갑·주소 만들기, 송금 제출·조회 | 벤더에 만드는 일은 이 앱만(송금 서명 권한 포함) |
| bcm-watcher | 입금 조회·놓친 웹훅 목록 | 주기 조회 |

API 앱은 "사람이 닫기" 때문에 원장·아웃박스 쓰기 권한도 필요하다.
