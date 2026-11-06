> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 빠른 시작

> 노드월렛 개발 환경 배포 및 SDK 연동

## 빠른 시작 (개발 환경)

개발 스택은 저장소의 `services/compose.dev.yml` 에서 서비스별 이미지를 직접 빌드해 띄웁니다. 사전 빌드된 단일 이미지는 없습니다.

```bash theme={null}
# 1. 백엔드 스택 기동 (이미지 빌드 포함)
just devmode-up

# 2. 테넌트 생성, 콘솔 기동, SDK 샘플 실행
just devmode-create-tenant
just devmode-up-console
just devmode-hello

# 3. 확인
curl -sf http://localhost:8090/health && echo "OK"
```

기동 시 compose 가 PostgreSQL 초기화와 스키마 마이그레이션을 먼저 끝내고, 각 서비스와 솔라나 테스트 밸리데이터 컨테이너를 순서대로 올립니다.

### 서비스 구성

| 서비스 | 포트 | 역할 |
| - | - | - |
| Coordinator | 8090 | 클라이언트 API 진입점, 비즈니스 로직, 복식부기 (Ed25519 서명 검증) |
| Executor | 8085 | SGX 게이트 호스트 + 실행 HSM 서명 클라이언트 (Dev: MockEnclave + SoftHSM2) |
| Approver | 8088 | 정책 엔진, HSM 공동서명 |
| Chain-Relay | 8087 | 솔라나 체인 폴링, 입금 감지, TX 브로드캐스트 |
| Deposit-Ingest | 8086 | 감지된 입금 DB 기록 |
| Verifier | 8082 | SGX 증명 검증, 해시 체인 검증 |
| PostgreSQL | 5432 | 5개 DB (ledgerdb, auditdb, walletdb, chaindb, approverdb) |
| Solana 밸리데이터 | 8899 | 로컬 테스트 밸리데이터 |


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.