> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 키 프로비저닝 세레머니

> 실행 파티션 활성화와 엔클레이브 시드 주입은 M-of-N 분할과 증인 서명을 요구하는 공식 세레머니로 진행됩니다.

노드월렛의 키 세레머니(ceremony)는 **두 개의 서로 다른 대상**을 다룹니다.

* **실행 파티션 활성화** — 자금을 움직이는 `실행 키`가 담길 HSM 파티션을 M-of-N 쿼럼으로 활성화합니다. 개별 실행 키는 이후 지갑 주소가 생성될 때마다 파티션 안에서 자동 생성되며, **세레머니로 반출되거나 봉투에 담기지 않습니다**(`CKA_EXTRACTABLE=false`).
* **엔클레이브 시드 주입** — SGX 게이트 자신의 증명 · 체크포인트 · 앵커 키를 파생할 마스터 시드를 HSM 내부에서 생성해 RSA-OAEP 래핑으로 엔클레이브에 주입 · 실링합니다. 이 시드는 자금 서명에 쓰이지 않습니다.

실행 파티션은 운영 중 **매 체인 서명마다** 필요하므로, 벤더 HA 그룹으로 상시 가용성을 확보합니다. → [HSM 가용성과 백업](https://docs.nodeinfra.com/security/keys/hsm.md#가용성과-백업)

단일 운영자가 키를 단독 제어하지 못하도록 **M-of-N 분할**을 적용하며, 모든 단계는 증인 서명과 영상으로 기록됩니다.
세레머니 문서 자체가 외부 감사의 핵심 증거물이 됩니다.

## 기본 원칙

* **단독 권한 방지** — M-of-N 분할로 단일 참여자가 파티션을 활성화하거나 엔클레이브 시드를 복원할 수 없도록 설계
* **증인 입회** — 모든 분할 · 봉인 · 주입 단계에 복수 증인이 서명
* **물리 분리 보관** — 분할 봉투는 서로 다른 물리 보관소에 격납 (화재 · 재해 대비)
* **전 과정 기록** — 영상 · 문서 · HSM 로그를 교차 검증 가능하도록 보존

## 세레머니 참여자

| 역할 | 책임 |
| - | - |
| 보안 책임자 | 세레머니 주관 · HSM 명령 실행 |
| 증인 | 분할 봉투 수령 및 보관 |
| 감사 책임자 | 절차 적법성 검증 |
| 기록 담당자 | 영상 · 문서 기록 |

> [!NOTE]
>
> 세레머니의 구체적 절차 · M-of-N 임계값 · 봉투 보관 정책은 고객사의 조직 구조와 규제 요구사항에 맞춰 설계됩니다. 도입 시 노드인프라 팀에 문의해주세요.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.