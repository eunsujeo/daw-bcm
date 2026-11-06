# 문의 — 후속(M5): 정책·서명·가스

> 목적: MVP 이후 Sweep·Admin·Policy·Co-signer 설계에 필요한 항목. MVP 일정을 막지 않는다.

## Fireblocks

### FQ-08 (P2) RBF와 Gasless · 상태: 미문의(관련 회신 있음)

> RBF(가속)와 Gasless를 함께 쓸 수 있습니까? RBF 시 `travelRuleMessage`를 다시 보내야 합니까?

- 출처: [Gasless Transactions](https://developers.fireblocks.com/docs/gasless-transactions) · [java-sdk openapi.yaml v32.0.0](https://raw.githubusercontent.com/fireblocks/java-sdk/v32.0.0/api/openapi.yaml) — RBF: `TransactionRequest.replaceTxByHash`(EVM 전용, 정체 거래를 더 높은 수수료로 교체하거나 0 수수료로 drop), `TransactionResponse.replacedTxHash`, `POST /transactions/{txId}/drop`
- 영향: 정체 거래 가속(부스트) 설계. M3 송금 설계(수수료를 올린 재전송·대체된 txHash)에서 쓴다.
- 근거(자동 가속 판단 입력, 2026-10-16 등록 — ADR-0056): FB-TX-32(수수료 추정 — 30초마다 계산·캐시), FB-TX-33(거래 응답 `feeInfo`·`gasLimit` — `gasPrice`는 설명이 없어 단위를 시험으로 확인), FB-TX-34(요청 수수료 칸 — `maxFee` 설명 문장이 끝나지 않아 동작은 시험으로 확인), FB-TX-35(`blockInfo`·`numOfConfirmations` — 블록 포함은 상태 이름이 아니라 `blockInfo`로 본다). 이 질문(RBF와 Gasless, `travelRuleMessage`)은 이 근거로 풀리지 않는다.
- 직접 시험 근거(T12, 2026-10-16 등록): FB-TX-36(`feeInfo.gasPrice`는 블록 정보가 보인 뒤에만 나와 정체 중에는 없음), FB-TX-37(가속 거래 gas 한도가 원 거래보다 큼, 정체 중 노드는 대기 거래를 돌려줌). 이 관찰로 막힘 판단은 벤더 단가 대신 체인 읽기로 바뀌었다(ADR-0056 개정). 직접 시험이라 벤더 보장이 아니며, 이 질문(RBF와 Gasless, `travelRuleMessage`)은 그대로다.
- 직접 시험 근거(T13, 2026-10-17 등록): FB-TX-38(BCM 자동 가속 흐름 — 비상 정지 중 시도 없음, 체인 읽기 막힘 판단 → 가속 → 대체 → 확정), FB-TX-39(상한을 낮춘 실행은 가속 없이 HELD, 정체 거래가 nonce를 잡은 채 남음). 1회 테스트넷 관찰이며 벤더 보장이 아니다. 이 질문(RBF와 Gasless, `travelRuleMessage`)은 그대로다.
- 문서(2026-10-12 확인, [Boost Transactions](https://developers.fireblocks.com/reference/boost-transactions)): RBF는 Create Transaction에 정체 거래의 hash를 `replaceTxByHash`로 주면 같은 nonce·더 높은 수수료로 새 거래를 만들고 정체 거래는 빠진다. 새 거래는 원 거래가 CONTRACT_CALL이어도 TRANSFER 종류가 된다고 쓴다. Drop은 같은 RBF로 값 0·출발지와 같은 목적지의 거래로 바꿔 전송을 취소한다(Drop ETH (EVM) transaction by ID).
- 관련 회신(2026-02 Slack, Fireblocks CSM — 이전 프로젝트에서 받은 답, 원문은 이전 프로젝트 waas-wiki `sources/fireblocks/csm2_boost.txt`, 저장소에 옮기지 않음): ① 가속은 원 요청과 같은 파라미터로 거래를 만들고 `replaceTxByHash`를 지정하는 것이 맞다("Yes"). ② 가속 거래의 종류가 TRANSFER로 바뀌는 것은 원 거래가 CONTRACT_CALL일 때뿐이다("only for CONTRACT_CALL" — 문서는 "새 거래는 TRANSFER"라고만 쓴다). ③ 가속 거래의 `externalTxId`는 원본과 같은 값을 써도 된다고 했다("I believe you can use the same ID" — 확답이 아니다). ④ 승인은 직렬화 전에 받기 때문에(승인을 기다리는 동안 수수료가 바뀔 수 있어 승인 뒤에 직렬화한다) `rawTx`는 서명 단계에만 있고, `replaceTxByHash`도 서명 단계에서만 보낼 수 있다고 했다. 질문자가 승인·서명 콜백에 원 거래를 가리키는 값을 넣어 달라고 하자, 승인·서명 흐름도를 주면 제품팀과 해법을 논의하겠다고 했다 — 추가 여부는 확인되지 않았다. ⑤ 수수료가 너무 낮아 걸린 거래는 API로 취소하고 다른 nonce로 다시 보내는 방법을 생각해 봤는지 물었다(대안 제안 — "Have you considered automatically canceling the TX by the API and the resubmitting using a different nonce?").
- 이전 프로젝트의 관찰(벤더 답 아님, 같은 스레드의 질문자 시험): MINT 거래를 가속해도 종류가 MINT로 남았다. 승인만 하는 co-signer의 콜백에는 가속·취소(drop) 요청이 어느 원 거래에 대한 것인지 알려 주는 값(원 txId·`replacedTxHash`·nonce 등)이 없었다. 가속·취소(drop) 모두 새 거래의 Get Transaction by ID 응답 `replacedTxHash`에 이전 거래를 가리키는 값이 담겼다(질문자 표현은 "the previous transaction's ID" — hash인지 id인지 시험으로 확인). 근거로 쓰기 전에 직접 시험으로 다시 본다.
- 남은 질문: 위 질문 그대로(RBF와 Gasless를 함께 쓸 수 있는지 — 이전 프로젝트의 헬프센터 사본에는 "Gasless Relay does not support auto-boosting for stuck transactions"만 있다, RBF 때 `travelRuleMessage`를 다시 보내야 하는지). 가속·취소 때 원 거래의 상태·알림, 새 txHash의 알림은 직접 시험으로 본다.

### FQ-09 (P2) TAP 제한 범위 · 상태: 미문의

> TAP로 ERC-20 approve의 allowance 상한을 제한할 수 있습니까? EIP-712 서명을 제한할 수 있습니까?

- 출처: [Set Policies (TAP)](https://developers.fireblocks.com/docs/set-transaction-authorization-policy)
- 영향: Sweep(approve + transferFrom) 통제.
- 문서(2026-11-03 확인, [Policies developer guide](https://developers.fireblocks.com/reference/configure-transaction-authorization-policy)): 규칙 종류에 `TYPED_MESSAGE`가 있고, Typed Message 규칙은 받는 쪽(DST) 제한을 두지 않는다. `CONTRACT_CALL` 규칙에 `applyForTypedMessage`를 켜면 EIP-712·ETH personal message 서명에도 맞는다. EIP-712 도메인·메시지 안 값(금액·받는 주소)으로 거르는 칸은 문서에 없다.
- 관련 직접 시험(Dfns, 2026-11-03): Dfns 정책의 금액·받는 주소 규칙은 `Eip712` 서명에서 값을 뽑지 못해 늘 걸렸다 — [aa-policy-direct-test-2026-11-03.md](aa-policy-direct-test-2026-11-03.md). Fireblocks는 공유 workspace라 정책 변경 시험을 하지 않았다.
- 문서(2026-11-03 추가, [Typed Message policy rules](https://support.fireblocks.io/hc/en-us/articles/27421604639900-Typed-Message-policy-rules) — 웹은 로그인 필요, 사본 2026-05-19): `TYPED_MESSAGE` 규칙에 칸 단위 거르기가 있다("Add message parameters (advanced) … choose a specific parameter from the message type and set the value it must match"). Early Access, 플랫폼 preset은 Hyperliquid·OpenSea·Blur(mainnet), Safe는 계획. 위 개발자 문서 줄의 "메시지 안 값으로 거르는 칸은 문서에 없다"는 이 도움말 문서로 바뀐다.
- 남은 질문: allowance 상한. EIP-712는 Message parameters를 우리 workspace·테스트넷에서 쓸 수 있는지, 임의 EIP-712(SafeOp)의 칸·중첩 칸·bytes 안까지 거르는지.

### FQ-10 (P2) Co-signer Callback Java 참조 구현 · 상태: 미문의

> API Co-signer Callback Handler의 Java 참조 구현이나 권장 라이브러리가 있습니까?

- 출처: [Co-signer callback response object](https://developers.fireblocks.com/reference/response-object)
- 영향: Callback Handler 구현 방식. 응답 30초 제한, APPROVE·REJECT·RETRY(IGNORE는 승인 요청만)는 확인됨([Response object](https://developers.fireblocks.com/reference/response-object)).

### FQ-25 (P2) AML 스크리닝 실패 시 통과(Skip on failure)를 끈 때의 보장 · 상태: 후보 — 쓸지 미정, 보내지 않음(2026-10-26)

> 들어온 거래의 AML 스크리닝에서 "Skip on failure"(장애·대기 시간 초과 때 통과)를 끄면, 스크리닝 결과가 나오기 전에는 그 거래가 `COMPLETED`가 되지 않는다고 보장합니까?

- 출처: [Sub-statuses](https://developers.fireblocks.com/reference/sub-statuses)(동결 하위 상태 — FB-TX-40) · [Compliance Policies](https://developers.fireblocks.com/docs/compliance-policies)(장애 시 우회 설정·제공자 예외) · [스크리닝 흐름](https://developers.fireblocks.com/docs/why-screen-through-fireblocks)
- 영향: 입금 AML 동결을 켤 경우 확정 전에 동결을 알 수 있는지. 지금 동결 하위 상태 셋은 입력째 보류(`SCREENING_HELD`), 해제 뒤 `COMPLETED`가 오면 지금 규칙으로 확정된다 — 설계 [m2-events.md](../../design/m2-events.md) '입금 AML 스크리닝·동결' 줄.
- 직접 시험 후보(묻기 전에): 테스트넷 입금 하나를 API `freeze`·`unfreeze`해 status·subStatus·웹훅·vault 잔고를 본다.

### FQ-26 (P2) 우리 테스트넷 workspace에서 AML 제공자를 켜는 계약 범위 · 상태: 후보 — 쓸지 미정, 보내지 않음(2026-10-26)

> 우리 테스트넷 workspace에서 AML 스크리닝 제공자(예: Chainalysis)를 켜려면 지금 계약 범위 안에서 되는지, 추가 계약·절차가 필요한지 알려 주세요.

- 출처: [What You Can Connect — Availability and requirements](https://developers.fireblocks.com/docs/what-you-can-connect) — 제공자별 Testnet 지원·유료 여부·Support 활성화·API key 요건, Travel Rule 제공자별 Testnet 지원·설정 요건은 이 표에 있다(일반 조건은 묻지 않는다).
- 영향: FQ-25의 직접 시험을 테스트넷에서 할 수 있는지.

### FQ-27 (P1) 정체 거래 drop이 `INVALID_FEE`로 실패함 · 상태: 보냄, 회신 대기(2026-10-27)

> 우리 테스트넷 workspace에서 mempool에 걸린 USDC 거래에 drop을 부르면 대체 거래가 체인에 나가기 전에 `FAILED`/`INVALID_FEE`로 끝납니다. 원인이 무엇이고, ERC-20 같은 토큰 거래에 drop을 쓸 수 있는지, 쓸 수 있다면 어떻게 불러야 하는지 알려 주세요.

- 출처: [java-sdk openapi.yaml v34.0.0](https://raw.githubusercontent.com/fireblocks/java-sdk/v34.0.0/api/openapi.yaml) `dropTransaction`("Drops a stuck ETH (EVM) transaction and creates a replacement transaction with 0 amount.", 요청 `txId`·`feeLevel`·`gasPrice`) · FB-TX-24(`replaceTxByHash`의 drop 설명) · [Boost Transactions](https://developers.fireblocks.com/reference/boost-transactions)
- 직접 시험 근거(2026-10-27 등록): FB-TX-44 — API(`feeLevel` HIGH, `gasPrice` "2", `gasPrice` "100")와 콘솔(Fast) drop 네 번 모두 대체 거래(ETH 0, 같은 vault로)가 5~10초 만에 `INVALID_FEE`·txHash 없음·`networkFee` -1. 출발 vault ETH 0.0455. 같은 정체 거래는 가속(`replaceTxByHash`)으로 풀렸다. 기록 [nonce-direct-test-2026-10-27.md](nonce-direct-test-2026-10-27.md) R20·R21·R22.
- 영향: 막힌 송금을 돈을 보내지 않고 끝낼 방법. drop을 쓸 수 없으면 Fireblocks에서 막힌 거래를 푸는 방법은 가속뿐이고, 그때 원 송금은 결국 나간다. Dfns는 Cancel이 동작했다(DFNS-TX-24).
- 발송 문안: [send/fireblocks-drop-2026-10-27.md](send/fireblocks-drop-2026-10-27.md) · 영문 [send/fireblocks-drop-2026-10-27.en.md](send/fireblocks-drop-2026-10-27.en.md)

### FQ-28 (P2) Co-Signer 콜백 본문의 EIP-712 내용 · 상태: 시험으로 답(2026-11-03, 1회 관찰) — 계약 유지 여부만 남음

> `TYPED_MESSAGE`(EIP-712) 서명 요청 때 API Co-Signer 콜백 본문의 `extraParameters.rawMessageData.messages[].content`에 생성 요청의 EIP-712 객체(`types`·`domain`·`primaryType`·`message`)가 바뀌지 않고 들어옵니까? 이 칸을 콜백 본문의 공식 계약으로 유지합니까?

- 출처: [Approve transactions](https://developers.fireblocks.com/reference/approve-transactions)(`rawMessageData`는 `RAW`용으로만 적힘, 문서에 없는 칸을 기대하지 말라는 문구는 [Basic code example](https://developers.fireblocks.com/cosigners/callback-handler/basic-code-example))
- 영향: 4337 userOp를 Fireblocks `TYPED_MESSAGE`로 서명할 때 콜백이 금액·받는 주소를 검사할 수 있는지 — 검토 메모 [aa-erc4337-prep.md](../../design/aa-erc4337-prep.md) 4.2절.
- 직접 시험(답, 근거 ID 등록 전): 콜백 서버 배포 뒤 SafeOp `TYPED_MESSAGE`의 콜백 본문 `extraParameters.rawMessageData.messages[0].content`에 EIP-712 `types`·`domain`·`primaryType`·`message`가 요청과 같게 왔다(`callData` 포함) — [cosigner-direct-test-2026-11-03.md](cosigner-direct-test-2026-11-03.md) R9. 남은 질문: 이 칸을 공식 계약으로 유지하는지.
- 앞선 시도: 처음엔 시작 전에 막힘(정책 서명자 지정·콜백 서버 없음) — [aa-guard-direct-test-2026-11-03.md](aa-guard-direct-test-2026-11-03.md) "Co-Signer 콜백 시험". 뒤에 정책 규칙은 더했으나 콜백 등록이 owner 승인 전에 취소됨. 그 사이 서명 1건은 `COMPLETED`(콜백 미적용은 추론, 서버 기록 미확인). 서명자를 기존 콜백 API user로 바꾼 새 메시지는 `AUTHORIZATION_FAILED`(사용자 관찰: 콜백 서버 미배포로 보임, 원인은 추론) — [cosigner-direct-test-2026-11-03.md](cosigner-direct-test-2026-11-03.md) R1·R4·R5·R8. 답 없음.

### FQ-29 (P2) Co-Signer 콜백에서 받는 서명 해시 · 상태: 시험으로 일부 답(2026-11-03, 1회 관찰) — 해시는 안 옴, 보장 질문 남음

> `TYPED_MESSAGE` 콜백에서 MPC가 실제로 서명할 해시(EIP-712 digest)를 받을 수 있습니까? 콜백이 승인한 내용과 실제 서명 대상이 같다고 보장합니까?

- 출처: [Approve transactions](https://developers.fireblocks.com/reference/approve-transactions)(`rawTx.payload`는 따로 켜는 거래용 칸, EU 클라우드에선 안 옴)
- 영향: FQ-28과 같음.
- 직접 시험(일부 답, 근거 ID 등록 전): 콜백 본문에 서명할 해시(digest) 칸은 없었다 — [cosigner-direct-test-2026-11-03.md](cosigner-direct-test-2026-11-03.md) R9. 콜백이 받은 EIP-712 내용으로 해시를 직접 계산할 수는 있다(추론). 남은 질문: 콜백이 승인한 내용과 실제 서명 대상이 같다는 보장.

### FQ-30 (P2) 서명 캐시와 Co-Signer 콜백 · 상태: 미문의(2026-11-03)

> API로 낸 `TYPED_MESSAGE`가 서명 캐시 때문에 콜백 없이 서명되는 경우가 있습니까? workspace에서 서명 캐시를 끄면 모든 typed message가 매번 콜백을 거친다고 보장합니까?

- 출처: [Caching signatures](https://developers.fireblocks.com/reference/caching-signatures)("This signature may be returned repeatedly, skipping additional approval and signing processes.")
- 영향: 콜백 검사를 건너뛰는 길이 있는지.
- 직접 시험(일부 답, 근거 ID 등록 전): 같은 SafeOp를 다시 요청하자 앞 서명이 0.2~0.4초 만에 그대로 돌아왔고, 정책의 서명자를 바꾼 뒤에도 같았다(`signedBy`도 앞 서명자) — [cosigner-direct-test-2026-11-03.md](cosigner-direct-test-2026-11-03.md) R7. 콜백을 거치지 않았다는 것은 추론. 남은 질문: 캐시를 끄는 방법·끄면 매번 콜백을 거친다는 보장, 정책이 바뀌면 캐시를 무효로 하는지.

### FQ-31 (P2) Co-Signer 콜백 `RETRY`의 실제 동작 · 상태: 미문의(2026-11-03)

> 서명 요청에서 콜백이 `RETRY`를 돌려주면 재시도합니까, 바로 실패합니까? 응답 객체 문서(기본 3분 간격·20번·총 60분)와 구조 문서("returns retry, the request fails")가 다릅니다.

- 출처: [Response object](https://developers.fireblocks.com/reference/response-object) · [Co-Signer architecture](https://developers.fireblocks.com/cosigners/overview/cosigner-architecture-overview)
- 영향: 콜백 판단이 30초를 넘을 때의 처리.
- 직접 시험: FQ-28과 같은 까닭으로 막힘. 시험이 열리면 묻기 전에 시험한다.

## Dfns

### DQ-42 (P2) Vaults 입금 격리·해제의 온프렘 제공 release · 상태: 후보 — 쓸지 미정, 보내지 않음(2026-10-26)

> 우리가 쓸 온프렘 release에 Vaults 입금 격리와 격리 해제 endpoint(Release Quarantine)·그 권한·정책 기능이 포함됩니까? 포함되지 않는다면 최소 release 번호와 제공 일정은 무엇입니까?

- 출처: [Dfns Vaults](https://dfns.co/article/vaults) · [Release Quarantine](https://docs.dfns.co/api-reference/vaults/release-quarantine) · [Policies](https://docs.dfns.co/api-reference/policies)(`Vaults:ReleaseQuarantine`, 일반 지갑의 스크리닝은 알림만 — `NoAction`) — 격리 해제 API 자체는 공개 문서에 있다.
- 영향: 입금 AML 동결을 켤 경우 Dfns에서도 같은 보류를 할 수 있는지(설계 [m2-events.md](../../design/m2-events.md) '입금 AML 스크리닝·동결' 줄). 지금 BCM이 쓰는 일반 지갑에는 동결이 없다. API 호출 결과는 환경이 마련되면 직접 시험 후보로 둔다.

### DQ-45 (P2) 서비스 계정을 정책 승인자로 · 상태: 켜짐(2026-11-06)

> 승인자가 서비스 계정인 `RequestApproval` 정책을 만들면 "feature not enabled"가 납니다. 이 기능은 어떻게 켤 수 있고, 설정 조건이 있습니까?

- 출처: [Build programmable approval policies](https://docs.dfns.co/solutions/build-programmable-approval-policies)(서비스 계정이 승인 대기 요청을 풀어 보고 승인·거절하는 방법)
- 영향: 정책 규칙이 userOp `Eip712` 서명의 금액·받는 주소를 보지 못해, 자동 승인자로 내용을 확인하는 길이 있는지 — 검토 메모 [aa-erc4337-prep.md](../../design/aa-erc4337-prep.md) 3절 "서명 정책".
- 직접 시험(SaaS, 근거 ID 등록 전): 정책 만들기가 HTTP 400 "Cannot create policy with service account approvers: feature not enabled."(R7), 금액 한도·받는 주소 허용 목록 규칙은 `Eip712` 서명을 값과 관계없이 막음(R2·R4) — [aa-policy-direct-test-2026-11-03.md](aa-policy-direct-test-2026-11-03.md).
- 문안: [send/dfns-aa-2026-11-03.md](send/dfns-aa-2026-11-03.md) · 영문 [send/dfns-aa-2026-11-03.en.md](send/dfns-aa-2026-11-03.en.md) 1번.
- Dfns 회신 원문(2026-11-05, Slack, 근거 ID 등록 전):

  > On your first question:
  >
  > The feature has to be switched on for your organization by [Dfns 담당자 두 명]. Once it's enabled, the policy must meet these requirements:
  >
  > Set serviceAccountsCanApprove: true on each approval group that should accept service account votes. The default is false.
  > List each service account explicitly in approvers.userId.in. Wildcards are not allowed.
  > Make sure each named approver holds the Policies:Evaluations:Vote permission. This applies to every named user or service account.
  > Keep in mind that service accounts inside a user group are not counted toward the quorum. List them directly.
  >
  > Votes from service accounts count toward the quorum. A service account rejection denies the entire approval. Mixed groups with human and service account approvers are supported.
  >
  > Example action:
  >
  > ```json
  > {
  >   "kind": "RequestApproval",
  >   "approvalGroups": [
  >     {
  >       "quorum": 1,
  >       "approvers": {
  >         "userId": {
  >           "in": ["us-xxxxx-xxxxx-xxxxxxxxxxxxxxxx"]
  >         }
  >       },
  >       "serviceAccountsCanApprove": true
  >     }
  >   ]
  > }
  > ```
  >
  > The us-… value is a placeholder for your service account's ID.

- 그대로 옮긴 번역:

  > 첫 번째 질문에 대해:
  >
  > 이 기능은 [Dfns 담당자 두 명]이 여러분의 조직에 켜 줘야 합니다. 켜진 뒤에는 정책이 다음 요건을 갖춰야 합니다:
  >
  > 서비스 계정의 투표를 받아야 하는 각 승인 그룹에 serviceAccountsCanApprove: true를 설정하세요. 기본값은 false입니다.
  > 각 서비스 계정을 approvers.userId.in에 명시적으로 나열하세요. 와일드카드는 허용되지 않습니다.
  > 이름이 지정된 각 승인자가 Policies:Evaluations:Vote 권한을 갖고 있는지 확인하세요. 이는 이름이 지정된 모든 사용자나 서비스 계정에 적용됩니다.
  > 사용자 그룹 안에 있는 서비스 계정은 정족수에 세지 않는다는 점을 기억하세요. 직접 나열하세요.
  >
  > 서비스 계정의 투표는 정족수에 셉니다. 서비스 계정이 거절하면 승인 전체가 거부됩니다. 사람과 서비스 계정 승인자가 섞인 그룹도 지원됩니다.
  >
  > 예시 action:
  >
  > ```json
  > {
  >   "kind": "RequestApproval",
  >   "approvalGroups": [
  >     {
  >       "quorum": 1,
  >       "approvers": {
  >         "userId": {
  >           "in": ["us-xxxxx-xxxxx-xxxxxxxxxxxxxxxx"]
  >         }
  >       },
  >       "serviceAccountsCanApprove": true
  >     }
  >   ]
  > }
  > ```
  >
  > us-… 값은 여러분의 서비스 계정 ID 자리 표시자입니다.

- 회신으로 정한 규칙:
  - 서비스 계정 승인자는 Dfns가 조직에 기능을 켜야 쓸 수 있다.
  - 서비스 계정은 승인 그룹의 `approvers.userId.in`에 직접 나열하고 그 그룹에 `serviceAccountsCanApprove: true`를 둔다. 사용자 그룹 안의 서비스 계정은 정족수에 세지 않는다.
  - 승인자마다 `Policies:Evaluations:Vote` 권한이 있어야 한다.
  - 서비스 계정이 거절하면 승인 전체가 거부된다.
- 후속: sandbox 조직 기능 켜기 요청 보냄(2026-11-06, Slack 스레드 답글). 집금(입금 지갑 3009·2612 서명) 통제를 시험 중이라, 서비스 계정 승인자로 받는 주소를 보고 승인·거절하는 것을 시험하려는 요청이다.
- 보낸 원문(2026-11-06):

  > Thanks. Could you enable this feature for our sandbox organization (or-01k27-hj14s-epfpqfl8m8nmqs8k)?
  >
  > We are testing options for sweeping customer deposit wallets, including EIP-3009 and EIP-2612 signatures. Our policy rules cannot check the recipient or the amount inside an Eip712 signature. So we want to test whether a service account can read the pending approval and approve only when the recipient is our omnibus wallet, and reject otherwise.

- 그대로 옮긴 번역:

  > 감사합니다. 우리 sandbox 조직(or-01k27-hj14s-epfpqfl8m8nmqs8k)에 이 기능을 켜 주실 수 있습니까?
  >
  > 우리는 EIP-3009와 EIP-2612 서명을 포함해 고객 입금 지갑을 집금하는 방법들을 시험하고 있습니다. 우리 정책 규칙은 Eip712 서명 안의 받는 주소나 금액을 확인할 수 없습니다. 그래서 서비스 계정이 승인 대기 요청을 읽고, 받는 주소가 우리 옴니버스 지갑일 때만 승인하고 그렇지 않으면 거절할 수 있는지 시험하려고 합니다.

- Dfns 회신(2026-11-06, Slack 같은 스레드, 사용자 전달) — 켜짐. 첫 줄은 Dfns 쪽 내부 요청 문장으로 보이며 누가 썼는지는 적지 않는다. 회사 이름은 가렸다.

  > Let's enable all the features for [우리 회사] during their trial please
  >
  > Enabled!!

- 그대로 옮긴 번역:

  > 체험 기간 동안 [우리 회사]에 모든 기능을 켜 줍시다
  >
  > 켰습니다!!
