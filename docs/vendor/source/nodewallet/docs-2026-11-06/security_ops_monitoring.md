> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 보안 모니터링

> Prometheus · Grafana · 알림 라우팅 — 공격 징후를 실시간으로 탐지합니다.

노드월렛의 각 서비스는 보안 관련 메트릭을 **Prometheus 형식**으로 노출하고, **Grafana**에서 통합 대시보드를 제공합니다.
임계값 초과 시 알림이 PagerDuty · Slack · 이메일로 라우팅됩니다.

## 관측 파이프라인

```mermaid actions=false theme={null}
graph LR
    classDef service fill:#F5F5F5,stroke:#BDBDBD,color:#212121

    SVCS["노드월렛 서비스들"]:::service
    P["Prometheus"]:::service
    G["Grafana"]:::service
    A["Alertmanager"]:::service
    ON["On-Call"]:::service

    SVCS -->|"메트릭 노출"| P
    P --> G
    P --> A
    A -->|"PagerDuty · Slack"| ON
```

## 보안 관측 포인트

| 메트릭 유형 | 탐지 대상 |
| - | - |
| API 키 서명 검증 실패율 | 위조 요청 · 시간 동기화 문제 |
| 정책 거부율 (승인자) | 이상 거래 · 정책 오작동 |
| 서명 요청 대비 성공률 | 엔클레이브 이상 · HSM 연결 문제 |
| 잔액 검증 실패 | 원장 무결성 의심 |
| 트랜잭션 제출 실패율 | 체인 혼잡 · 키 로테이션 문제 |
| 감사 로그 해시 체인 이탈 | 변조 의심 |

> [!NOTE]
>
> 알림 임계값 · PagerDuty · Slack 라우팅 · 대시보드 템플릿은 고객사 운영 정책에 맞춰 설계됩니다. 도입 시 노드인프라 팀과 협의하세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.