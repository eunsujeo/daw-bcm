# 기록 — 직접 시험: Fireblocks vault 키 경로(EVM·Solana, 2026-10-28)

> 같은 vault의 EVM 주소와 Solana 주소가 어떤 키에서 나오는지 보려고 사용자 지시(2026-10-28 '네 시험해줘')로 돌렸다. 읽기만 했다(만들기·송금 없음).
> 실행: 저장소 밖 스크립트(`keypath.py`, Fireblocks REST를 직접 부름). 실행자는 조율 세션이다. 2026-10-28T04:13:37Z~04:13:51Z.
> 환경: Fireblocks **테스트넷 workspace**(API 환경 US). 대상 vault는 같은 날 Solana 시험(`solana-hd-direct-test-2026-10-28.md` F1)의 vault 하나(ETH_TEST5·SOL_TEST)와 1만 개 시험(`bulk10k-direct-test-2026-10-28.md`)의 vault 둘(ETH_TEST5·BASECHAIN_ETH_TEST5).
> 관찰은 이 workspace·시점의 1회 실행이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: `~/Workspace/nonce-test/runs/fb-keypath-2026-10-28/keypath.log`. 저장소 밖이라 커밋하지 않는다. 비밀 값은 기록하지 않았다. 이 문서에는 공개키를 옮기지 않았다.
> 근거: FB-VAULT-19(R1, 보조 R2)로 등록(kind direct-test — 운영 코드 인용·환경별 자산 근거 사용 불가, 자동화 근거 아님).

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| K1 | `GET /v1/vault/accounts/{id}/{assetId}/0/0/public_key_info` — vault 셋의 자산마다 6건 | 모두 200(R1) |
| K2 | `GET /v1/vault/public_key_info?derivationPath=…&algorithm=…` — K1의 경로·알고리즘 그대로 6건 | 모두 200(R2) |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | ETH_TEST5·BASECHAIN_ETH_TEST5는 algorithm `MPC_ECDSA_SECP256K1`, SOL_TEST는 `MPC_EDDSA_ED25519`였다. derivationPath는 모두 `[44, 1, {vault id}, 0, 0]` 모양이었다 — 세 번째 칸이 그 vault id와 같고, 두 번째 칸은 이 테스트넷 자산 모두 1이었다. 같은 vault의 ETH_TEST5·SOL_TEST는 경로가 같고 알고리즘이 달랐다. 같은 vault의 ETH_TEST5·BASECHAIN_ETH_TEST5는 경로와 공개키가 같았다. 경로 배열에 hardened 표시는 없었다. |
| R2 | K1의 경로·알고리즘을 그대로 넣은 워크스페이스 단위 조회는 6건 모두 K1과 같은 공개키를 돌려줬다. |

## 남은 질문

1. 워크스페이스에 알고리즘마다 키가 하나씩인지(구조)는 응답에 직접 나오지 않는다.
2. 메인넷 자산에서도 두 번째 칸이 1인지.
3. 실제 파생이 hardened인지.
