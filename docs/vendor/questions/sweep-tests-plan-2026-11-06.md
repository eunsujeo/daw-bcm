# 집금·대납 직접 시험 S1~S11 — 단계 목록 (2026-11-06)

근거 조사: [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md). 고객 입금 주소 = 일반 EOA(EIP-7702 위임은 허용 — 주소 그대로, 사용자 2026-11-06). 이 계획의 7702 시험은 운영 주소 relayer만.
도구: ~/Workspace/aa-test(nonce-test lib, 원 기록 runs/), 웹훅은 기존 Worker 저장본. 네트워크 Ethereum Sepolia(필요하면 Base Sepolia).
sweep(집금)은 이번 범위 밖이지만 필수 기능이다(사용자 2026-11-06).
Fireblocks 공용 정책 규칙(S1·S6·S9): 게시됨(사용자 2026-11-06) — `TYPED_MESSAGE` 입금 vault 서명 규칙, Gas Station 충전 `TRANSFER` 규칙.
역할(시험용 이름): 입금 주소 = 시험 때 새로 만든 Dfns 지갑 둘·Fireblocks vault 둘(우리 시험 vault), 옴니버스 = Dfns 받는 지갑·Fireblocks vault 106, 같은 곳 relayer = Dfns 시험 지갑(주인 키)·vault 92, 바깥 relayer = 로컬 시험 키(저장소 밖). 시험 자금은 우리 시험 지갑·MOB_TEST vault에서만.

| # | 단계(브랜치) | 시험 | 기록 파일 | 멈출 수 있는 곳 |
|---|---|---|---|---|
| 1 (끝) | sweep-s10-token-auth | S10 — KRWK·USDC(Sepolia·Base)에 `transferWithAuthorization`·`receiveWithAuthorization`·`permit`·`nonces`·`DOMAIN_SEPARATOR`·`authorizationState`가 있나, 도메인 name·version (읽기만) | token-auth-direct-test-2026-11-06.md | 없음 |
| 2 (끝) | sweep-3009 | S3·S4(Dfns), S1(Fireblocks 입금 vault 서명 — 정책에 막혀 멈춤), S2를 바꾼 시험(Dfns 서명 + vault 92 묶음) | sweep-3009-direct-test-2026-11-06.md | 원래 S1·S2는 `TYPED_MESSAGE` 규칙이 생긴 뒤 다시 |
| 3 (끝) | sweep-fb-rerun | S1·S2 다시, S5 Fireblocks 쪽, S9 다시, S6 정책 읽기 — 공용 규칙 게시 뒤 | sweep-fb-rerun-direct-test-2026-11-06.md | 없음(S6 Co-Signer 검사는 서명자 변경이 필요해 안 함 → 아래 3b) |
| 3b (끝) | sweep-fb-cosigner | S6 — 규칙 서명자를 Co-Signer API user로 바꾼 뒤 콜백이 3009 받는 주소로 승인·거절 | sweep-fb-cosigner-direct-test-2026-11-06.md | 콜백 서버 배포(사용자) |
| 3c (끝) | sweep-dfns-approval | Dfns 집금 서명 통제 — 지갑 태그 `RequestApproval`(사람 승인자)로 3009·permit 서명 승인·거절, 서비스 계정 승인자 다시 시도 | sweep-dfns-approval-direct-test-2026-11-06.md | 사람 결정(사용자 대시보드), 서비스 계정 승인자는 Dfns 켜기 대기 |
| 4 (끝) | sweep-permit | S5 — Dfns USDC `Permit` 둘(바깥·같은 org relayer)·KRWK `permit` 하나. Fireblocks는 입금 vault 서명 정책 막힘으로 뺌 | sweep-permit-direct-test-2026-11-06.md | Fireblocks 쪽은 `TYPED_MESSAGE` 규칙이 생긴 뒤 |
| 5 (끝) | sweep-relayer-sponsor | S8 — relayer 자신만 벤더 대납(Fireblocks `useGasless` `CONTRACT_CALL` aggregate3, Dfns `UserOperations`+`feeSponsorId`) | sweep-relayer-sponsor-direct-test-2026-11-06.md | Gasless가 workspace 설정 변경을 요구하면 멈춤 |
| 6 (끝·합침) | sweep-policy-gasstation | S7 — `Wallets:Sign` 정책 `walletTags` 범위, 서비스 계정 승인자(꺼져 있으면 "Dfns 활성화 대기") | sweep-policy-gasstation-direct-test-2026-11-06.md | 승인자 기능 |
| 7 (멈춤 — 정책 필요, 합침 → 3단계에서 정책 읽기만) | sweep-policy-gasstation | S6 — Message parameters 규칙 가능 여부 확인(설정 변경 필요하면 멈춤) + Co-Signer callback 검사(콜백 수정이 공용 설정이면 멈춤) | sweep-policy-gasstation-direct-test-2026-11-06.md | workspace 설정 |
| 8 (멈춤 — 충전 거래가 정책에 막힘, 합침 → 3단계에서 다시) | sweep-policy-gasstation | S9 — Gas Station 설정 읽기, 켜져 있지 않으면 바꾸지 않고 멈춤 | sweep-policy-gasstation-direct-test-2026-11-06.md | workspace 설정 |
| 9 (안 함 — 사용자 결정 2026-11-06) | sweep-7702-mc3 (선택) | S11 — 7702 실행 메시지를 relayer = Multicall3로 직접 서명 | sweep-7702-mc3-direct-test-2026-11-06.md | 시간·자금 |

단계마다: 브랜치 → 시험 → 기록(T·R 행) → `:checks:test` → Codex 리뷰(Critical 0·Major 0) → progress 갱신 → main 병합(push 안 함) → 단계 보고.
