# 문의 — 웹훅

> 목적: 웹훅을 빠짐없이, 중복 없이, 위조 없이 받는다. 누락 시 백필할 수 있어야 한다.
> 관련: [architecture.md 4.2 dedup · 4.7 웹훅 수신](../../design/architecture.md)

## 확인된 사실

- Dfns 서명: `X-DFNS-WEBHOOK-SIGNATURE: sha256=<hex>`(HMAC-SHA256). `timestampSent` 5분 초과 거부 권장. 문서는 서명을 "a HMAC of the received event payload"로 설명하지만, 공식 예제(Node `JSON.stringify`, Python `json.dumps(separators=(',', ':'))`)는 파싱한 JSON을 재직렬화해 서명을 계산한다([Webhooks](https://docs.dfns.co/guides/developers/webhooks), DFNS-WH-01).
- Dfns 재시도: 24시간 동안 최초 시도 포함 총 5회(재시도 최대 4회, 첫 시도부터 약 1분·12분·2시간·1일), **전달 순서 보장 없음**, 전달마다 새 `id`·`deliveryAttempt`, `retryOf`는 있으면 이전 실패 이벤트를 가리킴, 이벤트 기록 31일 보관, `deliveryFailed=true`로 실패 건 조회, 수동 재전송 없음([Webhook Events](https://docs.dfns.co/api-reference/webhook-events), DFNS-WH-04·DFNS-WH-05).
- Dfns early detection(`Included`)은 입금 전용이다. 공개 지원 표에서 Ethereum·Base의 칸은 비어 있고 빈칸의 뜻은 문서가 밝히지 않는다([Supported Networks](https://docs.dfns.co/networks), DFNS-CONF-03). SaaS 직접 시험에서도 오지 않았고, 온프렘은 설정할 수 있다는 회신을 받았다(DQ-38).
- Fireblocks Webhooks v2: `Fireblocks-Webhook-Signature`(detached JWS, JWKS — FB-WH-01). 재시도는 10초~4시간 지수 백오프, 10회 실패 시 failed(FB-WH-03). 재전송은 알림 ID별, resource별(최근 30일), `resend_failed`(최근 24시간), `resend_by_query`(최근 72시간 안, 창 24시간 이하)(FB-WH-04, [Resending](https://developers.fireblocks.com/reference/webhooks-resend-troubleshooting), [Validating webhooks](https://developers.fireblocks.com/reference/validating-webhooks), [Responses & retries](https://developers.fireblocks.com/reference/webhooks-gettingstarted-responsesretries)).
- 두 SDK 모두 웹훅 서명 검증 헬퍼가 없다(FB-WH-02·DFNS-WH-02).

## Dfns

### DQ-07 (P1) `retryOf`의 의미 · 상태: 미문의

> 재시도 웹훅의 `retryOf`는 최초 이벤트 id입니까, 직전에 실패한 시도의 id입니까? 모든 후속 재시도에 항상 포함됩니까?
> 같은 이벤트의 재시도들을 하나로 묶을 수 있는 안정된 id(예: 원 이벤트 id)가 payload에 있습니까?

- 출처: [Webhook Events](https://docs.dfns.co/api-reference/webhook-events)
- 영향: 지금은 `retryOf`를 키로 쓰지 않고 관찰 층에서 중복을 거른다(DFNS-WH-04). root 보장이 확인되면 전달 층에서 더 일찍 거를 수 있다.
- 관련 회신: 2026-10-01 업그레이드 답(DFNS-ANS-20)이 "웹훅은 중복될 수 있으니 event id로 거르라"고 했다. 공개 문서는 재시도마다 새 Webhook Event가 자기 고유 ID로 만들어진다고 해(DFNS-WH-04), data 안의 대상 값으로 거르는 방식이 맞는지 확인받는 문안을 만들었으나 보내지 않았다(2026-10-01 사용자 결정). 답이 와도 설계가 바뀌지 않는 확인 질문이라 담당자 피로를 줄이려고 보내지 않는다. 지금 설계로 처리한다. 중복은 architecture 4.2의 관찰 층 키로 거른다 — 벤더 엔티티는 (providerOrigin, entityKind, entityId, providerStatus), 체인 사건은 (network, txHash, index, wallet, direction, asset)이고, index가 없는 체인 사건은 자동 처리하지 않고 보류한다(DQ-09). 놓친 웹훅 가운데 온체인 이동은 Wallet History 대사로 후보를 찾고, 그 밖의 사건(전송 Requested·Failed, 서명, 정책, 지갑 생성 등)은 해당 엔티티를 조회해 복구한다. 사건 식별이 부족하면 DQ-09에 따라 보류한다. Wallet History의 완전성·페이지 일관성·온프렘 범위는 DQ-29와 대상 release 확인 전까지 미확정이라 대사 결과를 자동 반영하지 않는다. 필요하면 온프렘 운영 워크숍에서 확인한다. 문안: [send/dfns-followup-webhook-id.md](send/dfns-followup-webhook-id.md).

### DQ-09 (P0) 이벤트 식별 필드와 형식 · 상태: 묻지 않음(SaaS 관찰이 체인 값과 일치)

> 공개 스키마에서 EVM 이벤트의 `index`는 선택 필드이고, NativeTransfer의 `from`·`to`도 선택입니다(DFNS-HIST-01).
> ① 웹훅 `wallet.blockchainevent.detected`의 이벤트 본문에 `index`가 실제로 항상 옵니까? 빠지는 경우는 언제입니까?
> ② 한 거래 안에 같은 지갑·방향·자산·금액의 이동이 둘 이상 있을 때 이를 구별하는 필드는 무엇입니까?
> ③ `timestamp`의 형식·시간대와 `value`의 단위(최소 단위 정수 여부)는 무엇입니까?

- 출처: [Get Wallet History](https://docs.dfns.co/api-reference/wallets/get-wallet-history) · [Blockchain event detected](https://docs.dfns.co/api-reference/wallets/blockchain-event-detected)
- 영향: 입금 중복 제거 키(`ChainEventIdentity`). **회신 전에는 index 없는 이벤트를 모두 보류**한다(fixture는 관찰된 payload만 보여줄 뿐 보장이 아니므로 대신할 수 없다). 온프렘에서 index가 자주 빠지면 입금 자동 처리가 막힌다.
- (역사 메모) 문안 준비(2026-10-01): 설계 후속 2 회신 스레드에 보낼 단독 질문으로 준비했다 — 입금 관찰 뒤 보내지 않기로 바꿨다(아래 결정)([send/dfns-followup-2026-10-01.md](send/dfns-followup-2026-10-01.md), 아직 보내지 않음 — 처음에는 지갑 생성 복구 되묻기의 2번이었으나 DQ-17을 묻지 않기로 해 이 한 건만 남았다) — ①·②만 묻고 ③(timestamp·value 형식)은 SaaS 실측 payload로 먼저 확인한다(공개 스키마는 둘 다 string 타입만 밝힌다).
- 범위(2026-10-01 사용자, [ADR-0013](../../adr/0013-stablecoin-only-customer-scope.md)): 고객 대상은 스테이블 코인만이다 — 대상은 EVM의 Erc20Transfer다. native는 가스 전용이며 고객 native 입금은 보류와 운영 경보로 처리한다(ADR-0013, 형식은 M2). 한 거래 안의 같은 금액 ERC-20 이동은 서로 다른 log에 기록되므로 log index로 구별된다(EVM 일반 동작).
- 공개 문서 대조(2026-10-01, Dfns openapi.yaml info.version 2.0.112 기준): 지갑 웹훅 `wallet.blockchainevent.detected`의 `data.blockchainEvent`는 `components.schemas.WalletHistoryEvent`이고, 그 Erc20Transfer 항목에서 `index`는 `type: string`만 있고 설명이 없으며 required가 아니고, 결정적 이벤트 id 필드는 없다. 같은 명세의 Address Watch 이벤트(`GET /address-watches/{addressWatchId}/blockchain-events`, `components.schemas.AddressWatchBlockchainEvent`)에는 `index` "Block scoped log index of the event, as a decimal string."과 `id` "Deterministic event id, safe to deduplicate on."이 있다. 우리가 대조한 이 두 출처 범위에서 log index·결정적 id 설명은 Address Watch 쪽에만 있고, 지갑 이벤트의 index가 같은 값이라는 보장은 찾지 못했다. 근거: DFNS-WH-06(지갑 웹훅 index 정의)·DFNS-AW-01(Address Watch index·id — 그 API 한정이며, 그 목록은 값 이동이 아닌 디코딩된 이벤트다).
- Dfns 문서 AI 답(2026-10-01 사용자가 물음, 공식 근거 아님): index는 선택이고 native 이동에는 log가 없어 빠질 수 있으며, ERC-20·721에서는 block 단위 log index라고 한다. "native는 거래당 한 이동뿐이니 txHash만으로 거른다"는 문서 근거가 없고 내부 호출로 여러 이동이 생길 수 있어 따르지 않는다(스테이블 코인 범위라 BCM에는 영향 없음).
- (역사 메모) 다음(2026-10-01 사용자 결정): 묻기 전에 SaaS로 확인한다 — Sepolia 테스트 USDC를 sandbox 지갑에 입금해 Erc20Transfer 이벤트의 `index`가 오는지, 체인의 log index와 같은지 본다. 같으면 묻지 않고, 다르거나 비면 관찰값을 넣어 짧게 묻는다. 그때까지 문안은 보내지 않는다.
- 관찰(2026-10-01, 사용자 실행, `DfnsDepositContractTest` 읽기 전용): SaaS Sepolia USDC 입금 1건(20 USDC, Confirmed)을 Wallet History로 봤다. Erc20Transfer의 `index`는 문자열 "2"로 왔고, 그 거래 receipt의 Transfer 로그 logIndex 0x2와 같았다. txHash·blockNumber·from·to·value·contract도 receipt와 모두 같았다. 그 거래의 로그는 1개뿐이어서, 이번 값은 거래 안 순번이 아니라 블록 단위 log index와 같았다. 결정적 이벤트 id 필드는 없었고, 명세에 없는 `orgId`가 함께 왔다.
- 결정(2026-10-01, 위 사용자 결정에 따름): 관찰값이 체인 값과 같아 Dfns에 묻지 않는다. 문안([send/dfns-followup-2026-10-01.md](send/dfns-followup-2026-10-01.md))은 보내지 않는다.
- 한계: 표본 1건, 한 거래에 로그 1개, Wallet History 기준(웹훅은 받지 않음)이다. SaaS 관찰이지 보장이 아니고 온프렘 release 동작도 아니다. 그래서 index 없는 이벤트를 보류하는 설계는 그대로 둔다.
- 관찰(2026-10-10, 묶음 G, 3회 실행): 한 거래 안에서 같은 지갑으로 같은 금액 USDC가 두 번 들어온 경우 Wallet History의 `index`가 서로 달랐고(예: "36"·"37"), 모든 항목이 영수증의 블록 단위 logIndex와 같았다. 확정 관찰 시점·5분 뒤·30분 뒤 세 조회에서 같은 값이었고, List Org Wallet History에는 `index`가 없었다. 웹훅을 켠 실행에서는 `wallet.blockchainevent.detected` 8건의 `index`도 같았고 중복·재전송은 없었으며 도착 순서는 `index` 순서를 따르지 않았다. 기록: [dfns-direct-test-2026-10-10-g.md](dfns-direct-test-2026-10-10-g.md) — 근거 DFNS-HIST-04·DFNS-WH-07(kind direct-test). 위 한계 가운데 '한 거래에 로그 1개'와 '웹훅은 받지 않음'은 이 관찰로 넓어졌고, 나머지(보장·온프렘)는 그대로라 index 없는 이벤트 보류도 그대로다.
- 결정(2026-10-11 사용자 — SaaS 먼저): 온프렘은 세팅이 오래 걸리므로 BCM은 Dfns SaaS 동작에 맞춰 개발하고, 온프렘과는 연동 시험으로 확인한다. 근거는 DQ-10 회신(2026-09-30 — SaaS와 온프렘은 같게 동작, 최신 기능만 배포 업데이트 전까지 없음)과 이 사용자 판단이다(release를 밝힌 벤더 확인은 아니다 — 위험 수용). Dfns `index`의 뜻은 공개 문서에 없지만, SaaS 실측(DFNS-HIST-04 — 묶음 G 이력 3회, DFNS-WH-07 — 실행 3의 웹훅 1회·detected 8건; 같은 금액 두 건도 구별, 이력·웹훅의 index가 영수증 logIndex와 일치)과 이 사용자 결정으로 Dfns 레그 번호 관문을 연다(Fireblocks 금액 관문과 같은 방식 — 직접 시험 근거는 운영 코드가 인용하지 않고 결정 문구로). `index`가 없는 사건은 지금처럼 보류한다. 온프렘 연동 시험에서 같은 대응을 다시 확인한다.

### DQ-14 (P1) 이벤트 이력 페이지네이션·secret 교체 · 상태: 미문의

> List Webhook Events로 백필할 때, 조회 중 새 이벤트가 들어와도 페이지가 빠지거나 겹치지 않습니까(페이지네이션 일관성)?
> webhook secret을 교체할 때 신·구 secret을 함께 허용하는 기간이 있습니까(문서는 새 webhook 생성 후 삭제만 안내)?

- 출처: [List Webhook Events](https://docs.dfns.co/api-reference/webhooks/list-webhook-events) · [Webhooks](https://docs.dfns.co/guides/developers/webhooks)
- 영향: 누락 백필(M4)과 무중단 secret 교체. 보존 기간(31일)·실패 건 조회는 공개 문서로 확인됨.

### DQ-16 (P0) HMAC 서명 대상 · 상태: 회신(2026-10-01)

> 문서는 서명을 "HMAC of the received event payload"로 설명하지만, 공식 예제(Node `JSON.stringify`, Python `json.dumps`)는 파싱한 객체를 다시 직렬화해 서명을 계산합니다.
> 저희는 Java로 수신하는데, 재직렬화 결과는 언어·라이브러리마다 키 순서·숫자 표기·문자 이스케이프가 다를 수 있습니다.
> ① 서명 대상은 HTTP 본문으로 보낸 바이트와 정확히 같습니까? 그렇다면 raw body 그대로 검증해도 됩니까?
> ② 같지 않다면, 서명 직전에 쓰는 직렬화 규칙(키 순서, 공백, 비ASCII 문자·큰 숫자 표기)은 무엇입니까?

- 출처: [Webhooks](https://docs.dfns.co/guides/developers/webhooks)
- 영향: 서명 검증 구현. 확정 전까지 Dfns 웹훅은 원문을 보존한 뒤 보류하고 자동 처리하지 않는다 — **Dfns M2 완료 조건**(회신 또는 온프렘 실측 fixture).
- 회신: 2026-10-01 Slack(설계 후속 2 회신) — 서명은 HTTP 본문으로 보낸 바이트와 정확히 같다. payload를 JSON.stringify로 한 번 직렬화하고, 그 문자열을 HMAC-SHA256한 뒤, 같은 문자열을 본문으로 보낸다. JVM에서는 파싱하기 전에 원본 요청 본문을 ByteArray로 읽어 HMAC-SHA256하고 hex로 인코딩해 헤더 값과 비교하라고 한다. 근거: DFNS-ANS-15.
- 관찰(2026-10-10, 묶음 G 실행 3, SaaS): 실제 웹훅 17건을 받은 그대로 저장해 secret으로 검증하니 원문 바이트 기준 17건 모두 서명이 맞았다(회신과 맞음). 이번 본문은 원문과 재직렬화 결과가 같아 둘이 다를 때의 동작은 가르지 못했다. 온프렘 release는 확인하지 않았다. 기록: [dfns-direct-test-2026-10-10-g.md](dfns-direct-test-2026-10-10-g.md) R9 — 근거 DFNS-WH-08(kind direct-test).
- 결정(2026-10-11 사용자 — SaaS 먼저): 온프렘은 세팅이 오래 걸리므로 BCM은 Dfns SaaS 동작에 맞춰 개발하고, 온프렘과는 연동 시험으로 확인한다. 근거는 DQ-10 회신(2026-09-30 — SaaS와 온프렘은 같게 동작, 최신 기능만 배포 업데이트 전까지 없음)과 이 사용자 판단이다(release를 밝힌 벤더 확인은 아니다 — 위험 수용). 그래서 서명 대상 회신(DFNS-ANS-15)과 SaaS 실측(DFNS-WH-08 — 원문 바이트로 17/17)을 온프렘에도 적용해 Dfns 서명 관문을 연다. 온프렘 연동 시험에서 실제 웹훅 서명을 원문 바이트로 다시 확인한다(배포 전 점검).

### DQ-29 (P0) Wallet History로 누락 이벤트 복구 · 상태: 회신(2026-10-01, 일부) — 남은 부분 묻지 않음(2026-10-13)

> 웹훅이 누락됐을 때 지갑별 Wallet History로 이벤트를 다시 찾으려 합니다.
> ① 보존 기간 안의 모든 NativeTransfer·ERC-20 이벤트가 웹훅 전달 성공 여부와 무관하게 Wallet History에 빠짐없이 포함됩니까?
> ② Wallet History는 얼마나 오래된 이벤트까지 조회됩니까(보존 기간)? 문서 본문은 "confirmed transactions only"라고 하는데 스키마는 `Included`도 허용합니다 — 어느 쪽입니까?
> ③ 기본 정렬 순서는 무엇입니까? 기간(시각·블록 번호)으로 거르는 방법이 있습니까?
> ④ `nextPageToken`의 유효 기간과 재사용 가능 여부는 어떻습니까? 페이지를 넘기는 사이 새 이벤트가 생기면 빠지거나 겹칠 수 있습니까?
> ⑤ Organization 전체를 기간으로 조회하는 List Org Wallet History(`GET /wallets/all/history`, `startTime`·`endTime` 필수)로 백필해도 됩니까?
>   지갑별 Wallet History와 같은 이벤트 집합과 보장(①~④)을 가집니까? 기간은 어느 시각(블록 시각·인덱싱 시각) 기준입니까? 한 번에 지정할 수 있는 기간에 상한이 있습니까?

- 출처: [Get Wallet History](https://docs.dfns.co/api-reference/wallets/get-wallet-history) · [List Org Wallet History](https://docs.dfns.co/api-reference/wallets/list-org-wallet-history)
- 영향: 벤더 이력 대사(M4)의 방식과 자동 반영 여부. 회신 전에는 지갑별 전체 스캔 + 로컬 기간 필터로 차이를 찾되 **자동 반영하지 않고 보류·수동 대사**한다. 정렬·커서 안정성이 확인되면 증분 스캔으로 바꾼다. Org 기간 조회가 같은 보장을 가지면 지갑 수와 무관한 기간 증분 대사로 바꿀 수 있다. 근거: DFNS-HIST-01.
- 회신: 2026-10-01 Slack(설계 후속 2 회신) — 대사의 기준(source of truth)은 Wallet History다. 이력은 무제한이라 지갑 생성 시점까지 조회된다. 문서의 "confirmed transactions only"는 included 웹훅이 생긴 뒤로 부정확해 고치는 중이며, 확정된 행만 원하면 클라이언트에서 status === "Confirmed"로 거른다. 기본 정렬은 blockNumber 내림차순(최신 먼저)이고 keyset(cursor) 페이지네이션이다. List Org Wallet History의 기간 필터는 인덱싱 시각이 아니라 온체인 블록 시각 기준이며, 오름차순(오래된 것 먼저)으로 정렬된다. 근거: DFNS-ANS-16.
- 확인된 것: ② 보존(무제한)과 Included 포함, ③ 정렬(지갑별 blockNumber 내림차순·Org 오름차순)과 keyset 페이지네이션, ⑤ 중 기간 기준(온체인 블록 시각). ⑤의 기간 상한은 공개 문서에 "The time range is unbounded"(CSV 내보내기만 100,000행 상한)로 있다([List Org Wallet History](https://docs.dfns.co/api-reference/wallets/list-org-wallet-history), DFNS-HIST-02). ①은 "대사의 기준"이라는 답뿐이고 웹훅 전달과 무관하게 빠짐없이 들어 있다는 명시 답은 아니다.
- 미회신(M4 전에 별도 확인): ④ `nextPageToken`의 유효 기간·재사용 가능 여부, 페이지를 넘기는 사이 새 이벤트가 생길 때 누락·중복 여부(keyset이라는 답만으로는 변경 중 완전성이 보장되지 않는다), ⑤ Org 이력이 지갑별 이력과 같은 이벤트 집합·같은 보장(①~④)을 가지는지. 2026-10-01 되묻기는 지갑 생성 복구(DQ-17·DQ-33)에 한정해 이 둘은 넣지 않았다. 확인 전에는 영향 칸의 대로 증분 스캔·자동 반영을 하지 않는다.
- 설계 변경(2026-10-11 사용자 결정, ADR-0039): 놓친 Dfns 웹훅은 Wallet History 대사 대신 List Webhook Events의 전달 실패 이벤트(deliveryFailed=true, 재시도 대기 중인 것 포함)를 회수해 같은 입금 판단으로 처리한다(근거 DFNS-WH-05·DFNS-WH-12) — 보관 중인 실패 이벤트(31일)를 모두 읽고, 체크포인트 뒤 처리하지 못한 구간이 30일을 넘으면 사람에게 넘긴다. 그래서 Wallet History 대사는 기본으로 꺼 두고(켜면 지금처럼 사람 대사용 보류), 이 질문은 웹훅·실패 이벤트 회수의 입금 판단 관문이 아니다. 다만 이 질문의 답 전까지 이력 대사 결과는 자동 반영하지 않고(켜도 보류·사람 대사), Dfns의 늦은 상태 재조회는 하지 않는다. 회수가 못 메우는 경우(31일 보관을 넘김, 웹훅이 처음부터 만들어지지 않은 사건)는 이 질문 ①(Wallet History의 빠짐없음)과 같은 공백으로 남는다.
- 직접 시험(2026-10-12, 묶음 M — [dfns-direct-test-2026-10-12-m.md](dfns-direct-test-2026-10-12-m.md)): 웹훅이 있던 기간에는 지갑 이력과 detected 웹훅이 같은 집합·같은 값이었고, 새 이동이 없는 동안 페이지 반복도 같았다. Org 이력에는 index·kind·status·blockNumber가 없었다. ①·④·⑤는 시험으로 답할 수 없어 되묻는다.
- 문안: [send/dfns-history-2026-10-12.md](send/dfns-history-2026-10-12.md)(①·④·⑤) — 준비됨, 보내지 않음. Org 이력에 index 등이 없는 점은 묻지 않는다(2026-10-12 사용자 — 드문 경우라 Org 이력은 훑기에만 쓰고, 한 tx 같은 지갑 여러 이동은 지갑별 이력으로 확인).
- 결정(2026-10-13 사용자 — 실측대로 설계·구현, Dfns 질문을 함께 검토해 정리): 남은 ①④⑤ 되묻기(send/dfns-history-2026-10-12.md)는 보내지 않는다 — 웹훅과 Wallet History는 같은 벤더 기록이라 답이 와도 '벤더가 놓친 이동' 위험이 크게 줄지 않는다. 벤더 기록 누락은 온체인 대사로 메운다(사용자 요구, 설계 전). Wallet History 대사는 지금처럼 기본 꺼짐.

### DQ-39 (P1) 지갑끼리 이동의 Out·In `index` 일치 · 상태: 묻지 않음 — 실측대로(2026-10-13)

> 같은 organization 지갑끼리 ERC-20을 보낼 때 보낸 지갑 Out 사건과 받은 지갑 In 사건의 `index`가 항상 같습니까? `index`는 체인의 무엇에서 옵니까? 재포함 때 두 쪽이 함께 바뀝니까?

- 영향: M3-B 내부 이동 받는 쪽 자동 대조(ADR-0044 U12 ②)의 관문 — M3-B 계획 N2.
- 직접 시험: 묶음 O T14에서 같았다(DFNS-HIST-07, direct-test — 보장 아님).
- 문안: [send/internal-move-2026-10-13.md](send/internal-move-2026-10-13.md) Dfns 본문 — 준비됨, 보내지 않음.
- 결정(2026-10-13 사용자 — 실측대로 설계·구현, Dfns 질문을 함께 검토해 정리): 보내지 않는다. 실측(묶음 O R4, DFNS-HIST-07)대로 — 어긋나면 받는 쪽이 보류될 뿐이고(안전한 쪽), 잘못 맞으려면 txHash·번호·주소·금액이 모두 같아야 한다. M3-B 단계 2 관문을 실측·위험 수용으로 바꾸는 결정(계획 R1)이 필요하다.

### DQ-44 (P2) 웹훅 전달 시간 보장 · 상태: 미문의(2026-11-03, 나중에 보냄 — 급하지 않음)

> `address_watch.blockchain_event` 웹훅을 포함해 웹훅 전달 시간에 보장(SLA)이나 목표가 있습니까?

- 영향: AA를 쓰면 스마트 계정 입금을 주소 감시 웹훅으로 알아챈다 — 검토 메모 [aa-erc4337-prep.md](../../design/aa-erc4337-prep.md) 6절 4번.
- 직접 시험(SaaS, 근거 ID 등록 전): Base Sepolia 3회에서 주소 감시·지갑 웹훅 모두 사건 시각은 블록 뒤 약 3~4초, 보낸 시각은 블록 뒤 20~50초였고 우리 수신은 보낸 뒤 1초 안이었다 — 늦은 것은 사건 뒤 보내기까지(약 17~47초) — [aa-watch-direct-test-2026-11-03.md](aa-watch-direct-test-2026-11-03.md) R3·R4. 앞선 시험 3에서는 지갑 웹훅이 사건 뒤 약 7분에 보내졌다 — [aa-direct-test-2026-11-03.md](aa-direct-test-2026-11-03.md) R12. 그래서 주소 감시 사건이 지갑 사건과 같은 때 생기는지는 묻지 않고, 전달 시간 보장만 묻는다.
- 문안: [send/dfns-aa-2026-11-03.md](send/dfns-aa-2026-11-03.md) · 영문 [send/dfns-aa-2026-11-03.en.md](send/dfns-aa-2026-11-03.en.md) 2번.

## Fireblocks

### FQ-24 (P1) vault 사이 이동의 들어온 거래와 `blockchainIndex` 일치 · 상태: 묻지 않음 — 실측대로(2026-10-13)

> 같은 workspace의 vault끼리 ERC-20을 보낼 때(ONE_TIME_ADDRESS·VAULT_ACCOUNT) 받는 vault에 들어온 거래가 항상 따로 생기고 txHash가 같습니까? 보내는 거래와 들어온 거래의 `blockchainIndex`가 항상 같습니까? 재포함 때 두 쪽이 함께 바뀝니까?

- 영향: M3-B 내부 이동 받는 쪽 자동 대조의 관문 — M3-B 계획 N2·N4.
- 직접 시험: 묶음 O T14(ONE_TIME_ADDRESS)에서 들어온 거래가 따로 생겼고 `blockchainIndex`가 같았으며 들어온 쪽 source.type은 UNKNOWN(FB-TX-28, direct-test — 보장 아님). VAULT_ACCOUNT 목적지는 안 봄.
- 문안: [send/internal-move-2026-10-13.md](send/internal-move-2026-10-13.md) Fireblocks 본문 — 준비됨, 보내지 않음.
- 결정(2026-10-13 사용자 — 실측대로 설계·구현, Dfns 질문을 함께 검토해 정리): DQ-39와 같은 이유로 보내지 않는다 — 실측(묶음 O R3·R13, FB-TX-28·FB-TX-30)대로.

### FQ-02 (P2) SDK 웹훅 검증 헬퍼 계획 · 상태: 미문의

> Java SDK에 Webhooks v2 JWKS 서명 검증 헬퍼를 추가할 계획이 있습니까?

- 출처: [java-sdk](https://github.com/fireblocks/java-sdk) · [Validating webhooks](https://developers.fireblocks.com/reference/validating-webhooks)
- 영향: 직접 구현한 검증 코드를 SDK로 대체할 수 있는지.

### FQ-04 (P1) 전달 순서 · 상태: 공개 문서로 답(2026-10-10, 묻지 않음)

> Webhooks v2는 같은 거래의 이벤트 전달 순서를 보장합니까?

- 출처: [Webhooks overview](https://developers.fireblocks.com/reference/webhooks-overview) · [Responses & retries](https://developers.fireblocks.com/reference/webhooks-gettingstarted-responsesretries)
- 영향: 전이표와 감지 이벤트 합성 규칙의 입력.
- 답(공개 문서): 보장하지 않는다 — "Fireblocks doesn't guarantee delivery of events in the order in which they're generated. Your endpoint shouldn't expect the delivery of events in order."(리소스별로 순서대로 보내려고 시도는 한다). 근거: FB-WH-05. 그래서 묻지 않는다.
- 관찰(2026-10-10, 묶음 H): 거래 1건의 알림 7건은 생성 순서대로 왔고, 재전송된 알림은 같은 알림 id·같은 본문 바이트로 다시 왔다(재전송된 옛 상태 알림이 최신 상태 뒤에 도착할 수 있다). 근거: FB-WH-10(kind direct-test). 설계는 순서 무보장을 전제로 한다(신구 판단은 벤더 시각 — FB-TX-17).

### FQ-15 (P0) 웹훅 없이 누락 이벤트 찾기 · 상태: 회신(2026-07 담당자, 일부 — 빠짐없음·보존 기간은 미회신)

> 웹훅 재전송은 `resend_failed` 최근 24시간, `resend_by_query` 최근 72시간(창 24시간 이하), resource별 최근 30일(거래 id 필요)로 확인했습니다.
> ① `resend_by_query`는 최근 72시간까지만 되돌아봅니다. 72시간이 지났고 거래 id도 모르는 입금 알림은 어떻게 찾습니까? 알림 목록 조회 API의 보존 기간은 얼마입니까?
> ② `GET /v1/transactions`를 명시한 `after`·`before` 창과 `orderBy=createdAt`로 조회하면 그 창의 거래가 빠짐없이 나옵니까?
>   지정할 수 있는 창의 최대 길이와 조회 가능한 과거 기간은 얼마입니까?

- 출처: [Resending webhooks](https://developers.fireblocks.com/reference/webhooks-resend-troubleshooting) · [Get transaction history](https://developers.fireblocks.com/api-reference/transactions/get-transaction-history) · [Fireblocks OpenAPI](https://swagger.fireblocks.com/openapi.yaml)
- 영향: 웹훅과 독립된 벤더 이력 대사(M4)가 원장을 완전히 복원할 수 있는지. 근거: FB-WH-04, FB-TX-02.
- 관련 직접 시험(2026-10-09, 묶음 F — [fb-direct-test-2026-10-09-f.md](fb-direct-test-2026-10-09-f.md), FB-TX-09 — kind direct-test, 운영 코드 인용·환경별 자산 근거 사용 불가): vault 사이 USDC 이동 3건이 목적지 vault로 거른 `GET /v1/transactions`(after·before 창, 30분 88차례)에 같은 id로 매번 나왔고 그 목록에 다른 id 거래는 보이지 않았다(별도 거래 미생성의 증명은 아님). 빠짐없음의 보장(②)·보존 기간(①)은 답하지 않는다(이 관찰을 기록할 때 상태는 미문의였다 — 역사 메모).
- 회신(2026-07 Fireblocks 담당자, 이전 프로젝트 문서(waas-wiki `blockchain-manager/docs/BC/Fireblocks QnA/01-qna.md`의 '담당자 확답 (2026-07)' 절)에 한국어 요약만 있고 원문은 없다 — Fireblocks 담당자에게 받은 답이 맞다는 것은 사용자 확인(2026-10-11)): ① `after`·`before`는 `orderBy`와 무관하게 늘 생성 시각(createdAt) 기준이다 — 그래서 조회 창을 벗어난 뒤 상태가 바뀐 거래는 목록에 다시 뜨지 않으니 단건 조회로 따로 쫓는다. ② `orderBy`를 지정하면 다음 페이지 커서가 오지 않는다. ③ 특정 거래의 갱신 추적은 단건 조회(`GET /v1/transactions/{txId}`)가 권장 방법이다. ④ EVM 입금 알림은 채굴(mined) 시점에 생긴다. ⑤ `limit`은 기본 200·최대 500, `after`가 없으면 기본 범위는 지난 90일이고 바뀔 수 있어 늘 명시한다. ⑥ Viewer(읽기 전용) 권한으로 조회할 수 있다(rate 한도는 workspace 공유 — FQ-05). ⑦ 상태 추적은 웹훅을 권하고, 폴링은 들어오는 웹훅이 막힌 환경의 대안이다. 근거: FB-ANS-04.
- 이 회신이 답하지 않은 것: 질문 ①(72시간이 지나고 거래 id도 모르는 입금 알림 찾기, 알림 목록의 보존 기간)과 ②의 빠짐없음 보장·조회 가능한 과거 기간. 질문 ②의 `orderBy=createdAt` 문구는 회신 ②에 따라 쓰지 않는 쪽이 맞다(BCM 주기 조회는 `orderBy` 없이 창을 명시 — FB-TX-02).

### FQ-20 (P1) 같은 `lastUpdated`의 알림과 빈 `blockInfo` · 상태: 미문의 — 나중에 문의(2026-10-11, 지금은 벤더 문의 어려움)

> 같은 거래의 웹훅 알림 두 건이 `lastUpdated`가 같은데 내용이 다를 수 있습니까(예: `CONFIRMING`에서 확인 0 알림과 확인 1 알림)? 그렇다면 두 알림의 선후는 무엇으로 가립니까?
> `CONFIRMING`에서 `blockInfo`가 비어 있으면(웹훅 `{}`, 조회 `{"blockHash": null}`) 아직 블록에 포함되지 않았다는 뜻입니까? 그때 `blockchainIndex`도 늘 없습니까?

- 출처: [Transaction webhooks](https://developers.fireblocks.com/reference/transaction-webhooks) · [Sub-statuses](https://developers.fireblocks.com/reference/sub-statuses)
- 영향: M2 Fireblocks 신구 판단(벤더 시각)과 블록 정보 없는 관찰의 처리. 지금은 사용자 결정(2026-10-11)으로 `lastUpdated`를 벤더 시각으로 쓴다. 벤더 시각이 있고 블록 해시·레그 번호가 둘 다 없는 들어온(IN) SEEN 관찰만 기록만 하고(그 밖의 신호·벤더 시각 없음은 기존 보류), 같은 레그·같은 블록 주장에서 같은 시각에 사실이 다르면 보류한다(설계 m2-events.md 5.7).
- 관찰(2026-10-10, 묶음 H): 상태가 바뀔 때마다 `lastUpdated`가 커졌지만 `CONFIRMING` 확인 0·확인 1 알림은 같은 값이었고, 확인 0 알림만 `blockInfo`가 비고 `blockchainIndex`가 없었다. 근거: FB-TX-17(kind direct-test). `blockInfo`의 뜻은 FB-TX-13.

### FQ-21 (P1) 재전송 질의의 범위·제한·완료의 뜻 · 상태: 미문의 — 나중에 문의(2026-10-11, 지금은 벤더 문의 어려움) · 직접 시험(2026-10-23 — 기준 시각·경계·완료 시점 관찰, 남은 것은 아래 질문)

> `resend_by_query`의 `startTime`·`endTime`은 어느 시각(알림 `createdAt`·알림 `updatedAt`·거래 `lastUpdated`)으로 거르고, 경계를 포함합니까? `resourceId` 없이 창만 줄 때도 같습니까? 같은 범위를 다시 요청하거나 작업을 동시에 여러 개 돌릴 때 제한(빈도·개수)이 있습니까?
> 작업 상태 `COMPLETED`는 무엇을 뜻합니까 — 다시 보내기를 마쳤다는 뜻입니까, 받는 쪽이 2xx로 답했다는 뜻입니까? `processed`는 무엇을 셉니까? 받는 쪽이 실패하면 어떻게 됩니까? 작업 상태는 얼마 동안 조회할 수 있습니까?
> 서로 다른 재전송 요청이 같은 작업 id를 받습니다. 작업 id는 웹훅마다 하나입니까, 리소스마다 하나입니까? 요청 하나의 완료를 따로 확인하는 방법이 있습니까?

- 출처: [Resending & troubleshooting webhook notifications](https://developers.fireblocks.com/reference/webhooks-resend-troubleshooting)
- 영향: M2 ④b 알림 재전송(창을 겹치게 잡고 중복은 관찰 키로 거른다, `COMPLETED`를 도착 보장으로 읽지 않는다).
- 지금 아는 것: 요청·응답·작업 상태의 형식은 FB-WH-08·FB-WH-09(작업 id는 202 응답의 `Location` 헤더 안). 위 질문의 답은 문서·스키마에 없다.
- 직접 시험(2026-10-23, [기록](fb-direct-test-2026-10-23-q.md) — 1회 관찰, `resourceId`로 거래 하나만 거름, 벤더 보장 아님): 창은 알림 `createdAt`으로 걸렀고(거래 `lastUpdated`·알림 `updatedAt`을 감싼 창은 `200 {"total":0}`) 양 끝을 포함했으며 시작 = 끝은 400이었다(R1·R2). 작업은 0.3~0.6초 안에 `COMPLETED`·`processed` = `total`(고른 알림 수)이 됐지만 Worker 도착은 그 뒤 0.5~58초였다(R4) — 고른 알림이 각각 한 번씩, 원래와 같은 본문으로 왔다(R5·R6). 창이 다른 네 요청이 같은 작업 id를 받았고 그 id는 마지막 요청 값을 보였다(R7). 근거: FB-WH-12(kind direct-test).

### FQ-22 (P1) 들어온 거래의 금액과 자릿수 · 상태: 미문의 — 나중에 문의(2026-10-11, 지금은 벤더 문의 어려움)

> 외부에서 들어온 거래(source `UNKNOWN`)에서 `amountInfo.amount`는 실제로 받은 양입니까? 문서는 "requested amount"라고 합니다. `netAmount`와는 어떻게 다릅니까?
> "transaction_status_updated webhooks contain only up to 17 digits past the decimal place when reporting balances" 주석이 Webhooks v2 거래 본문의 `amountInfo.amount`에도 적용됩니까? 소수 18자리 토큰의 금액은 잘리지 않고 그대로 옵니까?
> `amountInfo`의 금액 문자열은 늘 지수 표기·천 단위 구분자 없는 10진 소수입니까?

- 출처: [Transaction webhooks](https://developers.fireblocks.com/reference/transaction-webhooks)(AmountInfo)
- 영향: M2 금액 관문(최소 단위로 정확히 바꿀 수 있을 때만 확정). 고객 대상 KRWK는 소수 18자리다.
- 지금 아는 것: 필드의 뜻은 FB-TX-14, 금액은 deprecated 숫자 필드가 아니라 `amountInfo` 문자열을 쓴다는 것은 FB-TX-18. 직접 시험 다시 읽기([fb-direct-test-2026-10-11-amount.md](fb-direct-test-2026-10-11-amount.md))에서 `UNKNOWN` 입금 1건의 `amountInfo.amount`가 체인 Transfer 값과 같았고 v2 웹훅의 수수료 문자열에 소수 18자리가 실렸다. 묶음 I([fb-direct-test-2026-10-11-i.md](fb-direct-test-2026-10-11-i.md) — KRWK가 아닌 18자리 테스트넷 토큰 1건)에서는 `amountInfo` 문자열이 출발·`UNKNOWN` 목적지·웹훅·조회 모두 18자리 그대로 체인 Transfer 값과 같았고, deprecated 숫자 필드만 17자리로 반올림됐다. 근거: FB-TX-19(kind direct-test). 받은 양과 요청 양이 다를 때, 17자리 주석의 적용 필드, KRWK 자체는 여전히 질문으로 남는다.
- 관문(2026-10-11 사용자 결정): Fireblocks 금액 관문은 이 질문의 회신 없이 사용자 결정으로 열렸다 — `amountInfo.amount` 문자열을 카탈로그 자릿수로 정확히 바꿀 수 있을 때만 금액을 채우고 그 밖은 보류한다. 남은 위험(KRWK 자체 미관찰, 요청 양과 받은 양이 다를 때, 17자리 주석의 적용 필드)은 설계 [m2-events.md](../../design/m2-events.md) 5.8에 있다. 회신이 오면 그 위험을 다시 본다.

### FQ-23 (P2) 빈 `destinations`와 BROADCASTING의 `destinationAddress` · 상태: 미문의 — 나중에 문의(2026-10-11, 지금은 벤더 문의 어려움)

> 거래의 `destinations`가 빈 배열이거나 없으면 목적지가 하나라는 뜻입니까?
> 문서는 `destinationAddress`가 `CONFIRMING`·`COMPLETED`(또는 그 뒤 `FAILED`·`REJECTED`)에서만 채워진다고 하는데, Webhooks v2에서 `BROADCASTING`부터 채워져 왔습니다. 어느 쪽이 맞습니까?

- 출처: [Transaction webhooks](https://developers.fireblocks.com/reference/transaction-webhooks) · [OpenAPI](https://swagger.fireblocks.com/openapi.yaml)(TransactionResponse.destinations)
- 영향: 다중 목적지 판정과 진행 상태 알림의 해석. 지금 M2는 `BROADCASTING`을 포함한 체인 전 상태를 BCM 정책으로 무시하고, `networkRecords`가 비어 있지 않거나 다중 목적지인 거래는 보류한다 — 답이 와도 바로 바뀌는 처리는 없다.
- 지금 아는 것: 두 출처의 설명 차이는 FB-TX-15 note, `destinationAddress`의 상태별 설명은 FB-TX-13, BROADCASTING 관찰은 묶음 H 기록([fb-direct-test-2026-10-10-h.md](fb-direct-test-2026-10-10-h.md) R7).

### DQ-38 (P1) Ethereum·Base 입금 조기 감지(입금중) · 상태: 회신(2026-10-19 — 온프렘은 설정 가능) · 후속 회신(2026-10-20)

> Ethereum과 Base에서 `wallet.blockchain_event.transfer.included`(Confirmed 전 블록 포함)를 받을 방법이나 지원 계획이 있습니까? 없다면 Confirmed 전 입금을 알기 위해 권하는 방법은 무엇입니까?

- 출처: [Automate Deposits](https://docs.dfns.co/solutions/automate-deposits) · [Supported Networks](https://docs.dfns.co/networks)
- 영향: DAW-CORE의 "입금중" 단계. 지금 Dfns 입금은 입금중(`CONFIRMED`) 없이 입금완료(`FINALIZED`)만 나간다(ADR-0038).
- 지금 아는 것: 공개 문서 표의 Early detection은 Bitcoin·Bitcoin Cash·Dogecoin·Ethereum Classic·Litecoin만 Yes이고 Ethereum·Base는 표시가 없다. 근거: DFNS-NET-04. 직접 시험(묶음 G 실행 4, SaaS EthereumSepolia, [dfns-direct-test-2026-10-10-g.md](dfns-direct-test-2026-10-10-g.md) R10)에서 모든 이벤트를 구독한 웹훅에 transfer.included는 0건이었다(같은 조직 지갑끼리 이동). 근거: DFNS-WH-10. 바깥(Fireblocks vault)에서 보낸 입금도 0건이었다(묶음 K, [dfns-direct-test-2026-10-11-k.md](dfns-direct-test-2026-10-11-k.md) R1). 근거: DFNS-WH-11. 웹훅 스키마의 status enum에는 Included가 있다(DFNS-WH-09).
- 문안: [send/dfns-early-detection-2026-10-11.md](send/dfns-early-detection-2026-10-11.md)(DQ-03·DQ-25 — Confirmation Delay 설정·공지 — 를 3번으로 함께 묻는다).
- 문안 바뀜(2026-10-13): [send/dfns-combined-2026-10-13.md](send/dfns-combined-2026-10-13.md) 1번 — '이 웹훅이 어떤 경우에 오나'로 바꿈(사용자), 앞 문안의 1번(권하는 방법)은 2번과 겹쳐 뺌.
- 회신(2026-10-16 Slack): 지원 네트워크와 Confirmation Delay는 [Supported Networks](https://docs.dfns.co/networks)에 있다고 했다. Bitcoin처럼 확인이 느린 네트워크에서 조기 감지는 거래가 있을 수 있음을 미리 알리는 용도이고, Confirmation Delay를 다 채울 때까지 finality로 보지 않는다고 했다. 회신은 Ethereum·Base를 직접 말하지 않았고, 같은 표에서 두 네트워크의 Early detection 칸이 비어 있다(빈칸이 미지원인지 미표시인지는 문서가 밝히지 않음 — DFNS-CONF-03·DFNS-NET-04). BCM은 조기 감지를 기대하지 않는 것으로 해석하고(직접 시험에서도 오지 않음), 켤 수 있는지·계획은 후속 답을 기다린다. 원문: [send/dfns-early-detection-followup-2026-10-16.en.md](send/dfns-early-detection-followup-2026-10-16.en.md).
- 판단: Dfns 입금은 Ethereum·Base에서 입금중 없이 입금완료만 나간다(지금 설계 그대로, ADR-0038).
- 후속 문의(2026-10-16, 사용자 보냄): Confirmed를 확정으로 쓰려면 Ethereum은 finality(약 15분)까지 기다려야 해 느린 네트워크가 되므로, Ethereum·Base에도 조기 감지를 켤 수 있는지·계획이 있는지 물었다. 문안: [send/dfns-early-detection-followup-2026-10-16.md](send/dfns-early-detection-followup-2026-10-16.md).
- 후속 회신(2026-10-17 Slack): "We confirm Ethereum at 12 blocks (under 3 minutes) so you would get an event from our webhook by then." — 조기 감지를 켤 수 있는지·계획, 12블록이 finality보다 짧다는 점에는 답하지 않았다.
- 두 번째 후속 문의(2026-10-17, 사용자 보냄): 온프렘에서 Confirmation Delay를 직접 늘릴 수 있는지(예: Ethereum은 finalized 블록까지), 늘렸을 때도 블록 포함 시점의 미리 알림을 받을 방법이 있는지. 문안: [send/dfns-12block-followup-2026-10-17.md](send/dfns-12block-followup-2026-10-17.md).
- 두 번째 후속 회신(2026-10-19 Slack): "For on prem we can discuss custom finality set ups. Yes for on-prem it's fully configurable, along with early detection." — 온프렘에서는 확정 설정과 조기 감지를 함께 설정할 수 있고, 맞춤 확정 설정은 Dfns와 상의한다. SaaS(Ethereum·Base)의 조기 감지는 여전히 답이 없다. 조기 감지가 어떤 이벤트(`transfer.included` 등)로 오는지는 온프렘 연동 시험에서 확인한다. 원문: [send/dfns-12block-followup-2026-10-17.en.md](send/dfns-12block-followup-2026-10-17.en.md).
- 세 번째 후속 문의(2026-10-20, 사용자 보냄 — DQ-40과 한 메시지): Ethereum·Base에서 조기 감지를 기본으로 주지 않는 이유(기존 고객사가 확정 전 단계를 중요하게 보지 않아서인지, reorg 위험 등 다른 이유인지)와 기존 고객사들이 확정 전 입금을 보통 어떻게 다루는지. 사유는 사용자에게 "입금 중"을 보여 줄지·온프렘 조기 감지를 켤지 판단. 문안: [send/dfns-followup-2026-10-20.md](send/dfns-followup-2026-10-20.md) · 영문 [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md).
- 세 번째 후속 회신(2026-10-20 Slack): "The time to confirmed hasn't been a meaningful issue so there's been no reason to have an early event on Ethereum or Base." — Ethereum·Base에 조기 이벤트가 없는 이유는 Confirmed까지 시간이 문제 된 적이 없어서라고 했다. 기존 고객사가 확정 전 입금을 어떻게 다루는지에는 답하지 않았다. 온프렘에서 켤 수 있다는 10-19 답은 그대로다. 원문: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md).
- 송금 쪽(2026-10-20, ADR-0064 질문 1·2): 이 질문과 회신은 입금 문맥이다. 조기 감지가 나가는 송금에도 오는지, 늘린 확정 설정이 송금·가속 거래에도 적용되는지는 미확인 — DQ-25 송금 쪽 남은 확인과 같이 온프렘 설치 문서·연동 시험에서 확인한다(새로 묻지 않음). 사용자 결정: 조기 감지는 온프렘 환경에서 켠다.
- 네 번째 회신(2026-10-21 Slack, 사용자 전달): `wallet.blockchain_event.transfer.included`는 **들어온 거래에만**, Early detection이 켜진 네트워크에서만 온다. Ethereum·EthereumSepolia는 지금 꺼져 있어 detected(Confirmed)만 온다(우리 시험과 같음). 켜진 곳은 Included 다음 Confirmed — Included에서 입금 중, Confirmed에서 반영하라고 권함. 원문: [send/dfns-followup-2026-10-20.en.md](send/dfns-followup-2026-10-20.en.md). 그래서: 나가는 송금에는 조기 감지가 없다 — Dfns 송금 컨펌됨은 확정 때 이어서 내는 지금 구현(ADR-0064 3a)이 맞다. 온프렘에서 Ethereum의 Early detection을 켤 수 있는지는 확정 기준과 함께 Dfns 답이 필요하다(DQ-25).
- 영향(설계는 아직 그대로): 온프렘에서 조기 감지를 켜면 Dfns 입금에도 입금중(`CONFIRMED`) 단계를 낼 수 있다 — 지금 설계(입금완료만, ADR-0038)를 바꿀지는 온프렘 설정·연동 시험 뒤 따로 정한다.
