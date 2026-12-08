# 어렵게 찾은 예외 처리 체크리스트 (새 프로젝트로 옮길 때, 초안 2026-10-27)

기능을 만들 때 아래 줄마다 "새 코드가 이 경우를 다루나"를 확인한다.
- 근거: evidence ID, 직접 시험 기록(`docs/vendor/questions/*-direct-test-*`), ADR 번호, 지금 시험 이름.
- 지키는 법: 버리는 DB 함수·트리거 대신 무엇으로 지킬지. 표기는 **제약**(CHECK·UNIQUE·FK)·**권한**(UPDATE·DELETE 안 줌)·**조건부 UPDATE**(바뀐 행 수로 판단)·**앱+시험**(앱 규칙 + 그 경우를 재현하는 시험).

## 1. 벤더 공통 (상태 해석·멱등·오류)

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | 등록 목록에 없는 벤더 상태 → "진행 중"이 아니라 판단 불가(보류) | FB-TX-16, DFNS-TX-10 · `TransferPortContract` | 앱+시험(공통 계약 시험) |
| ☐ | 생성 응답 유실(시간 초과·5xx) → 다시 만들지 말고 결과 불명, 등록된 방법으로 조회해 그 하나를 이어받음 | FB-TX-06, DFNS-ANS-30 · fb-direct-test-2026-10-07-fq06-07-12 | 앱+시험(공통 계약) → 바뀜(사용자 2026-11-26): 레그 하나인 송금만. 레그 둘 이상 묶음은 제출 결과를 모르면 재전송·조회 없이 바로 `UNKNOWN_OUTCOME` 보류, 보류 뒤에도 재조회 없음 |
| ☐ | 조회 결과 "없음"(404)은 안 만들어졌다는 증거가 아님 | FB-IDEMP-05 · `WalletProvisioningPortContract` | 앱+시험 |
| ☐ | 문서에 나온 거절만 확정 실패, 나머지 4xx·깨진 응답은 결과 불명 | FB-ERR-01 · `FireblocksErrorClassificationTest` | 앱+시험(어댑터 안 분류표) |
| ☐ | Fireblocks `Idempotency-Key`는 본문이 달라도 첫 응답을 그대로 줌(오류 응답도 24시간) → 내용 비교는 BCM이 함. 거래 생성에는 이 헤더를 싣지 않고 `externalTxId`만 | FB-IDEMP-03·FB-IDEMP-04, FB-TX-26 · fb-direct-test-2026-10-06-fq14, token-direct-test-2026-10-12-o | 앱+시험 |
| ☐ | Fireblocks 같은 `externalTxId` 재사용 → 400 code 1438(끝난 거래도). 직접 시험 관찰뿐이라 판정에 쓰지 않음 | FB-TX-06, FB-IDEMP-05 (0065) | 앱+시험(1438은 결과 불명으로) |
| ☐ | Dfns `externalId`: 같은 본문 200(기존 것), 다른 본문 409, 범위는 조직 전체·기한 없음 → 실패한 출금을 다시 하려면 새 id | DFNS-IDEMP-01, DFNS-ANS-31 · dfns-direct-test-2026-10-12-p R4 | 앱+시험 |
| ☐ | **Dfns SDK가 2xx 상태 코드를 버리고 본문만 줌**, 원인 예외는 httpStatus 0 → 200/201로 "새로 만듦"을 구분하지 말고 응답 칸으로 대조 | DFNS-SDK-05·DFNS-SDK-06 (0065) | 앱+시험(어댑터) |
| ☐ | 다른 지갑·다른 거래의 응답이 옴 → 결과 불명 | `DfnsTransferTest`, `FireblocksTransferTest` | 앱+시험 |
| ☐ | 429 → Retry-After + 지수 백오프, 한도는 workspace 전체가 같이 씀(연결 환경 × endpoint 공통 하한). 재고 채우기는 예외 — 벤더 연결 환경 하나의 채우기 lease로 기다림(lease 만료 = 지금 + `Retry-After`, 모르면 60초, 아래 '재고 채우기 벤더 한도 초과' 줄·account.md 3.2절) | FB-ANS-05 (0048) · `RecoverRetryTest` | 앱+시험 |
| ☐ | 벤더 사유 문자열·비밀이 로그·DB·조회 API로 새지 않음 | `TransferApiTest`("a reflected long secret…") | 앱+시험(`Secret` 타입) |

## 2. 웹훅·입력 수신

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | 서명은 받은 원문 바이트로 검증. 다시 직렬화한 본문·1바이트 다름·서명 헤더 없음/둘 → 거절 | FB-WH-06·FB-WH-10, DFNS-WH-01·DFNS-WH-08, DFNS-ANS-15 (0038) · `WebhookPortContract` | 앱+시험(공통 계약) |
| ☐ | 순서 보장 없음, 재전송은 같은 id·같은 바이트, Dfns는 확정된 이동의 웹훅이 최대 약 50초 늦음 → 도착 순서에 기대지 않음 | FB-WH-05, DFNS-WH-05·DFNS-WH-07, DFNS-ANS-20 · dfns-direct-test-2026-10-10-g | 앱+시험 |
| ☐ | 같은 전달 id 중복 → 한 번만(at-least-once) | (0006) | **제약** UNIQUE `(origin, deliveryId)` |
| ☐ | Dfns 전달 id를 못 읽음(`retryOf` 보장 없음) → 보류 | DFNS-WH-04 · `DfnsWebhookDecoderTest` | 앱+시험 |
| ☐ | 해석 불가 본문·다른 테넌트/workspace 본문 → 예외 던지지 말고 입력째 보류 | `InputDecoderPortContract`, `FireblocksWebhookDecoderTest` | 앱+시험 |
| ☐ | 웹훅 원문은 고치지 않음 | (0034) | **권한**(웹훅 앱에 INSERT만) |
| ☐ | Fireblocks resend_by_query: 최근 72시간·한 번 24시간 이하, 창은 createdAt 기준 양 끝 포함, 시작=끝이면 400, 도착은 최대 58초 늦음 | FB-WH-04·FB-WH-08·FB-WH-12 · fb-direct-test-2026-10-23-q · `ResendBackfillIntegrationTest` | 앱+시험 |
| ☐ | Dfns 놓친 웹훅: `deliveryFailed=true` 목록을 끝까지(재시도 중 포함), 이미 원문이 있으면 회수 안 함 | DFNS-WH-05·DFNS-WH-09·DFNS-WH-12 (0039) | 앱+시험 |
| ☐ | 이력 페이지가 비었거나 깨짐 → "마지막 페이지"로 오인하지 않음, 잘못된 커서는 끝도 커서도 아님 | `BackfillPortContract` | 앱+시험 |

## 3. 계정·주소 발급

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | Fireblocks 자산 wallet 재생성 → 1026(400), 기존 것을 안 돌려줌 → 조회로 이어받음 → 바뀜: 2단계 복구 조회 없음(사용자 2026-11-30, account.md 3.2·3.3절) — 1026도 성공 확인 못 함(연결 전 재고는 버림). 연결된 재고는 1026 뒤 그 vault 자산 wallet 주소를 한 번 조회해 딱 하나·주소 같음이면 저장(account.md 3.3절) | FB-VAULT-03 · `FireblocksAssetWalletRecoveryTest` | 앱+시험 |
| ☐ | 만들 자산 목록 조합의 Fireblocks asset id를 환경별 자산 파일에서 바꿈 → 옛 id로 만든 wallet을 새 id의 보강 완료로 세지 않게 기동 거절(자산 행에 저장한 asset id와 대조) — 시험: 옛 id로 재고를 채운 뒤 새 id를 넣고 기동 | 사용자 결정 2026-11-30 · account.md 5.6절 | 앱+시험(기동 검사) |
| ☐ | 생성에 멱등이 없음: Fireblocks 키가 다르면 vault 둘, Dfns 같은 name·externalId로 키·지갑 중복 → 1단계 Fireblocks bulk는 이름 조회 복구 없음 — 작업 id 없이 24시간이 지나면 벤더 호출 없이 만드는 중 재고(PENDING)·경보(사용자 2026-12-02), 이름은 그 작업의 Success 응답 안에서만 맞추고 여럿이면 만드는 중 재고·경보(account.md 3.1절). 2단계는 연결 전 재고면 조회하지 않고, 연결된 재고는 '이미 있음' 거절 때만 한 번 조회(딱 하나·주소 같음일 때만 저장) — 지갑이 둘 생기면 먼저 완료로 확인된 하나만 저장하고 나머지는 기록만(3.3절) | FB-VAULT-09, DFNS-ANS-14, DFNS-WALLET-03, DFNS-KEY-01·DFNS-KEY-02·DFNS-KEY-03 (0016·0027) · dfns-direct-test-2026-10-06 T3 · `DfnsKeyReuseTest` | 앱+시험 |
| ☐ | Dfns 같은 키·같은 네트워크 지갑 재생성 → SaaS sandbox EthereumSepolia에서 400, SDK 오류 코드 없음(원 본문 미확인 — "이미 있음" 구분 불가) → 판단 불가 → 연결된 재고 보강의 오류 코드 없는 400이면 그 키의 지갑 목록을 한 번 조회(사용자 결정 2026-11-30, account.md 3.3절) | DFNS-WALLET-11 · dfns-direct-test-2026-10-06 T4 | 앱+시험 |
| ☐ | Dfns 지갑 하나를 지우면 키와 그 키의 모든 지갑이 지워짐 → BCM은 지우지 않음 | DFNS-WALLET-07 | 앱 규칙(삭제 호출 없음) |
| ☐ | 조회 "없음"을 바로 믿지 않음 — 1단계 bulk는 이름 조회 복구 없음(사용자 2026-12-02). 2단계는 '없음'으로 새로 만들지 않음: 연결된 재고 '이미 있음'(1026) 뒤 그 vault의 자산 wallet 주소 목록이 비면 경보·다음에 맡을 때 다시 생성, 2단계 복구 조회 없음(사용자 2026-11-30, account.md 3.2·3.3절) | FB-VAULT-04 | 앱+시험 |
| ☐ | 주소 조회가 애매(중복 주소) → 고르지 말고 그 자원 실패(재고 운영 처리) → 바뀜: 1단계 bulk는 이름 조회 복구 없음(작업 Success 응답 안 이름이 여럿이면 만드는 중 재고(PENDING)·경보, 사용자 2026-12-02), 2단계 '이미 있음' 뒤 조회는 여럿이면 경보·다음에 맡을 때 다시(account.md 3.3절) | `ProvisioningWorkerIntegrationTest` | 앱+시험 |
| ☐ | 재고 채우기 장애 구간: 호출을 적어 커밋한 뒤 보내기 전 / 벤더 처리 뒤 기록 전 / lease 잃은 뒤 응답 → 각각 복구(2단계는 저장된 응답 기록으로 판단, 완료 응답이 없으면 성공 확인 못 함 — account.md 3.2절) | `ProvisioningWorkerIntegrationTest`(crash window) | **조건부 UPDATE**(lease 토큰 대조) + 시험 |
| ☐ | 형식에 안 맞는 벤더 주소 → 판단 불가 → 2단계는 성공 확인 못 함(연결 전 재고는 버림, 연결된 재고는 새 요청 — account.md 3.2절) | FB-VAULT-01 (0018) · `ChainAddressTest` | 앱+시험 |
| ☐ | 벤더 지갑 상태 칸은 관찰로만, 판단에 쓰지 않음 | (0022) · `WalletProvisioningPortContract` | 앱+시험 |
| ☐ | 한 네트워크 주소는 한 계정에만, 콜드 계정엔 발급 주소 없음 | (0010) · 옛 `bcm_fn_rsrc_owner_match`·`bcm_fn_addr_m_no_cold` | **제약** UNIQUE `(network, address)` + 앱+시험(콜드) |
| ☐ | 출금 출발 주소는 Pool에서 막히지 않고 원장 잔고 ≥ 출금액인 것을 돌아가며 — 동시 접수는 서로 다른 주소, 그런 주소가 없으면 가장 오래된 것을 고르고 경보 | 사용자 결정 2026-10-30·11-02 | **조건부 UPDATE**(읽은 배정 시각과 같을 때만, 0행이면 다시 고름) + 앱+시험 |
| ☐ | 제출 전 출금 보내는 주소의 원장 잔고 < 출금액 → 보내지 않고 `REQUESTED`로 기다림·경보(주소 포함), 주기마다 다시 봄, 주소는 바꾸지 않음 | 사용자 결정 2026-11-02 | 앱+시험 |
| ☐ | 처음 연결할 완성 재고(READY)(연 자산이 그 재고에 다 있는 것)가 없음 → 발급 503 `ADDRESS_STOCK_UNAVAILABLE`(아무것도 바꾸지 않음)·경보, 벤더로 바로 만들지 않음. 보강 중에도 이미 연결된 계정의 발급은 연 자산 목록으로 200 | 사용자 결정 2026-10-28·11-27 | 앱+시험 |
| ☐ | 같은 계정 발급이 동시에 → 계정 행 잠금으로 하나씩, 재고는 하나만 연결 | 사용자 결정 2026-10-28 | 행 잠금 + **조건부 UPDATE**(완성 재고(READY)만) + 시험 |
| ☐ | 만들 자산 목록에 조합을 더함 → scheduler가 완성 재고(READY)와 연결된 계정 모두 보강, 다 끝나면 연 자산 목록(`GET /assets`)에 올림. 그 전 그 조합은 목록·주소 조회에 없고, 연결된 계정 주소로 그 전에 처음 관찰한 입금은 기록만(운영자 처리), 같은 (네트워크, txHash, 받는 주소, 자산)의 레그는 열린 뒤 처음 관찰한 것도 모두 기록만(같은 거래에 같은 주소·자산 레그가 여럿이어도) | 사용자 결정 2026-10-28 | 앱+시험 |
| ☐ | 만드는 중 재고(PENDING)가 재고에 적어 둔 (네트워크, 자산)을 다 만들지 못함 → 완성 재고(READY)로 바꾸지 않음(완성 재고의 보강은 account.md 3.5절), 2단계가 완료 아니면 같은 트랜잭션에서 그 재고를 버림(만드는 중·완성 재고(PENDING·READY), 한도 초과 429는 제외 — 아래 429 줄). 계정에 준 재고(ASSIGNED) 보강은 버리지 않고, 일반 실패는 다음에 맡을 때 새 요청, '이미 있음' 거절(Fireblocks 1026, Dfns 오류 코드 없는 400)은 이번에 맡은 동안 한 번 조회해 딱 하나·주소 같음일 때만 저장(account.md 3.2·3.3절). 1단계 멈춤은 운영자 처리 | 사용자 결정 2026-10-28·11-30 | 앱+시험 |
| ☐ | 재고 하나를 두 계정에 연결 → 막음 | 사용자 결정 2026-10-28 → 바뀜(사용자 2026-12-01): 연결은 계정 주소 표(account.md 5.9절) | 조건부 UPDATE(완성 재고(READY)만) + **제약** 계정 주소 UNIQUE(네트워크, 주소)·출처 재고 복합 FK + 시험 |
| ☐ | 재고 채우기 응답 유실 → Fireblocks는 24시간 안 같은 Idempotency-Key 재전송, 그 뒤엔 다시 보내지 않고 만드는 중 재고(PENDING)·경보(운영자 처리, 사용자 2026-12-02 — 이름 조회 복구 뺌), Dfns bulk는 멱등 키가 없어 다시 보내지 않고 PENDING·경보, 작업 id가 있으면 조회·이름 번호로 맞추기 — 못 맞추면 PENDING·경보 | FB-IDEMP-01 · FB-VAULT-08 · DFNS-WALLET-22 | 앱+시험 |
| ☐ | 재고 채우기 벤더 한도 초과(429) → 재고를 버리지 않음: `CREATE` 결과 `FAILED`·재고 상태 그대로, 이번에 맡은 동안의 남은 벤더 호출 멈춤, lease 만료를 지금 + `Retry-After`(모르면 60초)로, 대기 뒤 다음에 맡을 때 그 재고가 지금 PENDING·READY·ASSIGNED이고 자원이 없으면 새 요청(Fireblocks 새 Idempotency-Key, 대기 중 버린 재고(DISCARDED)면 보내지 않음). 목록 조회(Dfns 작업 지갑 목록·'이미 있음' 뒤 조회)는 이어 읽지 않음 — 한 번 맡은 동안에 첫 쪽부터 끝까지 읽고, 중간에 429·오류·응답 없음·같은 커서면 읽은 것을 버리고 다음에 맡을 때(429는 대기 뒤) 다시 시작(작업 지갑 목록은 첫 쪽부터, '이미 있음' 뒤 조회는 만들기부터), 끝까지 읽은 뒤에만 기록·판단(사용자 2026-12-03, account.md 5.7절). 다시 보내 '이미 있음'이면 만드는 중·완성 재고(PENDING·READY) 버림. bulk 시작은 새 요청을 만들지 않음(사용자 2026-12-02, account.md 3.1·3.2절) | FB-VAULT-03 · DFNS-WALLET-07 · FB-IDEMP-01 | 앱+시험 |
| ☐ | 재고 채우기가 겹침 → 벤더마다 하나만, 아직 만드는 중인 재고(PENDING)는 완성 재고(READY) 수와 상관없이 새로 넣지 않고 이어서 처리한다(벤더 작업이 아직 도는 중이면 다음 주기에 다시). lease(잡은 때 + 5분, 연장 없음) 만료 1분 전부터 새 벤더 호출을 시작하지 않고 반영 뒤 해제(벤더 호출 시간 한도 1분 미만, 기동 검사 — account.md 3.1·5.10절) | 사용자 결정 2026-10-28·12-03 | 조건부 UPDATE(재고 채우기 lease) + 시험 |
| ☐ | 연결 전 재고 주소로 입금(자산·연 자산 목록과 상관없이, 판단할 때 재고가 PENDING·READY·DISCARDED, 시각 비교 없음) → 이벤트 없이 관찰 기록만(처리 방법은 나중)과 운영 경보(폐기할 때·이미 버린 재고(DISCARDED) 주소 입금 때, 사용자 2026-12-02), 만드는 중·완성 재고(PENDING·READY)면 그 재고 폐기(이후 완성 재고·발급으로 가지 않음), 폐기가 0행이면 상태를 다시 읽어 계정에 준 재고(ASSIGNED)(그 사이 연결)는 계정 주소를 다시 읽고 deposit.md 3.2절 표를 처음부터 적용(6번 입금일 때만 그 계정·풀에 귀속, 사용자 2026-12-01), 버린 재고(DISCARDED, scheduler 2단계 실패 등으로 먼저 폐기)는 관찰 기록만 — 폐기는 `상태 IN (PENDING, READY)`, 연결은 `상태 = READY` 조건부 UPDATE. 버린 재고 주소의 관찰·기록은 계속. 주소 저장 전 입금 등 세부는 F4(account.md 3.6절 요구 목록) | 사용자 결정 2026-10-28·10-30·11-30 | 조건부 UPDATE + 앱+시험 |

## 4. 입금

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | Dfns 확정은 지연 블록(Ethereum 12·Base 10) 뒤 `Confirmed`. `Included`는 입금중(`CONFIRMED`)으로만 받고 확정 처리하지 않음(온프렘 설정, DQ-38). `Included`가 없으면 처음 관찰이 곧 확정, `CONFIRMED`·`FINALIZED` 둘을 한 번에 | DFNS-CONF-01·DFNS-CONF-02·DFNS-CONF-03, DFNS-NET-04 · dfns-direct-test-2026-10-11-k (0005·0041) | 앱+시험 |
| ☐ | Fireblocks 블록 포함은 `CONFIRMING` + `blockInfo` + 확인 수 1 이상일 때만(`CONFIRMING`인데 mempool인 경우 있음) | FB-TX-16·FB-TX-35 · fb-direct-test-2026-10-10-h, replace-direct-test-2026-10-12-n R2 (0064) | 앱+시험 |
| ☐ | 한 거래 안의 여러 이동 → 레그 번호로 나눔(FB `blockchainIndex`·Dfns `index` = logIndex). native 최상위 value엔 번호 없음 → 관찰 키 `top` | FB-TX-20·FB-TX-21·FB-TX-28, DFNS-HIST-04·DFNS-HIST-05·DFNS-HIST-07 · fb-direct-test-2026-10-11-j, native-deposit-direct-test-2026-10-11-l | 앱+시험 + **제약** UNIQUE `(network, txHash, 순번)` |
| ☐ | **블록 바뀜**: FB는 `CONFIRMING` 그대로 `blockInfo`만 바뀜 → 확정 전이면 같은 BCTX를 이어 씀, 확정 뒤면 보류(`REINCLUDED_AFTER_FINAL`) | FB-ANS-01·FB-ANS-02, FQ-13 회신 (0037) · `DepositRulesTest` | 앱+시험(옛 `bcm_fn_chn_tx_verify` 대신) |
| ☐ | Dfns엔 블록 해시가 없어 같은 높이 다른 블록을 구분 못함 → 지연 블록보다 얕은 재편성은 영향 없다는 회신에 기댐 | DQ-15 (0038) | 앱 규칙(블록 해시 비교를 Dfns엔 요구 안 함) |
| ☐ | **확정 뒤 되돌림** → 이벤트·전이·원장 없이 `REVERSED_AFTER_FINAL` 보류·경보(CORE 약속: 되돌림 이벤트 없음) | FB-ANS-03 (0064) · `DepositProcessingIntegrationTest` | 앱+시험 |
| ☐ | 들어온 거래 `REJECTED`는 최종 아님(동결·해제 가능) | FB-TX-01 (0006·0033) | 앱+시험 |
| ☐ | **AML 동결 하위 상태 셋** → 입력째 `SCREENING_HELD` 보류, 입금을 만들거나 바꾸지 않음(입금중이면 그대로), 원장·이벤트 없음, 뒤 알림은 막지 않음 | FB-TX-40 · `FireblocksWebhookDecoderTest`("a frozen incoming transfer…") | 앱+시험 + **제약** 보류 사유 CHECK |
| ☐ | 금액은 문자열로 받고 카탈로그 자릿수에 정확히 맞을 때만, 안 맞으면 보류. deprecated 숫자 칸 안 씀 | FB-TX-18·FB-TX-19 · fb-direct-test-2026-10-11-amount | 앱+시험 |
| ☐ | **관리 밖 자산**(그 네트워크의 자산 목록에 없음 — 가스 자산(EVM은 ETH, Solana는 SOL)·모르는 토큰) → 이벤트·보류 없이 관찰 기록만, 같은 거래의 USDC 처리를 막지 않음(관리 여부를 먼저 가림) | (0049) · `UnmanagedAssetDepositIntegrationTest` | 앱+시험 |
| ☐ | wallet을 안 만든 자산도 Fireblocks vault에 입금 반영됨 | FB-VAULT-12, FB-TX-08 · fb-direct-test-2026-10-07-fq17 | 앱+시험(관리 밖 관찰로) |
| ☐ | 같은 거래·블록·레그 키인데 이동 내용이 다름 → 보류(`CONFLICTING_FACTS`). 관찰의 앞뒤를 시각으로 가리지 않음 — Fireblocks 관찰이 다른 블록·빠짐이면 단건 조회 응답으로 판단 | FB-ANS-04 · `DepositRulesTest` | 앱+시험 |
| ☐ | BCM끼리 이동 → 입금 아님(내부 이동에 붙임), 보낸 주소 모름 → `RECEIPT_NO_SENDER` 보류 | (0061 3절) | 앱+시험 |
| ☐ | 내부 이동 받는 쪽은 BCM이 낸 내부 이동인지만 봄(블록·레그·금액 대조 없음, 2026-11-02 바뀜): txHash로 있으면 끝, 없으면 같은 보낸·받는 주소·자산의 열린 내부 이동에 송금 재확인 요청(받는 쪽 거래가 txHash 저장보다 먼저 올 수 있음), 둘 다 없으면 `INTERNAL_RECEIPT` 보류 | FB-TX-28·FB-TX-30·FB-TX-31 | 앱+시험 |
| ☐ | Fireblocks 목록 조회 after·before는 생성 시각 기준 → 창 밖에서 바뀐 거래는 단건 조회로 쫓음 | FB-ANS-04 | 앱+시험 |
| ☐ | 입금 레그가 닫히면 바뀌지 않음 | 옛 `bcm_fn_dpst_m_guard` | **조건부 UPDATE**(`WHERE 상태 = 열림`) |

## 5. 송금

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | **결과 불명 → 새로 만들지 않고 벤더 송금 조회**(레그 하나인 송금만 — FB는 벤더 요청 키로 조회, Dfns는 같은 벤더 요청 키로 저장한 요청을 다시 보내 기존 것을 받음 — DFNS-ANS-30, 응답 칸으로 대조. 레그 둘 이상 묶음은 재전송·조회 없이 바로 `UNKNOWN_OUTCOME` 보류, 2026-11-26). 조회 일시 오류는 5초부터 두 배씩 최대 5분, 넘으면 `UNKNOWN_OUTCOME` 보류. 그동안 상태 그대로·이벤트 없음 | (0044·0070 11절) · `RecoverRetryTest`, `TransferWorkerIntegrationTest` | 앱+시험 |
| ☐ | "제출 기록" 커밋 뒤 멈춤 → 다시 보내지 않고 복구만. 넘겨받은 뒤 늦게 온 옛 실행자 결과는 거절 | (0068) · `TransferWorkerIntegrationTest` | **조건부 UPDATE**(제출 기록은 `WHERE 상태=REQUESTED AND 제출 기록 없음`, 결과는 lease 토큰 대조) |
| ☐ | **같은 키 다른 내용 → 409**(기존 `bcTxId` 함께), 금액은 값으로 비교, 다른 흐름의 같은 키도 409. 키 비교가 규칙 검사보다 먼저 | (0044·0072) · `WithdrawalsApiTest`, `TransferApiTest` | **제약** UNIQUE `req_key` + 내용 해시(흐름 표지 포함) 비교 + 시험 |
| ☐ | 다른 release에서 준비한 요청·새로 준비한 것과 다른 요청 → 보내지 않고 보류 | `TransferWorkerIntegrationTest`, `TransferPreparePortContract` | 앱+시험 |
| ☐ | Dfns `Failed`: txHash 없음 = nonce 풀린 실패, 있음 = revert 후보. "duplicate transaction"으로 시작하면 바로 보류. txHash가 있어도 reason이 "nonce too low"면 revert로 읽지 않고 보류(같은 nonce의 다른 거래에 밀려남 — 우리 가속이면 아래 원·가속 판정) | DFNS-TX-01, DFNS-ANS-29, DFNS-TX-23, DQ-04 · `TransferRulesTest` | 앱+시험 |
| ☐ | Dfns revert는 F만큼 기다려 보낸 지갑 이력을 끝까지 확인, 출금 사건이 없을 때만 `FAILED`(`ONCHAIN_REVERTED`). 읽다 만 이력은 "없음"이 아님 | DFNS-ANS-29, DFNS-HIST-01·DFNS-HIST-03 (0047) · `DfnsRevertCheckTest` | 앱+시험(옛 `bcm_fn_trf_rvrt_fail_verify` 대신) |
| ☐ | Dfns 정책: 승인 거절 `Rejected` + txHash 없음 → `FAILED`. Block 정책은 412인데 전송 id가 남고 `Rejected` → 첫 제출 + 정확한 문구일 때만 `FAILED`, 복구 중엔 이 규칙 안 씀 | DFNS-TX-12 · dfns-direct-test-2026-10-12-p R2·R5·R8 (0045) | 앱+시험 |
| ☐ | Fireblocks `BLOCKED`는 최종(자금 바로 풀림) | FB-ANS-03 | 앱+시험 |
| ☐ | 가스 부족: FB `FAILED` + `INSUFFICIENT_FUNDS_FOR_FEE`(txHash 빈 값), Dfns `Failed` "INTERNAL_ERROR: insufficient funds". 잔액 부족도 생성은 200 뒤 실패 | FB-TX-07 · token-direct-test-2026-10-12-o R5 (0046) | 앱+시험 |
| ☐ | **체인에서 빠짐**: FB `DROPPED_BY_BLOCKCHAIN`은 RBF 교체·mempool 제거·노드 거절·재편성 탈락을 모두 뜻함 → 원 거래 하나만 보고 실패로 정하지 않고 시도 사슬 전체로 판정, 단일 시도면 마지막 hash로 `DROPPED`(`DROPPED_BY_CHAIN`) | FB-TX-12, FB-ANS-02 (0044·0064) · `TransferWorkerIntegrationTest` | 앱+시험 |
| ☐ | **원·가속 거래 함께 판정**(가속은 나중이지만 판정은 처음부터): Dfns 원 전송은 `Broadcasted`에 머물거나 "nonce too low"로 `Failed`, 원 전송이 이길 수도 있음. 둘 다 `Confirmed`·hash 다름 → 보류. FB 원 거래는 `DROPPED`, `replacedTxHash`는 첫 조회부터 보임 | DFNS-TX-07·DFNS-TX-11·DFNS-TX-14·DFNS-TX-19, FB-TX-23·FB-TX-27·FB-TX-37 · replace-direct-test-2026-10-12-n, internal-move-direct-test-2026-10-13-r (0050) · `TransferRulesTest` | 앱+시험 |
| ☐ | Dfns 전송 `Confirmed`는 블록 포함일 뿐, 확정 신호는 `wallet.transfer.confirmed`, 블록 뒤 약 72~86초 늦게 보임 | DFNS-CONF-02, DFNS-TX-18, DFNS-ANS-32 | 앱+시험 |
| ☐ | 해시 없는 종결·해시 바뀜(`TX_HASH_CHANGED`)·벤더 시각 없음 → 보류 | `TransferRulesTest` | 앱+시험 |
| ☐ | 웹훅 본문 상태로 판정하지 않고 그 시도의 다음 확인 시각만 당김 | (0048) | **조건부 UPDATE**(`next_check_at`만) |
| ☐ | 보류된 송금 → 보류 확인 간격마다 벤더 재조회, 등록된 종결을 보면 반영·보류 풂(사람이 닫는 경로 없음, 사용자 2026-10-30). 예외: 제출 결과를 모르는 묶음(레그 둘 이상)은 재조회하지 않음 — 보류 확인 주기가 지나도 벤더 호출 수가 늘지 않아야 함(2026-11-26) | 사용자 결정 2026-10-30 | **조건부 UPDATE**(`WHERE 종결 아님`) + 시험 |
| ☐ | 종결 상태는 바뀌지 않음, 전이는 쌓기만 | 옛 `bcm_fn_trf_m_guard`·`bcm_fn_trf_trns_l_guard` | **조건부 UPDATE** + **권한**(전이 표 UPDATE·DELETE 없음) |
| ☐ | 송금 행과 전이 기록이 어긋나지 않음 | 옛 `bcm_fn_trf_state_verify` | 앱(같은 트랜잭션) + 시험 |
| ☐ | 출금 받는 주소가 BCM·콜드 주소 → 400, 출금 Pool 없음 → `SOURCE_NOT_FOUND` | (0072) · `WithdrawalsApiTest` | 앱+시험 |
| ☐ | 내부 이동은 계정 쌍을 제한하지 않고 같은 계정만 거절(`SAME_ACCOUNT`, 2026-11-24 — 옛 쌍 제약 없앰) | 옛 `bcm_fn_trf_m_guard`(0024) | 앱+시험 |

## 6. 원장

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | 원장은 확정 이벤트와 같은 트랜잭션에서, 이벤트에 원장 줄이 빠지지 않음 | (0053) · 옛 `bcm_fn_ldgr_otbx_verify` | 앱(한 메서드에서 둘 다) + 시험 |
| ☐ | 같은 (이벤트 id, 레그, 사유) 두 번 반영 안 됨(내부 이동은 같은 레그에 OUT·IN 두 줄) | (0053) | **제약** UNIQUE |
| ☐ | 내역은 쌓기만(원장 번호는 11-27에 없앰 — CORE 이어 읽기 없음) | 옛 `bcm_fn_addr_bal_l_guard`·`_m_guard` | **권한**(내역 UPDATE·DELETE 없음) |
| ☐ | 음수 잔고 → 막지 않고 경보 | (0053) | 앱+시험 |
| ☐ | 금액 변환이 한 곳만 빠져도 CORE가 10^n배로 읽음 → 칸마다 값 단언 | (0057) · `AsyncApiSpecTest`, `RelayIntegrationTest` | 앱+시험(옛 DB 변환 대조 대신) |

## 7. 운영

| ☐ | 경우 → 처리 | 근거 | 지키는 법 |
|---|---|---|---|
| ☐ | 비상 정지 중 새 송금 503, 복구·다시 읽기는 계속, 정지 행을 못 읽으면 쓰지 않음 | (0055) · `TransferHaltApiTest` | 송금 INSERT를 `INSERT … SELECT … WHERE 정지 아님`으로 + 시험(옛 `bcm_fn_trf_hlt_guard` 대신) |
| ☐ | 정지 전에 제출 기록이 커밋된 송금은 정지 뒤에도 나갈 수 있음(위험 수용), 제출 기록 뒤엔 정지를 다시 보지 않음 | (0055) | 앱+시험(문서화된 경계) |
| ☐ | 늦게 온 정지 해제 요청 → `version` 대조로 409 | (0055) | **조건부 UPDATE**(`WHERE version = ?`) |
| ☐ | 보류는 지우지 않고, 같은 입력을 다시 받아도 두 번 보류하지 않음 | 옛 `bcm_fn_hold_l_guard` | **제약** UNIQUE(입력 식별자) + **권한**(DELETE 없음) |
| ☐ | 데드락·직렬화 실패만 일시 오류, 연속이면 경보 | `TransientFailureTest` | 앱+시험 |

## 8. 이번에 버리는 것 (다룰 필요가 없는 이유)

- release 전환·이전 release 차단(`bcm_fn_rls_*`): 첫 배포 전이고 배포 방식에 맞춰 나중에 정함.
- 자동 가속 막힘 판단·수수료 상한(FB-TX-38·FB-TX-39, `StallRulesTest`): 자동 가속이 나중 목록.
- 온체인 대사(커서 hash 바뀜 정지, RPC 불완전 ≠ 없음, 일일 마감 cutoff): 대사·마감이 나중 목록. 그때 ETH-RPC-09·chain-rpc-direct-test-2026-10-15·16 다시 봄.
- 벤더 자원 모양 DB 대조(`bcm_fn_vndr_rsrc_m_shape`): 능력 장치를 버림, 대신 **제약** FK로 계정·네트워크 귀속만.
