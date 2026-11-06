> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 인증

> Ed25519 요청 서명 프로토콜

## SDK 사용 시

노드월렛 Java SDK는 인증을 **자동으로 처리**합니다. 별도 구현이 필요 없습니다:

```java theme={null}
// SDK가 내부적으로 처리하는 항목:
// 1. 정규 메시지 구성
// 2. SHA-256 본문 해시 계산
// 3. PKCS#11 HSM을 통한 Ed25519 서명
// 4. 인증 헤더 자동 첨부

var wallet = client.wallets().create(
    new CreateWalletRequest("hot-wallet", Chain.SOLANA));
// → 서명이 자동으로 생성되어 요청에 포함됩니다
```

아래는 서명 프로토콜의 내부 동작 방식입니다. 디버깅이나 프로토콜 이해가 필요한 경우 참고하세요.

***

## 필수 헤더

모든 API 요청에 다음 3개의 헤더를 포함해야 합니다:

| 헤더 | 설명 | 예시 |
| - | - | - |
| `x-nw-operator-id` | 운영자 UUID | `feb25b82-d7d5-d222-d88d-fa80b2de7c1c` |
| `x-nw-timestamp` | UTC 시간 (ISO 8601) | `2026-04-05T12:00:00Z` |
| `x-nw-signature` | Hex 인코딩된 Ed25519 서명 (128자) | `4715def4...ecc206` |

## 정규 메시지 형식 (Canonical Message)

서명 대상 메시지는 다음 5개 필드를 줄바꿈(`\n`)으로 연결한 문자열입니다:

```
{operator_id}\n{METHOD}\n{path_and_query}\n{timestamp}\n{body_sha256_hex}
```

### 필드 상세

| 필드 | 설명 |
| - | - |
| `operator_id` | 운영자 UUID (소문자 하이픈 형식) |
| `METHOD` | HTTP 메서드 (대문자: `GET`, `POST`, `PUT`, `DELETE`) |
| `path_and_query` | 전체 경로 + 쿼리 스트링 (예: `/v1/wallets?status=ACTIVE`) |
| `timestamp` | `x-nw-timestamp` 헤더와 동일한 값 |
| `body_sha256_hex` | 요청 본문의 SHA-256 해시 (소문자 hex, 빈 본문 = 빈 바이트 해시) |

### 빈 본문 해시

GET/DELETE 등 본문이 없는 요청의 경우:

```
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
```

## 서명 과정

1. 정규 메시지 문자열을 UTF-8 바이트로 변환
2. Ed25519 개인키로 서명 (RFC 8032, 내부적으로 SHA-512 해싱 수행)
3. 64바이트 서명을 hex 인코딩 (128자)
4. `x-nw-signature` 헤더에 첨부

> [!WARNING]
>
> 서버는 `verify_strict()`를 사용합니다.
> 비정규(non-canonical) 서명, small-order R 포인트, S >= L 값은 모두 거부됩니다.
> 표준 RFC 8032 구현체는 호환됩니다.

## 타임스탬프 제약

* **최대 과거**: 60초 — 60초 이상 된 요청은 거부
* **최대 미래**: 5초 — 5초 이상 미래인 요청은 거부

## curl을 이용한 디버깅

```bash theme={null}
OPERATOR_ID="feb25b82-d7d5-d222-d88d-fa80b2de7c1c"
TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
BODY='{}'
BODY_HASH=$(echo -n "$BODY" | sha256sum | cut -d' ' -f1)

CANONICAL=$(printf '%s\n%s\n%s\n%s\n%s' \
  "$OPERATOR_ID" "POST" "/v1/wallets" "$TIMESTAMP" "$BODY_HASH")

# Ed25519 서명 (openssl 사용)
SIGNATURE=$(echo -n "$CANONICAL" | openssl pkeyutl -sign -inkey key.pem -rawin | xxd -p -c128)

curl -X POST http://localhost:8090/v1/wallets \
  -H "Content-Type: application/json" \
  -H "x-nw-operator-id: $OPERATOR_ID" \
  -H "x-nw-timestamp: $TIMESTAMP" \
  -H "x-nw-signature: $SIGNATURE" \
  -d "$BODY"
```


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.