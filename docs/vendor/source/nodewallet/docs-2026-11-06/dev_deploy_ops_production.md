> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 운영 환경 배포

> 운영 환경 배포는 노드인프라 팀의 지원이 필요합니다

운영 환경 배포에는 다음 항목에 대한 전문 지원이 필요합니다:

* **망분리 네트워크 설계** — 전자금융감독규정 제17조 대응
* **HSM 프로비저닝** — Thales Luna / Utimaco 설치 및 키 생성
* **SGX 게이트 배포** — DCAP attestation, 엔클레이브 시드 실링
* **실행 파티션 프로비저닝** — 실행 HSM 파티션 활성화, `EXECUTION_HSM_*` 설정, HA 그룹 · 백업 HSM 토폴로지 구성
* **데이터베이스 분리** — 서비스별 독립 인스턴스 및 자격증명
* **보안 설정** — 컨테이너 권한 최소화, 방화벽 규칙
* **모니터링** — Prometheus, 알림 규칙, 로그 관리


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.