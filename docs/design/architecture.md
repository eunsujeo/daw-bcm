# 모듈 구조 (2026-10-27)

## 1. 모듈

```
apps/      bcm-api · bcm-webhook · bcm-executor · bcm-relay · bcm-scheduler   요청 받기·응답 만들기·조립·스케줄
features/  common · account · ledger · transfer · deposit           기능마다 유스케이스·규칙·DB 저장
provider/  provider-account · provider-transfer · provider-deposit  벤더 어댑터(SDK는 이 셋 안에만)
           provider-webhook                                         웹훅 서명 확인만(SDK 없음)
```

- 앱 다섯 — 나누는 기준: 누가 부르나 / 무엇을 쥐고 있나. 앱끼리는 DB로만 잇는다.
- 앱 이름은 하는 일로, 기능 모듈 이름은 업무 용어로 짓는다 — 앱 `bcm-executor`(송금 제출)와 기능 `transfer`(송금 전체)를 헷갈리지 않게.
- 벤더에 무언가를 만드는 일은 둘로 나뉜다: 송금 제출은 `bcm-executor`, 재고 채우기(vault·키·네트워크 지갑·토큰 wallet 미리 만들기)는 `bcm-scheduler`. `bcm-api`는 벤더를 부르지 않는다.
- 집금(사용자 2026-12-11): BCM 안에서 정기적으로 일어나는 자산 이동(입금 주소 → 옴니버스)이다. 재고 채우기처럼 `bcm-scheduler`가 주기마다 대상(어느 주소에서 얼마)을 고르고, 서명·제출·추적은 `bcm-executor`(서명 권한은 `bcm-executor`만). DAW-CORE에 알리지 않는다(사용자 2026-10-13). 기능 모듈은 집금 설계 때 정한다.
- 백그라운드 앱(`bcm-executor`·`bcm-relay`·`bcm-scheduler`)은 일 종류마다 작업자와 스레드 수(설정)를 따로 둔다. 스레드는 한 번에 일 하나만 선점한다.
- 기능 모듈은 기능 단계마다 더한다. 지금은 `common`·`account`가 있다.
- 기능 순서는 의존 방향(아래부터)을 따른다 — 단계마다 그 기능이 쓰는 모듈이 이미 있어서, 완료한 기능을 뒤 단계에서 다시 열지 않는다.

| 단계 | 더하는 모듈 | 범위 |
|---|---|---|
| S0 뼈대 | 앱 넷 · `common` | (`bcm-scheduler`는 F1에서 더함) |
| F1 계정·주소 | `account` · `provider-account` | 계정, 주소 발급(동기 — `bcm-api`가 계정 지갑 재고를 연결), 재고 채우기(새 앱 `bcm-scheduler`), 자산 카탈로그·기동 대조(연결 환경·카탈로그 — 환경별 자산 대조는 progress.md 남은 것)·`GET /assets`(`common`). 완료 조건에 동시성 시험(같은 재고를 두 계정이 동시에, 채우기 lease 인계) |
| F2 원장 | `ledger` | 원장 쓰기(확정한 기능이 같은 트랜잭션에 부름)·풀 잔고 조회 API |
| F3 송금 | `transfer` · `provider-transfer` | 접수·제출·추적·닫기·정지, 입금이 부를 포트 둘(송금 재확인 요청·내부 이동 도착 확인), 아웃박스(`common`)와 Kafka 릴레이(`bcm-relay`) — BCTX 이벤트 |
| F4 입금 | `deposit` · `provider-deposit` · `provider-webhook` | 웹훅 수신·해석·입금 판단·주기 조회(이벤트 발행 장치는 F3에서 만든 것을 씀) |
| F5 집금 | (집금 설계 때 정함) | BCM 안 정기 자산 이동(입금 주소 → 옴니버스) — 재고 채우기처럼 `bcm-scheduler`가 주기마다 대상 고르기, 서명·제출·추적 `bcm-executor`, DAW-CORE에 알리지 않음, 첫 배포 전(사용자 2026-12-11) |
| F6 운영 | (기능 모듈 안) | 보류 목록 등 첫 배포 운영 API 중 앞 단계에 없는 것 |

벤더 공통 코드(SDK 클라이언트·설정)는 처음엔 `provider-account`에 두고, 다른 provider 모듈과 실제로 겹칠 때 뗄지 정한다. Dfns 호출(서명·인증)·네트워크 대응은 `provider-account`에 두고 `provider-transfer`가 의존한다. 서명 없는 HTTP 호출 도우미(로컬 벤더)는 `provider-transfer`에 작은 사본으로 둔다.

로컬 벤더(개발 전용, 세 번째 provider `local`, 사용자 2026-12-03):
- 벤더를 흉내 내는 서버는 별도 저장소다. BCM과 서로 의존하지 않고, API 모양의 정본은 그 저장소다.
- BCM 쪽은 각 `provider-<기능>` 안에 Dfns 어댑터와 나란히 로컬 어댑터(SDK 없음, HTTP만)를 둔다. 다른 벤더 어댑터(Fireblocks 등)는 벤더가 정해지면 같은 자리에 둔다(벤더별 차이 — [vendor-differences.md](../carry/vendor-differences.md)).
- 지울 때는 그 어댑터와 설정 값만 지운다. 앱·기능 코드는 그대로다.
- 네트워크 코드는 테스트넷 코드 그대로다. 메인넷 모드면 기동 거절(common.md 1절).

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
| bcm-executor | transfer · provider-transfer |
| bcm-relay | deposit · provider-deposit · Kafka |
| bcm-scheduler | account · provider-account |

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
| 일일 마감 | `ledger` |
| 입금 AML 동결 | `deposit` |
| 온체인 대사 | 새 기능 모듈 `reconcile`(맨 위) + 새 앱 |
| 콜드(콜드 계정·콜드 주소 등록·콜드 송금) — 이번 작업 범위 밖(사용자 2026-10-27) | 그때 정함 |
| 가스 대납(paymaster) | `transfer` 예정 — 송금 판정·원장에 닿을 수 있어 F3 설계 때 다시 확인 |
| 집금(sweep — 1절 단계 표 F5) | 집금 대상 고르기 `bcm-scheduler`, 서명·제출·추적 `bcm-executor`, 기능 모듈은 집금 설계 때 |
| 집금 묶음 송금(컨트랙트) | 집금 설계 때 |

## 3. 유스케이스별 참조

첫 배포 범위만. 화살표의 기능 이름은 그 기능의 `usecase`를 부른다는 뜻이다(앱에서도, 위 기능이 아래 기능을 부를 때도). 아래 기능이 위 기능의 값이 필요할 때만 포트를 쓴다.

### 계정·주소 (bcm-api·bcm-scheduler)

**고객 계정 만들기·조회** `POST /accounts` · `GET /accounts/{id}`

```
bcm-api ─▶ account.usecase ─ 계정 표(멱등 ref)
```

**주소 발급(동기)** `POST /accounts/{id}/addresses` — 은행 계정 `POST /admin/accounts/{id}/addresses`도 같은 흐름

```
bcm-api ─▶ account.usecase ─ 한 트랜잭션: 계정 행 잠금 → 계정 주소가 없으면 `READY` 재고 연결·그 네트워크 주소를 계정 주소로 저장 → 200 주소(public asset 목록의 자산 전부 — 고객·은행 같음, 벤더 안 부름, 준비 안 됐으면 503)
```

**재고 채우기** — `bcm-scheduler`가 간격마다

```
bcm-scheduler(스케줄) ─▶ account.usecase
                           ├─ 재고 채우기 lease 잡기(벤더마다 하나, 토큰, 조건부 UPDATE)
                           ├─ 호출 먼저 적어 커밋
                           ├─▶ account.port.WalletPort ◀── provider-account ── 벤더 API(트랜잭션 밖, bulk·하나씩)
                           └─ 반영(lease 토큰 대조) — stock composition을 다 만든 재고만 `READY` 재고로
```

**주소·계정 용도 목록** `GET .../addresses` · `GET /admin/account-purposes`

```
bcm-api ─▶ account.usecase ─ 주소 표(벤더 안 부름)
```

**자산 목록** `GET /assets`

```
bcm-api ─▶ common.usecase ─ public asset 목록(설정 composition 안에서 backfill이 끝난 조합, 설정 composition은 자산 카탈로그 ∩ 환경별 자산 안에서 고름)
```

**은행 계정 만들기·목록** `POST·GET /admin/accounts`

```
bcm-api ─▶ account.usecase ─ 계정 표(멱등 ref)
```

### 송금 접수 (bcm-api) — 벤더를 부르지 않는다

**출금** `POST /transactions/withdrawals`

```
bcm-api ─▶ transfer.usecase
              ├─ 멱등 키(externalTxId) 비교 — 규칙 검사보다 먼저
              ├─ 정지 행 확인(정지 중이면 503)
              ├─▶ account ─ 출금 Pool 찾기, 받는 주소가 BCM 주소인지
              └─ 송금 행 INSERT → 202 + bcTxId
```

**내부 이동** `POST /transactions/internal-transfers` — 같은 흐름, 요청 하나가 송금 한 건(체인 거래 하나), 같은 네트워크의 이동 `legs` 1~10개(지금은 보내는 계정이 모두 같음), 계정 id끼리(쌍 제한 없음 — 이동의 보내는·받는 계정이 같으면 거절)

**송금 조회** `GET /transactions/external/{externalTxId}` · `GET /transactions?tid=`

```
bcm-api ─▶ transfer.usecase ─ 송금 표 읽기
```

### 웹훅 수신 (bcm-webhook)

```
벤더 ─▶ bcm-webhook ─▶ common.usecase
                         ├─▶ common.port 서명 확인 ◀── provider-webhook ─ 받은 원문 바이트로
                         └─ 수신함 표에 원문 INSERT → 200
```

해석은 하지 않는다. 송금 알림까지 입금 처리가 해석한다.

### 송금 처리 (bcm-executor) — 서명 권한은 이 앱만

**제출**

```
bcm-executor(스케줄) ─▶ transfer.usecase
                          ├─ 제출할 송금 선점(FOR UPDATE SKIP LOCKED)
                          ├─ "제출 기록" 먼저 커밋(벤더 요청 키 <trf_id>-a<n>)
                          ├─▶ transfer.port.TransferPort ◀── provider-transfer ── 벤더 API(트랜잭션 밖)
                          └─ 결과 저장(성공·실패·벤더에 생겼는지 모름)
```

**추적·확정** — 다음 확인 시각이 된 시도, 또는 입금 처리가 송금 재확인을 요청한 시도

```
bcm-executor(스케줄) ─▶ transfer.usecase
                          ├─▶ TransferPort 조회 ◀── provider-transfer
                          ├─ 판정: 진행 / 확정 / 실패 / 판단 불가 → 보류(송금 행의 보류 칸)
                          └─ 확정·실패면 한 트랜잭션에
                                ├─ 송금 상태 조건부 UPDATE
                                ├─▶ ledger ─ 원장 변동(확정만)
                                └─▶ common ─ 아웃박스 행 INSERT
```

벤더에 생겼는지 모를 때 벤더 송금 조회(새로 만들지 않음 — 송금은 늘 레그 하나, 둘 이상은 접수 때 400)도 이 흐름 안에 있다. 해시 있는 Dfns `Failed`(revert 가능)는 보류한다(기다림·체인 대조는 나중).

### 입금 처리 (bcm-relay) — Kafka 발행은 이 앱만

**웹훅 해석 → 입금 판단**

```
bcm-relay(스케줄) ─▶ deposit.usecase
                         ├─ 수신함(common)에서 안 읽은 원문 선점
                         ├─▶ deposit.port 웹훅 해석기 ◀── provider-deposit ─ 벤더 본문 → 중립 관찰
                         ├─ 관리 대상 자산이 아니면 관찰만 기록하고 끝
                         ├─ 보낸·받는 주소가 모두 BCM → transfer.usecase `TransferRechecks` "내부 이동 도착 확인"(입금을 만들지 않음, '없음'이면 입금 처리가 보류)
                         ├─ 송금 관련 알림 → transfer.usecase `TransferRechecks` "송금 재확인 요청"(다음 확인을 지금으로)
                         └─ 입금이면 한 트랜잭션에
                               ├─ 입금 상태(CONFIRMED, 확정이면 FINALIZED까지)
                               ├─▶ ledger ─ 원장 변동(FINALIZED만)
                               └─▶ common ─ 아웃박스 행 INSERT
```

**주기 조회·놓친 웹훅 회수**

```
bcm-relay(스케줄) ─▶ deposit.usecase
                         ├─▶ deposit.port.DepositPort ◀── provider-deposit ── 벤더 API
                         └─ 위 "입금 판단"과 같은 처리로
```

**이벤트 발행**

```
bcm-relay(스케줄, Kafka 코드는 이 앱 안) ─▶ common.usecase ─ 안 보낸 아웃박스 행 선점 → Kafka(BCTX 토픽) → 발행 표시
                                                          └ 확인 기한이 지난 행 → 경보(다시 보내지 않음)
bcm-api ─▶ common.usecase ─ 처리 확인 `POST /events/{eventId}/ack` → 아웃박스 처리 확인 시각·요청 번호
```

아웃박스는 세 앱(api·executor·relay)이 쓰고, 보내는 것은 이 앱뿐이다. F3에서 송금 이벤트와 함께 만든다. 시퀀스는 [sequences/events.md](sequences/events.md).

### 원장 (bcm-api)

**풀 잔고** `GET /ledger/pool-balances`

```
bcm-api ─▶ ledger.usecase ─ 주소별 잔고 표
```

### 운영 (bcm-api)

| API | 참조 |
|---|---|
| 보류 목록 `GET /admin/holds` | 입금 표 설계 때 정함 — 입금 쪽 보류(송금 보류는 송금 행의 칸). 사실만, "멈춤" 판단은 BCM 밖 |
| 비상 정지 `GET·POST /admin/transfer-halt` | `transfer.usecase` — 정지 행 조건부 UPDATE |
| 송금 목록·단건 `GET /admin/transactions(/{bcTxId})` | `transfer.usecase` — 송금·시도 표 읽기 |

## 4. 앱별 벤더 자격 증명

| 앱 | 벤더 호출 | 이유 |
|---|---|---|
| bcm-api | 없음 | 요청 받기만 — 주소 발급은 미리 만든 재고 연결(DB만) |
| bcm-webhook | 없음(서명 확인 키만) | 받아서 넣기만 |
| bcm-executor | 송금 제출·조회 | 송금 제출(서명 권한은 이 앱만). 집금 서명·제출·추적도 이 앱(예정) |
| bcm-relay | 입금 조회·놓친 웹훅 목록 | 주기 조회 |
| bcm-scheduler | 재고 채우기(벤더 bulk와 빠진 것 하나씩 — 벤더별 차이 2절)와 그 조회 | 재고 채우기, 집금 대상 고르기(예정). 서명 권한 없음 |

API 앱은 아웃박스의 처리 확인 시각·요청 번호만 쓴다(`POST /events/{eventId}/ack`). 원장 쓰기 권한은 없다.
