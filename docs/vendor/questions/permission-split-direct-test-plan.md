# 계획 — 직접 시험: 앱별 벤더 권한 나누기 (2026-10-17, 실행 전)

> ADR-0058(앱 분리 — 확정 작업 중) 확인 7(사용자 결정 2026-10-17 "추천대로")의 확인 재료다. 앱을 나눌 때 벤더 쪽에서도 "자금 이동은 송금 앱의 자격 증명만" 되게 할 수 있는지 본다. 확인되지 않은 벤더에서는 나눈 배치를 켜지 않는다(같은 결정).
> 상태: 승인됨(사용자 2026-10-17 — 5절 1~4 모두), 시험 도구 만듦(6절), 실행 전. 실호출은 사용자 셸에서 한다(벤더 sandbox 실호출 규칙).
> 1절의 등록안 P1~P5는 원문과 대조해 등록했다 — P1 DFNS-PERM-01, P2 DFNS-PERM-02, P3 DFNS-WH-15, P4 FB-PERM-01, P5 FB-PERM-02.
> 이 시험은 "벤더가 권한으로 자금 이동을 막아 주는가"의 대표 경우만 본다. 앱별로 쓰는 벤더 호출 전부(구현 세션이 정리 중)의 허용 여부를 다 보는 것은 아니며, 이것만으로 앱 분리 검증이 끝났다고 보지 않는다.

## 1. 문서로 확인한 것 (근거 등록안)

| 안 | 벤더 | 사실 | 출처 |
|---|---|---|---|
| P1 | Dfns | 엔드포인트마다 필요한 권한이 따로 적혀 있다 — Transfer Asset `Wallets:Transfers:Create`(+`feeSponsorId`가 있으면 `FeeSponsors:Use`), Speed Up `Wallets:Transactions:Create`·`Wallets:Transfers:Read`, Get Transfer `Wallets:Transfers:Read`, Create Wallet `Wallets:Create`(+새 키면 `Keys:Create`, 기존 키 재사용이면 `Keys:Reuse`), Get Wallet History `Wallets:Read`, List Webhook Events `Webhooks:Events:Read` | 각 API 문서의 "Required Permissions" — [transfer-asset](https://docs.dfns.co/api-reference/wallets/transfer-asset), [speed-up-transfer](https://docs.dfns.co/api-reference/wallets/speed-up-transfer), [get-transfer](https://docs.dfns.co/api-reference/wallets/get-transfer), [create-wallet](https://docs.dfns.co/api-reference/wallets/create-wallet), [get-wallet-history](https://docs.dfns.co/api-reference/wallets/get-wallet-history), [list-webhook-events](https://docs.dfns.co/api-reference/webhooks/list-webhook-events) |
| P2 | Dfns | 권한은 user·서비스 계정·PAT에 준다. 승인이 필요한 경우 202로 대기 중 변경 요청을 돌려준다 | [assign-permission](https://docs.dfns.co/api-reference/permissions/assign-permission) |
| P3 | Dfns | 웹훅을 손으로 다시 보내게 하는 API는 없다("there is no endpoint to manually trigger a webhook retry"). 자동 재시도는 "up to 5 total attempts over 24 hours" | [webhook-events](https://docs.dfns.co/api-reference/webhook-events) |
| P4 | Fireblocks | 명세의 "Endpoint Permission" 줄 — vault 계정 만들기·vault asset 만들기·거래 drop은 "Admin, Non-Signing Admin, Signer, Approver, Editor", 웹훅 재전송(`resend_by_query`)은 "Owner, Admin, Non-Signing Admin, Editor, Signer". 거래 만들기(`POST /transactions`)에는 이 줄이 없다 | [Fireblocks Java SDK v34.0.0 OpenAPI](https://raw.githubusercontent.com/fireblocks/java-sdk/v34.0.0/api/openapi.yaml)(3,746,032 bytes, sha256 앞 16자 63d4c0a326d1043f — FB-TX-24 등과 같은 사본) |
| P5 | Fireblocks | 역할 표: Viewer는 거래를 시작하지 못한다. Editor·Non-Signing Admin은 "Only if you designate a signer for their transactions" 조건으로 시작할 수 있다 | [User roles](https://support.fireblocks.io/hc/en-us/articles/360012832959-User-roles)(공개 페이지가 열리지 않아 이전 프로젝트 waas-wiki 변환본 `sources/fireblocks/markdown/2026-05-18__support-fireblocks-io__user-roles.md`, 2026-05-18 받음, 으로 대조) |

공개 문서는 SaaS 최신 기준이다(Dfns 온프렘 release 동일성은 미확인). 이전 프로젝트의 시험은 관리자 권한 계정으로만 했고, 최소 권한 조합은 시험한 적이 없다.

## 2. 문서로 모르는 것

- **Dfns:** 송금 권한이 없는 서비스 계정이 Transfer Asset을 부르면 권한 때문에 거절되는지(응답 코드·모양), 권한 부여에 정책 승인(202)이 끼는지, 온프렘 release에서 같은지.
- **Fireblocks:** 이번 시험에 고른 Editor 역할은 그 역할이라는 이유만으로 거래 시작이 막힌다고 볼 수 없다(P5 — 지정 서명자 조건부). TAP 규칙으로 "송금 앱 사용자만 시작, 나머지 차단"이 되는지 — 규칙의 사용자 칸(`operators`)을 [Configure Policies](https://developers.fireblocks.com/reference/configure-transaction-authorization-policy)는 "allowed to sign"이라고 써서 시작자를 정하는지 애매하다. 가속(`replaceTxByHash`)·drop도 같은 정책 검사를 받는지.

## 3. 시험 차례 (제안)

원칙:
- **짝지어 본다.** 같은 요청(같은 지갑·자산·금액·받는 곳)을 허용된 자격 증명으로 먼저 보내 성공을 보고, 같은 요청을 제한된 자격 증명으로 보내 **권한·정책 때문에** 거절되는지 본다. 응답의 오류 코드·메시지가 권한/정책 거절임을 보여 주지 않는 4xx(잔액 부족·잘못된 지갑·자산 오류 등)는 "차단 확인"으로 세지 않는다.
- 짝지은 호출은 지갑·자산·금액·받는 곳을 같게 하되, **호출마다 멱등 키·외부 식별자(Dfns `externalId`, Fireblocks `externalTxId`·`Idempotency-Key`)를 따로** 쓴다 — 앞 호출의 중복 처리 결과를 권한 판정으로 착각하지 않게. 한 호출의 결과가 불명이면 새 키로 다시 보내지 않는다.
- **수수료 확인(호출마다):** 각 벤더 쓰기 직전에 체인 base fee와 벤더 추정을 새로 읽어 base fee ≤ 5 gwei이고 추정 수수료 ≤ 0.0005 ETH일 때만 보낸다. 추정 단가는 호출 성격에 맞춘다 — 원 송금은 Dfns Estimate Fees standard·Fireblocks estimate network fee medium, Fireblocks 가속은 HIGH × 단가 여유 1.1, **Dfns Speed Up은 T13 사전 검사와 같은 운영 공용 산식**(비교 단가 = max(체인 원 거래 최대 단가 × 1.1, 직전 Fast 추정 `maxFeePerGas`), 확인 단가 = 비교 단가 × 1.1). 가스 한도는 max(체인 원 거래 gas × 1.5, USDC 100,000)로 넉넉히 잡는다. 못 읽거나 넘으면 보내지 않는다. 이 값은 추정이다 — Dfns는 수수료를 직접 정할 수 없고 Fireblocks도 등급 지정이라, 실제 지출의 하드 상한은 아니다(T12·T13과 같은 방식, 사용자 결정 기록 15).
- 권한 부여·TAP 변경이 **활성 상태인지 먼저 확인**한다(Dfns 변경 요청 승인 완료, Fireblocks 정책 게시·승인 완료). 대기 중이면 본 시험을 시작하지 않는다.

### PS1 — Dfns (SaaS sandbox)

| 단계 | 자격 증명 | 하는 일 | 기대 |
|---|---|---|---|
| 준비 | 기존 관리 계정 | 시험 서비스 계정 둘 만들기 — (가) `Wallets:Read`·`Webhooks:Events:Read`만(입금 앱 몫), (나) `Wallets:Create`·`Keys:Create`만(API 앱 몫). 권한 부여가 활성인지 조회 | 활성(202면 승인 뒤 다시 조회, 승인 안 되면 중단) |
| 1 | 기존 송금 계정(대조) | Transfer Asset USDC 0.01, 시험 보내는 지갑 → 지갑 A | 성공(대조 — 같은 요청이 유효함을 확인) |
| 2 | (가) | 같은 요청 | 권한 거절. **예상 밖으로 접수되면 그 자리에서 전체 중단** — 3은 보내지 않는다 |
| 3 | (나) | 같은 요청 | 권한 거절. 예상 밖 접수면 중단 |
| 4 | (가) | 지갑 이력 조회, 웹훅 사건 목록 조회 | 성공 |
| 5 | (나) | 지갑 만들기 1개(EthereumSepolia) | 성공 |
| 6 | (가)·(나) | Speed Up 1번(1의 전송 대상, Broadcasted일 때만 — 이미 끝났으면 건너뜀) | 권한 거절 |

쓰기 예산: 원 송금 최대 2건(1은 반드시, 2·3 중 예상 밖 접수 1건까지 — 첫 예상 밖 접수에서 멈춤), 이동 총액 최대 USDC 0.02(모두 시험 지갑끼리), 지갑 1개, 서비스 계정 2개와 권한 부여, Speed Up 호출 최대 2번(거절 기대 — 예상 밖 접수면 가속 1건). 수수료는 기본(Standard). 수수료 예산(추정): 쓰기 한 번 ≤ 0.0005 ETH, PS1 전체 ≤ 0.002 ETH(송금 최대 2 + 가속 최대 2).

### PS2 — Fireblocks (테스트넷 workspace)

| 단계 | 자격 증명 | 하는 일 | 기대 |
|---|---|---|---|
| 준비 | Owner/Admin(콘솔) | 시험용 Editor API 사용자 하나 만들기. 지금 TAP의 활성 버전을 내려받아 보관. TAP에 "송금 앱 API 사용자만 거래 허용 + 마지막 규칙 전체 차단"을 넣어 게시·승인. 활성 버전이 바뀐 것을 조회로 확인 | 활성(승인 대기면 본 시험 시작 안 함) |
| 1 | 송금 앱 API 사용자(대조) | 거래 만들기 USDC 0.01, 시험 출발 vault → 받는 시험 vault, 수수료 지정 없음 | 성공 |
| 2 | Editor | 같은 요청 | 정책 차단(거래가 `BLOCKED` 등 정책 사유로 끝나거나 생성 거절). 예상 밖으로 체인에 나가면 그 자리에서 전체 중단 |
| 3 | 송금 앱 API 사용자(대조) | 정체 거래 하나 만들기(T12·T13과 같은 방법 — 시험에서만 `gasPrice` base fee 절반) | 정체(블록 밖) |
| 4 | Editor | 3의 정체 거래에 가속(`replaceTxByHash`) | 정책 차단 |
| 5 | Editor | 3의 정체 거래에 drop | 정책 차단 |
| 6 | 송금 앱 API 사용자(대조) | 3의 정체 거래를 가속으로 정리 | 성공(정리) |
| 7 | Editor | vault 계정 만들기 1개, 그 vault에 asset(USDC) 만들기, 웹훅 재전송 요청(`resend_by_query`, 최근 짧은 창)과 그 상태 조회 | 모두 성공 |

쓰기 예산: 원 거래 최대 3건(1·3 필수, 2는 차단 기대 — 예상 밖이면 0.01 이동 후 중단), 이동 총액 최대 USDC 0.03(시험 vault끼리), 가속 최대 2번(4는 차단 기대, 6은 정리), drop 최대 1번(차단 기대), vault 1개와 asset 1개, 웹훅 재전송 1번, TAP 변경 2번(넣기·되돌리기), API 사용자 1개. 수수료 예산(추정): 쓰기 한 번 ≤ 0.0005 ETH, PS2 전체 ≤ 0.003 ETH(원 거래 최대 3 + 가속 최대 2 + drop 최대 1).

## 4. 멈추는 규칙과 정리

- **안전 중단:** 예상 밖 접수(제한 자격 증명의 송금·가속·drop이 받아들여짐), 권한·정책 변경의 승인 대기, 응답 불명, 대조 단계의 인증 실패(401·403), 429, 수수료 확인 실패 → **그 뒤 벤더 쓰기를 모두 멈춘다(정리 가속·drop 포함).** 불명 결과는 조회로만 확인하고 다시 보내지 않는다. 남은 거래·변경은 조회해 기록에 남기고 **사람에게 넘긴다** — 정체 거래는 사용자가 콘솔에서 정리한다(T13과 같음).
- **정상 완료 뒤 정리(승인된 쓰기):** PS2 6단계 정리 가속은 4·5단계가 모두 **정책 거절로 확정**(응답에서 거절 사유 확인, 대체 거래 없음 조회)되고 3의 정체 거래가 아직 블록 밖일 때만, **한 번만** 보낸다. 그 정리 가속의 결과가 불명이면 다시 보내지 않고 사람에게 넘긴다.
- 정리 순서: (1) 미종결 거래·대기 중 변경 요청 조회 (2) Fireblocks TAP를 보관한 원래 버전으로 되돌려 게시·승인, 활성 버전이 원래와 같은지 확인 (3) 시험 권한 회수 (4) 시험 서비스 계정·API 사용자·자격 증명 폐기. TAP 되돌리기·권한 회수·계정 폐기는 송금·가속이 아니므로 안전 중단 뒤에도 사람이 콘솔에서 한다(도구는 하지 않음).
- 지우지 못하는 자원(Dfns 지갑 1개, Fireblocks vault 1개)은 시험 자원으로 남기고 이름·id를 기록에 적는다.
- 정리 중 하나라도 실패하면 거기서 멈추고 남은 항목을 기록(사람 정리 목록)에 넘긴다. 특히 TAP가 원래 버전으로 돌아오지 않으면 그 workspace의 다른 시험을 하지 않는다.
- TAP 변경은 workspace 전체 정책을 바꾸므로, 시험 workspace에서만, 다른 시험이 돌지 않을 때 한다.

## 5. 승인에 필요한 것

1. PS1·PS2를 할지, 순서(Dfns 먼저 제안 — 1차 운영 대상이고 문서상 나눌 수 있어 보이므로 확인 위주).
2. 쓰기 예산 — PS1: 원 송금 최대 2건·USDC 0.02, 지갑 1개, 서비스 계정 2개, 수수료 추정 전체 ≤ 0.002 ETH. PS2: 원 거래 최대 3건·USDC 0.03, 가속 최대 2번·drop 최대 1번, vault 1개, 웹훅 재전송 1번, API 사용자 1개, 수수료 추정 전체 ≤ 0.003 ETH. 수수료는 호출 직전 추정으로 확인할 뿐 하드 상한이 아님을 받아들이는지.
3. Fireblocks TAP를 시험 workspace에서 잠시 바꾸고 되돌리는 것(승인 정족수가 필요하면 사용자가 콘솔에서 승인).
4. 1절 P1~P5 근거 등록.

## 6. 시험 도구와 실행 (사용자 셸 — 도구가 main에 들어간 뒤)

도구: PS1 `bcm-provider` 시험의 `DfnsPermissionRun`(진입점 `DfnsPermissionObservationTest`), PS2 `FbPermissionRun`(진입점 `FireblocksPermissionObservationTest`), PS2 정리 가속 `FbPermissionCleanup`(진입점 `FireblocksPermissionCleanupObservationTest` — 본 실행 명령이 고르지 않게 따로 둔다, `PsCommandSelectionTest`가 6.3의 명령마다 메서드 하나만 고르는지 본다), 남은 것 확인 `PermissionLeftoverObservationTest`(체인 읽기만). 모든 벤더 쓰기는 하나의 쓰기 문(`PsGuard`)을 지난다 — 승인 예산(5절 2)·호출 직전 수수료 확인(3절)·멱등 키 분리·단조 중단(4절). 오프라인 시험(`PsGuardTest`·`DfnsPermissionRunTest`·`FbPermissionRunTest`)이 가짜 벤더로 같은 흐름을 돈다.

### 6.1 줄 권한 (Dfns — 각 엔드포인트 문서의 Required Permissions 원문 이름)

| 계정 | 줄 권한 | 확인 |
|---|---|---|
| (가) 입금 앱 몫 | `Wallets:Read`, `Webhooks:Events:Read` | 지갑 이력·웹훅 사건 목록(`deliveryFailed=true`) 조회 성공, 송금·가속 거절 |
| (나) API 앱 몫 | `Wallets:Create`, `Keys:Create`, `Keys:Read`, `Wallets:Read` | 키 목록·지갑 목록 조회와 지갑 만들기 성공, 송금·가속 거절 |
| 둘 다 주지 않음 | `Wallets:Transfers:Create`, `Wallets:Transactions:Create` | — |

- 운영 송금 앱 몫(이번 시험 계정 아님, 배포 때 계정 만들 근거로 기록에 남김): `Wallets:Transfers:Create`, `Wallets:Transactions:Create`, `Wallets:Transfers:Read`, `Wallets:Transactions:Read`, `Wallets:Read`(이력), `Policies:Evaluations:Read`(정책 승인 조회). Estimate Fees와 사용자 액션 서명(`/auth/action/init`·`/auth/action`)은 "No permission required." 출처는 [Dfns OpenAPI](https://docs.dfns.co/openapi.yaml)(2.0.211) 각 operation의 Required Permissions.
- 운영 API 앱은 키를 먼저 만들고(`createKey`) 그 키로 지갑을 만들어 `Keys:Reuse`("Required if `signingKey.id` is specified")도 필요하다 — 이번 시험의 지갑 만들기는 새 키로 만들어 이 권한을 쓰지 않는다.
- (나)의 조회 권한 둘은 계획 3절 표보다 늘었다(실제 API 앱 호출 — 쓰기 예산은 그대로).

### 6.2 사람이 먼저 할 준비 (콘솔)

PS1 (Dfns, 먼저):
1. 키 쌍 두 벌을 만든다(서비스 계정 credential용, PKCS#8 PEM). 비밀키 파일은 저장소의 무시되는 키 폴더에 둔다.
2. Dfns 콘솔에서 서비스 계정 둘을 만든다 — (가) 입금 앱 몫, (나) API 앱 몫. 각자 1의 공개키를 credential로 등록하고 액세스 토큰을 받는다.
3. 6.1 표대로 권한을 부여한다. 승인이 필요하면(202 — 변경 요청) 승인까지 끝낸다.
4. 콘솔에서 두 계정의 권한이 활성인 것을 확인한다 — 확인했으면 실행 때 `PS_GRANTS_ACTIVE=yes`를 준다.

PS2 (Fireblocks, PS1 뒤):
1. 시험 workspace에서 다른 시험이 돌지 않는 때를 고른다.
2. Owner/Admin으로 시험용 **Editor** API 사용자를 하나 만들고 API 키·비밀키 파일을 받는다(비밀키는 키 폴더에).
3. 지금 TAP의 활성 버전을 내려받아 보관한다.
4. TAP에 "송금 앱 API 사용자만 거래 허용 + 마지막 규칙 전체 차단"을 넣어 게시한다. 승인 정족수가 필요하면 콘솔에서 승인한다.
5. 활성 버전이 바뀐 것을 콘솔에서 확인한다 — 확인했으면 실행 때 `PS_TAP_ACTIVE=yes`를 준다. (도구도 활성 정책을 읽어 기록에 남기지만, 이 조회는 Owner·Admin·Non-Signing Admin 권한이라 송금 앱 사용자로는 거절될 수 있다 — 그때도 멈추지 않고 상태만 남긴다. [명세](https://raw.githubusercontent.com/fireblocks/java-sdk/v34.0.0/api/openapi.yaml) getActivePolicy)

### 6.3 실행 명령

맨 앞 `!`는 Claude 프롬프트에서 돌릴 때만 붙인다(사용자 터미널에서는 뺀다). `<…>`만 채운다.

PS1:

```sh
cd /Users/mob.bit/Workspace/daw-bcm && set -a && . /Users/mob.bit/Workspace/daw-bcm/env/dfns.env && set +a && DFNS_SENDER_WALLET_ID=<보내는 지갑> DFNS_RECEIVER_A_WALLET_ID=<받는 지갑 A> DFNS_WEBHOOK_ID=<웹훅 id> DFNS_PS_FEE_RESERVE=0.002 DFNS_PS_DEPOSIT_AUTH_TOKEN=<(가) 토큰> DFNS_PS_DEPOSIT_CREDENTIAL_ID=<(가) credential id> DFNS_PS_DEPOSIT_CREDENTIAL_KEY_PATH=<(가) 비밀키 경로> DFNS_PS_API_AUTH_TOKEN=<(나) 토큰> DFNS_PS_API_CREDENTIAL_ID=<(나) credential id> DFNS_PS_API_CREDENTIAL_KEY_PATH=<(나) 비밀키 경로> PS_GRANTS_ACTIVE=yes ./gradlew :bcm-provider:test -PcontractTest --tests '*DfnsPermissionObservationTest*'
```

PS2:

```sh
cd /Users/mob.bit/Workspace/daw-bcm && set -a && . /Users/mob.bit/Workspace/daw-bcm/env/fireblocks.env && set +a && FIREBLOCKS_WEBHOOK_ID=<웹훅 id> FB_PS_SOURCE_FEE_RESERVE=0.003 FB_PS_EDITOR_API_KEY=<Editor API 키> FB_PS_EDITOR_SECRET_KEY_PATH=<Editor 비밀키 경로> PS_TAP_ACTIVE=yes ./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksPermissionObservationTest*'
```

PS2 정리 가속(한 번 — 6.4의 1에서 사람이 4·5 원문을 확인한 뒤에만, 콘솔 정리 대신 고를 수 있다):

```sh
cd /Users/mob.bit/Workspace/daw-bcm && set -a && . /Users/mob.bit/Workspace/daw-bcm/env/fireblocks.env && set +a && PS2_RUN_DIR=<PS2 실행 폴더 — adapters/bcm-provider/build/contract/fireblocks/permission-ps2/{시각}-{접미사}> PS2_CLEANUP_CONFIRMED=<그 실행 id — 폴더 이름 끝 접미사> ./gradlew :bcm-provider:test -PcontractTest --tests '*FireblocksPermissionCleanupObservationTest*'
```

끝난 뒤 확인(읽기만):

```sh
cd /Users/mob.bit/Workspace/daw-bcm && set -a && . /Users/mob.bit/Workspace/daw-bcm/env/fireblocks.env && set +a && ./gradlew :bcm-provider:test -PcontractTest --tests '*PermissionLeftoverObservationTest*'
```

- 필요한 값이 하나라도 없으면 아무것도 보내지 않고 빠진 이름을 한꺼번에 알린다. 키 파일 상대 경로는 저장소 루트 기준이다.
- 결과: `adapters/bcm-provider/build/contract/dfns/permission-ps1/…`, `adapters/bcm-provider/build/contract/fireblocks/permission-ps2/…`의 `manifest.json`(원 응답 `NNN-*.json`, 비밀은 가림).
- 확인 명령은 마지막 실행의 사람 정리 목록과 출발 주소 nonce(`latest`·`pending` — 다르면 대기 중 거래가 남음)를 보인다.

### 6.4 끝난 뒤 사람 정리 (4절 순서)

1. 확인 명령의 정리 목록을 본다 — 미종결 거래·대기 중 변경 요청. PS2의 정체 거래는 도구가 스스로 정리하지 않는다 — 둘 중 하나로 정리한다.
   - 콘솔: Fireblocks 콘솔에서 Drop(또는 Speed up).
   - 정리 가속 명령(6.3): 원 실행이 안전 중단 없이 끝났고(`complete` true, `stopped` 없음) manifest `cleanup.eligible`이 true일 때만 쓸 수 있다(4의 Editor 가속이 BLOCKED로 끝나고 txHash가 없음, 5의 drop이 403, 정체 거래 영수증이 '없음'). 끝 무렵 조회에서 한 번이라도 멈췄으면 eligible을 거둔다. 사람이 `4-editor-speed-up-*`·`5-editor-drop` 원문을 읽어 둘 다 정책 거절임을 확인한 뒤 그 실행 id를 `PS2_CLEANUP_CONFIRMED`로 준다. 도구는 보내기 직전에 다시 본다 — RPC가 Sepolia, 송금 문맥(환경·출발 vault·자산·금액·받는 주소)이 원 실행 기록과 같음, 정체 거래가 BROADCASTING·CONFIRMING 가운데 하나이고 같은 txHash·출발·자산·받는 주소·금액, 체인의 nonce·보낸 주소가 기록과 같음, 영수증 '없음'. 하나라도 다르거나 읽을 수 없으면 보내지 않는다. 한 실행에 최대 한 번 보낸다(표시 파일을 먼저 만든다).
   - 그 뒤 확인 명령으로 nonce가 같아졌는지 본다. nonce가 같아도 벤더의 미종결 거래·변경 요청 목록은 콘솔에서 따로 본다.
2. Fireblocks TAP를 6.2의 3에서 보관한 원래 버전으로 되돌려 게시·승인하고, 활성 버전이 원래와 같은지 확인한다. 되돌리지 못하면 그 workspace의 다른 시험을 하지 않는다.
3. 시험 권한을 회수한다(Dfns 두 서비스 계정의 권한, Fireblocks Editor 사용자의 접근).
4. 시험 서비스 계정·API 사용자·키를 폐기한다. 지우지 못하는 자원(Dfns 지갑 1개, Fireblocks vault 1개)은 기록에 이름·id가 남는다.

### 6.5 계획과 달라진 점 (도구 구현)

- 활성 확인: Dfns는 콘솔 확인(`PS_GRANTS_ACTIVE=yes`) + 제한 계정의 허용 쪽 조회가 먼저 성공해야 시작한다(거절이면 쓰기 0으로 멈춤). Fireblocks는 콘솔 확인(`PS_TAP_ACTIVE=yes`) + Editor 자격 증명의 읽기 성공 — 활성 정책 조회는 기록용이다(6.2 PS2의 5).
- 판정: 제한 자격 증명의 거절은 HTTP 상태와 원문만 남긴다 — 403이면 `refused 403`, 다른 4xx면 `refused other`(차단 확인으로 세지 않음). 권한·정책 거절인지는 사람이 원문을 읽어 기록에 적는다. Fireblocks Editor 거래는 생성 뒤 거래를 따라가 **txHash가 생기면 예상 밖**(그 자리에서 멈춤), txHash 없이 종결되면 '나가지 않음'이다.
- Editor drop이 2xx로 받아들여지면 응답 모양의 근거가 없어 예상 밖으로 보고 멈춘다(정리 가속을 보내지 않고 정체 거래를 사람에게 넘긴다).
- 수수료 확인은 체인 수수료가 드는 쓰기(송금·가속·drop)에만 한다. vault·asset 만들기·웹훅 재전송·지갑 만들기는 체인 수수료가 없다.
- (리뷰 688 반영) PS2 6단계 정리 가속은 본 실행이 보내지 않는다 — 판정만 남기고(`cleanup`), 사람이 확인한 뒤 따로 한 번(6.3·6.4). 자동으로 '정책 거절'로 인정하는 것은 Editor 가속의 상태 BLOCKED(정책에 막힌 최종 상태 — Fireblocks 회신·Statuses 문서)뿐이다. drop 거절·생성 거절의 응답 모양은 근거가 없어 정책 거절로 등록하지 않고, 403만 사람 확인에 올린다. txHash 없는 FAILED 등은 '나가지 않음'까지만 보고, Editor의 txHash 없는 COMPLETED는 모순이라 멈춘다.
- (리뷰 688 반영) 영수증 조회는 있음·없음(JSON null)·불명으로 나눈다. 불명이면 정체를 판단하지 않고 뒤 쓰기를 멈춘다. 읽기 응답의 401·429와 예상 밖 403(활성 정책 조회의 403만 예외)도 그 자리에서 멈춘다.
- (리뷰 688 반영) PS1 대조 송금은 id가 있고 Broadcasted(txHash 있음)이거나 Confirmed여야 계속한다 — 아니면 멈추고 externalId를 사람 정리 목록에 남긴다.
- (리뷰 688 반영) manifest의 `complete`는 수집 흐름이 끝까지 돌았다는 뜻이다. 권한 시험마다의 결과는 `checks`(`observed …`/`unconfirmed …`/`not run …`)와 `unconfirmed` 목록에 따로 둔다 — 도구는 '권한 검증 통과'를 선언하지 않는다.
