> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 포털 개요

> 컴플라이언스 포털 — 규칙 등록·전환, 결정 이력 조회, 지갑 타임라인, 변경 감사 로그.

## 포털이 무엇인가

**컴플라이언스 포털**은 노드월렛 콘솔의 한 섹션으로, 컴플라이언스 팀이 [정책 엔진](https://docs.nodeinfra.com/compliance/architecture.md) 의 규칙을 **재배포 없이** 운영할 수 있게 합니다. 모든 변경은 WebAuthn 인증이 붙은 요청으로 console-api 를 거쳐 백엔드 승인자에 전달되며, `policy_change_log` 에 변경 이력이 영구 기록됩니다.

```mermaid actions=false theme={null}
flowchart LR
    classDef ui fill:#E3F2FD,stroke:#1976D2,color:#0D47A1
    classDef svc fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    OP[운영자 브라우저]:::ui
    CONS["콘솔<br/>(Next.js)"]:::ui
    CAPI["console-api<br/>(/v1/compliance/policies)"]:::svc
    API["승인자<br/>(정책 규칙 API)"]:::svc
    DB[("approverdb")]:::svc

    OP -->|WebAuthn 로그인 + 세션| CONS
    CONS -->|"세션 + WebAuthn 어설션"| CAPI
    CAPI -->|"검증 후 중계"| API
    API -->|"규칙 등록·전환 + change_log INSERT"| DB
```

## 권한 모델 (6-역할)

콘솔 전체가 상하 관계 없는 6-역할 모델(`viewer` / `operator` / `approver` / `compliance` / `security` / `governance`)로 게이팅됩니다 — 전체 권한을 갖는 관리자 역할은 존재하지 않습니다. 권한 적용은 **백엔드에서 강제**되며(역할은 policydb 의 `principal_roles` 에서 조회) 콘솔 UI 는 1차 방어선 역할만 합니다.

| Role | 규칙 페이지 | 결정 이력 | 지갑 조회 | 활동 로그 |
| - | - | - | - | - |
| **compliance** | 등록·전환 | 조회 | 조회 (PII 포함) | 조회 |
| **viewer / operator / approver** | 읽기 전용 | 조회 | 조회 (PII 제외) | 조회 |
| **security** | 읽기 전용 | 조회 | 조회 | 조회 |
| **governance** | 콘솔 접근 없음 — 오프라인 정책 서명 전용 | — | — | — |

> **편집 vs 비활성화** — 현재 콘솔에서는 규칙 "편집" 버튼이 비활성화되어 있습니다. 변경하려면 비활성화 → 신규 등록 2단계로 진행합니다. 이렇게 하면 `policy_change_log` 에 "기존 규칙 종료 시각" 과 "신규 규칙 시작 시각" 이 명확하게 남아 감사 추적이 단순해집니다.

## 페이지 구성

> [card] [입금 통제](https://docs.nodeinfra.com/compliance/portal/deposit-rules.md)
>
> `flow_type=deposit` 규칙 등록·관리. 비정상 입금·VASP 화이트리스트.

> [card] [출금 통제](https://docs.nodeinfra.com/compliance/portal/withdrawal-rules.md)
>
> `flow_type=withdrawal` 규칙. 한도·이중승인·OFAC·영업시간.

> [card] [내부 거래 통제](https://docs.nodeinfra.com/compliance/portal/internal-rules.md)
>
> `flow_type=transfer` 규칙. 빈도·승인 단계 제어.

> [card] [결정 이력](https://docs.nodeinfra.com/compliance/portal/transactions.md)
>
> 최근 정책 결정 100건, 판정·적용 규칙·거래 ID.

> [card] [지갑 조회](https://docs.nodeinfra.com/compliance/portal/wallet-lookup.md)
>
> 주소·UUID 로 단일 지갑의 90일 활동 타임라인.

> [card] [활동 로그](https://docs.nodeinfra.com/compliance/portal/activity-log.md)
>
> 관리자 변경·조회의 5년 영구 감사 로그.

## L자형 레이아웃

콘솔은 사이드바 + 톱바 + 메인 영역의 L자형 레이아웃입니다.

* **좌측 사이드바** — 섹션 스위처(자산/컴플라이언스/보안) + 컴플라이언스 5개 메뉴 (홈 / 정책 관리 / 트랜잭션 / 지갑 조회 / 활동 로그)
* **상단 톱바** — 브레드크럼 + 테마 토글 + 로그아웃
* **메인** — 페이지 헤더 + 필터 바 + 컨텐츠

진입 경로 `/compliance` 는 **컴플라이언스 홈 대시보드** 입니다 — 최근 정책 판정 요약, 활성 규칙 수, 최근 변경 활동을 한눈에 보여줍니다.

## 라우팅 규칙

| 콘솔 경로 | 의미 |
| - | - |
| `/compliance` | 컴플라이언스 홈 대시보드 |
| `/compliance/rules` | 정책 관리 (기본: 입금 흐름) |
| `/compliance/rules?flow=deposit` | 입금 규칙 |
| `/compliance/rules?flow=withdrawal` | 출금 규칙 |
| `/compliance/rules?flow=transfer` | 내부 이체 규칙 |
| `/compliance/transactions` | 결정 이력 |
| `/compliance/wallet-lookup` | 지갑 조회 (`?address=` 또는 `?id=` 쿼리로 북마크 가능) |
| `/compliance/activity-log` | 활동 로그 |

> 구 버전 (`/compliance/{deposit,withdrawal,internal}-rules` 3 페이지) 은 `/compliance/rules?flow=...` 한 페이지로 통합됐습니다. 흐름 전환은 페이지 상단의 토글로 이뤄집니다.

## 인증

콘솔은 **WebAuthn**(하드웨어 보안 키 / 플랫폼 인증기)으로 로그인합니다. 자격 증명의
개인키는 운영자 단말의 인증기(YubiKey / macOS Touch ID / Windows Hello)에 보관되며,
**콘솔 자체는 키를 보관하지 않습니다**.

로그인 시퀀스:

1. 운영자가 WebAuthn 챌린지에 인증기로 서명
2. 백엔드가 등록된 자격 증명을 검증하고 policydb 의 `principals` / `principal_roles` 에서 역할 조회
3. 세션 토큰 발급 (httpOnly Secure SameSite=Strict 쿠키)
4. 쓰기 작업은 세션에 더해 **요청 본문을 커버하는 WebAuthn 어설션**을 다시 요구

자세한 토큰 모델은 [내부 설계 — console-backend-spec](https://github.com/nodeinfra/nodewallet/blob/master/docs/design/console-backend-spec.md) 참고.

## 핵심 디자인 원칙

콘솔의 시각 디자인은 **데이터 우선 · 차분한 프로페셔널리즘** 입니다.

* 모든 액션은 **2단계 확인** (특히 비활성화·재활성화)
* 결정 배지는 단색 (자동 승인 = 청록, 보류 = 주황, 차단 = 적색)
* 숫자는 `tabular-nums` 로 자리수 정렬
* 주소·TxID 는 `4...4` 축약 + hover 시 full copy
* 페이지 전체 로딩 스피너 금지 — 스켈레톤 사용

자세한 디자인 시스템은 콘솔 저장소의 [DESIGN.md](https://github.com/nodeinfra/nodewallet/blob/master/console/DESIGN.md) 참고.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.