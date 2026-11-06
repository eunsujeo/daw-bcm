> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 아키텍처

> 노드월렛 배포 구조와 SDK 연동 방식

## 노드월렛과 SDK의 관계

```mermaid actions=false theme={null}
graph LR
    FE["프론트엔드"]
    BE["금융기관 스테이블코인 백엔드<br/>(스프링 + 노드월렛 SDK)"]
    NW["노드월렛 서버<br/>(Docker)"]
    SOL["블록체인"]
    FE -->|"REST API"| BE
    BE -->|"자동 Ed25519 서명"| NW
    NW --> SOL
```

* **고객 서비스**: 스프링 애플리케이션에 SDK를 의존성으로 추가
* **노드월렛 서버**: 노드인프라가 제공하는 Docker 이미지. 고객 IDC에 설치하여 운영
* **SDK → 서버 통신**: 모든 API 요청에 Ed25519 서명이 자동 첨부됨

## 배포 순서

1. **노드월렛 서버 배포** — Docker 이미지 실행 ([개발 환경 상세](https://docs.nodeinfra.com/dev/deploy/dev/details.md))
2. **SDK 연동** — 프로젝트에 SDK 추가 ([자바 SDK](https://docs.nodeinfra.com/dev/sdk/installation.md), [스프링 연동](https://docs.nodeinfra.com/dev/spring/setup.md))
3. **운영자 등록** — Ed25519 키페어 생성 및 등록 ([데모 데이터](https://docs.nodeinfra.com/dev/deploy/dev/seed-data.md))

## 개발 환경 vs 운영 환경

| 항목 | 개발 환경 | 운영 환경 |
| - | - | - |
| Docker 이미지 | `nodeinfra:dev` | 별도 제공 |
| SGX | MockEnclave | 하드웨어 SGX 필수 |
| HSM | SoftHSM2 | Thales Luna / Utimaco |
| 출금 승인 | 자동 (정책 우회) | 수동 (기본 거부) |
| 솔라나 | 로컬 테스트 밸리데이터 | 메인넷/데브넷 RPC |
| 설치 주체 | 개발자 self-service | [노드인프라 팀 지원](https://docs.nodeinfra.com/dev/deploy/ops/production.md) |


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.