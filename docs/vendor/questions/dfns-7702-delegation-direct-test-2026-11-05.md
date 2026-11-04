# 기록 — 직접 시험: Dfns Fee Sponsor 끄기·지우기, EIP-7702 위임 풀기·다른 계약 위임 (2026-11-05)

> 대납자를 끄거나 지우면 이미 위임된 지갑에 무엇이 남는지, 위임을 풀 수 있는지, 다른 계약에 위임된 지갑에 대납 송금을 내면 Dfns가 어떻게 거절하는지 보려고 사용자 지시(2026-11-05, sandbox 쓰기 허가)로 impl 세션이 실행했다. 앞선 시험 [dfns-fee-sponsor-7702-direct-test-2026-11-04.md](dfns-fee-sponsor-7702-direct-test-2026-11-04.md)에 이어진다.
> 실행: 2026-11-04 23:34:12Z~23:46:39Z(한국 시각 11-05 08:34~08:46).
> 환경: Ethereum Sepolia(chainId 11155111), Dfns SaaS sandbox. 받는 쪽은 Fireblocks 시험 vault 106 `0x66Bf…d0e6`(USDC). 온프렘·메인넷은 보지 않았다.
> 이 시험에서 만든 것: 대납 지갑 `0x6349…90ef`(ETH 0.003을 Dfns 시험 지갑 `0x0d5b…e4e8`에서 받음)과 그 지갑의 대납자 `fs-01k6k-…`(이름 `fsdel-…`), 대납받을 지갑 `0xd61a…087f`(ETH 0, USDC 0.05를 같은 시험 지갑에서 받음).
> 기존 대납자 'Fee' `fs-01k27-…`(대납 지갑 `0x7995…be88`)는 송금에 `feeSponsorId`로만 썼다. 끄거나 지우거나 설정을 바꾸지 않았다.
> 앞선 시험 지갑 `0x46e1…9c11`(Dfns Smart Account `0xa34e…f5c3`에 위임됨, USDC 0.01)은 T12·T13에 썼다.
> 다른 지갑이 내는 위임 거래(T10·T12)는 Dfns 시험 지갑 `0x0d5b…e4e8`이 Sign and Broadcast로 냈다(가스는 그 지갑의 ETH).
> 관찰은 이 sandbox·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저"). 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261104T2334*-fsdel-*`~`20261104T234626Z-fsdel-send-s7-fs`(실행마다 폴더)·`state.json`의 `FSDEL`, 시험 코드 `fsdel.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 문서에서 찾은 것(2026-11-05)

| 항목 | 문서 내용 |
|---|---|
| 대납자 끄기 | `PUT /fee-sponsors/{feeSponsorId}/deactivate` — "The fee sponsor won't be able to be used anymore when making a transfer." 상태는 `Active`·`Deactivated`·`Archived` — [Deactivate Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/deactivate-fee-sponsor). |
| 대납자 지우기 | `DELETE /fee-sponsors/{feeSponsorId}` — "This action is irreversible. The fee sponsor won't be able to be used anymore when making a transfer." — [Delete Fee Sponsor](https://docs.dfns.co/api-reference/fee-sponsors/delete-fee-sponsor). |
| 위임된 지갑 | 끄기·지우기 문서에 이미 위임된 지갑에 대한 말은 없다. |
| `feeSponsorId`를 받는 요청 | Sign and Broadcast에서는 `UserOperations`(필수)·`SolanaCctpBurn`만 칸이 있고, `Transaction`(type 4 포함)에는 없다 — [Sign and Broadcast Transaction](https://docs.dfns.co/api-reference/wallets/sign-and-broadcast-transaction). `UserOperations`에는 `authorizationList` 칸이 없다. |
| 위임 서명 | Generate Signature `kind: Eip7702`의 `address`·`nonce`·`chainId` — [Generate Signature](https://docs.dfns.co/api-reference/keys/generate-signature). 0 주소에 대한 말은 없다. |

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 대납 지갑·대납받을 지갑 만들기, ETH 0.003·USDC 0.05 넣기 | 대납받을 지갑 code 없음·nonce 0·ETH 0 |
| T2 | 새 대납자 만들기(`POST /fee-sponsors`, `walletId` = 새 대납 지갑) | 200, `Active` |
| T3 | 대납받을 지갑 → vault 106 USDC 0.01, 새 대납자로 | `Confirmed`(R1) |
| T4 | 새 대납자 끄기(`PUT …/deactivate`) → 같은 송금 | R2 |
| T5 | 새 대납자 켜기(`PUT …/activate`) → 같은 송금 | R3 |
| T6 | 새 대납자 지우기(`DELETE`) → 같은 송금(새 대납자) → 같은 송금('Fee') | R4·R5 |
| T7 | 지운 대납자 켜기(`PUT …/activate`) | R6 |
| T8 | 위임 풀기 서명(Generate Signature `Eip7702`, `address` 0 주소, `nonce` = 지갑 nonce + 1) → 그 지갑이 Sign and Broadcast `Transaction` type 4로 냄 | R7 |
| T9 | 0 주소 위임 서명을 새로 만들어(`nonce` = 지갑 nonce) `Transaction` type 4 + `feeSponsorId`('Fee')로 냄 | R8 |
| T10 | 0 주소 위임 서명을 새로 만들어(`nonce` = 지갑 nonce) Dfns 시험 지갑이 `Transaction` type 4로 냄(`to` = 대납받을 지갑, `data` 비움) | R9 |
| T11 | 위임 풀린 지갑 → vault 106 USDC 0.01, 'Fee'로 | R10 |
| T12 | 앞선 시험 지갑 `0x46e1…9c11`을 Simple7702Account `0x4Cd2…66c9`에 위임(서명은 그 지갑 키, 거래는 T10처럼 Dfns 시험 지갑이 냄) | R11 |
| T13 | 그 지갑 → vault 106 USDC 0.01, 'Fee'로 | R12 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (T3) 거래 `0xc2a0…32f9`: type 4, `from` = 새 대납 지갑, `authorizationList` 하나(`address` `0xa34e…f5c3`, `nonce` 0), status 1, gasUsed 415,292. 지갑 code `0xef0100a34e…f5c3`, nonce 0 → 1, ETH 0 그대로. 11-04 시험 R1과 같은 모양이다. |
| R2 | (끄기) 응답 200, `status` `Deactivated`. 지갑 code는 그대로 `0xef0100a34e…f5c3`. 그 대납자로 낸 송금은 400 `{"message": "Fee sponsor must be active", "details": {"status": "Deactivated"}}` — 응답에 송금 ID가 없었다(생성 여부는 따로 조회하지 않았다). |
| R3 | (켜기) 응답 200, `status` `Active`. 그 대납자로 낸 송금은 `Confirmed` — 거래 `0x9231…31ea`: type 2, `authorizationList` 없음, `from` = 새 대납 지갑, gasUsed 81,766. |
| R4 | (지우기) 응답 200, `status` `Archived`. 지운 뒤에도 단건·목록 조회에 `Archived`로 나왔다. 지갑 code는 그대로. 그 대납자로 낸 송금은 400 `{"message": "Fee sponsor must be active", "details": {"status": "Archived"}}`. |
| R5 | (지운 뒤 'Fee') 'Fee'로 낸 같은 송금은 `Confirmed` — 거래 `0xc449…a39c`: type 2, `authorizationList` 없음, `from` = 'Fee' 대납 지갑 `0x7995…be88`, gasUsed 81,766. 다른 대납자가 위임한 지갑이어도 같은 계약(`0xa34e…f5c3`)이면 다른 대납자로 바로 보낼 수 있었다. |
| R6 | (지운 뒤 켜기) 422 `{"message": "fee sponsor was archived"}`. |
| R7 | (스스로 위임 풀기) 0 주소 위임 서명은 `Signed`(서명 복원 주소 = 지갑). 거래 요청은 생성 응답부터 `Failed`, `reason` "insufficient funds for gas * price + value: have 0 want 29970000479520", txHash 없음. 지갑 code·nonce 그대로. |
| R8 | (`Transaction` + `feeSponsorId`) 400 "Request body failed validation" — `unrecognized_keys` `feeSponsorId`, "Unrecognized key(s) in object: 'feeSponsorId'". |
| R9 | (다른 지갑이 위임 풀기 거래를 냄) `Confirmed` — 거래 `0x2bd4…da64`: type 4, `from` = Dfns 시험 지갑(가스도 그 지갑), `to` = 대납받을 지갑, `authorizationList` 하나(`address` 0 주소, `nonce` 1), status 1, gasUsed 31,816. 지갑 code `0x`(비었음), nonce 1 → 2, ETH 0·USDC 그대로. |
| R10 | (풀린 뒤 'Fee') `Confirmed` — 거래 `0x2832…a641`: type 4, `from` = 'Fee' 대납 지갑, `authorizationList` 하나(`address` `0xa34e…f5c3`, `nonce` 2), gasUsed 133,772. 지갑 code는 다시 `0xef0100a34e…f5c3`, nonce 2 → 3. 다시 위임하고 보냈다. |
| R11 | (다른 계약에 위임) `Confirmed` — 거래 `0x4388…6230`: type 4, `from` = Dfns 시험 지갑, `authorizationList` 하나(`address` `0x4cd2…66c9`, `nonce` 1), gasUsed 34,862. 지갑 code `0xef01004cd2…66c9`, nonce 1 → 2. |
| R12 | (다른 계약에 위임된 지갑에서 'Fee') 생성 응답(HTTP 200)부터 `Failed`, txHash 없음, 아무것도 움직이지 않았다. 원문: `"reason": "EOA is already delegated to a different smart contract"`, `"debugTrace": {"eoa": "0x46e13808ccbb006bfc3024589a2d93f8083a9c11", "dfnsSmartAccount": "0xa34E1E389097409aA65Ff374Af50B402E4A8F5C3", "delegatedContract": "0xef01004cd241e8d1510e30b2076397afc7508ae59c66c9"}`. |

## 정리
- 대납자 끄기·지우기는 Dfns 안의 대납자 상태만 바꾸고 체인의 위임은 그대로 둔다(R2·R4). 끈 대납자는 다시 켤 수 있고, 지운 대납자는 `Archived`로 남아 켤 수 없다(R3·R6).
- 위임은 그 지갑 키의 0 주소 위임 서명으로 풀린다. ETH 0 지갑은 스스로 내지 못했고(R7), 대납자로도 낼 수 없었다(R8 — `Transaction`에 `feeSponsorId` 칸 없음). 가스 있는 다른 지갑이 그 서명을 실어 내면 풀렸다(R9).
- 위임이 풀린 지갑은 다음 대납 송금에서 Dfns가 다시 위임했다(R10).
- 다른 계약에 위임된 지갑은 대납 송금이 거래 전에 `Failed`로 끝났다(R12).

## 정리하지 않은 것
- Base Sepolia에선 하지 않았다.
- 'Fee' 대납자는 끄거나 지우지 않았다(사용자 지시).
- 다른 계약에 위임된 지갑을 Dfns Smart Account로 되돌리는 것(풀기 뒤 대납 송금, 또는 `0xa34e…f5c3`로 직접 위임)은 보지 않았다.
- 쓰지 않은 위임 서명 둘(T8 `nonce` 2·T9 `nonce` 1, 모두 0 주소)은 지갑 nonce가 3이 되어 더는 쓸 수 없다.
- 시험 뒤 남은 것: 대납받을 지갑 `0xd61a…087f`(`0xa34e…f5c3`에 위임, USDC 0.01), 지운 대납자의 대납 지갑 `0x6349…90ef`(ETH 약 0.0025), 앞선 시험 지갑 `0x46e1…9c11`(Simple7702Account `0x4Cd2…66c9`에 위임, USDC 0.01).
