# 기록 — Fireblocks 직접 시험: workspace의 KRWK 자산 (2026-10-07)

> 사용자 지시("Fireblocks workspace에 KRWK 있는지 확인")로 impl이 만든 읽기 전용 관찰 `FireblocksKrwkCatalogObservationTest`(묶음 A와 같은 절차, 코드 리뷰 266차)를 impl이 실행했다(2026-10-07 08:02:33Z~08:02:38Z, 완료).
> 환경: Fireblocks API 환경 US, 우리 테스트넷 workspace 하나(묶음 A와 같은 workspace). 수집 방식은 원 HTTP 응답 그대로(raw-http). 읽기만(getAsset·listAssets) — 쓰기·자금 없음.
> 관찰은 이 workspace·이 시점의 1회 동작이며 벤더 보장이 아니다(questions/README "직접 시험 먼저").
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/fireblocks/catalog-krwk/20261007T080233Z-adcb3011/`(manifest.json, call-001~004 — 빌드 산출물, 커밋하지 않음). 아래 값은 원본 응답에서 옮겼다.
> 근거: FB-ASSET-06(R1, 보조 R2·C1~C4 행)으로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 사용자 승인 대기). 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다."

## 호출

| # | 요청 | 응답 |
|---|---|---|
| C1 | `GET /v1/assets/ETH_TEST5` | 200 — `blockchainId` ab67b301-e51e-43ad-afae-41f16187d7b5 |
| C2 | `GET /v1/assets?blockchainId=ab67b301-…&pageSize=1000` | 200 — 23건, `next` 없음(한 페이지) |
| C3 | `GET /v1/assets/BASECHAIN_ETH_TEST5` | 200 — `blockchainId` 0318d40f-7709-4f10-b980-11f3abaf31ac |
| C4 | `GET /v1/assets?blockchainId=0318d40f-…&pageSize=1000` | 200 — 16건, `next` 없음(한 페이지) |

## 관찰

| # | 네트워크 | KRWK 컨트랙트(KRWK-TOKEN-01)와 `onchain.address`가 같은 자산 |
|---|---|---|
| R1 | Ethereum Sepolia (0xc71f…03Ec) | 정확히 1건 — `legacyId` SC_ETH_TEST5_0DOJ, `assetClass` FT, `onchain.decimals` 18, `onchain.standards` ERC20, `displaySymbol` sc, `displayName` StableCoin, `metadata.scope` LOCAL, `metadata.verified` false |
| R2 | Base Sepolia (0x9410…7869) | 정확히 1건 — `legacyId` MSTABLECOIN_BASECHAIN_ETH_TEST5_V8LY, `assetClass` FT, `onchain.decimals` 18, `onchain.standards` ERC20, `displaySymbol` MStableCoin, `displayName` MobBaseCoin, `metadata.scope` LOCAL, `metadata.verified` false |

## 읽는 법

- 두 네트워크 모두 KRWK 컨트랙트의 자산이 정확히 한 건이고 자릿수가 카탈로그(18)와 같다 — m1-wallet.md §6.7의 기동 대조(정확히 한 건이면 확정)로 확정되는 결과다. 이 workspace로 Fireblocks 배포를 띄우면 KRWK 때문에 기동이 막히지는 않을 것으로 본다(1회 관찰).
- `metadata.scope`가 USDC(GLOBAL, FB-ASSET-05 기록)와 달리 LOCAL이다. 누가·언제 이 workspace에 등록했는지는 이 시험으로 알 수 없다.
- Fireblocks 표시 기호도 온체인 symbol과 같다(sc, MStableCoin) — BCM 기호 KRWK와 다르다. 기동 대조는 기호가 아니라 contract·decimals로 찾으므로 영향이 없다.
- 1회 관찰이며 목록 건수(23·16)는 시점에 따라 달라질 수 있다. 다른 workspace(운영 등)에 KRWK가 있는지는 확인하지 않았다.
