# 조사 기록 — 운영 스테이블 코인의 집금 호환(3009·2612) 검증 소스 확인 (2026-11-06)

> 집금 조사 8절의 "토큰 집금 호환 확인 항목"을 운영(메인넷) USDC·RLUSD·USDT·JPYC에 대해 확인하려고 사용자 지시(2026-11-06)로 impl 세션이 조사했다. 집금 조사: [sweep-gas-vendor-fit-2026-11-06.md](sweep-gas-vendor-fit-2026-11-06.md) 8절.
> 방법: 블록 고정 온체인 호출(KRWK-TOKEN-02 방법)은 하지 않았다 — 메인넷 공용 RPC가 이 세션의 프록시 정책에 막혔고(조직 차단 페이지), 사용자 결정으로 다른 RPC·탐색기 호출로 바꾸지 않았다. 대신 Sourcify(sourcify.dev) v2 API의 검증 소스·ABI·`proxyResolution`을 읽었다(2026-11-06 04:25:41Z~04:25:59Z).
> **소스 확인이라 블록 고정 온체인 호출보다 약하다.** 구현 주소는 Sourcify 응답의 `proxyResolution` 값이며 이 세션이 프록시 슬롯을 직접 읽지 않았다. 배포 상태(구현 교체 시점, initialize로 정한 값)는 확인하지 않았다.
> 주소 출처(발행사 공식, 2026-11-06 접속): USDC — Circle "USDC contract addresses"(https://developers.circle.com/stablecoins/usdc-contract-addresses). RLUSD — Ripple "Token addresses"(https://docs.ripple.com/products/stablecoin/overview/token-addresses). USDT — Tether "Supported protocols"(https://tether.to/en/supported-protocols/), Base는 목록에 없다. JPYC — 발행사 GitHub 조직(https://github.com/jpycoin), Ethereum·Avalanche C-Chain·Polygon·Kaia가 같은 주소, "前払式 JPYC와 다른 주소" 주의문, Base는 목록에 없다. 브리지 토큰은 보지 않았다.
> 원 자료: `~/Workspace/aa-test/runs/20261106T0425Z-token-source-check`(Sourcify 응답 JSON 12개). 저장소 밖이라 커밋하지 않는다.
> 근거: 등록 전이다.

## 결과

| 행 | 토큰·체인 | 관찰(Sourcify) |
|---|---|---|
| R1 | USDC Ethereum `0xA0b8…eB48` | 프록시 `FiatTokenProxy`(`proxyType` "ZeppelinOSProxy"), 구현 `0x4350…02dd` `FiatTokenV2_2`(match). ABI에 ERC-3009(`transferWithAuthorization`·`receiveWithAuthorization` 각 두 형, `cancelAuthorization` 두 형, `authorizationState`), ERC-2612(`permit` 두 형, `nonces`, `DOMAIN_SEPARATOR`) 있음, `eip712Domain` 없음. 도메인: `version()`은 "2"를 돌려주고, 구분자는 `makeDomainSeparator(name, "2", chainId)` — `name`은 initialize 값이라 소스로 모름. `decimals`는 initialize 값이라 소스로 모름. |
| R2 | USDC Base `0x8335…2913` | R1과 같은 구조 — 프록시 `FiatTokenProxy`, 구현 `0x2Ce6…D779` `FiatTokenV2_2`(exact_match), 3009·2612 함수 같음, version "2". |
| R3 | RLUSD Ethereum `0x8292…17ed` | 프록시 `StablecoinProxy`(`proxyType` "EIP1967Proxy"), 구현 `0x9747…fa9e` `StablecoinUpgradeableV2`(match) — Ripple 문서의 구현 주소와 같다. ABI에 ERC-3009 함수 없음. ERC-2612 `permit`(v·r·s 형)·`nonces`·`DOMAIN_SEPARATOR`·`eip712Domain` 있음. 도메인: V2 reinitializer가 `__ERC20Permit_init(name())` → OpenZeppelin `__EIP712_init_unchained(name, "1")`이라 version "1", name은 토큰 `name()`(initialize 값, 소스로 모름). `decimals`는 OpenZeppelin 기본 18을 그대로 쓴다(덮어쓰지 않음). 구현은 UUPS. |
| R4 | RLUSD Base `0x8d58…8258` | R3과 같은 구조 — 구현 `0xc2cE…53b7` `StablecoinUpgradeableV2`(match), 3009 없음·2612 있음, version "1", decimals 18. |
| R5 | USDT Ethereum `0xdAC1…1ec7` | 프록시 아님(`isProxy` false), `TetherToken`(match). ABI에 ERC-3009·ERC-2612(`permit`·`nonces`·`DOMAIN_SEPARATOR`)·`eip712Domain` 모두 없음. `decimals`는 생성자 값이라 소스로 모름. 소스에 폐기 시 다른 컨트랙트로 ERC-20 호출을 넘기는 장치(`deprecated`·upgraded 주소)가 있다. |
| R6 | JPYC Ethereum `0xE7C3…3c29` | 프록시 `ERC1967Proxy`(`proxyType` "EIP1967Proxy", exact_match), 구현 `0xafAC…7d2e` `FiatTokenV1`(exact_match, UUPS). ABI에 ERC-3009(`transferWithAuthorization`·`receiveWithAuthorization`·`cancelAuthorization` v·r·s 형, `authorizationState`)·ERC-2612(`permit` v·r·s 형, `nonces`) 있음. `DOMAIN_SEPARATOR()`·`eip712Domain()`는 ABI에 없고 `_domainSeparatorV4()`가 public이다. 도메인: initialize에서 `makeDomainSeparator(tokenName, "1")` — version "1", name은 initialize 값(소스로 모름). `decimals`는 initialize 값(소스로 모름). |
| R7 | JPYC Polygon·Avalanche C-Chain·Kaia | 발행사 목록의 주소만 기록했다(같은 주소). 소스는 보지 않았다. |

## 정리

| 토큰(체인) | 3009 | 2612 permit | 도메인 version | decimals | 프록시 |
|---|---|---|---|---|---|
| USDC(Ethereum·Base) | 있음 | 있음 | "2" | 소스로 모름 | 있음(FiatTokenProxy) |
| RLUSD(Ethereum·Base) | 없음 | 있음 | "1" | 18 | 있음(EIP-1967, UUPS) |
| USDT(Ethereum) | 없음 | 없음 | 없음(EIP-712 도메인 함수가 없음) | 소스로 모름 | 없음 |
| JPYC(Ethereum) | 있음 | 있음 | "1" | 소스로 모름 | 있음(EIP-1967, UUPS) |

## 정리하지 않은 것
- 온체인 호출을 하지 않았다 — 현재 구현 주소, name·decimals 실제 값, 도메인 구분자 값은 확인하지 않았다.
- Sourcify `proxyResolution`이 언제 기준인지는 응답에 없다. 구현이 바뀌면 함수 유무도 바뀔 수 있다.
- USDT의 다른 체인, JPYC의 Polygon 등 소스, RLUSD의 Ethereum·Base 이외 체인은 보지 않았다.
