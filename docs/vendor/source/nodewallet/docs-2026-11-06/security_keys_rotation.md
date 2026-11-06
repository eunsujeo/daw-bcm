> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 키 로테이션

> 무중단 키 교체 — 이전 키와 신규 키가 병행 기간을 거칩니다.

운영 중인 키를 새 키로 교체할 때, 노드월렛은 병행 기간(parallel window)을 두어 서비스 중단 없이 전환합니다.
병행 기간 동안 시스템은 이전 키와 신규 키 양쪽 서명을 모두 유효하게 처리하며, 전환이 완료되면 이전 키는 폐기됩니다.

## 로테이션 유형

* **정기 로테이션** — 조직 정책에 따른 주기적 교체 (운영자 키 · 정책 키 등)
* **긴급 로테이션** — 탈취 의심 시 병행 기간 없이 즉시 교체 + 이전 키 즉시 폐기

## 로테이션 개시

운영자 서명 키의 로테이션은 보안 콘솔의 계정 관리 절차(`security` 역할, WebAuthn 인증)로
개시합니다 — 신규 키 등록 후 병행 기간 내에 SDK의 서명 키를 신규 키로 업데이트하고,
이전 키를 폐기합니다. 실행 키는 로테이션 대신 **주소 단위 재발급**(신규 HSM 키 생성 +
이전 키 폐기)으로 처리합니다.

> [!NOTE]
>
> 키별 로테이션 주기 · 병행 기간 · 긴급 로테이션 플레이북은 고객사의 운영 정책과 규제 요구사항에 따라 수립됩니다. 도입 시 노드인프라 팀에 문의해주세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.