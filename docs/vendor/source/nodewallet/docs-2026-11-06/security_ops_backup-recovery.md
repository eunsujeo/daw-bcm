> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 백업 및 복구

> 원장 · 서명 키 · 설정 — 서로 다른 경로로 분리 백업합니다.

노드월렛의 백업은 **분리된 4개 경로**로 운영됩니다.
원장 데이터 · 서명 키 · 엔클레이브 시드 봉투 · 시스템 설정이 각각 다른 매체와 보관소에 백업되며, 한 경로가 유실되어도 나머지로 복구할 수 있습니다.

## 4경로 분리 원칙

* **원장 백업** — EnterpriseDB 논리 백업(`pg_dump`) + Point-In-Time Recovery(WAL 아카이빙), 암호화 후 원격 보관
* **서명 키 백업** — `개시 키` · `승인 키` · `실행 키`는 모두 비추출(`CKA_EXTRACTABLE=false`)이므로 **HSM 하드웨어 간 직접 복제**로 백업합니다. Thales Luna Backup HSM 또는 Utimaco 클러스터 키 복제를 사용하며, 키는 어느 단계에서도 HSM 경계를 벗어나지 않습니다. → [HSM 가용성과 백업](https://docs.nodeinfra.com/security/keys/hsm.md#가용성과-백업)
* **엔클레이브 시드 봉투 백업** — RSA-OAEP 래핑된 엔클레이브 마스터 시드 봉투(게이트 자신의 증명 · 체크포인트 · 앵커 키용), 물리 보관소 격납 → [프로비저닝 세레머니](https://docs.nodeinfra.com/security/keys/provisioning-ceremony.md)
* **설정 백업** — 서비스 설정 · TLS 인증서 · 정책 규칙 스냅샷

> [!NOTE]
>
> 서명 키가 파일 형태의 봉투로 존재하지 않으므로, 백업 매체 탈취나 봉투 유출로 인한 키 유출 경로가 구조적으로 존재하지 않습니다. 대신 **HSM 네이티브 백업 구성은 필수**이며, 도입 시점에 파티션 구조와 함께 설계합니다.

## 복구 시나리오 유형

* **부분 장애 복구** — 단일 서비스 재기동(systemd)으로 복구
* **DB 복구** — PITR로 장애 시점 직전까지 복구, 원장 해시 체인 무결성 검증
* **HSM 장애 복구** — HA 그룹의 잔여 멤버가 서명을 계속 처리하고, 교체 장비는 백업 HSM에서 키를 복제해 그룹에 재합류
* **전체 복구 (DR)** — DR 사이트에서 원장 · 설정 · 엔클레이브 시드 봉투 복원 + HA 그룹 원격 멤버로 서명 재개

> [!NOTE]
>
> RTO / RPO · DR 사이트 구성 · 백업 주기 · 복구 리허설 절차는 고객사의 업무 연속성 계획(BCP)과 규제 요구사항에 맞춰 설계됩니다. 도입 시 노드인프라 팀에 문의해주세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.