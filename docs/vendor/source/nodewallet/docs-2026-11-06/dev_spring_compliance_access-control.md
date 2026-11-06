> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 접근 제어

> 6-역할 권한 모델, 직무 분리, 키 라이프사이클

## 운영자 역할 체계 (6-역할, 순서 없음)

노드월렛의 역할은 **상하 관계가 없는 6개의 고정 역할**입니다. 상위 역할이 하위 권한을
포괄하는 사다리 구조가 아니라, 어떤 단일 역할도 전체 권한을 갖지 못하도록 설계되어
있습니다 — "전체 권한 관리자" 역할은 존재하지 않습니다.

| 역할 | 권한 | 용도 |
| - | - | - |
| `VIEWER` | 조회 (PII 제외) | 모니터링, 감사 담당자 |
| `OPERATOR` | 조회 + 거래 개시 (출금/이체) | 일반 운영자 |
| `APPROVER` | 조회 + 거래 승인 | 승인 담당자 — 개시는 불가 |
| `COMPLIANCE` | 조회 + PII 열람 + STR/트래블룰/화이트리스트 | 준법감시 |
| `SECURITY` | 조회 + 비상 정지, 키 라이프사이클, 계정/역할 관리 | 보안 담당자 |
| `GOVERNANCE` | 정책(authority core) 오프라인 서명만 | 정책 서명자 — 콘솔 접근 불가 |

**직무 분리는 구조적으로 강제됩니다**: `OPERATOR`(개시)와 `APPROVER`(승인)를 한 사람이
겸직할 수 없도록 역할 조합 자체가 거부됩니다. "개시한 사람이 승인할 수 없다"는 통제가
거래별 조건 검사가 아니라 역할 배정 단계에서 성립합니다.

## 최소 권한 원칙

```java theme={null}
// 역할별 NodewalletClient 분리 권장
NodewalletClient viewerClient = createClient(viewerOperatorId, viewerSigner);
NodewalletClient operatorClient = createClient(operatorId, operatorSigner);
NodewalletClient approverClient = createClient(approverOperatorId, approverSigner);
```

| 업무 | 필요 역할 | 설명 |
| - | - | - |
| 잔액 모니터링 | VIEWER | 조회만 가능, 자산 이동 불가 |
| 정산 이체 개시 | OPERATOR | 개시 가능, 승인 불가 |
| 출금 승인 | APPROVER | 승인 가능, 개시 불가 — OPERATOR와 겸직 금지 |
| 토큰 카탈로그 변경 | 관리자 2인 | `client.admin()`의 propose → 2인 서명 → commit 이중 통제 |

## 키 라이프사이클

### 권장 로테이션 주기

| 키 유형 | 주기 | 근거 |
| - | - | - |
| 운영자 서명 키 | 90일 | 금융보안원 권장 |
| HSM 래핑 키 | 1년 | HSM 벤더 권장 |
| 엔클레이브 시드 | 재프로비저닝 시 | 엔클레이브 바이너리 업그레이드 시 |
| 실행 키 | 주소 단위 재발급 | 탈취 의심 시 신규 HSM 키 생성 + 이전 키 폐기 |

### 운영자 키 로테이션·폐기

운영자 키의 등록·로테이션·폐기는 SDK 호출이 아니라 **보안 콘솔의 계정 관리
절차**(`SECURITY` 역할, WebAuthn 인증)로 수행합니다. SDK의 `client.admin()`은
토큰 카탈로그 이중 통제(2인 서명 propose/commit) 전용 표면입니다.

> [!WARNING]
>
> 퇴직/이직 발생 시 해당 운영자의 키를 **즉시** 폐기해야 합니다.
> 폐기 후에도 기존 감사 로그는 보존됩니다.

## Spring Security 연동

금융기관 자체 API에 역할 기반 인가를 적용할 때도 같은 원칙 — 승인 권한을 개시
권한과 분리하고, 전체 권한 역할을 만들지 않는 것 — 을 권장합니다:

```java theme={null}
@Configuration
@EnableMethodSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        return http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/wallets/*/balance").hasAnyRole("VIEWER", "OPERATOR", "APPROVER")
                .requestMatchers("/api/transfers/**").hasRole("OPERATOR")
                .requestMatchers("/api/withdrawals/*/approve").hasRole("APPROVER")
                .anyRequest().authenticated())
            .oauth2ResourceServer(oauth2 -> oauth2.jwt(Customizer.withDefaults()))
            .build();
    }
}
```

```java theme={null}
@PostMapping("/api/withdrawals/{id}/approve")
@PreAuthorize("hasRole('APPROVER')")
public WithdrawalDetail approve(@PathVariable UUID id) {
    return client.withdrawals().approve(id);
}
```


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.