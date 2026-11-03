# 기록 — 직접 시험: Safe 가드·모듈 가드와 4337 경로, Fireblocks Co-Signer 콜백 시험 막힘 (2026-11-03)

> Safe 계정 규칙(거래 가드·모듈 가드)이 Safe4337Module로 실행되는 userOp에 걸리는지, 모듈 가드로 받는 주소·한도를 거르고 규칙 떼기를 막을 수 있는지 보려고 사용자 지시(2026-11-03, 벤더 sandbox·테스트넷 실호출 허가)로 impl 세션이 실행했다. 같은 지시의 Fireblocks Co-Signer 콜백 시험은 시작 전에 막혀 설정을 바꾸지 않았다(아래 "Co-Signer 콜백 시험").
> 실행: 2026-11-03 06:53Z~06:57Z.
> 환경: Base Sepolia(chainId 84532). Dfns SaaS sandbox(서명만). EntryPoint v0.7, Safe4337Module v0.3.0. 공개 번들러 `https://public.pimlico.io/v2/84532/rpc`, paymaster 없음. 온프렘·메인넷은 보지 않았다.
> Safe 둘(주인 1명·문턱 1, 주인 = Dfns 시험 지갑 `0x0d5b…e4e8`의 키, 서명은 Dfns `Eip712`):
> - v1.4.1: 시험 2 Safe `0x4e4a…b708`(앞 시험의 것).
> - v1.5.0: 새 Safe `0x59ad…0a3F` — 공식 배포 SafeL2 v1.5.0 `0xEdd160fEBBD92E350D4D398fb636302fccd67C7e`·SafeProxyFactory v1.5.0 `0x14F2982D601c9458F93bd70B218933A6f8165e7b`(safe-deployments v1.5.0 목록, 체인 코드 해시가 목록과 같음), 모듈 설정은 앞 시험과 같은 SafeModuleSetup.
> 가드 컨트랙트(시험 전용·감사 없음, CREATE2 배포자로 시험 2 Safe가 배포, 소스는 저장소 밖):
> - DenyAllGuard `0xC772…ca78` — v1.4.1 거래 가드, `checkTransaction`에서 늘 revert.
> - TestModuleGuard `0xa603…0F56` — v1.5.0 모듈 가드. `operation` 0만, `to` = Safe 자신 거부, EntryPoint로 빈 data 송금(선납금) 허용, 그 밖은 USDC `transfer`만·받는 주소 허용 목록(vault 106 주소 하나)·1회 한도 0.005 USDC. 모든 검사에서 전역 저장소 칸(`paused`)을 읽는다.
> 토큰은 USDC(Circle 테스트넷). 자금은 시험 2 Safe에 남은 시험 자금(새 Safe에 ETH 0.0008·USDC 0.008, EntryPoint 예치금 0.0003 ETH).
> 관찰은 이 시점의 1회 실행이며 Safe·벤더 보장이 아니다. 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T065*`·`state.json`, 시험 코드 `safe5.py`·`safe5b.py`, 가드 소스 `guard/src`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | 시험 2 Safe가 userOp 둘로 CREATE2 배포자를 불러 DenyAllGuard·TestModuleGuard 배포 | 둘 다 success true, 코드 있음 |
| T2 | (v1.4.1) userOp로 Safe 자신의 `setGuard(DenyAllGuard)` | R1 |
| T3 | (v1.4.1) 주인 서명 SafeTx(USDC 0.001 → vault 106)로 `execTransaction`을 `eth_call`로 시뮬레이션(체인에 보내지 않음) | R1 |
| T4 | (v1.4.1) userOp로 USDC 0.001 → vault 106 | R1 |
| T5 | (v1.4.1) userOp로 `setGuard(0)` | R1 |
| T6 | (v1.5.0) 새 Safe 주소에 ETH·USDC를 보내고, 첫 userOp로 계정 생성 + USDC 0.001 → vault 106 | R2 |
| T7 | (v1.5.0) userOp로 `setModuleGuard(TestModuleGuard)` | R3 |
| T8 | (v1.5.0, 예치금이 모자라 선납금 송금이 나는 때) 허용 주소 USDC 0.001, 허용 밖 주소(Dfns 시험 지갑) USDC 0.001 | R4 |
| T9 | 시험 2 Safe가 userOp로 EntryPoint `depositTo(새 Safe)` 0.0003 ETH | 예치금 약 0.0003 ETH |
| T10 | (v1.5.0, 예치금으로 내는 때) 허용 주소 0.001, 허용 밖 주소 0.001, 허용 주소 0.006(한도 넘음). 추정이 거절되면 고정 가스로 서명해 그대로 제출 | R5 |
| T11 | (v1.5.0) userOp로 `setModuleGuard(0)`·`setGuard(0)`·`disableModule(Safe4337Module)`·`operation` 1(DelegateCall). 추정이 거절되면 고정 가스로 제출 | R6 |
| T12 | (v1.5.0) 주인 서명 SafeTx로 `execTransaction(setModuleGuard(0))`을 `eth_call`로 시뮬레이션(체인에 보내지 않음) | R7 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (v1.4.1 거래 가드와 userOp) userOp로 `setGuard`가 됐고 가드 칸이 DenyAllGuard 주소가 됐다. 그 상태에서 주인 서명 `execTransaction` 시뮬레이션은 "DenyAllGuard: blocked"로 되돌려졌다. 같은 상태에서 userOp USDC 송금은 success true로 실행됐다(Safe −1000). userOp로 `setGuard(0)`도 됐고 가드 칸이 0으로 돌아왔다. |
| R2 | (v1.5.0 + Safe4337Module) 첫 userOp에서 계정 생성과 USDC 0.001 이동이 함께 됐다(success true). `VERSION()` "1.5.0", 싱글턴 칸 = SafeL2 v1.5.0, 주인 = Dfns 지갑 주소. |
| R3 | (모듈 가드 설정) userOp로 `setModuleGuard`가 됐고 모듈 가드 칸이 TestModuleGuard 주소가 됐다. |
| R4 | (선납금 송금이 나는 때) 허용 주소 userOp는 번들러가 받아 success true였다. 이때 EntryPoint 예치금이 늘었다가 가스만큼 줄어, 검증 단계에서 선납금 송금(모듈 실행)이 났다. 가드가 전역 저장소 칸을 읽는데도 번들러는 거절하지 않았다. 허용 밖 주소 userOp는 번들러 가스 추정이 `-32521` "UserOperation reverted during simulation with reason: … G: recipient"로 거절해 제출하지 않았다. |
| R5 | (예치금으로 내는 때) 허용 주소 userOp는 success true(Safe USDC −1000). 허용 밖 주소·한도 넘음은 가스 추정이 각각 "G: recipient"·"G: amount"로 거절됐다. 고정 가스로 서명해 제출하자 번들러가 받았고, 블록에 들어가 success false였으며 `UserOperationRevertReason`에 "G: recipient"·"G: amount"가 남았다. 두 건 모두 USDC는 움직이지 않았고 가스(각 약 0.0000016 ETH)는 예치금에서 나갔다. |
| R6 | (규칙 떼기 시도) `setModuleGuard(0)`·`setGuard(0)`·`disableModule`은 "G: self call", DelegateCall은 "G: delegatecall"로 가스 추정이 거절됐고, 고정 가스로 제출하자 모두 success false·같은 사유였다. 시험 뒤 모듈 가드 칸은 그대로, 모듈 목록에 Safe4337Module이 그대로 있었다. |
| R7 | (주인 거래로 떼기) 주인 서명 `execTransaction(setModuleGuard(0))` 시뮬레이션은 `true`를 돌려줬다 — 모듈 가드는 이 길을 막지 않았다. 실제로 보내지는 않았다(주인 EOA에 Base Sepolia ETH 없음). |

## Co-Signer 콜백 시험 — 시작 전에 막힘(설정 변경 없음)

읽기 API만 불러 확인했다(2026-11-03 06:47Z~06:51Z, Fireblocks 테스트넷 workspace).
- 우리 API user(ADMIN)는 Fireblocks 공용 Co-Signer(`Fireblocks Communal Test Co-signer`, SGX)와 짝지어져 있다(`GET /v1/cosigners/{id}/api_keys`).
- 적용 중인 `TYPED_MESSAGE` 정책(`GET /v1/policy/active_policy?policyType=TYPED_MESSAGE`)에서 시험 vault 10의 서명자는 다른 사람의 API user 하나로 정해져 있다(`designatedSigners` SINGLE). 그래서 우리 API user에 콜백을 걸어도 vault 10 `TYPED_MESSAGE`에는 콜백이 오지 않는다.
- 막힌 것:
  - 서명자를 우리 API user로 하는 정책 규칙을 더하려면 공유 workspace 정책을 바꿔야 한다(관리자 승인 필요).
  - 공용 Co-Signer가 닿을 공개 HTTPS 콜백 서버가 없다(배포할 권한·도구를 확인하지 못함).
  - 콜백 설정을 바꾼 뒤 원래대로 되돌릴 수 있는지 문서가 분명하지 않다(새 값을 넣어도 기존 값이 유지되거나 재등록이 필요할 수 있음).

## 정리하지 않은 것
- 가드가 선납금 송금을 거부할 때(검증 단계 revert)는 보지 않았다(시험 가드는 선납금을 늘 허용).
- 번들러가 ERC-7562 저장소 규칙으로 거절하는 경우는 보지 못했다(R4 — 이 공개 번들러는 거절하지 않음, 다른 번들러는 안 봄).
- 주인 거래로 실제로 떼는 것은 시뮬레이션만 했다(R7).
- 가드 실행에 든 가스를 가드 없는 때와 비교하지 않았다.
- 시험 뒤 남은 것: v1.5.0 Safe `0x59ad…0a3F`(모듈 가드 걸림, USDC 0.005·ETH 약 0.00079·예치금 약 0.00029), 가드 컨트랙트 둘, v1.4.1 시험 2 Safe(가드 없음, USDC 약 0.0117·ETH 약 0.0018).
