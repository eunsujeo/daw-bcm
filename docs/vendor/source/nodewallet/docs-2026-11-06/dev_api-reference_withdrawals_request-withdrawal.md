> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 외부 주소로의 출금 요청

> 지갑 잔액을 검증하고 출금을 생성한 뒤, 출금 정책으로 평가한다.
자동 승인된 출금은 즉시 진행되고, 그렇지 않은 출금은 승인 엔드포인트를
통해 수동 승인을 받아야 한다.



## OpenAPI

````yaml POST /v1/withdrawals
openapi: 3.1.0
info:
  title: 노드월렛 API
  description: |-
    한국 금융기관을 위한 온프레미스 지갑 인프라.

    ## 인증

    모든 요청은 Ed25519 키페어로 서명해야 한다. 다음 세 가지 헤더를 포함한다:

    | 헤더 | 설명 |
    |------|------|
    | `x-nw-operator-id` | 운영자 UUID (등록 시 발급) |
    | `x-nw-timestamp` | ISO 8601 UTC 현재 시각 (예: `2026-04-05T12:00:00Z`) |
    | `x-nw-signature` | Hex 인코딩된 Ed25519 서명 (128자) |

    ### 정규 메시지 포맷

    아래 형식의 개행 구분 문자열에 서명한다:

    ```
    {operator_id}\n{METHOD}\n{path_and_query}\n{timestamp}\n{sha256_hex_of_body}
    ```

    - `operator_id`: 운영자 UUID
    - `METHOD`: 대문자 HTTP 메서드 (GET, POST 등)
    - `path_and_query`: 쿼리 스트링을 포함한 전체 요청 경로 (예: `/v1/wallets?limit=10`)
    - `timestamp`: `x-nw-timestamp` 헤더와 동일한 값
    - `sha256_hex_of_body`: 요청 본문의 SHA-256 hex 다이제스트 (빈 본문은 빈 문자열의 해시)

    ### 제약

    - **타임스탬프 윈도우**: 60초 이상 과거이거나 5초 이상 미래인 요청은 거부된다.
    - **서명**: Ed25519 strict 검증을 사용하므로 변조된(malleated) 서명은 거부된다.

    ### 시작하기

    1. Ed25519 키페어를 생성한다.
    2. 관리자로부터 운영자 계정을 발급받아 등록한다.
    3. 모든 요청을 비공개 키로 서명한다.
    4. 매 요청마다 위 세 개의 `x-nw-*` 헤더를 포함시킨다.
  license:
    name: ''
  version: 1.0.0
servers:
  - url: http://localhost:8080
    description: 로컬 개발
  - url: https://api.nodewallet.example.com
    description: 온프레미스 운영 (고객 호스팅)
security: []
tags:
  - name: 지갑
    description: 지갑 생성·조회·잔액
  - name: 입금
    description: 온체인 입금 조회
  - name: 스윕
    description: 사용자 지갑에서 집중 지갑으로의 스윕 권한 위임 및 배치 조회
  - name: 내부 이체
    description: 지갑 간 내부 이체
  - name: 출금
    description: 외부 주소로의 온체인 출금
  - name: 원시 트랜잭션 (unsafe)
    description: SDK가 직접 작성한 원시 Solana 트랜잭션 서명·브로드캐스트
  - name: 테넌트
    description: 테넌트 단일 집중 지갑·가스대납 지갑 및 지원 토큰 조회
paths:
  /v1/withdrawals:
    post:
      tags:
        - 출금
      summary: 외부 주소로의 출금을 생성한다.
      description: |-
        지갑 잔액을 검증하고 출금을 생성한 뒤, 출금 정책으로 평가한다.
        자동 승인된 출금은 즉시 진행되고, 그렇지 않은 출금은 승인 엔드포인트를
        통해 수동 승인을 받아야 한다.
      operationId: request_withdrawal
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/WithdrawalRequest'
        required: true
      responses:
        '200':
          description: 출금이 생성됨
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/WithdrawalDetail'
        '400':
          description: 잘못된 요청
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                insufficient_balance:
                  value:
                    details:
                      available: 100
                      requested: 12345
                    error_code: INSUFFICIENT_BALANCE
                    message: 'insufficient balance: available 100, requested 12345'
                    request_id: 019577a0-0000-7000-8000-000000000000
                    status: 400
                invalid_amount:
                  value:
                    error_code: INVALID_AMOUNT
                    message: amount must be positive
                    request_id: 019577a0-0000-7000-8000-000000000000
                    status: 400
                policy_denied:
                  value:
                    error_code: POLICY_DENIED
                    message: transaction denied by policy
                    request_id: 019577a0-0000-7000-8000-000000000000
                    status: 400
                unsupported_token:
                  value:
                    error_code: UNSUPPORTED_TOKEN
                    message: 'unsupported token: FAKE'
                    request_id: 019577a0-0000-7000-8000-000000000000
                    status: 400
        '401':
          description: 서명 누락 또는 무효
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: AUTH_MISSING
                message: 'missing required header: x-nw-signature'
                request_id: 019577a0-0000-7000-8000-000000000000
                status: 401
        '403':
          description: 권한 없음
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: ACCOUNT_FROZEN
                message: account is frozen
                request_id: 019577a0-0000-7000-8000-000000000000
                status: 403
        '404':
          description: 지갑을 찾을 수 없음
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: WALLET_NOT_FOUND
                message: wallet not found
                request_id: 019577a0-0000-7000-8000-000000000000
                status: 404
        '409':
          description: 중복 출금
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: DUPLICATE_WITHDRAWAL
                message: duplicate withdrawal
                request_id: 019577a0-0000-7000-8000-000000000000
                status: 409
        '502':
          description: 업스트림 서비스 오류
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: UPSTREAM_ERROR
                message: internal service error
                request_id: 019577a0-0000-7000-8000-000000000000
                status: 502
      security:
        - operator_signature: []
        - operator_id: []
        - timestamp: []
components:
  schemas:
    WithdrawalRequest:
      type: object
      required:
        - asset_wallet_id
        - destination
        - amount
        - reference_id
        - nonce_hex
        - timestamp
        - initiator_cbor_signature
        - operator_initiator_cbor_signature
      properties:
        amount:
          type: integer
          format: int64
          description: >-
            Withdrawal amount in the chain's smallest unit (lamports on Solana,
            wei on

            EVM). On an EVM instance this `i64` is widened to the
            `NUMERIC(78,0)` wei

            ledger amount losslessly (see `LedgerKind::request_withdrawal`).


            DEFERRED LIMITATION (`> i64::MAX` wei): a native-ETH withdrawal
            larger than

            `i64::MAX` wei (≈ 9.2 ETH) cannot be SUBMITTED via this surface
            today — the

            field is an `i64`, so the amount is not even expressible. A wei-safe

            request field (`amount: String`) plus threading
            `EvaluateRequest.amount_wei`

            through this request route is a tracked follow-up. The processor /
            confirm

            path is already wei-safe (#204); only the request-SUBMIT field is

            `i64`-bounded. In-range withdrawals (the normal Sepolia/testnet
            case) are

            fully supported.
        asset_wallet_id:
          type: string
          format: uuid
        destination:
          type: string
          description: >-
            Destination on-chain address. Plain `String` (not a chain-specific

            newtype) because this surface is multi-chain: a `SolanaAddress`
            serde

            `try_from = base58` would reject a `0x` EVM address at the Axum Json

            extractor BEFORE the handler ever runs (REV-C1). The handler
            validates

            and canonicalizes the value against THIS instance's chain family

            (`state.chain_id`) at the top of `request_withdrawal`: an EVM chain
            uses

            `EvmAddress::new` (which lowercases the EIP-55 checksum) and a
            Solana

            chain uses `SolanaAddress::new`; a wrong-family or malformed address
            is

            rejected `400 InvalidAddress`. See the CLAUDE.md

            multi-chain-address-as-`String` allowlist (`Wallet.address`).
        initiator_cbor_signature:
          type: string
          description: |-
            `CBOR_DOMAIN_TAG || CBOR(authority_payload)`에 대한 테넌트 Ed25519 서명.
            authority payload는 `reference_id`를 그대로 사용한다.
        metadata: {}
        nonce_hex:
          type: string
          description: |-
            요청별 16바이트 랜덤 nonce (hex). authority·operator 두 leg에서
            같은 값을 사용하므로, approver의 seen-set이 의식(ceremony) 전체를
            단일 단위로 보고 재전송을 거부한다.
        operator_initiator_cbor_signature:
          type: string
          description: |-
            `CBOR_DOMAIN_TAG || CBOR(operator_payload)`에 대한 테넌트 Ed25519 서명.
            operator payload는 다른 필드는 동일하지만 `reference_id`를
            `format!("gas-{reference_id}")`로 바꾸고, fee-payer 계정을
            `from_wallet = "<operator wallet id>"`로 지정한다 (코디네이터가
            빌드 시점에 플랫폼 operator 지갑 ID로 치환; SDK는 `/v1/me` 또는
            고정 설정으로 해당 ID를 조회한다).
        reference_id:
          type: string
        timestamp:
          type: integer
          format: int64
          description: |-
            테넌트가 서명 대상 CBOR에 함께 봉인한 Unix-seconds 타임스탬프.
            Stage 4 approver가 ±5분의 freshness 윈도우를 강제한다.
          minimum: 0
        token:
          type: string
      example:
        amount: 1000000000
        asset_wallet_id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
        destination: 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM
        initiator_cbor_signature: <128 hex — authority-leg sig>
        nonce_hex: 00112233445566778899aabbccddeeff
        operator_initiator_cbor_signature: <128 hex — operator-leg sig>
        timestamp: 1900000000
        token: SOL
    WithdrawalDetail:
      type: object
      description: |-
        출금 응답 (POST·GET 공통). 트랜잭션 단위 사실(`tx_hash`,
        `fee_lamports`, 각 단계 타임스탬프)이 요청 단위 `status`와 같은
        행에 평탄(flat) 구조로 노출된다.
      required:
        - withdrawal_id
        - asset_wallet_id
        - destination
        - amount
        - token
        - status
        - created_at
      properties:
        amount:
          $ref: '#/components/schemas/BalanceValue'
          description: >-
            Per-chain wire type (see [`crate::routes::wallets::BalanceValue`]):
            JSON

            **number** on the Solana (`BIGINT`) ledger — byte-identical to the

            historic wire format — and a JSON decimal **string** on the EVM

            (`NUMERIC(78,0)`) ledger.
        asset_wallet_id:
          type: string
          format: uuid
        block_time:
          type:
            - string
            - 'null'
          format: date-time
        broadcast_at:
          type:
            - string
            - 'null'
          format: date-time
        confirmed_at:
          type:
            - string
            - 'null'
          format: date-time
        created_at:
          type: string
          format: date-time
          description: '`requested_at`의 별칭 — SDK 호환을 위해 와이어에 그대로 노출한다.'
        destination:
          $ref: '#/components/schemas/SolanaAddress'
        failure_reason:
          oneOf:
            - type: 'null'
            - $ref: '#/components/schemas/WithdrawalFailureReason'
              description: >-
                WHY a FAILED withdrawal failed. Present only on `FAILED`.


                A closed set rather than free text, so a generated client gets a
                real

                enum and can match exhaustively — the distinction decides
                whether a

                retry is safe, which is not something to leave to string
                comparison.
        fee_lamports:
          type:
            - integer
            - 'null'
          format: int64
        reference_id:
          type:
            - string
            - 'null'
          description: 테넌트 멱등성 키 — `WithdrawalRequest`와 read-back 대칭을 이룬다.
        signed_at:
          type:
            - string
            - 'null'
          format: date-time
        status:
          type: string
          description: '출금 FSM: `PENDING|APPROVED|SIGNED|BROADCAST|CONFIRMED|FAILED`.'
          example: CONFIRMED
        token:
          $ref: '#/components/schemas/TokenId'
          description: 토큰(민트) 식별자. 정산·대사를 위해 필수로 노출된다.
        tx_hash:
          oneOf:
            - type: 'null'
            - $ref: '#/components/schemas/TxSignature'
        unresolved:
          type: boolean
          description: >-
            COMPUTED: a SIGNED/BROADCAST row aged past the recovery window with

            no settlement evidence yet. Funds remain debited; the wallet never

            auto-refunds on inference (see withdrawal_processor module docs).

            The tenant decides whether to RETRY with a NEW withdrawal
            (separately

            funded from remaining balance) or wait for late evidence to settle

            this one. Serialized only when true.
        withdrawal_id:
          type: string
          format: uuid
      example:
        amount: 1000000000
        asset_wallet_id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
        block_time: '2026-04-05T12:00:04Z'
        broadcast_at: '2026-04-05T12:00:02Z'
        confirmed_at: '2026-04-05T12:00:05Z'
        created_at: '2026-04-05T12:00:00Z'
        destination: 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM
        fee_lamports: 5000
        reference_id: tenant-idem-key-001
        signed_at: '2026-04-05T12:00:01Z'
        status: CONFIRMED
        token: SOL
        tx_hash: 5UfDuX7hXBCsVkHxFCi3GwrFNGKPcvPqKE6fBVR7mMFf2YxEbLqVPRVSTZ
        withdrawal_id: b2c3d4e5-f6a7-8901-bcde-f12345678901
    ErrorResponse:
      type: object
      description: 코디네이터 오류 응답 본문(envelope). 공개 API의 표준 오류 포맷과 동일하다.
      required:
        - error_code
        - message
        - status
        - request_id
      properties:
        details: {}
        error_code:
          type: string
        message:
          type: string
        request_id:
          type: string
        status:
          type: integer
          format: int32
          minimum: 0
      example:
        error_code: WALLET_NOT_FOUND
        message: wallet not found
        request_id: 019577a0-0000-7000-8000-000000000000
        status: 404
    BalanceValue:
      oneOf:
        - type: integer
          format: int64
          description: >-
            Solana ledger: smallest-unit integer (lamports / SPL base units),
            `i64`.
        - type: string
          description: >-
            EVM ledger: decimal string of a `NUMERIC(78,0)` wei balance
            (lossless > i64).
      description: >-
        OpenAPI value schema for a single entry in a `balances` map.


        The wire value is a JSON **number** on the Solana (`BIGINT`/`i64`)
        ledger —

        byte-identical to the historic contract — and a JSON decimal **string**
        on

        the EVM (`NUMERIC(78,0)`) ledger, where a wei balance (e.g. 100 ETH =
        1e20

        wei) overflows both `i64` and a JSON number's 2^53 safe-integer range
        and so

        is carried losslessly as a string.


        This type exists ONLY to constrain the generated OpenAPI schema: the
        runtime

        field stays `serde_json::Value` (the actual per-chain value is produced
        by

        [`crate::LedgerKind::aggregate_balances_json`]). As an untagged enum,
        utoipa

        renders it as `oneOf: [{type:integer,format:int64}, {type:string}]`, so
        a

        `value_type = HashMap<String, BalanceValue>` on a `balances` field emits

        `additionalProperties: { oneOf: [...] }` — tightening the prior bare

        `type: object` while still admitting the EVM decimal-string form.
    SolanaAddress:
      type: string
      description: Solana 지갑 주소 (base58 인코딩 32바이트).
      example: 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU
    WithdrawalFailureReason:
      type: string
      description: >-
        Why a withdrawal reached `FAILED`.


        The two real outcomes are not the same event and a tenant reconciling a

        refund must tell them apart, because only one of them makes a retry
        safe.


        Solana has no nonce, so re-signing a transfer produces a DIFFERENT

        signature that could settle alongside the original. A tenant may only

        retry once the original is known to be permanently dead — which is
        exactly

        what `EXPIRED_UNCONFIRMED` asserts and `ONCHAIN_ERROR` does not.
      enum:
        - ONCHAIN_ERROR
        - EXPIRED_UNCONFIRMED
        - UNKNOWN
    TokenId:
      type: string
      description: >-
        토큰 식별자 — 네이티브 SOL은 `NATIVE_SOL`, SPL 토큰은 base58 민트 주소, 네이티브 ETH는
        `NATIVE_ETH`, ERC-20은 `0x` 컨트랙트 주소.
      examples:
        - NATIVE_SOL
    TxSignature:
      type: string
      description: 블록체인 트랜잭션 서명/해시 (base58 인코딩 64바이트).
      example: 5UfDuX7hXBCsVkHxFCi3GwrFNGKPcvPqKE6fBVR7mMFf2YxEbLqVPRVSTZ
  securitySchemes:
    operator_signature:
      type: apiKey
      in: header
      name: x-nw-signature
      description: 정규 메시지에 대한 Hex 인코딩 Ed25519 서명 (128자)
    operator_id:
      type: apiKey
      in: header
      name: x-nw-operator-id
      description: 운영자 UUID (등록 시 발급)
    timestamp:
      type: apiKey
      in: header
      name: x-nw-timestamp
      description: 'ISO 8601 UTC 현재 시각 (예: 2026-04-05T12:00:00Z)'

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.