> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 스윕 배치 목록 조회



## OpenAPI

````yaml GET /v1/sweep-batches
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
  /v1/sweep-batches:
    get:
      tags:
        - 스윕
      summary: 인증된 테넌트의 스윕 배치 목록을 조회한다.
      operationId: list_sweep_batches
      parameters:
        - name: limit
          in: query
          description: 한 페이지에서 반환할 최대 항목 수 (1–100, 기본 20).
          required: false
          schema:
            type:
              - integer
              - 'null'
            format: int64
        - name: cursor
          in: query
          description: 이전 응답에서 받은 불투명 페이지네이션 커서.
          required: false
          schema:
            type:
              - string
              - 'null'
        - name: asset_wallet_id
          in: query
          description: 지갑 UUID로 필터링.
          required: false
          schema:
            type:
              - string
              - 'null'
        - name: status
          in: query
          description: '상태로 필터링 (예: `ACTIVE`, `PENDING`).'
          required: false
          schema:
            type:
              - string
              - 'null'
      responses:
        '200':
          description: 스윕 배치 목록
          content:
            application/json:
              schema:
                type: object
                required:
                  - items
                  - has_more
                properties:
                  cursor:
                    type: string
                  has_more:
                    type: boolean
                  items:
                    type: array
                    items:
                      type: object
                      description: >-
                        스윕 의식(ceremony)의 트랜잭션 단위 사실. `GET
                        /v1/sweep-batches/{id}` 및

                        목록 엔드포인트의 응답 형태이다.
                      required:
                        - batch_id
                        - tenant_id
                        - status
                        - priority_fee_microlamports
                        - authorized_at
                      properties:
                        authorized_at:
                          type: string
                          format: date-time
                        batch_id:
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
                        fee_lamports:
                          type:
                            - integer
                            - 'null'
                          format: int64
                        priority_fee_microlamports:
                          type: integer
                          format: int64
                        status:
                          type: string
                          description: >-
                            스윕 배치 상태:
                            `PENDING|BROADCAST|CONFIRMED|FAILED|EXPIRED`.
                        tenant_id:
                          type: string
                          format: uuid
                        tx_hash:
                          oneOf:
                            - type: 'null'
                            - $ref: '#/components/schemas/TxSignature'
                      example:
                        authorized_at: '2026-05-01T12:00:00Z'
                        batch_id: 11111111-2222-3333-4444-555555555555
                        block_time: '2026-05-01T12:00:02Z'
                        broadcast_at: '2026-05-01T12:00:01Z'
                        confirmed_at: '2026-05-01T12:00:02Z'
                        fee_lamports: 5000
                        priority_fee_microlamports: 1000
                        status: CONFIRMED
                        tenant_id: aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee
                        tx_hash: >-
                          5UfDuX7hXBCsVkHxFCi3GwrFNGKPcvPqKE6fBVR7mMFf2YxEbLqVPRVSTZ
      security:
        - operator_signature: []
        - operator_id: []
        - timestamp: []
components:
  schemas:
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