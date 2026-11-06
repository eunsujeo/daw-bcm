> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 감사 로깅

> API 호출 감사 추적, 구조화 로그, 보관 정책

## 개요

금융기관은 모든 노드월렛 API 호출 결과를 통합로그관리시스템에 기록해야 합니다.
SDK 호출마다 성공/실패, 운영자, 요청 내용, `requestId`를 로깅합니다.

## 구조화된 감사 로그

```java theme={null}
@Aspect
@Component
public class NodewalletAuditAspect {

    private static final Logger audit = LoggerFactory.getLogger("AUDIT");

    @Around("execution(* com.nodeinfra.nodewallet.sdk.api.*.*(..))")
    public Object auditApiCall(ProceedingJoinPoint joinPoint) throws Throwable {
        String method = joinPoint.getSignature().getName();
        String api = joinPoint.getTarget().getClass().getSimpleName();
        Instant start = Instant.now();

        try {
            Object result = joinPoint.proceed();
            audit.info("status=SUCCESS api={} method={} duration={}ms",
                api, method, Duration.between(start, Instant.now()).toMillis());
            return result;
        } catch (NodewalletApiException e) {
            audit.error("status=FAIL api={} method={} errorCode={} requestId={} duration={}ms",
                api, method, e.errorCode(), e.requestId(),
                Duration.between(start, Instant.now()).toMillis());
            throw e;
        }
    }
}
```

## 로그 포맷 (JSON)

통합로그관리시스템 연동을 위해 JSON 포맷을 권장합니다:

```xml logback-spring.xml theme={null}
<appender name="AUDIT" class="ch.qos.logback.core.rolling.RollingFileAppender">
    <file>/var/log/nodewallet/audit.log</file>
    <encoder class="net.logstash.logback.encoder.LogstashEncoder"/>
    <rollingPolicy class="ch.qos.logback.core.rolling.TimeBasedRollingPolicy">
        <fileNamePattern>/var/log/nodewallet/audit.%d{yyyy-MM-dd}.log</fileNamePattern>
        <maxHistory>1825</maxHistory> <!-- 5년 -->
    </rollingPolicy>
</appender>

<logger name="AUDIT" level="INFO" additivity="false">
    <appender-ref ref="AUDIT"/>
</logger>
```

## 필수 로깅 항목

| 항목 | 설명 | 예시 |
| - | - | - |
| `timestamp` | 이벤트 시각 (UTC) | `2026-04-11T12:00:00Z` |
| `status` | 성공/실패 | `SUCCESS`, `FAIL` |
| `api` | API 그룹 | `WalletApi`, `TransferApi` |
| `method` | 호출 메서드 | `create`, `request`, `approve` |
| `errorCode` | 오류 코드 (실패 시) | `INSUFFICIENT_BALANCE` |
| `requestId` | 서버 요청 ID (실패 시) | UUID |
| `duration` | 응답 시간 | `45ms` |

## 보관 정책

| 로그 유형 | 보관 기간 | 근거 |
| - | - | - |
| API 호출 감사 로그 | 5년 | 전자금융거래법 |
| 서명 이벤트 | 5년 | 전자금융거래법 |
| 시스템 로그 | 1년 | 내부 운영 정책 |

> [!WARNING]
>
> 감사 로그는 변조 방지를 위해 append-only 저장소에 기록하세요.
> 로그 삭제/수정이 불가능한 WORM(Write Once Read Many) 스토리지를 권장합니다.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.