# 기록 — 직접 시험: KRWK·USDC의 서명 위임 송금 함수(ERC-3009·ERC-2612)와 EIP-712 도메인 (2026-11-06)

> 집금에 ERC-3009(`transferWithAuthorization`)나 ERC-2612(`permit`)를 쓸 수 있는지 토큰 쪽부터 보려고 사용자 지시(2026-11-06, 집금·대납 방법 직접 시험 S10)로 impl 세션이 실행했다. 읽기만 — 벤더 호출·서명·자금 이동 없음.
> 실행: 2026-11-06 00:03:20Z~00:03:41Z. 블록 고정 읽기(Ethereum Sepolia 12072898~12072899, Base Sepolia 55007687~55007737).
> 대상: KRWK(KRWK-TOKEN-01의 두 주소), USDC(CIRCLE-USDC-01의 두 주소). RPC는 Ethereum Sepolia 시험 RPC, Base Sepolia 공개 RPC `https://sepolia.base.org`.
> 방법: 프록시 구현 주소의 코드에서 함수 선택자(`PUSH4` + 4바이트)를 찾고, 읽기 함수는 `eth_call`로 불렀다. 선택자 찾기는 코드 안 바이트 일치라 보조 관찰이다 — 판단은 `eth_call` 결과(R2·R3)를 함께 본다.
> 원 기록: `~/Workspace/aa-test/runs/20261106T000320Z-sweep-s10/`(호출마다 요청·원응답), 시험 코드 `sweep/s10.py`. 저장소 밖이라 커밋하지 않는다.
> 관찰은 이 블록 시점의 테스트넷 컨트랙트이며 운영 배포본은 보지 않았다. 근거: KRWK-TOKEN-02(R1, 보조 R3)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님). R2·R4는 등록 전이다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 네 토큰의 구현 주소 읽기(`eth_getStorageAt`) — EIP-1967 슬롯을 먼저 읽고, 0이면 FiatToken 프록시 슬롯 `0x7050…f8c3`을 읽음 | KRWK 두 곳은 EIP-1967 슬롯에서 `0x0f25…4f62`(같은 구현). USDC 두 곳은 EIP-1967 슬롯이 0이었고 FiatToken 슬롯에서 Ethereum Sepolia `0xda31…9068`, Base Sepolia `0xd74c…c5b5` |
| T2 | 구현 코드에서 선택자 13개 찾기 | R1 |
| T3 | `eth_call` — `name()`·`version()`·`DOMAIN_SEPARATOR()`·`eip712Domain()`·`nonces(0x0)`·`authorizationState(0x0,0x0)`·`TRANSFER_WITH_AUTHORIZATION_TYPEHASH()`·`PERMIT_TYPEHASH()` | R2·R3 |
| T4 | 도메인 구분값 다시 계산(`EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)`). USDC는 시험 코드 실행 안에서 `name()`·`version()`으로, KRWK는 실행 뒤 원응답의 `eip712Domain()` 값으로 따로 계산 | R4 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (선택자) USDC 두 곳: `transferWithAuthorization`(v·r·s 형과 `bytes signature` 형 둘), `receiveWithAuthorization`, `cancelAuthorization`, `authorizationState`, `permit`, `nonces`, `DOMAIN_SEPARATOR`, `version`, `TRANSFER_WITH_AUTHORIZATION_TYPEHASH`, `PERMIT_TYPEHASH`가 있었고 `eip712Domain`은 없었다.<br>KRWK 두 곳: `permit`·`nonces`·`DOMAIN_SEPARATOR`·`eip712Domain`·`version`이 있었고, 3009 함수(`transferWithAuthorization` 두 형·`receiveWithAuthorization`·`cancelAuthorization`·`authorizationState`)와 두 TYPEHASH 함수는 없었다. |
| R2 | (USDC `eth_call`) 두 곳 모두 `name()` "USDC", `version()` "2", `nonces(0x0)` 0, `authorizationState(0x0,0x0)` false(0), `TRANSFER_WITH_AUTHORIZATION_TYPEHASH()` = `0x7c7c…2267`, `PERMIT_TYPEHASH()` = `0x6e71…26c9` — 둘 다 표준 타입 문자열(`TransferWithAuthorization(address from,address to,uint256 value,uint256 validAfter,uint256 validBefore,bytes32 nonce)`, `Permit(address owner,address spender,uint256 value,uint256 nonce,uint256 deadline)`)의 keccak과 같았다. `eip712Domain()`은 되돌려졌다(revert). |
| R3 | (KRWK `eth_call`) `authorizationState`·두 TYPEHASH 함수는 되돌려졌다(revert). 되돌림 오류의 data 칸은 Ethereum Sepolia가 `"0x"`, Base Sepolia는 data 칸이 없었다. `nonces(0x0)` 0. `eip712Domain()`은 fields `0x0f`(name·version·chainId·verifyingContract), name·version·chainId·verifyingContract가 Ethereum Sepolia "StableCoin"·"1"·11155111·`0xc71f…03Ec`, Base Sepolia "MobBaseCoin"·"1"·84532·`0x9410…7869`, salt 0, extensions 없음. `version()`은 문자열이 아니라 32바이트 정수 1을 돌려줬다 — EIP-712 도메인의 version 문자열("1")과 다른 함수다. |
| R4 | (도메인 구분값) USDC 두 곳은 실행 안 계산값이 `DOMAIN_SEPARATOR()`와 같았다 — Ethereum Sepolia `0xb90e…20a6`, Base Sepolia `0x71f1…9818`. KRWK는 시험 코드가 `version()`의 정수 응답(R3)을 문자열로 못 읽은 채 계산해 실행 요약의 계산값(`0xea95…79b5`·`0x781d…e93b`)이 틀렸다. 실행 뒤 `eip712Domain()`의 name·version "1"·chainId·주소로 다시 계산한 값은 `DOMAIN_SEPARATOR()`와 같았다 — Ethereum Sepolia `0x4507…25c5`, Base Sepolia `0xd1ae…ec06`. |

## 정리

| 토큰 | ERC-3009 함수 | ERC-2612 `permit` 함수 | EIP-712 도메인(name·version) |
|---|---|---|---|
| USDC(두 테스트넷) | 선택자 있음, `authorizationState`·TYPEHASH 읽기 응답(R1·R2) | 선택자 있음, `nonces`·`PERMIT_TYPEHASH` 읽기 응답(R1·R2) | "USDC"·"2" |
| KRWK(두 테스트넷) | 선택자 없음, `authorizationState` 되돌림(R1·R3) | 선택자 있음, `nonces`·`eip712Domain` 읽기 응답(R1·R3) | Ethereum Sepolia "StableCoin"·"1", Base Sepolia "MobBaseCoin"·"1" |

- 송금 함수(`transferWithAuthorization`·`permit`)는 부르지 않았다. 표의 "있음"은 선택자와 읽기 함수 응답이고, 실제로 실행되는지는 확인 전이다.

## 정리하지 않은 것
- `permit`을 실제로 불러 보지는 않았다(서명·자금 없음). 두 토큰의 `permit` 실호출은 집금 시험 S5에서 본다.
- KRWK 운영 배포본(메인넷)·KRWK 구현이 바뀔 때의 함수 구성은 보지 않았다. 테스트넷 구현은 두 곳이 같은 주소였다(T1).
- KRWK `version()`(정수)의 뜻은 소스를 보지 않아 모른다.
