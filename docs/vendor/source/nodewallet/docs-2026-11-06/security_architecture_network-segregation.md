> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 망분리 구조

> 외부망 · DMZ · 내부망을 물리·논리적으로 분리합니다. 국내 금융 망분리 규정에 맞춘 배치.

노드월렛은 국내 금융기관의 **망분리 규정**에 맞춰 세 구역으로 나뉘어 배치됩니다.
외부 트래픽은 DMZ까지만 도달하고, 핵심 비즈니스 로직과 서명 서비스는 내부망에만 존재합니다.
내부망에서 외부망으로의 직접 통신은 허용되지 않으며, 체인 통신은 오직 DMZ의 Chain Relay를 경유합니다.

## 포트 목록

| 서비스 | 포트 | 구역 | 용도 |
| - | - | - | - |
| Coordinator | `8084` | DMZ | 외부 API (Spring SDK 인입) |
| Chain Relay | `8087` | DMZ | Solana RPC · 입금 탐지 · 트랜잭션 제출 |
| Coordinator | `8090` | 내부망 | 내부 원장 · 정책 집행 |
| Approver | `8091` | 내부망 | 정책 엔진 · 공동 서명 |
| Executor | `8080` | 내부망 | 실행 단계 — SGX 게이트 인가 + 실행 HSM PKCS#11 서명 호출 |
| Verifier | `8082` | 내부망 | DCAP 원격 증명 검증 |

## 방화벽 규칙 예시

| 방향 | 허용 포트 | 프로토콜 | 비고 |
| - | - | - | - |
| 외부망 → DMZ | `443` | TLS 1.3 | 외부 API만 |
| DMZ → 내부망 | `8090`, `8091` | mTLS | 특정 서비스 포트만 |
| 내부망 → DMZ | `8087` | mTLS | Chain Relay를 경유하는 체인 제출만 |
| 내부망 → 외부망 | — | — | **직접 통신 금지** |
| DMZ → 외부망 | Solana RPC | HTTPS | Chain Relay 전용 |

## 규제 대응

* **전자금융감독규정 제17조 (내부통신망 분리)** — 외부망과 내부망 물리 분리
* **가상자산 이용자 보호법** — 핫월렛 운영 환경의 망 격리 요건
* **전자금융사업자 감독규정 (접근 통제)** — 구역 간 최소 권한 통신


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.