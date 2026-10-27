# 문의 — SDK

> 목적: 두 벤더의 공식 Java SDK를 고정 버전으로 안전하게 쓰고 업그레이드한다.
> 관련: [ADR-0003](../../adr/0003-vendor-sdk.md)

## 확인된 사실

- Fireblocks `com.fireblocks.sdk:fireblocks-sdk` 32.0.0(2026-09-23), Java 11+, OpenAPI 생성. v30·v31·v32가 각각 09-08·09-15·09-23에 나왔다([java-sdk](https://github.com/fireblocks/java-sdk), [releases](https://github.com/fireblocks/java-sdk/releases), FB-SDK-01·FB-SDK-02).
- Dfns `dfns-sdk-java`는 Java 17+, Maven Central 미배포, GitHub release 없음, v1.0.0 태그 있음(2026-10-07, 커밋 fd7bf83aa3a3). 공식 문서는 Maven Central 게시를 준비 중이라고 적는다([Java SDK](https://docs.dfns.co/sdks/backend/java), [dfns-sdk-java](https://github.com/dfns/dfns-sdk-java), DFNS-SDK-01). 2026-09-28엔 Java 문서에 Beta 표기가 있었으나 2026-10-18 확인 땐 없다.
- Dfns SDK의 `transferAsset`·`signAndBroadcastTransaction`은 요청 본문을 타입 없는 `Object`로 받는다(DFNS-SDK-03).

## Dfns

### DQ-01 (P1) Java SDK 배포·버전 정책 · 상태: 회신(2026-09-30, 일부)

> 저희 주 언어는 Kotlin이어서 JVM용 공식 SDK인 Java SDK(`dfns-sdk-java`)로 연동합니다.
> ① Java SDK를 Maven Central에 배포하는 일정은 언제입니까? release·tag와 호환성(semver) 정책이 정해질 예정입니까?
> ② 공식 문서의 "Beta" 표기는 언제 해제되며, 그 전에 프로덕션에서 사용하면 어느 범위까지 지원합니까?
> ③ SDK 버전(또는 커밋)과 온프렘 platform release의 호환 기준은 무엇입니까? Kotlin에서 쓸 때 알려진 제약이 있습니까?

- 출처: [Java SDK](https://docs.dfns.co/sdks/backend/java) · [dfns-sdk-java](https://github.com/dfns/dfns-sdk-java)
- 영향: 지금은 특정 커밋을 소스에서 빌드해 로컬(`mavenLocal`)에 올려 쓴다. Central 배포 후에는 좌표 고정으로 바꾼다. ③은 SDK 고정 커밋과 대상 release를 함께 고르는 기준이 된다(DQ-22에서 옮겨 옴).
- 회신: 2026-09-30 Slack — Kotlin SDK가 있지만 프런트엔드용(UI에서 passkey를 구현하는 헬퍼)뿐이다. Java SDK는 곧 Beta를 벗어날 예정이고 Maven 배포와 함께 하려 해서 시간이 조금 걸린다. GitHub의 Java SDK는 이미 안정적인 버전이라고 한다. 온프렘 release에 맞는 SDK 버전과 Kotlin에서의 제약은 답이 없다.

### DQ-02 (P2) 타입 있는 요청 DTO · 상태: 미문의

> `transferAsset`·`signAndBroadcastTransaction`에 타입 있는 요청 DTO를 제공할 계획이 있습니까?

- 출처: [dfns-sdk-java WalletsClient](https://github.com/dfns/dfns-sdk-java/blob/aa54832889ec57388b3eed5390a183a1786b5098/src/main/java/co/dfns/sdk/wallets/WalletsClient.java)
- 영향: 어댑터에서 직접 유지하는 요청 DTO를 SDK 타입으로 바꿀 수 있는지.

## Fireblocks

### FQ-01 (P1) major 릴리스 정책 · 상태: 미문의

> Java SDK가 거의 매주 major 버전을 냅니다. major마다 breaking change의 범위는 어디까지입니까?
> LTS 라인이 있습니까? 권장 업그레이드 주기와, 오래된 버전의 지원 종료 기준은 무엇입니까?

- 출처: [java-sdk releases](https://github.com/fireblocks/java-sdk/releases)
- 영향: 버전 고정 기간과 업그레이드 절차(별도 PR + 계약 테스트).

### FQ-03 (P2) Beta API GA 일정 · 상태: 미문의

> Cosigners, Policy Editor V2 Beta, Approvals 등 Beta API의 GA 일정은 언제입니까?

- 출처: [java-sdk openapi.yaml v32.0.0](https://raw.githubusercontent.com/fireblocks/java-sdk/v32.0.0/api/openapi.yaml) — 태그 `Cosigners (Beta)`·`Approvals (Beta)`·`Policy Editor V2 (Beta)`(Policy Editor V2는 5개 작업 중 1개에만 Beta 표기)
- 영향: M5(정책·Co-signer)에서 Beta API에 의존할지.
