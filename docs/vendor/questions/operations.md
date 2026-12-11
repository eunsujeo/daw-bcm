# 문의 — 배포·운영

> 목적: 사내 배포 환경, 처리량 한계, 키 보관, 비용을 확인한다.

## 확인된 사실

- Dfns 배포 모델 간 API는 동일하다([Deployment Models](https://docs.dfns.co/advanced/deployment-models), DFNS-DEPLOY-01). 온프렘·자체 노드 문의는 [onprem.md](onprem.md).
- Dfns Fee Sponsor는 EVM(ERC-20 포함)과 Solana(SPL 포함)를 지원한다([Fee Sponsor on EVM](https://dfns.co/article/fee-sponsor-on-evm), [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors), DFNS-FEE-01).
- Dfns rate limit(공개 문서, SaaS 기준): Organization 단위로 모든 서비스 계정 합산, 60초 창의 분당 요청 수, 초과 시 `429`와 `Retry-After`·`X-RateLimit-*` 헤더, quota는 요금제별([Rate Limits](https://docs.dfns.co/api-reference/rate-limits)).

## Dfns

### DQ-11 (P2) Fee Sponsor 온프렘 사용 · 상태: 계약 단계에서 사용자가 다룸, 발송 안 함(2026-11-05)

> Fee Sponsor를 온프렘(AWS-Native 포함)에서도 쓸 수 있고, 필요한 설정이 있습니까?

- 출처: [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) · [Fee Sponsor on EVM](https://dfns.co/article/fee-sponsor-on-evm)
- 영향: 가스 대납 설계(후속). 온프렘 사용 가능 여부도 이 질문에서 묻는다(DQ-27은 전송 가속·취소만).
- 근거(2026-10-16 등록): DFNS-TX-16 — Get Transfer 응답의 `feeSponsorId`("The fee sponsor id used to pay for the transfer fees."). 대납된 송금을 응답에서 구별할 칸이 있다는 사실까지이고, 활성화 조건·온프렘 지원은 이 질문 그대로다.
- 직접 시험(2026-11-02, 근거 ID 등록 전): SaaS sandbox에서 대납(`feeSponsorId`)으로 7702 묶음이 나감 — [aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md) R6. SaaS 확인, 온프렘 미확인.
- 직접 시험(2026-11-04, DFNS-FEE-04): ETH 0인 새 지갑이 Transfer API에 `feeSponsorId`만 넣어 USDC를 보냄(첫 송금 type 4 위임, 다음은 type 2, 가스는 대납 지갑) — [dfns-fee-sponsor-7702-direct-test-2026-11-04.md](dfns-fee-sponsor-7702-direct-test-2026-11-04.md). 문서에 온프렘 언급 없음.
- 뺀 것(2026-11-04): 테스트넷 지원 — [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) 표에 `EthereumSepolia`·`BaseSepolia`가 있고, Ethereum Sepolia에서 대납 송금이 됨(위 직접 시험).
- 뺀 것(2026-11-05): 계약·라이선스 조건 — 사용자가 계약 단계에서 다룸. AA 발송 문안에서도 뺌.

### DQ-48 (P0) Dfns가 가스를 내고 비용을 청구하는 방식 · 상태: 회신 받음(2026-11-05), 후속 대기 — 제3자 gas station 업체·연결 방식

> 대납 지갑에 ETH를 직접 넣지 않고 Dfns가 가스를 내고 그 비용을 청구(법정화폐 인보이스 등)하는 방식이 있습니까? 없다면 앞으로 그런 방식이 가능해질 수 있습니까? 대납 지갑 대신 가스를 낼 relayer를 따로 지정할 수 있습니까(Dfns가 운영하는 relayer나 다른 제3자 relayer 등)?

- 출처: [Fee Sponsors](https://docs.dfns.co/features/fee-sponsors) — "A fee sponsor pays gas out of its own native balance".
- 영향: 가스용 ETH(가상자산)를 직접 보유·소모하면 회계 처리 부담이 커서, 가스비를 법정화폐로 정산하는 방식이 필요함 — 가스 대납 설계.
- 직접 시험(2026-11-04, DFNS-FEE-04): 대납 지갑 ETH가 거래 수수료만큼 줄었다 — [dfns-fee-sponsor-7702-direct-test-2026-11-04.md](dfns-fee-sponsor-7702-direct-test-2026-11-04.md) R2.
- 비교: Fireblocks Relay는 Fireblocks가 가스를 먼저 내고 월말 통합 인보이스(가스 실비 + 구독료)로 정산한다 — 이전 프로젝트 자료(waas-wiki `sources/fireblocks/markdown/2026-07-03__support-fireblocks-io__gasless-service-extract.md`, Fireblocks 헬프센터 PDF 발췌), 근거 ID 없음.
- 문안: [send/dfns-aa-2026-11-03.md](send/dfns-aa-2026-11-03.md) · 영문 [send/dfns-aa-2026-11-03.en.md](send/dfns-aa-2026-11-03.en.md) 2번.
- Dfns 회신 원문(2026-11-05, Slack, 근거 ID 등록 전):

  > For 2: In generally there are multiple ways and we can support - we would need to discuss if Dfns would be in the flow of funds sponsering gas and if that fits the regulatory scheme in South Korea.
  >
  > Third party provider can be easily used like a gas station -> this is the most straight forward way solving the accounting burden and still keeping your system in a closed environment.
  >
  > Which governance tokens you looking at.
  >
  > For my understanding: you looking for a delegation or sponser flow so the governance token is not booked to your balance sheet?

- 그대로 옮긴 번역:

  > 2번에 대해: 일반적으로 여러 방법이 있고 저희가 지원할 수 있습니다. 다만 Dfns가 가스를 대납하는 자금 흐름 안에 들어가는 것이 맞는지, 그리고 그것이 한국의 규제 체계에 맞는지 논의가 필요합니다.
  >
  > 제3자 제공자를 gas station처럼 쉽게 쓸 수 있습니다. 이것이 회계 부담을 해결하면서도 여러분의 시스템을 닫힌 환경으로 유지하는 가장 간단한 방법입니다.
  >
  > 어떤 거버넌스 토큰을 보고 계신가요.
  >
  > 제가 이해하기로는: 거버넌스 토큰이 여러분의 대차대조표에 잡히지 않도록 위임(delegation) 또는 대납(sponsor) 흐름을 찾고 계신 건가요?

- 우리 답 원문(2026-11-05):

  > Thank you for the reply. Yes, that is correct. We are looking for a sponsor flow so that we do not hold the gas token on our balance sheet. By gas token, we mean the native token used to pay gas fees, such as ETH on Ethereum and Base. The assets we transfer are stablecoins, so we hold the native token only to pay gas.

- 우리 답 번역:

  > 답변 감사합니다. 네, 맞습니다. 가스 토큰을 저희 대차대조표에 보유하지 않도록 대납 흐름을 찾고 있습니다. 여기서 가스 토큰은 가스비를 내는 데 쓰는 기본 토큰, 예를 들어 Ethereum과 Base의 ETH를 말합니다. 저희가 보내는 자산은 스테이블 코인이라서, 기본 토큰은 가스비를 내기 위해서만 보유합니다.

- 이어진 대화(2026-11-05, Slack, 차례대로):
  - Dfns 원문:

    > I was asking about the chain and which Governance token as Tron does the flow different to ETH and SOl.

  - 그대로 옮긴 번역:

    > 저는 체인과 어떤 거버넌스 토큰인지를 물은 것입니다. Tron은 흐름이 ETH와 SOL과 다르기 때문입니다.

  - 우리 답 원문(사용자가 보냄):

    > Thank you for clarifying. We also plan to support Tron and Solana, so please consider those chains as well.

  - 우리 답 번역:

    > 설명해 주셔서 감사합니다. 저희는 Tron과 Solana도 지원할 계획이니, 그 체인들도 함께 고려해 주세요.

  - Dfns 원문:

    > Tron does not have native Fee sponsering like EVM chains. Tron does not support general account abstraction.
    >
    > I will get back to you here on different approaches.

  - 그대로 옮긴 번역:

    > Tron은 EVM 체인 같은 기본 수수료 대납 기능이 없습니다. Tron은 일반적인 계정 추상화를 지원하지 않습니다.
    > 다른 방법들에 대해서는 여기서 다시 연락드리겠습니다.

  - Dfns 원문:

    > For Tron --> https://docs.dfns.co/networks/tron#fee-sponsorship
    >
    > For Solana --> https://docs.dfns.co/api-reference/fee-sponsors/get-fee-sponsor#get-fee-sponsor

    (스크린샷: Tron 문서 "Native resource delegation" 절)

  - 그대로 옮긴 번역:

    > Tron은 --> https://docs.dfns.co/networks/tron#fee-sponsorship
    >
    > Solana는 --> https://docs.dfns.co/api-reference/fee-sponsors/get-fee-sponsor#get-fee-sponsor

  - Tron 문서 해당 절 인용(2026-11-06 확인, [Tron](https://docs.dfns.co/networks/tron#fee-sponsorship), 근거 ID 등록 전):

    > The DFNS Fee Sponsor feature is **not available for TRON** due to its unique resource model.
    >
    > Instead, use TRON's native resource delegation to achieve the same result.
    >
    > How it works:
    > 1. Sponsor stakes TRX using `freezeBalanceV2` to generate resources
    > 2. Sponsor delegates resources to user wallets via `DelegateResource`
    > 3. User wallets can transact without paying fees (using delegated resources)
    >
    > The sponsor wallet must have staked TRX to generate the resources being delegated.

    구현 예시는 같은 절이 가리키는 TronWeb `delegateResource` SDK 예시.

  - 인용 번역:

    > DFNS Fee Sponsor 기능은 TRON의 고유한 자원 모델 때문에 **TRON에서 쓸 수 없습니다**.
    >
    > 대신 TRON의 기본 자원 위임을 써서 같은 결과를 얻으세요.
    >
    > 동작 방식:
    > 1. 스폰서가 `freezeBalanceV2`로 TRX를 스테이킹해 자원을 만든다
    > 2. 스폰서가 `DelegateResource`로 사용자 지갑에 자원을 위임한다
    > 3. 사용자 지갑은 (위임받은 자원을 써서) 수수료를 내지 않고 거래할 수 있다
    >
    > 스폰서 지갑은 위임할 자원을 만들기 위해 TRX를 스테이킹해 두어야 합니다.

- 회신으로 정한 규칙:
  - Tron은 Dfns Fee Sponsor를 쓸 수 없다.
  - Tron 대납은 스폰서 지갑이 TRX를 스테이킹(`freezeBalanceV2`)하고 `DelegateResource`로 사용자 지갑에 자원을 위임하는 방식이다.
  - Solana는 Dfns Fee Sponsor 대상이다(DFNS-FEE-01과 같음).
- 영향(우리 판단, 회신·인용 밖):
  - Dfns로 Tron 대납을 하면 스폰서 지갑의 스테이킹·주소별 위임·회수를 우리가 맡는다(Dfns 기능 없음). 제3자 방식은 정하지 않음.
  - 스테이킹한 TRX는 묶인다(Tron 스테이킹 동작, 인용 문서엔 없음) — 나중 목록.
- 남은 것: 제3자 gas station 업체·연결 방식은 Dfns 후속 답을 기다린다.

### DQ-49 (P2) Fee Sponsor 위임 계약 관리 · 상태: 회신 받음(2026-11-06)

> Fee Sponsor가 EIP-7702로 위임하는 계약의 공식 주소는 어디서 확인합니까? 바뀔 때 어떻게 알리고 어떤 절차를 거칩니까? 위임 계약을 멈추는 장치(Fireblocks KillSwitch 같은)가 있습니까?

- 출처: [dfns/dfns-smart-account](https://github.com/dfns/dfns-smart-account) README 배포 표 `0xa34E1E389097409aA65Ff374Af50B402E4A8F5C3` · 블로그 [Fee Sponsors on EVM](https://dfns.co/article/fee-sponsor-on-evm)(2025-06-04) `0xbd77a32e628e69d8b168d3813f019e51d787b569` — 둘이 다르다.
- 사용자 정정(2026-11-05): Dfns 콘솔은 대납 지갑만 관리하고 위임 계약 칸이 없다. 콘솔 설정과 대응 API 질문은 뺐다.
- 문서·API(2026-11-05 확인):
  - Fee Sponsor 생성 칸은 `name`·`walletId`·`allowEndUser`뿐이고 위임 계약 칸이 없다. 수정 API도 없다(활성·비활성·삭제만) — [Create Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/create-fee-sponsor) · [Deactivate Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/deactivate-fee-sponsor) · [Delete Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/delete-fee-sponsor).
  - 지갑 키로 위임 서명을 따로 만들 수 있다: Generate Signature `kind: Eip7702`의 `address`("The address of the contract the signer's EOA will be delegated to") — [Generate Signature](https://docs.dfns.co/api-reference/keys/generate-signature).
  - 위임 거래는 Sign and Broadcast `kind: Transaction`의 type 4 + `authorizationList`로 낸다 — [Sign and Broadcast Transaction](https://docs.dfns.co/api-reference/wallets/sign-and-broadcast-transaction).
  - 대납 송금은 지갑에 코드가 없으면 Dfns Smart Account로 위임하고, 이미 그 계약이면 그대로, 다른 계약을 가리키면 거래를 멈춘다 — [dfns/dfns-smart-account](https://github.com/dfns/dfns-smart-account) README. 계약에 해제 함수는 없다.
- 직접 시험(2026-11-04, DFNS-FEE-04): 첫 대납 송금에서 지갑이 `0xa34e…f5c3`에 위임됨 — [dfns-fee-sponsor-7702-direct-test-2026-11-04.md](dfns-fee-sponsor-7702-direct-test-2026-11-04.md) R1.
- 직접 시험(2026-11-05, 근거 ID 등록 전) — [dfns-7702-delegation-direct-test-2026-11-05.md](dfns-7702-delegation-direct-test-2026-11-05.md):
  - 대납자를 끄거나 지워도 지갑의 위임은 그대로다. 끈·지운 대납자로 낸 송금은 400 "Fee sponsor must be active", 다른 대납자로는 보내짐(R2·R4·R5).
  - 위임은 지갑 키의 0 주소 위임 서명(Generate Signature `Eip7702`)을 type 4로 내서 풀림. ETH 0 지갑은 스스로 못 내고 `Transaction`엔 `feeSponsorId` 칸이 없어, 가스 있는 다른 지갑이 냄(R7~R9). 풀린 지갑은 다음 대납 송금에서 다시 위임됨(R10).
  - 다른 계약에 위임된 지갑의 대납 송금은 `Failed` "EOA is already delegated to a different smart contract"(R12).
- Dfns 회신 원문(2026-11-06, Slack, 근거 ID 등록 전):

  > The official address is in this repository: https://github.com/dfns/dfns-smart-account/
  > There is no mechanism to pause the delegate contract, it is on purpose very simple to limit the attack surface
  > If we deploy a new version of the smart contract, each EOA will be migrated automatically during the next transfer involving the EOA. For example
  > Wallet A is delegated to the contract 0x0001
  > We deploy an updated version of the smart account at 0x0002
  > Next time you make a transfer with Wallet A, the pointer will be updated to the contract 0x0002 and the transfer will be done within the same transaction

- 그대로 옮긴 번역:

  > 공식 주소는 이 저장소에 있습니다: https://github.com/dfns/dfns-smart-account/
  > 위임 컨트랙트를 일시 정지하는 장치는 없습니다, 공격 표면을 줄이기 위해 일부러 아주 단순하게 만들었습니다
  > 저희가 스마트 컨트랙트의 새 버전을 배포하면, 각 EOA는 그 EOA가 관련된 다음 송금 때 자동으로 옮겨집니다. 예를 들어
  > Wallet A가 컨트랙트 0x0001에 위임되어 있습니다
  > 저희가 스마트 계정의 업데이트된 버전을 0x0002에 배포합니다
  > 다음에 Wallet A로 송금하면, 포인터가 컨트랙트 0x0002로 갱신되고 송금은 같은 트랜잭션 안에서 이루어집니다

- 저장소 대조(2026-11-06, 커밋 c97c8c0 README 배포 표): Ethereum Sepolia·Base Sepolia·Ethereum Mainnet·Base 모두 `0xa34E1E389097409aA65Ff374Af50B402E4A8F5C3` — 직접 시험에서 본 주소와 같다. 표에서 다른 주소는 Plasma Testnet(`0x79d0b54c67c55dc0ecd99ce425d740f2107ef543`)뿐이다.
- 회신으로 정한 규칙:
  - 공식 위임 계약 주소는 [dfns/dfns-smart-account](https://github.com/dfns/dfns-smart-account) 배포 표 기준.
  - 위임 계약 일시 정지 장치 없음.
  - 새 버전 배포 뒤 다음 대납 송금이 같은 거래에서 위임 대상을 바꾼다 — 그 송금은 다시 type 4. 위임 대상 주소를 고정값으로 판단하지 않는다.
- 영향: 위임 계약이 바뀌거나 문제가 생기면 고객 자산 지갑 전체에 영향.
- 문안: [send/dfns-aa-2026-11-03.md](send/dfns-aa-2026-11-03.md) · 영문 [send/dfns-aa-2026-11-03.en.md](send/dfns-aa-2026-11-03.en.md) 3번.

### DQ-12 (P1) Signer와 rate limit · 상태: 미문의

> 서비스 계정 서명 키를 AWS KMS(또는 HSM)에 두고 Java SDK `Signer`를 구현하는 방식을 지원합니까? 지원하는 키 종류(Ed25519·P-256·secp256k1·RSA 중 KMS가 제공하는 것)와 권장 방식은 무엇입니까?
> 공개 문서의 rate limit은 Organization 단위 분당 요청 수이고 요금제별 quota이며, 초과하면 `429`(`Retry-After`)입니다. AWS-Native 온프렘에서는 이 한도를 고객이 설정합니까? 기본값은 얼마입니까?

- 출처: [dfns-sdk-java](https://github.com/dfns/dfns-sdk-java) · [Rate Limits](https://docs.dfns.co/api-reference/rate-limits)
- 영향: 서비스 계정 키 보관 방식(AWS-Native 대상이라 KMS가 1순위 후보)과 배치 처리량.

## Fireblocks

### FQ-05 (P1) 쓰기 API rate limit · 상태: 회신(2026-07 담당자, 조회 한도만 — 쓰기 한도는 미회신)

> 거래 생성 등 쓰기 API의 rate limit은 얼마입니까? 초과하면 어떤 응답이 옵니까?

- 출처: [Rate Limiting](https://developers.fireblocks.com/reference/rate-limiting)
- 영향: 배치 처리량과 재시도 간격.
- 회신(2026-07 Fireblocks 담당자, 이전 프로젝트 문서(waas-wiki `blockchain-manager/docs/BC/Fireblocks QnA/01-qna.md`의 '담당자 확답 (2026-07)' 절)에 한국어 요약만 있고 원문은 없다 — Fireblocks 담당자에게 받은 답이 맞다는 것은 사용자 확인(2026-10-11)): ① rate limit은 정해진 60초 단위 요청 카운터뿐이다 — 이상 트래픽 감지·적응형 조절·임시 차단·누적 벌점은 없어 꾸준한 폴링이 "이상"으로 취급되지 않는다. ② 한도는 API user마다가 아니라 workspace 단위로 모든 API user가 공유한다(읽기 전용 user도 따로 없음). ③ 조회 한도는 목록 `GET /v1/transactions` 1,000/분, 단건 `GET /v1/transactions/{txId}` 1,500/분이고 두 카운터는 따로 센다 — 최고 등급 값이며 계약 뒤 계정 설정 때 주는 값이다(지금 기본값이 아님). ④ 모든 응답(성공·거절)에 `X-RateLimit-Limit`·`X-RateLimit-Remaining`·`X-RateLimit-WindowSize`·`Retry-After` 헤더가 온다 — `Remaining`·`Retry-After`로 미리 조절하고 429는 지수 백오프로 받는다. ⑤ 오래 확정되지 않는 거래를 고정 주기로 계속 조회하지 말고 백오프(30초 → 1분 → 5분 → 15분 → 1시간)·분당 단건 총량 상한·일정 나이를 넘으면 저빈도 대사나 운영 알림으로 넘기라고 했다. 근거: FB-ANS-05.
- 이 회신이 답하지 않은 것: 질문 그대로 쓰기 API(거래 생성 등)의 한도와 초과 응답.

### FQ-11 (P2) Gasless 과금 · 상태: 미문의

> Gasless 사용 시 구독료, USD 환산 가격의 출처, 예상 비용 산정 방법을 알려주십시오.

- 출처: [Gasless Transactions](https://developers.fireblocks.com/docs/gasless-transactions)
- 영향: 운영 비용.

### FQ-34 (P2) Universal Gasless 위임 계약 관리와 응답 칸 · 상태: 미문의

> Universal Gasless가 vault를 EIP-7702로 위임하는 계약(Ethereum Sepolia에서 `0x0000fb7702036ff9f76044a501ac1aa74cbab16b`)의 공식 주소는 어디서 확인합니까? 주소가 바뀔 때 어떻게 알리고 어떤 절차를 거칩니까? 위임 계약을 멈추는 장치(KillSwitch 같은)가 있다면 누가 어떤 조건에서 켜고, 켜진 동안 위임된 vault의 송금은 어떻게 됩니까?
>
> 2026-09-07 회신에서 "Once you upgrade a vault to EIP7702 you cant reverse it"라고 하셨습니다. 지금도 위임을 풀거나 다른 계약으로 위임을 바꿀 수 없습니까?
>
> Ethereum Sepolia에서 같은 vault의 둘째 Gasless 송금(type 2, USDC 0.01 이동 하나)이 gasUsed 186,040이었습니다. 따로 한 다른 벤더의 EIP-7702 대납 시험에서 Ethereum Sepolia 둘째 대납 송금(type 2, USDC 0.01 이동 하나)은 81,754였습니다. 차이의 이유와 줄이는 방법이 있습니까?
>
> OpenAPI에는 거래 응답에 `gaslessInfo`가 있지만, 조회한 Gasless 송금·릴레이 거래의 REST 응답 모두에 없었습니다. 송금 거래에는 `feeInfo.paidByRelay`·`relayId`·`relayType`이 있었습니다. `gaslessInfo`는 언제 채워집니까? `feeInfo.paidByRelay`·`relayId`·`relayType`은 계약된 칸입니까?

- 출처: 헬프센터 [Universal Gasless](https://support.fireblocks.io/hc/en-us/articles/19948199000092-Universal-Gasless)(첫 Gasless 거래 때 vault가 스마트 컨트랙트 지갑이 된다, 위임 계약 주소는 없음) · [Configure Universal Gasless transaction fueling](https://support.fireblocks.io/hc/en-us/articles/19948348855964-Configure-Universal-Gasless-transaction-fueling) · OpenAPI(java-sdk v34) `GaslessInfo`. 멈춤 장치는 문서에서 찾지 못했다.
- 문서·API(2026-11-05 확인): OpenAPI·헬프센터에 7702 위임·해제 칸이나 API가 없다(`UPGRADE`는 정책 작업 종류로만 나옴). `feeInfo.paidByRelay`·`relayType`은 OpenAPI에서 찾지 못했다.
- 담당자 회신(2026-09-07, 이전 프로젝트 사본 waas-wiki `sources/fireblocks/markdown/2026-09-07__fireblocks-csm__batch-sweep-universal-gasless-reply.txt`, 저장소에 옮기지 않음): "Once you upgrade a vault to EIP7702 you cant reverse it".
- 직접 시험(2026-11-05, FB-TX-55) — [fireblocks-gasless-7702-direct-test-2026-11-05.md](fireblocks-gasless-7702-direct-test-2026-11-05.md):
  - 첫 Gasless 송금에서 vault가 `0x0000fb77…b16b`에 위임됨(type 4, gasUsed 421,658), 둘째는 type 2·gasUsed 186,040(R2).
  - Dfns Fee Sponsor 둘째 송금은 gasUsed 81,754(같은 기록 비교 표, DFNS-FEE-04).
  - 송금·릴레이 거래 다섯 모두 `gaslessInfo` 없음, 송금 거래 `feeInfo`에 `paidByRelay: true`·`relayId`·`relayType: "LOCAL"`(R4·R5).
  - 위임 해제·다른 계약 위임은 시험하지 않았다.
- 영향: 위임 계약이 바뀌거나 멈추면 Gasless를 쓴 vault 전체에 영향. 송금마다 가스 비용. 대납 송금을 응답 칸으로 가려내는 방법.
