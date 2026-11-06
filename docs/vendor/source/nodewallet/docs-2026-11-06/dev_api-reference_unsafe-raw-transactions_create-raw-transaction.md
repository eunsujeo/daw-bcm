> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 원시 트랜잭션 서명·브로드캐스트 요청

> 지정된 지갑 키로 제공된 트랜잭션 바이트에 서명한 뒤 블록체인에
브로드캐스트한다. 잔액 검사·가드레일이 없으므로 일반적인 자금 이동에는
출금(`/v1/withdrawals`)을 사용해야 한다.



## OpenAPI

````yaml POST /v1/unsafe-raw-transactions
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
  /v1/unsafe-raw-transactions:
    post:
      tags:
        - 원시 트랜잭션 (unsafe)
      summary: 원시 트랜잭션을 서명·브로드캐스트하기 위해 제출한다.
      description: |-
        지정된 지갑 키로 제공된 트랜잭션 바이트에 서명한 뒤 블록체인에
        브로드캐스트한다. 잔액 검사·가드레일이 없으므로 일반적인 자금 이동에는
        출금(`/v1/withdrawals`)을 사용해야 한다.
      operationId: create_send
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateSendRequest'
        required: true
      responses:
        '202':
          description: 전송 요청이 처리 큐에 들어감
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/CreateSendResponse'
        '400':
          description: 잘못된 요청
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                invalid_base64:
                  value:
                    error_code: INVALID_BASE64
                    message: transaction must be valid base64
                    request_id: 019577a0-0000-7000-8000-000000000000
                    status: 400
                validation_error:
                  value:
                    error_code: VALIDATION_ERROR
                    message: transaction must not be empty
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
        '409':
          description: 중복 요청
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: DUPLICATE_REQUEST
                message: duplicate idempotency key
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
    CreateSendRequest:
      type: object
      required:
        - asset_wallet_id
        - transaction
        - reference_id
        - destination
        - amount
        - token
        - nonce_hex
        - timestamp
        - initiator_cbor_signature
      properties:
        amount:
          type: integer
          format: int64
          description: Declared debit amount in base units. > 0.
        asset_wallet_id:
          type: string
          format: uuid
        destination:
          $ref: '#/components/schemas/SolanaAddress'
          description: Declared recipient owner address (base58 pubkey).
        initiator_cbor_signature:
          type: string
          description: 128-hex Ed25519 sig over CBOR_DOMAIN_TAG || CBOR(SigningPayload).
        mode:
          $ref: '#/components/schemas/SendValidationMode'
          description: |-
            Validation mode. `transfer` (default) = strict single-transfer
            instruction allowlist. `program` = PoC program-allowlist mode
            for DeFi interactions: `destination` is the target program ID,
            every instruction must hit a base program or an entry of the
            `UNSAFE_SEND_PROGRAM_ALLOWLIST` env. Refused in production and
            whenever the env allowlist is unset.
        nonce_hex:
          type: string
          description: |-
            16-byte hex nonce. Approver tracks (initiator_pubkey, nonce)
            for replay protection.
        reference_id:
          type: string
        screening_ref:
          type:
            - string
            - 'null'
          description: Optional AML/CFT screening reference, forwarded end-to-end.
        timestamp:
          type: integer
          format: int64
          description: Unix seconds; approver enforces ±5min freshness.
          minimum: 0
        token:
          type: string
          description: 'Token id: "SOL" / "NATIVE_SOL" / base58 SPL mint.'
        transaction:
          type: string
      example:
        amount: 1000000
        asset_wallet_id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
        destination: 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM
        initiator_cbor_signature: <128 hex>
        nonce_hex: 00112233445566778899aabbccddeeff
        timestamp: 1900000000
        token: SOL
        transaction: AQAAAAAAAAAAAAAAAAAAAAAAAAAAAAA...
    CreateSendResponse:
      type: object
      required:
        - raw_transaction_id
        - status
        - created_at
      properties:
        created_at:
          type: string
        raw_transaction_id:
          type: string
          format: uuid
        status:
          type: string
      example:
        created_at: '2026-04-05T12:00:00Z'
        raw_transaction_id: f6a7b8c9-d0e1-2345-fabc-456789012345
        status: QUEUED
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
    SendValidationMode:
      type: string
      description: |-
        Which instruction-shape check `POST /v1/unsafe-raw-transactions`
        runs. Forwarded to the approver so both sites run the SAME check
        from the shared `solana-tx-allowlist` crate.
      enum:
        - transfer
        - program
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