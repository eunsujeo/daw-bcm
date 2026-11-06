> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 데모 데이터

> 개발 환경용 운영자 키, 토큰, 에어드롭 설정

## 데모 운영자 키페어

Dev 이미지에는 다음 키페어가 내장되어 있습니다:

| 항목 | 값 |
| - | - |
| Operator ID | `feb25b82-d7d5-d222-d88d-fa80b2de7c1c` |
| 공개키 (hex) | `b0edd415824627f3bbb3c0e840da6595cd1bfcd9031cf2d2904d89f4a518b68b` |
| 개인키 시드 (hex) | `71e53b24c309f9e13b118b4564dc64e57c91ef4a023b0cc5a39604703fd56117` |

> [!WARNING]
>
> 이 키페어는 공개된 개발용 키입니다. 절대로 운영 환경에서 사용하지 마세요.

## ADMIN\_KEYS 부트스트랩

첫 배포 시 `ADMIN_KEYS` 환경변수로 초기 운영자를 등록합니다:

```bash theme={null}
ADMIN_KEYS='{"dev-admin":"b0edd415824627f3bbb3c0e840da6595cd1bfcd9031cf2d2904d89f4a518b68b"}'
```

DB에 운영자가 등록되면 이 환경변수는 무시됩니다.

## 토큰 등록

기본으로 SOL(네이티브)만 활성화되어 있습니다. SPL 토큰을 추가합니다:

```bash theme={null}
# USDC 추가 (데브넷 민트 주소)
just curl POST /admin/tokens '{
  "symbol": "USDC",
  "mint_address": "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU",
  "name": "USD Coin",
  "decimals": 6,
  "program_id": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
}'

# 등록된 토큰 확인
just curl GET /supported_tokens
```

## 솔라나 에어드롭

Dev 환경의 테스트 밸리데이터에서 SOL을 에어드롭합니다:

```bash theme={null}
# 지갑 생성 후 입금 주소 확인
just curl POST /wallets '{"label":"test","chain":"solana"}'
# → deposit_address: "7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgHkv"

# 에어드롭 (테스트 밸리데이터에서만 동작)
solana airdrop 10 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgHkv --url http://localhost:8899

# 잔액 확인
just curl GET /wallets/{wallet_id}/balance
```

## 추가 운영자 등록

```bash theme={null}
# 새 운영자 생성 (Operator 역할)
just curl POST /admin/operators '{
  "name": "test-operator",
  "signing_pubkey": "새-공개키-hex",
  "role": "OPERATOR"
}'
```

역할:

* `VIEWER` — 조회만 가능
* `OPERATOR` — 이체, 입금 스윕 가능
* `ADMIN` — 출금 승인, 운영자 관리 가능


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.