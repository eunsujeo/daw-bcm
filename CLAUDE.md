# daw-bcm — AI 작업 진입점

수탁 지갑의 온체인 자산 이동 단일 창구. DAW-CORE가 부르고, 결과는 이벤트로 알린다.
벤더는 아직 정하지 않았다(실제 서비스는 하나). 지금 구현은 Dfns(온프렘)와 로컬 벤더, 다른 벤더(Fireblocks 등)는 벤더 포트와 벤더별 차이 문서로 바꿀 수 있게 둔다(사용자 2026-12-08). 고객 대상 자산은 스테이블 코인(USDC·KRWK), 가스 자산(ETH·SOL)은 수수료용.
옛 프로젝트 `~/Workspace/daw-bcm-v1`은 참고만 하고 코드를 복사하지 않는다.

## 언어
사용자에게 보이는 글, 저장소 문서, 커밋 메시지는 한국어로 쓴다. 코드·식별자·명령·인용 원문만 그대로 둔다.

## 먼저 읽을 것
- 원칙: [docs/carry/new-project-principles.md](docs/carry/new-project-principles.md) · 지금 유효한 결정: [docs/carry/carry-decisions.md](docs/carry/carry-decisions.md) · 예외 처리 체크리스트: [docs/carry/carry-edge-cases.md](docs/carry/carry-edge-cases.md) · 벤더 공통 계약 시험: [docs/carry/provider-contract-scenarios.md](docs/carry/provider-contract-scenarios.md) · 벤더별 차이: [docs/carry/vendor-differences.md](docs/carry/vendor-differences.md)
- DAW-CORE 계약: [docs/api/](docs/api/) · [docs/design/daw-core-agreements.md](docs/design/daw-core-agreements.md) — CORE가 보는 칸·상태를 바꾸기 전에 먼저 묻는다
- 벤더 근거: [docs/vendor/evidence.yaml](docs/vendor/evidence.yaml) — 벤더 응답을 해석해 판단하는 코드는 근거 ID를 단다. `unverified`·`conflict` 근거로 자금 이동을 자동화하지 않는다
- 문서 안내: [docs/README.md](docs/README.md)

## 구조 — [docs/design/architecture.md](docs/design/architecture.md)
- 앱 다섯(`apps/`): `bcm-api`(DAW-CORE 요청) · `bcm-webhook`(벤더 웹훅 받아 넣기만) · `bcm-executor`(송금 제출·추적, 서명 권한은 이 앱만) · `bcm-relay`(입금 판단·주기 조회, Kafka 발행은 이 앱만) · `bcm-scheduler`(계정 지갑 재고 채우기, F1에서 더함). 앱끼리는 DB로만 잇는다.
- 기능 모듈(`features/`): `common` · `account` · `ledger` · `transfer` · `deposit`. 아래 방향으로만 의존(deposit → transfer → ledger → account → common). 기능 단계마다 더한다.
- 벤더 모듈(`provider/`): 기능별 `provider-<기능>`, SDK는 그 안에만. 웹훅 서명 확인은 `provider-webhook`(SDK 없음, `common`만 의존), 웹훅 해석은 `provider-deposit`.
- 기능 모듈은 `usecase`·`port` 패키지만 public, 나머지는 `internal`. 앱은 `usecase`만 부른다.
- 새 코드는 그 데이터의 표를 가진 기능에 둔다. 경계 규칙은 architecture.md 2절.
- "core"는 DAW-CORE만 가리킨다 — 모듈 이름에 쓰지 않는다.
- 패키지 `com.whatto.bcm.<기능>`, 앱 `com.whatto.bcm.app.<앱>`, JDK 25 toolchain

## 원칙
- 지금 필요한 것만 만든다. 미래 대비는 나중 목록에 적기만 한다.
- 검사·가드·표·설정을 더하기 전에 "이게 없으면 지금 무엇이 잘못되나"를 한 줄로 쓸 수 있어야 한다.
- 판단할 수 없으면(돈이 두 번 나갈 수 있으면) 자동 재시도·확정 대신 보류한다.
- DB 함수·트리거는 쓰지 않는다. 제약 조건·권한·조건부 UPDATE로 지킨다.
- 기능마다 표 설계(표·칼럼·키·제약·인덱스)를 코드보다 먼저 사용자에게 보여 주고 확정한다.
- DDL은 `sql/ddl`에 최종 모양 하나(배포 전까지 제자리 수정), 마이그레이션 도구 없음(DBA 적용).
- 쿼리는 네이티브 SQL + 조건 도우미, 결과는 열 별칭으로 읽는다. id로 읽기·저장은 Spring Data JPA(네이티브 SQL로 바뀌는 행은 id로도 네이티브로 읽는다). Kotlin JDSL은 쓰지 않는다.

## 버전
버전은 `gradle/libs.versions.toml`에 둔다(예외: Gradle은 wrapper, foojay 플러그인은 settings.gradle.kts, 이미지 태그는 compose.yaml, Dfns SDK는 submodule 커밋). 기억이나 다른 프로젝트에서 가져오지 않고 공식 저장소에서 최신 안정판을 확인한다.
최신이 아닌 버전은 그 줄에 `# pin: <이유>`. 새 의존성은 사용자 승인 뒤 따로 커밋한다. 비밀 값은 커밋하지 않는다.

## 빌드
- 전체: `./gradlew build`(시험·ktlint·`checks` 빌드 검사) · 형식 맞추기: `./gradlew ktlintFormat`
- 형식: ktlint `intellij_idea`, 120자. 주석은 '왜'만 짧게
- 로컬 DB·Kafka: `docker compose up -d`
- 벤더 sandbox 실호출은 사용자 지시가 있을 때만

## 작업 방식
- 기능 하나씩: 표 설계 확정 → 만들기 → 시험 → 리뷰(Codex) → 사용자가 완료 표시 → 다음 기능
- 단계는 1시간 안팎, 단계마다 브랜치에서 빌드·리뷰·병합. main에 바로 커밋하지 않는다
- 리뷰 통과 기준 Critical 0 · Major 0. 과한 복잡도도 지적 대상
- 완료의 증거는 관련 시험을 실제로 돌린 출력
