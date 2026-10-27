# 기록 — Fireblocks 직접 시험 묶음 A: 테스트넷 USDC asset id (FQ-18, 2026-10-06)

> FQ-18의 직접 시험 항목을 impl이 만든 계약 테스트(묶음 A, 읽기 전용)로 사용자가 실행했다(2026-10-06 08:21:58Z~08:22:02Z, 완료).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나. 수집 방식은 원 HTTP 응답 그대로(raw-http).
> 관찰은 이 workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/catalog/20261006T082158Z-2fa5a9a3/`(manifest.json, call-001~004 — 빌드 산출물, 커밋하지 않음). vendor-qa가 원본 응답을 읽어 아래 값과 대조했다. workspace id는 옮기지 않았다.
> 근거: FB-ASSET-05(R1, 보조 R2·C1~C4 행)로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 사용자 승인 뒤 impl에 넘긴다). 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 응답 |
|---|---|---|
| C1 | `GET /v1/assets/ETH_TEST5` | 200 — `blockchainId` ab67b301-e51e-43ad-afae-41f16187d7b5 |
| C2 | `GET /v1/assets?blockchainId=ab67b301-…&pageSize=1000` | 200 — 23건, `next` 없음(한 페이지) |
| C3 | `GET /v1/assets/BASECHAIN_ETH_TEST5` | 200 — `blockchainId` 0318d40f-7709-4f10-b980-11f3abaf31ac |
| C4 | `GET /v1/assets?blockchainId=0318d40f-…&pageSize=1000` | 200 — 16건, `next` 없음(한 페이지) |

## 관찰

| # | 네트워크 | Circle USDC 컨트랙트와 `onchain.address`가 같은 자산 |
|---|---|---|
| R1 | Ethereum Sepolia (0x1c7D…7238) | 정확히 1건 — `legacyId` USDC_ETH_TEST5_0GER, `assetClass` FT, `onchain.decimals` 6, `onchain.standards` ERC20·ERC2771·ERC3009, `displaySymbol` USDC, `metadata.scope` GLOBAL, `metadata.verified` false |
| R2 | Base Sepolia (0x036C…CF7e) | 정확히 1건 — `legacyId` USDC_BASECHAIN_ETH_TEST5_8SH8, `assetClass` FT, `onchain.decimals` 6, `onchain.standards` ERC20·ERC3009, `displaySymbol` USDC, `metadata.scope` GLOBAL, `metadata.verified` false |

## 읽는 법

- 두 네트워크 모두 같은 contract의 자산이 정확히 한 건이었다 — m1-wallet.md §6.7의 "기동 때 blockchainId·ERC20·contract·decimals로 정확히 한 건을 찾아 확정, 없거나 둘 이상이면 거절" 정책으로 확정되는 결과다.
- FQ-18에서 이 시험이 답하지 않은 것: legacy id 접미사(0GER·8SH8)가 workspace마다 같은지, 같은 contract로 여러 자산이 나올 수 있는지와 그때의 공식 선택 규칙, `onchain.address`·`blockchainId`로 찾는 방식이 권장되는지. `metadata.scope` GLOBAL의 뜻은 명세에 값(GLOBAL·LOCAL)만 있고 설명이 없다.
- 1회 관찰이며 목록 건수(23·16)는 시점에 따라 달라질 수 있다.
