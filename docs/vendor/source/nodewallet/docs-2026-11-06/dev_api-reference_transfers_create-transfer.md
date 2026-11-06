> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 지갑 간 내부 이체 생성

> 두 지갑 간 자금을 즉시 이동시킨다 (온체인 트랜잭션을 발생시키지 않는다).
두 지갑 모두 존재해야 하며, 출금 측 지갑에 충분한 잔액이 있어야 한다.



## OpenAPI

````yaml POST /v1/transfers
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
  /v1/transfers:
    post:
      tags:
        - 내부 이체
      summary: 두 지갑 사이의 내부 이체를 생성한다.
      description: |-
        두 지갑 간 자금을 즉시 이동시킨다 (온체인 트랜잭션을 발생시키지 않는다).
        두 지갑 모두 존재해야 하며, 출금 측 지갑에 충분한 잔액이 있어야 한다.
      operationId: create_transfer
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/TransferRequest'
        required: true
      responses:
        '200':
          description: 이체가 생성됨
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TransferResponse'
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
                self_transfer:
                  value:
                    error_code: SELF_TRANSFER
                    message: self-transfer not allowed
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
          description: 중복 이체
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error_code: DUPLICATE_TRANSFER
                message: duplicate transfer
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
    TransferRequest:
      type: object
      required:
        - from_asset_wallet_id
        - to_asset_wallet_id
        - amount
        - reference_id
        - nonce_hex
        - timestamp
        - initiator_cbor_signature
      properties:
        amount:
          type: integer
          format: int64
        from_asset_wallet_id:
          type: string
          format: uuid
        initiator_cbor_signature:
          type: string
          description: |-
            테넌트의 서명 키로 만든 Ed25519 서명 (hex).
            서명 대상은 `CBOR_DOMAIN_TAG || CBOR(SigningPayload)`이다.
            코디네이터는 다른 요청 필드로부터 동일한 `SigningPayload`를 재조립해
            본 서명을 검증한 뒤, (untagged CBOR + 테넌트 공개키 + 본 서명)을
            approver와 executor로 그대로 전달한다.
        memo:
          type:
            - string
            - 'null'
        metadata: {}
        nonce_hex:
          type: string
          description: |-
            요청별 16바이트 랜덤 nonce (hex). 서명된 CBOR에 함께 봉인되어
            approver가 재전송을 거부할 수 있도록 한다.
        reference_id:
          type: string
        timestamp:
          type: integer
          format: int64
          description: |-
            테넌트가 서명 대상 CBOR에 함께 봉인한 Unix-seconds 타임스탬프.
            approver가 ±5분의 freshness 윈도우를 강제한다 (Stage 4 연동).
          minimum: 0
        to_asset_wallet_id:
          type: string
          format: uuid
        token:
          type: string
      example:
        amount: 500000000
        from_asset_wallet_id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
        initiator_cbor_signature: >-
          <128-hex-char Ed25519 sig over CBOR_DOMAIN_TAG ||
          CBOR(SigningPayload)>
        memo: 'Settlement for invoice #1234'
        nonce_hex: 00112233445566778899aabbccddeeff
        timestamp: 1900000000
        to_asset_wallet_id: c3d4e5f6-a7b8-9012-cdef-123456789012
        token: SOL
    TransferResponse:
      type: object
      required:
        - transfer_id
        - from_asset_wallet_id
        - to_asset_wallet_id
        - amount
        - token
        - status
        - created_at
      properties:
        amount:
          type: integer
          format: int64
        created_at:
          type: string
        from_asset_wallet_id:
          type: string
          format: uuid
        memo:
          type:
            - string
            - 'null'
        metadata: {}
        reference_id:
          type:
            - string
            - 'null'
        status:
          type: string
        to_asset_wallet_id:
          type: string
          format: uuid
        token:
          type: string
        transfer_id:
          type: string
          format: uuid
      example:
        amount: 500000000
        created_at: '2026-04-05T12:00:00Z'
        from_asset_wallet_id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
        memo: 'Settlement for invoice #1234'
        status: COMPLETED
        to_asset_wallet_id: c3d4e5f6-a7b8-9012-cdef-123456789012
        token: SOL
        transfer_id: d4e5f6a7-b8c9-0123-defa-234567890123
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