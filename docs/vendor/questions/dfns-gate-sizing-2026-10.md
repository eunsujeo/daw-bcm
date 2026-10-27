# 기록 — Dfns 회신: validation gate 배치·참조 배포 대략 규모 (2026-10-06)

> 우리가 보낸 답글([send/dfns-followup-2026-10-02-gate.md](send/dfns-followup-2026-10-02-gate.md), 2026-10-02 보냄)에 대한 Dfns 담당자의 Slack 회신 요약이다. 사용자가 전달했다(2026-10-06). Slack 원문은 저장소에 두지 않는다.
> 근거: DFNS-ANS-27(G행)·DFNS-ANS-28(S행) 등록 완료(2026-10-06, 사용자 승인).
> (역사 메모) 처음 기록: "근거 ID는 아직 없다(등록안은 구현 세션에 제안 중). 등록 전에는 이 기록을 그림·설계의 확정 근거로 쓰지 않는다."

## 구성도

- 회신은 고친 구성도 세 장(인프라·서명 영역 상세·배포)에 감사 인사로 시작하고, 더 고칠 곳은 적지 않았다. 사용자는 구성도가 통과된 것으로 정리했다(2026-10-06).

## 1. validation gate 배치

| # | 회신 내용 |
|---|---|
| G1 | gate를 어디서 실행할지는 고객이 정한다. signer(HSM 경로에서는 hsm-driver)가 고객이 설정한 URL로 HTTPS 호출한다. |
| G2 | signer와 driver가 실행되는 곳에서 닿을 수 있어야 한다. 그림처럼 서명 영역 밖에 두는 것이 올바른 기본이다. |
| G3 | gate는 서명 경로 안에 있다. 모든 서명(과 모든 MPC 키 내보내기)이 gate를 기다리고, 200이 아닌 응답은 요청을 거부한다. gate 지연은 서명마다 더해지고, gate가 멈추면 서명도 멈춘다. 같은 region·VPC에서 replica 2개 이상으로 운영하기를 권한다. |
| G4 | 인증: 고객 CA로 TLS 또는 mTLS, 그리고 선택으로 공유 비밀값(signer가 요청 본문에 서명하는 데 씀)을 두어 gate가 요청이 고객 signer에서 왔는지 확인할 수 있다. |
| G5 | Nitro: enclave는 시작할 때 정한 목적지에만 연결할 수 있다. 그래서 gate 호스트는 signer 시작 전에 설정해야 하고, 나중에 gate를 옮기면 signer를 재시작해야 한다. |

## 2. 참조 배포 대략 규모 (기본값, 모두 조정 가능)

| # | 회신 내용 |
|---|---|
| S1 | EKS 앱 계층: m7g.large(2 vCPU / 8 GiB, Graviton) 8대, on-demand, 2~10대로 확장 |
| S2 | MPC 서명 계층: signer 5개(각 요청 약 1 vCPU / 256 MiB)와 relay. m7g.large 노드 약 3대를 더 잡는다. |
| S3 | Nitro 선택: S2 대신 enclave를 켠 m6g.xlarge 노드 5대 |
| S4 | HSM 선택: hsm-driver와 governance engine용 amd64 노드 그룹 |
| S5 | Aurora PostgreSQL 16: 기본은 공유 클러스터 하나, 인스턴스 2개(writer + reader), 각각 Serverless v2 0.5~16 ACU. 모든 서비스 DB와 Keyshares DB를 함께 담는다. |
| S6 | MSK: kafka.m7g.large 3대(AZ마다 1대), 브로커당 저장소 100 GB, 1,000 GB까지 자동 확장 |
| S7 | ElastiCache: Serverless, 데이터 1 GB·1,000 ECPU/s 상한 |
| S8 | 기타: t4g.small SSM bastion, NAT gateway, NLB, Secrets Manager, KMS |
| S9 | 대략 수치다. 실제 사용량은 주로 거래량과 운영하는 지갑 수에 달려 있다. |

## 우리 기록에 미치는 영향

- 인프라·서명 상세 그림의 validation gate 칸: 배치는 고객이 정한다(G1). "배치는 고객이 정함"을 넣었다(2026-10-06 사용자 승인). 툴팁·표에는 G1~G5 조건을 DFNS-ANS-27로 적었다.
- Keyshares DB: 별도 DB 서버가 아니라 기본은 서비스 DB와 같은 Aurora 클러스터에 있다(S5). 재검수 회신 K1("MPC signer 클러스터 하나에 DB 하나")과 함께 읽는다. 같은 DB가 아니라 같은 클러스터다.
- DQ-35(예산 규모): 대략 규모는 이 회신으로 받았다. 부하 기준 수치·월 비용·개발 환경 최소 구성·HSM 장비 사양은 묻지 않았고 회신에도 없다(S9는 사용량이 거래량과 지갑 수에 달려 있다고만 한다).
- 그림 반영(2026-10-06): S1~S8은 인프라 그림의 "참조 배포 기본 규모" 표 한 곳에 "기본값·모두 조정 가능, 실제 사용량은 거래량과 지갑 수에 따름"과 함께 적었다(DFNS-ANS-28). 이 표는 "구성 요소 역할" 표 위에 두고 Confluence 표에도 옮겼다. 툴팁에는 규모 수치를 쓰지 않는다(2026-10-06 사용자 결정). Keyshares DB 툴팁에는 기본 구성에서 별도 DB로 서비스 DB들과 같은 Aurora 클러스터에 올라간다고 적었다. 서명 상세 각주는 규모를 인프라 그림의 표로 안내한다.
  - (역사 메모) 처음에는 S1~S8을 세 그림의 툴팁·표에 적고 인프라 그림 맨 아래에 규모 표를 따로 두었다.
- 개요 문서 p.15의 "on-demand vCPU 약 32개"와 S1·S2를 더한 값(m7g.large 8대 + 약 3대, 약 22 vCPU)이 어떻게 맞는지는 회신에 없다.
