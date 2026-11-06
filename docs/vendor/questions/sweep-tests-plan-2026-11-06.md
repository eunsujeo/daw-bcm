# 집금·대납 직접 시험 S1~S11 — 단계 목록 (2026-11-06)

근거 조사: [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md). 고객 입금 주소 = 일반 EOA, 7702는 운영 주소만.
도구: ~/Workspace/aa-test(nonce-test lib, 원 기록 runs/), 웹훅은 기존 Worker 저장본. 네트워크 Ethereum Sepolia(필요하면 Base Sepolia).
역할(시험용 이름): 입금 주소 = 시험 때 새로 만든 Dfns 지갑 둘·Fireblocks vault 둘(우리 시험 vault), 옴니버스 = Dfns 받는 지갑·Fireblocks vault 106, 같은 곳 relayer = Dfns 시험 지갑(주인 키)·vault 92, 바깥 relayer = 로컬 시험 키(저장소 밖). 시험 자금은 우리 시험 지갑·MOB_TEST vault에서만.

| # | 단계(브랜치) | 시험 | 기록 파일 | 멈출 수 있는 곳 |
|---|---|---|---|---|
| 1 (끝) | sweep-s10-token-auth | S10 — KRWK·USDC(Sepolia·Base)에 `transferWithAuthorization`·`receiveWithAuthorization`·`permit`·`nonces`·`DOMAIN_SEPARATOR`·`authorizationState`가 있나, 도메인 name·version (읽기만) | token-auth-direct-test-2026-11-06.md | 없음 |
| 2 | sweep-3009-dfns | S3(Dfns `Eip712` 서명 → 바깥 relayer 제출), S4(같은 org relayer 지갑 Broadcast로 Multicall3 `aggregate3`, 한 건 실패) | sweep-3009-dfns-direct-test-2026-11-06.md | 테스트 자금 |
| 3 | sweep-3009-fb | S1(vault `TYPED_MESSAGE` 서명 → 바깥 relayer 제출), S2(vault 92 `CONTRACT_CALL` `aggregate3`, 한 건 실패) | sweep-3009-fb-direct-test-2026-11-06.md | 정책이 USDC 도메인 서명을 막으면 멈춤(설정 변경 안 함) |
| 4 | sweep-permit | S5 — 두 벤더 USDC `Permit` 서명 + relayer `permit`·`transferFrom` | sweep-permit-direct-test-2026-11-06.md | 위와 같음 |
| 5 | sweep-relayer-sponsor | S8 — relayer 자신만 벤더 대납(Fireblocks `useGasless` `CONTRACT_CALL` aggregate3, Dfns `UserOperations`+`feeSponsorId`) | sweep-relayer-sponsor-direct-test-2026-11-06.md | Gasless가 workspace 설정 변경을 요구하면 멈춤 |
| 6 | sweep-dfns-sign-policy | S7 — `Wallets:Sign` 정책 `walletTags` 범위, 서비스 계정 승인자(꺼져 있으면 "Dfns 활성화 대기") | sweep-dfns-sign-policy-direct-test-2026-11-06.md | 승인자 기능 |
| 7 | sweep-fb-typed-policy | S6 — Message parameters 규칙 가능 여부 확인(설정 변경 필요하면 멈춤) + Co-Signer callback 검사(콜백 수정이 공용 설정이면 멈춤) | sweep-fb-typed-policy-direct-test-2026-11-06.md | workspace 설정 |
| 8 | sweep-gas-station | S9 — Gas Station 설정 읽기, 켜져 있지 않으면 바꾸지 않고 멈춤 | sweep-gas-station-direct-test-2026-11-06.md | workspace 설정 |
| 9 | sweep-7702-mc3 (선택) | S11 — 7702 실행 메시지를 relayer = Multicall3로 직접 서명 | sweep-7702-mc3-direct-test-2026-11-06.md | 시간·자금 |

단계마다: 브랜치 → 시험 → 기록(T·R 행) → `:checks:test` → Codex 리뷰(Critical 0·Major 0) → progress 갱신 → main 병합(push 안 함) → 단계 보고.
