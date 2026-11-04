# 문의 — 지갑·주소 생성

> 목적: M1(지갑·주소 프로비저닝)의 자동 생성과 응답 유실 복구를 설계한다.
> 관련: [architecture.md 4.3 WalletProvisioningPort](../../design/architecture.md)

## 확인된 사실

- Dfns는 네트워크를 지정해 지갑을 만든다 — 지갑 하나가 한 네트워크에 속한다([dfns-sdk-java README](https://github.com/dfns/dfns-sdk-java), DFNS-WALLET-01).
- Dfns 지갑 생성에는 멱등 장치가 없고, List Wallets는 `externalId`·태그로 거를 수 없다 — 클라이언트에서 거르라고 안내한다([List Wallets](https://docs.dfns.co/api-reference/wallets/list-wallets), DFNS-WALLET-03).
- Fireblocks는 이미 있는 자산 wallet을 다시 만들면 1026 오류를 낸다(FB-VAULT-03). vault 목록은 `customerRefId`로 거를 수 없다(FB-VAULT-04). vault 이름·`customerRefId`의 유일성은 문서에 없다(FB-VAULT-02).
- Fireblocks는 vault 계정 아래 자산별 vault wallet을 만들고 그 응답에 주소가 있다. 별도 입금 주소 생성 API는 UTXO·Tag/Memo 자산 전용이라 Ethereum·Base(계정형)에서는 실패한다 — MVP는 vault wallet 응답의 주소를 쓴다([VaultsApi](https://github.com/fireblocks/java-sdk/blob/v32.0.0/src/main/java/com/fireblocks/sdk/api/VaultsApi.java), FB-VAULT-01).

## Dfns

### DQ-17 (P0) 지갑 생성 응답 유실 시 복구 · 상태: 회신(2026-10-01, 일부)

> 지갑 생성에는 멱등 장치가 없고 List Wallets는 `externalId`로 거를 수 없는 것으로 확인했습니다.
> ① 생성 응답이 유실됐을 때 권장하는 복구 방법은 무엇입니까? 전체 목록을 스캔해 `externalId`로 찾는 방식이 맞습니까?
> ② 생성 직후 List Wallets에 바로 나타납니까(read-after-write)? 늦게 나타날 수 있다면 최대 얼마나 늦습니까?
> ③ List Wallets를 여러 페이지에 걸쳐 스캔하는 동안 새 지갑이 생기면 항목이 빠지거나 겹칠 수 있습니까(페이지 일관성)? Archived·삭제된 지갑도 목록에 나옵니까?
> ④ 지갑 `externalId`에 유일성 제약이 있습니까(같은 값으로 두 번 만들면 거절됩니까)? 같은 `externalId`로 동시에 두 번 만들면 어떻게 됩니까? 앞으로 지갑 생성 멱등을 지원할 계획이 있습니까?
> ⑤ 지갑 `status`의 `Inactive`·`Archived`는 각각 무엇을 뜻합니까? 생성 응답이 `Active`가 아닐 수 있습니까? `Active` 전에도 주소로 입금을 받을 수 있습니까? 생성 응답의 주소는 언제부터 입금에 쓸 수 있습니까?

- 출처: [Create Wallet](https://docs.dfns.co/api-reference/wallets/create-wallet) · [List Wallets](https://docs.dfns.co/api-reference/wallets/list-wallets) · [Idempotency](https://docs.dfns.co/api-reference/idempotency)
- 영향: 응답 유실 시 지갑 중복 생성 위험. 현재 설계(ADR-0027, 2026-10-08)는 스캔에서 찾지 못하면 **다시 만든다** — 계정 키를 함께 쓴 뒤로(ADR-0016) 키 하나에 네트워크마다 지갑 하나라(DFNS-WALLET-07) 다시 만들어도 중복 지갑이 생기지 않는다. 다시 만들 때 오류는 판단 불가로 두고 다시 조회한다(m1-wallet.md §6.5).
  (역사 메모) 처음 설계: "스캔에서 찾지 못해도 자동 재생성하지 않고 보류한다. 안전 조건이 확인되면 자동 재생성을 검토한다." 아래 회신의 '같은 externalId로 다시 만들면 중복 지갑'은 지갑마다 새 키를 만들던 때의 이야기다.
- 관련 회신: 2026-09-29 서면 회신 — Dfns 권장은 wallet API로 키를 하나씩 만드는 것이고 bulk(`POST /wallets/bulk-create`, 202 + job, HD 파생 키)는 선택(DFNS-ANS-01·DFNS-ANS-02, [서면 회신](../source/dfns/DFNS-Response-OnPrem-Build-Plan-v1.0.md) p.02). BCM은 하나씩 생성하므로 이 질문은 그대로 유효.
- 회신: 2026-10-01 Slack(설계 후속 2 회신) — 우리 이해가 맞다. 같은 externalId로 지갑을 다시 만들면 거절되지 않고 중복 지갑이 하나 더 생긴다. 5xx나 시간 초과 응답을 받으면 다시 보내기 전에 List Wallets를 조회해 externalId를 클라이언트에서 대조하라고 권한다. 근거: DFNS-ANS-14. 남은 것: 생성 직후 List Wallets에 바로 나타나는지(read-after-write), 페이지를 넘기는 사이 항목이 빠지거나 겹치는지 — 권장 복구가 목록 조회라 되물을 대상이다(정본 ②③).
- (역사 메모) 되묻기는 처음에 보류하고 Dfns SaaS 계약 테스트로 먼저 확인하기로 했다(2026-10-01 사용자).
- 묻지 않기로 함(2026-10-01 사용자 결정): 생성 직후 반영이 보장인지는 묻지 않는다 — 답이 와도 지금 설계가 바뀌지 않고(그때 설계: 목록에서 못 찾으면 보류 — 2026-10-08 ADR-0027 뒤로는 못 찾으면 다시 만들고 중복은 키 하나에 네트워크마다 지갑 하나로 막힌다), 재측정에서도 응답 직후 첫 조회에 보였다. 운영에서 보류가 자주 생기면 그때 묻는다.
  시험: 지갑 생성 직후 List Wallets 반복 조회로 나타나기까지 걸리는 시간, 여러 페이지 조회 중 새 지갑을 만들 때 누락·중복.
- SaaS 관찰(2026-10-01, 보장 아님·evidence 아님): 생성 요청 시작부터 약 2~3초 뒤 목록에 보임(3회, 생성 응답 시간 포함), 작은 표본(지갑 8~11개)에서 조회 중 생성 시 누락·중복 없음. (역사 메모: 이 관찰을 처음 되묻기 문안에 넣었다.)
- SaaS 재측정(2026-10-01, 보장 아님·evidence 아님): 생성 호출 1272~3052ms(사용자 액션 서명 포함), 생성 응답 직후 첫 목록 조회(1쪽, 소요 297~866ms, 응답 기준 완료 +299~+866ms)에서 8회 모두 보임 — 앞의 2~3초는 거의 생성 호출 시간이었다. 응답 시점에 이미 반영됐는지는 단정하지 않는다(작은 표본·1쪽·SaaS). (역사 메모: 이 결과로 되묻기 1번을 "바로 반영이 보장인지"로 줄였다가, 이후 DQ-17은 묻지 않기로 했다.) 현재 상태: DQ-17 ②③은 미문의·묻지 않기로 함(2026-10-01 사용자 결정) — 이미 받은 복구 권고 회신(5xx·시간 초과 뒤 List Wallets 대조, DFNS-ANS-14)은 그대로 유효하고, 지금 설계는 목록에서 못 찾으면 다시 만든다(ADR-0027, 2026-10-08 — 그 전에는 보류).

### DQ-33 (P0) 지갑 생성 오류 응답과 실제 생성 여부 · 상태: 회신(2026-10-01, 일부)

> 지갑 생성(Create Wallet)에는 멱등 장치가 없어, 오류 응답을 받았을 때 지갑이 실제로 만들어졌는지 판단해야 합니다. API Errors 문서는 상태 코드별 일반 원인만 설명합니다.
> ① Create Wallet이 오류(4xx·5xx)를 돌려줬는데도 지갑이 만들어져 있을 수 있는 경우가 있습니까? 있다면 어떤 상태 코드·오류입니까?
> ② 반대로 "지갑이 만들어지지 않았음"을 보장하는 상태 코드·오류는 무엇입니까(예: 400 검증 실패, 401, 402, 403)?
> ~~③ 지갑 생성이 정책 승인 대기(202)가 될 수 있습니까? 그렇다면 지갑은 승인 전후 중 언제 만들어집니까?~~ (내림, 2026-09-30)

- 출처: [Create Wallet](https://docs.dfns.co/api-reference/wallets/create-wallet) · [API Errors](https://docs.dfns.co/api-reference/error-codes) · [dfns-sdk-java DfnsException](https://github.com/dfns/dfns-sdk-java/blob/aa54832889ec57388b3eed5390a183a1786b5098/src/main/java/co/dfns/sdk/DfnsException.java)
- ③을 내린 이유: 정책을 걸 수 있는 활동 종류는 `Wallets:Sign`·`Wallets:IncomingTransaction`·`Permissions:Assign`·`Permissions:Modify`·`Policies:Create`·`Policies:Modify`·`Registry:*`이고 지갑 생성은 없다. Create Wallet 문서의 응답도 200뿐이다([Create Policy](https://docs.dfns.co/api-reference/policies/create-policy) · [Create Wallet](https://docs.dfns.co/api-reference/wallets/create-wallet), 2026-09-30 조회).
- 영향: 오류 응답 뒤 생성 여부 판정. 회신 전에는 모든 오류를 판단 불가(Unknown)로 두고 복구 조회로 넘기며, 찾지 못하면 다시 만든다(DFNS-SDK-05, m1-wallet.md §6.5 — ADR-0027, 2026-10-08 전에는 보류). 회신으로 "생성 안 됨"이 보장된 코드만, 적용 범위와 evidence ID를 붙여 확정 거절 허용 목록에 넣는다(m1-wallet.md v1.5 §6.5). 오류 응답조차 받지 못한 응답 유실은 DQ-17.
- 회신: 2026-10-01 Slack(설계 후속 2 회신, DQ-17과 한 답) — 5xx·시간 초과 뒤에는 지갑이 만들어졌을 수 있다는 전제로 List Wallets 대조 뒤 재시도하라고 한다(①의 일부). "만들어지지 않았음"을 보장하는 오류(②)는 답이 없다. 근거: DFNS-ANS-14.
- (역사 메모) 되묻기는 처음에 보류하고 Dfns SaaS 계약 테스트로 먼저 확인하기로 했다(2026-10-01 사용자). 지금 문안은 DQ-33을 묻지 않는다 — 미생성을 보장하는 오류가 확인되지 않았으므로 모든 생성 오류는 판단 불가로 두고 목록 확인 뒤 못 찾으면 다시 만든다(m1-wallet.md §6.5 — ADR-0027, 2026-10-08 전에는 보류).
  시험: 형식 오류(400)·인증 실패(401)·권한 없음(403) 등 4xx 요청 뒤 List Wallets에 지갑이 생기지 않는지.
- SaaS 관찰(2026-10-01, 보장 아님·evidence 아님): 400(externalId 길이 초과)·401 뒤 지갑 0개. SDK가 사용자 액션 서명 단계 오류를 그대로 전파해 4xx가 어느 단계의 응답인지 가를 수 없었다 — 미생성 계약의 검증이 아니다. 403은 시험하지 않음. 실패 단계는 Dfns에 묻지 않는다 — 우리 호출 기록으로 확인할 문제로 본다(우리 판단). 벤더 HTTP 흐름(공개 문서): 사용자 액션 서명은 POST /auth/action/init → POST /auth/action → 본 요청(X-DFNS-USERACTION 헤더)의 별도 요청들이다([User Action Signing flows](https://docs.dfns.co/api-reference/auth/signing-flows), DFNS-AUTH-01 — SaaS 최신 문서 기준, 온프렘 동일 여부는 DQ-10·DQ-28). 우리 구현 과제(벤더 사실 아님): 지금 SDK 예외(DfnsException)만으로는 실패한 요청 경로가 보이지 않아, 그 경로를 남기는 방법을 구현 세션이 검토한다. (역사 메모: 처음 판 문안은 미생성을 보장하는 오류를 물었으나 지금 문안에서는 뺐다.)

### DQ-43 (P2) 조직당 주소 감시 최대 개수 · 상태: 보류(2026-11-05, 고객 주소는 AA로 만들지 않기로 함)

> 조직당 주소 감시(Address Watch)를 최대 몇 개까지 만들 수 있습니까(조직 지갑 한도는 얼마입니까)?

- 문서(2026-11-04 확인): 주소 감시는 조직의 지갑 한도에 들어가고 따로 정한 한도는 없다 — "Address watches count against your organization's wallet limit; there is no separate quota."([Address watches](https://docs.dfns.co/core-concepts/address-watches)). 한도 숫자는 문서에서 찾지 못했다. 처음 문안의 '지갑 수에 포함되나'는 이 문서로 답이 나와 뺐다.
- 영향: AA를 쓰면 스마트 계정마다 감시 주소가 하나씩 생길 수 있다 — 검토 메모 [aa-erc4337-prep.md](../../design/aa-erc4337-prep.md).
- 직접 시험(SaaS, 근거 ID 등록 전): 스마트 계정 둘에 주소 감시를 만들자 `Active`였고 잔고·이력·웹훅이 보였다 — [aa-direct-test-2026-11-02.md](aa-direct-test-2026-11-02.md) R10. 개수 한도는 보지 않았다.
- 보류(2026-11-05): 고객 주소는 AA로 만들지 않기로 해 AA 발송 문안에서 뺐다.

### DQ-47 (P2) 체인 활동 없는 주소의 주소 감시 · 상태: 보류(2026-11-05, 4337 시험 때 다시)

> 문서에는 감시할 주소가 "must already exist on chain"이라고 되어 있는데, sandbox에서 체인 활동 없는 주소에도 감시가 만들어지고 입금이 잡혔습니다. 체인 활동 없는 주소의 감시가 지원되는 동작입니까? 이 문장은 무엇을 뜻합니까?

- 문서(2026-11-04 확인): "The address must already exist on chain and is normalized to the form the indexer matches on (lowercase for EVM networks)." — [Create Address Watch](https://docs.dfns.co/api-reference/address-watches/create-address-watch).
- 직접 시험(SaaS, 근거 ID 등록 전): 체인 활동 없는 Safe 계산 주소에 감시가 `Active`로 만들어졌고, 계정을 배포하지 않은 채 받은 입금이 잔고·이력·웹훅에 보였다 — [dfns-watch-undeployed-direct-test-2026-11-04.md](dfns-watch-undeployed-direct-test-2026-11-04.md) R2·R4·R5.
- 영향: 고객 입금 주소를 스마트 계정으로 하면 배포 전 계산한 주소를 재고로 두고 감시한다 — 검토 메모 [aa-erc4337-prep.md](../../design/aa-erc4337-prep.md) 5.1·5.2.
- 보류(2026-11-05): 7702를 먼저 보므로 AA 발송 문안에서 뺐다. 4337 시험 때 다시 본다.

### DQ-50 (P2) 주소 감시를 만들기 전 주소의 이력 · 상태: 미문의(2026-11-05, 나중에 보냄 — 급하지 않음)

> 주소 감시를 만들기 전 그 주소의 이력(입금)을 가져올 방법이 있습니까?

- 직접 시험(SaaS, 근거 ID 등록 전): 감시 전 입금은 잔고·이력·웹훅에 안 나왔다. 다음 입금 때 감시 잔고는 체인 잔고(감시 전 몫 포함)와 같아졌고, 이력·웹훅엔 새 입금만 나왔다 — [dfns-watch-undeployed-direct-test-2026-11-04.md](dfns-watch-undeployed-direct-test-2026-11-04.md) R8~R12.
- 영향: 이번 시험(Base Sepolia 1회, 감시 생성 약 19분 뒤까지)에서는 감시 전 입금을 입금 기록으로 확인하지 못했다. 더 오래 지나 이력이 채워지는지는 보지 않았다.
- 문안: [send/dfns-aa-2026-11-03.md](send/dfns-aa-2026-11-03.md) · 영문 [send/dfns-aa-2026-11-03.en.md](send/dfns-aa-2026-11-03.en.md) 1번.

## Fireblocks

### FQ-14 (P0) vault 계정·vault wallet 생성 응답 유실 시 복구 · 상태: 일부 확인(직접 시험 2026-10-06), 나머지 미문의

> `Idempotency-Key`는 24시간이고 오류 응답도 저장되며, 이미 있는 자산 wallet은 1026 오류이고, vault 목록은 `customerRefId`로 거를 수 없는 것으로 확인했습니다.
> ① vault 계정 `name`·`customerRefId`에 유일성 제약이 있습니까? 없다면 24시간이 지난 뒤 응답 유실을 복구하는 권장 방법은 무엇입니까(`namePrefix` 조회가 맞습니까)?
> ② 생성 직후 `getPagedVaultAccounts`·주소 목록 조회에 바로 반영됩니까(read-after-write)?
> ③ 같은 `Idempotency-Key`에 다른 본문을 보내거나, 같은 키로 동시에 보내면 어떻게 됩니까?
> ④ `getPagedVaultAccounts`·주소 목록을 cursor로 순회하는 동안 계정·주소가 생기거나 바뀌면 빠지거나 겹칠 수 있습니까? 숨김(`hiddenOnUI`) 계정도 조회됩니까?
> ⑤ 자산 wallet 주소: Ethereum·Base에서 주소 목록이 여러 건일 수 있습니까(그렇다면 canonical 입금 주소 선택 규칙은)? 생성 응답(`CreateVaultAssetResponse`)의 `address`(nullable)가
> 200 응답에서 비는 경우가 있습니까? `status`·`activationTxId`의 값과 의미는 무엇이며, 대기 상태면 언제·어떻게 사용 가능해집니까?
> ⑦ 생성 요청이 5xx를 받은 경우(같은 `Idempotency-Key`로 다시 보내면 저장된 5xx가 그대로 돌아오는 것은 문서대로 전제합니다), 원래 요청으로 vault 계정·자산 wallet이 실제로 만들어졌는지 확인하는 권장 조회·복구 절차는 무엇입니까? (FQ-19에서 옮김, 2026-10-21)
> ⑥ 위 답변이 적용되는 범위를 함께 알려 주십시오 — API 환경(sandbox·US·EU·EU2)과 workspace 종류(테스트넷 workspace·운영 workspace)에 따라 다릅니까? Ethereum Sepolia와 Base Sepolia에서 같습니까(메인넷도 같습니까)?

- 출처: [API Idempotency](https://developers.fireblocks.com/reference/api-idempotency) · [Create vault account](https://developers.fireblocks.com/reference/create-vault-account) · [API error codes](https://developers.fireblocks.com/reference/api-error-codes) · [java-sdk VaultsApi v32.0.0](https://github.com/fireblocks/java-sdk/blob/v32.0.0/src/main/java/com/fireblocks/sdk/api/VaultsApi.java)
- 영향: 응답 유실 시 vault·wallet이 중복 생성되는지. vault 조회에서 찾지 못하면 키 창이 지난 뒤 다시 만들고(이름이 같은 vault가 여럿이면 정해진 규칙으로 하나를 고른다 — ADR-0027), 자산 wallet은 주소가 정확히 하나일 때만 채택한다(m1-wallet.md §6.5). (역사 메모) 처음 설계: "확답 전에는 vault 조회에서 찾지 못해도 보류".
- 직접 시험(2026-10-06 사용자 결정 — impl 계약 테스트, 실행은 사용자 지시): ① 같은 `name`·`customerRefId`로 다시 만들 때의 응답, ② 생성 직후 조회 반영, ③ 같은 `Idempotency-Key`에 다른 본문·동시 전송, ④ 숨김 계정 조회 여부, ⑤ Ethereum·Base Sepolia 주소 목록 건수와 생성 응답의 `address`·`status`·`activationTxId`. 벤더 답 필요: ① 24시간 뒤 권장 복구 방법, ② 반영이 늘 바로 되는지, ④ cursor 순회 중 변경 시 누락·중복, ⑤ 주소가 여러 건일 때 canonical 주소 선택 규칙과 `status`·`activationTxId`의 의미·사용 가능해지는 조건, ⑥ 적용 범위(환경·workspace·메인넷), ⑦ 5xx 뒤 원래 생성 결과를 확인하는 조회·복구 절차(2026-10-21 FQ-19에서 옮김).
- 직접 시험 결과(2026-10-06, US 테스트넷 workspace, 1회 관찰·보장 아님): ① 같은 name·customerRefId에 다른 멱등 키면 vault가 하나 더 생김(유일성 제약 없음, FB-VAULT-09) ② 생성 직후 목록에는 바로 안 보임(첫 보임 조회 구간 R5 +1384~+1968ms·R2 +2822~+3142ms; 실제 반영 시각은 미측정, FB-VAULT-10) ③ 같은 키에 다른 본문이면 오류 없이 첫 응답 재생, 같은 키 동시 2회는 같은 vault(FB-IDEMP-04) ④ 숨김 vault도 목록에 나옴(FB-VAULT-10) ⑤ 한 vault의 Ethereum·Base Sepolia 네이티브·USDC 자산 wallet 주소가 모두 같고 자산별 주소 1건, 생성 응답에 status·activationTxId 필드 없음(FB-VAULT-11). 기록: [fb-direct-test-2026-10-06-fq14.md](fb-direct-test-2026-10-06-fq14.md). 남은 벤더 답 필요 항목은 위 줄 그대로.

### FQ-19 (P0) vault 계정·자산 wallet 생성 오류와 실제 생성 여부 · 상태: 미문의

> vault 계정·자산 wallet 생성 요청에 오류가 돌아왔을 때 리소스가 실제로 만들어졌는지 판단하려 합니다. API error codes 문서에는 코드별 설명만 있습니다.
> ① vault 계정 생성(`POST /vault/accounts`)에서 1002("Create Vault Account failed", 400)나 5xx를 받은 뒤에도 vault 계정이 만들어져 있을 수 있습니까?
> ② 자산 wallet 생성(`POST /vault/accounts/{vaultAccountId}/{assetId}`)에서 1004(vault 계정 없음)·1025·1503(지원하지 않는 자산)·1502(폐기된 자산)는 "만들어지지 않았음"을 보장합니까? 그 밖에 이를 보장하는 HTTP 상태·오류 코드는 무엇입니까?

- 2026-10-21 정리(리뷰 806 Minor): 처음 ③(5xx가 저장되면 같은 키 재전송이 24시간 저장된 5xx만 돌려주는가)은 뺐다 — 오류 응답도 24시간 저장해 같은 키에 그대로 돌려준다는 것은 문서가 말한 사실(API Idempotency, FB-IDEMP-03)이라 전제로 두고, 남는 질문(원래 생성이 됐는지 확인하는 조회·복구 절차)은 FQ-14 ⑦로 옮겼다.
- 출처: [API error codes](https://developers.fireblocks.com/reference/api-error-codes) · [API Idempotency](https://developers.fireblocks.com/reference/api-idempotency) · [java-sdk VaultsApi v32.0.0](https://github.com/fireblocks/java-sdk/blob/v32.0.0/src/main/java/com/fireblocks/sdk/api/VaultsApi.java)
- 영향: 회신 전에는 확정 거절이 없다 — 1026(이미 있는 자산 wallet → 주소 목록 조회로 채택) 외의 모든 생성 오류는 판단 불가(Unknown)로 두고 복구 조회로 넘긴다. 오류 코드 문서(FB-VAULT-03의 1004·1025·1502·1503 포함)는 생성 API의 원자성을 보장하지 않기 때문이다(m1-wallet.md v1.5 §6.5, 코드 리뷰 5차). 그래서 지원하지 않는 자산 같은 영구 오류는 조회 NotFound로 새 생성 attempt가 늘다가 attempt 한도를 다 쓰면 단계 실패(`FAILED`)로 자동 진행을 멈춘다. 판단 불가 조회가 계속되면 attempt가 늘지 않아 기한 없이 이어질 수 있다(최대 age는 경보만 — ADR-0028·ADR-0031). 회신으로 "생성 안 됨"이 보장된 코드만, 적용 범위와 evidence ID를 붙여 확정 거절 허용 목록에 넣는다. 응답 유실과 목록 일관성은 FQ-14.

### FQ-16 (P2) UTXO·Tag/Memo 자산의 입금 주소 · 상태: 미문의

> 입금 주소 생성(`POST /vault/accounts/{id}/{assetId}/addresses`)은 UTXO·Tag/Memo 자산 전용으로 확인했습니다. 이런 자산을 추가할 때
> 주소 생성은 `Idempotency-Key`(24시간)를 받는 것으로 확인했습니다. 그 외의 장기 멱등·24시간 이후 복구 수단, 주소 재사용 정책,
> Tag/Memo 값의 유일성 보장은 어떻게 됩니까?

- 출처: [java-sdk VaultsApi v32.0.0](https://github.com/fireblocks/java-sdk/blob/v32.0.0/src/main/java/com/fireblocks/sdk/api/VaultsApi.java)
- 영향: MVP 밖(Ethereum·Base는 계정형). 해당 자산을 추가할 때의 주소 모델.

### FQ-17 (P0) 토큰(USDC) 자산 wallet · 상태: 일부 확인(사용자 API 시험 2026-10-06·직접 시험 2026-10-07), 나머지 미문의

> Ethereum Sepolia·Base Sepolia vault 계정에서 USDC를 받으려면 USDC 자산 wallet을 따로 추가해야 합니까? 추가하지 않으면 입금이 감지·집계되지 않습니까?
> 추가한 USDC 자산 wallet의 주소는 같은 vault의 네이티브 ETH 주소와 항상 같습니까?
> 네이티브(ETH) 자산 wallet이 없는 vault 계정에 USDC 자산 wallet만 만들 수 있습니까? 네이티브 자산 wallet이 먼저 있어야 합니까?
> USDC 자산 wallet을 만들면 네이티브 자산 wallet도 자동으로 함께 생깁니까?

- 출처: [java-sdk VaultsApi v32.0.0](https://github.com/fireblocks/java-sdk/blob/v32.0.0/src/main/java/com/fireblocks/sdk/api/VaultsApi.java) · [CreateVaultAssetResponse v32.0.0](https://github.com/fireblocks/java-sdk/blob/v32.0.0/src/main/java/com/fireblocks/sdk/model/CreateVaultAssetResponse.java)
- 영향: 네트워크마다 몇 개의 자산 wallet을 만들지. 주소는 자산 단위로 저장하므로(m1-wallet.md §3) 같은 네트워크 자산 주소가 달라도 저장은 되지만, 입금 감지·대사가 주소를 자산별로 구분해야 하는지가 이 답에 달려 있다.
- 영향: m1-wallet.md §6.7 — 네이티브 자산 wallet을 만들지 않는다는 결정(2026-10-06 사용자)의 전제(문서 리뷰 119차).
- 사용자 API 시험(2026-10-06, 사용자 전달): 네이티브 자산 wallet이 없는 vault 계정에 USDC 자산 wallet을 바로 만들 수 있었다(네이티브 wallet이 먼저 있을 필요 없음). USDC 자산 wallet을 만들면 네이티브 자산 wallet도 자동으로 함께 생긴다. 이때 USDC 자산 wallet 주소와 자동으로 생긴 네이티브 자산 wallet 주소가 같았다. 시험한 네트워크·워크스페이스와 호출 기록은 전달받지 않았다. 입금 감지 질문(USDC 자산 wallet을 추가하지 않으면 입금이 감지·집계되지 않는지)은 이 시험으로 답하지 않았다.
- 직접 시험(2026-10-06 사용자 결정 — impl 계약 테스트, 실행은 사용자 지시): 남은 입금 감지 질문 — USDC 자산 wallet 없이 네이티브 자산 wallet만 있는 vault로 USDC를 보냈을 때 입금이 감지·집계되는지.
- 직접 시험 결과(2026-10-07, US 테스트넷 workspace, 1회 관찰·보장 아님): 네이티브 자산 wallet만 있는 vault로 같은 workspace의 다른 vault에서 USDC 0.01을 보냈을 때, 목적지 vault로 거른 거래 목록에 출발 거래와 id가 다른 USDC 입금 거래 1건(source.type UNKNOWN, COMPLETED)이 나왔고(FB-TX-08) USDC 자산 조회도 200·잔액 0.01이었다(FB-VAULT-12). 감지 시각 상한·id 분리가 늘 그런지·외부 입금과 같은지는 미확인. 기록: [fb-direct-test-2026-10-07-fq17.md](fb-direct-test-2026-10-07-fq17.md).

### FQ-18 (P0) 테스트넷 USDC asset id · 상태: 일부 확인(직접 시험 2026-10-06), 나머지 미문의

> Ethereum Sepolia와 Base Sepolia의 USDC asset id는 무엇입니까(Circle 컨트랙트 0x1c7D…7238, 0x036C…CF7e)? 워크스페이스마다 다를 수 있습니까?
> 두 네트워크의 `blockchainId`는 무엇입니까? `listAssets`에서 같은 contract로 여러 자산이 나오면 어느 것을 써야 합니까(공식 선택 규칙)?
> `listAssets`의 `onchain.address`·`blockchainId`로 찾는 방식이 권장됩니까?

- 출처: [java-sdk openapi.yaml v32.0.0](https://raw.githubusercontent.com/fireblocks/java-sdk/v32.0.0/api/openapi.yaml) · [Circle USDC contract addresses](https://developers.circle.com/stablecoins/usdc-contract-addresses)
- 영향: 자산 매핑 설정. 확답 전에는 기동 시 `listAssets`에서 예상 `blockchainId`·ERC20·contract·decimals로 **정확히 한 건**을 찾아 확정하고, 없거나 둘 이상이면 기동을 거절한다(m1-wallet.md 6.7).
- 직접 시험(2026-10-06 사용자 결정 — impl 계약 테스트, 실행은 사용자 지시): 우리 workspace의 `listAssets`에서 두 Circle contract에 해당하는 asset id·`blockchainId`와 같은 contract의 자산 건수. 벤더 답 필요: workspace마다 다를 수 있는지, 여러 건일 때의 공식 선택 규칙, `onchain.address`·`blockchainId`로 찾는 방식이 권장되는지.
- 직접 시험 결과(2026-10-06, US 테스트넷 workspace, 1회 관찰·보장 아님): Ethereum Sepolia는 USDC_ETH_TEST5_0GER, Base Sepolia는 USDC_BASECHAIN_ETH_TEST5_8SH8 — 각 네트워크에서 Circle contract와 같은 자산이 정확히 1건(FB-ASSET-05). 기록: [fb-direct-test-2026-10-06-fq18.md](fb-direct-test-2026-10-06-fq18.md). 남은 벤더 답 필요 항목은 위 줄 그대로.
