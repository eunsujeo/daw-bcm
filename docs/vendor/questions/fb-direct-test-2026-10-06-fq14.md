# 기록 — Fireblocks 직접 시험 묶음 B: vault 계정·자산 wallet 생성 (FQ-14, 2026-10-06)

> FQ-14의 직접 시험 항목을 impl이 만든 계약 테스트(묶음 B)로 사용자가 실행했다(2026-10-06 09:34:27Z 시작, 완료).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A와 같은 workspace). 수집 방식은 원 HTTP 요청·응답 그대로(raw-http). 시험으로 vault 6개(id 86~91)와 자산 wallet 4개를 만들었다.
> 관찰은 이 workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/vault/20261006T093427Z-7cbeab90/`(manifest.json, call-NNN.json·.request·.body — 빌드 산출물, 커밋하지 않음). vendor-qa가 원본 요청·응답을 읽어 아래 값과 대조했다. workspace id·지갑 주소·멱등 키 값은 옮기지 않았다.
> 시험 결함(impl 알림): manifest의 이름별 vault 수(namedAfter)는 생성 직후 한 번만 세어 목록 반영 지연보다 먼저였다 — 판정에 쓰지 않았다. R1의 vault가 둘이라는 것은 두 생성 응답의 id로 확인했다.
> 근거: FB-VAULT-09(R1, 보조 R7)·FB-VAULT-10(R2, 보조 R5)·FB-VAULT-11(R6)·FB-IDEMP-04(R3, 보조 R4·R7)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 사용자 승인 뒤 impl에 넘긴다). 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 관찰

| # | 시험 | 관찰 |
|---|---|---|
| R1 | 같은 `name`·`customerRefId`로 `POST /v1/vault/accounts`를 서로 다른 `Idempotency-Key`로 두 번 | 둘 다 200, 서로 다른 vault(86, 87)가 만들어졌고 두 응답의 name·customerRefId가 같았다 — name·customerRefId로 중복을 막지 않았다. |
| R2 | R1의 첫 vault를 `getPagedVaultAccounts(namePrefix)`로 반복 조회(간격 약 1초, 한도 30초) | 응답 뒤 세 번째 조회(+2822~+3142ms)에서 보였다. 앞의 두 조회(+65~+367ms, +1445~+1749ms)에는 없었다. |
| R3 | 같은 `Idempotency-Key`에 다른 본문(첫 요청 name key-a, 둘째 name key-b) | 둘 다 200, 둘째 응답은 첫 응답과 같았다(같은 vault 88, name key-a) — 오류도 새 vault도 아니었다. |
| R4 | 같은 `Idempotency-Key`·같은 본문으로 동시 2회(클라이언트에서 첫 응답 전에 둘 다 보냄) | 둘 다 200, 같은 vault(89). |
| R5 | `hiddenOnUI: true`로 vault 생성 뒤 `getPagedVaultAccounts`로 조회 | 두 번째 조회(+1384~+1968ms)에서 보였고 그 행의 hiddenOnUI는 true였다. 첫 조회(+7~+315ms)에는 없었다. |
| R6 | 한 vault(91)에 자산 wallet 4개를 차례로 생성: ETH_TEST5, USDC_ETH_TEST5_0GER, BASECHAIN_ETH_TEST5, USDC_BASECHAIN_ETH_TEST5_8SH8 | 모두 200. 네 응답의 address가 모두 같은 값이었다. 응답 필드는 address·id·legacyAddress·tag뿐이었고 `status`·`activationTxId` 필드는 없었다. 자산별 주소 목록(`addresses_paginated`)은 각 1건이었다. |
| R7 | 모든 vault 생성 요청의 실제 본문 | 우리가 준 필드 외에 SDK가 `vaultType: MPC`, `autoAssign: false`를 넣어 보냈다. |

## 읽는 법

- R1: 이번 시험에서 Fireblocks는 name·customerRefId가 같아도 vault를 새로 만들었다(1회 관찰) — 응답 유실 뒤 새 멱등 키로 다시 만들면 vault가 중복될 수 있다.
  (역사 메모) 시험 당시(2026-10-06) 정책 — m1-wallet.md §6.5의 'vault는 창 밖 복구에서 새 키를 쓰지 않고 조회로 찾으며, 없거나 여럿이면 보류' — 와 맞았다.
  지금(2026-10-08 ADR-0027)은 현재 attempt의 생성 호출 시각 + 24시간 + 호출 한도가 지난 뒤 조회에서 없으면 새 attempt로 다시 만들고, 이름이 같은 vault가 여럿이면 정해진 규칙으로 하나를 고르며 나머지는 남은 리소스로 기록·경보한다. 이 설계는 vault가 중복돼도 안전하도록 한 것이다(여분 vault에는 자산 wallet·주소가 붙지 않는다). R1을 벤더 보장으로 쓰지 않는다.
- R2·R5: 생성 직후 목록 조회에는 바로 보이지 않았다(첫 보임 조회 구간 R5 +1384~+1968ms·R2 +2822~+3142ms; 실제 반영 시각은 미측정). 목록에 없다는 것만으로 "만들어지지 않음"이라고 볼 수 없다. 지연의 상한은 이 관찰로 알 수 없다.
- R3: 같은 키에 다른 본문을 보내도 오류 없이 첫 응답이 재생됐다 — 본문 차이를 알려 주지 않는다.
- R4: 같은 키 동시 2회는 이번에는 vault 하나로 수렴했다(1회, 보장 아님).
- R5: 숨김(hiddenOnUI) vault도 목록 조회에 나온다.
- R6: 한 vault의 네이티브·USDC 자산 wallet은 Ethereum Sepolia와 Base Sepolia 모두 같은 주소였다. 이번에는 네이티브를 먼저 만들었으므로, USDC만 만들 때 네이티브가 자동으로 생기는지(FQ-17 사용자 시험)와는 다른 시험이다.
- FQ-14에서 이 시험이 답하지 않은 것: 24시간 뒤 권장 복구 방법, 목록 반영이 늘 이 범위인지, cursor 순회 중 변경 시 누락·중복, 주소가 여러 건일 때의 canonical 규칙, `status`·`activationTxId`의 의미와 사용 가능 조건, 적용 범위(환경·workspace·메인넷).
