# BCM API — 계정·주소 발급·송금

정본은 [openapi.yaml](openapi.yaml)(OpenAPI 3.1.0)이고, 이 문서는 그것으로 만든 생성본입니다. 손으로 고치지 않습니다.

## 공통

서버: `/blockchain/manage-api`

**요청 형식**
- 본문이 있는 요청(`POST`)은 `Content-Type: application/json`만 받습니다.
  - `; charset=UTF-8` 같은 파라미터는 붙여도 됩니다.
  - 없거나 다른 형식이면 415입니다.
- 본문은 JSON 객체입니다. 필드 이름은 camelCase입니다.

**요청 번호 `X-Request-Id`(선택)**
- 1~64자 영문·숫자·`-`·`_`.
- 보내면 그 값이 응답 `meta.requestId`와 응답 헤더에 그대로 실립니다. 없으면 BCM이 UUID를 만듭니다.
- 형식이 틀리면 400 `VALIDATION_FAILED`(`field = X-Request-Id`)입니다. 이때 응답의 요청 번호는 BCM이 새로 만든 UUID입니다.

**성공 응답** — `data`의 `{ … }`는 생략 표기입니다.
```
{
  "data": { … },
  "meta": {
    "requestId": "req-20260930-0001"
  }
}
```
- 응답의 모든 칸은 늘 있습니다. 값이 없으면 null입니다.
- 페이지로 나누는 목록은 응답에 늘 `pagination`이 있습니다.
- `hasMore`가 true면 `nextCursor`를 다음 요청의 `cursor`로 그대로 보냅니다. `hasMore: false`면 끝이고, 그때 `nextCursor`는 null입니다(운영 API는 그 API 설명을 따릅니다).
- 커서는 같은 경로·같은 조건·같은 `order`에서만 씁니다. 바꾸면 400(`field = cursor`)입니다.
```
"pagination": {
  "nextCursor": "q7Zk3pT8vWn2LxR9bH4d",
  "hasMore": true
}
```

**오류 응답**
- 모양·코드 표·모든 API에 나는 공통 오류는 [오류 코드](index.html#api-errors) 페이지에 있습니다. API마다 날 수 있는 오류는 그 API 페이지 끝의 표에 있습니다.

**시각**
- 시각은 ISO 8601 UTC 밀리초입니다(`2026-09-30T01:02:03.123Z`).

**주소**
- 응답의 주소(발급·조회·송금 레그)는 네트워크 형식의 정규형입니다. EVM은 소문자, Solana는 base58 그대로(대소문자를 가림)입니다.

**용어**

- Crockford Base32: UUID 128비트를 26자로 줄여 쓰는 방식입니다. 헷갈리는 글자(i·l·o·u)를 빼고 숫자와 소문자만 씁니다.

## 오류 코드

**오류 응답**
```
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "the request is invalid",
    "details": [
      { "field": "X-Request-Id", "reason": "must be 1..64 characters of A-Z a-z 0-9 - _" }
    ]
  },
  "meta": {
    "requestId": "0193f2a4-6c1e-7b3d-9a8f-2e4c6b8d0f12"
  }
}
```
- `message`는 사람이 읽는 설명입니다. 분기는 `code`와 `details`로만 합니다.
- `details`는 늘 있습니다. 상세가 없는 코드는 null입니다.
- API마다 날 수 있는 코드는 그 API 페이지 끝의 오류 표에 있습니다.

| code | HTTP | 뜻 | details |
|---|---|---|---|
| `VALIDATION_FAILED` | 400 | 형식·길이·용도 규칙·JSON 오류 | `[{field, reason}]` — JSON 모양 문제는 첫 하나, 값 규칙 문제는 모아 한 번에 |
| `AMOUNT_PRECISION_EXCEEDED` | 400 | 송금 금액의 소수가 그 자산의 자릿수보다 김(소수 끝의 0을 뗀 뒤) — 반올림하지 않습니다 | `{field, decimals}` 또는 `[{index, field, decimals}]` — 금액 필드와 그 자산의 자릿수 |
| `ASSET_NOT_SUPPORTED` | 400 | 이 배포가 지원하지 않는 (네트워크, 자산) — `GET /assets`에 없는 조합 | `[{index}]` 또는 `null` — 주소 발급은 목록에 없는 조합의 `assets` 번째(0부터) 전부(같은 조합이 여러 번이면 그 번째 모두), 내부 이동은 `legs`의 몇 번째인지(0부터, 없는 네트워크면 모든 이동), 출금은 null |
| `ACCOUNT_NOT_FOUND` | 404 | 경로의 계정이 없음(형식이 틀린 id 포함) | `null` |
| `EVENT_NOT_FOUND` | 404 | 경로의 이벤트가 BCM에 없음(형식이 틀린 id 포함) | `null` |
| `ADDRESS_STOCK_UNAVAILABLE` | 503 | 주소 발급에 줄 주소가 준비되지 않음 — 아무것도 바꾸지 않습니다. `Retry-After`(초) 뒤에 같은 요청을 다시 보냅니다 | `null` |
| `CONFLICT` | 409 | 같은 키·같은 자리와 부딪히거나 그 사이 바뀜 — 같은 `externalAccountId`에 다른 용도(고객·은행 계정 통틀어), 주소 발급에 이 계정에서 뺀 (네트워크, 자산), 송금 비상 정지의 버전 불일치 | `{reason}` 또는 `{reason, indexes}` — `PURPOSE_MISMATCH` · `MAPPING_REMOVED`(`indexes`에 뺀 조합의 `assets` 번째(0부터) 전부) · `HALT_VERSION_CHANGED` |
| `INTERNAL` | 500 | 예상하지 못한 오류 | `null` |
| `UNSUPPORTED_OPERATION` | 400 | 네트워크·자산은 지원하지만 그 송금은 지원하지 않음 | `null` |
| `IDEMPOTENCY_KEY_REUSED` | 409 | 같은 멱등 키(송금 요청 본문의 `externalTxId`)에 다른 내용 | `{bcTxId}` — 그 키로 이미 있는 송금 `{bcTxId}` |
| `SOURCE_NOT_ALLOWED` | 400 | 출발을 받지 않음 — 사유는 `details.reason` | `{reason}` 또는 `{reason, index}` — `SOURCE_NOT_FOUND`(출발 계정이 없거나(형식이 틀린 id 포함) 그 네트워크의 주소·벤더 지갑이 없거나 출발 계정에 그 (네트워크, 자산)이 매핑돼 있지 않음, 출금은 그 (네트워크, 자산)으로 출금할 지갑이 아직 준비되지 않음). 내부 이동은 `index`도 실음 — 매핑 때문이면 그 이동 위치(`legs`의 0부터, 여러 이동이면 앞 이동), 출발 계정 자체 때문이면 null |
| `DESTINATION_NOT_ALLOWED` | 400 | 받는 곳을 받지 않음 — 사유는 `details.reason` | `{reason}` 또는 `{reason, index}` — `SAME_ACCOUNT`(내부 이동의 한 이동에서 보내는 계정과 받는 계정이 같음, `index`에 이동 위치) · `DESTINATION_NOT_FOUND`(내부 이동의 받는 계정이 없거나(형식이 틀린 id 포함) 그 네트워크에 주소가 없거나 받는 계정에 그 (네트워크, 자산)이 매핑돼 있지 않음, `index`에 이동 위치) · `INTERNAL_DESTINATION`(출금의 받는 주소가 요청한 네트워크에서 BCM이 관리하는 주소) |
| `NOT_FOUND` | 404 | 경로의 자원이 없음(형식이 틀린 id 포함) — 계정은 `ACCOUNT_NOT_FOUND` | `{resource}` — `TRANSFER` |
| `TRANSFERS_HALTED` | 503 | 송금 비상 정지 중 — 새 송금 요청을 받지 않고 아무것도 남기지 않습니다. 같은 키로 나중에 다시 보냅니다(`Retry-After` 없음) | `null` |

**400 `VALIDATION_FAILED`가 되는 경우**
- JSON 모양이 틀린 경우 — 처음 찾은 문제 하나만 알립니다.
  - 깨진 JSON, 중복 키, 객체 뒤에 붙은 값
  - 모르는 필드, 빠진 필드
  - 타입이 다른 값(문자열 자리에 숫자 등), `null`
- 값 규칙이 틀린 경우(형식·길이·용도) — 모두 모아 한 번에 알립니다.
- 모양을 먼저 보고, 모양이 맞을 때만 값을 봅니다.

**공통 오류** — 모든 API에 날 수 있어 API마다의 오류 표에는 싣지 않습니다.
- 400 `VALIDATION_FAILED` — `X-Request-Id` 형식(`field = X-Request-Id`)
- 500 `INTERNAL` — 예상하지 못한 오류
- 415 — 본문이 있는 요청(`POST`)의 `Content-Type`이 `application/json`이 아님
- 404·405 — 없는 경로, 허용하지 않는 메서드
- 404·405·415는 이 형식이 아니라 프레임워크 기본 응답입니다. 이때도 `X-Request-Id` 헤더는 실립니다.

**오류 `details` 칸**

`ValidationFailedBody` (`VALIDATION_FAILED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `array<object>` | 형식·길이·용도 규칙·JSON 오류 — 형식: 개수 ≥ 1 |
| `details[].field` | `string` | 필수 |
| `details[].reason` | `string` | 필수 |

`AmountPrecisionExceededBody` (`AMOUNT_PRECISION_EXCEEDED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 송금 요청 금액의 소수가 그 자산의 자릿수보다 길다(소수 끝의 0을 뗀 뒤) — 반올림하지 않고 아무것도 남기지 않는다 |
| `details.field` | `string` | 필수. 금액 필드(`amount`) |
| `details.decimals` | `integer` | 필수. 그 자산의 자릿수 — 소수는 이 자릿수까지 — 형식: 범위 ≥ 0 |

`AssetNotSupportedBody` (`ASSET_NOT_SUPPORTED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `array<object>` | 이 배포가 지원하지 않는 (네트워크, 자산) — `GET /assets`에 없는 조합 — 형식: 개수 ≥ 1 |
| `details[].index` | `integer` | 필수 — 형식: 범위 ≥ 0 |

`NotFoundBody` (`NOT_FOUND`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 경로의 자원이 없음(형식이 틀린 id 포함) — 계정은 `ACCOUNT_NOT_FOUND` |
| `details.resource` | `string(enum)` | 필수. 없는 것 — 경로의 송금. 계정은 `ACCOUNT_NOT_FOUND` — 형식: 값 `TRANSFER` |

`ConflictBody` (`CONFLICT`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 같은 키·같은 자리와 부딪히거나 그 사이 바뀜 — 같은 `externalAccountId`에 다른 용도(고객·은행 계정 통틀어), 주소 발급에 이 계정에서 뺀 (네트워크, 자산), 송금 비상 정지의 버전 불일치 |
| `details.reason` | `string(enum)` | 필수 — 형식: 값 `PURPOSE_MISMATCH`, `HALT_VERSION_CHANGED` |

`MappingRemovedBody` (`CONFLICT`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 주소 발급 요청에 이 계정에서 뺀 (네트워크, 자산)이 있다 — 요청 전체를 바꾸지 않는다 |
| `details.reason` | `string(enum)` | 필수 — 형식: 값 `MAPPING_REMOVED` |
| `details.indexes` | `array<integer>` | 필수. 이 계정에서 뺀 조합의 `assets` 번째(0부터) 전부 — 같은 조합이 여러 번이면 그 번째 모두 — 형식: 개수 ≥ 1 · 항목 범위 ≥ 0 |

`SourceNotAllowedBody` (`SOURCE_NOT_ALLOWED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 출발을 받지 않음 — 사유는 `details.reason` |
| `details.reason` | `string(enum)` | 필수 — 형식: 값 `SOURCE_NOT_FOUND` |

`DestinationNotAllowedBody` (`DESTINATION_NOT_ALLOWED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 받는 곳을 받지 않음 — 사유는 `details.reason` |
| `details.reason` | `string(enum)` | 필수 — 형식: 값 `INTERNAL_DESTINATION` |

`InternalSourceNotAllowedBody` (`SOURCE_NOT_ALLOWED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 내부 이동 요청의 출발 계정 오류 — 매핑 때문이면 문제 이동의 위치를 함께 싣는다 |
| `details.reason` | `string(enum)` | 필수 — 형식: 값 `SOURCE_NOT_FOUND` |
| `details.index` | `integer \| null` | 필수. 출발 계정에 매핑이 없는 이동의 위치(`legs`의 0부터, 여러 이동이면 앞 이동). 출발 계정 자체 때문이면 null — 형식: 범위 ≥ 0 |

`InternalDestinationNotAllowedBody` (`DESTINATION_NOT_ALLOWED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 내부 이동 요청의 받는 계정 오류 — 문제 이동의 위치를 함께 싣는다 |
| `details.reason` | `string(enum)` | 필수 — 형식: 값 `SAME_ACCOUNT`, `DESTINATION_NOT_FOUND` |
| `details.index` | `integer` | 필수. 문제 이동의 위치(`legs`의 0부터) — 형식: 범위 ≥ 0 |

`IdempotencyKeyReusedBody` (`IDEMPOTENCY_KEY_REUSED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `object` | 같은 멱등 키(송금 요청 본문의 `externalTxId`)에 다른 내용 |
| `details.bcTxId` | `string` | 필수 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |

`ItemsAmountPrecisionExceededBody` (`AMOUNT_PRECISION_EXCEEDED`)

| 칸 | 타입 | 설명 |
|---|---|---|
| `details` | `array<object>` | 내부 이동 요청에서 금액의 소수가 그 자산의 자릿수보다 긴 이동(소수 끝의 0을 뗀 뒤) — 반올림하지 않고 아무것도 남기지 않는다 — 형식: 개수 ≥ 1 |
| `details[].index` | `integer` | 필수. 이동 위치(`legs`의 0부터) — 형식: 범위 ≥ 0 |
| `details[].field` | `string` | 필수. 금액 필드(`legs[n].amount` — n은 같은 항목의 `index`) |
| `details[].decimals` | `integer` | 필수. 그 자산의 자릿수 — 소수는 이 자릿수까지 — 형식: 범위 ≥ 0 |

**공통 오류 응답 예시**

예시 — 400 `ValidationFailed` `VALIDATION_FAILED`

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "the request is invalid",
    "details": [
      {
        "field": "limit",
        "reason": "must be an integer from 1 to 500"
      },
      {
        "field": "order",
        "reason": "must be asc or desc"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261021-0011"
  }
}
```

예시 — 500 `InternalError` `INTERNAL`

```json
{
  "error": {
    "code": "INTERNAL",
    "message": "internal error",
    "details": null
  },
  "meta": {
    "requestId": "req-20260930-0001"
  }
}
```

예시 — 404 `AccountNotFound` `ACCOUNT_NOT_FOUND`

```json
{
  "error": {
    "code": "ACCOUNT_NOT_FOUND",
    "message": "account not found",
    "details": null
  },
  "meta": {
    "requestId": "req-20260930-0002"
  }
}
```

예시 — 400 `IssueRequestInvalid` · `assets`가 빈 배열

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "the request is invalid",
    "details": [
      {
        "field": "assets",
        "reason": "must have at least 1 item"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261208-0001"
  }
}
```

예시 — 400 `IssueRequestInvalid` · 자산 목록에 없는 조합 — `assets`의 두 번째·세 번째

```json
{
  "error": {
    "code": "ASSET_NOT_SUPPORTED",
    "message": "the asset is not supported",
    "details": [
      {
        "index": 1
      },
      {
        "index": 2
      }
    ]
  },
  "meta": {
    "requestId": "req-20261208-0002"
  }
}
```

예시 — 409 `MappingRemoved` · `assets`가 Base KRWK · Ethereum KRWK · Base KRWK — 이 계정에서 뺀 Base KRWK가 0·2번째(Ethereum KRWK는 처음 더하는 조합이지만 요청 전체를 바꾸지 않음)

```json
{
  "error": {
    "code": "CONFLICT",
    "message": "a requested asset was removed from this account and cannot be added again",
    "details": {
      "reason": "MAPPING_REMOVED",
      "indexes": [
        0,
        2
      ]
    }
  },
  "meta": {
    "requestId": "req-20261210-0001"
  }
}
```

예시 — 503 `AddressStockUnavailable` `ADDRESS_STOCK_UNAVAILABLE`

```json
{
  "error": {
    "code": "ADDRESS_STOCK_UNAVAILABLE",
    "message": "addresses are not ready — send the same request again later",
    "details": null
  },
  "meta": {
    "requestId": "req-20261028-0001"
  }
}
```

503 `AddressStockUnavailable` 응답 헤더

- 헤더 `Retry-After` (integer): 다시 보내기까지 기다릴 초 — 형식: 범위 ≥ 1

예시 — 400 `AssetsBodyInvalid` `VALIDATION_FAILED` — 본문 형식

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "the request is invalid",
    "details": [
      {
        "field": "assets",
        "reason": "must have at least 1 item"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261208-0003"
  }
}
```

예시 — 409 `IdempotencyKeyReused` `IDEMPOTENCY_KEY_REUSED`

```json
{
  "error": {
    "code": "IDEMPOTENCY_KEY_REUSED",
    "message": "the idempotency key was used for another transfer",
    "details": {
      "bcTxId": "trf_01k7c2a3b4c5d6e7f8g9h0j1k2"
    }
  },
  "meta": {
    "requestId": "req-20261012-0003"
  }
}
```

예시 — 503 `TransfersHalted` `TRANSFERS_HALTED` — `Retry-After` 없음

```json
{
  "error": {
    "code": "TRANSFERS_HALTED",
    "message": "transfers are halted — send the same request again later",
    "details": null
  },
  "meta": {
    "requestId": "req-20261015-0002"
  }
}
```

예시 — 404 `TransferNotFound` `NOT_FOUND` — `details.resource` `TRANSFER`

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "no such transfer",
    "details": {
      "resource": "TRANSFER"
    }
  },
  "meta": {
    "requestId": "req-20261012-0002"
  }
}
```

예시 — 400 `EmptyBodyInvalid` `VALIDATION_FAILED` — 본문이 빈 JSON 객체가 아님

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "the request is invalid",
    "details": [
      {
        "field": "note",
        "reason": "unknown field"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261127-0001"
  }
}
```

예시 — 404 `EventNotFound` `EVENT_NOT_FOUND`

```json
{
  "error": {
    "code": "EVENT_NOT_FOUND",
    "message": "event not found",
    "details": null
  },
  "meta": {
    "requestId": "req-20261030-0003"
  }
}
```

## 계정·주소

### 고객 계정 만들기 (멱등)

`POST /accounts` — 고객 계정 만들기 (멱등)

[흐름 보기](flows.html#flow-createAccount)

#### 설명

- 고객 계정을 만듭니다.
- 처음이면 201입니다. 같은 `externalAccountId`로 다시 보내면 200과 기존 계정을 줍니다.
- `externalAccountId` 하나에 계정 하나입니다(고객·은행 계정 통틀어). 은행 계정이 이미 쓰는 값이면 409 `CONFLICT`(`PURPOSE_MISMATCH`)이고 아무것도 바꾸지 않습니다.
- 계정은 만든 뒤 바뀌지 않습니다.

#### 요청

```json
{
  "externalAccountId": "user-1001"
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `externalAccountId` | `string` | Required | DAW-CORE가 이 계정을 가리키는 값(예: CORE의 고객 번호), 1~128자(code point). 앞뒤 공백(U+00A0·U+3000 같은 유니코드 공백 포함), 제어 문자(NUL·탭·줄바꿈 등 C0·DEL·C1 — 어느 자리든), 짝 없는 surrogate는 400입니다. 폭 없는 글자(U+200B·U+FEFF 등)는 바꾸지 않고 그대로 받습니다. 고객·은행 계정을 통틀어 값 하나에 계정 하나 — 같은 값이면 같은 계정이고, 은행 계정이 쓰는 값이면 409입니다. 개인정보(이름·전화번호 등)는 넣지 않습니다. — 형식: 길이 1~128 |

#### 응답

201 새로 만들었다.

200 기존 계정.

예시 — 201 새로 만들었다

```json
{
  "data": {
    "accountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
    "externalAccountId": "user-1001"
  },
  "meta": {
    "requestId": "req-20260930-0001"
  }
}
```

예시 — 200 기존 계정

```json
{
  "data": {
    "accountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
    "externalAccountId": "user-1001"
  },
  "meta": {
    "requestId": "req-20260930-0009"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | BCM 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `externalAccountId` | `string` | 계정을 만들 때 보낸 `externalAccountId` |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | `externalAccountId` 길이·앞뒤 공백·제어 문자·짝 없는 surrogate, JSON 형식 |
| 409 | [`CONFLICT`](index.html#err-CONFLICT) | `reason = PURPOSE_MISMATCH` | 은행 계정이 이미 쓰는 `externalAccountId` |

예시 — 409 `CONFLICT` — 은행 계정이 이미 쓰는 `externalAccountId`

```json
{
  "error": {
    "code": "CONFLICT",
    "message": "an account with this externalAccountId has another purpose",
    "details": {
      "reason": "PURPOSE_MISMATCH"
    }
  },
  "meta": {
    "requestId": "req-20260930-0010"
  }
}
```

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 고객 계정 조회

`GET /accounts/{accountId}` — 고객 계정 조회

#### 설명

- 고객 계정 하나를 봅니다. 은행 계정은 운영 API(`GET /admin/accounts`)로 봅니다.

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |

#### 응답

200 계정.

```json
{
  "data": {
    "accountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
    "externalAccountId": "user-1001"
  },
  "meta": {
    "requestId": "req-20260930-0002"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | BCM 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `externalAccountId` | `string` | 계정을 만들 때 보낸 `externalAccountId` |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 고객 계정이 없음(형식이 틀린 id, 은행 계정의 id 포함) |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 발급 (동기, 멱등)

`POST /accounts/{accountId}/addresses` — 발급 (동기, 멱등)

고객 계정에 쓸 (네트워크, 자산)을 매핑하고 주소를 발급합니다. 매핑을 빼는 것도 여기입니다.

[흐름 보기](flows.html#flow-createAccount)

#### 설명

- 요청한 (네트워크, 자산)을 이 계정에 매핑하고 주소를 발급합니다. 조합은 자산 목록(`GET /assets`)에 있어야 합니다.
- 응답은 이 계정에 매핑된 조합 전부(이번에 요청한 것과 전에 요청한 것)이고, 조합마다 한 줄입니다. 순서는 주소 조회와 같습니다(`network`, `symbol` 오름차순).
- 같은 계정·네트워크의 여러 자산이 같은 주소일 수 있습니다. 조합을 더해도 이미 받은 주소는 바뀌지 않습니다.
- 발급은 동기입니다. 주소를 응답에 바로 싣고, 결과 이벤트는 없습니다.
- 조합을 더하려면 이 API를 새 조합으로 다시 부릅니다. 이미 매핑된 조합은 그대로입니다(조합 단위로 멱등). 요청 안에 같은 조합이 두 번 있으면 한 번으로 봅니다.
- 뺀 조합은 다시 더할 수 없습니다. 요청에 이 계정에서 뺀 조합(`POST /accounts/{accountId}/addresses/remove`로 뺀 것)이 하나라도 있으면 409 `CONFLICT`(`MAPPING_REMOVED`)이고 요청 전체를 바꾸지 않습니다. 이 계정에 처음 더하는 조합은 그대로 더합니다.
- 자산 목록에 새 조합이 열려도 계정에 저절로 매핑되지 않습니다. 쓰려면 이 API로 더합니다. 매핑을 빼는 것은 `POST /accounts/{accountId}/addresses/remove`입니다.
- 매핑하지 않은 조합으로 이 주소에 들어온 입금은 입금 이벤트가 없고, 뒤에 매핑을 더해도 저절로 입금으로 처리되지 않습니다.
- 자산 목록이 비어 있는 동안(배포 뒤 준비 전)에는 어떤 조합이든 400 `ASSET_NOT_SUPPORTED`입니다. `GET /assets`에 조합이 생긴 뒤 보냅니다.
- 자산 목록에서 빠진 조합은 응답에서도 빠집니다.
- 주소를 바꾸는 API는 없습니다.

#### 요청

```json
{
  "assets": [
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC"
    },
    {
      "network": "SOLANA_DEVNET",
      "symbol": "USDC"
    }
  ]
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `assets` | `array<object>` | Required | 조합 목록(1개 이상, 같은 조합이 두 번 있으면 한 번으로 봄) — 형식: 개수 ≥ 1 |
| `assets[].network` | `string` | Required | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `assets[].symbol` | `string` | Required | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |

매핑할 (네트워크, 자산) 목록입니다. 본문은 필수입니다.

#### 응답

200 이 계정에 매핑된 조합마다 한 줄의 주소.

예시 — 처음 발급 — 요청한 두 조합(Ethereum USDC·Solana USDC, 네트워크마다 다른 주소)

```json
{
  "data": {
    "accountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
    "items": [
      {
        "network": "ETHEREUM_SEPOLIA",
        "symbol": "USDC",
        "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
      },
      {
        "network": "SOLANA_DEVNET",
        "symbol": "USDC",
        "address": "AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe"
      }
    ]
  },
  "meta": {
    "requestId": "req-20260930-0003"
  }
}
```

예시 — 조합 더하기 — Base USDC·Base KRWK를 요청, 전에 매핑한 두 조합과 함께 같은 주소(Base는 Ethereum과 같은 주소)

```json
{
  "data": {
    "accountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
    "items": [
      {
        "network": "BASE_SEPOLIA",
        "symbol": "KRWK",
        "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
      },
      {
        "network": "BASE_SEPOLIA",
        "symbol": "USDC",
        "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
      },
      {
        "network": "ETHEREUM_SEPOLIA",
        "symbol": "USDC",
        "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
      },
      {
        "network": "SOLANA_DEVNET",
        "symbol": "USDC",
        "address": "AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe"
      }
    ]
  },
  "meta": {
    "requestId": "req-20260930-0004"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `items` | `array<object>` | 조합마다 한 줄의 주소(순서는 그 API 설명) |
| `items[].network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `items[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `items[].address` | `string` | 주소 |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문이 없음·빈 객체·`assets`가 없거나 빈 배열·칸 형식이 틀림 — 계정 확인보다 먼저, 아무것도 바꾸지 않습니다. 본문과 `Content-Type`이 둘 다 없으면 공통 규칙대로 415 |
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 경로의 고객 계정이 없음(형식이 틀린 id, 은행 계정의 id 포함) |
| 400 | [`ASSET_NOT_SUPPORTED`](index.html#err-ASSET_NOT_SUPPORTED) | `[{index}]` | 요청한 조합 가운데 자산 목록(`GET /assets`)에 없는 것이 있음 — `details`에 목록에 없는 조합의 `assets` 번째(0부터) 전부(같은 조합이 여러 번이면 그 번째 모두), 아무것도 바꾸지 않습니다 |
| 409 | [`CONFLICT`](index.html#err-CONFLICT) | `reason = MAPPING_REMOVED` | 요청한 조합 가운데 이 계정에서 뺀 것이 있음 — `details.indexes`에 그 조합의 `assets` 번째(0부터) 전부(같은 조합이 여러 번이면 그 번째 모두), 아무것도 바꾸지 않습니다. 자산 목록 확인(`ASSET_NOT_SUPPORTED`) 다음에 봅니다 |
| 503 | [`ADDRESS_STOCK_UNAVAILABLE`](index.html#err-ADDRESS_STOCK_UNAVAILABLE) | `null` | 주소가 아직 준비되지 않음 — 아무것도 바꾸지 않습니다. `Retry-After`(초) 뒤 같은 요청을 다시 보냅니다 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 매핑 빼기 (동기, 멱등)

`POST /accounts/{accountId}/addresses/remove` — 매핑 빼기 (동기, 멱등)

주소 발급 설명은 [발급 (동기, 멱등)](index.html#op-issueAddresses) 머리에 있습니다.

#### 설명

- 이 계정에 매핑한 (네트워크, 자산)을 뺍니다. 주소는 그대로이고, 매핑만 뺍니다.
- 응답은 이 계정에 남은 매핑 전부이고, 조합마다 한 줄입니다. 순서는 주소 조회와 같습니다(`network`, `symbol` 오름차순).
- 매핑이 없는 조합(처음부터 없거나 이미 뺀 것)은 그대로 둡니다(조합 단위로 멱등). 매핑한 적 없는 조합은 빼기 요청에 있어도 뺀 조합이 되지 않습니다(뒤에 발급으로 더할 수 있음). 자산 목록에 없는 조합도 받습니다. 자산 목록에서 빠진 조합은 응답에서도 빠집니다(발급과 같음).
- 잔고가 남아 있어도 뺍니다(잔고는 BCM이 막지 않습니다). 이 계정은 뺀 조합으로는 내부 이동의 출발 계정도 받는 계정도 될 수 없습니다.
- 이미 접수한 송금은 매핑을 빼도 끝까지 진행됩니다. 빼기 전에 BCM이 받은 입금도 끝까지 진행되고, 그 이벤트는 빼기 응답 뒤에 올 수 있습니다.
- 뺀 조합의 잔고는 이 계정에서 내부 이동으로 옮길 수 없습니다. 옮길 잔고는 빼기 전에 옮깁니다. 빼기 전에 받아 빼기 뒤에 확정된 입금의 잔고도 이 계정에서 내부 이동으로 옮길 수 없습니다.
- 뺀 뒤 그 조합으로 이 주소에 들어온 입금은 입금 이벤트가 없습니다.
- 뺀 조합은 이 계정에 다시 더할 수 없습니다(되돌릴 수 없음) — 발급(`POST /accounts/{accountId}/addresses`)에 그 조합이 있으면 409 `CONFLICT`(`MAPPING_REMOVED`)입니다.
- 동기이고, 결과 이벤트는 없습니다.

#### 요청

```json
{
  "assets": [
    {
      "network": "BASE_SEPOLIA",
      "symbol": "KRWK"
    },
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "KRWK"
    }
  ]
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `assets` | `array<object>` | Required | 조합 목록(1개 이상, 같은 조합이 두 번 있으면 한 번으로 봄) — 형식: 개수 ≥ 1 |
| `assets[].network` | `string` | Required | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `assets[].symbol` | `string` | Required | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |

뺄 (네트워크, 자산) 목록입니다. 본문은 필수이고 발급과 같은 꼴입니다.

#### 응답

200 이 계정에 남은 매핑마다 한 줄의 주소.

```json
{
  "data": {
    "accountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
    "items": [
      {
        "network": "BASE_SEPOLIA",
        "symbol": "USDC",
        "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
      },
      {
        "network": "ETHEREUM_SEPOLIA",
        "symbol": "USDC",
        "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
      },
      {
        "network": "SOLANA_DEVNET",
        "symbol": "USDC",
        "address": "AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261208-0101"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `items` | `array<object>` | 조합마다 한 줄의 주소(순서는 그 API 설명) |
| `items[].network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `items[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `items[].address` | `string` | 주소 |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문이 없음·빈 객체·`assets`가 없거나 빈 배열·칸 형식이 틀림 — 계정 확인보다 먼저, 아무것도 바꾸지 않습니다. 본문과 `Content-Type`이 둘 다 없으면 공통 규칙대로 415 |
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 경로의 고객 계정이 없음(형식이 틀린 id, 은행 계정의 id 포함) |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 주소 조회

`GET /accounts/{accountId}/addresses?network=&symbol=&limit=&cursor=&order=` — 주소 목록

[흐름 보기](flows.html#flow-createAccount)

#### 설명

- 이 계정에 매핑된 조합만 나옵니다(발급으로 더하고 매핑 빼기로 뺀 결과). 첫 발급 전에는 빈 목록입니다.
- 자산 목록에 새 조합이 열려도 매핑하기 전에는 나오지 않습니다. 자산 목록에서 빠진 조합은 응답에서도 빠집니다.

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `network` | `string` | Optional | 이 네트워크의 주소만 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `symbol` | `string` | Optional | 이 자산 기호의 주소만 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `limit` | `integer` | Optional | 한 페이지 개수 — 1~500, 기본 200. 범위 밖이면 400(`field = limit`) — 형식: 범위 1~500 |
| `cursor` | `string` | Optional | 앞 응답의 `nextCursor` 그대로 — 깨진 커서는 400(`field = cursor`) |
| `order` | `string(enum)` | Optional | 정렬 방향 — `asc`(기본)·`desc`. 정렬 키는 목록마다 정해져 있고 방향만 고릅니다. 커서는 방향에 묶입니다(다른 방향의 커서는 400) — 형식: 값 `asc`, `desc` |

정렬: `network`, `symbol` 순. 커서는 이 페이지 마지막 항목의 (`network`, `symbol`) 다음부터 줍니다.

#### 응답

200 주소 목록.

예시 — 마지막 페이지(limit=2 — 앞 페이지의 커서로 이어 받음, 매핑된 네 조합 가운데 뒤 둘)

```json
{
  "data": [
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC",
      "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
    },
    {
      "network": "SOLANA_DEVNET",
      "symbol": "USDC",
      "address": "AyYJ5HWS49ThwSXetCvqm4o6zGG2b8exhhYNi93BFzUe"
    }
  ],
  "pagination": {
    "nextCursor": null,
    "hasMore": false
  },
  "meta": {
    "requestId": "req-20260930-0006"
  }
}
```

예시 — 다음 페이지가 있는 첫 페이지(limit=2 — 매핑된 네 조합 가운데 앞 둘)

```json
{
  "data": [
    {
      "network": "BASE_SEPOLIA",
      "symbol": "KRWK",
      "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
    },
    {
      "network": "BASE_SEPOLIA",
      "symbol": "USDC",
      "address": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c"
    }
  ],
  "pagination": {
    "nextCursor": "MQphZGRyZXNzZXN8Q1VTVE9NRVJ8YWNjXzAxazcxdDJ5c2VmaDZzbjJzejVyZWdyanR0fHx8YXNjCkJBU0VfU0VQT0xJQQpVU0RD",
    "hasMore": true
  },
  "meta": {
    "requestId": "req-20260930-0005"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `address` | `string` | 주소(네트워크 형식의 정규형 — EVM은 소문자, Solana는 base58 그대로) |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 쿼리 형식(`network`·`symbol`·`limit`·`order`·`cursor`) — 계정 확인보다 먼저 |
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 고객 계정이 없음(형식이 틀린 id, 은행 계정의 id 포함) |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 자산

`GET /assets` — 주소 발급·송금에 쓸 수 있는 자산

주소 발급·송금에 쓰는 고객 대상 자산입니다.

[흐름 보기](flows.html#flow-createAccount)

#### 설명

- 이 배포에서 쓸 수 있는 (네트워크, 자산) 목록입니다. 고객 대상 자산만 있고, 네트워크의 가스 자산(EVM은 ETH, Solana는 SOL)은 없습니다.
- 계정에 매핑할 수 있는 조합입니다. 어느 계정에 쓸지는 주소 발급(고객·은행)으로 계정마다 정합니다 — 목록에 있다고 계정에 저절로 열리지 않습니다.
- 송금 요청의 `network`·`symbol`과 주소 발급 요청의 조합은 이 목록에 있어야 합니다.
- 페이지 없이 한 번에 모두 줍니다.

#### 요청

요청 칸 없음

#### 응답

200 자산 목록.

```json
{
  "data": [
    {
      "network": "BASE_SEPOLIA",
      "symbol": "KRWK",
      "decimals": 18,
      "contract": "0x94107877d2553f519c553ae04fe85b040bdc7869"
    },
    {
      "network": "BASE_SEPOLIA",
      "symbol": "USDC",
      "decimals": 6,
      "contract": "0x036cbd53842c5426634e7929541ec2318f3dcf7e"
    },
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "KRWK",
      "decimals": 18,
      "contract": "0xc71f90e479c10ff9c3c1aff8538d3159d02303ec"
    },
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC",
      "decimals": 6,
      "contract": "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238"
    },
    {
      "network": "SOLANA_DEVNET",
      "symbol": "USDC",
      "decimals": 6,
      "contract": "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
    }
  ],
  "meta": {
    "requestId": "req-20260930-0007"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `decimals` | `integer` | 소수 자릿수. 송금 요청 금액의 소수 자릿수는 이 값까지입니다. — 형식: 범위 ≥ 0 |
| `contract` | `string` | 토큰 주소 — EVM은 토큰 컨트랙트 주소, Solana는 mint 주소 |

#### 오류

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

## 송금

### 출금

`POST /transactions/withdrawals` — 고객 출금 요청 (멱등)

고객 출금입니다.

[흐름 보기](flows.html#flow-createWithdrawal)

#### 설명

- BCM 밖의 주소로 보냅니다.
- 보내는 주소는 BCM이 정합니다. 송금 조회의 `legs[].from`에서 볼 수 있습니다.
- 진행 상황은 이벤트(`WITHDRAWAL`)와 송금 조회로 확인합니다.

#### 요청

```json
{
  "externalTxId": "wd-20261026-0001",
  "network": "ETHEREUM_SEPOLIA",
  "symbol": "USDC",
  "amount": "1.5",
  "to": {
    "type": "ADDRESS",
    "address": "0x8ba1f109551bd432803012645ac136ddd64dba72"
  },
  "tid": "tid-20261026-0001"
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `externalTxId` | `string` | Required | 멱등 키입니다. 출금과 내부 이동이 함께 씁니다. • 쓸 수 있는 글자: 영문, 숫자, `-` `_` `.` `:` • 길이: 1~128자 • `.` 또는 `..` 하나로만 된 키는 안 됩니다. — 형식: 패턴 `^[A-Za-z0-9_.:-]{1,128}$` · 제외 `.`, `..` |
| `network` | `string` | Required | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `symbol` | `string` | Required | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `amount` | `string(decimal)` | Required | 실제 값의 소수 문자열입니다. 예: USDC 1.5 → `"1.5"` • 숫자와 소수점 하나만 씁니다. ◦ 안 되는 것: JSON 숫자, 앞뒤 공백, 부호, 지수(`1e6`), 쉼표, 밑줄, `.5`, `5.`, `01.5` • 0보다 커야 합니다. • 소수 끝의 0은 허용합니다(`"1.50"` = `"1.5"`). • 정수부와 소수부는 각각 18자리 이하입니다. 소수 끝의 0도 자릿수에 셉니다. • 소수 자릿수는 자산 자릿수(`GET /assets`의 `decimals`)까지입니다. 소수 끝의 0을 뗀 뒤에도 더 길면 400 `AMOUNT_PRECISION_EXCEEDED`입니다. 반올림하지 않고 접수하지 않습니다. `details`에 자릿수를 담습니다. • 조회와 이벤트의 금액은 끝자리 0을 뗀 모양으로 나옵니다(`"1.50"` 요청 → `"1.5"`). 금액은 값으로 비교하세요. • 내부 이동 요청도 같은 규칙입니다. — 형식: 패턴 `^(0\|[1-9][0-9]{0,17})(\.[0-9]{1,18})?$` |
| `to` | `object` | Required | 받는 주소. 그 네트워크에서 BCM이 관리하는 주소로는 보낼 수 없습니다(400). — 스키마 설명: 받는 곳 하나 — 주소만 |
| `to.type` | `string(enum)` | Required | `ADDRESS`만(`ACCOUNT`·`WHITELISTED`는 400) — 형식: 값 `ADDRESS` |
| `to.address` | `string` | Required | 받는 주소(그 네트워크 형식) — 어떤 주소를 받는지는 경로마다 다르다(경로 설명) |
| `tid` | `string` | Required | CORE의 거래 id입니다. 실패한 출금을 다시 요청할 때도 같은 값을 싣습니다. 이때 `externalTxId`는 새로 만들어 보냅니다. 모든 이벤트에 그대로 실립니다. 멱등 키가 아닙니다. ASCII 공백(스페이스·탭·줄바꿈 등)과 U+0000 없는 1~64자. — 형식: 금지 패턴 `[ \t\n\x0B\f\r\x00]` · 길이 1~64 |

**같은 `externalTxId`로 다시 보내면**

요청 형식이 맞으면 키를 보고 셋 중 하나로 답합니다.

| 경우 | 응답 |
|---|---|
| 키가 처음 | 202, 새로 접수 |
| 키가 이미 있고 내용이 같음 | 202, 처음 받은 `bcTxId` 그대로 |
| 키가 이미 있고 내용이 다름(내부 이동에 쓴 키 포함) | 409 `IDEMPOTENCY_KEY_REUSED` |

- 새 키는 처음 요청처럼 검사합니다(틀리면 400 등, 오류 표 참고).
- 같은 내용: 네트워크, 자산, 받는 주소(정규형으로 비교 — EVM은 소문자로 바꿔 비교, Solana는 받은 그대로 비교·대소문자를 가림), 금액(값으로 비교), `tid`가 같은 것입니다.
- 송금 비상 정지 중: 키가 처음이면 503 `TRANSFERS_HALTED`입니다. 키가 이미 있으면 위 표대로 202·409입니다.

#### 응답

202 접수했습니다. 송금 조회는 `externalTxId`로, 이벤트는 `bcTxId`로 추적합니다. 보내는 지갑의 잔고가 모자라면 채워질 때까지 `REQUESTED`로 머뭅니다. 보낸 뒤 잔고 부족으로 실패하면 `FAILED`(`INSUFFICIENT_FUNDS`)로 끝납니다.

```json
{
  "data": {
    "bcTxId": "trf_01m5vsvwjaf5zsrd55dkf9pjyt"
  },
  "meta": {
    "requestId": "req-20261026-0001"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `bcTxId` | `string` | BCM 송금 id(`trf_…`) — 같은 `externalTxId`의 재요청도 같은 값 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문 형식, 모르는 칸(보내는 주소 `from`도 받지 않음), 키·금액·주소 형식, `to.type`, 금액 범위 |
| 400 | [`AMOUNT_PRECISION_EXCEEDED`](index.html#err-AMOUNT_PRECISION_EXCEEDED) | `{field, decimals}` | 금액의 소수가 자산 자릿수보다 김(소수 끝의 0을 뗀 뒤) |
| 400 | [`ASSET_NOT_SUPPORTED`](index.html#err-ASSET_NOT_SUPPORTED) | `null` | `GET /assets`에 없는 네트워크·자산 조합(지원하지 않는 네트워크, 고객 대상이 아닌 자산 포함) |
| 400 | [`SOURCE_NOT_ALLOWED`](index.html#err-SOURCE_NOT_ALLOWED) | `reason = SOURCE_NOT_FOUND` | 그 (네트워크, 자산)으로 출금할 지갑이 아직 준비되지 않음(그 조합이 매핑된 출금용 계정이 없음 포함 — 은행 계정 주소 발급 `POST /admin/accounts/{accountId}/addresses`로 매핑) |
| 400 | [`DESTINATION_NOT_ALLOWED`](index.html#err-DESTINATION_NOT_ALLOWED) | `reason = INTERNAL_DESTINATION` | 받는 주소가 그 네트워크에서 BCM이 관리하는 주소 |
| 400 | [`UNSUPPORTED_OPERATION`](index.html#err-UNSUPPORTED_OPERATION) | `null` | 네트워크·자산은 지원하지만 그 출금은 지원하지 않음 |
| 409 | [`IDEMPOTENCY_KEY_REUSED`](index.html#err-IDEMPOTENCY_KEY_REUSED) | `{bcTxId}` — 그 키로 이미 있는 출금이나 송금 | 같은 `externalTxId`에 다른 내용(다른 송금 요청에 쓴 키 포함) |
| 503 | [`TRANSFERS_HALTED`](index.html#err-TRANSFERS_HALTED) | `null` | 송금 비상 정지 중의 새 요청 — 접수하지 않습니다. 정지가 풀린 뒤 같은 키로 다시 보냅니다. |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 내부 이동

`POST /transactions/internal-transfers` — 내부 이동 요청 (묶음, 멱등)

BCM 계정 사이의 이동입니다. 한 보내는 계정에서 이동(`legs`)마다 정한 받는 계정으로 옮깁니다.

[흐름 보기](flows.html#flow-createInternalTransfers)

#### 설명

- BCM의 계정 사이에서 옮깁니다.
- 요청 하나가 송금 하나(체인 거래 하나)입니다. 이동들은 `legs`에 담습니다.
- 지금은 이동 하나만 받습니다. 이동이 둘 이상이면 400 `UNSUPPORTED_OPERATION`입니다. 이동마다 요청을 나누고 같은 `tid`를 싣습니다.
- 접수는 한 덩어리입니다. 전부 받거나 전부 거절합니다.
- 접수 뒤에는 모든 이동이 함께 끝납니다. 실패하면 모두 실패합니다.
- 응답을 받지 못했거나 503이면 같은 `externalTxId`로 같은 요청을 다시 보냅니다. 송금이 실패로 끝난 뒤 다시 하려면 새 `externalTxId`로 요청 전체를 보냅니다.

#### 요청

예시 — 네팅 뒤 정산 — 옴니버스 → 운영 자금, 자산 둘을 한 요청(한 거래)으로

```json
{
  "externalTxId": "itx-20261026-0001",
  "tid": "tid-20261026-0002",
  "network": "ETHEREUM_SEPOLIA",
  "legs": [
    {
      "from": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "to": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "symbol": "USDC",
      "amount": "1.5"
    },
    {
      "from": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "to": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "symbol": "KRWK",
      "amount": "2.0"
    }
  ]
}
```

예시 — 같은 정산의 다른 네트워크 — 운영 자금 → 옴니버스, 이동 하나, 요청을 나누고 같은 tid

```json
{
  "externalTxId": "itx-20261026-0003",
  "tid": "tid-20261026-0002",
  "network": "BASE_SEPOLIA",
  "legs": [
    {
      "from": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "to": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "symbol": "USDC",
      "amount": "20"
    }
  ]
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `externalTxId` | `string` | Required | 요청의 멱등 키입니다. 출금과 내부 이동이 함께 씁니다. 형식은 출금 요청과 같습니다. — 형식: 패턴 `^[A-Za-z0-9_.:-]{1,128}$` · 제외 `.`, `..` |
| `tid` | `string` | Required | CORE의 거래 id입니다. • 형식은 출금 요청과 같습니다. • 같은 정산을 네트워크·보내는 계정으로 나눈 요청과, 송금이 실패로 끝나 다시 요청할 때도 같은 값을 싣습니다. 이때 `externalTxId`는 새로 만들어 보냅니다. • 그 송금의 모든 이벤트에 실립니다. • 멱등 키가 아닙니다. — 형식: 금지 패턴 `[ \t\n\x0B\f\r\x00]` · 길이 1~64 |
| `network` | `string` | Required | 네트워크 — 모든 이동이 같다 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `legs` | `array<object>` | Required | 이동 목록입니다. • 1~10개입니다. 모두 한 거래로 함께 끝납니다. • 지금은 모든 이동의 `from`이 같아야 합니다(다르면 400 `VALIDATION_FAILED`). • 같은 `to`·`symbol`의 이동이 둘이면 400 `VALIDATION_FAILED`입니다. — 형식: 개수 1~10 |
| `legs[].from` | `string` | Required | 보내는 계정 id입니다. • 비었거나 UTF-16 36단위를 넘으면 400 `VALIDATION_FAILED`입니다. • 그 밖에 형식이 틀린 id는 없는 계정으로 거절합니다. — 형식: 길이 ≥ 1 |
| `legs[].to` | `string` | Required | 받는 계정 id — `from`과 같은 규칙 — 형식: 길이 ≥ 1 |
| `legs[].symbol` | `string` | Required | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `legs[].amount` | `string(decimal)` | Required | 실제 값의 양수 소수 문자열 — 출금 요청과 같은 규칙 — 형식: 패턴 `^(0\|[1-9][0-9]{0,17})(\.[0-9]{1,18})?$` |

- 한 요청은 같은 네트워크의 이동(`legs`) 1~10개입니다.
  - 지금은 모든 이동의 보내는 계정(`legs[].from`)이 같아야 합니다. 다르면 400 `VALIDATION_FAILED`입니다.
  - 같은 받는 계정·같은 자산(`to`·`symbol`)의 이동이 둘이면 400 `VALIDATION_FAILED`입니다.
  - 네트워크나 보내는 계정이 다르면 요청을 나누고 같은 `tid`를 싣습니다.

**같은 `externalTxId`로 다시 보내면**

요청 형식이 맞으면 키를 보고 셋 중 하나로 답합니다.

| 경우 | 응답 |
|---|---|
| 키가 처음 | 202, 새로 접수 |
| 키가 이미 있고 내용이 같음 | 202, 처음 받은 `bcTxId` 그대로 |
| 키가 이미 있고 내용이 다름(출금에 쓴 키 포함) | 409 `IDEMPOTENCY_KEY_REUSED` |

- 새 키는 처음 요청처럼 검사합니다(틀리면 400 등, 오류 표 참고).
- 같은 내용: 네트워크, `tid`, `legs`(차례·이동마다 보내는·받는 계정 id, 자산, 금액)가 같은 것입니다. 금액은 값으로 비교하고(`"1.50"` = `"1.5"`), 계정 id는 글자 그대로 비교합니다.
- 송금 비상 정지 중: 키가 처음이면 503 `TRANSFERS_HALTED`입니다. 키가 이미 있으면 위 표대로 202·409입니다.

#### 응답

202 접수했습니다(또는 이미 있는 같은 내용). 송금 조회는 `externalTxId`로, 이벤트(`INTERNAL_TRANSFER`)는 `bcTxId`로 추적합니다. 이동들은 그 송금의 `legs`입니다.

```json
{
  "data": {
    "externalTxId": "itx-20261026-0001",
    "bcTxId": "trf_01k7c3m9x2a4b6c8d0e2f4g6h8"
  },
  "meta": {
    "requestId": "req-20261026-0001"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `externalTxId` | `string` | 요청의 멱등 키 |
| `bcTxId` | `string` | BCM 송금 id(`trf_…`) — 같은 `externalTxId`의 재요청도 같은 값 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |

#### 오류

**오류의 이동 위치**

- 형식 오류(400 `VALIDATION_FAILED`)의 `field`는 틀린 칸입니다. 요청 칸이면 그 이름(`externalTxId`·`tid`·`legs`), 이동 칸이면 이동 위치까지(`legs[2].amount`)입니다.
- 이동 단위 오류(금액 자릿수·자산·받는 계정)는 `details`의 `index`(`legs`의 0부터)에 이동 위치를 싣습니다.
- 출발 계정 오류(`SOURCE_NOT_ALLOWED`)는 출발 계정에 그 이동의 (네트워크, 자산)이 매핑돼 있지 않을 때 `details.index`에 이동 위치를 싣습니다(여러 이동이면 앞 이동). 출발 계정이 없거나 주소·지갑이 없어 모든 이동이 걸리면 `index`는 null입니다.
- 송금 미지원 오류(`UNSUPPORTED_OPERATION`)는 요청에 하나라 위치가 없습니다.
- 지원하지 않는 네트워크면 `ASSET_NOT_SUPPORTED`의 `details`에 모든 이동의 `index`를 싣습니다.

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문 형식(모르는 칸 포함), 이동 수(1~10), 키·금액 형식, 계정 id 길이, `tid`, 이동마다 보내는 계정이 다름, 같은 받는 계정·자산의 이동이 둘 — `field`에 틀린 칸(이동 칸은 `legs[n].x`) |
| 400 | [`AMOUNT_PRECISION_EXCEEDED`](index.html#err-AMOUNT_PRECISION_EXCEEDED) | `[{index, field, decimals}]` | 금액의 소수가 자산 자릿수보다 김(소수 끝의 0을 뗀 뒤) |
| 400 | [`ASSET_NOT_SUPPORTED`](index.html#err-ASSET_NOT_SUPPORTED) | `[{index}]` — 네트워크가 없으면 모든 이동 | `GET /assets`에 없는 네트워크·자산 조합(지원하지 않는 네트워크, 고객 대상이 아닌 자산 포함) |
| 400 | [`SOURCE_NOT_ALLOWED`](index.html#err-SOURCE_NOT_ALLOWED) | `reason = SOURCE_NOT_FOUND` | 출발 계정이 없음(형식이 틀린 id 포함), 그 네트워크에 출발 계정의 주소나 지갑이 아직 준비되지 않음(`details.index` null), 또는 출발 계정에 이동의 (네트워크, 자산)이 매핑돼 있지 않음(주소 발급으로 매핑 — `details.index`에 이동 위치) |
| 400 | [`DESTINATION_NOT_ALLOWED`](index.html#err-DESTINATION_NOT_ALLOWED) | `reason = DESTINATION_NOT_FOUND` | 받는 계정이 없음(형식이 틀린 id 포함)·그 네트워크에 주소가 없음·받는 계정에 이동의 (네트워크, 자산)이 매핑돼 있지 않음 — `details.index`에 이동 위치 |
| 400 | [`DESTINATION_NOT_ALLOWED`](index.html#err-DESTINATION_NOT_ALLOWED) | `reason = SAME_ACCOUNT` | 이동의 보내는 계정과 받는 계정이 같음 — `details.index`에 이동 위치 |
| 400 | [`UNSUPPORTED_OPERATION`](index.html#err-UNSUPPORTED_OPERATION) | `null` | 이동이 둘 이상(지금은 하나만 받습니다), 또는 네트워크·자산은 지원하지만 그 내부 이동은 지원하지 않음 |
| 409 | [`IDEMPOTENCY_KEY_REUSED`](index.html#err-IDEMPOTENCY_KEY_REUSED) | `{bcTxId}` — 그 키로 이미 있는 송금 | 같은 `externalTxId`에 다른 내용(출금에 쓴 키 포함) |
| 503 | [`TRANSFERS_HALTED`](index.html#err-TRANSFERS_HALTED) | `null` | 송금 비상 정지 중의 새 요청 — 접수하지 않습니다. 정지가 풀린 뒤 같은 키로 다시 보냅니다. |

예시 — 400 · 이동 단위 오류 — 금액 자릿수

```json
{
  "error": {
    "code": "AMOUNT_PRECISION_EXCEEDED",
    "message": "amount has more decimals than the asset allows",
    "details": [
      {
        "index": 0,
        "field": "legs[0].amount",
        "decimals": 6
      },
      {
        "index": 1,
        "field": "legs[1].amount",
        "decimals": 6
      }
    ]
  },
  "meta": {
    "requestId": "req-20261026-0002"
  }
}
```

예시 — 400 · 이동 단위 오류 — 같은 계정(두 번째 이동)

```json
{
  "error": {
    "code": "DESTINATION_NOT_ALLOWED",
    "message": "source and destination accounts are the same",
    "details": {
      "reason": "SAME_ACCOUNT",
      "index": 1
    }
  },
  "meta": {
    "requestId": "req-20261026-0003"
  }
}
```

예시 — 400 · 출발 계정에 그 조합의 매핑 없음(두 번째 이동의 KRWK)

```json
{
  "error": {
    "code": "SOURCE_NOT_ALLOWED",
    "message": "the source account cannot send this asset",
    "details": {
      "reason": "SOURCE_NOT_FOUND",
      "index": 1
    }
  },
  "meta": {
    "requestId": "req-20261208-0004"
  }
}
```

예시 — 400 · 출발 계정 없음 — 모든 이동이 걸려 위치 없음

```json
{
  "error": {
    "code": "SOURCE_NOT_ALLOWED",
    "message": "the source account was not found",
    "details": {
      "reason": "SOURCE_NOT_FOUND",
      "index": null
    }
  },
  "meta": {
    "requestId": "req-20261208-0005"
  }
}
```

예시 — 409 `IDEMPOTENCY_KEY_REUSED`

```json
{
  "error": {
    "code": "IDEMPOTENCY_KEY_REUSED",
    "message": "the idempotency key was used for another transfer",
    "details": {
      "bcTxId": "trf_01k7c3m9x2a4b6c8d0e2f4g6h8"
    }
  },
  "meta": {
    "requestId": "req-20261026-0004"
  }
}
```

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 송금 조회(externalTxId)

`GET /transactions/external/{externalTxId}` — 송금 조회(externalTxId)

출금과 내부 이동을 함께 조회합니다.

#### 설명

- 송금 하나를 조회합니다(상태 확인·요청의 응답을 받지 못했을 때).

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `externalTxId` | `string` | Required | 송금 요청 본문의 `externalTxId` — 형식: 패턴 `^[A-Za-z0-9_.:-]{1,128}$` · 제외 `.`, `..` |

#### 응답

200 그 송금입니다.

- 진행·결과는 `status`로 봅니다. `failureReason`은 표시용입니다.

예시 — 접수됨 — 아직 체인에 나가기 전

```json
{
  "data": {
    "bcTxId": "trf_01k7c2a3b4c5d6e7f8g9h0j1k2",
    "type": "WITHDRAWAL",
    "status": "REQUESTED",
    "failureReason": null,
    "createdAt": "2026-10-12T05:20:11.482Z",
    "statusChangedAt": "2026-10-12T05:20:11.482Z",
    "externalTxId": "wd-20261012-0001",
    "tid": "tid-20261012-0001",
    "network": "ETHEREUM_SEPOLIA",
    "legs": [
      {
        "symbol": "USDC",
        "amount": "1.5",
        "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
        "to": "0x8ba1f109551bd432803012645ac136ddd64dba72",
        "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
        "fromPool": "BANK",
        "toAccountId": null,
        "toPool": null
      }
    ],
    "txHash": null,
    "replacedTxHashes": []
  },
  "meta": {
    "requestId": "req-20261012-0001"
  }
}
```

예시 — 가속한 송금 — 가속 거래의 새 hash를 봄(`REPLACED`), 대체된 hash 하나와 시도 둘(원 제출·가속)

```json
{
  "data": {
    "bcTxId": "trf_01k7f2c4e6g8j0k2m4n6q8s0t2",
    "type": "WITHDRAWAL",
    "status": "REPLACED",
    "failureReason": null,
    "createdAt": "2026-10-16T16:20:03.418Z",
    "statusChangedAt": "2026-10-16T16:37:38.302Z",
    "externalTxId": "wd-20261016-0031",
    "tid": "tid-20261016-0031",
    "network": "ETHEREUM_SEPOLIA",
    "legs": [
      {
        "symbol": "USDC",
        "amount": "0.01",
        "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
        "to": "0x8ba1f109551bd432803012645ac136ddd64dba72",
        "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
        "fromPool": "BANK",
        "toAccountId": null,
        "toPool": null
      }
    ],
    "txHash": "0x3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f",
    "replacedTxHashes": [
      "0x1b3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d"
    ]
  },
  "meta": {
    "requestId": "req-20261016-0212"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `bcTxId` | `string` | BCM 송금 id(`trf_…`). 이벤트에도 같은 이름으로 실립니다 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `type` | `string(enum)` | 송금 종류 — 형식: 값 `WITHDRAWAL`, `INTERNAL_TRANSFER` |
| `status` | `string(enum)` | 송금 단계. — 형식: 값 `REQUESTED`, `BROADCAST`, `REPLACED`, `CONFIRMED`, `FINALIZED`, `FAILED`, `DROPPED` |
| `failureReason` | `string(enum) \| null` | `status` `FAILED`·`DROPPED`의 사유 분류(같은 `status` 이벤트의 `failureReason`과 같은 값). `DROPPED`는 늘 `DROPPED_BY_CHAIN`, `FAILED`는 그 밖의 값 또는 null(정하지 못함), 다른 status는 null — 형식: 값 `POLICY_REJECTED`, `POLICY_BLOCKED`, `DROPPED_BY_CHAIN`, `VENDOR_FAILED`, `INSUFFICIENT_FUNDS`, `ONCHAIN_REVERTED`, `null` · 스키마 설명: 실패 사유 분류(BCM이 정하는 벤더 중립 값, 표시·운영용 — 원장 동작은 바꾸지 않는다). `DROPPED_BY_CHAIN`은 `DROPPED`에, 나머지는 `FAILED`에 붙는다. 목록은 늘 수 있다 — 모르는 값은 "사유 미분류 실패"로 다룬다. • `POLICY_REJECTED`: 승인 정책에서 거절됐다. • `POLICY_BLOCKED`: 정책으로 차단됐다. • `DROPPED_BY_CHAIN`: 체인에 기록 없이 빠졌다 — 수수료를 올린 같은 nonce 거래로 교체(가속), 대기열 제거(낮은 가스·혼잡·시간 초과), 블록 전 노드 거절, 블록에 들어갔다가 재편성으로 빠지고 다시 들어가지 못함. `ONCHAIN_REVERTED`(블록 안에서 실행 실패)와 다르다. • `VENDOR_FAILED`: 벤더가 브로드캐스트 전에 실패로 끝냈다(위 분류에 들지 않음). • `INSUFFICIENT_FUNDS`: 잔액(수수료 포함)이 모자라 실패했다. • `ONCHAIN_REVERTED`: 체인에서 실행됐다가 되돌려졌다(자금은 나가지 않음 — 보낸 지갑 이력으로 대조). |
| `createdAt` | `string(date-time)` | 요청을 받은 시각 — BCM 기록 시각 |
| `statusChangedAt` | `string(date-time)` | 조회 `status`가 지금 값이 된 시각 — BCM 기록 시각(벤더 시각이 아님). `REQUESTED`면 요청을 받은 시각입니다. |
| `externalTxId` | `string` | 송금 요청 본문의 `externalTxId`(멱등 키) 그대로 |
| `tid` | `string` | 송금 요청의 `tid`(CORE의 거래 id) 그대로 |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `legs` | `array<object>` | 이동 목록 — 출금은 하나(받는 쪽 계정 칸 null), 내부 이동은 요청의 `legs` 차례 그대로. 칸은 이벤트 레그와 같다 — 형식: 개수 ≥ 1 |
| `legs[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `legs[].amount` | `string(decimal)` | 실제 값의 소수 문자열(끝자리 0·지수 없음 — `"1.50"` 요청도 `"1.5"`). 값으로 비교한다 — 형식: 패턴 `^(0\|[1-9][0-9]*)(\.[0-9]*[1-9])?$` |
| `legs[].from` | `string` | 보내는 주소(보내는 계정의 그 네트워크 주소) |
| `legs[].to` | `string` | 받는 주소 |
| `legs[].fromAccountId` | `string` | 보내는 BCM 계정 — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].fromPool` | `string(enum)` | 보내는 계정의 풀. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `legs[].toAccountId` | `string \| null` | 받는 BCM 계정 — 출금은 null — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].toPool` | `string(enum) \| null` | 받는 계정의 풀 — 출금은 null — 형식: 값 `CUSTOMER`, `BANK`, `null` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `txHash` | `string \| null` | 지금의 거래 hash(아직 없으면 null) |
| `replacedTxHashes` | `array<string>` | 가속으로 대체된 해시. 많아야 하나이고, 없으면 빈 배열입니다. |

**값에 따른 조건**(스키마 allOf)

- `type` = `WITHDRAWAL`: `legs` 개수 ≤ 1; `legs[].toAccountId` null; `legs[].toPool` null
- `type` = `INTERNAL_TRANSFER`: `legs` 개수 ≤ 10; `legs[].toAccountId` 타입 string; `legs[].toPool` 타입 string

`status` 전체

송금은 출금과 내부 이동입니다.

| `status` | 뜻 | 오는 종류 | 다음에 올 수 있는 것 |
|---|---|---|---|
| `REQUESTED` | 접수함(BCM이 아직 체인에 나간 것을 확인하기 전 — 조회에만, 이벤트로는 오지 않음) | 송금(조회) | `BROADCAST`, `FAILED` |
| `BROADCAST` | 체인에 나갔고 거래 해시가 생김 | 송금 | `REPLACED`, `CONFIRMED`, `FAILED`, `DROPPED` |
| `REPLACED` | 가속으로 새 거래로 바뀜. `txHash`는 새 해시 | 송금 | `CONFIRMED`, `FAILED`, `DROPPED` |
| `CONFIRMED` | 블록에 들어감(아직 확정 전) | 송금 | `FINALIZED`, `FAILED`, `DROPPED` |
| `FINALIZED` | 확정. 돈이 옮겨짐 | 송금 | 끝 |
| `FAILED` | 실패. 돈은 나가지 않음. 사유는 `failureReason` | 송금 | 끝 |
| `DROPPED` | 체인에서 빠짐. 돈은 나가지 않음 | 송금 | 끝 |

- 송금: (조회는 `REQUESTED`부터) `BROADCAST` → (`REPLACED`) → `CONFIRMED` → `FINALIZED`. 어느 단계에서든 `FAILED`나 `DROPPED`로 끝날 수 있습니다(체인에 나가기 전 실패는 첫 이벤트가 `FAILED`).
- 조회는 지금 값이라 이벤트보다 먼저 바뀔 수 있고, 중간 단계를 건너뛸 수 있습니다.

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 경로의 `externalTxId` 형식(요청 본문 `externalTxId`와 같은 규칙) |
| 404 | [`NOT_FOUND`](index.html#err-NOT_FOUND) | `resource = TRANSFER` | 그 키의 송금이 없음 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### CORE 거래 id(tid)로 송금 조회

`GET /transactions?tid=` — CORE 거래 id(tid)로 송금 조회

송금 조회 설명은 [송금 조회(externalTxId)](index.html#op-findTransferByKey) 머리에 있습니다.

#### 설명

- 그 `tid`로 요청한 출금·내부 이동을 모두 봅니다.

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `tid` | `string` | Required | CORE의 거래 id(송금 요청의 `tid`, 필수) — 요청 본문 `tid`와 같은 형식 — 형식: 금지 패턴 `[ \t\n\x0B\f\r\x00]` · 길이 1~64 |

#### 응답

200 그 `tid`의 송금 목록.

- 한 줄은 송금 조회(`GET /transactions/external/{externalTxId}`)와 같은 칸입니다.
- 그 `tid`의 송금이 없으면 빈 목록(200)입니다.
- 송금 id(`bcTxId`) 오름차순입니다.

```json
{
  "data": [
    {
      "bcTxId": "trf_01k7c3m9x2a4b6c8d0e2f4g6h8",
      "type": "INTERNAL_TRANSFER",
      "status": "FINALIZED",
      "failureReason": null,
      "createdAt": "2026-10-26T01:10:04.215Z",
      "statusChangedAt": "2026-10-26T01:26:51.730Z",
      "externalTxId": "itx-20261026-0001",
      "tid": "tid-20261026-0002",
      "network": "ETHEREUM_SEPOLIA",
      "legs": [
        {
          "symbol": "USDC",
          "amount": "1.5",
          "from": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b",
          "to": "0x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d",
          "fromAccountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
          "fromPool": "CUSTOMER",
          "toAccountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
          "toPool": "BANK"
        },
        {
          "symbol": "KRWK",
          "amount": "2",
          "from": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b",
          "to": "0x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d",
          "fromAccountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
          "fromPool": "CUSTOMER",
          "toAccountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
          "toPool": "BANK"
        }
      ],
      "txHash": "0x9e2c4a6b8d0f1e3c5a7b9d1f3e5c7a9b1d3f5e7c9a1b3d5f7e9c1a3b5d7f9e1c",
      "replacedTxHashes": []
    },
    {
      "bcTxId": "trf_01k7c3p4r6t8v0x2z4b6d8f0h2",
      "type": "INTERNAL_TRANSFER",
      "status": "BROADCAST",
      "failureReason": null,
      "createdAt": "2026-10-26T01:10:05.032Z",
      "statusChangedAt": "2026-10-26T01:10:19.468Z",
      "externalTxId": "itx-20261026-0003",
      "tid": "tid-20261026-0002",
      "network": "BASE_SEPOLIA",
      "legs": [
        {
          "symbol": "USDC",
          "amount": "20",
          "from": "0x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d",
          "to": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b",
          "fromAccountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
          "fromPool": "BANK",
          "toAccountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
          "toPool": "CUSTOMER"
        }
      ],
      "txHash": "0x2f4a6c8e0b1d3f5a7c9e1b3d5f7a9c0e2b4d6f8a1c3e5b7d9f0a2c4e6b8d0f1a",
      "replacedTxHashes": []
    }
  ],
  "meta": {
    "requestId": "req-20261026-0031"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `bcTxId` | `string` | BCM 송금 id(`trf_…`). 이벤트에도 같은 이름으로 실립니다 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `type` | `string(enum)` | 송금 종류 — 형식: 값 `WITHDRAWAL`, `INTERNAL_TRANSFER` |
| `status` | `string(enum)` | 송금 단계. — 형식: 값 `REQUESTED`, `BROADCAST`, `REPLACED`, `CONFIRMED`, `FINALIZED`, `FAILED`, `DROPPED` |
| `failureReason` | `string(enum) \| null` | `status` `FAILED`·`DROPPED`의 사유 분류(같은 `status` 이벤트의 `failureReason`과 같은 값). `DROPPED`는 늘 `DROPPED_BY_CHAIN`, `FAILED`는 그 밖의 값 또는 null(정하지 못함), 다른 status는 null — 형식: 값 `POLICY_REJECTED`, `POLICY_BLOCKED`, `DROPPED_BY_CHAIN`, `VENDOR_FAILED`, `INSUFFICIENT_FUNDS`, `ONCHAIN_REVERTED`, `null` · 스키마 설명: 실패 사유 분류(BCM이 정하는 벤더 중립 값, 표시·운영용 — 원장 동작은 바꾸지 않는다). `DROPPED_BY_CHAIN`은 `DROPPED`에, 나머지는 `FAILED`에 붙는다. 목록은 늘 수 있다 — 모르는 값은 "사유 미분류 실패"로 다룬다. • `POLICY_REJECTED`: 승인 정책에서 거절됐다. • `POLICY_BLOCKED`: 정책으로 차단됐다. • `DROPPED_BY_CHAIN`: 체인에 기록 없이 빠졌다 — 수수료를 올린 같은 nonce 거래로 교체(가속), 대기열 제거(낮은 가스·혼잡·시간 초과), 블록 전 노드 거절, 블록에 들어갔다가 재편성으로 빠지고 다시 들어가지 못함. `ONCHAIN_REVERTED`(블록 안에서 실행 실패)와 다르다. • `VENDOR_FAILED`: 벤더가 브로드캐스트 전에 실패로 끝냈다(위 분류에 들지 않음). • `INSUFFICIENT_FUNDS`: 잔액(수수료 포함)이 모자라 실패했다. • `ONCHAIN_REVERTED`: 체인에서 실행됐다가 되돌려졌다(자금은 나가지 않음 — 보낸 지갑 이력으로 대조). |
| `createdAt` | `string(date-time)` | 요청을 받은 시각 — BCM 기록 시각 |
| `statusChangedAt` | `string(date-time)` | 조회 `status`가 지금 값이 된 시각 — BCM 기록 시각(벤더 시각이 아님). `REQUESTED`면 요청을 받은 시각입니다. |
| `externalTxId` | `string` | 송금 요청 본문의 `externalTxId`(멱등 키) 그대로 |
| `tid` | `string` | 송금 요청의 `tid`(CORE의 거래 id) 그대로 |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `legs` | `array<object>` | 이동 목록 — 출금은 하나(받는 쪽 계정 칸 null), 내부 이동은 요청의 `legs` 차례 그대로. 칸은 이벤트 레그와 같다 — 형식: 개수 ≥ 1 |
| `legs[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `legs[].amount` | `string(decimal)` | 실제 값의 소수 문자열(끝자리 0·지수 없음 — `"1.50"` 요청도 `"1.5"`). 값으로 비교한다 — 형식: 패턴 `^(0\|[1-9][0-9]*)(\.[0-9]*[1-9])?$` |
| `legs[].from` | `string` | 보내는 주소(보내는 계정의 그 네트워크 주소) |
| `legs[].to` | `string` | 받는 주소 |
| `legs[].fromAccountId` | `string` | 보내는 BCM 계정 — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].fromPool` | `string(enum)` | 보내는 계정의 풀. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `legs[].toAccountId` | `string \| null` | 받는 BCM 계정 — 출금은 null — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].toPool` | `string(enum) \| null` | 받는 계정의 풀 — 출금은 null — 형식: 값 `CUSTOMER`, `BANK`, `null` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `txHash` | `string \| null` | 지금의 거래 hash(아직 없으면 null) |
| `replacedTxHashes` | `array<string>` | 가속으로 대체된 해시. 많아야 하나이고, 없으면 빈 배열입니다. |

**값에 따른 조건**(스키마 allOf)

- `type` = `WITHDRAWAL`: `legs` 개수 ≤ 1; `legs[].toAccountId` null; `legs[].toPool` null
- `type` = `INTERNAL_TRANSFER`: `legs` 개수 ≤ 10; `legs[].toAccountId` 타입 string; `legs[].toPool` 타입 string

`status` 전체

송금은 출금과 내부 이동입니다.

| `status` | 뜻 | 오는 종류 | 다음에 올 수 있는 것 |
|---|---|---|---|
| `REQUESTED` | 접수함(BCM이 아직 체인에 나간 것을 확인하기 전 — 조회에만, 이벤트로는 오지 않음) | 송금(조회) | `BROADCAST`, `FAILED` |
| `BROADCAST` | 체인에 나갔고 거래 해시가 생김 | 송금 | `REPLACED`, `CONFIRMED`, `FAILED`, `DROPPED` |
| `REPLACED` | 가속으로 새 거래로 바뀜. `txHash`는 새 해시 | 송금 | `CONFIRMED`, `FAILED`, `DROPPED` |
| `CONFIRMED` | 블록에 들어감(아직 확정 전) | 송금 | `FINALIZED`, `FAILED`, `DROPPED` |
| `FINALIZED` | 확정. 돈이 옮겨짐 | 송금 | 끝 |
| `FAILED` | 실패. 돈은 나가지 않음. 사유는 `failureReason` | 송금 | 끝 |
| `DROPPED` | 체인에서 빠짐. 돈은 나가지 않음 | 송금 | 끝 |

- 송금: (조회는 `REQUESTED`부터) `BROADCAST` → (`REPLACED`) → `CONFIRMED` → `FINALIZED`. 어느 단계에서든 `FAILED`나 `DROPPED`로 끝날 수 있습니다(체인에 나가기 전 실패는 첫 이벤트가 `FAILED`).
- 조회는 지금 값이라 이벤트보다 먼저 바뀔 수 있고, 중간 단계를 건너뛸 수 있습니다.

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 쿼리 형식 — `tid` 빠짐·형식 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

## 원장

### 원장 조회

`GET /ledger/pool-balances` — 풀 잔고

BCM 원장(확정된 입금·송금·내부 이동만)의 풀 잔고를 읽습니다.
- 원장은 이벤트의 `FINALIZED`에서만 바뀝니다. 바뀌는 양은 그 이벤트 레그의 `amount`(들어옴 +, 나감 −)입니다.
- 가스비(네트워크의 가스 자산 — EVM은 ETH, Solana는 SOL)·관리하지 않는 자산은 원장 밖입니다.

[흐름 보기](flows.html#flow-listLedgerPoolBalances)

#### 설명

- 풀(`CUSTOMER`·`BANK`)·네트워크·자산별 잔고입니다. 페이지 없이 한 번에 모두 줍니다.
- 응답에 없는 풀·네트워크·자산은 잔고 0입니다.
- DAW-CORE 잔고와 다르면 이벤트가 오는 중일 수 있습니다. 잠시 뒤 다시 비교해 계속 다르면 불일치입니다.

#### 요청

요청 칸 없음

#### 응답

200 풀 잔고 목록.

예시 — 두 네트워크·두 자산

```json
{
  "data": [
    {
      "pool": "BANK",
      "network": "BASE_SEPOLIA",
      "symbol": "KRWK",
      "balance": "250.75"
    },
    {
      "pool": "BANK",
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC",
      "balance": "500"
    },
    {
      "pool": "CUSTOMER",
      "network": "BASE_SEPOLIA",
      "symbol": "KRWK",
      "balance": "1000"
    },
    {
      "pool": "CUSTOMER",
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC",
      "balance": "1210.5"
    }
  ],
  "meta": {
    "requestId": "req-20261014-0003"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `pool` | `string(enum)` | 풀 — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `symbol` | `string` | 자산 기호(이벤트·자산 목록과 같은 값) — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `balance` | `string(decimal)` | 잔고 — 그 풀 주소들의 확정 증감 합, 실제 값의 소수 문자열 — 형식: 패턴 `^(0\|-?[1-9][0-9]*(\.[0-9]*[1-9])?\|-?0\.[0-9]*[1-9])$` |

#### 오류

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

## 이벤트

### 이벤트

정본은 [asyncapi.yaml](asyncapi.yaml)(AsyncAPI 3.0.0)입니다.

토픽 `{env}.bcm.bctx-events.v1` · 메시지 키 `bcTxId`

- `tid` (CORE 거래 id) — 송금 여럿 (입금은 `tid` null)
  - 송금 하나 = `externalTxId` 하나 = `bcTxId` 하나 (출금 하나, 또는 내부 이동 요청 하나)
    - 이벤트 여럿(단계 순서대로, 예: `BROADCAST` → `CONFIRMED` → `FINALIZED`)

이벤트는 송금(`bcTxId`)마다 따로 옵니다. `tid`로 묶인 송금 전체는 [`GET /transactions?tid=`](index.html#op-listTransfersByTid)로 봅니다.

#### 메시지

| 메시지 필드 | 타입 | 설명 |
|---|---|---|
| `eventId` | `string` | 이벤트 id. 각 이벤트는 BCTX 하나의 단계를 알립니다. 이벤트마다 다른 값입니다. 같은 이벤트가 두 번 올 수 있는데, 그때는 `eventId`도 같습니다. 이미 처리한 `eventId`는 건너뛰면 됩니다. — 형식: 패턴 `^evt_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `kind` | `string(enum)` | 거래 종류. `DEPOSIT`(입금), `WITHDRAWAL`(출금) 또는 `INTERNAL_TRANSFER`(내부 이동). — 형식: 값 `DEPOSIT`, `WITHDRAWAL`, `INTERNAL_TRANSFER` |
| `tid` | `string \| null` | CORE의 거래 id. 송금(`WITHDRAWAL`·`INTERNAL_TRANSFER`)은 DAW-CORE가 요청에 실은 값 그대로(ASCII 공백 없는 1~64자)이고, 그 송금의 모든 이벤트에 같은 값이 실립니다. BCM은 해석하지 않고, 같은 `tid`의 송금이 여럿일 수 있습니다. 입금은 null입니다. — 형식: 패턴 `^[^ \t\n\x0B\f\r]+$` · 길이 1~64 |
| `status` | `string(enum)` | 단계. — 형식: 값 `CONFIRMED`, `FINALIZED`, `DROPPED`, `BROADCAST`, `REPLACED`, `FAILED` |
| `bcTxId` | `string` | BCTX id. 메시지 키와 같습니다. — 형식: 패턴 `^(dep\|trf)_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `occurredAt` | `string(date-time)` | 벤더가 알린 그 상태의 시각(UTC). 벤더가 시각을 주지 않으면 BCM이 그 상태를 확인한 시각입니다. |
| `network` | `string` | 네트워크 id. 예 `ETHEREUM_SEPOLIA`. — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` |
| `txHash` | `string \| null` | 거래 해시. 입금은 늘 있습니다. 송금은 체인에 나가기 전에 실패한 `FAILED`에서만 null입니다. — 형식: 패턴 `^\S{1,128}$` |
| `legs` | `array<object>` | 이동 목록. — 형식: 개수 ≥ 1 |
| `legs[].symbol` | `string` | 자산 기호. 예: `USDC`. — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `legs[].from` | `string \| null` | 보낸 주소. 입금은 벤더가 주지 않으면 null이고, 송금은 보낸 BCM 주소입니다. — 형식: 길이 ≥ 1 |
| `legs[].to` | `string` | 받은 주소. 입금은 받은 BCM 주소, 송금은 요청한 받는 주소입니다. — 형식: 길이 ≥ 1 |
| `legs[].amount` | `string(decimal)` | 실제 값의 소수 문자열(예 USDC 10.5 → `"10.5"`). 모양은 금액 절에 있습니다. — 형식: 패턴 `^(0\|[1-9][0-9]*)(\.[0-9]*[1-9])?$` · 길이 ≤ 257 |
| `legs[].fromAccountId` | `string \| null` | 보낸 BCM 계정 id. 입금은 null이고, 출금·내부 이동은 보낸 계정입니다. — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].toAccountId` | `string \| null` | 받은 BCM 계정 id. 입금은 받은 주소의 계정, 출금은 null, 내부 이동은 받은 계정입니다. — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].fromPool` | `string(enum) \| null` | 보낸 계정의 풀. `CUSTOMER`(고객) 또는 `BANK`(은행) — 늘지 않는 값입니다. 보낸 계정이 없으면 null. — 형식: 값 `CUSTOMER`, `BANK`, `null` |
| `legs[].toPool` | `string(enum) \| null` | 받은 계정의 풀. `CUSTOMER`(고객) 또는 `BANK`(은행) — 늘지 않는 값입니다. 받은 계정이 없으면 null. 내부 이동은 보낸 계정의 풀과 같을 수도 있습니다. — 형식: 값 `CUSTOMER`, `BANK`, `null` |
| `externalTxId` | `string \| null` | 송금만. DAW-CORE가 송금을 요청할 때 보낸 멱등 키(요청 본문의 `externalTxId`) 그대로입니다. 송금 이벤트를 요청과 잇는 데 씁니다. 입금은 null입니다. — 형식: 길이 1~128 |
| `replacedTxHashes` | `array<string> \| null` | 송금만. 가속으로 대체된 거래 해시입니다. 규칙상 하나 이하(가속은 한 번)이고, 가속하지 않았으면 빈 배열입니다. 입금은 null입니다. — 형식: 개수 ≤ 1 · 항목 패턴 `^\S{1,128}$` |
| `failureReason` | `string(enum) \| null` | 송금 `FAILED`·`DROPPED`의 실패 사유 분류입니다. 다른 단계는 null입니다. 입금도 null입니다. • 송금의 `DROPPED`는 늘 `DROPPED_BY_CHAIN`입니다. `FAILED`는 그 밖의 값 또는 null(정하지 못함)입니다. • `POLICY_REJECTED`: 승인 정책에서 거절됨 • `POLICY_BLOCKED`: 정책으로 차단됨 • `DROPPED_BY_CHAIN`: 체인에 기록 없이 빠짐(`ONCHAIN_REVERTED`와 다름) ◦ 수수료를 올린 같은 nonce 거래로 교체(가속) ◦ 대기열에서 제거(낮은 가스·혼잡·시간 초과) ◦ 블록 전 노드 거절 ◦ 블록에 들어갔다가 재편성으로 빠지고 다시 들어가지 못함 • `VENDOR_FAILED`: 벤더가 전파 전에 실패로 끝냄 • `INSUFFICIENT_FUNDS`: 잔액(수수료 포함) 부족 • `ONCHAIN_REVERTED`: 체인에서 실행됐다가 되돌려짐 • 표시·운영용입니다. 원장 동작(`FAILED`·`DROPPED`에서 해제)은 바꾸지 않습니다. • 값 목록은 늘 수 있습니다. 모르는 값·null은 사유 미분류 실패로 다루고 멈추지 않습니다. • 상세(벤더 실패 문구·정책 결정)는 송금 조회 API로 봅니다. — 형식: 값 `POLICY_REJECTED`, `POLICY_BLOCKED`, `DROPPED_BY_CHAIN`, `VENDOR_FAILED`, `INSUFFICIENT_FUNDS`, `ONCHAIN_REVERTED`, `null` |

**종류·단계별 조건**(스키마 allOf)

- `kind` = `DEPOSIT`: `status` ∈ `CONFIRMED`, `FINALIZED`, `DROPPED`; `bcTxId` 패턴 `^dep_`; `tid` null; `txHash` 타입 string; `externalTxId` null; `replacedTxHashes` null; `failureReason` null; `legs[].fromAccountId` null; `legs[].fromPool` null; `legs[].toAccountId` 타입 string; `legs[].toPool` 타입 string
- `kind` = `WITHDRAWAL`: `externalTxId` 타입 string; `replacedTxHashes` 타입 array; `status` ∈ `BROADCAST`, `REPLACED`, `CONFIRMED`, `FINALIZED`, `FAILED`, `DROPPED`; `bcTxId` 패턴 `^trf_`; `tid` 타입 string; `legs[].from` 타입 string; `legs[].fromAccountId` 타입 string; `legs[].fromPool` 타입 string; `legs[].toAccountId` null; `legs[].toPool` null
- `kind` = `INTERNAL_TRANSFER`: `externalTxId` 타입 string; `replacedTxHashes` 타입 array; `status` ∈ `BROADCAST`, `REPLACED`, `CONFIRMED`, `FINALIZED`, `FAILED`, `DROPPED`; `bcTxId` 패턴 `^trf_`; `tid` 타입 string; `legs[].from` 타입 string; `legs[].fromAccountId` 타입 string; `legs[].fromPool` 타입 string; `legs[].toAccountId` 타입 string; `legs[].toPool` 타입 string
- `kind` = `WITHDRAWAL`·`INTERNAL_TRANSFER`, `status` = `BROADCAST`: `txHash` 타입 string; `replacedTxHashes` 개수 ≤ 0; `failureReason` null
- `kind` = `WITHDRAWAL`·`INTERNAL_TRANSFER`, `status` = `CONFIRMED`: `txHash` 타입 string; `failureReason` null
- `kind` = `WITHDRAWAL`·`INTERNAL_TRANSFER`, `status` = `REPLACED`: `txHash` 타입 string; `replacedTxHashes` 개수 ≥ 1; `failureReason` null
- `kind` = `WITHDRAWAL`·`INTERNAL_TRANSFER`, `status` = `FINALIZED`: `txHash` 타입 string; `failureReason` null
- `kind` = `WITHDRAWAL`·`INTERNAL_TRANSFER`, `status` = `FAILED`: `failureReason` ≠ `DROPPED_BY_CHAIN`
- `kind` = `WITHDRAWAL`·`INTERNAL_TRANSFER`, `status` = `DROPPED`: `txHash` 타입 string; `failureReason` = `DROPPED_BY_CHAIN`

`status` 전체

송금은 출금과 내부 이동입니다.

| `status` | 뜻 | 오는 종류 | 다음에 올 수 있는 것 |
|---|---|---|---|
| `REQUESTED` | 접수함(BCM이 아직 체인에 나간 것을 확인하기 전 — 조회에만, 이벤트로는 오지 않음) | 송금(조회) | `BROADCAST`, `FAILED` |
| `BROADCAST` | 체인에 나갔고 거래 해시가 생김 | 송금 | `REPLACED`, `CONFIRMED`, `FAILED`, `DROPPED` |
| `REPLACED` | 가속으로 새 거래로 바뀜. `txHash`는 새 해시 | 송금 | `CONFIRMED`, `FAILED`, `DROPPED` |
| `CONFIRMED` | 블록에 들어감(아직 확정 전) | 송금, 입금 | `FINALIZED`, `FAILED`(송금), `DROPPED` |
| `FINALIZED` | 확정. 돈이 옮겨짐 | 송금, 입금 | 끝 |
| `FAILED` | 실패. 돈은 나가지 않음. 사유는 `failureReason` | 송금 | 끝 |
| `DROPPED` | 체인에서 빠짐. 돈은 나가지 않음 | 송금, 입금 | 끝 |

- 송금: `BROADCAST` → (`REPLACED`) → `CONFIRMED` → `FINALIZED`. 어느 단계에서든 `FAILED`나 `DROPPED`로 끝날 수 있습니다(체인에 나가기 전 실패는 첫 이벤트가 `FAILED`).
- 입금: `CONFIRMED` → `FINALIZED`. 확정 전에 `DROPPED`로 끝날 수 있습니다.

#### 예시

예시 — `CONFIRMED` — 고객 주소로 들어온 USDC 10.5가 블록에 들어감

```json
{
  "eventId": "evt_01k79a8v0yfcx9y82xhs61pyk3",
  "kind": "DEPOSIT",
  "tid": null,
  "status": "CONFIRMED",
  "bcTxId": "dep_01k79a8tz3q4w5e6r7t8y9v0ab",
  "occurredAt": "2026-10-10T01:02:03.123Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x64778899bbc41a9360426b0803fa73b503dec3b861d2d150532862549ba30570",
  "externalTxId": null,
  "replacedTxHashes": null,
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x1111111111111111111111111111111111111111",
      "to": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c",
      "amount": "10.5",
      "fromAccountId": null,
      "toAccountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
      "fromPool": null,
      "toPool": "CUSTOMER"
    }
  ]
}
```

예시 — `CONFIRMED` — 위와 같은 거래에서 다른 고객 주소로 들어온 USDC 3(같은 거래의 두 번째 BCTX)

```json
{
  "eventId": "evt_01k79a8v0yfcx9y82xhs61pyk4",
  "kind": "DEPOSIT",
  "tid": null,
  "status": "CONFIRMED",
  "bcTxId": "dep_01k79a8tz3q4w5e6r7t8y9v0ac",
  "occurredAt": "2026-10-10T01:02:03.123Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x64778899bbc41a9360426b0803fa73b503dec3b861d2d150532862549ba30570",
  "externalTxId": null,
  "replacedTxHashes": null,
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x1111111111111111111111111111111111111111",
      "to": "0x7c3b5d9e1f2a4c6e8b0d2f4a6c8e0b2d4f6a8c0e",
      "amount": "3",
      "fromAccountId": null,
      "toAccountId": "acc_01k71t2ysefh6sn2sz5regrjtv",
      "fromPool": null,
      "toPool": "CUSTOMER"
    }
  ]
}
```

예시 — `FINALIZED` — 첫 예시(`confirmed`) BCTX의 다음 이벤트

```json
{
  "eventId": "evt_01k79a9a1b2c3d4e5f6g7h8j9k",
  "kind": "DEPOSIT",
  "tid": null,
  "status": "FINALIZED",
  "bcTxId": "dep_01k79a8tz3q4w5e6r7t8y9v0ab",
  "occurredAt": "2026-10-10T01:04:41.007Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x64778899bbc41a9360426b0803fa73b503dec3b861d2d150532862549ba30570",
  "externalTxId": null,
  "replacedTxHashes": null,
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x1111111111111111111111111111111111111111",
      "to": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c",
      "amount": "10.5",
      "fromAccountId": null,
      "toAccountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
      "fromPool": null,
      "toPool": "CUSTOMER"
    }
  ]
}
```

예시 — `DROPPED` — 확정 전에 거래가 빠짐

```json
{
  "eventId": "evt_01k79a9f1g2h3j4k5m6n7p8q9r",
  "kind": "DEPOSIT",
  "tid": null,
  "status": "DROPPED",
  "bcTxId": "dep_01k79a9e1f2g3h4j5k6m7n8p9q",
  "occurredAt": "2026-10-10T01:05:00.000Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x8b0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
  "externalTxId": null,
  "replacedTxHashes": null,
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x1111111111111111111111111111111111111111",
      "to": "0x3c5e7a9b1d2f4a6c8e0b2d4f6a8c0e1b3d5f7a9c",
      "amount": "10.5",
      "fromAccountId": null,
      "toAccountId": "acc_01k71t2ysefh6sn2sz5regrjtt",
      "fromPool": null,
      "toPool": "CUSTOMER"
    }
  ]
}
```

예시 — 송금 나감 — 출금 Pool에서 외부 주소로 보낸 USDC 25의 거래가 체인에 나가 해시가 생김

```json
{
  "eventId": "evt_01k7d0a1b2c3d4e5f6g7h8j9k0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "BROADCAST",
  "bcTxId": "trf_01k7d0a0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T03:00:05.120Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x8b20c4d1b839a965089633852069704f2ddcbd0d512377034ad35708ba7b81b0",
  "externalTxId": "wd-20261012-000123",
  "replacedTxHashes": [],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "25",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 대체 — 체인 거래가 대체됐고 새 해시를 봄(가속 등)

```json
{
  "eventId": "evt_01k7d0b1c2d3e4f5g6h7j8k9m0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "REPLACED",
  "bcTxId": "trf_01k7d0a0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T03:12:40.000Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x1fc14f25efda3f28e3b862e98843846af535196845f764e3d65c29ce5bd32fd5",
  "externalTxId": "wd-20261012-000123",
  "replacedTxHashes": [
    "0x8b20c4d1b839a965089633852069704f2ddcbd0d512377034ad35708ba7b81b0"
  ],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "25",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 컨펌됨 — 가속 거래가 블록에 들어감. 확정을 처음 본 이 송금은 같은 관찰로 `CONFIRMED`와 `FINALIZED`를 이어 보낸다(두 이벤트의 해시·시각이 같다)

```json
{
  "eventId": "evt_01k7d0c1d2e3f4g5h6j7k8m9aa",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "CONFIRMED",
  "bcTxId": "trf_01k7d0a0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T03:15:02.311Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x1fc14f25efda3f28e3b862e98843846af535196845f764e3d65c29ce5bd32fd5",
  "externalTxId": "wd-20261012-000123",
  "replacedTxHashes": [
    "0x8b20c4d1b839a965089633852069704f2ddcbd0d512377034ad35708ba7b81b0"
  ],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "25",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 확정 — 대체 거래가 확정됨(가속하지 않은 송금이면 `replacedTxHashes`가 빈 배열)

```json
{
  "eventId": "evt_01k7d0c1d2e3f4g5h6j7k8m9n0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "FINALIZED",
  "bcTxId": "trf_01k7d0a0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T03:15:02.311Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x1fc14f25efda3f28e3b862e98843846af535196845f764e3d65c29ce5bd32fd5",
  "externalTxId": "wd-20261012-000123",
  "replacedTxHashes": [
    "0x8b20c4d1b839a965089633852069704f2ddcbd0d512377034ad35708ba7b81b0"
  ],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "25",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 실패 — 거래가 체인에 나가기 전에 실패해 자금이 나가지 않음(`txHash` null, 사유를 정하지 못해 `failureReason` null)

```json
{
  "eventId": "evt_01k7d1a1b2c3d4e5f6g7h8j9k0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "FAILED",
  "bcTxId": "trf_01k7d1a0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T04:00:00.500Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": null,
  "externalTxId": "wd-20261012-000124",
  "replacedTxHashes": [],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "7",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 실패(사유 분류) — 승인 정책에서 거절돼 자금이 나가지 않음(`failureReason` `POLICY_REJECTED`)

```json
{
  "eventId": "evt_01k7d2b1c2d3e4f5g6h7j8k9m0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "FAILED",
  "bcTxId": "trf_01k7d2b0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T09:24:28.555Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": null,
  "externalTxId": "wd-20261012-000131",
  "replacedTxHashes": [],
  "failureReason": "POLICY_REJECTED",
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "0.01",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 실패(체인에서 되돌려짐) — 거래가 체인에서 실행됐다가 되돌려져 자금이 나가지 않음(`failureReason` `ONCHAIN_REVERTED`, `txHash`는 되돌려진 거래, 같은 해시의 `BROADCAST` 뒤)

```json
{
  "eventId": "evt_01k7d3c1d2e3f4g5h6j7k8m9n0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "FAILED",
  "bcTxId": "trf_01k7d3c0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T10:40:00.000Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c",
  "externalTxId": "wd-20261012-000140",
  "replacedTxHashes": [],
  "failureReason": "ONCHAIN_REVERTED",
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "0.01",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 송금 빠짐 — 체인에 나간 거래가 블록에 들어가지 못하고 기록 없이 빠져 자금이 나가지 않음(`failureReason` `DROPPED_BY_CHAIN`, `txHash`는 빠진 거래, `BROADCAST` 뒤)

```json
{
  "eventId": "evt_01k7d3e1f2g3h4j5k6m7n8p9q0",
  "kind": "WITHDRAWAL",
  "tid": "tid-20261012-0001",
  "status": "DROPPED",
  "bcTxId": "trf_01k7d3e0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-12T11:30:00.000Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e5e",
  "externalTxId": "wd-20261012-000141",
  "replacedTxHashes": [],
  "failureReason": "DROPPED_BY_CHAIN",
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
      "to": "0x6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b6b",
      "amount": "3",
      "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
      "toAccountId": null,
      "fromPool": "BANK",
      "toPool": null
    }
  ]
}
```

예시 — 내부 이동 확정 — 고객용 옴니버스에서 은행 운영 자금으로 옮긴 USDC 25가 확정됨(레그에 보낸 계정·받은 계정이 함께)

```json
{
  "eventId": "evt_01k7d4d1e2f3g4h5j6k7m8n9p0",
  "kind": "INTERNAL_TRANSFER",
  "tid": "tid-20261013-0002",
  "status": "FINALIZED",
  "bcTxId": "trf_01k7d4d0z1y2x3w4v5t6s7r8q9",
  "occurredAt": "2026-10-13T02:10:00.000Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d4d",
  "externalTxId": "mv-20261013-000007",
  "replacedTxHashes": [],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b",
      "to": "0x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d",
      "amount": "25",
      "fromAccountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "toAccountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "fromPool": "CUSTOMER",
      "toPool": "BANK"
    }
  ]
}
```

예시 — 내부 이동 묶음 확정 — 옴니버스에서 운영 자금으로 USDC 1.5와 KRWK 2를 한 요청(한 거래)으로 옮김, 레그 둘

```json
{
  "eventId": "evt_01k7c3qa2b4c6d8e0f2g4h6j8k",
  "kind": "INTERNAL_TRANSFER",
  "tid": "tid-20261026-0002",
  "status": "FINALIZED",
  "bcTxId": "trf_01k7c3m9x2a4b6c8d0e2f4g6h8",
  "occurredAt": "2026-10-26T01:26:48.000Z",
  "network": "ETHEREUM_SEPOLIA",
  "txHash": "0x9e2c4a6b8d0f1e3c5a7b9d1f3e5c7a9b1d3f5e7c9a1b3d5f7e9c1a3b5d7f9e1c",
  "externalTxId": "itx-20261026-0001",
  "replacedTxHashes": [],
  "failureReason": null,
  "legs": [
    {
      "symbol": "USDC",
      "from": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b",
      "to": "0x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d",
      "amount": "1.5",
      "fromAccountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "toAccountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "fromPool": "CUSTOMER",
      "toPool": "BANK"
    },
    {
      "symbol": "KRWK",
      "from": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b",
      "to": "0x3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d3d",
      "amount": "2",
      "fromAccountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "toAccountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "fromPool": "CUSTOMER",
      "toPool": "BANK"
    }
  ]
}
```

#### 설명

송금 하나(출금 하나, 또는 내부 이동 요청 하나)를 BCTX라 부르고, id는 `bcTxId`입니다. 입금은 BCM 주소로 들어온 이동(레그) 하나가 BCTX 하나입니다.
BCTX의 단계가 바뀔 때마다 BCM이 이벤트를 보냅니다.

**토픽**
- `<env>.bcm.bctx-events.v1`(예: `dev.bcm.bctx-events.v1`, `prd.bcm.bctx-events.v1`). `<env>`는 배포 환경 값입니다.
- 토픽은 하나이고 파티션도 하나입니다. 보존 기간은 7일 이상입니다.

**메시지**
- 키: `bcTxId`(UTF-8 문자열). 같은 송금의 이벤트는 같은 키입니다.
- 값: 이벤트 JSON(UTF-8 문자열).
- 칸: 이벤트 종류(`kind`: `DEPOSIT` 입금, `WITHDRAWAL` 출금, `INTERNAL_TRANSFER` 내부 이동)마다 값이 있는 칸이 다릅니다. 모든 칸은 늘 있고, 값이 없으면 `null`입니다.
- 헤더: 없습니다.

**단계 규칙**
- `FINALIZED` 앞에는 늘 `CONFIRMED`가 있습니다.
- 여러 단계가 거의 동시에 이어서 올 수 있습니다.
- 결과를 확인할 때까지 이벤트가 오지 않아 결과가 늦을 수 있습니다(입금은 `CONFIRMED`로 오래 남을 수 있음).
- `REPLACED`·`CONFIRMED`는 송금마다 많아야 한 번입니다.

**입금의 단계 규칙**

- 확정 뒤 되돌림을 알리는 이벤트는 없습니다.
- 확정 전에 블록이 바뀌어도 같은 `bcTxId`로 이어 가고, `CONFIRMED`는 다시 오지 않습니다.
- `DROPPED`의 금액·주소는 그 BCTX의 마지막 값입니다.

**입금의 잔액 반영**
- 입금은 `FINALIZED`에서 잔액에 반영합니다. `CONFIRMED`는 잔액에 반영하지 않습니다.
- 입금 이벤트의 대상은 BCM 밖 주소에서 계정에 연결된 BCM 주소로 들어온, 그 계정에 매핑된 (네트워크, 자산)(주소 발급으로 매핑)입니다. BCM이 보류한 입력(동결 등)으로는 이벤트를 내지 않습니다. 자산 목록(`GET /assets`)에 없는 (네트워크, 자산)(네트워크의 가스 자산 — EVM은 ETH, Solana는 SOL — 포함)과 그 계정에 매핑하지 않은 (네트워크, 자산)은 **알리지 않습니다.** 그 조합을 계정에 매핑하기 전에 BCM이 본 입금(같은 거래·받는 주소·자산)은 매핑한 뒤에도 저절로 알리지 않습니다. 그래서 입금 이벤트는 모두 잔액에 반영할 입금입니다.

**레그의 계정·풀**
- 계정의 풀은 계정이 생긴 뒤 바뀌지 않습니다.
- `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`).

**BCTX 하나**
- 입금은 거래 하나에 BCM 주소로 들어온 이동이 여럿이면 이동마다 따로 BCTX·이벤트입니다. 내부 이동은 요청 하나가 BCTX 하나이고 이동들은 `legs`입니다. 같은 거래는 `network`와 `txHash`로 묶습니다.
- BCM 주소(고객·은행 주소 모두)로 들어온 이동은 보낸 곳에 따라 다릅니다.
  - DAW-CORE가 요청한 내부 이동의 받는 쪽: 입금으로 알리지 않고 그 내부 이동 이벤트(`INTERNAL_TRANSFER`)로 알립니다.
  - 요청 없이 다른 BCM 주소에서 왔거나 보낸 주소를 모르는 것: 입금으로 알리지 않습니다(BCM이 확인합니다).
  - 바깥 주소에서 온 것: 입금입니다.
- `DROPPED`는 그 `bcTxId` 하나에만 해당합니다(같은 거래의 다른 입금은 따로 옵니다).

**출금(`kind` `WITHDRAWAL`)**
- 출금 하나는 체인 거래 하나입니다.

- `txHash`가 있는 `FAILED`·`DROPPED` 앞에는 늘 `BROADCAST`가 있습니다.
- `FAILED`·`DROPPED`의 `txHash`는 BCM이 마지막으로 본 시도의 해시라 앞서 알린 해시와 다를 수 있습니다. 해시가 있어도 자금은 나가지 않았습니다.
- 가속한 뒤 원래 거래가 먼저 확정될 수 있습니다. 확정된 해시·시각은 `FINALIZED`의 `txHash`·`occurredAt`으로 봅니다.
- 송금의 원장 동작(요청 때 묶고, `FINALIZED`에서 차감하고, `FAILED`·`DROPPED`에서 해제)은 `kind`·`status`로 정합니다. DAW-CORE와 맞출 계약입니다.
- 금액·자산은 늘 요청한 값입니다(`FINALIZED`도 같습니다).

**내부 이동(`kind` `INTERNAL_TRANSFER`)**
- BCM의 계정 사이 이동입니다. 요청 하나가 체인 거래 하나이고, 이동들은 `legs`에 요청의 `legs` 차례 그대로 실립니다(모든 단계 이벤트에서 같음). 모든 이동이 함께 끝납니다(실패하면 모두 실패).
- 단계·순서·칸은 출금과 같습니다(가속하면 `REPLACED`).
- 한 이벤트로 모든 이동의 보낸 계정 차감과 받은 계정 증가를 함께 다룹니다(`FINALIZED`에서).

**순서**
- 같은 BCTX의 이벤트는 단계 순서대로 옵니다. BCM은 처리 확인(`POST /events/{eventId}/ack`)을 기다리지 않고 다음 이벤트를 보냅니다.
- 같은 BCTX의 이벤트는 도착 순서대로 반영합니다.
- 서로 다른 BCTX 사이의 순서는 정하지 않습니다(예: 한 거래로 들어온 입금 A·B의 `FINALIZED`는 어느 쪽이 먼저 와도 됨).

**중복**
- 같은 이벤트가 두 번 이상 올 수 있습니다. BCM이 발행 결과를 확인하지 못해 한 번 더 보낼 때와, DAW-CORE가 소비 위치를 되돌려 다시 읽을 때입니다. `eventId`와 내용은 같습니다.
- `eventId`로 이미 처리한 것을 건너뜁니다(`txHash`·단계로 판단하지 않음).

**처리 확인**
- DAW-CORE는 이벤트를 처리한 뒤 처리 확인 API(`POST /events/{eventId}/ack`)로 보냅니다. 한 요청에 이벤트 하나입니다.
- 이미 처리한 이벤트를 다시 받으면 처리하지 않고 확인만 다시 보냅니다.
- Kafka 소비 위치는 DAW-CORE가 관리합니다. 소비 위치를 잃으면 보존 기간(7일 이상) 안의 것은 토픽에서 다시 읽습니다.

**금액**
- `amount`는 실제 값의 소수 문자열입니다. 예: USDC 10.5 → `"10.5"`, 100 USDC → `"100"`, 0.5 USDC → `"0.5"`.
- 끝자리 0·지수 표기·쉼표·공백·부호가 없고, 정수면 소수점이 없습니다. 1보다 작으면 앞에 `0` 하나이고, 0은 `"0"`입니다.
- 자릿수(`decimals`)는 이벤트에 없습니다. `amount`를 다시 나누지 마세요. 자릿수가 필요하면 자산 목록(`GET /assets`)의 `decimals`를 보세요.

**주소**
- `from`·`to`는 네트워크 형식의 정규형입니다. EVM 주소는 소문자, Solana 주소는 base58 그대로(대소문자를 가림)입니다.

**id 형식**
- `eventId`는 `evt_`, 입금 BCTX id는 `dep_`, 송금 BCTX id는 `trf_`, 계정 id(`fromAccountId`·`toAccountId`)는 `acc_` 뒤에 26자입니다.

### 이벤트 처리 확인

`POST /events/{eventId}/ack` — 이벤트 처리 확인 (멱등)

DAW-CORE가 이벤트를 처리했다고 BCM에 알립니다. 이벤트 계약은 asyncapi.yaml입니다.

[흐름 보기](flows.html#flow-ackEvent)

#### 설명

- 이벤트를 처리한 뒤 보냅니다. 한 요청에 이벤트 하나입니다. 같은 이벤트를 다시 확인해도 됩니다.
- 이미 확인된 이벤트도 200이고, `ackedAt`은 처음 확인한 시각입니다.
- 순서와 상관없이 받습니다.
- 확인 기한(DAW-CORE와 협의)이 지나도록 확인이 없으면 BCM은 경보합니다. 이벤트를 다시 보내지 않습니다.

#### 요청

```json
{}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `eventId` | `string` | Required | 이벤트 id — 이벤트의 `eventId`(`evt_` + 26자). 형식이 틀리면 400이 아니라 404 `EVENT_NOT_FOUND`입니다 |

본문은 없거나 빈 JSON 객체 `{}`입니다.

#### 응답

200 확인했습니다. 이미 확인된 이벤트면 처음 확인한 시각입니다.

예시 — 처음 확인

```json
{
  "data": {
    "eventId": "evt_01k7d0a1b2c3d4e5f6g7h8j9k0",
    "ackedAt": "2026-10-12T03:00:06.410Z"
  },
  "meta": {
    "requestId": "req-20261012-0101"
  }
}
```

예시 — 같은 이벤트를 다시 확인 — 처음 확인한 시각

```json
{
  "data": {
    "eventId": "evt_01k7d0a1b2c3d4e5f6g7h8j9k0",
    "ackedAt": "2026-10-12T03:00:06.410Z"
  },
  "meta": {
    "requestId": "req-20261012-0102"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `eventId` | `string` | 확인한 이벤트의 `eventId`(경로의 값) — 형식: 패턴 `^evt_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `ackedAt` | `string(date-time)` | 처음 확인한 시각 |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문이 있는데 빈 JSON 객체가 아님(객체 아님·칸 있음) — 아무것도 남기지 않습니다. `Content-Type`은 본문이 있을 때만 `application/json`이어야 하고, 아니면 공통 규칙대로 415 |
| 404 | [`EVENT_NOT_FOUND`](index.html#err-EVENT_NOT_FOUND) | `null` | 경로의 이벤트가 BCM에 없음(형식이 틀린 id 포함) — 아무것도 남기지 않습니다 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

## 운영 API

### 은행 계정 만들기 (멱등)

`POST /admin/accounts` — 은행 계정 만들기 (멱등)

BCM 운영자용 은행 계정(계정 종류 `BANK`)을 만들고 조회합니다(경로 `/admin/`).
- 은행 계정은 옴니버스·은행 운영 자금·출금 Pool입니다. 옴니버스처럼 고객 자산을 담아도 `BANK`이고, 자산 귀속은 `pool`이 따로 말합니다.
- 고객 계정은 계정 만들기(`POST /accounts`)로 만듭니다.
- 은행 계정은 공개 경로(`/accounts/{accountId}`·`/accounts/{accountId}/addresses`)에서 404입니다.
- 용도는 명세에 고정 값으로 두지 않고 늘 수 있습니다. 모르는 용도는 그대로 표시합니다.
- DAW-CORE의 판단은 늘지 않는 `pool`(`CUSTOMER`·`BANK`)과 `accountId`로 합니다. 용도·`addressRole`은 표시용입니다.

#### 설명

- 은행 계정을 요청 한 번에 만듭니다. 두 사람 승인은 BCM 밖입니다.
- 처음이면 201입니다. 같은 `externalAccountId`·같은 `purpose`로 다시 보내면 200과 기존 계정을 줍니다.
- `externalAccountId` 하나에 계정 하나입니다(고객·은행 계정 통틀어). 용도가 다른 계정(고객 계정 포함)이 이미 쓰는 값이면 409 `CONFLICT`(`PURPOSE_MISMATCH`)입니다.
- 계정은 만든 뒤 바뀌지 않습니다(용도 변경 없음).
- 같은 용도의 계정 개수는 제한하지 않습니다(옴니버스도 여러 개).

#### 요청

```json
{
  "externalAccountId": "bank-treasury-1",
  "purpose": "BANK_TREASURY"
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `externalAccountId` | `string` | Required | DAW-CORE가 이 계정을 가리키는 값, 1~128자(code point). 앞뒤 공백(U+00A0·U+3000 같은 유니코드 공백 포함), 제어 문자(NUL·탭·줄바꿈 등 C0·DEL·C1 — 어느 자리든), 짝 없는 surrogate는 400입니다. 폭 없는 글자(U+200B·U+FEFF 등)는 바꾸지 않고 그대로 받습니다. 고객·은행 계정을 통틀어 값 하나에 계정 하나 — 같은 값·같은 용도면 같은 계정이고, 용도가 다른 계정(고객 계정 포함)이 쓰는 값이면 409입니다. 개인정보(이름·전화번호 등)는 넣지 않습니다. — 형식: 길이 1~128 |
| `purpose` | `string` | Required | 용도 — `GET /admin/account-purposes`의 `accountTypes`에 `BANK`가 있는 코드. 목록 밖·고객 용도(`CUSTOMER_DEPOSIT`)는 400 |

#### 응답

201 새로 만들었다.

200 기존 계정.

```json
{
  "data": {
    "accountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
    "accountType": "BANK",
    "externalAccountId": "bank-treasury-1",
    "purpose": "BANK_TREASURY"
  },
  "meta": {
    "requestId": "req-20261019-0001"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | BCM 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `accountType` | `string(enum)` | 계정 종류 — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 계정 종류 — `CUSTOMER` 고객, `BANK` 은행 계정(은행이 운영하는 계정 — 자산 귀속은 `pool`) |
| `externalAccountId` | `string` | 계정을 만들 때 보낸 `externalAccountId` |
| `purpose` | `string` | 주소 용도 — 스키마 설명: 계정 용도 코드. 은행 계정 용도 목록은 `GET /admin/account-purposes`가 내려줍니다(BCM 코드가 정본). 고객 계정은 늘 `CUSTOMER_DEPOSIT`입니다. 목록은 늘 수 있습니다 — 고정 값으로 두지 말고, 모르는 값은 그대로 표시하세요. 판단은 늘지 않는 `pool`과 `accountId`로 합니다. |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | `externalAccountId` 길이·앞뒤 공백·제어 문자·짝 없는 surrogate, 목록 밖·고객 용도 |
| 409 | [`CONFLICT`](index.html#err-CONFLICT) | `reason = PURPOSE_MISMATCH` | 같은 `externalAccountId`에 다른 용도(고객 계정이 쓰는 값 포함) |

예시 — 409 `CONFLICT`

```json
{
  "error": {
    "code": "CONFLICT",
    "message": "an account with this externalAccountId has another purpose",
    "details": {
      "reason": "PURPOSE_MISMATCH"
    }
  },
  "meta": {
    "requestId": "req-20261019-0001"
  }
}
```

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 은행 계정 목록

`GET /admin/accounts?purpose=` — 은행 계정 목록

계정 운영 설명은 [은행 계정 만들기 (멱등)](index.html#op-createBankAccount) 머리에 있습니다.

#### 설명

- 조건에 맞는 은행 계정을 계정 id 순으로 한 번에 모두 줍니다(페이지 없음).
- 고객 계정은 나오지 않습니다.
- DAW-CORE가 은행 계정 id(송금 출발 계정 등)를 알아내는 곳입니다.

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `purpose` | `string` | Optional | 이 용도의 은행 계정만 — 은행 계정 용도 코드 |

#### 응답

200 은행 계정들.

```json
{
  "data": [
    {
      "accountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
      "accountType": "BANK",
      "externalAccountId": "customer-omnibus-1",
      "purpose": "CUSTOMER_OMNIBUS"
    },
    {
      "accountId": "acc_01k71v6ct0fh6sn2sz5regrjtt",
      "accountType": "BANK",
      "externalAccountId": "bank-treasury-1",
      "purpose": "BANK_TREASURY"
    }
  ],
  "meta": {
    "requestId": "req-20261019-0002"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | BCM 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `accountType` | `string(enum)` | 계정 종류 — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 계정 종류 — `CUSTOMER` 고객, `BANK` 은행 계정(은행이 운영하는 계정 — 자산 귀속은 `pool`) |
| `externalAccountId` | `string` | 계정을 만들 때 보낸 `externalAccountId` |
| `purpose` | `string` | 주소 용도 — 스키마 설명: 계정 용도 코드. 은행 계정 용도 목록은 `GET /admin/account-purposes`가 내려줍니다(BCM 코드가 정본). 고객 계정은 늘 `CUSTOMER_DEPOSIT`입니다. 목록은 늘 수 있습니다 — 고정 값으로 두지 말고, 모르는 값은 그대로 표시하세요. 판단은 늘지 않는 `pool`과 `accountId`로 합니다. |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | `purpose`가 목록 밖·고객 용도 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 계정 용도 목록

`GET /admin/account-purposes` — 계정 용도 목록

계정 운영 설명은 [은행 계정 만들기 (멱등)](index.html#op-createBankAccount) 머리에 있습니다.

#### 설명

- 은행 계정 만들기(`POST /admin/accounts`)에 쓸 수 있는 용도를 정의 순서로 줍니다. BCM 코드가 정본입니다.
- 고객 계정 용도는 없습니다. 고객 계정은 `POST /accounts`가 늘 고객 받는 주소 용도로 만듭니다.
- 용도는 늘 수 있습니다. 화면·선택지는 이 목록으로 만드세요.

#### 요청

요청 칸 없음

#### 응답

200 용도들.

```json
{
  "data": [
    {
      "code": "CUSTOMER_OMNIBUS",
      "displayName": "고객용 옴니버스",
      "description": "고객 받는 주소의 집금처.",
      "accountTypes": [
        "BANK"
      ],
      "pool": "CUSTOMER",
      "addressRole": "OMNIBUS",
      "issuesAddresses": true
    },
    {
      "code": "BANK_TREASURY",
      "displayName": "은행 운영 자금",
      "description": "은행 운영 자금 지갑.",
      "accountTypes": [
        "BANK"
      ],
      "pool": "BANK",
      "addressRole": "TREASURY",
      "issuesAddresses": true
    },
    {
      "code": "BANK_WITHDRAWAL_POOL",
      "displayName": "출금 Pool",
      "description": "출금 Pool의 주소 하나 — 출금이 나가는 곳. 여러 개 만들 수 있고 BCM이 돌아가며 씁니다.",
      "accountTypes": [
        "BANK"
      ],
      "pool": "BANK",
      "addressRole": "WITHDRAWAL_POOL",
      "issuesAddresses": true
    }
  ],
  "meta": {
    "requestId": "req-20261019-0003"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `code` | `string` | 용도 코드(계정의 `purpose`) — 스키마 설명: 계정 용도 코드. 은행 계정 용도 목록은 `GET /admin/account-purposes`가 내려줍니다(BCM 코드가 정본). 고객 계정은 늘 `CUSTOMER_DEPOSIT`입니다. 목록은 늘 수 있습니다 — 고정 값으로 두지 말고, 모르는 값은 그대로 표시하세요. 판단은 늘지 않는 `pool`과 `accountId`로 합니다. |
| `displayName` | `string` | 표시 이름 |
| `description` | `string` | 설명 |
| `accountTypes` | `array<string(enum)>` | 이 용도를 쓰는 계정 종류 — `CUSTOMER`는 계정 만들기, `BANK`는 운영 API로 만든다. 지금은 용도마다 하나 — 형식: 개수 ≥ 1 · 항목 값 `CUSTOMER`, `BANK` |
| `pool` | `string(enum)` | 이 용도 주소의 풀(이벤트 레그의 `fromPool`·`toPool`, 풀 잔고의 `pool`) — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `addressRole` | `string` | 이 용도 주소의 역할 — 스키마 설명: 주소 역할 — 주소를 발급한 계정의 용도에서 정해진다. 지금 값은 `DEPOSIT`·`OMNIBUS`·`TREASURY`·`WITHDRAWAL_POOL`이고, 용도가 늘면 목록도 늘 수 있다 — 고정 값으로 두지 말고 모르는 값은 그대로 표시한다. 판단은 늘지 않는 `pool`과 `accountId`로 한다 |
| `issuesAddresses` | `boolean` | 주소 발급을 받는다 |

#### 오류

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 은행 계정 주소 발급 (동기, 멱등)

`POST /admin/accounts/{accountId}/addresses` — 은행 계정 주소 발급 (동기, 멱등)

BCM 운영자용 은행 계정(`BANK`) 주소 발급·매핑 빼기·조회입니다(경로 `/admin/`).
- 고객 계정의 주소는 공개 경로(`/accounts/{accountId}/addresses`)로 합니다.

#### 설명

- 고객 계정 발급(`POST /accounts/{accountId}/addresses`)과 같은 방식입니다. 요청한 (네트워크, 자산)을 이 계정에 매핑하고, 이 계정에 매핑된 조합마다 한 줄씩 돌려줍니다.
- 계정 용도별로 쓸 자산(예: 출금용 계정은 USDC만)도 이 요청으로 정합니다.
- 순서·멱등·오류는 고객 계정 발급과 같습니다. 이 계정에서 뺀 조합은 다시 더할 수 없습니다(409 `CONFLICT`(`MAPPING_REMOVED`)).
- 자산 목록에서 빠진 조합은 응답에서도 빠집니다.
- 미리 만든 주소를 연결합니다. 준비되지 않았으면 503 `ADDRESS_STOCK_UNAVAILABLE`입니다.
- 받은 주소는 `GET /admin/accounts/{accountId}/addresses`로 봅니다. 공개 경로는 은행 계정에 404입니다.

#### 요청

```json
{
  "assets": [
    {
      "network": "BASE_SEPOLIA",
      "symbol": "USDC"
    },
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC"
    },
    {
      "network": "SOLANA_DEVNET",
      "symbol": "USDC"
    }
  ]
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `assets` | `array<object>` | Required | 조합 목록(1개 이상, 같은 조합이 두 번 있으면 한 번으로 봄) — 형식: 개수 ≥ 1 |
| `assets[].network` | `string` | Required | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `assets[].symbol` | `string` | Required | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |

매핑할 (네트워크, 자산) 목록입니다. 본문은 필수입니다.

#### 응답

200 이 계정에 매핑된 조합마다 한 줄의 주소.

```json
{
  "data": {
    "accountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
    "items": [
      {
        "network": "BASE_SEPOLIA",
        "symbol": "USDC",
        "address": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b"
      },
      {
        "network": "ETHEREUM_SEPOLIA",
        "symbol": "USDC",
        "address": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b"
      },
      {
        "network": "SOLANA_DEVNET",
        "symbol": "USDC",
        "address": "zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261026-0001"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `items` | `array<object>` | 조합마다 한 줄의 주소(순서는 그 API 설명) |
| `items[].network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `items[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `items[].address` | `string` | 주소 |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문이 없음·빈 객체·`assets`가 없거나 빈 배열·칸 형식이 틀림 — 계정 확인보다 먼저, 아무것도 바꾸지 않습니다. 본문과 `Content-Type`이 둘 다 없으면 공통 규칙대로 415 |
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 경로의 은행 계정이 없음(형식이 틀린 id, 고객 계정의 id 포함) |
| 400 | [`ASSET_NOT_SUPPORTED`](index.html#err-ASSET_NOT_SUPPORTED) | `[{index}]` | 요청한 조합 가운데 자산 목록(`GET /assets`)에 없는 것이 있음 — `details`에 목록에 없는 조합의 `assets` 번째(0부터) 전부(같은 조합이 여러 번이면 그 번째 모두), 아무것도 바꾸지 않습니다 |
| 409 | [`CONFLICT`](index.html#err-CONFLICT) | `reason = MAPPING_REMOVED` | 요청한 조합 가운데 이 계정에서 뺀 것이 있음 — `details.indexes`에 그 조합의 `assets` 번째(0부터) 전부(같은 조합이 여러 번이면 그 번째 모두), 아무것도 바꾸지 않습니다. 자산 목록 확인(`ASSET_NOT_SUPPORTED`) 다음에 봅니다 |
| 503 | [`ADDRESS_STOCK_UNAVAILABLE`](index.html#err-ADDRESS_STOCK_UNAVAILABLE) | `null` | 주소가 아직 준비되지 않음 — 아무것도 바꾸지 않습니다. `Retry-After`(초) 뒤 같은 요청을 다시 보냅니다 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 은행 계정 주소 목록

`GET /admin/accounts/{accountId}/addresses?network=&symbol=&limit=&cursor=&order=` — 은행 계정 주소 목록

은행 계정 주소 운영 설명은 [은행 계정 주소 발급 (동기, 멱등)](index.html#op-issueBankAddresses) 머리에 있습니다.

#### 설명

- 필터·페이지·응답은 공개 주소 조회(`GET /accounts/{accountId}/addresses`)와 같습니다.
- 이 계정에 매핑된 조합만 나옵니다. 첫 발급 전에는 빈 목록입니다. 발급을 진행하지 않습니다.
- 자산 목록에서 빠진 조합은 응답에서도 빠집니다(발급과 같음).

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `network` | `string` | Optional | 이 네트워크의 주소만 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `symbol` | `string` | Optional | 이 자산 기호의 주소만 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `limit` | `integer` | Optional | 한 페이지 개수 — 1~500, 기본 200. 범위 밖이면 400(`field = limit`) — 형식: 범위 1~500 |
| `cursor` | `string` | Optional | 앞 응답의 `nextCursor` 그대로 — 깨진 커서는 400(`field = cursor`) |
| `order` | `string(enum)` | Optional | 정렬 방향 — `asc`(기본)·`desc`. 정렬 키는 목록마다 정해져 있고 방향만 고릅니다. 커서는 방향에 묶입니다(다른 방향의 커서는 400) — 형식: 값 `asc`, `desc` |

정렬: `network`, `symbol` 순. 커서는 이 페이지 마지막 항목의 (`network`, `symbol`) 다음부터 줍니다.

#### 응답

200 주소 목록.

```json
{
  "data": [
    {
      "network": "BASE_SEPOLIA",
      "symbol": "USDC",
      "address": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b"
    },
    {
      "network": "ETHEREUM_SEPOLIA",
      "symbol": "USDC",
      "address": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b"
    },
    {
      "network": "SOLANA_DEVNET",
      "symbol": "USDC",
      "address": "zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ"
    }
  ],
  "pagination": {
    "nextCursor": null,
    "hasMore": false
  },
  "meta": {
    "requestId": "req-20261026-0002"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `address` | `string` | 주소(네트워크 형식의 정규형 — EVM은 소문자, Solana는 base58 그대로) |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 쿼리 형식(`network`·`symbol`·`limit`·`order`·`cursor`) — 계정 확인보다 먼저 |
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 은행 계정이 없음(형식이 틀린 id, 고객 계정의 id 포함) |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 은행 계정 매핑 빼기 (동기, 멱등)

`POST /admin/accounts/{accountId}/addresses/remove` — 은행 계정 매핑 빼기 (동기, 멱등)

은행 계정 주소 운영 설명은 [은행 계정 주소 발급 (동기, 멱등)](index.html#op-issueBankAddresses) 머리에 있습니다.

#### 설명

- 고객 계정 매핑 빼기(`POST /accounts/{accountId}/addresses/remove`)와 같은 방식입니다.
- 뺀 조합은 이 계정에 다시 더할 수 없습니다(되돌릴 수 없음). 출금용 계정에서 뺀 조합은 출금 주소로 고르지 않습니다. 뺀 조합의 잔고는 이 계정에서 내부 이동으로 옮길 수 없으니 옮길 잔고는 빼기 전에 옮깁니다.
- 공개 경로는 은행 계정에 404입니다.

#### 요청

```json
{
  "assets": [
    {
      "network": "BASE_SEPOLIA",
      "symbol": "USDC"
    },
    {
      "network": "BASE_SEPOLIA",
      "symbol": "KRWK"
    }
  ]
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `accountId` | `string` | Required | 계정 id — `acc_` + 26자(예 `acc_01k71t2ysefh6sn2sz5regrjtt`) — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `assets` | `array<object>` | Required | 조합 목록(1개 이상, 같은 조합이 두 번 있으면 한 번으로 봄) — 형식: 개수 ≥ 1 |
| `assets[].network` | `string` | Required | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `assets[].symbol` | `string` | Required | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |

뺄 (네트워크, 자산) 목록입니다. 본문은 필수이고 발급과 같은 꼴입니다.

#### 응답

200 이 계정에 남은 매핑마다 한 줄의 주소.

```json
{
  "data": {
    "accountId": "acc_01k71v4at0fh6sn2sz5regrjtt",
    "items": [
      {
        "network": "ETHEREUM_SEPOLIA",
        "symbol": "USDC",
        "address": "0x8b1e3d5f7a9c0e2b4d6f8a0c1e3b5d7f9a1c3e5b"
      },
      {
        "network": "SOLANA_DEVNET",
        "symbol": "USDC",
        "address": "zMQgwRjhKFKgNVsa6WczZGprt1ih8bHLMwohxAR2KiZ"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261208-0102"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `accountId` | `string` | 계정 id — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `items` | `array<object>` | 조합마다 한 줄의 주소(순서는 그 API 설명) |
| `items[].network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `items[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `items[].address` | `string` | 주소 |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문이 없음·빈 객체·`assets`가 없거나 빈 배열·칸 형식이 틀림 — 계정 확인보다 먼저, 아무것도 바꾸지 않습니다. 본문과 `Content-Type`이 둘 다 없으면 공통 규칙대로 415 |
| 404 | [`ACCOUNT_NOT_FOUND`](index.html#err-ACCOUNT_NOT_FOUND) | `null` | 경로의 은행 계정이 없음(형식이 틀린 id, 고객 계정의 id 포함) |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 송금 목록 — 상태·보류 사유·상태가 된 시각으로 거르기

`GET /admin/transactions?network=&status=&held=&holdReason=&heldBefore=&from=&to=&statusChangedBefore=&limit=&cursor=&order=` — 송금 목록 — 상태·보류 사유·상태가 된 시각으로 거르기

송금 운영 조회와 비상 정지입니다(경로 `/admin/`).

#### 설명

- 보류된 송금이나 오래 진행 중인 송금을 찾는 데 씁니다.
  - 예: 한 시간 넘게 블록에 안 들어간 송금 → `status=BROADCAST`, `statusChangedBefore`

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `network` | `string` | Required | 네트워크(필수) — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `status` | `string` | Optional | 조회 status — 쉼표로 여럿(`REQUESTED`·`BROADCAST`·`REPLACED`·`CONFIRMED`·`FINALIZED`·`FAILED`·`DROPPED`). 빼면 모두 |
| `held` | `string(enum)` | Optional | `true`면 보류된 송금만, `false`면 보류가 아닌 송금만. 빼면 모두 — 형식: 값 `true`, `false` |
| `holdReason` | `string` | Optional | 보류 사유(운영 문서의 사유, 문자열 그대로) — `held=true`일 때만 |
| `heldBefore` | `string(date-time)` | Optional | 이 시각보다 먼저 보류된 송금만(제외, ISO-8601 UTC) — `held=true`일 때만 |
| `from` | `string(date-time)` | Optional | `statusChangedAt`이 이 시각부터(포함, ISO-8601 UTC). `to`와 함께 |
| `to` | `string(date-time)` | Optional | `statusChangedAt`이 이 시각 전까지(제외, ISO-8601 UTC). `from`보다 뒤, 최대 31일 |
| `statusChangedBefore` | `string(date-time)` | Optional | 이 시각보다 먼저 지금 status가 된 송금만(제외, ISO-8601 UTC) |
| `limit` | `integer` | Optional | 한 페이지 개수 — 1~500, 기본 200. 범위 밖이면 400(`field = limit`) — 형식: 범위 1~500 |
| `cursor` | `string` | Optional | 앞 응답의 `nextCursor` 그대로 — 깨진 커서는 400(`field = cursor`) |
| `order` | `string(enum)` | Optional | 정렬 방향 — `asc`(기본)·`desc`. 정렬 키는 목록마다 정해져 있고 방향만 고릅니다. 커서는 방향에 묶입니다(다른 방향의 커서는 400) — 형식: 값 `asc`, `desc` |

- 보류는 `status`가 아니라 `held=true`로 고릅니다.

**기간**

- 끝나지 않은 status(`REQUESTED`·`BROADCAST`·`REPLACED`·`CONFIRMED`)만 고르거나 `held=true`면 기간 없이 부를 수 있습니다.
- 끝난 status(`FINALIZED`·`FAILED`·`DROPPED`)가 들어가면 `from`·`to`가 필요합니다(최대 31일). status를 고르지 않으면 모두 들어간 것으로 봅니다.
- 기간은 `statusChangedAt` 기준입니다.
- 조회 사이에 끝난 송금은 다음 조회의 끝나지 않은 목록에 나오지 않습니다. 보류였던 이력은 남지 않습니다.

**정렬·커서**

- 송금 id(`bcTxId`) 오름차순이 기본이고, `order=desc`면 내림차순입니다. 커서도 송금 id입니다.
- 커서는 훑어보기용입니다. 마지막 페이지에도 `nextCursor`를 줍니다. 커서로 이어 받으면 페이지 사이에 조회 조건에 새로 들어온 송금이 빠질 수 있습니다. 빠짐없이 보려면 같은 조건으로 처음부터 다시 조회합니다.
- 정렬: `bcTxId` 순. 커서는 이 페이지 마지막 항목의 (`bcTxId`) 다음부터 줍니다.

#### 응답

200 송금 목록.

- 한 줄은 요약입니다. 해시·시도는 없고, 자세한 것은 운영 송금 조회(`GET /admin/transactions/{bcTxId}`)로 봅니다.

예시 — 보류된 송금(`held=true`) — 체인 전파를 확인한 송금과 전파 여부를 모르는 송금 하나씩

```json
{
  "data": [
    {
      "bcTxId": "trf_01k7d8q2r4t6v8x0z2b4d6f8h0",
      "type": "WITHDRAWAL",
      "status": "BROADCAST",
      "holdReason": "MISSING_EVIDENCE",
      "heldAt": "2026-10-13T02:47:09.318Z",
      "internalState": "BROADCAST",
      "failureReason": null,
      "createdAt": "2026-10-13T02:41:55.027Z",
      "statusChangedAt": "2026-10-13T02:42:31.664Z",
      "externalTxId": "wd-20261013-0042",
      "tid": "tid-20261013-0042",
      "network": "ETHEREUM_SEPOLIA",
      "legs": [
        {
          "symbol": "USDC",
          "amount": "250",
          "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
          "to": "0x2b5ad5c4795c026514f8317c7a215e218dccd6cf",
          "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
          "fromPool": "BANK",
          "toAccountId": null,
          "toPool": null
        }
      ]
    },
    {
      "bcTxId": "trf_01k7e1a3c5e7g9j1k3n5q7s9w1",
      "type": "WITHDRAWAL",
      "status": "REQUESTED",
      "holdReason": "UNKNOWN_OUTCOME",
      "heldAt": "2026-10-14T08:05:12.903Z",
      "internalState": "REQUESTED",
      "failureReason": null,
      "createdAt": "2026-10-14T08:05:12.440Z",
      "statusChangedAt": "2026-10-14T08:05:12.440Z",
      "externalTxId": "wd-20261014-0007",
      "tid": "tid-20261014-0007",
      "network": "ETHEREUM_SEPOLIA",
      "legs": [
        {
          "symbol": "USDC",
          "amount": "12.75",
          "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
          "to": "0x8ba1f109551bd432803012645ac136ddd64dba72",
          "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
          "fromPool": "BANK",
          "toAccountId": null,
          "toPool": null
        }
      ]
    }
  ],
  "pagination": {
    "nextCursor": "MQpvcHMtdHJhbnNmZXJzfGFzY3xFVEhFUkVVTV9TRVBPTElBfHx8fHx8dHJ1ZXwKdHJmXzAxazdlMWEzYzVlN2c5ajFrM241cTdzOXcx",
    "hasMore": false
  },
  "meta": {
    "requestId": "req-20261020-0001"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `bcTxId` | `string` | BCM 송금 id(`trf_…`). 이벤트에도 같은 이름으로 실립니다 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `type` | `string(enum)` | 송금 종류 — 형식: 값 `WITHDRAWAL`, `INTERNAL_TRANSFER` |
| `status` | `string(enum)` | 송금 단계. 보류는 `status`를 바꾸지 않습니다 — `holdReason`·`heldAt`으로 봅니다. — 형식: 값 `REQUESTED`, `BROADCAST`, `REPLACED`, `CONFIRMED`, `FINALIZED`, `FAILED`, `DROPPED` |
| `holdReason` | `string \| null` | BCM 운영용 보류 사유(문자열)입니다. 값에 따라 처리를 나누지 마세요. 보류가 아니면 null입니다. |
| `heldAt` | `string(date-time) \| null` | 보류가 된 시각(BCM 기록 시각) — 보류가 아니면 null |
| `internalState` | `string` | BCM 안쪽 상태 — 운영 표시용(BCM이 어디서 멈췄는지 보기). DAW-CORE와 약속한 값이 아니라 값 목록이 바뀔 수 있습니다 — 모르는 값에 멈추지 않습니다 |
| `failureReason` | `string(enum) \| null` | `status` `FAILED`·`DROPPED`의 사유 분류(같은 `status` 이벤트의 `failureReason`과 같은 값). `DROPPED`는 늘 `DROPPED_BY_CHAIN`, `FAILED`는 그 밖의 값 또는 null(정하지 못함), 다른 status는 null — 형식: 값 `POLICY_REJECTED`, `POLICY_BLOCKED`, `DROPPED_BY_CHAIN`, `VENDOR_FAILED`, `INSUFFICIENT_FUNDS`, `ONCHAIN_REVERTED`, `null` · 스키마 설명: 실패 사유 분류(BCM이 정하는 벤더 중립 값, 표시·운영용 — 원장 동작은 바꾸지 않는다). `DROPPED_BY_CHAIN`은 `DROPPED`에, 나머지는 `FAILED`에 붙는다. 목록은 늘 수 있다 — 모르는 값은 "사유 미분류 실패"로 다룬다. • `POLICY_REJECTED`: 승인 정책에서 거절됐다. • `POLICY_BLOCKED`: 정책으로 차단됐다. • `DROPPED_BY_CHAIN`: 체인에 기록 없이 빠졌다 — 수수료를 올린 같은 nonce 거래로 교체(가속), 대기열 제거(낮은 가스·혼잡·시간 초과), 블록 전 노드 거절, 블록에 들어갔다가 재편성으로 빠지고 다시 들어가지 못함. `ONCHAIN_REVERTED`(블록 안에서 실행 실패)와 다르다. • `VENDOR_FAILED`: 벤더가 브로드캐스트 전에 실패로 끝냈다(위 분류에 들지 않음). • `INSUFFICIENT_FUNDS`: 잔액(수수료 포함)이 모자라 실패했다. • `ONCHAIN_REVERTED`: 체인에서 실행됐다가 되돌려졌다(자금은 나가지 않음 — 보낸 지갑 이력으로 대조). |
| `createdAt` | `string(date-time)` | 요청을 받은 시각 — BCM 기록 시각 |
| `statusChangedAt` | `string(date-time)` | 지금 상태가 된 시각 — BCM 기록 시각 |
| `externalTxId` | `string` | 송금 요청의 `externalTxId`(멱등 키) 그대로 |
| `tid` | `string` | 송금 요청의 `tid`(CORE의 거래 id) 그대로 |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `legs` | `array<object>` | 이동 목록 — 출금은 하나(받는 쪽 계정 칸 null), 내부 이동은 요청의 `legs` 차례 그대로. 칸은 이벤트 레그와 같다 — 형식: 개수 ≥ 1 |
| `legs[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `legs[].amount` | `string(decimal)` | 실제 값의 소수 문자열(끝자리 0·지수 없음 — `"1.50"` 요청도 `"1.5"`). 값으로 비교한다 — 형식: 패턴 `^(0\|[1-9][0-9]*)(\.[0-9]*[1-9])?$` |
| `legs[].from` | `string` | 보내는 주소(보내는 계정의 그 네트워크 주소) |
| `legs[].to` | `string` | 받는 주소 |
| `legs[].fromAccountId` | `string` | 보내는 BCM 계정 — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].fromPool` | `string(enum)` | 보내는 계정의 풀. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `legs[].toAccountId` | `string \| null` | 받는 BCM 계정 — 출금은 null — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].toPool` | `string(enum) \| null` | 받는 계정의 풀 — 출금은 null — 형식: 값 `CUSTOMER`, `BANK`, `null` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |

**값에 따른 조건**(스키마 allOf)

- `type` = `WITHDRAWAL`: `legs` 개수 ≤ 1; `legs[].toAccountId` null; `legs[].toPool` null
- `type` = `INTERNAL_TRANSFER`: `legs` 개수 ≤ 10; `legs[].toAccountId` 타입 string; `legs[].toPool` 타입 string

`status` 전체

송금은 출금과 내부 이동입니다.

| `status` | 뜻 | 오는 종류 | 다음에 올 수 있는 것 |
|---|---|---|---|
| `REQUESTED` | 접수함(BCM이 아직 체인에 나간 것을 확인하기 전 — 조회에만, 이벤트로는 오지 않음) | 송금(조회) | `BROADCAST`, `FAILED` |
| `BROADCAST` | 체인에 나갔고 거래 해시가 생김 | 송금 | `REPLACED`, `CONFIRMED`, `FAILED`, `DROPPED` |
| `REPLACED` | 가속으로 새 거래로 바뀜. `txHash`는 새 해시 | 송금 | `CONFIRMED`, `FAILED`, `DROPPED` |
| `CONFIRMED` | 블록에 들어감(아직 확정 전) | 송금 | `FINALIZED`, `FAILED`, `DROPPED` |
| `FINALIZED` | 확정. 돈이 옮겨짐 | 송금 | 끝 |
| `FAILED` | 실패. 돈은 나가지 않음. 사유는 `failureReason` | 송금 | 끝 |
| `DROPPED` | 체인에서 빠짐. 돈은 나가지 않음 | 송금 | 끝 |

- 송금: (조회는 `REQUESTED`부터) `BROADCAST` → (`REPLACED`) → `CONFIRMED` → `FINALIZED`. 어느 단계에서든 `FAILED`나 `DROPPED`로 끝날 수 있습니다(체인에 나가기 전 실패는 첫 이벤트가 `FAILED`).
- 조회는 지금 값이라 이벤트보다 먼저 바뀔 수 있고, 중간 단계를 건너뛸 수 있습니다.

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 쿼리 형식 — `network` 빠짐·카탈로그 밖, 상태·보류 조건, 기간, `limit`·`order`·`cursor` |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 운영 송금 조회 — 시도 포함

`GET /admin/transactions/{bcTxId}` — 운영 송금 조회 — 시도 포함

송금 운영 설명은 [송금 목록 — 상태·보류 사유·상태가 된 시각으로 거르기](index.html#op-listOpsTransfers) 머리에 있습니다.

#### 설명

- 운영 조회에는 보류 사유·시각과 벤더 제출 시도(`attempts`)가 포함됩니다.

#### 요청

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `bcTxId` | `string` | Required | 송금 id — `trf_` + 26자(송금 응답의 `bcTxId`) — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |

#### 응답

200 그 송금과 시도.

```json
{
  "data": {
    "bcTxId": "trf_01k7f2c4e6g8j0k2m4n6q8s0t2",
    "type": "WITHDRAWAL",
    "status": "REPLACED",
    "holdReason": null,
    "heldAt": null,
    "failureReason": null,
    "createdAt": "2026-10-16T16:20:03.418Z",
    "statusChangedAt": "2026-10-16T16:37:38.302Z",
    "externalTxId": "wd-20261016-0031",
    "tid": "tid-20261016-0031",
    "network": "ETHEREUM_SEPOLIA",
    "legs": [
      {
        "symbol": "USDC",
        "amount": "0.01",
        "from": "0x5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a5a",
        "to": "0x8ba1f109551bd432803012645ac136ddd64dba72",
        "fromAccountId": "acc_01k71v3zt0fh6sn2sz5regrjtt",
        "fromPool": "BANK",
        "toAccountId": null,
        "toPool": null
      }
    ],
    "txHash": "0x3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f",
    "replacedTxHashes": [
      "0x1b3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d"
    ],
    "attempts": [
      {
        "attemptNo": 1,
        "kind": "SUBMIT",
        "entityKind": "TRANSACTION",
        "vendorStatus": "CONFIRMING",
        "txHash": "0x1b3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d",
        "failureReason": null,
        "vendorReason": null,
        "policyDecision": null
      },
      {
        "attemptNo": 2,
        "kind": "SPEED_UP",
        "entityKind": "TRANSACTION",
        "vendorStatus": "CONFIRMING",
        "txHash": "0x3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f",
        "failureReason": null,
        "vendorReason": null,
        "policyDecision": null
      }
    ]
  },
  "meta": {
    "requestId": "req-20261016-0212"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `bcTxId` | `string` | BCM 송금 id(`trf_…`). 이벤트에도 같은 이름으로 실립니다 — 형식: 패턴 `^trf_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `type` | `string(enum)` | 송금 종류 — 형식: 값 `WITHDRAWAL`, `INTERNAL_TRANSFER` |
| `status` | `string(enum)` | 송금 단계. 보류는 `status`를 바꾸지 않습니다 — `holdReason`·`heldAt`으로 봅니다. — 형식: 값 `REQUESTED`, `BROADCAST`, `REPLACED`, `CONFIRMED`, `FINALIZED`, `FAILED`, `DROPPED` |
| `holdReason` | `string \| null` | BCM 운영용 보류 사유(문자열)입니다. 값에 따라 처리를 나누지 마세요. 보류가 아니면 null입니다. |
| `heldAt` | `string(date-time) \| null` | 보류가 된 시각(BCM 기록 시각) — 보류가 아니면 null |
| `failureReason` | `string(enum) \| null` | `status` `FAILED`·`DROPPED`의 사유 분류(같은 `status` 이벤트의 `failureReason`과 같은 값). `DROPPED`는 늘 `DROPPED_BY_CHAIN`, `FAILED`는 그 밖의 값 또는 null(정하지 못함), 다른 status는 null — 형식: 값 `POLICY_REJECTED`, `POLICY_BLOCKED`, `DROPPED_BY_CHAIN`, `VENDOR_FAILED`, `INSUFFICIENT_FUNDS`, `ONCHAIN_REVERTED`, `null` · 스키마 설명: 실패 사유 분류(BCM이 정하는 벤더 중립 값, 표시·운영용 — 원장 동작은 바꾸지 않는다). `DROPPED_BY_CHAIN`은 `DROPPED`에, 나머지는 `FAILED`에 붙는다. 목록은 늘 수 있다 — 모르는 값은 "사유 미분류 실패"로 다룬다. • `POLICY_REJECTED`: 승인 정책에서 거절됐다. • `POLICY_BLOCKED`: 정책으로 차단됐다. • `DROPPED_BY_CHAIN`: 체인에 기록 없이 빠졌다 — 수수료를 올린 같은 nonce 거래로 교체(가속), 대기열 제거(낮은 가스·혼잡·시간 초과), 블록 전 노드 거절, 블록에 들어갔다가 재편성으로 빠지고 다시 들어가지 못함. `ONCHAIN_REVERTED`(블록 안에서 실행 실패)와 다르다. • `VENDOR_FAILED`: 벤더가 브로드캐스트 전에 실패로 끝냈다(위 분류에 들지 않음). • `INSUFFICIENT_FUNDS`: 잔액(수수료 포함)이 모자라 실패했다. • `ONCHAIN_REVERTED`: 체인에서 실행됐다가 되돌려졌다(자금은 나가지 않음 — 보낸 지갑 이력으로 대조). |
| `createdAt` | `string(date-time)` | 요청을 받은 시각 — BCM 기록 시각 |
| `statusChangedAt` | `string(date-time)` | 조회 `status`가 지금 값이 된 시각 — BCM 기록 시각(벤더 시각이 아님). `REQUESTED`면 요청을 받은 시각이고, 보류가 되어도 바뀌지 않습니다(보류 시각은 `heldAt`). |
| `externalTxId` | `string` | 송금 요청의 `externalTxId`(멱등 키) 그대로 |
| `tid` | `string` | 송금 요청의 `tid`(CORE의 거래 id) 그대로 |
| `network` | `string` | 네트워크 — 형식: 패턴 `^[A-Z][A-Z0-9_]{1,63}$` · 스키마 설명: 네트워크 코드 — 테스트넷 `ETHEREUM_SEPOLIA`·`BASE_SEPOLIA`·`SOLANA_DEVNET`, 메인넷 `ETHEREUM`·`BASE`·`SOLANA` |
| `legs` | `array<object>` | 이동 목록 — 출금은 하나(받는 쪽 계정 칸 null), 내부 이동은 요청의 `legs` 차례 그대로. 칸은 이벤트 레그와 같다 — 형식: 개수 ≥ 1 |
| `legs[].symbol` | `string` | 자산 기호 — 형식: 패턴 `^[A-Z][A-Z0-9]{1,15}$` |
| `legs[].amount` | `string(decimal)` | 실제 값의 소수 문자열(끝자리 0·지수 없음 — `"1.50"` 요청도 `"1.5"`). 값으로 비교한다 — 형식: 패턴 `^(0\|[1-9][0-9]*)(\.[0-9]*[1-9])?$` |
| `legs[].from` | `string` | 보내는 주소(보내는 계정의 그 네트워크 주소) |
| `legs[].to` | `string` | 받는 주소 |
| `legs[].fromAccountId` | `string` | 보내는 BCM 계정 — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].fromPool` | `string(enum)` | 보내는 계정의 풀. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). — 형식: 값 `CUSTOMER`, `BANK` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `legs[].toAccountId` | `string \| null` | 받는 BCM 계정 — 출금은 null — 형식: 패턴 `^acc_[0-7][0-9a-hjkmnp-tv-z]{25}$` |
| `legs[].toPool` | `string(enum) \| null` | 받는 계정의 풀 — 출금은 null — 형식: 값 `CUSTOMER`, `BANK`, `null` · 스키마 설명: 풀 — 주소를 발급한 계정의 용도에서 정해진다(이벤트 레그의 `fromPool`·`toPool`과 같은 값). 늘지 않는 값이다. `pool`은 고객 돈(`CUSTOMER`)과 은행 돈(`BANK`)을 나누는 계정 분류입니다. 출금 주소 묶음인 '출금 Pool'과는 다릅니다(출금 Pool의 계정은 `pool`이 `BANK`). |
| `txHash` | `string \| null` | 지금의 거래 hash(아직 없으면 null) |
| `replacedTxHashes` | `array<string>` | 가속으로 대체된 해시. 많아야 하나이고, 없으면 빈 배열입니다. |
| `attempts` | `array<object>` | 벤더에 보낸 시도 — 가속 전에는 규칙상 하나(원 제출), 가속하면 둘(원 제출·가속) |
| `attempts[].attemptNo` | `integer` | 시도 번호(1부터 — 2는 가속) — 형식: 범위 ≥ 1 |
| `attempts[].kind` | `string(enum)` | `SUBMIT`(원 송금) · `SPEED_UP`(가속) — 형식: 값 `SUBMIT`, `SPEED_UP` |
| `attempts[].entityKind` | `string(enum)` | 벤더 엔티티 모양 — `TRANSACTION`(벤더 요청 키로 만든 거래 — 제출·가속) · `TRANSFER`(벤더가 체인 거래를 대신 만드는 전송 — 제출만) · `TRANSFER_REPLACEMENT`(전송에 매달린 대체 거래 — 가속만). 벤더 이름이 아니라 모양이다 — 형식: 값 `TRANSACTION`, `TRANSFER`, `TRANSFER_REPLACEMENT` |
| `attempts[].vendorStatus` | `string \| null` | 마지막으로 본 벤더 상태(벤더 값 그대로) |
| `attempts[].txHash` | `string \| null` | 그 시도의 거래 hash(아직 없으면 null) |
| `attempts[].failureReason` | `string(enum) \| null` | 그 시도의 실패 사유 분류(실패로 읽힌 시도만, 정하지 못하면 null) — 표시용 — 형식: 값 `POLICY_REJECTED`, `POLICY_BLOCKED`, `DROPPED_BY_CHAIN`, `VENDOR_FAILED`, `INSUFFICIENT_FUNDS`, `ONCHAIN_REVERTED`, `null` · 스키마 설명: 실패 사유 분류(BCM이 정하는 벤더 중립 값, 표시·운영용 — 원장 동작은 바꾸지 않는다). `DROPPED_BY_CHAIN`은 `DROPPED`에, 나머지는 `FAILED`에 붙는다. 목록은 늘 수 있다 — 모르는 값은 "사유 미분류 실패"로 다룬다. • `POLICY_REJECTED`: 승인 정책에서 거절됐다. • `POLICY_BLOCKED`: 정책으로 차단됐다. • `DROPPED_BY_CHAIN`: 체인에 기록 없이 빠졌다 — 수수료를 올린 같은 nonce 거래로 교체(가속), 대기열 제거(낮은 가스·혼잡·시간 초과), 블록 전 노드 거절, 블록에 들어갔다가 재편성으로 빠지고 다시 들어가지 못함. `ONCHAIN_REVERTED`(블록 안에서 실행 실패)와 다르다. • `VENDOR_FAILED`: 벤더가 브로드캐스트 전에 실패로 끝냈다(위 분류에 들지 않음). • `INSUFFICIENT_FUNDS`: 잔액(수수료 포함)이 모자라 실패했다. • `ONCHAIN_REVERTED`: 체인에서 실행됐다가 되돌려졌다(자금은 나가지 않음 — 보낸 지갑 이력으로 대조). |
| `attempts[].vendorReason` | `string \| null` | 벤더 실패 문구를 정제한 표시용 문구(원문이 아님, 최대 256자, 없으면 null) — 판정에 쓰지 않는다 — 형식: 길이 ≤ 256 |
| `attempts[].policyDecision` | `object \| null` | 승인 정책에서 거절된 시도의 결정 상세 — 승인 id(`approvalId`)·결정 값(`decision`)·결정 시각(`decidedAt`). 정하지 못하면 null. 결정한 사람은 싣지 않는다 |
| `attempts[].policyDecision.approvalId` | `string` | 벤더 승인 요청 id |
| `attempts[].policyDecision.decision` | `string` | 결정 값(지금은 `Denied`) |
| `attempts[].policyDecision.decidedAt` | `string(date-time)` | 결정 시각(UTC ISO-8601) |

**값에 따른 조건**(스키마 allOf)

- `type` = `WITHDRAWAL`: `legs` 개수 ≤ 1; `legs[].toAccountId` null; `legs[].toPool` null
- `type` = `INTERNAL_TRANSFER`: `legs` 개수 ≤ 10; `legs[].toAccountId` 타입 string; `legs[].toPool` 타입 string

`status` 전체

송금은 출금과 내부 이동입니다.

| `status` | 뜻 | 오는 종류 | 다음에 올 수 있는 것 |
|---|---|---|---|
| `REQUESTED` | 접수함(BCM이 아직 체인에 나간 것을 확인하기 전 — 조회에만, 이벤트로는 오지 않음) | 송금(조회) | `BROADCAST`, `FAILED` |
| `BROADCAST` | 체인에 나갔고 거래 해시가 생김 | 송금 | `REPLACED`, `CONFIRMED`, `FAILED`, `DROPPED` |
| `REPLACED` | 가속으로 새 거래로 바뀜. `txHash`는 새 해시 | 송금 | `CONFIRMED`, `FAILED`, `DROPPED` |
| `CONFIRMED` | 블록에 들어감(아직 확정 전) | 송금 | `FINALIZED`, `FAILED`, `DROPPED` |
| `FINALIZED` | 확정. 돈이 옮겨짐 | 송금 | 끝 |
| `FAILED` | 실패. 돈은 나가지 않음. 사유는 `failureReason` | 송금 | 끝 |
| `DROPPED` | 체인에서 빠짐. 돈은 나가지 않음 | 송금 | 끝 |

- 송금: (조회는 `REQUESTED`부터) `BROADCAST` → (`REPLACED`) → `CONFIRMED` → `FINALIZED`. 어느 단계에서든 `FAILED`나 `DROPPED`로 끝날 수 있습니다(체인에 나가기 전 실패는 첫 이벤트가 `FAILED`).
- 조회는 지금 값이라 이벤트보다 먼저 바뀔 수 있고, 중간 단계를 건너뛸 수 있습니다.

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 404 | [`NOT_FOUND`](index.html#err-NOT_FOUND) | `resource = TRANSFER` | 송금이 없음(형식이 틀린 `bcTxId` 포함) |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 송금 비상 정지 상태

`GET /admin/transfer-halt` — 송금 비상 정지 상태

송금 운영 설명은 [송금 목록 — 상태·보류 사유·상태가 된 시각으로 거르기](index.html#op-listOpsTransfers) 머리에 있습니다.

#### 설명

- 정지를 켜고 끌 때 보낼 `version`을 여기서 읽습니다.
- 처음 상태는 `halted` false입니다.

#### 요청

요청 칸 없음

#### 응답

200 지금 상태.

```json
{
  "data": {
    "halted": true,
    "version": 4,
    "lastChange": {
      "version": 4,
      "halted": true,
      "operator": "ops-01",
      "reason": "벤더 장애 공지 — 송금 중지",
      "changedAt": "2026-10-15T01:02:03.123Z"
    },
    "history": [
      {
        "version": 4,
        "halted": true,
        "operator": "ops-01",
        "reason": "벤더 장애 공지 — 송금 중지",
        "changedAt": "2026-10-15T01:02:03.123Z"
      },
      {
        "version": 3,
        "halted": false,
        "operator": "ops-02",
        "reason": "벤더 점검 끝 — 송금 다시",
        "changedAt": "2026-10-14T09:40:12.551Z"
      },
      {
        "version": 2,
        "halted": true,
        "operator": "ops-02",
        "reason": "벤더 정기 점검 — 송금 중지",
        "changedAt": "2026-10-14T08:00:05.874Z"
      }
    ]
  },
  "meta": {
    "requestId": "req-20261015-0001"
  }
}
```

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `halted` | `boolean` | 송금 비상 정지 중인가 |
| `version` | `integer(int64)` | 지금 버전 — 처음 1, 바꿀 때마다 1씩 는다 — 형식: 범위 ≥ 1 |
| `lastChange` | `object \| null` | 마지막 변경 — 처음 상태(버전 1)는 null |
| `lastChange.version` | `integer(int64)` | 바뀐 뒤의 버전 — 형식: 범위 ≥ 2 |
| `lastChange.halted` | `boolean` | 바뀐 뒤의 값 |
| `lastChange.operator` | `string` | 바꾼 운영자 |
| `lastChange.reason` | `string` | 사유 |
| `lastChange.changedAt` | `string(date-time)` | 바뀐 시각 |
| `history` | `array<object>` | 최근 변경부터 20개 |
| `history[].version` | `integer(int64)` | 바뀐 뒤의 버전 — 형식: 범위 ≥ 2 |
| `history[].halted` | `boolean` | 바뀐 뒤의 값 |
| `history[].operator` | `string` | 바꾼 운영자 |
| `history[].reason` | `string` | 사유 |
| `history[].changedAt` | `string(date-time)` | 바뀐 시각 |

#### 오류

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.

### 송금 비상 정지 켜기·끄기

`POST /admin/transfer-halt` — 송금 비상 정지 켜기·끄기

송금 운영 설명은 [송금 목록 — 상태·보류 사유·상태가 된 시각으로 거르기](index.html#op-listOpsTransfers) 머리에 있습니다.

#### 설명

- 켜면(`halted` true)
  - 새 송금 요청은 503 `TRANSFERS_HALTED`입니다. 접수하지 않습니다.
  - 송금을 새로 보내기 시작하지 않습니다(출금·내부 이동 모두).
  - 이미 보내기 시작한 송금의 진행·확인·이벤트와 입금은 그대로 이어집니다.
- 정지 전에 BCM이 보내기 시작한 송금은 벤더에 아직 요청하지 않았거나 체인에 나가지 않았어도(`REQUESTED`여도) 정지 뒤에 나갈 수 있습니다.
- 접수만 되고 보내기 시작하지 않은 송금(`REQUESTED`)은 정지가 풀리면 이어서 보냅니다.
- 이미 그 값이면 바꾸지 않고 지금 상태를 돌려줍니다(200).
- `halted` 값이 바뀔 때만 `operator`·`reason`을 이력에 남깁니다.

#### 요청

```json
{
  "halted": true,
  "operator": "ops-01",
  "reason": "벤더 장애 공지 — 송금 중지",
  "version": 1
}
```

| 요청 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `halted` | `boolean` | Required | 정지(true)·풀기(false) |
| `operator` | `string` | Required | 바꾼 운영자(ASCII 공백과 U+0000 없는 1~64자) — 형식: 금지 패턴 `[ \t\n\x0B\f\r\x00]` · 길이 1~64 |
| `reason` | `string` | Required | 사유(U+0000 없는 1~500자) — 형식: 금지 패턴 `\x00` · 길이 1~500 |
| `version` | `integer(int64)` | Required | GET으로 받은 지금 버전 |

#### 응답

200 바꾼 뒤(또는 이미 그 값인) 지금 상태.

| 응답 필드 | 타입 | 설명 |
|---|---|---|
| `halted` | `boolean` | 송금 비상 정지 중인가 |
| `version` | `integer(int64)` | 지금 버전 — 처음 1, 바꿀 때마다 1씩 는다 — 형식: 범위 ≥ 1 |
| `lastChange` | `object \| null` | 마지막 변경 — 처음 상태(버전 1)는 null |
| `lastChange.version` | `integer(int64)` | 바뀐 뒤의 버전 — 형식: 범위 ≥ 2 |
| `lastChange.halted` | `boolean` | 바뀐 뒤의 값 |
| `lastChange.operator` | `string` | 바꾼 운영자 |
| `lastChange.reason` | `string` | 사유 |
| `lastChange.changedAt` | `string(date-time)` | 바뀐 시각 |
| `history` | `array<object>` | 최근 변경부터 20개 |
| `history[].version` | `integer(int64)` | 바뀐 뒤의 버전 — 형식: 범위 ≥ 2 |
| `history[].halted` | `boolean` | 바뀐 뒤의 값 |
| `history[].operator` | `string` | 바꾼 운영자 |
| `history[].reason` | `string` | 사유 |
| `history[].changedAt` | `string(date-time)` | 바뀐 시각 |

#### 오류

| HTTP | code | details | 언제 |
|---|---|---|---|
| 400 | [`VALIDATION_FAILED`](index.html#err-VALIDATION_FAILED) | `[{field, reason}]` | 본문 형식 — `operator`·`reason`·`version`(1 이상) |
| 409 | [`CONFLICT`](index.html#err-CONFLICT) | `reason = HALT_VERSION_CHANGED` | `version`이 지금 버전과 다름 — 바꾸지 않습니다 |

공통 오류(`X-Request-Id` 형식 400·415·500 등)는 [오류 코드](index.html#api-errors) 페이지에 있습니다.
