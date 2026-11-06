> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 테넌트 가스대납 지갑 조회



## OpenAPI

````yaml GET /v1/tenant/gas-payer-wallet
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
  /v1/tenant/gas-payer-wallet:
    get:
      tags:
        - 테넌트
      summary: 테넌트 가스대납 지갑 조회.
      operationId: get_gas_payer_wallet
      responses:
        '200':
          description: 테넌트 가스대납 지갑
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/GasPayerWalletResponse'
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
        '503':
          description: 지갑 서비스를 일시적으로 사용할 수 없음
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: INTERNAL_ERROR
                message: wallet service is temporarily unavailable
                request_id: 019577a0-0000-7000-8000-000000000000
                status: 503
      security:
        - operator_signature: []
        - operator_id: []
        - timestamp: []
components:
  schemas:
    GasPayerWalletResponse:
      type: object
      description: |-
        가스대납 지갑(GAS_PAYER) 응답 — 테넌트당 1개. 스윕·출금
        트랜잭션의 SOL 수수료를 대납한다. 운영 가정상 SOL만 보유하지만
        응답 형태는 OMNIBUS와 동일한 `balances` 맵으로 통일해, 의도치
        않게 들어온 토큰도 그대로 노출한다(운영 진단을 가리지 않는다).
      required:
        - address_account_id
        - address
        - status
        - balances
        - created_at
      properties:
        address:
          $ref: '#/components/schemas/SolanaAddress'
        address_account_id:
          $ref: '#/components/schemas/AddressAccountId'
        balances:
          type: object
          description: |-
            See [`super::wallets::WalletResponse::balances`] for the per-chain
            JSON-number (Solana) vs JSON decimal-string (EVM) value contract.
          additionalProperties:
            $ref: '#/components/schemas/BalanceValue'
          propertyNames:
            type: string
        created_at:
          type: string
        status:
          $ref: '#/components/schemas/AddressAccountStatus'
      example:
        address: 8yLYug3DX98e98UYKTEpcE6kCkifUrB94UaSvKpthBtV
        address_account_id: 22222222-2222-2222-2222-222222222222
        balances:
          NATIVE_SOL: 4000000000
        created_at: '2026-04-05T12:00:00Z'
        status: ACTIVE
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
    SolanaAddress:
      type: string
      description: Solana 지갑 주소 (base58 인코딩 32바이트).
      example: 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU
    AddressAccountId:
      type: string
      format: uuid
      description: Strongly-typed identifier for an `address_account` row.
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
    AddressAccountStatus:
      type: string
      description: AddressAccount lifecycle status.
      enum:
        - ACTIVE
        - SUSPENDED
        - CLOSED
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