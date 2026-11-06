> ## Documentation Index
> Fetch the complete documentation index at: https://docs.nodeinfra.com/llms.txt
> Use this file to discover all available pages before exploring further.

# 환경변수 레퍼런스

> 서비스별 전체 환경변수 목록 및 기본값

## Coordinator

| 변수 | 필수 | 기본값 | 설명 |
| - | - | - | - |
| `DATABASE_URL` | O | - | ledgerdb PostgreSQL 연결 문자열 |
| `CHAINDB_URL` | - | - | chaindb 연결. 설정 시 입금 백그라운드 프로세서 활성화 |
| `EXECUTOR_URL` | - | `http://localhost:8085` | Executor 엔드포인트 |
| `APPROVER_URL` | - | `http://localhost:8088` | Approver 엔드포인트 |
| `CHAIN_RELAY_URL` | - | `http://localhost:8087` | Chain-Relay 엔드포인트 |
| `SOLANA_RPC_URL` | - | `http://localhost:8899` | 솔라나 RPC (SPL 토큰 메타데이터 조회) |
| `ADMIN_KEYS` | - | - | 부트스트랩 운영자. JSON `{"이름":"공개키"}`. DB 운영자 존재 시 무시 |
| `KEY_PREFIX_SECRET` | - | - | 운영자 키 프리픽스 HMAC 시크릿 |
| `PORT` | - | `8090` | 리슨 포트 |
| `RUST_LOG` | - | `info` | 로깅 레벨 |

입금 폴링 간격은 환경변수가 아니라 `PUT /v1/admin/infra-config/deposit_poll_interval_secs` 로 설정합니다 (DB `infra_config` 행이 원본, 기본값 5초).

## Executor

| 변수 | 필수 | 기본값 | 설명 |
| - | - | - | - |
| `DATABASE_URL` | O | - | auditdb PostgreSQL 연결 문자열 |
| `WALLET_DATABASE_URL` | O | - | walletdb PostgreSQL 연결 문자열 |
| `EXECUTOR_ENCLAVE_PATH` | - | - | SGX 엔클레이브 바이너리 경로 (`.sgxs`) |
| `SEALED_KEY_PATH` | - | - | 실링된 엔클레이브 시드 블롭 경로 (게이트 자신의 키) |
| `DEV_MODE` | - | `false` | `true` 설정 시 MockEnclave 사용 (SGX 불필요) |
| `HSM_LIB` | - | - | PKCS#11 라이브러리 경로 |
| `HSM_PIN` | - | - | HSM 인증 PIN |
| `EXECUTION_HSM_LIB_PATH` | - | - | 실행 파티션 PKCS#11 라이브러리 경로 |
| `EXECUTION_HSM_TOKEN_LABEL` | - | - | 실행 파티션 토큰 레이블 |
| `EXECUTION_HSM_PIN` | - | - | 실행 파티션 PIN (`EXECUTION_HSM_PIN_FILE` 과 택일) |
| `EXECUTION_HSM_PIN_FILE` | - | - | 실행 파티션 PIN 파일 경로 (`EXECUTION_HSM_PIN` 과 택일) |
| `SOFTHSM2_CONF` | - | - | SoftHSM2 설정 파일 경로 |
| `PORT` | - | `8085` | 리슨 포트 |
| `RUST_LOG` | - | `info` | 로깅 레벨 |

## Chain-Relay

| 변수 | 필수 | 기본값 | 설명 |
| - | - | - | - |
| `SOLANA_RPC_URL` | - | `http://localhost:8899` | 솔라나 RPC 엔드포인트 |
| `DEPOSIT_INGEST_URL` | O | - | Deposit-Ingest 엔드포인트 |
| `WATCH_ADDRESSES` | O | - | 모니터링할 솔라나 주소 (쉼표 구분) |
| `POLL_INTERVAL_MS` | - | `1000` | 체인 폴링 간격 (밀리초) |
| `SOLANA_COMMITMENT` | - | `confirmed` | 솔라나 커밋먼트 레벨 |
| `LISTEN_ADDR` | - | `0.0.0.0:8087` | 리슨 주소 |
| `RUST_LOG` | - | `info` | 로깅 레벨 |

## Deposit-Ingest

| 변수 | 필수 | 기본값 | 설명 |
| - | - | - | - |
| `CHAINDB_URL` | O | - | chaindb PostgreSQL 연결 문자열 |
| `COORDINATOR_URL` | - | `http://localhost:8090` | Coordinator 엔드포인트 |
| `PORT` | - | `8086` | 리슨 포트 |
| `TOKEN_REFRESH_SECS` | - | `30` | 토큰 레지스트리 갱신 간격 |
| `RUST_LOG` | - | `info` | 로깅 레벨 |

## Verifier

| 변수 | 필수 | 기본값 | 설명 |
| - | - | - | - |
| `DATABASE_URL` | O | - | auditdb PostgreSQL 연결 문자열 |
| `WALLET_DATABASE_URL` | - | - | walletdb PostgreSQL 연결 문자열 |
| `SIGNING_SERVICE_URL` | - | `http://localhost:8085` | Executor 엔드포인트 |
| `RUST_LOG` | - | `info` | 로깅 레벨 |

## Approver

| 변수 | 필수 | 기본값 | 설명 |
| - | - | - | - |
| `DATABASE_URL` | O | - | approverdb PostgreSQL 연결 문자열 |
| `DEV_MODE` | - | `false` | 개발 모드 활성화 |
| `PORT` | - | `8088` | 리슨 포트 |
| `RUST_LOG` | - | `info` | 로깅 레벨 |


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.