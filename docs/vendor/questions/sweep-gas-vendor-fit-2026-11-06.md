# 집금·가스 대납 방법의 벤더 적합성 (Fireblocks·Dfns, 2026-11-06 조사)

- 범위: 발표의 방법(EOA+ETH 충전, ERC-3009, ERC-2612 permit, 자체 Permit2, 7702 직접 실행, 7702+4337, CREATE2)을 벤더 기능 관점(서명·제출·가스·웹훅·입금 감지·추적·정책·callback)으로 평가.
- 고객 입금 주소는 AA 안 함(결정). 이 AA는 ERC-4337 스마트 계정(새 주소)만 뜻한다. EIP-7702 위임은 EOA 주소를 그대로 쓰므로 고객 입금 주소에도 허용한다(사용자 2026-11-06, [aa-erc4337-prep.md](../../design/aa-erc4337-prep.md) 'EIP-7702 먼저'와 같은 뜻).
- 그래서 고객 입금 주소 후보는 EOA+충전·3009·permit·자체 Permit2·7702(벤더 대납). CREATE2·7702+4337은 고객 입금 주소에 해당 없음(결정으로 제외).
- 표기: [시험] = 저장소 직접 시험 기록(1회 관찰, 벤더 보장 아님, 대부분 근거 ID 등록 전) · [문서] = 공식 문서 · [회신] = 벤더 회신 · [추론] = 근거 없이 판단한 것 · [모름] = 확인 못 함.
- 이번 조사에서 벤더 실호출은 하지 않았다.

## 0. 결론 먼저

1. **벤더 기본 상품으로 바로 되는 것은 "EOA+ETH 충전"과 "7702 벤더 대납"(Fireblocks Universal Gasless, Dfns Fee Sponsor)이다.** 벤더 대납은 둘 다 EIP-7702로 입금 주소를 위임시키지만 주소는 그대로라 "고객 입금 주소 AA 안 함"(ERC-4337 새 주소 안 만듦) 결정과 부딪히지 않는다(사용자 2026-11-06). 고를 때 볼 사실은 1절 표 '7702 벤더 대납' 행.
   - Fireblocks Universal Gasless: 첫 대납 송금에서 vault가 7702로 위임되고 되돌릴 수 없다고 회신 [시험 fireblocks-gasless-7702-direct-test-2026-11-05.md R2] [회신 2026-09-07 "Once you upgrade a vault to EIP7702 you cant reverse it", waas-wiki 사본].
   - Dfns Fee Sponsor: EVM에서는 7702로 동작 [시험 dfns-fee-sponsor-7702-direct-test-2026-11-04.md R1] [문서 https://docs.dfns.co/features/fee-sponsors 각주 "The implementation leverages EIP-7702"].
2. **ERC-3009·permit·자체 Permit2는 두 벤더 모두 "서명 API + 일반 contract call"로 우리가 relayer를 만들어야 한다.** 벤더 상품 안에 이 흐름은 없다(Fireblocks의 옛 3009 기반 Limited Gasless는 Universal Gasless로 대체됐다는 회신).
   - 서명: Fireblocks `TYPED_MESSAGE`(EIP-712), Dfns Generate Signature `kind: Eip712` 둘 다 가능 [문서·시험].
   - 제출: relayer를 벤더 지갑으로 두면 Fireblocks `CONTRACT_CALL`, Dfns Sign and Broadcast `kind: Transaction`(Eip1559) — 두 벤더 지갑 모두 Multicall3 `aggregate3` 호출이 됐다 [시험 batch-tx-events-direct-test-2026-11-04.md R11].
   - Dfns 공식 예시(x402)가 바로 이 모양이다: 지불 지갑이 `Eip712`로 `ReceiveWithAuthorization` 서명 → 받는 지갑이 Sign and Broadcast로 USDC 호출, 가스는 받는 지갑 [문서 https://docs.dfns.co/solutions/process-x402-agent-payments.md].
3. **입금 감지·추적에서 가장 큰 차이: Fireblocks에서 relayer가 같은 workspace의 vault이면 옴니버스 쪽 "들어온 거래"가 따로 생기지 않는다.** relayer 거래 하나의 `networkRecords`에만 이동이 실린다 [시험 batch-tx-events R6] [이전 프로젝트 PoC 95-approve-pull-poc-result.md]. relayer가 Fireblocks 밖 주소면 옴니버스 vault에 `UNKNOWN` 출발 입금이 이동마다 생긴다 [시험 multi-aa-to-fireblocks-bundled R2, dfns-fee-sponsor-7702 R6].
   - Dfns는 누가 제출했든 Transfer 로그 기준으로 받는 지갑 `In`, 보낸 지갑 `Out` 줄과 `wallet.blockchainevent.detected`가 나온다(보낸 쪽은 제3자 제출 3009로는 시험 안 함 — 아래 2절).
   - 입금 EOA 쪽 출금은 두 벤더 모두 "송금 기록(Transfer 요청·상태)"이 없다. BCM은 relayer 거래 txHash + 영수증(로그)로 추적해야 하고, 3009는 아무나 제출할 수 있으므로 txHash 대신 authorization nonce(`AuthorizationUsed`) 기준 대사가 필요하다 [추론].
4. **정책: 두 벤더 모두 EIP-712 서명 안의 수취인·금액으로 거르는 것은 기본 규칙으로 안 된다(막거나 통과만).** 내용 검사는 callback/승인자로 우리가 해야 한다.
   - Dfns: 금액·수취인 규칙은 `Eip712` 서명에서 값을 못 뽑아 늘 막음(fail closed) [시험 aa-policy-direct-test-2026-11-03.md R2·R4]. 서비스 계정 승인자는 Dfns가 켜 줘야 함 [회신 DQ-45].
   - Fireblocks: `TYPED_MESSAGE` 규칙에 칸 단위 거르기(Message parameters)가 있지만 Early Access, preset은 Hyperliquid·OpenSea·Blur [문서 Typed Message policy rules, 2026-05 사본]. USDC 3009·permit에 쓸 수 있는지 [모름]. Co-Signer callback 본문에 EIP-712 `types`·`domain`·`message`가 그대로 와서 우리가 검사할 수 있다 [시험 cosigner-direct-test-2026-11-03.md R9·R11].
5. **Multicall3 배치: 3009는 호출자 묶임이 없어 Multicall3로 그대로 묶을 수 있다(우리 relayer). 7702 방식에서 "relayer/sponsor = Multicall3"는 두 벤더 대납 상품 안에서는 안 된다** — Fireblocks는 실행 서명을 enclave 안에서 만들고 relayer를 묶으며 [회신 2026-08-24], Dfns는 sponsor = 대납 지갑으로 Dfns가 메시지를 만든다 [시험 dfns-fee-sponsor-7702 R4]. 우리가 서명 API로 직접 만들면 가능할 수 있으나 시험 전 [추론].
6. **KRWK의 3009·permit 지원은 저장소에 근거 없음 → [모름].** 3009·permit을 고르면 KRWK 컨트랙트 확인이 먼저다.

## 1. 방법 × 벤더 표 (고객 입금 주소 = 일반 EOA 기준)

| 방법 | 입금 EOA가 할 일 | Fireblocks | Dfns | 가스 낸 주소 | 판단 |
|---|---|---|---|---|---|
| EOA+ETH 충전 | 일반 토큰 송금 | Gas Station이 입금·출금 감지 때 tank(vault 또는 Wallet Pool)에서 자동 충전, EVM·TRON 지원 [문서 https://developers.fireblocks.com/docs/work-with-gas-station]. 집금은 보통 `TRANSFER` | 자동 충전 기능 없음. 문서 권장은 Fee Sponsor 또는 "Fund each deposit wallet with a small amount of native tokens" [문서 https://docs.dfns.co/guides/developers/deposit-sweeping.md] — Fee Sponsor는 아래 '7702 벤더 대납' 행, 충전은 우리 스케줄러가 Transfer API로 | 입금 EOA(충전받은 ETH) | 두 벤더 모두 됨. 추적·웹훅·정책이 기존 송금과 같음. ETH 보유(회계 부담)·주소당 충전 거래가 단점 |
| ERC-3009 `transferWithAuthorization` | EIP-712 서명(to·value·기간·nonce) | 서명 `TYPED_MESSAGE` 가능 [문서 Sign Typed Messages, waas-wiki 사본 2026-05-22]. 제출 relayer vault `CONTRACT_CALL`(USDC 또는 Multicall3) | 서명 `Eip712` 가능 [문서 https://docs.dfns.co/api-reference/keys/generate-signature]. 제출 relayer 지갑 Sign and Broadcast `Transaction` | relayer | 두 벤더 모두 기술적으로 가능(벤더 상품 아님, 우리 relayer). USDC는 지원 [문서 Circle 블로그], KRWK [모름]. 3009 실호출은 S8에서 두 벤더 모두 1회씩 됨(Ethereum Sepolia·USDC, Fireblocks는 Multicall3 경유 [FB-TX-46], Dfns는 `UserOperations` 직접 묶음 [DFNS-FEE-03]) |
| ERC-2612 permit + `transferFrom` | EIP-712 permit 서명(spender·value·deadline·nonce) | 위와 같음(permit 제출·`transferFrom` 모두 relayer `CONTRACT_CALL`) | 위와 같음 | relayer | 기술적으로 가능. 3009보다 거래·상태가 하나 더(allowance). 토큰 nonce가 순차라 서명 순서 관리 필요 [추론] |
| 자체 Permit2(최초 최대 승인 후 배치 `transferFrom`) | 최초 1회 토큰 `approve`(또는 permit) + Permit2 내부 허용 EIP-712 서명 | `approve`는 `CONTRACT_CALL`로만 제출 가능, 조회 시 `operation=APPROVE`로 보임 [이전 PoC 95] | `approve`는 Broadcast `Transaction`로 됨 [시험 batch-tx-events B3] | 최초 approve: 입금 EOA(ETH 필요) 또는 permit이면 relayer. 반복 집금: relayer | 가능. 단 "한 배치 호출이 N개 주소를 비움"이라 벤더 정책의 주소별 금액 통제가 사라지고 approve는 금액 0 contract call로 보여 금액 규칙에 안 잡힌다 [회신 Fireblocks 2026-09-07]. 컨트랙트 감사·배포 필요 |
| 7702 벤더 대납(직접 실행) | 위임 + 실행 서명(벤더가 만듦) | Universal Gasless(`useGasless`), 송금은 일반 `TRANSFER`로 남고 릴레이 vault에 `CONTRACT_CALL`이 송금마다 더 생김 [시험 fireblocks-gasless-7702 R4·R5]. 첫 대납 송금에서 위임되고 되돌릴 수 없다고 회신 [회신 2026-09-07 "cant reverse"]. 위임 해제 API 없음, 위임 계약 주소는 문서에 없음 [시험 fireblocks-gasless-7702 '문서에서 찾은 것']. Early Access, workspace 설정 필요(없으면 1455) [시험 fireblocks-gasless-7702 R1] | Fee Sponsor(`feeSponsorId`), Transfer API 그대로, 첫 송금만 type 4 위임·주소 그대로 [시험 dfns-fee-sponsor-7702 R1]. 위임 풀기는 0 주소 `Eip7702` 서명을 가스 있는 다른 지갑이 내야 함, 풀린 지갑은 다음 대납 송금에서 다시 위임 [시험 dfns-7702-delegation R7~R10]. 새 위임 계약 배포 뒤 다음 대납 송금이 위임 대상을 바꿈, 위임 계약 일시 정지 장치 없음 [회신 DQ-49]. 다른 계약에 위임된 지갑은 `Failed` [시험 dfns-7702-delegation R11·R12] | 릴레이 vault / 대납 지갑 | 고객 입금 주소 후보(결정과 부딪히지 않음, 사용자 2026-11-06). 두 벤더 모두 됨. 입금 주소에 ETH가 없어도 되고 송금 기록·웹훅은 기존 송금 API 그대로. 주소마다 거래 하나(상품 안에서 배치 안 됨, 4절). 위임 계약 하나에 위임된 입금 주소가 모두 걸린다 [추론]. Tron은 해당 없음 [회신 DQ-48] |
| 7702 + Multicall3(relayer/sponsor = Multicall3) | 위임 + 주소별 실행 서명 | 상품 안에서는 안 됨 — 실행 서명의 deadline은 enclave 안에서 정해지고 relayer(msg.sender)가 서명에 묶임 [회신 2026-08-24]. `TYPED_MESSAGE`로 위임 계약의 실행 메시지를 우리가 직접 서명할 수 있는지 [모름] | 상품 안에서는 안 됨 — 송금 `details.message`의 `sponsor` = 대납 지갑 [시험 dfns-fee-sponsor-7702 R4]. `Eip712`로 `HandleOps`(sponsor = Multicall3)를 직접 서명 + Broadcast는 [추론, 시험 안 함] | 우리 relayer | 결정으로 막히지 않음. 상품 안에서는 안 되고 직접 서명은 시험 안 함(S11 — 사용자 결정 2026-11-06으로 하지 않음) |
| 7702+4337 / CREATE2 | — | — | — | — | 고객 입금 주소엔 결정으로 제외. 4337은 나중 시험 때 다시(aa-decision-draft) |

보조 사실
- Fireblocks `RAW` 서명은 정책 규칙이 없으면 막힌다 [시험 aa-direct-test-2026-11-02.md R2]. EIP-712는 `TYPED_MESSAGE` 규칙이 필요 [문서 "To sign a Typed Message, create a Typed Message Policy rule."].
- Dfns `Eip712` 요청의 `domain`은 `name`·`version`·`chainId`·`verifyingContract`·`salt`만 받는다 [문서 Generate Signature]. USDC 도메인(name·version·chainId·verifyingContract)은 이 안에 들어간다 [추론].
- Dfns 문서는 Wallets:Sign 정책을 서버 쪽 통제로 권하지만 x402 예시 페이지는 그 정책이 generateSignature에 걸리는지는 말하지 않는다. 우리 시험에선 지갑 id로 건 정책이 `/keys/{keyId}/signatures`에도 걸렸다 [시험 aa-policy R1].
- Fireblocks Universal Gasless는 Contract Call도 대납 대상이라고 회신 [회신 2026-09-07]. **relayer(운영 주소) 자신을 대납으로 두고 3009 묶음을 내는 조합**은 S8에서 두 벤더 모두 1회씩 됐다(Ethereum Sepolia·USDC). Fireblocks는 이미 7702 위임된 ETH 0 vault의 `useGasless` `CONTRACT_CALL`(Multicall3 `aggregate3`, 3009 둘)이었고 [FB-TX-46], Dfns는 ETH 0 relayer 지갑의 `UserOperations` + `feeSponsorId`(USDC `transferWithAuthorization` 두 호출을 직접 묶음, Multicall3 아님)였다 [DFNS-FEE-03]. 두 경우 모두 7702는 relayer에만 걸리고 서명한 입금 주소엔 위임이 없었다.
- Dfns Sign and Broadcast `Transaction`에는 `feeSponsorId` 칸이 없다 [시험 dfns-7702-delegation R8] — 대납하려면 `UserOperations` 경로여야 한다.

## 2. 입금 감지·추적 — 입금 EOA → 옴니버스를 relayer가 옮길 때

### (a) 옴니버스 쪽 입금이 웹훅으로 오나

| 경우 | Fireblocks | Dfns |
|---|---|---|
| relayer = 벤더 밖 주소(또는 다른 벤더 지갑, 번들러 등) | 옴니버스 vault에 Transfer 로그마다 들어온 거래 `TRANSFER`·`source.type UNKNOWN`·`sourceAddress` = 토큰 Transfer의 from(입금 EOA), `blockchainIndex` = logIndex, `transaction.created`·`status.updated` 웹훅 [시험 multi-aa-to-fireblocks-bundled R2·R3, dfns-fee-sponsor-7702 R6, FB-TX-20]. 바깥 거래 from(relayer)은 어느 칸에도 없음 [시험 multi-aa-to-fireblocks-bundled R4]. 미등록 토큰은 기록 없음 [시험 batch-tx-events R10] | 옴니버스 지갑 이력 `In` 줄, `from` = 입금 EOA, `index` = logIndex, `wallet.blockchainevent.detected` [시험 multi-aa-to-dfns R3·R4, fireblocks-gasless-7702 R8, DFNS-HIST-04] |
| relayer = 같은 Fireblocks workspace의 vault | **옴니버스 쪽 들어온 거래가 따로 생기지 않음.** relayer `CONTRACT_CALL` 하나의 `networkRecords`에 이동이 실림(logIndex 칸 없음), `transaction.network_records.processing_completed`에서 처음 실림 [시험 batch-tx-events R6·R7] [이전 PoC 95: 원천 vault·금액이 `source`에 귀속, 되돌려진 이동은 레코드 없음] | 같은 org의 Dfns 지갑이 relayer여도 Transfer 로그 기준 `In`이 나옴 [시험 batch-tx-events R2 — B3(Dfns 지갑이 Multicall3로 보냄)의 받는 쪽 줄] |

- 그래서 Fireblocks에서는 relayer를 같은 workspace vault로 두면 입금 감지 경로가 "들어온 거래"에서 "relayer 거래의 networkRecords"로 바뀐다. 현재 BCM 입금 판단이 들어온 거래 기준이면 집금 경로를 따로 읽어야 한다 [추론].
- 같은 금액·같은 주소 이동은 `networkRecords`로 가릴 수 없다 [시험 batch-tx-events 순서 칸 정리].

### (b) 입금 EOA 쪽 출금이 벤더에 어떻게 보이나

| 항목 | Fireblocks | Dfns |
|---|---|---|
| 서명 기록 | 입금 vault의 `TYPED_MESSAGE` 거래(상태 `COMPLETED` = 서명 끝), 웹훅 `transaction.created`·`status.updated` [시험 cosigner R4·R11, multi-aa-to-fireblocks-bundled R3]. txHash 없음(TYPED_MESSAGE) [FB-TX-15] | 키 서명 목록 `Signed`, 웹훅 `wallet.signature.*` [시험 multi-aa-to-dfns R4, aa-policy R8] |
| 출금 이동 기록 | relayer가 같은 workspace vault: relayer 거래 `networkRecords`에 `source` = 입금 vault [이전 PoC 95]. relayer가 바깥: [모름] — `notBroadcastByFireblocks`는 "vault 키로 Fireblocks 밖에서 서명한 거래"용 칸이다 [문서 OpenAPI `notBroadcastByFireblocks` "Indicates the transaction was not broadcast by Fireblocks"; 헬프센터 Transactions not broadcast by Fireblocks — 403으로 본문 못 봄, 검색 요약만]. 바깥 relayer가 낸 3009의 출금에 그 거래가 생기는지는 시험 필요 | 보낸 지갑 이력 `Out` + `wallet.blockchainevent.detected`가 Transfer 로그 기준으로 나옴. 관찰: 대납 지갑이 낸 거래(from ≠ 보낸 지갑)에서도 `Out` 줄 [시험 dfns-fee-sponsor-7702 R5], Multicall3 `transferFrom`(msg.sender ≠ 보낸 지갑)에서도 `Out` 줄 [시험 batch-tx-events R4]. 다만 Dfns가 만들지 않은 제3자 relayer 거래로는 시험 안 함 [추론: 같을 것] |
| 송금 상태 추적(요청 → 확정) | 없음 — 벤더가 만든 송금이 아님 | 없음 — `wallet.transfer.*`는 Transfer API 송금에만 [DFNS-TX-25] |
| 잔고 | [모름] 바깥 relayer 경우 vault 잔고 갱신 시점 시험 필요 | 이력 기준 잔고 반영은 [추론] |

### (c) BCM이 무엇으로 추적하나

- relayer가 벤더 지갑이면 relayer 거래가 벤더 송금 기록이 된다: Fireblocks `CONTRACT_CALL` 거래(상태·txHash·`networkRecords`), Dfns Broadcast 거래(`wallet.transaction.broadcasted`·`confirmed` 웹훅 [시험 batch-tx-events R8]).
- 그러나 벤더 상태 `COMPLETED`/`Confirmed`는 바깥 거래 성공일 뿐, 안쪽 이동 하나가 실패해도 `COMPLETED`가 나온다 [이전 PoC 95 부분 실패 — 거래 `COMPLETED`, 실패 이동은 레코드 없음] [시험 mixed-success-fail-bundle R3~R5: 실패 이동은 두 벤더 어디에도 없음].
- 그래서 이동별 결과는 영수증 로그(Transfer·`AuthorizationUsed`)로 판단해야 한다 — 체인 직접 조회(RPC)가 필요하다는 aa-decision-draft 5절 추천과 같은 결론 [추론].
- 3009 `transferWithAuthorization`은 서명만 있으면 누구나 제출할 수 있다 [발표 38장, Circle 블로그]. 우리 relayer 거래가 아닌 다른 거래로 같은 authorization이 쓰일 수 있으므로 txHash가 아니라 (토큰, from, nonce) 기준으로 추적해야 한다 [추론]. 받는 주소는 서명에 고정이라 자금이 다른 곳으로 가지는 않는다.
- `receiveWithAuthorization`(Dfns x402 예시)은 받는 주소만 호출할 수 있다 [문서 x402 "The merchant wallet is the only entity authorized to call receiveWithAuthorization"]. 이 경우 옴니버스가 직접 제출(가스 지급)해야 하고 Multicall3로 묶을 수 없다(msg.sender가 Multicall3가 됨) [추론].
- CORE 계약: txHash가 송금끼리 같아도 됨(결정 11-04, MEMORY). 배치 집금에 그대로 맞음.

## 3. 정책·callback

| 항목 | Fireblocks | Dfns |
|---|---|---|
| EIP-712 서명 막기 | `TYPED_MESSAGE` 규칙(vault·시작자 단위 Allow/Block) [문서 Policies developer guide] | `Wallets:Sign` 정책, 범위 `walletId`·`walletTags`·`keyId`·`keyStoreId` [문서 openapi] |
| 서명 안 수취인·금액으로 거르기 | 개발자 문서엔 칸 없음, Typed Message 받는 쪽(DST) 제한 불가 [문서]. 헬프센터 Typed Message policy rules: 칸 단위 Message parameters(advanced)·Amount min/max, **Early Access, preset Hyperliquid·OpenSea·Blur, Safe 계획** [문서 2026-05 사본]. 시험 콜백 본문에서 SafeOp의 `policyEnrichment`는 `dst` = USDC 컨트랙트, `amount` = uint256 최대로 안쪽 값을 못 풀었다 [시험 cosigner R9]. USDC `TransferWithAuthorization`·`Permit`을 풀어 주는지 [모름] | 안 됨 — 금액 한도·수취인 허용 목록은 "Cannot evaluate the amount on a signature request" / "Recipient address cannot be inferred"로 값과 무관하게 막음 [시험 aa-policy R2·R4] [문서 Policies "fail closed and trigger"] |
| relayer contract call 안 수취인·금액 | 금액 기반 규칙이 approve·contract call 안 값을 못 잡음 [회신 2026-09-07 "an approve reads as a zero-value contract call so amount-based rules won't catch it"]. 대상 컨트랙트 단위 제한은 [모름 — 이전 PoC가 시험 계획만] | Broadcast contract call은 수취인·금액 규칙에서 "does not appear to be a simple value transfer" / "only supported on a transfer request"로 막힘 [시험 tx-policy R2·R4] |
| 우리가 내용을 보고 판단 | API Co-Signer callback: `TYPED_MESSAGE` 본문 `extraParameters.rawMessageData.messages[0].content`에 EIP-712 전체가 옴, digest 칸은 없음 [시험 cosigner R9]. APPROVE 응답 뒤 서명 완료 [시험 cosigner R11]. 주의: 같은 메시지는 서명 캐시로 콜백 없이 돌아온 관찰 [시험 cosigner R7, FQ-30]. 3009·permit은 nonce가 매번 달라 캐시 영향 적음 [추론]. 콜백 계약 유지 여부는 미회신(FQ-28) | 서비스 계정 승인자(`RequestApproval` + `serviceAccountsCanApprove`)는 Dfns가 org에 켜야 함 [회신 DQ-45]. sandbox에선 "feature not enabled" [시험 aa-policy R7]. 승인 대기 요청에 EIP-712 내용이 어떻게 보이는지 [모름 — 시험 못 함]. 온프렘 validation gate 요청은 거래 hash·key ID·작업 종류 등만 [회신 DFNS-ANS-04] → 내용 검사엔 부족 [추론] |

- 정리: 3009·permit을 쓰면 "수취인 = 옴니버스, 금액 ≤ 입금 잔고" 검사는 Fireblocks는 Co-Signer callback, Dfns는 서비스 계정 승인자(켜진 뒤)로 우리가 해야 한다. 그 전엔 벤더 정책은 "이 입금 vault/지갑의 EIP-712 서명 허용/차단"까지만.
- 자체 Permit2는 최초 승인 뒤 서명 없이 relayer가 당기므로 벤더 정책 통제 지점이 relayer 거래 하나뿐이다(위 회신 지적). 통제는 컨트랙트 코드에 둬야 한다 [이전 PoC 95 "상한은 sweeper 코드 쪽에서 강제해야"].

## 4. Multicall3 배치

| 조합 | 되나 | 근거 |
|---|---|---|
| 3009 서명 N개 → relayer가 Multicall3 `aggregate3`로 `transferWithAuthorization` N번 | 됨(호출자 묶임 없음). 우리 relayer 필요 | Multicall3 호출의 msg.sender는 Multicall3 [ETH-MULTICALL-01]. 벤더 지갑의 `aggregate3` 제출은 두 벤더 모두 됨 [시험 batch-tx-events R11]. 3009를 Multicall3로 묶은 실호출은 Fireblocks에서 1회 됨 [FB-TX-46], Dfns S8은 Multicall3를 거치지 않음 [DFNS-FEE-03] |
| `aggregate3`의 `allowFailure` | true면 한 건 실패가 다른 건을 막지 않음 | [ETH-MULTICALL-01]. 이때 벤더 상태는 `COMPLETED`라 이동별 결과는 로그로 [시험 mixed-success-fail-bundle, PoC 95] |
| Fireblocks Universal Gasless 안에서 relayer = Multicall3 | 안 됨(상품이 relayer를 정하고 서명에 묶음) | [회신 2026-08-24] |
| Dfns Fee Sponsor 안에서 sponsor = Multicall3 | 안 됨(Dfns가 sponsor = 대납 지갑으로 메시지 생성) | [시험 dfns-fee-sponsor-7702 R4] |
| 운영 주소 relayer 자신을 벤더 대납으로(Fireblocks Gasless `CONTRACT_CALL` / Dfns `UserOperations`+`feeSponsorId`) | 됨(1회씩) | 3009 둘: Fireblocks 위임된 vault의 Multicall3 `aggregate3` [FB-TX-46], Dfns `UserOperations` 직접 묶음 [DFNS-FEE-03]. Ethereum Sepolia·USDC만 |
| Fireblocks 권장 | vault마다 거래 1건 + Universal Gasless + Co-Signer + relayer는 Wallet Pool | [회신 2026-09-07]. 단일 relayer vault는 nonce 한 줄이라 병목이라고 함 |

## 5. Tron·Solana 한 줄씩

- Tron
  - EOA+충전: Fireblocks Gas Station은 TRON 지원 [문서 Work with Gas Station]. Dfns는 Fee Sponsor 불가, 스폰서가 `freezeBalanceV2` 스테이킹 후 `DelegateResource`로 자원 위임 [회신 DQ-48, 문서 https://docs.dfns.co/networks/tron#fee-sponsorship]. Dfns 집금 문서도 "pre-funded TRX or TRON's native resource delegation" [문서 deposit-sweeping].
  - 3009·permit·Permit2: TRC-20 토큰의 지원 여부 [모름].
  - 7702·4337: 해당 없음 — "Tron does not support general account abstraction" [회신 DQ-48].
- Solana
  - 수수료 지급자(fee payer)를 따로 둘 수 있음: Dfns Fee Sponsor는 Solana(SPL) 지원 [DFNS-FEE-01, 회신 DQ-48], Fireblocks Solana Gasless는 fee payer vault [문서 https://developers.fireblocks.com/docs/gasless-transactions]. 7702 같은 위임이 아니고 주소도 그대로다 [추론: 계정 코드 변경이 없음].
  - 3009·permit·Permit2(EVM 표준): 해당 없음. SPL `Approve`(delegate)가 비슷한 역할 [추론, 근거 없음].
  - 7702·4337: 해당 없음.

## 6. 직접 시험이 필요한 항목 (묻기 전에 시험)

| # | 벤더 | 시험 | 기대 관찰값(볼 칸) |
|---|---|---|---|
| S1 | Fireblocks | 입금 vault `TYPED_MESSAGE`로 USDC `TransferWithAuthorization`(to = 옴니버스 vault) 서명 → **Fireblocks 밖 주소**(예: Dfns 지갑)가 USDC `transferWithAuthorization` 제출 | ① 서명 거래 `COMPLETED`·`signedMessages` ② 옴니버스 vault에 `TRANSFER`·`UNKNOWN`·`sourceAddress` = 입금 vault 주소·`blockchainIndex` ③ **입금 vault 쪽에 출금 거래가 생기는지**, `notBroadcastByFireblocks` 값, 잔고 갱신 시각 ④ `typedMessageEnrichment`·`policyEnrichment`에 to·value가 풀리는지 |
| S2 | Fireblocks | S1과 같은 서명 둘 이상을 **같은 workspace relayer vault**가 `CONTRACT_CALL` Multicall3 `aggregate3`로 제출(한 건은 일부러 실패) | relayer 거래 `networkRecords`의 `source` = 입금 vault 여부, 옴니버스 들어온 거래 없음 재확인, 실패 건 흔적, `network_records.processing_completed` |
| S3 | Dfns | 입금 지갑 `Eip712`로 USDC `TransferWithAuthorization` 서명 → **Dfns 밖 주소**가 제출 | 입금 지갑 이력 `Out`·`index`·`from`, `wallet.blockchainevent.detected`(Out), 옴니버스 `In`, `wallet.transfer.*`가 없음 |
| S4 | Dfns | S3 서명 둘 이상을 같은 org relayer 지갑이 Broadcast `Transaction`으로 Multicall3 `aggregate3` 제출(한 건 실패) | relayer `wallet.transaction.*`, 이동별 In/Out 줄, 실패 건 흔적 |
| S5 | 두 벤더 | 같은 3009를 permit + `transferFrom`으로, USDC `Permit` 서명 | 정책 동작(S6과 같이), 이력 모양이 3009와 같은지 |
| S6 | Fireblocks | `TYPED_MESSAGE` 규칙의 Message parameters(advanced)로 `to` = 옴니버스만 허용(우리 workspace에서 EA가 켜지는지부터) + Co-Signer callback에서 to·value 검사 후 APPROVE/REJECT | 규칙이 USDC 도메인에 걸리는지, REJECT 때 `CANCELLED`/`REJECTED_BY_USER` |
| S7 | Dfns | `Wallets:Sign` 정책을 입금 지갑 태그(`walletTags`)로 걸고 `Eip712` 3009 서명 | 범위 거르기 동작(지갑 id 외 범위는 시험 안 됨). 서비스 계정 승인자가 켜지면 승인 객체에 EIP-712 내용이 보이는지 |
| S8 | 두 벤더 | 운영 주소 relayer 자신을 대납으로: Fireblocks `useGasless` `CONTRACT_CALL`(aggregate3), Dfns `UserOperations`+`feeSponsorId`(transferWithAuthorization 호출) | 대납 거래 성공, relayer만 7702 위임, 입금 EOA 코드 `0x` 유지 |
| S9 | Fireblocks | Gas Station: ETH 0 입금 vault에 USDC 입금 → 자동 충전 → 일반 `TRANSFER` 집금 | 충전 시작 조건(토큰 입금만으로 되는지), 충전 거래의 `source` `GAS_STATION`, 충전·집금 시각 |
| S10 | 공용 | KRWK 컨트랙트(Ethereum·Base)에 `transferWithAuthorization`·`permit`·`DOMAIN_SEPARATOR`가 있는지 읽기(eth_call/코드 확인) | 함수 유무·도메인 name·version |
| S11 | (선택) 두 벤더 | 7702 실행 메시지를 relayer/sponsor = Multicall3로 우리가 직접 서명(Fireblocks `TYPED_MESSAGE` — 위임 계약 메시지가 막히는지, Dfns `Eip712` `HandleOps`) | 서명이 나오는지·체인 실행 |

## 7. 이번에 못 본 것

- Fireblocks 헬프센터 "Transactions not broadcast by Fireblocks" 본문(403). 검색 요약만 봄.
- Fireblocks Typed Message policy rules는 2026-05 사본 기준(Early Access). 현재 상태 [모름].
- Circle USDC의 3009·2612는 Circle 블로그 기준(https://www.circle.com/blog/four-ways-to-authorize-usdc-smart-contract-interactions-with-circle-sdk). Ethereum·Base 배포본별 확인은 S10과 함께.
- 온프렘 Dfns에서 `Eip712` 서명·정책 동작은 확인 전(aa-decision-draft 6절과 같음).

## 8. 토큰 집금 호환 확인 항목

- 운영용 KRWK는 아직 없다(사용자 2026-11-06).
- 테스트넷 KRWK는 임의로 만든 것이다. 테스트넷 결과는 운영 KRWK의 근거가 아니다.
- 토큰마다 확인할 것:
  - ERC-3009 `transferWithAuthorization` 유무 — 있으면 서명 하나로 집금.
  - ERC-2612 `permit` 유무 — 있으면 `permit` + `transferFrom`으로 집금.
  - 둘 다 없으면 입금 주소가 일반 토큰 송금을 한다 — 7702 벤더 대납(1절 표, 벤더·체인·자산 지원 범위 안)이나 입금 주소에 가스 채우기.
  - EIP-712 도메인 `name`·`version` — 체인마다 다를 수 있다. 테스트넷 KRWK는 Ethereum Sepolia "StableCoin"·"1", Base Sepolia "MobBaseCoin"·"1"(KRWK-TOKEN-02).
  - `decimals` — 테스트넷 KRWK는 18(KRWK-TOKEN-01).
  - 프록시 여부 — 구현이 바뀌면 기능도 바뀐다. 테스트넷 KRWK는 두 체인이 같은 구현 주소를 쓴다(KRWK-TOKEN-02).
- 테스트넷 KRWK는 ERC-3009 없음, ERC-2612 `permit` 있음(KRWK-TOKEN-02).
- 권고: 운영 KRWK를 만들 때 ERC-3009·ERC-2612 둘 다 넣도록 요청한다.
- 운영 스테이블 코인(메인넷) — 검증 소스 확인, 온체인 호출 아님([token-sweep-compat-source-check-2026-11-06.md](token-sweep-compat-source-check-2026-11-06.md), 근거 등록 전):

| 토큰(체인) | 3009 | 2612 permit | 도메인 version | decimals | 프록시 |
|---|---|---|---|---|---|
| USDC(Ethereum·Base) | 있음 | 있음 | "2" | 소스로 모름 | 있음 |
| RLUSD(Ethereum·Base) | 없음 | 있음 | "1" | 18 | 있음 |
| USDT(Ethereum) | 없음 | 없음 | 없음(EIP-712 도메인 함수가 없음) | 소스로 모름 | 없음 |
| JPYC(Ethereum) | 있음 | 있음 | "1" | 소스로 모름 | 있음 |

- USDT는 서명 집금이 안 되므로 입금 주소가 직접 송금한다 — 7702 벤더 대납을 쓰거나, 쓰지 못하거나 고르지 않으면 가스를 채운다.
- RLUSD는 `permit` + `transferFrom`으로 집금한다.
