# docs

| 폴더 | 내용 |
|---|---|
| `api/` | DAW-CORE 계약 — `openapi.yaml`(API)·`asyncapi.yaml`(이벤트). 옛 프로젝트의 최종 모양 그대로 가져왔다(2026-10-27). 나중 목록 기능의 경로도 들어 있다 |
| `progress.md` | 진행 기록 — 지금 단계·다음 할 일(leader·impl이 먼저 읽음) |
| `design/` | `architecture.md`(모듈 구조) · `sequences/`(시퀀스 다이어그램 — `common`·`account`·`ledger`…, F 단계 전에 먼저 씀) · `daw-core-agreements.md`(CORE와 약속한 것) · `fb-direct-tests.md`(Fireblocks 직접 시험 기록) · `aa-erc4337-prep.md`(Dfns + ERC-4337로 간다면 준비할 것 — 검토 메모, 채택 결정 아님) · `aa-decision-draft.md`(AA 결정 초안 — 결정 전, 확정 아님) · `dfns-onprem-idc.md`(Dfns 온프렘 은행 IDC 설치 정리 — 준비 주체·Vault 봉인 해제·HSM 후보·남은 질문) |
| `vendor/` | `evidence.yaml`(벤더 근거 ID) · `tests/`(표준별 시험 정리 — `index.html` 목차, 공통 `style.css`, `erc3009.html` ERC-3009 집금 — 원 기록 `questions/sweep-3009-direct-test-2026-11-06.md`·`questions/sweep-relayer-sponsor-direct-test-2026-11-06.md`·`questions/sweep-fb-rerun-direct-test-2026-11-06.md`·`questions/token-auth-direct-test-2026-11-06.md`·`questions/token-sweep-compat-source-check-2026-11-06.md`; `erc2612.html` ERC-2612 permit 집금 — 원 기록 `questions/sweep-permit-direct-test-2026-11-06.md`·`questions/sweep-fb-rerun-direct-test-2026-11-06.md`·`questions/token-auth-direct-test-2026-11-06.md`·`questions/token-sweep-compat-source-check-2026-11-06.md`) · `erc4337-test-summary.html`(4337 직접 시험 정리 — 원 기록 `questions/aa-direct-test-2026-11-02.md`, 7702 결과는 원 기록에만) · `sweep-signing-control-test-summary.html`(집금 서명 통제 시험 보고용 정리 — Fireblocks Co-Signer 콜백·Dfns 승인 정책, 원 기록 `questions/sweep-fb-cosigner-direct-test-2026-11-06.md`·`questions/sweep-dfns-approval-direct-test-2026-11-06.md`) · `logindex-raw-values-2026-11-04.html`(벤더 순번·블록 번호 시험 보고 — 원본 응답은 `-fireblocks.html`·`-dfns.html`) · `questions/`(벤더 문의·회신·직접 시험 기록, `send/`는 보낸 문안; `nodewallet-meeting-2026-11-10.html`은 노드월렛 미팅용 한 장 질문) · `source/`(벤더 자료 변환본 — 원본 PDF는 커밋하지 않는다; `source/nodewallet/docs-2026-11-06/`은 노드월렛 기술 문서 사이트 https://docs.nodeinfra.com 의 md 94개·`llms.txt`·`nodewallet-openapi.json` 사본, 2026-11-06 접속) · `diagrams/`(Dfns 온프렘 인프라·배포·서명, 지갑·키 모델 그림 — 옛 프로젝트에서 그대로 옮김, `tools/` 생성기·`confluence/` 변환본; `dfns-onprem-infra-idc.html`은 2026-11-06 확정 IDC 내용을 반영한 새 그림) |
| `guides/` | 일반 동작 설명 — 이 프로젝트와 무관한 기술 원리. `account-abstraction.html`(Account Abstraction 기초 — EOA 규칙·AA·ERC-4337과 EIP-7702 비교, 먼저 읽기) · `token-signature-transfer.html`(AA 없이 가스 대신 내기 — ERC-3009·permit·Permit2·Multicall3·ETH 채우기, 토큰 호환, 벤더에서 보이는 모양) · `erc4337.html`(ERC-4337 동작 원리) · `eip7702.html`(EIP-7702 동작 원리) |
| `carry/` | 옛 프로젝트에서 넘긴 정리본 — 원칙·지금 유효한 결정 목록·예외 처리 체크리스트·벤더 공통 계약 시험 시나리오·조사 기록 |

문서끼리 다르면 `design/architecture.md`(구조)와 `api/`(계약)가 앞서고, `carry/`는 그다음이다.
가져온 문서 안의 ADR 번호와 `docs/adr/`·`docs/design/m*.md` 같은 경로는 옛 프로젝트(`~/Workspace/daw-bcm-v1`)를 가리킨다.
근거 ID 규칙은 빌드 검사(`checks` 모듈)가 실패 메시지로 알려 준다.
