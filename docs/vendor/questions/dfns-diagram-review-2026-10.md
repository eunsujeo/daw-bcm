# 기록 — Dfns 구성도 검토 회신 (2026-10-01)

> 우리가 보낸 구성도 검토 요청([send/dfns-diagram-review-2026-09-30.md](send/dfns-diagram-review-2026-09-30.md))에 대한 Dfns 담당자의 Slack 회신 요약이다. Slack 원문은 저장소에 두지 않는다. 회신은 서면 회신(Response v1.0), Offline Signer 소개서, 이 채널의 다른 담당자 답변을 근거로 들었다.
> 근거(2026-10-01 등록): A행 DFNS-ANS-17(Offline Signer 동작은 소개서 원문 DFNS-OFFLINE-01), B1~B3 DFNS-ANS-18, C행 DFNS-ANS-19, B4의 업그레이드 답 DFNS-ANS-20. 등록 claim의 범위 밖 내용은 이 기록을 확정 근거로 쓰지 않는다.

## 회신 요지

회신은 "대부분 우리 설계와 맞다"고 하고, 아래를 고치라고 했다. 맞게 그렸다고 한 것: 계정, 리전, VPC, Istio가 있는 EKS, Aurora, MSK, ElastiCache, Route 53, ACM, SSM bastion, delivery relay가 있는 MPC signer, L1~L4 대응.

### A. 서명 방식 (두 구성도)

| # | 정정 | 지금 구성도 | 관련 근거 |
|---|---|---|---|
| A1 | MPC와 HSM은 둘 중 하나가 아니다. 한 배포에서 함께 돌 수 있다 | "또는 HSM 경로" — 둘 중 하나로 읽힘 | 개요 p.08은 "two options"로만 설명 · DFNS-ANS-17 |
| A2 | Nitro Enclave와 validation gate는 서로 다른 선택 항목이다. Nitro: signer 5개가 각각 Nitro 지원 EC2의 enclave에서 돌고 AWS-Native 비밀 백엔드가 필요하다(서면 회신 1.2). validation gate: 우리가 운영하는 HTTPS 서비스로, 서명·키 export 요청마다 승인·거절한다(서면 회신 2.2) | 한 줄에 함께 적음 | DFNS-ANS-08(Nitro), DFNS-ANS-04(gate)와 같은 내용 · DFNS-ANS-17. gate의 키 export 검사는 MPC 경로에 한정된다 — 서명 전, MPC 경로에서는 키 export 전에도 실행(서면 회신 p.05 2.2, DFNS-ANS-04) |
| A3 | Offline Signer를 서명 방식으로 추가한다. AWS 계정 밖에 있고 네트워크 경로가 없다. 운영자가 거버넌스 승인된 batch를 SD 카드로 오프라인 서명 장치에 옮기고, 서명된 응답은 API로 올린다(Offline Signer 소개서) | 없음 | [Offline Signer 소개서](../source/dfns/DFNS-Offline-Signer-Factsheet-v2.1.md) DFNS-OFFLINE-01(운영자가 SD 카드로 가져온 응답을 온라인에서 API로 올림 — 소개서 p.04 포함) · 계정 밖·네트워크 경로 없음은 DFNS-ANS-17 |

### B. 배포 절차도

| # | 정정 | 지금 구성도 | 개요 문서와의 관계 |
|---|---|---|---|
| B1 | 04와 05를 바꾼다. L2 설치에 사설 클러스터 엔드포인트가 필요해서, 접속 경로(PAUSE 2)가 L2 설치 전에 되어 있어야 한다 | 04 플랫폼 설치 → 05 접속 경로 | **충돌** — 개요 p.12는 04 L2 apply → 05 Connectivity 순서 · 회신 채택 DFNS-ANS-18 |
| B2 | 06은 Vault 백엔드 전용이다. AWS-Native에는 06이 없고, 대신하는 단계도 없다 | "AWS-Native 절차는 계약 뒤 runbook으로 확인" | 개요 p.12는 Vault 절차만 설명 · DFNS-ANS-18 |
| B3 | 08에서 값이 빠져도 다음 단계가 막히지 않는다. 서비스는 자리표시 값으로 시작하고, 각 연동은 값을 넣을 때까지 꺼져 있다. 예외는 API key가 들어간 RPC URL로, 먼저 비밀 저장소에 있어야 한다. OIDC는 이 단계가 아니라 배포 뒤 대시보드의 조직 설정으로 켠다 | "없으면 다음 단계가 멈춘다", 08에 OIDC 포함 | **충돌** — 개요 p.13은 "the next stage refuses to plan until required entries exist", OIDC client configuration을 08에 포함 · 회신 채택 DFNS-ANS-18 |
| B4 | 업그레이드: 이 채널의 다른 담당자가 확인 중 4가지 중 3가지(웹훅, 처리 중 전송, DB 구조 변경)에 답했다. 남은 것은 오프라인 묶음 전달(DQ-34)뿐이다 | 확인 중 4가지 | DQ-30 후속 답 — 2026-10-01 받아 [onprem.md](onprem.md) DQ-30 "후속 회신"에 기록 · DFNS-ANS-20 |

### C. 인프라 구성도 (C1~C6 근거: DFNS-ANS-19)

| # | 정정 | 지금 구성도 |
|---|---|---|
| C1 | 비밀 저장소가 AWS-Native만 있다. 배포 06단계와 맞도록 대안으로 Vault(EKS 안)를 넣는다 | AWS-Native만 |
| C2 | HSM 경로: driver가 연결하는 로드 밸런서를 넣는다. Istio ingress NLB와 별도인 전용 NLB이고 TLS passthrough다. driver의 egress IP로 제한할 수 있다 | 없음 |
| C3 | governance engine은 서명 영역 안에 있지 않다. proxy가 API 서비스 옆에서 돌고, engine 서버는 클러스터 안이나 HSM 옆에서 돈다. amd64 노드와 자체 로드 밸런서가 필요하다 | 서명 영역 안에 한 줄 |
| C4 | 흐름 1: TLS는 NLB에서 끝난다. NLB에서 Istio gateway까지는 사설 서브넷 안의 평문 HTTP다. mTLS는 메시 안 서비스 사이 통신에 쓰인다. NLB는 기본이 인터넷 공개(internet-facing)이고 internal로 바꿀 수 있다 | "BCM → NLB → 클러스터 입구 (HTTPS)" |
| C5 | Egress: NAT gateway를 넣는다. 기본은 NAT gateway 하나를 3개 AZ가 함께 쓴다. VPC 밖으로 나가는 통신이 모두 여기를 지난다 — 메일, registry pull, AWS API 호출(VPC endpoint를 켜지 않으면), 노드가 VPC 밖이면 RPC | 없음 |
| C6 | 관측: 서비스는 trace와 metric을 OTLP로 우리 수집기에 보낸다. 로그는 컨테이너 stdout으로 나가고 우리 로그 에이전트가 모은다 | "로그·트레이스(OTLP) 받기" |

## 구성도 반영 (2026-10-01)

두 구성도(한글·영문)와 Confluence용 PNG에 A1~A3·B1~B4·C1~C6을 반영했다. 배포 절차도: 04·05 교체, 06 Vault 전용, 08 문구, 업그레이드 칸을 DQ-30 회신으로 바꾸고 남은 것은 DQ-34만. 인프라 구성도: HSM 경로를 MPC와 병행으로, Nitro·validation gate 분리, Offline Signer 추가(계정 밖), Vault 대안, HSM 전용 NLB, governance engine을 서명 영역 밖 플랫폼 서비스로, NLB TLS 종료, NAT gateway, 관측 신호별 경로.

## 우리 문의에 미치는 영향

- DQ-30 후속(업그레이드 전환 중 동작, DFNS-ANS-20): 다른 담당자의 답을 받아 [onprem.md](onprem.md) DQ-30에 기록했다(웹훅 at-least-once·event id로 중복 거르기, 전송 단계 저장·멱등·이중 브로드캐스트 없음, migration expand/contract·관문 단계). 남은 것은 DQ-34(오프라인 묶음 전달)뿐이다.
- DQ-26(governance engine 도입 영향): C3의 배치(proxy·engine 서버·amd64·자체 LB)가 일부 답이다.
- DQ-35(예산 규모): C2·C3·C5가 비용 항목을 늘린다(전용 NLB, governance engine용 amd64 노드·LB, NAT gateway).
- 망 구성: C4(NLB 기본 internet-facing), C5(외부 통신이 모두 NAT를 지남)는 경영망·운영망 정책 확인 대상이다.
