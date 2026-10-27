# 기록 — Dfns 구성도 재검수 회신 (2026-10-02)

> 우리가 보낸 재검수 요청([send/dfns-diagram-rereview-2026-10-01.md](send/dfns-diagram-rereview-2026-10-01.md), 2026-10-01 보냄)에 대한 Dfns 담당자의 Slack 회신 요약이다. Slack 원문은 저장소에 두지 않는다. 회신은 서면 회신(Response v1.0)의 1.2·1.5와 Offline Signer 소개서를 근거로 든다.
> 근거(2026-10-02 등록, 사용자 승인): A행 DFNS-ANS-22, B행 DFNS-ANS-23, C1 DFNS-ANS-24, K1~K4 DFNS-ANS-25. 등록 claim의 범위 밖 내용은 이 기록을 확정 근거로 쓰지 않는다.

## 회신 요지

회신은 세 구성도가 아래 항목을 빼면 Dfns 설계와 맞는다고 했다. 고칠 곳은 6건이고, 끝에 Keyshares DB 스펙 답이 있다.

### A. 인프라 구성도

| # | 회신 내용 | 지금 구성도 |
|---|---|---|
| A1 | 흐름 5(거래 브로드캐스트)는 서명 영역이 아니라 플랫폼 서비스(blockchain integrations)에서 시작한다. signer는 서명만 플랫폼에 돌려주고, 우리 노드나 체인에 연결하지 않는다. | 흐름 5 화살표가 서명 영역에서 자체 노드로 간다 |
| A2 | validation gate는 서명 상세 그림처럼 서명 영역 밖에 그린다. signer와 HSM driver가 gate를 부른다. | 서명 영역 안의 한 줄 라벨 |
| A3 | HSM 경로는 단독으로도 쓸 수 있다. "MPC와 병행"보다 "단독 또는 MPC와 병행"이 정확하다. | "HSM 경로 (MPC와 병행)" |

### B. 배포 절차도

| # | 회신 내용 | 지금 구성도 |
|---|---|---|
| B1 | Nitro 선택 시 필요한 AWS 자원을 02단계의 AWS-Native처럼 넣는다 — signer 5개용 Nitro 지원 EC2 호스트, PCR8 증명에 묶인 KMS 키, Secrets Manager 항목(서면 회신 1.2). | Nitro 자원 없음 |
| B2 | Offline Signer는 이 11단계로 설치하지 않는다. Dfns와 함께하는 별도의 genesis ceremony(고객 참관)로 시작한다(소개서). 별도 트랙으로 그린다. | 배포 절차도에 Offline Signer 없음 |

소개서 원문: "The genesis ceremony, clone ceremony, and recovery ceremony — facilitated by Dfns, witnessed by your team."(p.08) · "Key ceremonies | Joint | Dfns facilitates genesis, clone and recovery ceremonies; your team witnesses them."(p.08)

### C. 서명 영역 상세

| # | 회신 내용 | 지금 구성도 |
|---|---|---|
| C1 | signer마다 자기 키가 어디 있는지 그린다. signer는 Keyshares DB에 쓰는 자기 데이터를 자기 키로 암호화하고, 그 키는 비밀 저장소(Secrets Manager, Baseline이면 Vault)에 있다. Nitro를 쓰면 PCR8 증명에 묶인 KMS 키가 그 키를 봉인한다(지금 그림대로). 복구에는 DB와 이 키들이 함께 필요하다(서면 회신 1.5). | signer 키 위치 없음 |

### Keyshares DB 스펙

| # | 회신 내용 |
|---|---|
| K1 | PostgreSQL이다. MPC signer 클러스터 하나에 DB 하나다. |
| K2 | signer마다 자기 DB 사용자로 접속한다. Row-level security로 각 signer는 자기 행만 볼 수 있다. |
| K3 | 키 조각, 키 메타데이터(공개 키, curve, threshold), presignature, 프로비저닝 상태를 담는다. signer가 키 조각·presignature·상태를 암호화한 뒤 쓴다. 메타데이터는 암호화하지 않는다. |
| K4 | S3 백업(선택): 암호화된 키 조각의 사본, 우리가 가진 백업 공개키로 암호화한 키 조각, 또는 둘 다. |
| K5 | 규모나 PostgreSQL 버전 같은 다른 스펙이 필요하면 무엇인지 알려 달라고 했다. |

## 우리 기록에 미치는 영향

- 서명 상세의 Keyshares DB와 서면 회신의 "signer database": C1이 signer DB와 그 키를 Keyshares DB 맥락에서 설명한다. 같은 것이라고 명시하지는 않았다.
- DQ-35(예산 규모 — 일부 문의(대략 규모 2026-10-02 보냄), 상세·버전 미문의): 예산용 대략 규모(Keyshares DB PostgreSQL, 참조 배포의 EKS 노드·MSK·Aurora·ElastiCache)를 [send/dfns-followup-2026-10-02-gate.md](send/dfns-followup-2026-10-02-gate.md) 2번으로 물었다(2026-10-02 보냄). PostgreSQL 버전은 묻지 않았다.
  - (역사 메모) 처음 기록: "K5에 따라 Keyshares DB 규모·버전은 필요할 때 묻는다. 지금은 묻지 않는다." — 2026-10-02 사용자 결정으로 대략 규모를 먼저 묻는 것으로 바꿨다.
- 구성도 반영(2026-10-02): 근거 등록(DFNS-ANS-22·DFNS-ANS-23·DFNS-ANS-24·DFNS-ANS-25) 뒤 세 구성도 한·영과 Confluence PNG·표에 반영했다.
  - 인프라: 흐름 5를 blockchain integrations에서 자체 노드로(A1), validation gate를 서명 영역 밖 칸으로(A2), HSM 경로 "단독 또는 MPC와 병행"(A3), Keyshares DB에 PostgreSQL과 스펙(K1~K3).
  - 배포: 02단계에 Nitro 자원(B1), Offline Signer 별도 트랙 칸과 표 행(B2).
  - 서명 상세: signer 키 칸(C1), Keyshares DB 스펙(K1~K4), gate를 signer와 HSM driver가 부름(A2), HSM 경로 단독 가능(A3).
