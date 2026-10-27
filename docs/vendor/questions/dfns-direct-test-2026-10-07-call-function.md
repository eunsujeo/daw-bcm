# 기록 — Dfns 직접 시험: Call Function으로 카탈로그 컨트랙트 읽기 (2026-10-07)

> 목적: 기동·등록 시 자산 확인 후보로, Dfns Call Function(DFNS-NET-02)이 카탈로그 컨트랙트의 `decimals()`·`symbol()`을 읽어 주는지 본다.
> impl이 만든 직접 시험 `DfnsCallFunctionObservationTest`(코드 리뷰 258~262차)를 impl이 실행했다(사용자 승인 2026-10-07). **읽기 호출만**(view 함수, 사용자 액션 서명 없음) — 키·지갑·거래를 만들지 않았다.
> 환경: Dfns **SaaS sandbox**. 온프렘 release에서 같은지는 확인하지 않았다(DQ-10·DQ-28 범위). 관찰은 그때의 동작일 뿐 벤더 보장이 아니다.
> 원 기록: 메인 작업 트리 `bcm-provider/build/contract/dfns-call-function-20261007T075003Z-b5752e92-106e-459f-ba78-b78b891a7f0f.txt`(빌드 산출물, 커밋하지 않음). 아래는 그 기록을 옮긴 것이다.
> 각 행은 같은 요청을 두 번 보냈다 — SDK(`NetworksClient.callFunction`)로 한 번, SDK 없이 같은 헤더·본문으로 한 번(raw). 두 결과는 **따로 보낸 호출**이다. raw 본문은 이 실행의 토큰·Bearer 값을 지운 정제본이다.
> 근거: DFNS-NET-03(T1, 보조 T2·T3·T4·T6·T7)으로 등록(kind direct-test — 운영 코드 인용·readiness 승인 불가). T5는 실제 코드 유무 미확인이라 등록하지 않았다.
> 사용자 결정(2026-10-07): 다루는 자산이 정해져 있어 이 API로 기동·등록 시 자산 확인을 넣지 않는다. 지원 목록은 저장소 카탈로그·사람의 확인으로 둔다.

## 관찰 (2차 실행, 2026-10-07 07:50:03Z)

요청 본문은 모든 행이 `{"contract": <주소>, "abi": {"type":"function","name":<함수>,"stateMutability":"view","inputs":[],"outputs":[{"name":"","type":<출력 타입>}]}}`이다.

| # | 경로 network · 컨트랙트 · 함수 | raw 결과 | SDK 결과 |
|---|---|---|---|
| T1 | `ethereum-sepolia` · USDC `0x1c7D…7238` · `decimals()` | HTTP 200, 본문 `"6"` | `DfnsException` httpStatus 0, 원인 `MismatchedInputException` |
| T2 | `base-sepolia` · USDC `0x036C…dCF7e` · `decimals()` | HTTP 200, 본문 `"6"` | T1과 같음 |
| T3 | `ethereum-sepolia` · KRWK `0xc71f…03Ec` · `decimals()` | HTTP 200, 본문 `"18"` | T1과 같음 |
| T4 | `base-sepolia` · KRWK `0x9410…7869` · `decimals()` | HTTP 200, 본문 `"18"` | T1과 같음 |
| T5 | `ethereum-sepolia` · `0x0000…dEaD`(코드 없을 것으로 본 후보) · `decimals()` | HTTP 500, 본문 `error.message` `"could not decode result data"`, `debugTrace`에 `value="0x"`·`code=BAD_DATA` | `DfnsException` httpStatus 500, SDK 오류 코드 없음 |
| T6 | `EthereumSepolia`(kebab-case 아님) · USDC `0x1c7D…7238` · `decimals()` | HTTP 200, 본문 `"6"` | T1과 같음 |
| T7 | `ethereum-sepolia` · KRWK `0xc71f…03Ec` · `symbol()` | HTTP 200, 본문 `"sc"` | T1과 같음 |

1차 실행(07:31:01Z, raw 수집 전)은 SDK 결과만 남겼고 T1~T4·T6·T7 httpStatus 0, T5 HTTP 500으로 2차와 같았다.

## 읽는 법

- T1~T4: Call Function은 카탈로그 컨트랙트의 `decimals()`를 읽어 준다. 값(USDC 6, KRWK 18)은 카탈로그·KRWK-TOKEN-01 기록과 같다. 응답 본문은 JSON 객체가 아니라 **JSON 문자열 하나**(`"6"`)였다 — 숫자 출력도 문자열로 왔다.
- SDK: 고정 SDK(aa54832)의 `callFunction`은 응답을 `Map`으로 읽어서, 문자열 본문이면 해석에 실패해 httpStatus 0 예외를 낸다(DfnsHttpClient 473행). 이 SDK 메서드로는 결과를 받을 수 없었다 — 쓰려면 SDK 밖에서 응답을 읽어야 한다.
- T5: 코드가 없을 것으로 본 후보 주소에 `decimals()`를 요청해 HTTP 500(메시지 "could not decode result data", 오류 코드 필드 없음)을 관찰했다. 실제 코드 유무는 확인하지 않았고(`eth_getCode` 미호출), 500의 일반적인 원인 분류도 확인하지 않았다.
- T6: kebab-case가 아닌 `EthereumSepolia`도 같은 결과로 받아들여졌다(문서는 kebab-case만 적는다).
- T7: `symbol()`도 읽힌다. KRWK의 온체인 symbol은 `sc`(KRWK-TOKEN-01 기록과 같음).
- 각 행 1회 관찰이다. 응답 형식이 계속 이렇다는 보장은 아니다.
