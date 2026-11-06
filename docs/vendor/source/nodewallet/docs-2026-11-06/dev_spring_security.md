> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# Spring Security 연동

> 금융기관 자체 API 엔드포인트 보호 및 역할 기반 접근 제어

## 개요

금융기관은 노드월렛 SDK를 래핑하는 자체 REST API를 운영합니다.
이 API에 Spring Security를 적용하여 인증, 인가, 감사 로깅을 구현합니다.

> [!NOTE]
>
> 노드월렛 API 자체의 인증(Ed25519 서명)은 SDK가 자동 처리합니다.
> 이 페이지는 **금융기관 내부 API**의 보안 설정을 다룹니다.

## 역할 기반 접근 제어

```java theme={null}
public enum WalletRole {
    VIEWER,    // 지갑/잔액 조회만 가능
    OPERATOR,  // 이체, 입금 스윕 가능
    ADMIN      // 출금 승인, 운영자 관리 가능
}
```

## Security 설정

```java theme={null}
@Configuration
@EnableMethodSecurity
public class SecurityConfig {

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        return http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/wallets/*/balance").hasAnyRole("VIEWER", "OPERATOR", "ADMIN")
                .requestMatchers("/api/transfers/**").hasAnyRole("OPERATOR", "ADMIN")
                .requestMatchers("/api/withdrawals/*/approve").hasRole("ADMIN")
                .requestMatchers("/api/admin/**").hasRole("ADMIN")
                .anyRequest().authenticated()
            )
            .oauth2ResourceServer(oauth2 -> oauth2.jwt(Customizer.withDefaults()))
            .build();
    }
}
```

## 메서드 수준 인가

```java theme={null}
@RestController
@RequestMapping("/api/withdrawals")
public class WithdrawalController {

    private final NodewalletClient client;

    @PostMapping
    @PreAuthorize("hasRole('OPERATOR')")
    public WithdrawalDetail requestWithdrawal(@RequestBody WithdrawalRequest req) {
        return client.withdrawals().request(req);
    }

    @PostMapping("/{id}/approve")
    @PreAuthorize("hasRole('ADMIN')")
    public WithdrawalDetail approve(@PathVariable UUID id) {
        return client.withdrawals().approve(id);
    }
}
```

## 감사 인터셉터

모든 노드월렛 API 호출을 감사 로그에 기록합니다:

```java theme={null}
@Component
public class AuditInterceptor implements HandlerInterceptor {

    private static final Logger audit = LoggerFactory.getLogger("AUDIT");

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response,
                                Object handler, Exception ex) {
        String user = SecurityContextHolder.getContext().getAuthentication().getName();
        audit.info("action={} path={} user={} status={} ip={}",
            request.getMethod(), request.getRequestURI(),
            user, response.getStatus(), request.getRemoteAddr());
    }
}
```

## CORS 설정 (내부망 전용)

```java theme={null}
@Bean
public CorsConfigurationSource corsConfigurationSource() {
    CorsConfiguration config = new CorsConfiguration();
    config.setAllowedOrigins(List.of("https://admin.internal.bank.co.kr"));
    config.setAllowedMethods(List.of("GET", "POST", "PUT", "DELETE"));
    config.setAllowCredentials(true);

    UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
    source.registerCorsConfiguration("/api/**", config);
    return source;
}
```

> [!WARNING]
>
> `allowedOrigins`에 `*`를 사용하지 마세요.
> 금융기관 내부망에서만 접근 가능하도록 명시적으로 오리진을 지정해야 합니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.