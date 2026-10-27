# 문의 — 제출·멱등·실패 복구

> 목적: 출금 제출이 중복되지 않고, 응답이 유실되거나 실패했을 때 이중 송금 없이 복구하는 방법을 정한다.
> 관련: [architecture.md 4.5](../../design/architecture.md)

## 확인된 사실

- Dfns `externalId`: 같은 URL·같은 전체 본문 재제출은 상태와 무관하게 200 + 기존 엔티티, 다른 본문은 409. 새 논리 전송에는 새 `externalId`가 필요하다([Idempotency](https://docs.dfns.co/api-reference/idempotency), DFNS-IDEMP-01).
- Dfns `externalId`는 1~50자다(Transfer Asset 요청 스키마 `maxLength: 50`, OpenAPI 2.0.112). 같은 `externalId`를 **다른 지갑**에 쓰면 409다 — 유일 범위는 지갑보다 넓다. 최종 상태(`Confirmed`·`Failed`·`Rejected`) 이후 `externalId`는 그 엔티티에 "permanently bound"된다([Transfer Asset](https://docs.dfns.co/api-reference/wallets/transfer-asset), [Idempotency](https://docs.dfns.co/api-reference/idempotency)).
- Dfns 전송 조회는 `walletId` 범위뿐이다 — Get Transfer(`GET /wallets/{walletId}/transfers/{transferId}`), List Transfers(`GET /wallets/{walletId}/transfers`, 쿼리는 `limit`(최대 500)·`paginationToken`뿐, **`externalId` 필터 없음**). 출금 시 BCM은 출발 지갑의 `walletId`를 알고 있으므로(저장된 제출 URL에 포함) 지갑 단위 전체 스캔으로는 찾을 수 있다. 정렬 순서·페이지 일관성은 문서에 없다(DQ-05) ([List Transfers](https://docs.dfns.co/api-reference/wallets/list-transfers), [WalletsClient](https://github.com/dfns/dfns-sdk-java/blob/aa54832889ec57388b3eed5390a183a1786b5098/src/main/java/co/dfns/sdk/wallets/WalletsClient.java), DFNS-TX-02).
- 용어: Dfns **Organization(`orgId`)**은 지갑·사용자·정책·서비스 계정을 담는 최상위 단위이며 고객마다 격리된다([Organizations](https://docs.dfns.co/core-concepts/organizations)).
- Fireblocks `externalTxId`: 중복 제출은 400, `GET /v1/transactions/external_tx_id/{externalTxId}`로 조회한다.
  `Idempotency-Key` 헤더는 POST/PUT, 최대 40자, 24시간 보관([API Idempotency](https://developers.fireblocks.com/reference/api-idempotency),
  [조회 API](https://developers.fireblocks.com/api-reference/transactions/get-a-specific-transaction-by-external-transaction-id), FB-IDEMP-01·FB-IDEMP-02).

## Dfns

### DQ-04 (P0) `Failed`의 의미와 재시도 안전성 · 상태: 회신(2026-09-30)

> 문서마다 `Failed`의 정의가 다릅니다. Transaction Monitoring은 "서명/브로드캐스트 실패 또는 온체인 revert",
> Idempotency 문서는 "블록에 포함된 온체인 실패"로 설명합니다.
> ① API·웹훅에 실제 적용되는 정의는 무엇입니까?
> ② 브로드캐스트 전 실패임을 증명하는 필드(`txHash`·`dateBroadcasted` 부재 등)가 있습니까?
> ③ `Failed` 판정 뒤 그 거래가 나중에 채굴될 수 있습니까?
> ④ abort·cancel과 재시도의 안전한 경계는 어디입니까?

- 출처: [Transaction Monitoring](https://docs.dfns.co/guides/developers/transaction-monitoring) · [Idempotency](https://docs.dfns.co/api-reference/idempotency) · [Abort Transfer](https://docs.dfns.co/api-reference/wallets/abort-transfer) · [Cancel Transfer](https://docs.dfns.co/api-reference/wallets/cancel-transfer)
- 영향: 출금 실패 후 자동 재시도 여부. 이중 송금 위험 때문에 자동 재시도는 하지 않고 보류한다(정책 유지).
- 문서 정의: 2026-10-08 다시 확인하니 두 문서 모두 Failed를 브로드캐스트 전 실패와 온체인 실패 둘 다로 설명한다 — DFNS-TX-01(verified). 위 질문의 "문서마다 다르다"는 질문을 보낸 때(2026-09-28 확인, conflict)의 상태다.
- 회신: 2026-09-30 Slack(설계 후속 회신) — ① Failed는 브로드캐스트 전 실패(서명·브로드캐스트 실패, 정책·governance 거절, abort — 체인에 가지 않았고 nonce가 풀림)와 브로드캐스트 후 실패(채굴 뒤 온체인 revert)를 모두 포함한다. Transaction Monitoring 설명이 맞고, Idempotency 문서의 "Failed = 온체인 확정"은 틀려서 고치는 중이다. ② txHash(또는 dateBroadcasted·dateConfirmed)로 가린다: txHash가 없으면 브로드캐스트되지 않았고, 있으면 채굴된 뒤 revert된 것이다. reason 필드에 실패 내용이 있다. ③ txHash 없는 Failed는 조립·브로드캐스트된 적이 없고 nonce가 풀려 나중에 채굴될 수 없다. 예외: reason이 "duplicate transaction"으로 시작하면 다른 요청이 같은 바이트를 만든 것이라 그쪽 txHash로 자금이 움직였을 수 있으니 다시 보내기 전에 확인한다. ④ 안전하게 다시 보내는 규칙: Pending·Executing(서명 전) → Abort Transfer 뒤 새 externalId로 다시 보낸다(서명이 있으면 abort가 거절되므로, abort가 성공하면 원래 거래는 절대 브로드캐스트되지 않는다). txHash 없는 Failed → 새 externalId로 다시 보내도 안전하다. txHash 있는 Failed → 이미 실행되고 revert됐다(가스 외 자금 이동 없음). 새 시도는 정당하지만 reason과 온체인을 먼저 확인한다. Broadcasted → 그냥 다시 보내면 안 된다(아직 확정될 수 있음). Speed Up이나 EVM Cancel Transfer(같은 nonce로 0 value 교체)를 쓰고 최종 상태를 기다린 뒤 다시 보낸다. 근거: DFNS-ANS-29.

### DQ-05 (P0) 재제출 없이 `externalId`로 전송 찾기 · 상태: 회신(2026-09-30)

> 출금 응답이 유실됐을 때, 재제출하지 않고 조회만으로 그 `externalId`의 전송이 만들어졌는지 확인하려 합니다. 출발 지갑의 `walletId`는 알고 있습니다.
> ① List Transfers(`GET /wallets/{walletId}/transfers`)에서 `externalId`로 거르는 방법이 있거나 계획되어 있습니까?
> ② 없다면 지갑의 전송 목록을 끝까지 스캔해야 합니다. 기본 정렬 순서는 무엇입니까? 페이지를 넘기는 사이 새 전송이 생기면 항목이 빠지거나 겹칠 수 있습니까?
> ③ Transfer Asset 요청이 접수된 직후 List Transfers에 바로 나타납니까(read-after-write)? 늦게 나타날 수 있다면 최대 얼마나 늦습니까?

- 출처: [List Transfers](https://docs.dfns.co/api-reference/wallets/list-transfers) · [Get Transfer](https://docs.dfns.co/api-reference/wallets/get-transfer) · [Idempotency](https://docs.dfns.co/api-reference/idempotency) · [dfns-sdk-java WalletsClient](https://github.com/dfns/dfns-sdk-java/blob/aa54832889ec57388b3eed5390a183a1786b5098/src/main/java/co/dfns/sdk/wallets/WalletsClient.java)
- 영향: 제출 응답 유실 시 복구 경로. 지금은 같은 원문 재제출(200 + 기존 엔티티)로 복구하는데, 첫 요청이 Dfns에 닿지 않았다면 재제출이 전송을 새로 만든다 — "보내지 않고 확인만 하는" 경로가 없다. 조회가 보장되면 재제출 전에 조회하거나, "제출 안 됨"을 확인하고 포기할 수 있다.
- 회신: 2026-09-30 Slack(설계 후속 회신) — ① 지금은 List Transfers에 externalId 필터가 없고 Get Transfer는 transferId가 필요하다. 기능 요청으로 올렸다고 한다. 권장 우회: 같은 Create Transfer 요청을 같은 externalId로 다시 보내면 멱등이 적용되어 transferId를 포함한 원래 전송을 200으로 돌려주며 자금을 다시 옮기지 않는다(다른 점이 있으면 409이고 본문에 원래 id·externalId가 들어 있다). ② 목록을 넘길 때 기본 정렬은 dateRequested 내림차순(최신순)이고, paginationToken 기반 keyset 방식이라 넘기는 사이 새 전송이 생겨도 아직 안 본 행이 빠지거나 겹치지 않는다(새 전송은 맨 위로 가서 같은 순회의 뒷쪽 페이지에 나오지 않는다). 같은 밀리초 시각의 두 전송에는 좁은 예외가 있어 고치는 중이다. ③ 200을 돌려주기 전에 전송 행을 동기로 쓰므로 Get·List Transfers로 바로 조회된다(상태만 비동기로 바뀐다). 근거: DFNS-ANS-30.

### DQ-13 (P0) `externalId` 유일 범위와 멱등 유지 기간 · 상태: 회신(2026-09-30)

> `externalId`는 1~50자이고, 같은 값을 다른 지갑에 쓰면 409이며, 최종 상태(`Confirmed`·`Failed`·`Rejected`) 이후에는 그 엔티티에 영구히 묶이는 것으로 확인했습니다.
> ① 유일 범위는 Organization(`orgId`) 전체입니까? Transfer Asset과 Broadcast Transaction이 같은 `externalId` 공간을 공유합니까?
> ② 최종 상태 이전(`Pending`·`Executing`·`Broadcasted`)에도 기한 없이 묶입니까? 멱등 기록에 만료(TTL)나 엔티티 보관 기간이 있어, 오래 지난 뒤 같은 요청을 재제출하면 새 전송이 만들어질 수 있습니까?

- 출처: [Idempotency](https://docs.dfns.co/api-reference/idempotency) · [Transfer Asset](https://docs.dfns.co/api-reference/wallets/transfer-asset)
- 영향: 늦은 재제출이 새 전송을 만들 수 있으면 이중 송금이 된다 — 재제출을 허용하는 기한을 정한다. 제출 멱등 키 형식(`{externalTxId}-{attempt}`)은 50자 이내여야 한다(구현 확인 필요).
- 회신: 2026-09-30 Slack(설계 후속 회신) — ① 유일 범위는 Organization 전체이며 모든 지갑에 걸친다(다른 지갑에 같은 값이면 409). 지갑별로 나누려면 지갑·계정 식별자를 externalId에 직접 넣으라고 한다. ② 기한이 없고, 전송이 만들어진 순간부터 영구히 묶인다. 어떤 상태(Pending·Executing·Broadcasted·Confirmed·Failed·Rejected)에서도 같은 요청(같은 지갑 + 바이트까지 같은 본문 + 같은 externalId)을 다시 보내면 기존 전송을 200으로 돌려주며, 두 번째 전송을 만들거나 실패한 전송을 재시도하지 않는다. 그래서 한참 뒤에 다시 보내도 새 전송이 생기지 않는다. 같은 externalId에 본문이나 지갑이 다르면 409, 실패한 출금을 다시 하려면 새 externalId를 써야 한다. 근거: DFNS-ANS-31.

### DQ-18 (P0) 전송의 `txHash`와 블록 좌표 · 상태: 묻지 않음 — 실측대로(2026-10-13)

> `wallet.transfer.confirmed` 웹훅과 전송 조회 응답에 `txHash`가 항상 오고 바뀌지 않습니까? 포함 `blockNumber`·`blockHash`를 제공합니까?
> Speed Up Transfer·Cancel Transfer로 교체 거래가 생기면(온프렘에서 쓸 수 있는 경우, DQ-27) 전송의 `txHash`는 교체 거래 것으로 바뀝니까? 그 변경은 어떤 이벤트로 알려줍니까?
> 원 거래와 교체 거래 중 어느 것이 포함될지 모르는 동안 두 `txHash`를 모두 조회할 수 있습니까?

- 출처: [Transfer confirmed](https://docs.dfns.co/api-reference/wallets/transfer-confirmed) · [Get Transfer](https://docs.dfns.co/api-reference/wallets/get-transfer) · [Speed Up Transfer](https://docs.dfns.co/api-reference/wallets/speed-up-transfer) · [Cancel Transfer](https://docs.dfns.co/api-reference/wallets/cancel-transfer)
- 영향: `txHash`의 안정성과 교체 거래 추적. 전송 요청과 온체인 이동 이벤트를 잇는 공식 키는 [finality.md DQ-19](finality.md) ②에서 묻는다.
- 관련 회신: 2026-09-30 Slack(설계 후속 회신) DQ-19 답에서 — txHash는 전송 객체와 온체인 이벤트 모두에 있다. 교체 거래(speed-up) 때 txHash가 바뀌는지, 블록 좌표를 주는지는 답이 없다.
- 직접 시험(2026-10-11~12, SaaS sandbox — DFNS-TX-07·DFNS-TX-11): Speed Up은 별도 거래로 만들어지고 원 전송 객체는 `replacementId`만 생긴다. 가속이 이긴 경우 가속 뒤 원 전송 조회는 `Broadcasted`·원 txHash였고 약 30분 관찰 동안 원 전송의 confirmed·failed 사건이 없었으며, 원 거래가 이긴 경우 전송은 원 txHash로 `Confirmed`, 진 가속 거래는 몇 시간 뒤 `wallet.transaction.failed`였다. 그래서 가속한 Dfns 송금의 확정·실패 판단은 이 질문의 답에 걸려 있다(M3-A 설계 13절 미정 항목).
- 문안: [send/dfns-speedup-2026-10-12.md](send/dfns-speedup-2026-10-12.md)(가속 전송의 최종 신호·진 가속의 실패 알림·시각 필드가 가리키는 거래·여러 번 호출과 멱등) — 준비됨, 보내지 않음.
- 결정(2026-10-13 사용자 — 실측대로 설계·구현, Dfns 질문을 함께 검토해 정리): 되묻기 문안(send/dfns-speedup-2026-10-12.md)은 보내지 않는다. 가속 거래(replacementId)가 Confirmed면 그 거래로 확정(묶음 N R6, DFNS-TX-07), 원 전송이 Confirmed면 원 거래로 확정(묶음 O R9, DFNS-TX-11), 확정 시각은 가속 거래가 이기면 그 가속 거래 객체의 dateConfirmed(묶음 N R9 — 가속 거래가 이긴 경우의 웹훅 본문 관찰), 원 전송이 이기면 원 전송의 dateConfirmed(DFNS-TX-09). 다시 부르기의 멱등은 직접 시험으로 본다. 자동 판단에 쓰려면 위험 수용 결정(ADR)이 필요하다.

## Fireblocks

### FQ-07 (P1) `Idempotency-Key`와 `externalTxId` 병용 · 상태: 종결 — 묻지 않음(2026-10-22 사용자 결정)

- 결정(2026-10-22 사용자, 리뷰 823 Critical): 공식 문서가 거래 생성에는 `Idempotency-Key`를 쓰지 말고 `externalTxId`를 쓰라고 한다([API Idempotency](https://developers.fireblocks.com/reference/api-idempotency) — FB-IDEMP-01 정정). 송금 코드는 거래 생성(가속 포함)에 `externalTxId`만 싣는다. 아래 병용 질문과 직접 시험 결과는 기록으로 남긴다.

> 거래 생성에 `Idempotency-Key` 헤더와 `externalTxId`를 함께 보낼 때 우선순위와 동작은 무엇입니까?
> 24시간이 지난 뒤 같은 `Idempotency-Key`로 재전송하면 어떻게 됩니까?

- 출처: [API Idempotency](https://developers.fireblocks.com/reference/api-idempotency)
- 영향: 요청 재전송 키와 업무 멱등 키의 역할 분리.
- (아래는 종결 전 기록) 직접 시험(2026-10-06 사용자 결정 — impl 계약 테스트, 실행은 사용자 지시): 시험에서 고른 조건(같은 키·다른 `externalTxId`, 다른 키·같은 `externalTxId`)에서 받은 응답, 고른 조건으로 24시간 뒤 같은 `Idempotency-Key`를 다시 보냈을 때 받은 응답. 벤더 답 필요: 두 값의 공식 우선순위와 동작 보장, 24시간 뒤 동작의 보장.
- 직접 시험 결과(2026-10-07, US 테스트넷 workspace, 1회 관찰·보장 아님): 같은 키·다른 externalTxId는 둘 다 200·같은 거래(첫 응답 재생, 둘째 externalTxId 조회는 404 code 1439), 다른 키·같은 externalTxId는 둘째가 400 code 1438(FB-IDEMP-05). 기록: [fb-direct-test-2026-10-07-fq06-07-12.md](fb-direct-test-2026-10-07-fq06-07-12.md). 남은 벤더 답 필요 항목은 위 줄 그대로.

### FQ-12 (P0) `externalTxId` 제약 · 상태: 일부 확인(직접 시험 2026-10-07), 나머지 미문의

> `externalTxId`의 최대 길이, 유일 범위, 보존 기간은 무엇입니까? 실패·거절된 거래의 `externalTxId`를 재사용할 수 있습니까?
> 제출 직후 `external_tx_id` 조회에 바로 반영됩니까(read-after-write)?

- 출처: [API Idempotency](https://developers.fireblocks.com/reference/api-idempotency) · [Get transaction by external ID](https://developers.fireblocks.com/api-reference/transactions/get-a-specific-transaction-by-external-transaction-id)
- 영향: 응답 유실 복구에서 "조회 결과 없음"을 "제출 안 됨"으로 믿어도 되는지.
- 직접 시험(2026-10-06 사용자 결정 — impl 계약 테스트, 실행은 사용자 지시): 시험에서 고른 길이에서 받은 응답, 고른 중복 조건(같은 값 재사용, 실패·거절된 거래의 값 재사용)에서 받은 응답, 제출 직후 조회에 보였는지. 벤더 답 필요: 공식 최대 길이와 유일 범위, 보존 기간, 실패·거절 거래 값 재사용 규칙, 조회 반영이 늘 바로 되는지(관찰은 보장이 아님).
- 직접 시험 결과(2026-10-07, US 테스트넷 workspace, 1회 관찰·보장 아님): 길이 32·36·64·100자는 200·생성 직후 조회에 보임, 256자는 HTTP 500(code 1404) 결과 불명(직후 조회 404 code 1439는 부재 증명 아님), 같은 값 새 키 재사용과 FAILED 거래 값 재사용은 400 code 1438, 잔액 초과도 생성은 200이고 FAILED(INSUFFICIENT_FUNDS)(길이·조회·재사용 FB-TX-06, 잔액 초과 FB-TX-07). 기록: [fb-direct-test-2026-10-07-fq06-07-12.md](fb-direct-test-2026-10-07-fq06-07-12.md). 남은 벤더 답 필요 항목은 위 줄 그대로.
