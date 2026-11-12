# Dfns + ERC-4337로 간다면 준비할 것 (검토 메모)

채택 결정이 아니다. AA 채택 범위를 정할 때 볼 판단·후보·남은 결정을 모은다.
- 사용자 결정(2026-11-05): 고객 입금 주소는 AA로 만들지 않음, EIP-7702 먼저, 4337은 나중 시험 때 다시 — [결정 초안](aa-decision-draft.md) '정함(11-05)' 절.
- 시험마다의 결과·그림: 정리본 [tests/erc4337.html](../vendor/tests/erc4337.html), 서명 정책·Co-Signer 콜백은 [tests/eip712.html](../vendor/tests/eip712.html)
- 동작 원리: [ERC-4337](../vendor/tests/erc4337.html) · [EIP-7702](../vendor/tests/eip7702.html)

목차
1. [한눈 요약](#1-한눈-요약)
2. [배경·낱말](#2-배경낱말)
3. [시험으로 알게 된 것 — 주제별](#3-시험으로-알게-된-것--주제별)
4. [서명 정책 — 금액·받는 주소 통제를 둘 곳](#4-서명-정책--금액받는-주소-통제를-둘-곳)
5. [고객 지갑을 AA로 할 때의 모양](#5-고객-지갑을-aa로-할-때의-모양--주인-키-하나-스마트-계정-여럿)
6. [BCM이 새로 만들 것](#6-bcm이-새로-만들-것)
7. [보안·운영](#7-보안운영)
8. [남은 시험·질문](#8-남은-시험질문)

## 1. 한눈 요약

지금까지 알게 된 것(관찰 — 시험마다 1회, 벤더 보장 아님)
- 두 벤더 키 모두 EIP-712 서명으로 4337 userOp가 실행됐다. 같은 Safe 주소에서 주인을 Dfns 키에서 Fireblocks 키로 바꿨다 → 3.1
- 실패한 userOp도 바깥 거래는 status 1, Dfns 상태 `Confirmed`였다. 실패는 `UserOperationEvent`로만 보인다 → 3.4
- 스마트 계정이 보낸 입금의 보낸 주소는 두 벤더 모두 스마트 계정이었다. Dfns 주소 감시 웹훅은 블록 뒤 20~45초에 왔다 → 3.5
- Dfns 정책은 userOp 서명·거래 서명·컨트랙트 호출 안쪽의 금액·받는 주소를 읽지 못하고 늘 걸렸다. Fireblocks는 문서·콘솔 화면만 봤다(규칙을 만들어 시험하지 않음) — Typed message 정책은 SafeOp의 `verifyingContract`만 거르고 금액·받는 주소는 거르지 못한다 → 4.1
- Safe v1.5.0 모듈 가드(시험 전용)는 userOp의 받는 주소·한도를 걸렀고, userOp로 규칙을 떼는 것을 막았다. 주인 `execTransaction`으로는 뗄 수 있었다(시뮬레이션) → 4.3

정할 것
- 어느 주소를 스마트 계정으로 하나
  - 안 1: 출금 Pool·옴니버스·운영 자금만
  - 안 2: 고객 입금 주소까지(모양은 5절)
  - 섞어 쓰기 안: 오래 쌓이는 주소만 스마트 계정, 입금 주소는 EOA
- 계정 구현·팩토리·EntryPoint 버전·번들러·가스·nonce 쓰는 법 → 3절 주제마다 "고를 것"
- 금액·받는 주소 통제를 둘 곳 → 4절
- "체인 RPC는 부르지 않는다" 결정 고치기 → 3.4
- CORE 계약(여러 송금이 같은 `txHash`, userOpHash) → 6절

다음 할 일
1. Dfns 질문(미문의, 급하지 않음) — 8절
2. AA 범위 결정(체인 RPC를 부르지 않는다는 결정 수정 포함)
3. 송금·입금 설계 수정 → 표 설계

## 2. 배경·낱말

- 전제: 키와 주소를 나눈다(주인 키를 바꿔도 주소는 그대로).
- 낱말(설명 문서 [ERC-4337](../vendor/tests/erc4337.html)과 같은 말)
  - 스마트 계정: 돈이 들어 있는 컨트랙트. 어떤 서명을 인정할지, 무엇을 실행할지를 계정 코드가 정한다.
  - userOp: 스마트 계정이 할 일을 적고 주인이 서명한 데이터. 체인 거래가 아니다.
  - 번들러: userOp를 모아 EntryPoint `handleOps`를 부르는 체인 거래(바깥 거래) 하나에 담아 올린다.
  - EntryPoint: userOp의 서명·가스비를 확인하고 계정에 실행시키는 체인 위 컨트랙트. 버전마다 하나.
  - 팩토리: 계정을 처음 만들어 주는 컨트랙트. 주소는 미리 계산된다.
  - paymaster: 가스비를 대신 내 주는 컨트랙트.
  - 예치금·선입금: 계정이 EntryPoint에 맡겨 둔 가스 돈이 예치금, 모자랄 때 검증 단계에서 계정이 EntryPoint로 보내는 돈이 선입금.
  - 가드·모듈 가드: Safe가 실행 앞뒤에 부르는 검사 컨트랙트(4.3).
- 표시
  - **관찰**: 아래 기록에 있음(R 번호)
  - **시험 전**: 아직 보지 않음
  - **확인 전**: 문서·회신 근거가 저장소에 없음
  - **(추론)**: 문서·관찰에 없는 판단
- 관찰 출처(직접 시험 기록)
  - 11-02: [aa-direct-test-2026-11-02.md](../vendor/questions/aa-direct-test-2026-11-02.md)(SimpleAccount, EntryPoint v0.8)
  - 11-03: [aa-direct-test-2026-11-03.md](../vendor/questions/aa-direct-test-2026-11-03.md)(Safe + Safe4337Module, EntryPoint v0.7, Base Sepolia)
  - 11-03 정책: [aa-policy-direct-test-2026-11-03.md](../vendor/questions/aa-policy-direct-test-2026-11-03.md)(Dfns `Wallets:Sign` 정책과 `Eip712` 서명)
  - 11-03 주소 감시: [aa-watch-direct-test-2026-11-03.md](../vendor/questions/aa-watch-direct-test-2026-11-03.md)(Dfns 주소 감시 웹훅 전달 시점)
  - 11-03 가드: [aa-guard-direct-test-2026-11-03.md](../vendor/questions/aa-guard-direct-test-2026-11-03.md)(Safe 가드·모듈 가드와 4337 경로, 시험 전용 가드)
  - 11-03 거래 정책: [tx-policy-direct-test-2026-11-03.md](../vendor/questions/tx-policy-direct-test-2026-11-03.md)(Dfns 정책과 거래 서명·컨트랙트 호출)
  - 11-03 Co-Signer: [cosigner-direct-test-2026-11-03.md](../vendor/questions/cosigner-direct-test-2026-11-03.md)(공용 Co-Signer 콜백 등록과 SafeOp 서명)
  - 11-04 감시: [dfns-watch-undeployed-direct-test-2026-11-04.md](../vendor/questions/dfns-watch-undeployed-direct-test-2026-11-04.md)(배포 안 한 Safe 계산 주소에 Dfns 주소 감시, 주소 계산 비교)
  - 여덟 기록 모두 근거 ID 등록 전이라 설계의 확정 근거가 아니다.

## 3. 시험으로 알게 된 것 — 주제별

판단에 쓰는 관찰만 주제별로 모은다. 시험마다 무엇을 했고 어떻게 됐는지는 정리본.

### 3.1 계정 구현·서명 경로·주인 교체

- 고를 것: 계정 구현
  - Safe(주인 교체·여러 서명) · Kernel·Nexus(ERC-7579) 등
  - 볼 것: 감사 여부, 주인 교체 지원
- 고를 것: 팩토리 — 구현 쪽 배포본 / 자체 배포
- 주인 교체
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
  - 한계: EIP-712여도 실제 동작(받는 주소·금액)은 `callData` 바이트 안에 있다 → 벤더 정책이 읽는지는 4.1.
- Dfns `Eip712` 요청
  - 관찰: `network`를 넣어야 서명됐다(11-02 R1).
  - 관찰: message의 uint를 JSON 숫자로 주면 2^53 이상에서 400 "overflow", 10진 문자열(2^53·2^64)이면 서명됐다. nonce 키를 쓰면 nonce는 2^64 이상이다(11-03 R9).
  - 관찰: userOp 서명 요청에 웹훅 `wallet.signature.requested`·`wallet.signature.signed`가 왔다(11-02 R1). Dfns에는 서명 요청만 남고 체인 거래는 Dfns 거래가 아니다(11-02 R3).

### 3.2 EntryPoint·번들러·가스

- 고를 것: EntryPoint 버전 — v0.7 / v0.8
  - 관찰: Safe4337Module v0.3.0의 `SUPPORTED_ENTRYPOINT()`는 v0.7이다(11-03 기록 머리).
  - 관찰: 계정이 계산한 해시와 로컬 EIP-712 해시가 같았다 — EntryPoint v0.8 `getUserOpHash`(11-02 R3), Safe4337Module `getOperationHash`(11-03 R1).
- 고를 것: 번들러 — 외부 서비스 / 자기 EOA로 `handleOps` 직접
  - 관찰: 공개 번들러가 실행이 되돌려질 userOp를 Sepolia에서는 거절, Base Sepolia에서는 받았다(11-02 R4·R13). 까닭은 모른다.
  - 관찰: 같은 서명된 userOp를 Dfns 지갑이 `handleOps`로 직접 보낼 수 있었다(11-02 R4).
  - 관찰: 키 없는 공개 엔드포인트는 짧은 시간에 약 25번 부르자 "Public API key rate limit exceeded"였다(11-03 R8).
- 고를 것: 가스 — 계정이 직접 / paymaster(외부·자체)
  - 나중 법정화폐 가스 대납 계획과 맞춘다.
  - 관찰: paymaster 없이 계정이 가스를 냈다(11-02 R3, 11-03 R1).
  - 관찰: 시험 뒤 EntryPoint에 계정 예치금이 남아 있었다(11-03 R5).
  - 관찰: 어떤 userOp 앞뒤로 계정 ETH 잔고 차이가 0이었다(11-02 R13, 11-03 R5). 예치금으로 냈는지는 확인 전.

### 3.3 nonce

- 고를 것: 송금마다 다른 nonce 키(순번 0)
- 관찰: 한 계정에서 키가 다른 userOp 5개·16개를 동시에 냈더니 모두 받아 실행됐다. 들어간 순서는 제출 순서와 달랐다(11-03 R6·R8).
- 관찰: Safe4337Module은 0이 아닌 nonce 키를 막지 않았다(11-03 R6).
- 관찰: 같은 키 순번 1~7을 순번 0과 동시에 내면 `AA25 invalid account nonce`로 거절됐다. 앞 응답을 받고 바로 다음 순번을 내면 받았다. 이때 앞 순번이 이미 블록에 들어갔는지는 가리지 못했다(11-03 R7·R8).
- 관찰: 한 계정에서 17개까지 개수로 거절된 것은 없었다. 한도는 보지 못했다(11-03 R8).
- 기대(시험 전): 같은 송금 두 번 실행을 체인이 막음, 가속은 같은 키·순번으로 교체.

### 3.4 결과 판단

- 관찰: 이동 둘 중 하나가 실패하는 userOp는 두 벤더 키·두 체인 모두 둘 다 움직이지 않았다(11-02 R4·R5·R13).
- 관찰: 실패한 userOp도 체인 거래는 status 1, Dfns 상태 `Confirmed`였다. 실패는 `UserOperationEvent` success false로만 보였다(11-02 R4).
- 그래서 영수증·로그를 읽을 노드·RPC가 필요하다.
- 지금 결정 "체인 RPC는 부르지 않는다"([carry-decisions.md](../carry/carry-decisions.md) 7절)와 부딪힌다 → AA 범위 결정 때 함께 고친다.

### 3.5 입금 감지와 보낸 주소

- 고를 것: 입금 감지 — Dfns 주소 감시 / 체인 직접 읽기
- 관찰: Dfns 주소 감시는 `Active`였고, 스마트 계정 주소의 잔고·이력(userOp 안 이동 포함)을 보였고 웹훅이 왔다. `blockchain-events` 조회는 빈 목록이었다(11-02 R10).
- 관찰: Base Sepolia 3회에서 주소 감시 웹훅(`transfer.confirmed`)은 블록 뒤 20~45초에 받았다. 같은 블록의 지갑 웹훅은 42~51초. 사건 시각은 둘 다 블록 뒤 약 3~4초였고, 늦은 것은 사건 뒤 보내기까지였다(11-03 주소 감시 R3·R4).
- 관찰: 주소 감시 이력의 시각은 블록 시각(`timestamp`) 하나뿐이다(11-03 주소 감시 R5).
- 관찰: Fireblocks에서는 스마트 계정 주소를 감시하는 API를 찾지 못했다. 받는 vault 쪽에는 `UNKNOWN` 출발 거래로 나왔다(11-02 R12).
- 문서(Dfns, 2026-11-04 확인): 주소 감시는 조직의 지갑 한도에 들어간다("count against your organization's wallet limit"). 최대 개수는 문서에서 찾지 못했다([Address watches](https://docs.dfns.co/core-concepts/address-watches)).
- 입금 판단의 보낸 주소
  - 관찰: 스마트 계정이 보낸 토큰 입금에서 벤더의 보낸 주소는 토큰 Transfer의 from(스마트 계정)이었고, 바깥 거래 from(번들러 EOA)이 아니었다 — Dfns 지갑 이력·웹훅 `from`, Fireblocks `sourceAddress`(11-03 R10~R12).
  - 관찰: Fireblocks `source.type`은 `UNKNOWN`(`name` "External")이었다(11-03 R11).
  - 그래서 BCM 스마트 계정끼리 이동이면 [deposit.md](sequences/deposit.md) 3.2절 5번(보낸 주소도 BCM)은 `sourceAddress`·`from`으로 가려야 한다. Fireblocks `source.type`으로는 BCM 주소인지 알 수 없다.
  - 바깥 거래 from은 입금 판단에 쓰지 않는다.

### 3.6 온프렘

- 시험은 SaaS sandbox·테스트넷 workspace만 했다. 온프렘에서 EIP-712 서명·주소 감시가 되는지는 확인 전.

## 4. 서명 정책 — 금액·받는 주소 통제를 둘 곳

정할 것 — 통제를 둘 곳:
- BCM의 userOp 작성기(6절)
- 벤더 정책(4.1). 승인 대기 요청을 풀어 보는 자동 승인자 포함 — Dfns 서비스 계정 승인자는 이 sandbox에서 켜져 있지 않음(11-03 정책 R7)
- Fireblocks Co-Signer 콜백(4.2)
- 계정 규칙(체인 위, 4.3)

### 4.1 벤더 정책

- 관찰(Dfns, `Eip712` 서명): 금액 한도(`TransactionAmountLimitNominal`)·받는 주소 허용 목록 규칙(Block)에서 SafeOp `Eip712` 서명은 금액·주소와 관계없이 모두 막혔다(11-03 정책 R2·R4). 같은 정책에서 Transfer API는 규칙대로 갈렸다(11-03 정책 R3·R5).
- 관찰: 지갑 id로 건 정책이 키 서명 요청에도 걸렸다(11-03 정책 R1).
- 문서(Dfns): 이 규칙들은 값 이동만 보고, 서명 요청은 값을 뽑지 못해 늘 걸린다(fail closed). `Eip712`·`Hash` 서명만을 위한 규칙 종류는 없다.
- 그래서 주인 키 지갑에 금액·받는 주소 규칙을 걸면 모든 userOp 서명이 막히거나(Block) 모두 승인 대기가 된다(`RequestApproval`, 시험 전).
- 관찰(Dfns, 11-03 거래 정책): 받는 주소 허용 목록·금액 한도(Block)에서
  - 거래 서명(`kind` `Transaction`)은 단순 ETH 송금까지 모두 막혔다 — "cannot be inferred from a signature request"(R2·R4).
  - Broadcast 단순 ETH 송금은 받는 주소 규칙대로 갈렸다(R3).
  - Broadcast USDC `transfer` 직접 호출·Safe `execTransaction`은 받는 주소·금액과 관계없이 막혔다 — "does not appear to be a simple value transfer", "Evaluating the amount on a transaction request is not supported yet, only supported on a transfer request."(R2~R4).
  - Transfer API는 규칙대로 갈렸다(R2·R4).
- 문서(Fireblocks, 2026-11-03 확인, 시험 전 — 공유 workspace라 정책을 바꾸는 시험은 하지 않음)
  - `CONTRACT_CALL` 규칙은 대상 컨트랙트(허용 목록)·함수로 거른다. 함수 인자(받는 주소·토큰 수량)로 거르는 칸은 문서에서 찾지 못했다([Configure Policies](https://developers.fireblocks.com/reference/configure-transaction-authorization-policy)).
  - `TYPED_MESSAGE` 규칙에 칸 단위 거르기(Message parameters)가 있다 — "choose a specific parameter from the message type and set the value it must match". Early Access, 플랫폼 preset은 Hyperliquid·OpenSea·Blur(mainnet), "Support for additional platforms, including Safe, is planned." Blockchain type을 EVM으로 고르면 Platform 칸이 생기고, 플랫폼을 고르면 그 플랫폼의 operation·destination 칸이 나온다([Typed Message policy rules](https://support.fireblocks.io/hc/en-us/articles/27421604639900-Typed-Message-policy-rules), 사본 2026-05-19).
- 관찰(Fireblocks 콘솔 화면, 2026-11-03 사용자 — 규칙은 만들지 않음)
  - Typed message 규칙의 Platform 목록에 Any·OpenSea·Blur·Safe·Hyperliquid가 있다. Safe를 고르면 Operation에 SafeTx·SafeOp·SafeMessage가 있다 — 위 문서의 "Safe … is planned"와 다르다.
  - "Add message parameters"는 Platform을 고른 뒤에만 보인다.
  - Message parameters 창에 보인 칸은 Verifying Contract(EIP-712 domain의 `verifyingContract`) 하나이고, 값은 화이트리스트 컨트랙트·외부 주소에서 고른다.
  - Platform Safe·Operation SafeOp를 고른 뒤에도 칸은 Verifying Contract 하나뿐이었다(`to`·`value`·`data`·`callData` 없음) → 금액·받는 주소는 거르지 못한다.
- 확인 전: 테스트넷에서 이 규칙이 서명 요청을 실제로 가르는지(아래 표).
- 관찰(11-03 Co-Signer R9): Platform Safe·Operation SafeOp 규칙에 걸린 서명 요청에서 Fireblocks가 만든 정책 칸은 `dst` = `executeUserOp`의 `to`(토큰 컨트랙트), `amount` = uint256 최대였다 — 안쪽 `transfer`의 받는 주소·금액은 정책이 보지 못한다.

| 후보 | 좋은 점 | 단점·트레이드오프 | 확인 전 |
|---|---|---|---|
| Dfns 송금 API + 금액·받는 주소 규칙 | 규칙대로 갈림(위 관찰).<br>자산 단위 한도(`TransactionAmountLimitNominal`)가 된다. | EOA 송금만 — 스마트 계정 안쪽 송금에는 쓸 수 없다. | 온프렘에서 같은 규칙이 되는지. |
| Dfns 거래 서명·Broadcast + 같은 규칙 | Broadcast 단순 ETH 송금은 받는 주소를 읽었다(위 관찰). | 거래 서명·Broadcast 토큰 `transfer`·컨트랙트 호출은 늘 막힘(위 관찰) → 4337·Safe 경로에 걸면 모든 요청이 막히거나 승인 대기가 된다(승인 대기는 시험 전). | `FunctionCall`·`UserOperations` 경로.<br>승인 대기 경로. |
| Dfns 규칙 + 지갑 태그로 범위 좁히기 | 스마트 계정 주인 키 지갑만 정책에서 뺄 수 있다(문서). | 빠진 지갑은 벤더 쪽 금액·주소 제한이 없다 → BCM·체인 위 규칙에만 기댄다. | 시험 안 함(문서에 있음). |
| Fireblocks `CONTRACT_CALL`(대상 + 함수) | 대상 컨트랙트·함수 이름으로 거른다(문서). | 인자(받는 주소·수량) 조건을 찾지 못했다.<br>4337 userOp 서명(`TYPED_MESSAGE`)에는 해당 없음 — 주인이 `execTransaction`을 직접 보낼 때만. | 중첩 calldata(Safe `data`) 안 함수까지 보는지. |
| Fireblocks `TYPED_MESSAGE` + Message parameters | 메시지 칸 값으로 거른다(문서, EA).<br>SafeOp를 고를 수 있고 `verifyingContract`를 화이트리스트 주소로 제한할 수 있다(위 콘솔 관찰). | Early Access.<br>Platform을 골라야 쓸 수 있다.<br>SafeOp에서도 칸은 Verifying Contract 하나 — Safe4337Module 주소만 허용·차단할 뿐, 안쪽 받는 주소·금액은 못 거른다(위 콘솔 관찰). | 테스트넷 workspace에서 이 규칙이 서명 요청을 실제로 가르는지(시험 전).<br>같음 말고 다른 비교. |

### 4.2 Fireblocks API Co-Signer 콜백

문서 근거(2026-11-03 확인). 콜백 본문(R9)과 승인 → 서명 완료(R11)를 1회씩 봤고, 거절·무응답·`RETRY`는 시험하지 않음.
- 관찰(11-03 Co-Signer)
  - 공용 Co-Signer 콜백은 콘솔에서 직접 등록을 요청할 수 있고, 적용에는 workspace owner 승인이 필요했다. 승인 전 읽기 API 응답에는 `callbackHandler` 항목이 없었다(R1).
  - 그 사이 SafeOp `TYPED_MESSAGE`는 우리 API user 서명으로 `COMPLETED`됐다(R4). 콜백을 거치지 않았다는 것은 추론이다 — 콜백 서버 기록은 보지 못함.
  - 정책에 Platform Safe·Operation SafeOp·서명자 Initiator 규칙을 둘 수 있었다(R3).
  - 서명 캐시: 같은 SafeOp를 다시 요청하자 앞 서명이 0.2~0.4초 만에 그대로 돌아왔고, 정책의 서명자를 바꾼 뒤에도 같았다(R7). 콜백을 거치지 않았다는 것은 추론.
  - 서명자를 콜백이 걸린 다른 API user로 바꾼 새 메시지는 `FAILED`/`AUTHORIZATION_FAILED`(R8) — 사용자 관찰: 그 콜백 서버가 배포돼 있지 않은 것으로 보임, 그래서 닿지 못했다는 것은 추론.
  - 콜백 서버 배포 뒤: 콜백 본문 `extraParameters.rawMessageData`에 SafeOp EIP-712 `types`·`domain`·`message`가 요청과 같게 왔다(`callData` 포함). 서명할 해시 칸은 없었다(R9, 1회).
  - Fireblocks가 본문에 붙인 정책 칸은 SafeOp 겉만 풀었다 — `dst` = `executeUserOp`의 `to`(토큰 컨트랙트), `amount` = uint256 최대. 안쪽 `transfer`의 받는 주소·금액은 들어가지 않았다(R9).
  - 콜백 서버를 고친 뒤 새 메시지: 콜백이 `APPROVE`(요청 받은 뒤 약 0.08초)하고 서명 `COMPLETED`, 생성부터 약 9초. 서명은 SafeOp EIP-712 digest에 대해 시험 vault 주소로 복원됐고, 서명자 API user가 달라도 같은 vault 키였다(R11). 그 SafeOp의 Safe 주인은 Dfns 키라 이 서명은 그 Safe에서 쓸 수 없다 — 콜백 승인·서명 생성·로컬 복원까지만 확인.
  - R9 요청은 `AUTHORIZATION_FAILED`였다 — 콜백 서버가 승인 판단 뒤 DB 저장에서 실패했고(사용자 로그 확인), 예외 처리로 `requestId` 없는 `REJECT`를 돌려줘 무효 응답이 된 것으로 본다(R10).
- 조건
  - 콜백 서버는 요청 JWT를 공용 Co-Signer 공개키(공식 문서에 있음)로 검증해야 한다. 다른 Co-Signer용 키로 검증하는 서버를 등록하면 검증 실패로 `REJECT` → 그 API user의 서명 요청이 모두 `CANCELLED`될 수 있다(추론). 11-03에 등록하려던 서버의 로컬 요청 검증키 파일은 공용 Co-Signer 키와 해시가 달랐다(R2, 배포본은 확인 전).
  - 응답 서명키는 RSA 2048(문서: "Only RSA 2048 bit keys are supported"). 11-03에 등록하려던 공개키는 4096이었다(R2).
  - 저장 실패·예외에도 `requestId`를 담은 유효 응답을 돌려준다(문서 응답 칸: `action`·`requestId`, `rejectionReason`(선택)). 판단 응답은 저장과 떼어, 저장을 응답 뒤로 두거나 저장이 실패해도 응답이 나가게 한다. 11-03 시험에서 저장 실패 → `requestId` 없는 `REJECT` → `AUTHORIZATION_FAILED`였다(R10).
- 동작: Co-Signer와 짝지은 API user의 서명·승인 요청마다 우리 콜백 서버에 묻고, 승인해야 서명한다. 콜백 본문 `operation` 값에 `TYPED_MESSAGE`·`RAW`가 있다.
- 문서: [Approve transactions](https://developers.fireblocks.com/reference/approve-transactions) · [Response object](https://developers.fireblocks.com/reference/response-object) · [Co-Signer architecture](https://developers.fireblocks.com/cosigners/overview/cosigner-architecture-overview) · [Secure communication](https://developers.fireblocks.com/reference/cosigner-callbackhandler-secure-communication-authentication) · [Caching signatures](https://developers.fireblocks.com/reference/caching-signatures) · [High availability](https://developers.fireblocks.com/cosigners/operations/multiple-cosigners-high-availability) · [Operate](https://developers.fireblocks.com/cosigners/operations/api-cosigner-operate) · [Communal Co-Signer](https://developers.fireblocks.com/cosigners/overview/use-communal-cosigner)

| 좋은 점 | 단점·트레이드오프 | 확인 전 |
|---|---|---|
| 콜백 본문에 SafeOp 전체(`callData` 포함)가 왔다(11-03 Co-Signer R9) → 콜백이 `callData`를 풀어 받는 주소·금액을 TAP 밖에서 우리 코드로 검사할 수 있다(추론, 시험 전).<br>30초 안에 답이 없거나 잘못된 응답이면 `FAILED`(`AUTHORIZATION_FAILED`) — 자동 서명하지 않는다.<br>`REJECT`면 `CANCELLED`(`REJECTED_BY_USER`), 다른 서명자로 넘어가지 않는다.<br>공개키 인증 방식을 고르면 요청·응답 모두 JWT 서명(콜백 쪽 키 RSA 2048), 운영은 HTTPS. 인증서 방식은 JSON을 주고받는다.<br>테스트넷·Sandbox workspace는 Fireblocks 공용 Co-Signer에 우리 콜백을 붙여 시험할 수 있다. | 콜백 서버가 죽으면 그 API user의 서명이 모두 `FAILED`로 멈춘다. 이중화 권장 문구는 Co-Signer에만 있다.<br>응답 한 번 30초 제한, `RETRY`면 기본 3분 간격·20번·총 60분(Support로 총 48시간까지 조정).<br>enclave 장비(Intel SGX·AWS Nitro·Google Confidential Space) 운영, 2대 이상 권장. SGX가 가장 느리다.<br>콜백 키·인증서 교체가 까다롭다 — 새 값을 넣어도 기존 값이 유지되거나, 재등록·전체 재설치가 필요할 수 있다.<br>콜백 요청 서명 키는 Co-Signer 하나에 하나, 짝지은 API user 모두에 쓰인다.<br>이중화하려면 정책 규칙 서명자를 API user로만 채운다(콘솔 사용자와 섞을 수 없음).<br>서명 캐시(기본 켜짐)는 같은 메시지면 승인·서명을 건너뛸 수 있고, API로 낸 typed message에도 걸린다 — 관찰: 정책의 서명자를 바꾼 뒤에도 같은 SafeOp는 앞 서명이 돌아왔다(11-03 Co-Signer R7). | 본문 칸을 공식 계약으로 유지하는지 — 문서는 `extraParameters.rawMessageData`를 `RAW`용으로만 적는다(R9는 1회 관찰).<br>서명할 해시는 본문에 없었다(R9) — 콜백이 승인한 내용과 실제 서명 대상이 같다는 보장.<br>콜백이 `callData`를 풀어 거르는 것, `REJECT`·무응답·`RETRY` 동작(시험 전).<br>서명 캐시를 끄면 매번 콜백을 거치는지 — 콘솔에서 캐시 설정을 찾지 못함(문서: Support에 요청).<br>`RETRY`: 응답 객체 문서는 재시도, 구조 문서는 "retry면 실패"로 다르다.<br>요금 — 공식 원문을 찾지 못했다.<br>앞선 시도(R1~R8)는 본문을 보지 못했다 — 공용 Co-Signer 등록은 owner 승인 전에 취소(등록하려던 서버의 로컬 요청 검증 공개키 파일은 공용 Co-Signer 키와 해시가 달랐다, 배포본은 확인 전), 다른 API user 쪽은 콜백 서버 미배포로 보임(사용자 관찰). 본문은 R9에서 1회 봤다. 질문 [FQ-28~31](../vendor/questions/m5-policy.md). |

#### 기존 콜백 API user로 콜백 본문 보기(시험 안, 읽기만 2026-11-03)

- 관찰(읽기 API·콘솔 화면, 설정 변경 없음)
  - 공유 workspace에 콜백이 이미 걸린 Signer API user가 있다(이하 "기존 콜백 API user"). [Customer] PoC용 AWS Nitro Co-Signer와 짝이고, 콜백 URL은 그 PoC 콜백 서버(내부망 ALB)다.
  - 우리 API user는 Fireblocks 공용 Co-Signer와 짝이고 콜백이 없다.
  - 콘솔 Typed message 규칙의 Signer는 Initiator·Users 중에서 고른다. Request approval의 승인자로는 사용자·API key·그룹을 고를 수 있고, Threshold·"Transaction initiator can approve"가 있다.
  - 화이트리스트(Contract·External)에 주소를 더할 수 있다. 서명 캐시 설정은 콘솔에서 찾지 못했다(사용자 확인).
- 관찰(그 PoC 콜백 서버 코드, 저장소 밖에서 읽기만 — 배포본과 같은지는 확인 전)
  - 서명 요청은 `operation`별 검사 없이, 정상 처리되면 `APPROVE`한다. 처리 중 예외(JWT 확인 실패·저장 실패 등)면 `REJECT`한다.
  - 요청 본문 전체를 로그(stdout)와 DB 표 한 줄(`raw_payload` 칸)에 남기고, PoC 관리 화면에서 본문을 볼 수 있다.
  - 그 저장소의 Fireblocks API 키는 우리 API user의 것이다. 기존 콜백 API user의 키·비밀은 없다.
- 시험 안: 정책 규칙 하나만 더한다 — Typed message, Initiator = 우리 API user, Source = 시험 vault, Blockchain type EVM, Platform Safe·Operation SafeOp(또는 비움), Allow, Signer = Users[기존 콜백 API user]. 그 뒤 SafeOp `TYPED_MESSAGE` 하나를 낸다 → 콜백 서버를 바꾸지 않고 본문이 그 서버 기록에 남는다(추론).
  - 기존 콜백 API user를 Initiator로 쓰는 안은 그 키가 없어 할 수 없다.
- 자동 승인자(Request approval에 API key 승인자)
  - 문서: 승인 요청은 Non-Signing Admin·Approver API user의 Co-Signer 콜백으로 온다 — 서명 요청과 같은 길이다("whenever a signing request (for Signer or Admin API users) or an approval request (for Non-Signing Admin or Approver API users) is triggered" — [Co-Signer architecture](https://developers.fireblocks.com/cosigners/overview/cosigner-architecture-overview)). 콜백이 없으면 Co-Signer가 모두 승인한다.
  - 공식 OpenAPI(2026-11-03)에는 거래를 승인하는 REST 엔드포인트가 없다 → API key 승인자도 Co-Signer 콜백으로만 판단한다(추론).

| 좋은 점 | 단점·트레이드오프 | 확인 전 |
|---|---|---|
| 콜백 서버·Co-Signer를 새로 두지 않고 규칙 하나로 `TYPED_MESSAGE` 콜백 본문을 볼 수 있다(추론).<br>본문 전체가 로그·DB에 남는다(코드). | 다른 팀이 운영하는 Co-Signer·콜백 서버를 거친다 — 그 팀 동의가 필요하다.<br>그 콜백은 정상 처리되면 검사 없이 승인한다 — 시험 규칙이 걸린 동안 시험 vault의 SafeOp 서명은 검사 없이 나간다.<br>기록을 보려면 그 팀의 DB·로그·관리 화면 접근이 필요하다.<br>정상 승인 경로(본문·`APPROVE` 응답 기록·뒤의 서명 결과)만 볼 수 있다 — 거절·무응답·`RETRY`를 골라 시험하는 것은 콜백을 바꾸지 않고는 어렵다. | 배포된 콜백 서버가 읽은 코드와 같은지(이미지 태그 `latest`).<br>우리가 그 기록을 볼 수 있는지(DB 연결 정보는 저장소 밖 파일에 있으나 배포 설정과 다름, 접속 시험 안 함).<br>Signer = Users로 정한 API user의 Co-Signer가 시험 vault 키로 서명하는지(시험 전). |

### 4.3 계정 규칙(체인 위, Safe 가드·모듈)

문서·소스 근거(2026-11-03 확인), 시험 전용 가드로 1회 시험.
- userOp 경로(Safe4337Module v0.3.0): EntryPoint → Safe 폴백 → 모듈 `validateUserOp`(주인 threshold 서명 확인, 선입금은 `execTransactionFromModule`) → `executeUserOp`·`executeUserOpWithErrorString` → Safe `execTransactionFromModule(ReturnData)`. `operation`은 userOp가 정한다(Call·DelegateCall).
- 거래 가드(`setGuard`)는 `execTransaction`만 검사한다. 모듈 실행을 검사하는 모듈 가드(`setModuleGuard`, `checkModuleTransaction`·`checkAfterModuleExecution`)는 Safe v1.5.0에서 생겼다. v1.4.1 `ModuleManager`에는 가드가 없다.
- 규칙 변경(`setGuard`·`setModuleGuard`·`enableModule`·`disableModule`·`changeThreshold`·주인 변경)은 Safe 자신의 호출만 받는다(`authorized`). 모듈 실행으로 Safe 자신을 부르면 통과한다(추론) → 주인 threshold 서명 userOp로 규칙을 뗄 수 있다(추론).
- Safe4337Module 지원: "Safe 1.4.1 or newer", v0.3.0은 EntryPoint v0.7. v1.5.0과 함께 쓴다는 공식 언급은 찾지 못했다.
- 관찰: v1.4.1 거래 가드(모두 거부)를 건 상태에서 주인 `execTransaction`은 막혔고(시뮬레이션) userOp 송금은 실행됐다. 가드를 거는 것·떼는 것도 userOp로 됐다(11-03 가드 R1).
- 관찰: Safe v1.5.0 + Safe4337Module v0.3.0으로 계정 생성·송금 userOp가 실행됐다(11-03 가드 R2).
- 관찰: v1.5.0 모듈 가드(시험 전용)를 건 뒤, 받는 주소 허용 밖·한도 넘음 userOp는 번들러 가스 추정에서 가드 사유로 거절됐다. 고정 가스로 그대로 내면 블록에 들어가 success false, 토큰은 그대로, 가스는 예치금에서 나갔다(11-03 가드 R4·R5).
- 관찰: 선입금 송금이 나는 userOp에서도 가드(전역 저장소 칸을 읽음)를 지나 실행됐고, 이 공개 번들러는 거절하지 않았다(11-03 가드 R4).
- 관찰: userOp로 `setModuleGuard(0)`·`setGuard(0)`·`disableModule`·DelegateCall은 모듈 가드에 막혔다. 주인 서명 `execTransaction(setModuleGuard(0))`은 시뮬레이션에서 성공했다(11-03 가드 R6·R7).
- 문서·소스: [Safe v1.5.0 ModuleManager](https://github.com/safe-global/safe-smart-account/blob/v1.5.0/contracts/base/ModuleManager.sol) · [CHANGELOG](https://github.com/safe-global/safe-smart-account/blob/v1.5.0/CHANGELOG.md) · [Safe4337Module v0.3.0](https://github.com/safe-global/safe-modules/blob/4337/v0.3.0/modules/4337/contracts/Safe4337Module.sol) · [Allowance Module v1.0.0](https://github.com/safe-global/safe-modules/blob/allowances/v1.0.0/modules/allowances/README.md) · [Zodiac Roles v2](https://github.com/zodiaceco/zodiac-modifier-roles-v2) · [Zodiac Delay](https://github.com/gnosisguild/zodiac-modifier-delay) · [ERC-7562](https://eips.ethereum.org/EIPS/eip-7562) · [ERC-7579](https://eips.ethereum.org/EIPS/eip-7579)

| 후보 | 좋은 점 | 단점·트레이드오프 | 확인 전 |
|---|---|---|---|
| 거래 가드 (`setGuard`, v1.3.0~) | Safe 코어 기능.<br>`execTransaction`의 `to`·`value`·`data`·`operation`을 모두 본다. | userOp 경로(모듈 실행)에 걸리지 않는다(위 관찰) — 복구 길이자 우회로다(추론).<br>잘못된 가드는 Safe 실행을 막는다("a broken guard can cause a denial of service").<br>실행마다 외부 호출 2번(가스 수치는 찾지 못함).<br>Safe 예제 가드는 운영용이 아니다. | 위 관찰로 확인됨 — 남은 것 없음. |
| 모듈 가드 (`setModuleGuard`, v1.5.0) | userOp 실행과 선입금 송금 모두 `execTransactionFromModule(ReturnData)`를 지난다 → userOp를 체인 위에서 거르는 Safe 코어 수단.<br>`to`·`value`·`data`·`operation`·`module`을 받는다. | v1.5.0에만 있다 — v1.4.1 Safe는 `SafeMigration`을 쓰는 주인 서명 delegatecall 거래로 올려야 한다.<br>잘못된 모듈 가드는 모듈 실행을 막는다.<br>모듈 실행마다 가드 호출 2번(앞·뒤)이 더해지고 선입금 송금에도 걸린다(가스 수치는 찾지 못함).<br>선입금 송금이 검증 단계(`validateUserOp`)에서 돌므로 가드도 검증 단계에서 돈다 — ERC-7562 저장소 규칙에 걸리면 번들러가 거부할 수 있다(추론).<br>거부 위치에 따라 결과가 다르다(추론): 선입금 송금 중 가드 revert는 `validateUserOp` 실패(번들러 시뮬레이션에서 거절), 실행 중 가드 revert는 블록에 들어간 userOp 실패(가스 씀). 서명 확인 자체에는 가드가 없다.<br>`execTransaction`은 모듈 가드를 거치지 않는다 — 주인 threshold 서명 거래로 `setModuleGuard(0)`을 불러 규칙을 뗄 수 있다(추론). 이 길이 복구 길이자 해제 길이다.<br>받는 주소 허용 목록·한도 가드의 공식·감사 구현은 찾지 못했다 — 직접 만들면 감사 밖. | 동작·거름·규칙 떼기 막음은 위 관찰에서 확인됨.<br>다른 번들러가 ERC-7562 저장소 규칙으로 거절하는지, 선입금 송금을 가드가 거부할 때.<br>강제 통제가 목적이면 `execTransaction` 쪽(거래 가드·변경 지연·복구 길)까지 함께 정해야 하는지. |
| Allowance Module (safe-modules allowances v1.0.0) | 공식, 감사(G0·Ackee·Certora, "All findings were addressed.").<br>Safe·토큰·위임자별 한도, 분 단위 자동 재충전. | 위임자에게 쓸 권리를 더 주는 장치 — 주인 서명 userOp는 이 모듈을 거치지 않는다(추론).<br>받는 주소 제한이 없다.<br>재충전 간격은 `uint16` 분(최대 65535분, 약 45일).<br>Safe·위임자·토큰 조합당 송금 최대 65534번 — 소스 주석·검사 기준, README는 2^16으로 적는다. 다 쓰면 다른 위임자가 필요하다.<br>재충전은 마지막 리셋부터 센다.<br>`setAllowance`는 쓴 양(`spent`)을 바꾸지 않는다. | 4337 Safe를 금고 Safe의 위임자로 두는 2단 구성이 동작하는지(공식 설명 없음). |
| Zodiac Roles Modifier v2 | 함수 인자 조건(`EqualTo`·`Or`)으로 ERC-20 받는 주소 제한, `WithinAllowance` 한도(`period`·`refill`·`maxRefill`).<br>감사 4건(G0·Omniscia), Base·Base Sepolia 배포. | 역할 멤버(모듈)의 호출만 제한한다 — 주인 `execTransaction`·Safe4337Module 경로는 거치지 않는다(추론) → 금고 Safe와 4337 Safe를 나누는 2단 구성, 주소·운영이 는다(추론).<br>다음 판 v3는 운영판 전.<br>가스 수치는 찾지 못했다. | 4337 Safe를 멤버로 둔 구성의 공식 예는 찾지 못했다. |
| Zodiac Delay Modifier (규칙 변경 지연) | 감사(G0, 2021-09), 쿨다운·만료, 누구나 `executeNextTx`로 실행. | 모듈이 낸 거래만 늦춘다 — 주인 `execTransaction`·4337 경로는 지연 없음(추론) → 직접 변경을 가드로 막아야 하고, 그 가드가 다시 잠김 위험이 된다(추론).<br>거래는 차례대로 실행 — 앞이 막히면 뒤가 기다린다.<br>owner가 nonce를 올려 거래를 건너뛸 수 있다.<br>owner가 `setTxCooldown`으로 지연을 줄일 수 있다(0도 막지 않음, 실행 때 현재 값을 씀).<br>지연 경로를 지나는 규칙 변경은 쿨다운만큼 느려진다(추론). | Delay + 가드로 Safe 설정 변경만 늦추는 공식 예는 찾지 못했다.<br>Delay owner를 누가 맡고, 그 설정 변경도 지연·가드로 통제할지. |
| threshold 2 이상 | 4337 경로도 같은 `checkSignatures`를 쓴다 → 주인 키 하나로는 규칙을 떼지 못한다(추론). | 모든 userOp에 서명 둘 — 서명 경로·지연이 는다(추론). | 주인 키 하나가 뚫렸을 때의 구성을 설명한 공식 문서는 찾지 못했다. |
| (비교) ERC-7579 hook (Kernel·Nexus) | 명세: hook을 쓰면 `execute`·`executeFromExecutor` 모두에서 불러야 한다(MUST). Nexus v1.2.0은 `executeUserOp`·`uninstallModule`·`upgradeToAndCall`에도 건다. | hook은 선택 사항(OPTIONAL), 모듈 설치·제거 hook은 권장뿐 — 구현마다 다르다.<br>Kernel v3.3은 hook이 검증기·실행기마다 따로 붙는다.<br>`preCheck`·`postCheck`가 revert하면 계정 실행이 막힌다(명세 보안 절: 믿을 수 없는 hook은 서비스 거부).<br>ERC-7579는 Draft. Kernel·Nexus로 바꾸면 지금 시험한 Safe 구성에서 계정 종류를 바꾸는 일이다(추론). | hook이 실행을 막을 때의 복구 길.<br>Safe7579 어댑터는 이번 조사 범위 밖. |

## 5. 고객 지갑을 AA로 할 때의 모양 — 주인 키 하나, 스마트 계정 여럿

보류(2026-11-05): 고객 입금 주소는 AA로 만들지 않는다 — 5.1·5.2 포함 이 절은 고객 입금 주소에 쓰지 않는다.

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
| 잔고·nonce | 계정마다 따로다([ERC-4337](../vendor/tests/erc4337.html)). |
| 서명 | 서명하는 해시에 sender가 들어간다 → A용 서명을 B에 쓸 수 없다([ERC-4337](../vendor/tests/erc4337.html)).<br>시험 전. |
| 주인 EOA | ETH·체인 거래가 필요 없다.<br>관찰: 주인 Dfns 지갑의 Base Sepolia ETH는 0이었고, 그 키로 서명한 userOp가 실행됐다(11-03 R13). |
| 바깥 거래 | 여러 계정의 userOp를 바깥 거래 하나에 실을 수 있다. 성공·실패는 userOp마다 따로다([ERC-4337](../vendor/tests/erc4337.html)).<br>관찰: 한 계정의 userOp 여럿이 바깥 거래 하나에 들어갔다(11-03 R6·R8). 여러 계정 섞임은 시험 전. |

좋은 점
- 벤더 키는 적게, 주소는 많이.
- 주소 미리 만들기 부담이 줄어든다 — 주소는 팩토리로 계산만 한다.
  - 관찰: 배포 전 계산한 주소로 자금을 받았고, 첫 userOp에서 배포됐다(11-03 T1·R1).

조심할 점
- 키 하나 유출 = 그 키의 계정 전체 → 키 나누기(계정 묶음마다 키), 계정 규칙(한도 등, 4.3).
- 키 교체는 계정마다 한 건씩 N건이다.
  - 관찰: 주인 교체는 그 계정의 userOp 하나였다(11-03 R2).
  - 여러 계정의 키를 한 곳에서 바꾸는 keystore 방식은 제안 단계다. 확인 전.
- 첫 사용 때 배포 비용이 든다. 한 번도 꺼내지 않은 계정은 배포하지 않아도 된다.
  - 관찰: Base Sepolia에서 계정 생성 + 이동 userOp 가스 비용 약 0.0000027 ETH, 이동만 약 0.0000009 ETH(11-03 R1·R3).
- 입금 감지는 계정마다 등록한다(3.5).
- 한 키에 서명이 몰린다 → 벤더 서명 처리량 확인 전.

지금 BCM 주소 방식과 비교: 지금은 고객 주소마다 벤더 지갑을 미리 만들어 재고로 둔다(Fireblocks vault, Dfns HD 파생 지갑). 이 모양이면 벤더 쪽은 주인 키 몇 개, 주소는 계산만 한다.

### 5.1 스마트 계정 입금 주소 미리 만들기·고객 연결

재료
- 팩토리 주소(SafeProxyFactory v1.5.0)
- 계정 원본(SafeL2 v1.5.0)
- 계정 설정값: 주인 주소 목록·threshold·4337 모듈(SafeModuleSetup으로 모듈 켜기, fallback handler = Safe4337Module)
- 번호 salt
- 주소마다 바뀌는 것은 salt 하나다.

계산
- CREATE2(EIP-1014): 같은 재료 = 같은 주소.
- BCM 안에서 계산한다. 체인·벤더 호출 없음.
- 관찰: 공식(CREATE2)으로 직접 계산한 주소와 팩토리 `createProxyWithNonce` `eth_call` 주소가 같았다(11-04 감시 R1). `proxyCreationCode`는 팩토리에서 읽었다.

재고 저장
- 칸: 주소·네트워크·salt·주인 주소·팩토리·원본 버전·계정 설정값 원문(initializer — 주인 목록·threshold·모듈 설정)·상태(재고 / 연결됨 / 계정 만들어짐)
- 재료를 잃으면 계정을 못 만들어 그 주소의 돈을 못 꺼낸다.

고객 연결
- 지금 설계와 같은 흐름: 주소 미리 생성 + 재고 연결([account.md](sequences/account.md) 3절).

지금 방식과 비교

| | 지금(벤더 지갑 재고) | 스마트 계정 주소 |
|---|---|---|
| 만드는 곳 | 벤더 — Fireblocks bulk vault·토큰 wallet, Dfns bulk·하나씩([account.md](sequences/account.md) 3절) | BCM 안 계산 |
| 한도 | 벤더 API 호출·bulk 작업을 따른다 | 계산에는 벤더 한도 없음. Dfns 주소 감시는 지갑 한도에 들어간다(문서, 3.5) |
| 저장할 것 | 벤더 자원 id(vault id·지갑 id)·주소 | 위 재고 칸(재료 전부) |
| 벤더가 주소를 아나 | 안다(벤더 지갑) | 모른다 — 주소 감시를 걸면 Dfns만 안다(5.2) |

벤더 API가 쓰이는 곳
- 주인 키 만들기(처음 한 번)
- 입금 감지(Dfns 주소 감시)
- 서명
- 비밀키는 벤더 밖으로 나오지 않는다. 주소 계산에는 주인 주소만 쓴다.

확인된 것·확인 안 한 것
- 관찰: 배포 전 계산한 주소에 먼저 입금 → 첫 userOp에서 계정 생성과 이동(11-03 T1·R1, 11-03 가드 T6·R2).
- 확인 안 함: 계정 없는 주소에 입금이 오래 쌓인 뒤 계정을 만들고 꺼내는 순서.
- 확인 안 함(추론): 체인마다 같은 주소 — 팩토리·원본이 체인마다 같은 주소에 있고 재료가 같을 때.

### 5.2 벤더가 주소를 모를 때 생기는 일

- 입금 감지
  - 관찰: Dfns 주소 감시로 스마트 계정 주소의 잔고·이력·웹훅을 받았다(11-02 R10).
  - 문서: 주소 감시는 지갑 한도에 들어간다(3.5).
  - 관찰: 체인 활동 없는 계산 주소에도 감시가 만들어졌고(`Active`), 계정을 배포하지 않은 채 받은 입금이 잔고·이력·웹훅(블록 뒤 약 4초)에 보였다(11-04 감시 R2·R4·R5).
  - 관찰: 입금 뒤에 만든 감시에는 그 입금이 잔고·이력·웹훅 어디에도 나오지 않았다(감시 생성 뒤 약 10분까지, 11-04 감시 R7~R9). 문서: 잔고는 감시를 만든 때부터 추적한다([Get Address Watch Assets](https://docs.dfns.co/api-reference/address-watches/get-address-watch-assets)).
  - 관찰: 그 주소에 새 입금이 오자 감시 잔고는 체인 잔고(감시 전 몫 포함)와 같아졌지만, 이력·웹훅에는 새 입금만 나왔다(11-04 감시 R11·R12).
  - (추론) 그래서 감시 잔고와 감시 이력 합계가 다를 수 있다.
  - (추론) 그래서 감시는 주소를 고객에게 주기 전(재고 때)에 건다.
  - 관찰: Fireblocks에서는 스마트 계정 주소를 감시하는 API를 찾지 못했다(3.5) → 체인 직접 읽기(RPC).
- 벤더 화면·잔고·이력
  - (추론) 주소 감시가 없으면 벤더 화면·잔고·이력에 나오지 않는다. Fireblocks는 vault가 아니어서 나오지 않는다.
- 벤더 정책
  - 관찰: 벤더 정책은 userOp 서명(출금) 안쪽의 받는 주소·금액을 보지 못했다(4.1).
  - 확인 전: 입금 쪽 벤더 정책이 그 주소에 걸리는지.
- 들어온 거래 검사(스크리닝 등)
  - (추론) 벤더의 들어온 거래 검사가 스마트 계정 주소에 적용되는지 확인 전.
- 오입금 돌려주기
  - (추론) 벤더 송금 API가 아니라 BCM이 userOp로 보낸다.

벤더 문서에서 본 지원 범위(2026-11-04 확인, 공식 문서만)

| 기능 | Dfns | Fireblocks |
|---|---|---|
| ERC-4337·Safe 스마트 계정을 벤더 지갑처럼 관리(잔고·이력·입금 감지·송금 API) | 문서에서 찾지 못함. UserOperation을 서명 API로 서명하는 연동 예제만 있다([Account Abstraction on EVMs](https://docs.dfns.co/advanced/account-abstraction-on-evms)) | 문서에서 찾지 못함(개발 문서 목록·OpenAPI·도움말 검색) |
| EIP-7702 | 있음 — 수수료 대납(Fee Sponsor)을 쓰면 그 지갑이 Dfns 스마트 계정 계약으로 바뀐다(EVM)([Fee Sponsors](https://docs.dfns.co/features/fee-sponsors)) | 있음 — EVM Gasless 첫 거래 때 vault 주소가 Fireblocks 위임 계약으로 바뀐다. Fireblocks가 운영하는 relay는 유료 추가 기능([EVM Gasless](https://developers.fireblocks.com/docs/evm-gasless)) |
| 바깥 주소 입금 감시(읽기 전용) | 있음 — 주소 감시: 잔고·이력·웹훅, 대부분의 EVM·Solana, 지갑 한도에 들어감. ([Address watches](https://docs.dfns.co/core-concepts/address-watches)). 주소는 "must already exist on chain"([Create Address Watch](https://docs.dfns.co/api-reference/address-watches/create-address-watch)), 잔고는 감시를 만든 때부터([Get Address Watch Assets](https://docs.dfns.co/api-reference/address-watches/get-address-watch-assets)) | 문서에서 찾지 못함. External Wallet은 잔고를 보여 주지 않는다([Whitelist addresses](https://developers.fireblocks.com/docs/whitelist-addresses)) |
| 들어온 거래 검사(스크리닝)가 감시·바깥 주소에 걸리나 | 문서에서 찾지 못함. 들어온 거래 정책은 "into a wallet"으로만 적혀 있다([Policies](https://docs.dfns.co/api-reference/policies)) | 문서에서 찾지 못함. 검사는 Fireblocks가 감지한 들어온 거래에 대한 것이다([Why screen through Fireblocks](https://developers.fireblocks.com/docs/why-screen-through-fireblocks)) |

- 문서 "must already exist on chain"([Create Address Watch](https://docs.dfns.co/api-reference/address-watches/create-address-watch))과 달리, 배포 안 한 계산 주소의 감시가 만들어졌다(11-04 감시 R2). 문구의 뜻은 확인 전 — DQ-47.

## 6. BCM이 새로 만들 것

- userOp 작성기: nonce·callData·가스 추정·수수료·대납 정보, 해시 계산, 벤더 EIP-712 서명 요청
  - 관찰: 번들러 가스 추정에는 복원되는 임시 서명이 필요했다(11-02 R3, 11-03 R1).
  - 큰 uint는 10진 문자열로 넣는다(3.1).
- 제출기: 번들러 또는 직접 `handleOps`
  - 직접이면 그 EOA의 nonce·가스·재전송도 BCM이 맡는다.
- 추적기: userOpHash → 영수증 → success, 가속 교체, reorg
- 계정 배포 관리: 주소 미리 계산, 첫 userOp에 팩토리 정보
  - 관찰: 첫 userOp 하나로 계정 생성과 이동이 함께 됐다(11-02 R3·R13, 11-03 R1).
- 입금 감지 연결
  - 보낸 주소는 벤더의 `from`·`sourceAddress`로 가린다(3.5).
- BCM 원장·수수료 기록: paymaster·EntryPoint 예치금으로 낸 가스
  - 관찰: 실패한 userOp도 계정 ETH는 가스만큼 줄었다(11-02 R4).
- CORE 계약 확인
  - 지금 송금 이벤트는 송금 하나에 체인 거래 하나다(`txHash`, 가속이면 `replacedTxHashes` — [asyncapi](../api/asyncapi.yaml)).
  - 4337이면 거래 하나에 userOp 여럿이 들어갈 수 있다 → 여러 송금이 같은 `txHash`를 가질 수 있다(5절 표 "바깥 거래").
  - userOpHash를 CORE에 줄지, 실패를 체인 status가 아닌 userOp success로 판단한다는 것을 어떻게 알릴지 CORE와 정한다.

## 7. 보안·운영

- 계정 코드·팩토리 감사 여부
- 주인 키 교체·유출 대응 절차
- 감시
  - EntryPoint 예치금
  - 번들러 EOA의 ETH
  - paymaster 예치금
- 체인 위 비상 정지(계정 규칙)를 둘지

## 8. 남은 시험·질문

끝난 시험(결과는 3·4절): 주인 키 교체, nonce 키 병렬 제출, 입금의 보낸 주소, 주소 감시 웹훅 지연, 실패 userOp, Dfns 정책(서명·거래 서명·컨트랙트 호출), Safe 가드·모듈 가드.

남은 시험(시험 전)
1. 같은 키 다음 순번을 앞 순번 대기 중에 받는지, 번들러의 계정별 개수 한도(3.3)
2. 가속(같은 키·순번 교체)(3.3)
3. 주소 감시의 누락·재전송(3.5)
4. 여러 계정의 userOp가 바깥 거래 하나에 섞일 때, A용 서명을 B에 못 쓰는지(5절 표)
5. Dfns 정책의 승인 대기 경로(4.1)
6. Fireblocks Co-Signer 콜백에 `TYPED_MESSAGE` 내용이 오나 — 시험 막힘(4.2). 기존 콜백 API user를 서명자로 두는 안(4.2)은 그 팀 동의·기록 접근이 필요
7. 모듈 가드가 선입금 송금을 거부할 때, 다른 번들러(4.3)

질문
- Dfns 문의함(2026-11-05)
  - 서비스 계정을 정책 승인자로 — [DQ-45](../vendor/questions/m5-policy.md)
- Dfns 보류(4337 시험 때)
  - 조직당 주소 감시 최대 개수 — [DQ-43](../vendor/questions/wallet.md)
  - 체인 활동 없는 주소의 주소 감시 — [DQ-47](../vendor/questions/wallet.md)
  - 웹훅 전달 시간 보장 — [DQ-44](../vendor/questions/webhooks.md)
- Fireblocks(미문의)
  - TAP 제한 범위(EIP-712 메시지 안 값) — [FQ-09](../vendor/questions/m5-policy.md)
  - Co-Signer 콜백 본문·서명 해시·서명 캐시·`RETRY` — [FQ-28~31](../vendor/questions/m5-policy.md)
