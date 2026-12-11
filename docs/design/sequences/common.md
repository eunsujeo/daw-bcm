# 공통 시퀀스 — 기동·자산 카탈로그

여러 앱·기능이 같이 쓰는 것. 계정·주소는 [account.md](account.md).

## 1. 기동 — 카탈로그·연결 환경·환경별 자산

```mermaid
sequenceDiagram
  autonumber
  participant App as 앱(bcm-api·bcm-scheduler)
  participant F as 저장소 파일(카탈로그·환경별 자산)
  participant D as DB
  participant P as provider-account
  participant V as 벤더

  App->>App: 설정으로 provider 하나 고름(BCM_PROVIDER)
  App->>App: provider가 `local`(로컬 벤더)이고 네트워크 모드가 `mainnet`이면 기동 거절(연결 환경을 처음 기록하기 전)
  App->>F: 카탈로그 읽기·검사
  App->>D: 연결 환경 읽기(없으면 처음 기록)
  App->>App: 설정의 연결 환경 네 값과 대조 — 다르면 기동 거절
  App->>F: 실제 벤더면 환경별 자산 읽기(벤더 서면 회신 근거, `local`은 읽지 않음)
  App->>App: 설정 stock composition이 고객 대상 카탈로그 ∩ 환경별 자산 안에 있는지 — 밖이거나 0개면 기동 거절(0개는 벤더 종류와 상관없이 — `local` 포함). `local`은 환경별 자산 없이 고객 대상 카탈로그 안인지만 본다. public asset 목록(`GET /assets`)은 설정 composition 안(account.md 3.5절)
  App->>D: 자산 행에 벤더 자산 id를 저장하는 벤더면 설정 composition 조합마다 그 id가 환경별 자산과 같은지(벤더별 차이 2.9절) — 다른 행이 있으면 기동 거절
  opt bcm-scheduler만(계정 쪽 벤더 자격 증명이 있는 앱)
    App->>P: 카탈로그 자산이 벤더에 있는지
    P->>V: 자산 조회(벤더에 따라 호출 없음)
    P-->>App: 확인 / 모르는 자산 / 모름 — 확인이 아니면 기동 거절
  end
```

- 어긋나면 뜨지 않는다.
- 로컬 벤더(`local`)는 개발 전용이라 메인넷 모드로 뜨지 않는다(account.md 5.10절 규칙).
- 설정 stock composition이 0개면 어느 벤더(`local` 포함)로도 뜨지 않는다.
- 설정 composition에 같은 (네트워크, 자산)이 두 번 있으면 뜨지 않는다.
- 재고 목표 수가 1보다 작거나, 라운드 최대 수가 1보다 작거나 벤더 bulk 한 번의 상한(벤더별 차이: [vendor-differences.md](../../carry/vendor-differences.md) 2.2절)을 넘어도 뜨지 않는다(account.md 3.1절).
- 연결 환경 네 값은 고치지 않는다(그 칼럼 UPDATE 권한 없음). 같은 행의 채우기 lease 두 칼럼만 `bcm-scheduler`가 바꾼다(account.md 5.10절).

## 2. 자산 목록 — `GET /assets`

```mermaid
sequenceDiagram
  autonumber
  participant C as DAW-CORE
  participant A as bcm-api
  participant U as common.usecase

  C->>A: GET /assets
  A->>U: public asset 목록
  A-->>C: 200 data[{network, symbol, decimals, contract}] + meta{requestId}
```

- 목록 = public asset 목록 — 1절에서 검사한 설정 composition(고객 대상 카탈로그 ∩ 환경별 자산 안, `local`은 카탈로그 안) 중 backfill이 끝나 올린 조합(account.md 3.5절). 목록에 있는 조합만 계정에 매핑할 수 있고, 어느 계정에 열지는 DAW-CORE가 발급 요청으로 정한다(account.md 1.2절, 사용자 2026-12-08). 벤더 안 부름.
- 페이지 없이 한 번에 모두 준다. 쿼리 없음, 순서는 약속하지 않는다(사용자 2026-11-27).
- public asset 목록은 고객 대상 토큰만이고 `contract`는 늘 있다. 자산 종류 칸(`kind`)은 없다(사용자 2026-11-27).
- 주소 발급(고객·은행)이 받는(매핑할 수 있는) 조합, 송금 접수의 400 판단, 입금의 관리 여부(deposit.md 3.2절 1번)와 같은 목록이다.
