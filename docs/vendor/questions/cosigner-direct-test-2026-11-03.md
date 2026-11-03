# 기록 — 직접 시험: Fireblocks 공용 Co-Signer 콜백 등록과 SafeOp 서명 (2026-11-03)

> 4337 userOp(SafeOp)를 Fireblocks `TYPED_MESSAGE`로 서명할 때 Co-Signer 콜백 본문에 무엇이 오는지 보려고 사용자 지시(2026-11-03, 테스트넷 workspace)로 impl 세션이 준비·실행했다. 콜백 등록과 정책 규칙 추가는 사용자가 콘솔에서 했고, impl은 읽기 API·파일 비교와 서명 요청 4건(처음 1건, 같은 메시지 다시 2건, 새 메시지 1건)만 했다.
> 실행: 2026-11-03 07:3xZ~07:44Z, 08:00Z~08:04Z(T7~T9).
> 환경: Fireblocks 테스트넷 workspace(공유), Fireblocks 공용 Co-Signer(SGX), Base Sepolia용 SafeOp(체인에 내지 않음). T1~T6은 우리 API user·공용 Co-Signer, T7~T9는 서명자를 다른 팀 PoC용 자체 Co-Signer(AWS Nitro)와 짝인 API user로 지정한 규칙. 메인넷은 보지 않았다.
> 콜백 서버: 다른 팀의 기존 PoC 콜백 서버(저장소 밖, 코드만 읽음). 요청 JWT는 공개키 파일 하나로 검증하고(RS256), 정상 처리면 `action`·`requestId`를 서명해 돌려주며, 처리 중 예외면 `requestId` 없이 `REJECT`만 서명해 돌려준다.
> 관찰은 이 workspace·이 시점의 1회 실행이며 벤더 보장이 아니다. 자금 이동 자동화의 근거로 쓰지 않는다.
> 원 기록: `~/Workspace/aa-test/runs/20261103T07*`·`20261103T080*`(`cbtest2-pre`·`cbtest-2a`·`cbtest-2b`·`cbtest-3`)(`cbtest-*`·`cosigner-cb-check*`)·`state.json`(`CBTEST1`·`CBTEST2`), 시험 코드 `cbtest.py`. 저장소 밖이라 커밋하지 않는다. 비밀 값·개인키는 열지 않았다.
> 근거 ID는 아직 없다. 등록 전에는 이 기록을 설계의 확정 근거로 쓰지 않는다.

## 실행 차례

| # | 요청 | 결과 |
|---|---|---|
| T1 | (사용자, 콘솔) 우리 API user에 공용 Co-Signer 콜백 등록 요청 — URL은 기존 PoC 콜백 서버, 응답 서명 공개키 등록 | R1 |
| T2 | 공개키 DER SHA-256 비교(저장소 밖 콜백 서버 폴더의 파일, 개인키 값은 열지 않음): 등록한 공개키 ↔ 응답 서명 공개키 파일·응답 서명 개인키 파일에서 뽑은 공개키, 요청 검증 공개키 파일 ↔ 공용 Co-Signer 공개키(공식 문서, 2026-11-03 받음) | R2 |
| T3 | 읽기 `GET /v1/cosigners/{공용 Co-Signer}/api_keys/{우리 API user}` | R1 |
| T4 | (사용자, 콘솔) `TYPED_MESSAGE` 정책 규칙 추가 — 시작자 우리 API user, 출발 시험 vault 하나, Platform Safe·Operation SafeOp, Allow, 서명자 Initiator. 읽기 `GET /v1/policy/active_policy?policyType=TYPED_MESSAGE` | R3 |
| T5 | 시험 vault에서 `TYPED_MESSAGE`(EIP712) 1건 — SafeOp(Safe4337Module domain, 안쪽 USDC 1단위 `transfer`), 서명만 | R4 |
| T6 | (사용자) 콜백 등록 요청 취소, 콘솔 관찰, 콜백 서버 로그 보기 시도 | R5 |
| T7 | (사용자, 콘솔) 정책 규칙의 서명자를 Initiator에서 Users = 기존 콜백 API user(다른 팀 PoC용 자체 Co-Signer(AWS Nitro)와 짝, 콜백 = 그 PoC 콜백 서버)로 바꿈. 읽기로 게시 확인 | R6 |
| T8 | 시험 vault에서 T5와 같은 메시지(같은 nonce)로 `TYPED_MESSAGE` 2건을 잇달아 | R7 |
| T9 | 시험 vault에서 nonce만 바꾼 새 메시지로 `TYPED_MESSAGE` 1건 | R8 |

## 결과

| 행 | 관찰 |
|---|---|
| R1 | (등록 경로) 공용 Co-Signer 콜백은 콘솔에서 직접 등록을 요청할 수 있었다(문서는 Support 요청만 적음). 적용에는 workspace owner 승인이 필요했다(사용자 콘솔 관찰). 승인 전 읽기 API 응답에는 `id`·`lastSeen`만 있고 `callbackHandler` 항목이 없었다(07:40Z·07:43Z). 이것을 콜백 미적용으로 읽은 것은 판단이다(추론). |
| R2 | (키) 등록한 공개키는 로컬 응답 서명 공개키 파일과, 응답 서명 개인키 파일에서 뽑은 공개키와 해시가 같았고 RSA 4096 비트였다. 로컬 요청 검증 공개키 파일(RSA 2048)은 공식 문서의 공용 Co-Signer 공개키(RSA 2048)와 해시가 달랐다. 배포된 콜백 서버가 같은 파일을 쓰는지는 확인 전이다. |
| R3 | (정책) 새 규칙이 활성 정책 3번으로 보였다 — `platform` "safe", `operation` INCLUDES ["SafeOp"], `designatedSigners` INITIATOR. 기존 규칙 1·2는 그대로였다. |
| R4 | (서명) 07:43:33Z 생성, 07:43:38Z 마지막 갱신, `COMPLETED`, subStatus 빈 값, `signedBy` = 우리 API user, `signedMessages` 있음. 생성부터 약 4.5초. |
| R5 | (사용자) 콜백 등록 요청을 owner 승인 전에 취소했다. 콜백 서버 로그(k8s)는 클러스터 연결 시간 초과로 보지 못했다. |
| R6 | (정책) 3번 규칙의 `designatedSigners`가 SINGLE [기존 콜백 API user]로 보였다. 나머지 칸은 R3과 같았다. |
| R7 | (서명 캐시) 두 건 모두 생성 응답이 이미 `COMPLETED`였고 생성부터 0.2~0.4초에 끝났다. `signedBy`는 규칙이 지정한 API user가 아니라 R4 때 서명한 우리 API user였다. `signedMessages`의 서명·공개키·content 해시가 R4와 같았다. |
| R8 | (새 메시지) `QUEUED` → `PENDING_SIGNATURE` → `FAILED` / `AUTHORIZATION_FAILED`. 생성 08:03:18.8Z, 마지막 갱신 08:03:27.2Z(`PENDING_SIGNATURE`를 본 08:03:26.8Z 뒤 1초 안팎). `signedBy`·`signedMessages` 비었음, `errorDescription` 없음. 사용자: 그 콜백 서버는 배포돼 있지 않은 것으로 보임. |

## 정리하지 않은 것
- R4가 콜백 없이 자동 서명된 것이라는 판단은 추론이다(등록 승인 전이라는 사용자 관찰 R1·R5와 R1의 읽기 응답을 합친 것). 콜백 서버 기록으로는 확인하지 못했다(로그 연결 시간 초과).
- R7은 문서의 서명 캐시("This signature may be returned repeatedly, skipping additional approval and signing processes.")와 맞는다. 정책의 서명자 지정이 바뀌어도 같은 메시지는 앞 서명이 돌아왔다. 두 건이 Co-Signer·콜백을 거치지 않았다는 것은 추론이다.
- R8의 `AUTHORIZATION_FAILED`는 문서상 Co-Signer가 유효한 응답을 받지 못한 경우다(무효 JSON·HTTP 오류·30초 무응답). 실패 원인은 확인하지 못했다(사용자 관찰: 그 콜백 서버가 배포돼 있지 않은 것으로 보임, 그래서 닿지 못했다는 것은 추론). 콜백 `REJECT`라면 `CANCELLED`/`REJECTED_BY_USER`였을 것이다.
- 콜백 본문(FQ-28·29)은 시험을 시도했으나 보지 못했다(R8 실패 — 사용자 관찰: 그 콜백 서버가 배포돼 있지 않은 것으로 보임, 그래서 닿지 못했다는 것은 추론). `RETRY`(FQ-31)도 보지 못했다.
- R2의 요청 검증키가 배포본에서도 다른 채로 콜백이 적용되면, 콜백 서버가 공용 Co-Signer 요청을 검증하지 못해 `REJECT`할 것으로 본다(코드 읽기로 본 추론, 시험 안 함).
- 공용 Co-Signer가 RSA 4096 응답 서명을 받는지는 보지 않았다(문서는 2048만 지원한다고 적음).
- 시험 뒤 남은 것: 정책 3번 규칙(사용자가 다음 시험 여부를 정한 뒤 지움).
