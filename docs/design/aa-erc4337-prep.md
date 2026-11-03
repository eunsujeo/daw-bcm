# Dfns + ERC-4337로 간다면 준비할 것 (검토 메모)

채택 결정이 아니다. AA 채택 범위를 정할 때 볼 목록이다.
- 전제: 키와 주소를 나눈다(주인 키를 바꿔도 주소는 그대로).
- 동작 원리: [ERC-4337](../guides/erc4337.html) · [EIP-7702](../guides/eip7702.html)
- 관찰 출처: 직접 시험 기록 둘의 R 번호
  - 11-02: [aa-direct-test-2026-11-02.md](../vendor/questions/aa-direct-test-2026-11-02.md)(SimpleAccount, EntryPoint v0.8)
  - 11-03: [aa-direct-test-2026-11-03.md](../vendor/questions/aa-direct-test-2026-11-03.md)(Safe + Safe4337Module, EntryPoint v0.7, Base Sepolia)
  - 11-03 정책: [aa-policy-direct-test-2026-11-03.md](../vendor/questions/aa-policy-direct-test-2026-11-03.md)(Dfns `Wallets:Sign` 정책과 `Eip712` 서명)
  - 11-03 주소 감시: [aa-watch-direct-test-2026-11-03.md](../vendor/questions/aa-watch-direct-test-2026-11-03.md)(Dfns 주소 감시 웹훅 전달 시점)
  - 네 기록 모두 근거 ID 등록 전이라 설계의 확정 근거가 아니다.
- 표시: **관찰**(위 기록에 있음) · **시험 전**(아직 보지 않음) · **확인 전**(문서·회신 근거가 저장소에 없음)

## 1. 먼저 정할 것

- 어느 주소를 스마트 계정으로 하나
  - 안 1: 출금 Pool·옴니버스·운영 자금만
  - 안 2: 고객 입금 주소까지(모양은 2절)
  - 섞어 쓰기 안: 오래 쌓이는 주소만 스마트 계정, 입금 주소는 EOA
- 계정 구현
  - Safe(주인 교체·여러 서명) · Kernel·Nexus(ERC-7579) 등
  - 볼 것: 감사 여부, 주인 교체 지원
  - 관찰: Safe에서 `swapOwner` userOp 하나로 주인을 Dfns 키에서 Fireblocks 키로 바꿨고, 주소·코드 길이는 그대로였다(11-03 R2). 코드 바이트 전체가 같은지는 확인 전.
  - 관찰: 바꾼 뒤 새 주인(Fireblocks) 서명 userOp는 실행됐고(11-03 R3), 옛 주인(Dfns) 서명은 번들러가 `AA24 signature error`로 거절했다(11-03 R4).
  - 관찰: SimpleAccount v0.8 구현 코드에서는 `transferOwnership`·`changeOwner`·`setOwner` 선택자를 찾지 못했고 `upgradeToAndCall`·`initialize`는 찾았다(11-02 R14).
- 서명 경로: EIP-712로 확인하는 계정
  - EntryPoint v0.8의 userOpHash는 EIP-712 해시다 → SimpleAccount v0.8은 EIP-712 서명으로 된다.
  - Safe4337Module은 SafeOp EIP-712 해시를 확인한다(EntryPoint v0.7).
  - 이 두 경로면 해시(raw) 서명이 필요 없다.
  - 관찰: Dfns `Eip712`로 userOp가 실행됐다(11-02 R1·R4, 11-03 R1·R2).
  - 관찰: Fireblocks `TYPED_MESSAGE` `EIP712`로 userOp가 실행됐다(11-02 R5, 11-03 R3). 정책이 허용한 vault만 된다(11-02 R2).
  - 관찰: Fireblocks `RAW`는 이 workspace 정책에 막혔다(11-02 R2).
  - 문서: Fireblocks `TYPED_MESSAGE` 규칙은 받는 쪽 제한을 두지 않고, EIP-712 메시지 안 값으로 거르는 칸은 문서에 없다(11-03 정책 기록 "문서 조사"). 정책 변경 시험은 하지 않았다.
  - 한계: EIP-712여도 실제 동작(받는 주소·금액)은 `callData` 바이트 안에 있다 → Dfns 정책은 금액·받는 주소로 가르지 못했다(3절 "서명 정책").
- 팩토리: 구현 쪽 배포본 / 자체 배포
- EntryPoint 버전: v0.7 / v0.8
  - 관찰: Safe4337Module v0.3.0의 `SUPPORTED_ENTRYPOINT()`는 v0.7이다(11-03 기록 머리).
  - 관찰: 계정이 계산한 해시와 로컬 EIP-712 해시가 같았다 — EntryPoint v0.8 `getUserOpHash`(11-02 R3), Safe4337Module `getOperationHash`(11-03 R1).
- 번들러: 외부 서비스 / 자기 EOA로 `handleOps` 직접
  - 관찰: 공개 번들러가 실행이 되돌려질 userOp를 Sepolia에서는 거절, Base Sepolia에서는 받았다(11-02 R4·R13). 까닭은 모른다.
  - 관찰: 같은 서명된 userOp를 Dfns 지갑이 `handleOps`로 직접 보낼 수 있었다(11-02 R4).
  - 관찰: 키 없는 공개 엔드포인트는 짧은 시간에 약 25번 부르자 "Public API key rate limit exceeded"였다(11-03 R8).
- 가스: 계정이 직접 / paymaster(외부·자체)
  - 나중 법정화폐 가스 대납 계획과 맞춘다.
  - 관찰: paymaster 없이 계정이 가스를 냈다(11-02 R3, 11-03 R1).
  - 관찰: 시험 뒤 EntryPoint에 계정 예치금이 남아 있었다(11-03 R5).
  - 관찰: 어떤 userOp 앞뒤로 계정 ETH 잔고 차이가 0이었다(11-02 R13, 11-03 R5). 예치금으로 냈는지는 확인 전.
- nonce
  - 송금마다 다른 nonce 키(순번 0)
  - 관찰: 한 계정에서 키가 다른 userOp 5개·16개를 동시에 냈더니 모두 받아 실행됐다. 들어간 순서는 제출 순서와 달랐다(11-03 R6·R8).
  - 관찰: Safe4337Module은 0이 아닌 nonce 키를 막지 않았다(11-03 R6).
  - 관찰: 같은 키 순번 1~7을 순번 0과 동시에 내면 `AA25 invalid account nonce`로 거절됐다. 앞 응답을 받고 바로 다음 순번을 내면 받았다. 이때 앞 순번이 이미 블록에 들어갔는지는 가리지 못했다(11-03 R7·R8).
  - 관찰: 한 계정에서 17개까지 개수로 거절된 것은 없었다. 한도는 보지 못했다(11-03 R8).
  - 기대(시험 전): 같은 송금 두 번 실행을 체인이 막음, 가속은 같은 키·순번으로 교체.
- 결과 판단: `UserOperationEvent`의 success를 어디서 읽나
  - 관찰: 실패한 userOp도 체인 거래는 status 1, Dfns 상태 `Confirmed`였다. 실패는 `UserOperationEvent` success false로만 보였다(11-02 R4).
  - 그래서 영수증·로그를 읽을 노드·RPC가 필요하다.
  - 지금 결정 "체인 RPC는 부르지 않는다"([carry-decisions.md](../carry/carry-decisions.md) 7절)와 부딪힌다 → AA 범위 결정 때 함께 고친다.
- 입금 감지: Dfns 주소 감시 / 체인 직접 읽기
  - 관찰: Dfns 주소 감시는 스마트 계정 주소의 잔고·이력(userOp 안 이동 포함)을 보였고 웹훅이 왔다. `blockchain-events` 조회는 빈 목록이었다(11-02 R10).
  - 관찰: Base Sepolia 3회에서 주소 감시 웹훅(`transfer.confirmed`)은 블록 뒤 20~45초에 받았다. 같은 블록의 지갑 웹훅은 42~51초. 사건 시각은 둘 다 블록 뒤 약 3~4초였고, 늦은 것은 사건 뒤 보내기까지였다(11-03 주소 감시 R3·R4).
  - 관찰: 주소 감시 이력의 시각은 블록 시각(`timestamp`) 하나뿐이다(11-03 주소 감시 R5).
  - 관찰: Fireblocks에서는 스마트 계정 주소를 감시하는 API를 찾지 못했다. 받는 vault 쪽에는 `UNKNOWN` 출발 거래로 나왔다(11-02 R12).
- 입금 판단의 보낸 주소
  - 관찰: 스마트 계정이 보낸 토큰 입금에서 벤더의 보낸 주소는 토큰 Transfer의 from(스마트 계정)이었고, 바깥 거래 from(번들러 EOA)이 아니었다 — Dfns 지갑 이력·웹훅 `from`, Fireblocks `sourceAddress`(11-03 R10~R12).
  - 관찰: Fireblocks `source.type`은 `UNKNOWN`(`name` "External")이었다(11-03 R11).
  - 그래서 BCM 스마트 계정끼리 이동이면 [deposit.md](sequences/deposit.md) 3.2절 5번(보낸 주소도 BCM)은 `sourceAddress`·`from`으로 가려야 한다. Fireblocks `source.type`으로는 BCM 주소인지 알 수 없다.
  - 바깥 거래 from은 입금 판단에 쓰지 않는다.

## 2. 고객 지갑을 AA로 할 때의 모양 — 주인 키 하나, 스마트 계정 여럿

```mermaid
flowchart LR
  K["주인 키 하나<br/>(벤더 지갑 키)"]
  F["팩토리<br/>CREATE2"]
  A["계정 A<br/>salt 1 → 주소 A"]
  B["계정 B<br/>salt 2 → 주소 B"]
  C["계정 C<br/>salt 3 → 주소 C"]
  K -- "주인으로 등록" --> F
  F --> A
  F --> B
  F --> C
```

| 항목 | 동작 |
|---|---|
| 주소 | 같은 팩토리·같은 주인이어도 salt가 다르면 다른 주소다.<br>관찰: 같은 Dfns 키, salt 20261103·20261104로 Safe 주소가 달랐다(11-03 기록 머리). |
| 잔고·nonce | 계정마다 따로다([ERC-4337](../guides/erc4337.html)). |
| 서명 | 서명하는 해시에 sender가 들어간다 → A용 서명을 B에 쓸 수 없다([ERC-4337](../guides/erc4337.html)).<br>시험 전. |
| 주인 EOA | ETH·체인 거래가 필요 없다.<br>관찰: 주인 Dfns 지갑의 Base Sepolia ETH는 0이었고, 그 키로 서명한 userOp가 실행됐다(11-03 R13). |
| 바깥 거래 | 여러 계정의 userOp를 바깥 거래 하나에 실을 수 있다. 성공·실패는 userOp마다 따로다([ERC-4337](../guides/erc4337.html)).<br>관찰: 한 계정의 userOp 여럿이 바깥 거래 하나에 들어갔다(11-03 R6·R8). 여러 계정 섞임은 시험 전. |

좋은 점
- 벤더 키는 적게, 주소는 많이.
- 주소 미리 만들기 부담이 줄어든다 — 주소는 팩토리로 계산만 한다.
  - 관찰: 배포 전 계산한 주소로 자금을 받았고, 첫 userOp에서 배포됐다(11-03 T1·R1).

조심할 점
- 키 하나 유출 = 그 키의 계정 전체 → 키 나누기(계정 묶음마다 키), 계정 규칙(한도 등).
- 키 교체는 계정마다 한 건씩 N건이다.
  - 관찰: 주인 교체는 그 계정의 userOp 하나였다(11-03 R2).
  - 여러 계정의 키를 한 곳에서 바꾸는 keystore 방식은 제안 단계다. 확인 전.
- 첫 사용 때 배포 비용이 든다. 한 번도 꺼내지 않은 계정은 배포하지 않아도 된다.
  - 관찰: Base Sepolia에서 계정 생성 + 이동 userOp 가스 비용 약 0.0000027 ETH, 이동만 약 0.0000009 ETH(11-03 R1·R3).
- 입금 감지는 계정마다 등록한다(Dfns 주소 감시, 11-02 R10). Fireblocks는 주소 감시 API를 찾지 못했다(11-02 R12).
- 한 키에 서명이 몰린다 → 벤더 서명 처리량 확인 전.

지금 BCM 주소 방식과 비교: 지금은 고객 주소마다 벤더 지갑을 미리 만들어 재고로 둔다(Fireblocks vault, Dfns HD 파생 지갑). 이 모양이면 벤더 쪽은 주인 키 몇 개, 주소는 계산만 한다.

## 3. Dfns 쪽

- 주인 키 지갑과 서명 방식: `Eip712`
  - 관찰: `Eip712`는 `network`를 넣어야 서명됐다(11-02 R1).
  - 관찰: `Eip712` message의 uint를 JSON 숫자로 주면 2^53 이상에서 400 "overflow", 10진 문자열(2^53·2^64)이면 서명됐다. nonce 키를 쓰면 nonce는 2^64 이상이다(11-03 R9).
  - 관찰: userOp 서명 요청에 웹훅 `wallet.signature.requested`·`wallet.signature.signed`가 왔다(11-02 R1). Dfns에는 서명 요청만 남고 체인 거래는 Dfns 거래가 아니다(11-02 R3).
- 서명 정책 — 금액·받는 주소 규칙은 userOp 서명을 가르지 못한다
  - 관찰: 금액 한도(`TransactionAmountLimitNominal`)·받는 주소 허용 목록 규칙(Block)에서 SafeOp `Eip712` 서명은 금액·주소와 관계없이 모두 막혔다(11-03 정책 R2·R4). 같은 정책에서 Transfer API는 규칙대로 갈렸다(11-03 정책 R3·R5).
  - 관찰: 지갑 id로 건 정책이 키 서명 요청에도 걸렸다(11-03 정책 R1).
  - 문서: 이 규칙들은 값 이동만 보고, 서명 요청은 값을 뽑지 못해 늘 걸린다(fail closed). `Eip712`·`Hash` 서명만을 위한 규칙 종류는 없다.
  - 그래서 주인 키 지갑에 금액·받는 주소 규칙을 걸면 모든 userOp 서명이 막히거나(Block) 모두 승인 대기가 된다(`RequestApproval`, 시험 전).
  - 정할 것 — 금액·받는 주소 통제를 둘 곳: BCM의 userOp 작성기, 계정 규칙(체인 위), 승인 대기 요청을 풀어 보는 자동 승인자(서비스 계정 승인자는 이 sandbox에서 켜져 있지 않음 — 11-03 정책 R7), Fireblocks Co-Signer 콜백(아래).
- 후보: Fireblocks API Co-Signer 콜백(문서 근거, 2026-11-03 확인, 시험 전)
  - 동작: Co-Signer와 짝지은 API user의 서명·승인 요청마다 우리 콜백 서버에 묻고, 승인해야 서명한다. 콜백 본문 `operation` 값에 `TYPED_MESSAGE`·`RAW`가 있다.
  - 문서: [Approve transactions](https://developers.fireblocks.com/reference/approve-transactions) · [Response object](https://developers.fireblocks.com/reference/response-object) · [Co-Signer architecture](https://developers.fireblocks.com/cosigners/overview/cosigner-architecture-overview) · [Secure communication](https://developers.fireblocks.com/reference/cosigner-callbackhandler-secure-communication-authentication) · [Caching signatures](https://developers.fireblocks.com/reference/caching-signatures) · [High availability](https://developers.fireblocks.com/cosigners/operations/multiple-cosigners-high-availability) · [Operate](https://developers.fireblocks.com/cosigners/operations/api-cosigner-operate) · [Communal Co-Signer](https://developers.fireblocks.com/cosigners/overview/use-communal-cosigner)

| 좋은 점 | 단점·트레이드오프 | 확인 전 |
|---|---|---|
| 콜백이 EIP-712 내용을 받고 그것이 실제 서명 대상과 같다고 확인되면, 금액·받는 주소를 TAP 밖에서 우리 코드로 검사할 수 있다(확인 전 칸).<br>30초 안에 답이 없거나 잘못된 응답이면 `FAILED`(`AUTHORIZATION_FAILED`) — 자동 서명하지 않는다.<br>`REJECT`면 `CANCELLED`(`REJECTED_BY_USER`), 다른 서명자로 넘어가지 않는다.<br>공개키 인증 방식을 고르면 요청·응답 모두 JWT 서명(콜백 쪽 키 RSA 2048), 운영은 HTTPS. 인증서 방식은 JSON을 주고받는다.<br>테스트넷·Sandbox workspace는 Fireblocks 공용 Co-Signer에 우리 콜백을 붙여 시험할 수 있다. | 콜백 서버가 죽으면 그 API user의 서명이 모두 `FAILED`로 멈춘다. 이중화 권장 문구는 Co-Signer에만 있다.<br>응답 한 번 30초 제한, `RETRY`면 기본 3분 간격·20번·총 60분(Support로 총 48시간까지 조정).<br>enclave 장비(Intel SGX·AWS Nitro·Google Confidential Space) 운영, 2대 이상 권장. SGX가 가장 느리다.<br>콜백 키·인증서 교체가 까다롭다 — 새 값을 넣어도 기존 값이 유지되거나, 재등록·전체 재설치가 필요할 수 있다.<br>콜백 요청 서명 키는 Co-Signer 하나에 하나, 짝지은 API user 모두에 쓰인다.<br>이중화하려면 정책 규칙 서명자를 API user로만 채운다(콘솔 사용자와 섞을 수 없음).<br>서명 캐시(기본 켜짐)는 같은 메시지면 승인·서명을 건너뛸 수 있고, API로 낸 typed message에도 걸린다. | `TYPED_MESSAGE` 콜백 본문에 EIP-712 내용(`types`·`domain`·`message`)이 오는지 — 문서는 `extraParameters.rawMessageData`를 `RAW`용으로만 적는다.<br>서명할 해시를 받을 수 있는지 — `rawTx`는 따로 켜는 거래용 칸, EU 클라우드에선 안 온다.<br>서명 캐시를 끄면 매번 콜백을 거치는지.<br>`RETRY`: 응답 객체 문서는 재시도, 구조 문서는 "retry면 실패"로 다르다.<br>요금 — 공식 원문을 찾지 못했다. |

- 스마트 계정 주소마다 주소 감시 등록
  - 관찰: 감시 둘 다 `Active`(11-02 R10).
  - 확인 전: 주소 감시가 지갑 수 한도에 들어가는지.
- 온프렘
  - 시험은 SaaS sandbox만 했다. 온프렘에서 EIP-712 서명·주소 감시가 되는지는 확인 전.

## 4. BCM이 새로 만들 것

- userOp 작성기: nonce·callData·가스 추정·수수료·대납 정보, 해시 계산, 벤더 EIP-712 서명 요청
  - 관찰: 번들러 가스 추정에는 복원되는 임시 서명이 필요했다(11-02 R3, 11-03 R1).
  - 큰 uint는 10진 문자열로 넣는다(3절).
- 제출기: 번들러 또는 직접 `handleOps`
  - 직접이면 그 EOA의 nonce·가스·재전송도 BCM이 맡는다.
- 추적기: userOpHash → 영수증 → success, 가속 교체, reorg
- 계정 배포 관리: 주소 미리 계산, 첫 userOp에 팩토리 정보
  - 관찰: 첫 userOp 하나로 계정 생성과 이동이 함께 됐다(11-02 R3·R13, 11-03 R1).
- 입금 감지 연결
  - 보낸 주소는 벤더의 `from`·`sourceAddress`로 가린다(1절 "입금 판단의 보낸 주소").
- BCM 원장·수수료 기록: paymaster·EntryPoint 예치금으로 낸 가스
  - 관찰: 실패한 userOp도 계정 ETH는 가스만큼 줄었다(11-02 R4).
- CORE 계약 확인
  - 지금 송금 이벤트는 송금 하나에 체인 거래 하나다(`txHash`, 가속이면 `replacedTxHashes` — [asyncapi](../api/asyncapi.yaml)).
  - 4337이면 거래 하나에 userOp 여럿이 들어갈 수 있다 → 여러 송금이 같은 `txHash`를 가질 수 있다.
    - 관찰: 한 계정의 userOp 10개가 바깥 거래 하나에 들어갔다(11-03 R8).
  - userOpHash를 CORE에 줄지, 실패를 체인 status가 아닌 userOp success로 판단한다는 것을 어떻게 알릴지 CORE와 정한다.

## 5. 보안·운영

- 계정 코드·팩토리 감사 여부
- 주인 키 교체·유출 대응 절차
- 감시
  - EntryPoint 예치금
  - 번들러 EOA의 ETH
  - paymaster 예치금
- 체인 위 비상 정지(계정 규칙)를 둘지

## 6. 결정 전 시험

1. 같은 주소에서 주인 키 교체(Safe, Dfns 키 → Fireblocks 키) — 관찰(11-03 R1~R4)
2. 송금마다 다른 nonce 키로 병렬 제출 — 관찰(11-03 R6·R8). 같은 키 다음 순번을 앞 순번 대기 중에 받는지, 번들러 개수 한도는 못 봄
3. 스마트 계정이 보낸 입금의 보낸 주소 — 관찰(11-03 R10·R11)
4. Dfns 주소 감시의 입금 감지 지연·누락 — 지연은 관찰(11-03 주소 감시 R3: 블록 뒤 20~45초, 3회), 누락·재전송은 시험 전
5. 실패·가속(교체) — 실패는 관찰(11-02 R4·R5·R13), 가속은 시험 전
6. Dfns 정책이 userOp 서명의 금액·받는 주소를 보나 — 관찰(11-03 정책 R2·R4: 못 보고 늘 걸림). 승인 대기 경로는 시험 전
7. Fireblocks Co-Signer 콜백에 `TYPED_MESSAGE` 내용이 오나 — 시험 전(공용 Co-Signer로 볼 수 있음, 3절)

## 7. 추천 순서

1. Dfns 질문(미문의, 급하지 않음)
   - 주소 감시 개수·한도 — [DQ-43](../vendor/questions/wallet.md)
   - 웹훅 전달 시간 보장 — [DQ-44](../vendor/questions/webhooks.md)
   - 서비스 계정을 정책 승인자로 — [DQ-45](../vendor/questions/m5-policy.md)
2. AA 범위 결정(체인 RPC를 부르지 않는다는 결정 수정 포함)
3. 송금·입금 설계 수정 → 표 설계
