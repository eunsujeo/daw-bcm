# Dfns + ERC-4337로 간다면 준비할 것 (검토 메모)

채택 결정이 아니다. AA 채택 범위를 정할 때 볼 목록이다.
- 전제: 키와 주소를 나눈다(주인 키를 바꿔도 주소는 그대로).
- 동작 원리: [ERC-4337](../guides/erc4337.html) · [EIP-7702](../guides/eip7702.html)
- 관찰 출처: 직접 시험 기록 [aa-direct-test-2026-11-02.md](../vendor/questions/aa-direct-test-2026-11-02.md)의 R 번호. 이 기록은 근거 ID 등록 전이라 설계의 확정 근거가 아니다.
- 표시: **관찰**(위 기록에 있음) · **시험 전**(아직 보지 않음) · **확인 전**(문서·회신 근거가 저장소에 없음)

## 1. 먼저 정할 것

- 어느 주소를 스마트 계정으로 하나
  - 안 1: 출금 Pool·옴니버스·운영 자금만
  - 안 2: 고객 입금 주소까지
  - 섞어 쓰기 안: 오래 쌓이는 주소만 스마트 계정, 입금 주소는 EOA
- 계정 구현
  - Safe(주인 교체·여러 서명) · Kernel·Nexus(ERC-7579) 등
  - 볼 것: 감사 여부, 주인 교체 지원
  - 관찰: 시험에 쓴 SimpleAccount v0.8 구현 코드에서 `transferOwnership`·`changeOwner`·`setOwner` 선택자는 찾지 못했고 `upgradeToAndCall`·`initialize`는 찾았다(R14).
  - 관찰: Simple7702Account 코드에서는 그 세 선택자를 찾지 못했다(R14).
  - 확인 전: 이 구현들로 주인을 바꿀 수 있는지.
  - 시험 전: 주인 교체 실행.
- 팩토리: 구현 쪽 배포본 / 자체 배포
- EntryPoint 버전: v0.7 / v0.8
  - 관찰: 시험은 v0.8로 했다. `getUserOpHash`와 로컬 EIP-712 해시가 같았다(R3).
- 번들러: 외부 서비스 / 자기 EOA로 `handleOps` 직접
  - 관찰: 공개 번들러가 실행이 되돌려질 userOp를 Sepolia에서는 거절, Base Sepolia에서는 받았다(R4·R13). 까닭은 모른다.
  - 관찰: 같은 서명된 userOp를 Dfns 지갑이 `handleOps`로 직접 보낼 수 있었다(R4).
- 가스: 계정이 직접 / paymaster(외부·자체)
  - 나중 법정화폐 가스 대납 계획과 맞춘다.
  - 관찰: Sepolia 성공 시험에서는 paymaster 없이 계정이 가스를 냈다(R3).
  - 관찰: Base Sepolia에서는 영수증에 userOp 가스 비용이 있었지만 계정 ETH 잔고 차이는 0이었다(R13). 까닭은 확인 전.
- nonce
  - 제안: 송금마다 다른 nonce 키(순번 0)
  - 기대: 송금끼리 안 막힘, 같은 송금 두 번 실행을 체인이 막음, 가속은 같은 키·순번으로 교체
  - 시험 전.
- 결과 판단: `UserOperationEvent`의 success를 어디서 읽나
  - 관찰: 실패한 userOp도 체인 거래는 status 1, Dfns 상태 `Confirmed`였다. 실패는 `UserOperationEvent` success false로만 보였다(R4).
  - 그래서 영수증·로그를 읽을 노드·RPC가 필요하다.
  - 지금 결정 "체인 RPC는 부르지 않는다"([carry-decisions.md](../carry/carry-decisions.md) 7절)와 부딪힌다 → AA 범위 결정 때 함께 고친다.
- 입금 감지: Dfns 주소 감시 / 체인 직접 읽기
  - 관찰: Dfns 주소 감시는 스마트 계정 주소의 잔고·이력(userOp 안 이동 포함)을 보였고 웹훅이 왔다. `blockchain-events` 조회는 빈 목록이었다(R10).
  - 관찰: Fireblocks에서는 스마트 계정 주소를 감시하는 API를 찾지 못했다. 받는 vault 쪽에는 `UNKNOWN` 출발 거래로 나왔다(R12).

## 2. Dfns 쪽

- 주인 키 지갑과 서명 방식(`Hash` 또는 `Eip712`)
  - 관찰: `Hash`는 `network` 없이, `Eip712`는 `network`를 넣어야 서명됐다(R1).
  - 관찰: userOp 서명 요청에 웹훅 `wallet.signature.requested`·`wallet.signature.signed`가 왔다(R1). Dfns에는 서명 요청만 남고 체인 거래는 Dfns 거래가 아니다(R3).
- 서명 정책
  - 해시 서명이면 Dfns가 금액·받는 주소를 볼 수 없을 수 있다 → 정책 거는 법을 정해야 한다.
  - 확인 전(Dfns 정책이 해시·EIP-712 서명에서 무엇을 보는지).
- 스마트 계정 주소마다 주소 감시 등록
  - 관찰: 감시 둘 다 `Active`(R10).
  - 확인 전: 주소 감시가 지갑 수 한도에 들어가는지.
- 온프렘
  - 시험은 SaaS sandbox만 했다. 온프렘에서 해시 서명·주소 감시가 되는지는 확인 전.

## 3. BCM이 새로 만들 것

- userOp 작성기: nonce·callData·가스 추정·수수료·대납 정보, 해시 계산, Dfns 서명 요청
  - 관찰: 번들러 가스 추정에는 복원되는 더미 서명이 필요했다(R3).
- 제출기: 번들러 또는 직접 `handleOps`
  - 직접이면 그 EOA의 nonce·가스·재전송도 BCM이 맡는다.
- 추적기: userOpHash → 영수증 → success, 가속 교체, reorg
- 계정 배포 관리: 주소 미리 계산, 첫 userOp에 팩토리 정보
  - 관찰: 첫 userOp 하나로 계정 생성과 두 이동이 함께 됐다(R3).
  - 관찰: 첫 userOp 하나로 계정 생성과 토큰 배포가 함께 됐다(R13).
- 입금 감지 연결
- BCM 원장·수수료 기록: paymaster·EntryPoint 예치금으로 낸 가스
  - 관찰: 실패한 userOp도 계정 ETH는 가스만큼 줄었다(R4).
- CORE 계약 확인
  - 지금 송금 이벤트는 송금 하나에 체인 거래 하나다(`txHash`, 가속이면 `replacedTxHashes` — [asyncapi](../api/asyncapi.yaml)).
  - 4337이면 거래 하나에 userOp 여럿이 들어갈 수 있다 → 여러 송금이 같은 `txHash`를 가질 수 있다.
  - userOpHash를 CORE에 줄지, 실패를 체인 status가 아닌 userOp success로 판단한다는 것을 어떻게 알릴지 CORE와 정한다.

## 4. 보안·운영

- 계정 코드·팩토리 감사 여부
- 주인 키 교체·유출 대응 절차
- 감시
  - EntryPoint 예치금
  - 번들러 EOA의 ETH
  - paymaster 예치금
- 체인 위 비상 정지(계정 규칙)를 둘지

## 5. 결정 전 시험

1. 같은 주소에서 주인 키 교체(Safe, Dfns 키 → Fireblocks 키) — 시험 전
2. 송금마다 다른 nonce 키로 병렬 제출, 번들러 동시 제출 제한 — 시험 전
3. Dfns 주소 감시의 입금 감지 지연·누락 — 시험 전(감지 자체는 R10)
4. 실패·가속(교체) — 실패는 관찰(R4·R5·R13), 가속은 시험 전

## 6. 추천 순서

1. Dfns 온프렘 질문 + 5절 시험 1·2
2. AA 범위 결정(체인 RPC를 부르지 않는다는 결정 수정 포함)
3. 송금·입금 설계 수정 → 표 설계
