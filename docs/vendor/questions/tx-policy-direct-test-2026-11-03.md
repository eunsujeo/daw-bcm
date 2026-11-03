# 기록 — 직접 시험: Dfns 정책과 거래 서명·컨트랙트 호출 (Dfns SaaS, 2026-11-03)

> Dfns `Wallets:Sign` 정책의 금액 한도·받는 주소 허용 목록 규칙이 거래 서명(Generate Signature `kind` `Transaction`)과 컨트랙트 호출 거래(Broadcast `kind` `Transaction`)에서 금액·받는 주소를 읽는지 보려고 사용자 지시(2026-11-03, Dfns SaaS sandbox 실호출 허가, 테스트넷만)로 impl 세션이 실행했다. 앞선 정책 시험(`Eip712` 서명)은 [aa-policy-direct-test-2026-11-03.md](aa-policy-direct-test-2026-11-03.md).
> 실행: 2026-11-03 07:03Z~07:08Z.
> 환경: Dfns SaaS sandbox. Base Sepolia(거래 서명·Broadcast), Ethereum Sepolia(Transfer API). 온프렘·메인넷은 보지 않았다.
> 지갑:
> - 주인 키(앞 시험의 Dfns 시험 키)의 Ethereum Sepolia 지갑 `0x0d5b…e4e8`.
> - 같은 키로 이번에 만든 Base Sepolia 지갑. `signingKey.id`로 기존 키를 다시 썼고 주소가 같다.
> - Base Sepolia 지갑에는 시험 2 Safe에서 ETH 0.0003·USDC 0.0045를 보냈다.
> 컨트랙트 호출: 주인이 Safe v1.4.1 시험 2 Safe `0x4e4a…b708`의 `execTransaction`을 직접 부르는 거래(Safe 서명 v=1, r = 주인 주소 — Safe v1.4.1 `checkNSignatures`는 `msg.sender`가 주인이면 받음). 안쪽 호출은 USDC `transfer`.
> 정책: 단계마다 하나만 만들어 두 시험 지갑(`walletId`)에만 걸고(`Wallets:Sign`, action `Block`), 끝나면 지웠다(상태 `Archived`).
> 받는 주소: 허용 = Dfns 받는 지갑 주소 `0x3156…0bc7`, 허용 밖 = Fireblocks vault 106 주소. 토큰은 USDC(Circle 테스트넷).
> 관찰은 이 sandbox·이 시점의 1회 실행이며 벤더 보장이 아니다. 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T070*`·`state.json`(`POLTX`·`D_O_BASE`), 시험 코드 `poltx.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 같은 키로 Base Sepolia 지갑 만들기(`POST /wallets`, `signingKey.id`) | 200, 주소가 Ethereum Sepolia 지갑과 같음 |
| T2 | (정책 없음) 거래 서명 `kind` `Transaction`(JSON): ETH 송금, USDC `transfer` 호출 | R1 |
| T3 | (정책 없음) Broadcast `kind` `Transaction`: 주인 → Safe `execTransaction`(USDC 0.001 → 허용 주소) | R1 |
| T4 | 정책 P5 — 받는 주소 허용 목록(`TransactionRecipientWhitelist`, 허용 주소 하나): 거래 서명(ETH·USDC `transfer`, 허용·허용 밖), Broadcast `execTransaction`(허용·허용 밖), Transfer API(Ethereum Sepolia USDC 0.0005, 허용·허용 밖) | R2 |
| T5 | 정책 P5와 같은 규칙: Broadcast 단순 ETH 송금(1000 wei, 허용·허용 밖), Broadcast USDC `transfer` 직접 호출(0.0005, 허용·허용 밖) | R3 |
| T6 | 정책 P6 — 자산 단위 금액 한도(`TransactionAmountLimitNominal`, USDC 0.002, 두 네트워크): 거래 서명(ETH·USDC `transfer`, 한도 아래·위), Broadcast USDC `transfer` 직접·`execTransaction`(0.001·0.0025), Transfer API(0.001·0.0025) | R4 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (정책 없음) 거래 서명은 `nonce`·가스 칸까지 다 채워야 받았다(빠지면 400 "invalid evm transaction json"). 다 채우자 ETH·USDC `transfer` 모두 `Signed`. Broadcast `execTransaction`은 `Confirmed`, Safe USDC가 0.001 줄었다. |
| R2 | (받는 주소 허용 목록) 거래 서명 넷(ETH·USDC `transfer`, 허용·허용 밖)은 모두 412 "Recipient address cannot be inferred from a signature request."였다. Broadcast `execTransaction` 둘(허용·허용 밖)은 모두 412 "Transaction request does not appear to be a simple value transfer, empty \"value\" found."였다. Transfer API는 허용 주소 `Confirmed`, 허용 밖 412 "Recipient address 0x66Bf…d0e6 is not whitelisted." |
| R3 | (같은 규칙, Broadcast 단순 송금·직접 `transfer`) 단순 ETH 송금은 허용 주소 `Confirmed`, 허용 밖 412 "… is not whitelisted." USDC `transfer` 직접 호출은 허용·허용 밖 모두 412 "Transaction request does not appear to be a simple value transfer, empty \"value\" found." |
| R4 | (금액 한도) 거래 서명 넷은 모두 412 "Unable to evaluate the nominal transfer amount. Cannot evaluate the amount on a signature request." Broadcast USDC `transfer` 직접·`execTransaction` 넷은 모두 412 "Unable to evaluate the nominal transfer amount. Evaluating the amount on a transaction request is not supported yet, only supported on a transfer request." Transfer API는 한도 아래 `Confirmed`, 한도 위 412 "Transfer amount (0.0025 USDC) is at or above the nominal limit (0.002 USDC)." |

## 정리하지 않은 것
- 승인 대기(`RequestApproval`)는 보지 않았다(서비스 계정 승인자를 둘 수 없음 — DQ-45).
- `kind` `FunctionCall`·`UserOperations` 경로는 보지 않았다.
- Broadcast 단순 ETH 송금의 금액 한도는 보지 않았다(P6에 `native:eth` 한도를 넣었지만 ETH 송금 Broadcast는 하지 않음).
- 시험 뒤 남은 것: 같은 키의 Base Sepolia 지갑(ETH 약 0.0003, USDC 0.0045), 시험 2 Safe(USDC 0.006235).
