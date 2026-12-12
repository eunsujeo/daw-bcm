# 벤더별 차이

벤더는 아직 정하지 않았다(실제 서비스는 하나). 지금 구현은 Dfns(온프렘)와 로컬 벤더이고, Fireblocks는 벤더가 정해지면 만든다(사용자 2026-12-08, [carry-decisions.md](carry-decisions.md) 7절).
설계 문서 본문(account.md 등)은 공통 흐름만 적고, 벤더마다 다른 점은 이 문서 한 곳에 둔다.
- 절마다 "공통 흐름의 자리"(본문의 어느 규칙 자리인지) 아래 Dfns·Fireblocks를 나란히 적는다. 로컬 벤더(`local`, 개발 전용)는 API 모양의 정본이 별도 저장소라 여기 적지 않고, BCM 쪽에서 로컬 벤더만 다른 값은 2.9·2.10에 한 줄씩 둔다(architecture.md 로컬 벤더).
- 벤더 포트는 벤더 중립으로 둔다. 어느 벤더든 벤더 공통 계약 시험([provider-contract-scenarios.md](provider-contract-scenarios.md))을 통과해야 한다.
- 송금 포트에 어댑터만 더하면 되는 벤더는 Dfns와 같은 모양까지다(블록 포함을 따로 알리지 않음, 자산을 컨트랙트·mint로 지정). Fireblocks는 블록 포함(`StatusReply`·상태 판정)과 벤더 자산 id(`SendTarget`·벤더 지갑 읽기·권한)가 함께 바뀐다(transfer.md 10.12절).
- 근거 ID는 [evidence.yaml](../vendor/evidence.yaml)에 있다. Fireblocks 직접 시험 기록은 [fb-direct-tests.md](../design/fb-direct-tests.md)와 `docs/vendor/questions/`에 있다.
- 리뷰는 공통 흐름과 Dfns를 깊게 보고, Fireblocks 칸은 사실(근거 ID)이 맞는지만 본다.

## 1. 공통 (멱등·오류)

Dfns와 나란히 놓는 것은 그 기능(입금·송금) 설계 때 한다. 지금은 옮겨 온 Fireblocks 사실만 있다.

| 할 일 | 근거 |
|---|---|
| `Idempotency-Key`는 본문이 달라도 첫 응답을 그대로 줌(오류 응답도 24시간) → 내용 비교는 BCM이 함. 거래 생성에는 이 헤더를 싣지 않고 `externalTxId`만 | FB-IDEMP-03·FB-IDEMP-04, FB-TX-26 · fb-direct-test-2026-10-06-fq14, token-direct-test-2026-10-12-o |
| 같은 `externalTxId` 재사용 → 400 code 1438(끝난 거래도). 직접 시험 관찰뿐이라 판정에 쓰지 않음(1438은 결과 불명으로) | FB-TX-06, FB-IDEMP-05 (0065) |
| 429 한도는 workspace 전체가 같이 씀(연결 환경 × endpoint 공통 하한을 workspace 단위로) | FB-ANS-05 (0048) |

## 2. 계정·재고 (account.md 3·5절, common.md 1절)

### 2.1 재고 하나의 모양

- 공통 흐름의 자리: 재고 하나 = 계정 하나분, 1단계 bulk로 한꺼번에 만들고 남은 것은 2단계로 하나씩(account.md 3절 머리).
- Dfns: EVM 키와 Ethereum·Base 지갑, Solana 키와 Solana 지갑. 1단계는 Ethereum bulk·Solana bulk(같은 라운드 안 순번끼리 짝), 2단계는 EVM 키로 Base 지갑 만들기(같은 주소 DFNS-WALLET-23). 빠진 자원 = bulk 밖 네트워크 지갑(첫 배포 설정 composition에서는 Base).
- Fireblocks: vault 하나(기본 자산 Ethereum·Base·Solana) + 토큰 wallet(USDC 3·KRWK 2). 1단계는 bulk vault(기본 자산 전부), 2단계는 vault마다 토큰 wallet — 토큰 wallet은 bulk에 넣을 수 없음(FB-VAULT-14). 빠진 자원 = 토큰 wallet.

### 2.2 1단계 bulk 요청과 결과 맞추기

- 공통 흐름의 자리: bulk 요청을 적어 커밋한 뒤 보내고, job id를 저장하고, job이 끝나면 결과를 그 job의 예상 이름 전체와 대조해 재고 행에 맞춘다(account.md 3.1절 "1단계 결과 맞추기", 5절 재고 채우기 ②).

벤더별 1단계 그림:

```mermaid
sequenceDiagram
  autonumber
  participant X as BCM(bcm-scheduler)
  participant D as DB
  participant V as 벤더

  alt Fireblocks — vault bulk 하나
    X->>V: vault bulk 시작(이름 nm_prfx-stck_no, 기본 자산 함께)
    X->>V: job 상태 — Success면 결과의 vault
    X->>D: 이름을 맞춰 vault id·기본 자산 주소 저장
  else Dfns — EVM·Solana job 둘
    loop job마다(Ethereum, Solana)
      X->>V: 접두어로 지갑 bulk 시작
      X->>V: job 상태 — Completed면 지갑 목록(페이지 끝까지)
      X->>D: 이름을 맞춰 키·지갑·주소·master key id 저장
    end
  end
```

- Dfns
  - Ethereum bulk와 Solana bulk가 각각 따로 call 기록이다(요청은 `networks` 목록에 네트워크 하나·count·이름 접두어(DFNS-WALLET-06) — sandbox도 네트워크 하나를 문자열로 주면 거절(DFNS-WALLET-28 — 1회 관찰, 2026-10-28 관찰 DFNS-WALLET-22와 엇갈림)). bulk 시작에는 멱등 키가 없다. job마다 master key를 새로 만들고 지갑 이름은 접두어 뒤에 0부터 번호가 붙는다(DFNS-WALLET-22). job의 master key id를 job 행에 저장한다.
  - 재고 행은 (EVM 호출, `rnd_seq`)와 (Solana 호출, `rnd_seq`)로 두 지갑에 짝지어진다. 두 쪽 1단계 자원이 다 있는 재고만 2단계로 간다. 두 job은 각각 시작·추적한다(그림의 반복은 job마다라는 뜻 — 한 job이 끝나야 다음을 시작하는 것이 아님).
  - job 상태가 Completed면 job 지갑 목록을 목록 조회 규칙(account.md 5.7절)대로 첫 페이지부터 끝까지 읽고, 끝까지 읽은 뒤에만 전체 결과로 이름 중복(같은 이름의 서로 다른 지갑 id)·누락을 판단한다. 이름 = `nm_prfx` + `rnd_seq`. 결과로 키·지갑·주소를 저장하고, 지갑이 생긴 네트워크에서 stock composition 자산의 자산 행도 함께 넣는다(벤더 호출 없음, 이 문서 2.10절).
  - bulk 한 번의 상한: count 1~1,000,000(DFNS-WALLET-06), 온프렘 master key당 파생 키 1,000,000(DFNS-ANS-01). 라운드 최대 수가 넘으면 기동 거절.
  - job 종류는 EVM 키(secp256k1)를 만드는 bulk와 Solana 키(ed25519)를 만드는 bulk 둘(값은 2.10절), 라운드마다 두 job 행. `BULK_FIND`는 job 지갑 목록의 페이지마다 응답 기록.
- Fireblocks
  - vault bulk 요청: `names` = `nm_prfx`-`stck_no`, `baseAssetIds` = stock composition의 기본 자산, Idempotency-Key를 넣음. 이름은 벤더 유일 키가 아니라 call 기록마다 다른 접두어(FB-VAULT-02·FB-VAULT-09).
  - job 상태가 Success면 job 결과의 vault(`vaultAccounts`)를 이름(`nm_prfx`-`stck_no`)으로 재고 행에 맞춰 vault id·기본 자산 주소를 저장.
  - bulk 한 번의 상한 10,000(FB-VAULT-08). job 종류는 vault bulk 하나(값은 2.10절), 라운드마다 job 행 하나. `BULK_FIND`는 job 종결 결과 응답.

### 2.3 1단계 예외(job id 없음·job 상태·429)

- 공통 흐름의 자리: account.md 3.1절 예외 표와 account.md 5.11절 보류 줄. `BULK_START` call 기록이 없으면 아직 보내지 않은 것이라 처음 보낸다. `BULK_START` call 기록은 있는데 job 행·`BULK_START` 응답 기록 모두에 job id가 없으면, 같은 요청 재전송이 되는 벤더는 그 기한 안에 다시 보내고, 안 되거나 기한이 지나면 다시 보내지 않고 `PENDING` 재고·경보·운영자 처리.
- Dfns
  - bulk 시작 응답을 잃으면(보냈는지 모름) 다시 보내지 않고 `PENDING` 재고 그대로·경보. 운영자가 벤더에 그 접두어 지갑들이 생겼는지 보고, 생겼으면 job id를 넣고 안 생겼거나 job id를 확인하지 못하면 그 job의 재고를 버림(뒤에 생긴 지갑은 연결하지 않음).
  - bulk 시작 429도 보내지 않은 것으로 보지 않는다 — 다시 보내지 않고 `PENDING` 재고·경보. bulk 시작에 멱등 키가 없고 다시 보내면 새 master key로 지갑들이 또 생긴다(DFNS-WALLET-06).
  - job PartiallyCompleted·Failed: 만들어진 지갑만 맞춰 저장, 나머지는 `PENDING` 재고 그대로·경보(운영자가 남은 재고 번호의 지갑이 없는지 보고 버림).
  - job 지갑 목록을 한 lease 동안에 끝까지 읽지 못하면(만료 1분 전 규칙으로 반복) 경보. 운영자가 라운드 최대 수를 줄인 뒤 그 job의 재고를 버림.
  - '보내지 않음'(account.md 3.1절)이 되는 경우: 사용자 액션 서명 단계(`/auth/action/init`·`/auth/action` — DFNS-AUTH-01)의 거절·429·응답 없음·서명 실패, 원래 요청을 보내기 전의 호출 timeout — 2단계 `CREATE`도 같다. 같은 call 기록을 다시 보낼 때는 서명 단계부터 새로 한다.
- Fireblocks
  - job id가 없으면 첫 전송 뒤 24시간 안에는 저장한 요청을 같은 Idempotency-Key로 다시 보내고 받은 job id를 저장(FB-IDEMP-01·FB-VAULT-08). 첫 응답이 오류면 같은 오류가 돌아올 수 있다. 24시간이 지나도 id가 없으면 다시 보내지 않고 `PENDING` 재고·경보(사용자 2026-12-02, 이름 조회 복구 뺌). 운영자는 벤더에 그 bulk job(vault 이름 `접두어-재고 번호`)이 생겼는지 보고 job id를 넣거나 재고를 버림(뒤에 생긴 vault는 연결하지 않음).
  - bulk 시작 429도 24시간 안 같은 Idempotency-Key로 다시 보냄(첫 응답 429가 저장돼 다시 돌아오는지는 확인 못 함).
  - '보내지 않음'이 되는 경우는 어댑터를 만들 때 정한다.
  - job Error·Canceled·Pending Approval: 실패로 닫지 않음 — `PENDING` 재고 그대로·경보(운영자 판단). 승인되면 자동으로 이어지고, 뒤에 Success가 되면 이름으로 맞춤. 끝내 실패면 그 재고를 버림.

### 2.4 2단계 만들기와 완료 검사

- 공통 흐름의 자리: 빠진 것 하나씩 — 호출을 적어 커밋한 뒤 `CREATE` 하나, 완료면 자원 저장, 완료 검사를 통과하지 못하면 `FAILED`(account.md 3.2절). 네트워크 지갑은 주소 형식과 다른 재고 주소와 안 겹침을 본다(account.md 5.5절) — 벤더 칸은 더 보는 것만.
- Dfns
  - EVM 키 재사용으로 Base 지갑 `CREATE`. 멱등 키가 없어 새 요청마다 새 호출 행(멱등 키 칸 NULL).
  - 완료 검사에 더 보는 것: 응답에 지갑 id가 있고 응답의 `network`·`signingKey.id`가 저장한 요청과 같음(DFNS-WALLET-10).
  - 지갑이 생긴 네트워크에서 stock composition 자산의 자산 행을 함께 넣음(벤더 호출 없음).
- Fireblocks
  - 토큰 wallet `CREATE`. 새 요청은 새 Idempotency-Key(같은 키는 24시간 첫 응답을 돌려줌 FB-IDEMP-01).
  - 완료 검사에 더 보는 것: 토큰 wallet 응답 주소가 같은 재고·같은 네트워크 기본 주소와 같아야 함. 결과 없는 call 기록을 저장된 응답으로 판단할 때도 요청 asset id가 그때의 대응과 같은지 봄. 성공 확인 못 한 `ASSIGNED` 재고의 새 요청은 보내는 때의 asset id로 보냄.
  - 자산 행은 보낸 때의 환경별 자산 대응 asset id로 보낸 호출의 완료로만 넣고 그 asset id를 자산 행에 저장(대응이 바뀌기 전 asset id로 보낸 호출은 완료여도 응답 기록만).

### 2.5 '이미 있음'과 429 중복 방지 장치

- 공통 흐름의 자리: 429를 버리지 않는 근거는 같은 대상에 자원이 둘 생기지 않는 벤더 장치다. '이미 있음' 거절은 `FAILED` — 연결 전 재고는 버리고, `ASSIGNED` 재고만 한 번 조회(account.md 3.2·3.3절).
- Dfns
  - 같은 기존 `signingKey.id`·네트워크의 지갑은 하나(DFNS-WALLET-07)라 이미 있으면 400(DFNS-WALLET-11). 원 본문은 `error.message` "key already used for network"·`error.details`의 keyId·network·walletId(DFNS-WALLET-29) — 이 message이고 details의 keyId·network가 요청과 같은 400만 '이미 있음', 다른 400은 실패(SaaS sandbox 1회 관찰, 온프렘 미확인). `ASSIGNED` 재고 backfill `CREATE`가 '이미 있음'이면 조회(사용자 2026-11-30 규칙) — 이 판정으로 조회를 시작하는 위험은 받아들임(사용자 2026-12-11, carry-decisions.md 9절).
  - 지갑 하나를 지우면 키와 그 키의 모든 지갑이 지워진다 → BCM은 지우지 않음(DFNS-WALLET-07).
  - 429 뒤 재전송이 200이었던 직접 시험(DFNS-WALLET-26)은 참고만.
  - 새 키 만들기·HD 파생은 이 범위 밖(account.md 5.14절).
- Fireblocks
  - 같은 vault·asset id의 wallet(기본 자산·토큰)은 하나라 이미 있으면 1026(FB-VAULT-03). 기존 것을 돌려주지 않는다.
  - 429 뒤 재전송이 200이었던 직접 시험(FB-VAULT-22·FB-VAULT-23)은 참고만.

### 2.6 '이미 있음' 뒤 조회와 저장 조건

- 공통 흐름의 자리: `ASSIGNED` 재고 backfill에서 '이미 있음'일 때만 한 번 조회, 조회가 목록이면 account.md 5.7절 규칙대로 첫 페이지부터 끝까지, 후보가 딱 하나이고 주소가 그 재고의 기존 주소와 같을 때만 저장 — 새 네트워크 지갑이면 같은 형식의 다른 네트워크 자원 주소와 같음, 비면 경보·다음 lease 때 만들기부터(account.md 3.3절). 벤더 칸은 더 보는 것만.
- Dfns: '이미 있음' 본문의 `error.details.walletId`(DFNS-WALLET-29 — 위험 수용, carry-decisions.md 9절)로 지갑 하나 조회(`GET /wallets/{walletId}`, 서명 없음 — DFNS-WALLET-31), 쪽은 하나. 그 지갑이 그 재고의 키(`signingKey.id`)·대상 네트워크여야 후보(응답 필수 칸 — DFNS-WALLET-31). walletId가 없거나 경로에 넣을 수 없는 모양이면 벤더를 부르지 않고 조회 실패(경보). 더 보는 것 — 지갑 id가 있어야 함. 대상은 새 네트워크 지갑뿐(기존 네트워크의 토큰은 2.7 — 벤더 호출 없음).
- Fireblocks: 그 재고의 vault id와 요청 바이트의 asset id로 자산 wallet 주소 목록을 마지막 페이지까지(FB-VAULT-04). 더 보는 것 — 조회 응답의 주소 항목 `assetId`가 요청한 asset id와 같아야 함(FB-SDK-04 — 같은 네트워크 다른 토큰도 같은 주소를 씀, FB-VAULT-20·FB-VAULT-21). 토큰 wallet이면 주소가 같은 네트워크 기본 주소와도 같아야 함. 요청 asset id가 저장하는 때의 환경별 자산 대응과 같을 때만 저장(2.4). 토큰 wallet이면 주소는 대조에만 쓰고 자산 행에는 주소가 없음. 대상은 기본 자산 wallet과 토큰 wallet.

### 2.7 backfill(새 체인·자산 더하기)

- 공통 흐름의 자리: 실행할 때의 설정 composition에 있는데 `READY`·`ASSIGNED` 재고에 없는 조합을 찾아 lease 아래에서 만든다(account.md 3.5절, 5절 backfill).
- Dfns: 그 재고에 그 네트워크 지갑이 이미 있으면 벤더를 부르지 않고 자산 행만 넣음(재고 상태 확인, 넣기 전에 lease 만료 1분 전 경계 확인, 끊긴 실행에서는 하지 않음). 지갑이 없을 때만 2단계로 지갑을 만들고, 새로 만든 지갑도 같은 반영에서 그 네트워크의 빠졌던 자산 행을 넣음. 지갑은 그 네트워크에 맞는 재고 키(`EVM_KEY`·`SOLANA_KEY` — 2.10절)로만 만들고, 그 키가 재고에 없으면(예: EVM 키만 있는 재고에 Solana) 만들지 않고 경보(account.md 3.5절).
- Fireblocks: 그 vault에 그 네트워크 자원(기본 자산 wallet 주소)이 없으면 먼저 기본 자산 wallet을 만들어 네트워크 자원을 저장하고, 그 뒤 토큰 wallet을 만듦. 자산 행은 2.4의 asset id 규칙. 조합의 asset id를 바꿔야 하면 조합 빼기(나중)와 함께 정함.

### 2.8 한도 초과(429) 대기

- 공통 흐름의 자리: lease 만료 = now() + `Retry-After`, 모르면 60초, 1시간 상한(account.md 3.2절).
- Dfns: 60초 창([Dfns Rate Limits](https://docs.dfns.co/api-reference/rate-limits)).
- Fireblocks: 분 단위([Fireblocks Rate Limiting](https://developers.fireblocks.com/reference/rate-limiting)), 한도는 workspace 전체가 같이 씀(FB-ANS-05).

### 2.9 기동 검사·환경별 자산

- 공통 흐름의 자리: 설정 composition이 고객 대상 카탈로그 ∩ 환경별 자산 안인지·0개가 아닌지(벤더 종류와 상관없이), 라운드 최대 수가 bulk 상한 안인지, `bcm-scheduler`는 카탈로그 자산이 벤더에 있는지(자산 조회 — 벤더에 따라 호출 없음)(common.md 1절, account.md 3.1절 설정·한도). 환경별 자산을 바꿔 배포할 때 이전 설정의 `bcm-scheduler`를 모두 멈추는 것은 account.md 3.5절의 공통 규칙이다.
- Dfns: 환경별 자산을 읽는다(벤더 서면 회신 근거). 상한은 2.2.
- 로컬 벤더: 환경별 자산을 읽지 않고 설정 stock composition이 고객 대상 카탈로그 안인지만 본다. 네트워크 모드가 `mainnet`이면 기동 거절(common.md 1절).
- Fireblocks: 환경별 자산을 읽고, 설정 composition 조합마다 자산 행의 asset id가 환경별 자산과 같은지 봄 — 다른 행이 있으면 기동 거절(사용자 2026-11-30 — 옛 id로 만든 wallet을 새 id의 backfill 완료로 세지 않게. 시험: 옛 id로 재고를 채운 뒤 새 id를 넣고 기동). 상한은 2.2.

### 2.10 표 칼럼의 쓰임(account.md 5절)

칼럼은 두 벤더가 같이 쓴다. 벤더마다 값이 다른 칼럼만 적는다.

| 칼럼 | Dfns | Fireblocks |
|---|---|---|
| `bcm_stck_m.stck_no`·`rnd_seq` | 이름 끝 번호가 `rnd_seq`(이름 = `nm_prfx` + `rnd_seq`), `stck_no`는 이름에 쓰지 않음 | vault 이름의 번호 부분이 `stck_no`(`nm_prfx`-`stck_no`), `rnd_seq`는 이름에 쓰지 않음 |
| `bcm_ntwk_rsrc_m` 한 행(네트워크 지갑) | 그 네트워크의 지갑 | vault의 그 네트워크 기본 자산 wallet |
| `bcm_stck_bat_m.bat_knd_cd`·`nm_prfx`·`vndr_mstr_key_ref` | `EVM`(EVM 키 secp256k1을 만드는 bulk — 첫 배포 설정 composition에서는 요청 네트워크 Ethereum)·`SOLANA`(Solana 키 ed25519를 만드는 bulk) 두 job, 접두어 `bcm-r{rnd_no}-evm-`·`bcm-r{rnd_no}-sol-`, 지갑 이름 = 접두어 + N, job master key id 저장 | `VAULT`(vault bulk) job 하나, vault 이름 = `접두어-재고 번호`, master key id 없음(NULL) |
| `bcm_acnt_rsrc_m.rsrc_knd_cd` | `EVM_KEY`(EVM secp256k1 키)·`SOLANA_KEY`(Solana ed25519 키) 둘 | `VAULT`(vault) 하나 |
| `bcm_ntwk_rsrc_m.vndr_ref` | Dfns 지갑 id(늘 있음) | NULL(기본 자산 id는 환경별 자산 대응에서 읽음) — 부분 UNIQUE 밖 |
| `bcm_ast_rsrc_m` 행을 넣는 때 | 1단계·2단계: 네트워크 지갑이 생길 때 그 네트워크에서 stock composition 자산 행을 함께 / backfill: 실행할 때의 설정 composition에 있는데 그 재고에 없는 조합을, 그 네트워크 지갑이 있으면(새로 만든 것 포함) 넣음 — 벤더 호출 없음(2.7) | 토큰 wallet `CREATE` 완료 때, 또는 `EXIST_FIND`로 기존 wallet을 저장할 때 |
| `bcm_ast_rsrc_m.vndr_ast_id` | NULL | Fireblocks asset id(완료한 `CREATE` 또는 `EXIST_FIND`의 요청 바이트 asset id, 넣는 때의 대응과 같을 때만) |
| `bcm_vndr_call_l.idmp_key` | NULL(멱등 키 없음) — 부분 UNIQUE 밖 | Idempotency-Key(24시간 같은 키 재전송 기준 시각은 `req_dttm`) |
| `bcm_vndr_call_l.req_body` 경로 인자 | `BULK_START`·`CREATE`는 본문뿐(경로 인자 없음), `BULK_FIND`는 경로에 job id(`GET /wallets/bulk-create/{jobId}/wallets` — DFNS-WALLET-06) | 2단계 `CREATE`(토큰 wallet·backfill의 기본 자산 wallet)·'이미 있음' 뒤 조회의 vault id·asset id(경로 인자까지 넣는 것은 칼럼의 공통 뜻 — account.md 5.7절) |
| `bcm_vndr_call_l.tkn_smbl` | 키 재사용 지갑(네트워크 자원만 만드는 호출)은 NULL | backfill의 기본 자산 wallet은 NULL |
| `bcm_prvd_bndg_m.api_env`·`vndr_tnnt_id` | Dfns API host · Dfns org id | Fireblocks 지역 · workspace id |
| 서명 경로(account.md 5.9절) | 계정 주소 `stck_no` → 키 자원·네트워크 자원(Dfns 지갑 id) | 계정 주소 `stck_no` → vault, asset id는 환경별 자산 대응 |

로컬 벤더: `vndr_tnnt_id`는 로컬 벤더 인스턴스 id(account.md 5.10절). `bat_knd_cd`·`rsrc_knd_cd`는 Dfns와 같은 값(`EVM`·`SOLANA`, `EVM_KEY`·`SOLANA_KEY`) — 벤더는 재고 행의 `prvd_cd`와 연결 환경이 알려 줌.
`api_env`는 로컬 벤더 주소(URL). 2.2~2.6절의 자리에서는 Dfns와 같이 다룬다 — bulk 시작은 멱등이 아니고, 같은 키·네트워크 지갑은 하나라 이미 있으면 409 `WalletExists`('이미 있음' — 본문에 지갑 id가 없어 그 뒤 조회는 지갑 전체 목록 `GET /wallets`를 끝까지 읽어 키·네트워크로 거름), bulk 상한 1,000, 429는 60초 창·`Retry-After` 1~60초, 인증 단계가 없어 '보내지 않음'을 내지 않는다(API 정본은 로컬 벤더 저장소 README).

### 2.11 예외 처리 체크리스트·공통 계약 시험에서 옮긴 것

- [carry-edge-cases.md](carry-edge-cases.md) 3절과 [provider-contract-scenarios.md](provider-contract-scenarios.md) 계정 절의 벤더 전용 내용은 위 2.2~2.9에 넣고, 그 두 문서의 줄에는 가리킴만 남겼다.
- Dfns '이미 있음' 400(같은 키·같은 네트워크 지갑 재생성): DFNS-WALLET-11 · dfns-direct-test-2026-10-06 T4 · DFNS-WALLET-29(원 본문)
- Dfns 생성 멱등 없음(같은 name·externalId로 키·지갑 중복): DFNS-ANS-14, DFNS-WALLET-03, DFNS-KEY-01·DFNS-KEY-02·DFNS-KEY-03 (0016·0027) · dfns-direct-test-2026-10-06 T3 · `DfnsKeyReuseTest`
- Dfns 조회 '없음'(지갑 목록): DFNS-WALLET-03·DFNS-WALLET-10·DFNS-WALLET-11
- Dfns bulk 응답 유실(멱등 키 없음): DFNS-WALLET-06 · DFNS-WALLET-22(관찰)
- Fireblocks 쪽 같은 줄들(생성 멱등 vault 둘 FB-VAULT-09, 응답 유실 24시간 재전송 FB-IDEMP-01·FB-VAULT-08, 1026 재생성 FB-VAULT-03·`FireblocksAssetWalletRecoveryTest`, 조회 '없음' FB-VAULT-04, 429 새 Idempotency-Key FB-VAULT-03·FB-IDEMP-01, asset id 기동 거절 사용자 결정 2026-11-30)은 2.2~2.9에 있다.

## 3. 입금

Dfns와 나란히 놓는 것은 입금 설계 때 한다. 지금은 옮겨 온 Fireblocks 사실만 있다.

| 할 일 | 근거 |
|---|---|
| 놓친 웹훅 회수 resend_by_query: 최근 72시간·한 번 24시간 이하, 창은 createdAt 기준 양 끝 포함, 시작=끝이면 400, 도착은 최대 58초 늦음 | FB-WH-04·FB-WH-08·FB-WH-12 · fb-direct-test-2026-10-23-q · `ResendBackfillIntegrationTest` |
| 공통 계약 시험 'Fireblocks 놓친 웹훅 회수'(옛 `FireblocksBackfillPortContractTest`): 재전송 요청은 받은 범위·키를 보내고 그 범위에 남긴다 · 재전송 응답은 접수·보낼 것 없음·거절·모름·식별 불가로 나눈다 · job 상태는 응답이 이 job에 대해 그렇게 말할 때만 네 값 중 하나다 · 재조회 페이지는 범위에 거래 해시를 남기고, 커서 없는 페이지만 마지막이다 · 재조회 오류 응답은 원문 페이지이고 마지막이 아니다 · (나중 — 이력 대사) 계획은 24시간 이하 창으로 기간을 덮는다 | provider-contract-scenarios에서 옮김 |
| 블록 포함은 `CONFIRMING` + `blockInfo` + 확인 수 1 이상일 때만(`CONFIRMING`인데 mempool인 경우 있음) | FB-TX-16·FB-TX-35 · fb-direct-test-2026-10-10-h, replace-direct-test-2026-10-12-n R2 (0064) |
| 한 거래 안의 여러 이동 → 레그 번호는 `blockchainIndex`(= logIndex). native 최상위 value엔 `blockchainIndex` 없음 → 관찰 키 `top` | FB-TX-20·FB-TX-21·FB-TX-28 · fb-direct-test-2026-10-11-j, native-deposit-direct-test-2026-10-11-l |
| 같은 거래의 관찰이 서로 다른 블록이거나 빠져 있으면 시각으로 앞뒤를 가리지 않고 단건 조회 응답으로 판단 | FB-ANS-04 |
| 금액은 문자열 칸만 — deprecated 숫자 칸 안 씀 | FB-TX-18·FB-TX-19 · fb-direct-test-2026-10-11-amount |
| **블록 바뀜**: `CONFIRMING` 그대로 `blockInfo`만 바뀜 → 확정 전이면 같은 BCTX를 이어 씀, 확정 뒤면 보류(`REINCLUDED_AFTER_FINAL`) | FB-ANS-01·FB-ANS-02, FQ-13 회신 (0037) · `DepositRulesTest` |
| 들어온 거래 `REJECTED`는 최종 아님(동결·해제 가능) | FB-TX-01 (0006·0033) |
| **AML 동결 하위 상태 셋** → 입력째 `SCREENING_HELD` 보류, 입금을 만들거나 바꾸지 않음(입금중이면 그대로), 원장·이벤트 없음, 뒤 알림은 막지 않음(보류 사유 CHECK) | FB-TX-40 · `FireblocksWebhookDecoderTest`("a frozen incoming transfer…") |
| wallet을 안 만든 자산도 vault에 입금 반영됨(관리 밖 관찰로) | FB-VAULT-12, FB-TX-08 · fb-direct-test-2026-10-07-fq17 |
| 목록 조회 after·before는 생성 시각 기준 → 창 밖에서 바뀐 거래는 단건 조회로 쫓음 | FB-ANS-04 |
| vault가 컨트랙트로 묶어 보내면 이동별 순번 없음 — 받는 주소만으로는 이동을 가를 수 없음(같은 계정에 USDC·KRWK를 함께 보내는 묶음이 정상). 받는 곳과 자산을 함께 써서 요청 레그를 맞출 수 있는지는 묶음 실행 설계에서 검증, 묶음 sweep은 AA 쪽 검토 | progress.md에서 옮김 |
| 대상 밖 토큰 오입금 돌려주기(운영 설계 나중 목록): 자산 등록·vault 켜기 → 입금 거래 없이 잔고·체인으로 확인 → 그 주소에 가스 채움 → 송금. 등록 전 몫의 송금은 미확인 | [직접 시험](../vendor/questions/fireblocks-custom-asset-direct-test-2026-11-04.md) |

## 4. 송금

Fireblocks는 옮겨 온 사실, Dfns는 송금 어댑터가 쓰는 규칙이다.

Dfns:

| 할 일 | 근거 |
|---|---|
| 제출: `POST /wallets/{walletId}/transfers`, ERC-20은 `kind` `Erc20`·`contract`, SPL은 `kind` `Spl`·`mint`·`createDestinationAccount` true, 금액은 최소 단위 문자열, 벤더 요청 키는 `externalId` | DFNS-TX-03, DFNS-TX-37 |
| 생겼는지 모름: 같은 요청을 같은 `externalId`로 다시 보내 기존 송금을 받는다. 같은 요청에 409면 없음. 다시 보내기라 정지 중에는 찾지 않는다(transfer.md 6절) | DFNS-ANS-30, DFNS-ANS-31 |
| 상태: `Pending`·`Executing`은 진행, `Broadcasted`는 체인에 나감(`dateBroadcasted`), `Confirmed`는 Confirmation Delay가 지난 확정(`dateConfirmed`). 시각 칸이 없으면 보류 | DFNS-TX-10, DFNS-TX-09, DFNS-ANS-32 |
| 해시 칸(없거나 null)·체인 시각 칸이 모두 없는 `Failed`는 실패(시각은 BCM이 읽은 시각). `reason`이 없거나 "duplicate transaction"으로 시작하거나 해시 칸을 읽을 수 없으면 보류 | DFNS-ANS-29, DFNS-TX-09 |
| 실패 `reason`에 "insufficient funds"가 있으면 사유 `INSUFFICIENT_FUNDS`(분류만, 가스 부족에서만 관찰), 그 밖 `VENDOR_FAILED` | DFNS-TX-11, DFNS-TX-21 |
| 해시나 체인 시각이 있는 `Failed`(채굴 뒤 revert 후보)는 보류 | DFNS-ANS-29 |
| 해시 없는 `Rejected`는 실패 `POLICY_REJECTED`(시각 `datePolicyResolved`, 없으면 보류), 해시 있으면 보류. 첫 제출 412 "Blocked by policy"는 실패 `POLICY_BLOCKED`(시각은 BCM이 받은 시각) — 찾기의 다시 보내기에서는 쓰지 않음. 판정은 위험 수용(carry-decisions 9절), 412 문구는 정확히 같을 때만 | DFNS-TX-10, DFNS-TX-09 |
| Solana 받는 주소에 그 토큰 ATA가 없으면 `createDestinationAccount` true로 만든다 — rent는 보내는 지갑(수수료 대납이면 대납자)이 낸다(사용자 2026-12-12). 응답 대조는 이 칸을 보지 않는다(응답 스키마에 선택 칸 — 늘 되돌려 준다는 보장 없음). 없이 보내면 생성 응답부터 `Failed`(DFNS-TX-26) | DFNS-TX-37, DFNS-TX-38 |

Fireblocks:

| 할 일 | 근거 |
|---|---|
| 제출 응답·결과 불명 복구(`externalTxId` 조회·5분 재조회)와 제출 뒤 상태별 해석·실패 하위 상태 — [vendor-error-handling.md](vendor-error-handling.md) 1절의 Fireblocks 칸, 2절 'Fireblocks', 4절 벤더별 차이(옛 프로젝트 코드를 읽은 기록, 지금 규칙은 transfer.md) | FB-IDEMP-02, FB-TX-16 |
| `BLOCKED`는 최종(자금 바로 풀림) | FB-ANS-03 |
| 가스 부족: `FAILED` + `INSUFFICIENT_FUNDS_FOR_FEE`(txHash 빈 값). 잔액 부족도 생성은 200 뒤 실패 | FB-TX-27(가스 부족), FB-TX-07(잔액 부족) · token-direct-test-2026-10-12-o R5 (0046) |
| **체인에서 빠짐**: `DROPPED_BY_BLOCKCHAIN`은 RBF 교체·mempool 제거·노드 거절·재편성 탈락을 모두 뜻함 → 원 거래 하나만 보고 실패로 정하지 않고 시도 사슬 전체로 판정, 단일 시도면 마지막 hash로 `DROPPED`(`DROPPED_BY_CHAIN`) | FB-TX-12, FB-ANS-02 (0044·0064) · `TransferWorkerIntegrationTest` |
| 원·가속 거래 함께 판정: 원 거래는 `DROPPED`, `replacedTxHash`는 첫 조회부터 보임 | FB-TX-23·FB-TX-27·FB-TX-37 · replace-direct-test-2026-10-12-n, internal-move-direct-test-2026-10-13-r (0050) |

## 5. 집금 (sweep.md)

집금 흐름은 [sweep.md](../design/sequences/sweep.md)다(정한 것·남은 것은 그 문서 9절).
- 이 절의 직접 시험 근거는 자동 판단의 근거로 쓰지 않는다. 자동 판단은 [vendor-error-handling.md](vendor-error-handling.md)의 해석만 쓴다.
- 근거 등록 전인 기록은 링크만 둔다.

### 5.1 보통 송금

- 공통 흐름의 자리: 입금 주소가 벤더 송금 API로 옴니버스 주소에 보낸다. 제출·추적·보류는 송금과 같다(sweep.md 3·4절).
- Dfns
  - 가스 자산이 없는 지갑의 USDC 송금은 `Failed`·txHash 없음, reason "INTERNAL_ERROR: insufficient funds"였다(DFNS-TX-11).
  - 다른 시험에서는 생성 응답부터 `Failed`·txHash 없음, reason "insufficient funds for gas * price + value: ..."였고, 가스를 넣은 뒤 새 요청 키로 보낸 송금은 됐다(DFNS-TX-21).
  - 사람 승인자가 거절한 송금은 `Rejected`·txHash 없음이었다(DFNS-TX-12).
- Fireblocks
  - 가스 자산이 없는 vault의 USDC 송금은 `FAILED` + `INSUFFICIENT_FUNDS_FOR_FEE`·txHash 빈 값이었다(FB-TX-27).

### 5.2 가스 채우기

- 공통 흐름의 자리: 집금마다 가스 출처 주소에서 입금 주소로 가스 송금을 하나 만든다(sweep.md 4.1절).
- Dfns
  - 벤더가 가스를 채워 주는 기능의 등록된 근거가 없다. BCM이 가스 송금을 만든다.
  - 같은 지갑에서 동시에 보낸 송금 3건은 nonce를 빈칸 없이 이어 받았고, 생성 응답 순서와 nonce 순서는 달랐다(DFNS-TX-20).
- Fireblocks
  - vault 생성 요청에 `autoFuel` 칸이 있다(FB-VAULT-02).
  - `autoFuel` true로 만든 vault에 토큰을 넣자 Gas Station 탱크 vault에서 그 vault로 가는 가스 자산 충전 거래(`createdBy` "gas-station")가 생겼다(FB-TX-56).
  - 첫 입금 때의 충전 거래는 `BLOCKED`·`BLOCKED_BY_POLICY`였고 다시 시도되지 않았다. 시작자가 gas-station인 `TRANSFER` 규칙이 게시된 뒤의 충전 거래는 `COMPLETED`였고, 충전 뒤 그 vault의 USDC 송금이 됐다. 어느 규칙이 막고 통과시켰는지는 응답에 없다(FB-TX-56).
  - `autoFuel` 없이 만든 vault에는 충전 거래가 없었다(FB-TX-56).
  - 자동 충전을 쓸지, BCM이 가스 송금을 만들지는 6절에 둔다.
  - 같은 vault에서 동시에 만든 거래 3건은 nonce를 빈칸 없이 이어 받았고, 생성 응답 순서와 nonce 순서는 달랐다(FB-TX-41).

### 5.3 벤더 수수료 대납

- 공통 흐름의 자리: 나중 목록이다(sweep.md 3·10절). 입금 주소가 벤더 송금 API로 보내고 수수료는 벤더 대납 지갑이 낸다.
- Dfns
  - Fee Sponsor는 Solana(SOL·SPL)와 EVM(ERC-20 포함)을 지원한다(DFNS-FEE-01 — 공개 글).
  - 문서의 송금 조회 응답에 `feeSponsorId` 칸이 있다(DFNS-TX-16).
  - 온프렘에서 Fee Sponsor를 쓸 수 있는지는 확인된 것이 없다(질문 DQ-11 — 보내지 않음).
  - EVM: ETH 0 지갑이 송금 API에 `feeSponsorId`를 넣어 USDC를 보냈다. 첫 거래에서 지갑이 EIP-7702로 위임됐고 주소는 그대로였다. 수수료는 대납 지갑이 냈다. `feeSponsorId`를 빼면 생성 응답부터 `Failed`였다. 송금 조회 응답에는 최상위 `feeSponsorId` 칸이 없고 `requestBody`에만 있었다(DFNS-FEE-04).
  - Solana: SOL 0 지갑이 `feeSponsorId`를 넣어 USDC를 보냈다. 수수료는 대납 지갑이 냈고, `createDestinationAccount` true면 받는 쪽 ATA rent도 대납 지갑이 냈다. `feeSponsorId`를 빼면 생성 응답부터 `Failed`였다(DFNS-FEE-05).
- Fireblocks
  - EVM: Gasless 설정의 usage가 None이면 `useGasless` 요청이 400(code 1455)이었다. usage를 바꾼 뒤 ETH 0 vault가 `useGasless` true로 USDC를 보냈다. 첫 거래에서 vault가 EIP-7702로 위임됐고 주소는 그대로였다. 수수료는 relay vault가 냈고, relay vault에 `CONTRACT_CALL` 거래가 송금마다 하나 더 생겼다. `useGasless` false면 `FAILED` + `INSUFFICIENT_FUNDS_FOR_FEE`였다(FB-TX-55).
  - Solana: Solana Gasless를 켠 workspace(usage "On by default")에서 SOL 0 vault가 USDC를 보냈다. 수수료는 relay vault가 냈고, 받는 쪽 ATA가 없으면 rent도 relay vault가 냈다. `useGasless` false면 400(code 1402)으로 거래가 만들어지지 않았다(FB-TX-57).

### 5.4 서명 + relayer (ERC-3009·ERC-2612)

- 공통 흐름의 자리: 나중 목록이다(sweep.md 3·10절). 입금 주소는 서명만 하고 relayer가 컨트랙트 호출을 낸다.

| 항목 | Dfns | Fireblocks |
|---|---|---|
| 입금 주소 쪽 기록 | 이동마다 지갑 이력 `Out` 줄(`index` = logIndex)과 `wallet.blockchainevent.detected`. 전송 목록·거래 목록은 0건(DFNS-HIST-08) | 입금 vault 출발 거래 목록에 `TYPED_MESSAGE`만 있고 출금 거래는 없음(FB-TX-47) |
| 받는 쪽(옴니버스) 기록 | 받는 쪽이 Dfns 지갑이면 이력 `In` 줄(DFNS-HIST-08) | workspace 밖 주소가 내면 들어온 거래 하나(`source.type` `UNKNOWN`, `blockchainIndex` = logIndex)(FB-TX-47). 같은 workspace vault가 내면 들어온 거래가 없고 제출 거래의 `networkRecords`에만 있으며 logIndex 칸이 없음(FB-TX-45, FB-TX-48) |
| 묶음 안에서 실패한 호출 | 서명 기록·서명 웹훅만 있고 이동 줄·`detected`가 없음(DFNS-HIST-08) | 등록된 근거가 없다 |
| relayer의 수수료를 벤더가 대납(입금 주소에는 위임 없음) | relayer 지갑의 `UserOperations` + `feeSponsorId`, relayer 지갑이 위임됨(DFNS-FEE-03) | relayer vault의 `useGasless` `CONTRACT_CALL`(FB-TX-46) |
| 서명 막기 | 지갑 태그로 건 `Wallets:Sign` 정책 `Block` — 412, 서명 기록 `Rejected`(DFNS-POL-02) | 등록된 근거가 없다 |
| 서명 승인·거절 | `RequestApproval` — 사람 승인자(DFNS-POL-03), 서비스 계정 승인자(DFNS-POL-05), 승인만 하는 계정(DFNS-POL-07). 요청을 낸 계정의 승인은 403, 기한이 지나면 `Expired`·서명 `Rejected`(DFNS-POL-06) | `TYPED_MESSAGE` 정책 규칙 + Co-Signer 콜백의 `APPROVE`·`REJECT`(FB-COSIGN-04) |
| 승인하는 쪽이 보는 내용 | EIP-712 원문만 있고 받는 주소·금액·토큰을 풀어 둔 칸이 없음(DFNS-POL-04) | 콜백 본문에 EIP-712 원문과 풀어 둔 값(`trustedEnrichment` — 종류·spender·금액·자산)(FB-COSIGN-05) |
| permit 거래의 기록 | [sweep-permit-direct-test-2026-11-06.md](../vendor/questions/sweep-permit-direct-test-2026-11-06.md)(근거 등록 전) | workspace 밖 주소가 낸 permit 거래는 txHash로 찾은 거래가 0건(FB-TX-47) |

- 토큰(벤더 공통)
  - 테스트넷 KRWK: ERC-3009 함수 없음, ERC-2612 있음. EIP-712 도메인은 Ethereum Sepolia "StableCoin"·"1", Base Sepolia "MobBaseCoin"·"1"(KRWK-TOKEN-02). 소수 자릿수 18(KRWK-TOKEN-01).
  - 테스트넷 USDC 컨트랙트 주소·소수 자릿수 6(CIRCLE-USDC-01).
- Multicall3(벤더 공통)
  - `aggregate3`의 호출마다 `allowFailure`가 있고, 호출하는 주소(`msg.sender`)는 Multicall3다(ETH-MULTICALL-01).
  - 주소는 Ethereum·Base와 두 테스트넷에서 같다(ETH-MULTICALL-02).

### 5.5 Solana

- 공통 흐름의 자리: 입금 주소의 토큰 계정에서 옴니버스 주소로 보낸다. 수수료는 입금 주소가 채워 받은 SOL로 내고, 옴니버스 주소의 토큰 계정은 집금 전에 만들어 둔다(sweep.md 3절).
- Dfns
  - 받는 주소에 그 토큰의 ATA가 없으면 `createDestinationAccount` 없이는 생성 응답부터 `Failed`였다. `true`면 보낸 지갑이 ATA를 만들고 rent 754475 lamports와 수수료를 냈다(DFNS-TX-26).
  - 받는 지갑 이력에는 `SplTransfer` `In` 한 줄이었다(DFNS-HIST-09).
- Fireblocks
  - 받는 주소에 ATA가 없으면 보낸 vault가 ATA를 만들고 rent 754475 lamports와 수수료를 냈다. 응답에 `paidRent`가 있었다(FB-TX-49).
  - 토큰 wallet 주소는 그 vault의 SOL 주소와 같고, 만든 직후 ATA는 체인에 없었다(FB-VAULT-25).
  - SOL을 넣은 vault의 토큰 송금은 그 vault가 수수료를 냈다(FB-VAULT-24).
- SOL이 없는 주소의 토큰 송금과 수수료 대납은 5.3절이다(DFNS-FEE-05, FB-TX-57).

## 6. Fireblocks로 정해지면 정할 것

- 집금 가스: vault의 `autoFuel` 칸·Gas Station 자동 충전을 쓸지, BCM이 가스 송금을 만들지(5.2절).

- Co-Signer 콜백 시험을 열지(공유 workspace 정책 규칙 추가·공개 콜백 서버 필요). 질문 FQ-28~31(미문의).
- Gasless 직접 시험 여부(공유 workspace 설정·정책 규칙 필요).
- 운영 쓰기 한도.
- Co-Signer 콜백 재시험 — 콜백 서버 배포 또는 공용 Co-Signer 전용 서버, 응답키 RSA 2048·오류 응답에도 `requestId`.
- Co-Signer 콜백 본문 시험 길 고르기 — 기존 콜백 API user 안(그 팀 동의·기록 접근 필요, 보고서 `report-cosigner-existing.md`) / 우리 콜백 서버 안(요청서 `cosigner-policy-change-request.md`) — 두 파일은 저장소에 없음(옮기기 전 progress.md 때부터).
