> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 지갑 단위 스윕 인가

> 한 지갑(account)은 한 Solana 주소 한 HD 권한키와 1:1로 묶이므로,
의식(ceremony)의 자연스러운 단위는 지갑이다. 테넌트가 한 지갑당 한 번
서명하면, 서버는 해당 지갑 주소의 모든 `CREDITED` 미스윕 입금을 모아
단일 `sweep_batches` 행으로 처리한다.



## OpenAPI

````yaml POST /v1/sweeps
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
  /v1/sweeps:
    post:
      tags:
        - 스윕
      summary: 테넌트가 지갑 단위로 스윕을 인가한다.
      description: |-
        한 지갑(account)은 한 Solana 주소 한 HD 권한키와 1:1로 묶이므로,
        의식(ceremony)의 자연스러운 단위는 지갑이다. 테넌트가 한 지갑당 한 번
        서명하면, 서버는 해당 지갑 주소의 모든 `CREDITED` 미스윕 입금을 모아
        단일 `sweep_batches` 행으로 처리한다.
      operationId: create_sweeps
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateSweepsRequest'
        required: true
      responses:
        '200':
          description: 스윕 배치 처리 결과
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/CreateSweepsResponse'
      security:
        - operator_signature: []
        - operator_id: []
        - timestamp: []
components:
  schemas:
    CreateSweepsRequest:
      type: object
      required:
        - wallets
      properties:
        client_request_id:
          type:
            - string
            - 'null'
          description: |-
            선택 가능한 wrapper 단위 멱등성 키. 각 항목의 `asset_wallet_id`와 결합되어
            `sweep_batches`에 저장되는 배치별 `client_request_id`가 된다.
        wallets:
          type: array
          items:
            $ref: '#/components/schemas/SweepRequestItem'
      example:
        client_request_id: req-2026-05-01-batch-1
        wallets:
          - asset_wallet_id: e5f6a7b8-c9d0-1234-efab-345678901234
            initiator_cbor_signature: >-
              <128-hex-char Ed25519 sig over CBOR_DOMAIN_TAG || CBOR(authority
              SigningPayload)>
            nonce_hex: 00112233445566778899aabbccddeeff
            operator_initiator_cbor_signature: <128-hex-char Ed25519 sig over operator-leg payload>
            timestamp: 1900000000
    CreateSweepsResponse:
      type: object
      required:
        - results
      properties:
        results:
          type: array
          items:
            $ref: '#/components/schemas/SweepResult'
    SweepRequestItem:
      type: object
      required:
        - asset_wallet_id
        - nonce_hex
        - timestamp
        - initiator_cbor_signature
        - operator_initiator_cbor_signature
      properties:
        asset_wallet_id:
          type: string
          format: uuid
        initiator_cbor_signature:
          type: string
          description: |-
            `CBOR_DOMAIN_TAG || CBOR(authority_payload)`에 대한 테넌트 Ed25519 서명.
            `authority_payload.amount`는 서명 시점에 해당 지갑의
            `CREDITED` 상태 미스윕 입금 합계와 정확히 일치해야 한다.
        nonce_hex:
          type: string
        operator_initiator_cbor_signature:
          type: string
          description: |-
            operator-leg 페이로드에 대한 테넌트 Ed25519 서명. authority leg와
            동일한 필드를 사용하되 `from_wallet=operator_address`,
            `authority_pubkey=operator_address` 바이트,
            `reference_id="gas-sweep-{asset_wallet_id}"`로 바뀐다.
        timestamp:
          type: integer
          format: int64
          minimum: 0
        token:
          type:
            - string
            - 'null'
          description: |-
            Optional mint filter. Each `asset_wallet` carries one token by
            schema, so the server can infer the mint from
            `asset_wallet_id`; this field is only meaningful when callers
            want a defensive assertion ("I expect this wallet to hold X").
            Multi-mint sets at one wallet are rejected unconditionally —
            they cannot occur under the per-asset_wallet invariant.
    SweepResult:
      type: object
      required:
        - asset_wallet_id
        - status
      properties:
        amount:
          type:
            - integer
            - 'null'
          format: int64
          description: 미스윕 입금 합계 금액 (lamports). `REJECTED` 결과에서는 `None`.
        asset_wallet_id:
          type: string
          format: uuid
        batch_id:
          type:
            - string
            - 'null'
          format: uuid
          description: |-
            새로 삽입된 (또는 멱등성 재전송에 의해 기존) `sweep_batches` 행의
            `batch_id`. `REJECTED` 결과에서는 `None`.
        deposit_count:
          type:
            - integer
            - 'null'
          format: int32
          description: 본 배치가 스윕할 미스윕 입금 건수. `REJECTED` 결과에서는 `None`.
          minimum: 0
        error:
          oneOf:
            - type: 'null'
            - $ref: '#/components/schemas/SweepError'
        status:
          $ref: '#/components/schemas/SweepResultStatus'
    SweepError:
      type: object
      description: 항목별 `REJECTED` 결과에 첨부되는 구조화된 오류.
      required:
        - code
        - message
      properties:
        code:
          type: string
        message:
          type: string
    SweepResultStatus:
      type: string
      enum:
        - ACCEPTED
        - REJECTED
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