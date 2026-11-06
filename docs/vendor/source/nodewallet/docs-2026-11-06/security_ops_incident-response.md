> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 사고 대응

> 탐지 · 즉시 차단 · 원인 분석 · 복구 · 사후 보고.

노드월렛은 보안 사고 발생 시 **단계적 대응**을 수행합니다.
각 단계는 자동화된 차단 수단과 수동 대응 절차를 결합하며, 규제 당국 보고 요건도 포함합니다.

## 5단계 플레이북

| 단계 | 목적 |
| - | - |
| **1. 탐지** | 모니터링 경고 · 외부 제보 · 내부 감사 |
| **2. 즉시 차단** | 승인자 `global_halt` 발동 → 영향 영역 거래 정지 |
| **3. 원인 분석** | 감사 로그 · 서명 기록 · 네트워크 로그 교차 검증 |
| **4. 복구** | 키 로테이션 · 정책 갱신 · 시스템 재검증 |
| **5. 사후 보고** | 규제 당국 · 고객사 내부 · 외부 감사인 |

## 즉시 차단 수단

* **`global_halt` 규칙** — 승인자에서 전체 또는 특정 토큰 출금 즉시 차단 → [승인자](https://docs.nodeinfra.com/compliance.md)
* **키 폐기 + 긴급 로테이션** — 탈취 의심 키 즉시 폐기 → [키 로테이션](https://docs.nodeinfra.com/security/keys/rotation.md)
* **서비스 격리** — 침해 의심 서비스를 내부망에서 분리

## 규제 보고 대응

* **가상자산 이용자 보호법** — 사고 발생 시 금감원에 지체 없이 보고
* **전자금융거래법** — 금융 IT 사고 보고 의무
* **개인정보 보호법** — 개인정보 관련 사고 72시간 내 보고

> [!NOTE]
>
> 세부 플레이북 · 에스컬레이션 경로 · 규제 보고 템플릿은 고객사의 조직 구조와 규제 환경에 맞춰 설계됩니다. 도입 시 노드인프라 팀에 문의해주세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.