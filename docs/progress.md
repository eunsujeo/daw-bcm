# 진행 기록

leader·impl이 새로 시작할 때 먼저 읽는다. 결정 내용은 여기 옮기지 않고 정본 문서를 가리킨다.

## 지금 단계
- 2026-11-05: Dfns AA 질문 3개(DQ-45·DQ-48·DQ-49) 문의함. DQ-48 회신 받음(제3자 gas station 추천, 업체·연결 방식 후속 답 대기. Tron은 Dfns Fee Sponsor 불가 — 스폰서 지갑이 TRX 스테이킹 뒤 자원 위임(Dfns로 하면 우리가 맡는다는 것은 우리 판단, `operations.md` 영향), Solana는 Fee Sponsor 대상), DQ-49 회신 받음(11-06 — 공식 주소는 dfns-smart-account 저장소, 멈춤 장치 없음, 새 버전은 다음 송금 때 같은 거래에서 위임 대상 바뀜), DQ-45 회신 받음(Dfns가 조직에 기능을 켜야 함, 서비스 계정은 승인자로 직접 나열, 거절 = 승인 전체 거부).
- 2026-11-05: Fireblocks Universal Gasless 직접 시험 끝(기록 `questions/fireblocks-gasless-7702-direct-test-2026-11-05.md`).
- AA는 EIP-7702 먼저(고객 입금 주소는 AA로 만들지 않음, 4337은 나중 시험 때) — 결정 초안 [aa-decision-draft.md](design/aa-decision-draft.md).
- 2026-11-05: Fireblocks Universal Gasless 질문 FQ-34 등록(미문의, P2 — 위임 계약 주소·변경·멈춤 장치, 위임 해제, 둘째 송금 gasUsed, `gaslessInfo`), 발송 문안 없음.
- 2026-11-05: DQ-48 이어진 대화(Tron·Solana) 기록, 가스 대납 체인은 EVM 먼저·Tron·Solana도 반드시 고려(AA 결정 초안 10절).
- 2026-11-05: Dfns HSM 경로 Securosys 질문 DQ-51 문의함(HD 계획·Solana hardened·SKA·TSB) — 원장 `questions/onprem.md`.
- 2026-11-08: DQ-51 회신 받음(근거 등록 DFNS-ANS-36 HD·Solana, DFNS-ANS-37 TSB·SKA) — Securosys HD 개발 완료·hsm-driver 다음 release(secp256k1·Ed25519), Solana는 hardened 파생·지갑 API 수정 필요, TSB·SKA 9월 PoC·4분기 개발, SKA 키 sealed 불가, Vault 검토 안 함. 우리 답 필요: 쓰임새·SKA로 승인할 작업, 핫/콜드/둘 다, HD 시험 일정.
- 2026-11-08: DQ-51 우리 답 보냄 — HD 시험 일정 아직 없음(온프렘 HSM 구성 검토 중)·문서 요청, SKA는 핫·콜드 둘 다 검토(잠금·해제·정책 변경은 둘 다 SKA 승인, 서명 사람 승인은 콜드만). Dfns 회신 대기(문서·일정), 남은 질문: HD 저장 방식, SKA 승인 대기 서명 처리.
- 2026-11-06: Dfns IDC 회신(10-20·10-21) 근거 등록(DFNS-ANS-34·DFNS-ANS-35), 은행 IDC 설치 정리본 [dfns-onprem-idc.md](design/dfns-onprem-idc.md) 추가.
- 2026-11-06: DQ-51 조사 근거 등록(DFNS-ONPREM-24·DFNS-HSM-01·DFNS-HSM-02·SECUROSYS-SKA-01), IDC 정리본 4절 — HSM 경로 HD는 Thales Luna·IBM EP11만, persistent는 HSM partition에 HD master key, HPCS는 후보에서 뺌.
- 2026-11-06: 집금·대납 방법 직접 시험 진행 중(S1~S11). S10 끝 — KRWK 테스트넷은 3009 선택자 없음·`permit` 선택자 있음, USDC는 둘 다(기록 `questions/token-auth-direct-test-2026-11-06.md`). 3009 집금(S3·S4) 끝 — Dfns는 입금 지갑 `Out`·옴니버스 `In`이 이동마다, Fireblocks 입금 vault `TYPED_MESSAGE`는 공용 정책에 막혀 멈춤(규칙 추가 필요, 사용자 결정), 같은 workspace vault가 낸 묶음은 옴니버스 들어온 거래 없이 `networkRecords`의 `UNKNOWN` 출발만(기록 `questions/sweep-3009-direct-test-2026-11-06.md`). S5 permit 끝 — Dfns USDC 집금 됨(거래 둘), KRWK `permit` 실행 확인, `permit`은 이동 이력·`detected`에 안 남음(기록 `questions/sweep-permit-direct-test-2026-11-06.md`). S8 끝 — ETH 0 relayer만 벤더 대납(Dfns `UserOperations`+`feeSponsorId`, Fireblocks `useGasless` `CONTRACT_CALL`)으로 3009 집금 성공, 입금 주소는 일반 EOA 유지(기록 `questions/sweep-relayer-sponsor-direct-test-2026-11-06.md`). S7 끝 — Dfns `Wallets:Sign` 정책을 지갑 태그로 걸면 태그 단 입금 지갑 서명만 막힘, 서비스 계정 승인자는 Dfns 활성화 대기. S6·S9 멈춤 — Fireblocks 공용 정책 필요(Gas Station 충전 거래가 정책에 막힘)(기록 `questions/sweep-policy-gasstation-direct-test-2026-11-06.md`).
- 2026-11-06: AA 문서 갱신 — 4337 시험 정리본(지금 방향, 11-04 관찰, 서비스 계정 승인자 회신), 4337 설명서 세 줄, 결정 초안 8·9절에 Fireblocks Gasless 직접 시험.
- 2026-11-06: 집금·대납 직접 시험 근거 등록(FB-TX-45·FB-TX-46·DFNS-HIST-08·DFNS-FEE-03·KRWK-TOKEN-02·DFNS-POL-02).
- 2026-11-06: DFNS-ONPREM-09 conflict 해소 — claim을 온프렘 개요 기술로, HSM 경로 HD는 DFNS-HSM-01·DFNS-ANS-03, MPC·HSM 함께는 DFNS-ANS-17 채택.
- 2026-11-06: 집금 시험 S11은 안 함(사용자 결정). S1·S6·S9 Fireblocks 공용 정책 규칙은 필요 — 사용자가 workspace 관리자에게 요청 예정. sweep은 이번 범위 밖이지만 필수 기능.
- 2026-11-06: Fireblocks 공용 정책 규칙 게시 뒤 집금 시험 다시 — S1·S2·S5(Fireblocks)·S9 끝, S6은 정책 읽기로 Message parameters 칸 없음만 확인. 입금 vault 쪽 출금 거래는 Fireblocks에 안 생김, 옴니버스 들어온 거래는 `UNKNOWN` 출발(바깥 relayer)·relayer vault면 `networkRecords`만, Gas Station 충전 뒤 일반 집금 됨(기록 `questions/sweep-fb-rerun-direct-test-2026-11-06.md`).
- 2026-11-06: 집금 재시험 근거 등록(FB-TX-47 바깥 relayer 제출 때 입금 vault 출금 거래 없음·옴니버스 `UNKNOWN` 들어온 거래, FB-TX-48 relayer vault 묶음 `networkRecords` 따로 나오는 두 줄). Gas Station 충전 관찰은 보류.
- 2026-11-06: 잘못 만든 IDC 정리본 HTML 삭제, IDC 인프라 구성도 새 파일 `vendor/diagrams/dfns-onprem-infra-idc.html`(11-06 확정 IDC 내용 반영, 기존 IDC 구성도는 그대로).
- 2026-11-06: S6 Co-Signer 콜백 시험 끝 — 규칙 서명자를 Co-Signer API user로 바꾸자 콜백이 3009 받는 주소로 승인(서명·집금)·거절(`CANCELLED`/`REJECTED_BY_USER`), 콜백 본문에 EIP-712 원문·`trustedEnrichment`·`capturedRuleV2`(기록 `questions/sweep-fb-cosigner-direct-test-2026-11-06.md`). 콜백 서버는 시험 뒤 원래 이미지로 되돌림.
- 2026-11-06: 토큰 집금 호환 확인 — 운영 USDC·JPYC는 3009·2612 둘 다, RLUSD는 2612만, USDT는 둘 다 없음(Sourcify 검증 소스, 메인넷 RPC는 정책 차단이라 온체인 호출 안 함, 기록 `questions/token-sweep-compat-source-check-2026-11-06.md`).
- 2026-11-06: S6 추가(permit·KRWK) — 콜백이 USDC·KRWK `Permit` spender로 승인·거절, Fireblocks `trustedEnrichment`가 permit·KRWK도 풀고 3009 함수 없는 KRWK의 3009 모양 서명에도 3009 `messageType`(같은 S6 기록 R9~R11).
- 2026-11-06: Dfns 집금 서명 통제 시험 — 지갑 태그 `RequestApproval`(사람 승인자)로 3009·permit 서명 승인→`Signed`·거절→`Rejected`, 승인 객체엔 EIP-712 원문만(풀어 둔 칸 없음), 서비스 계정 승인자 여전히 꺼짐, 시작자 승인 403(기록 `questions/sweep-dfns-approval-direct-test-2026-11-06.md`).
- 2026-11-06: 집금 서명 통제 근거 등록(FB-COSIGN-04 콜백 승인·거절 결과, FB-COSIGN-05 콜백 본문 EIP-712 원문·trustedEnrichment·capturedRuleV2, DFNS-POL-03 RequestApproval 승인·거절 결과, DFNS-POL-04 승인 객체엔 EIP-712 원문만). 시작자 승인·서비스 계정 승인자·Gas Station·토큰 소스 확인은 보류.
- 2026-11-06: Simple7702Account 위임 Dfns 지갑으로 EntryPoint v0.8 userOp 시험 — 묶음 송금 성공·실패 묶음 전체 되돌림, 공개 번들러는 가스 부족으로 실패해 직접 `handleOps`, R6은 DFNS-HIST-08과 같은 모양이라 근거 등록 안 함(기록 `questions/aa-7702-userop-direct-test-2026-11-06.md`).
- 2026-11-06: Dfns 서비스 계정 승인자 켜짐(DQ-45) 뒤 시험 — 서비스 계정이 승인 대기 원문의 to·spender로 자동 승인(옴니버스)·거절, 시작자는 initiatorCanApprove false면 승인 403·거절은 됨, 만료 시 Expired·Rejected(같은 Dfns 승인 시험 기록 R9~R14).
- 2026-11-06: 근거 등록 DFNS-POL-05(서비스 계정 승인자가 원문 읽어 자동 승인·거절), DFNS-POL-06(시작자 서비스 계정 승인 403·거절 200, 만료 Expired). 요청·승인 계정 나눈 구성 시험은 사용자 결정 대기.
- 2026-11-06: Dfns 요청·승인 계정 나눈 구성 시험 — 읽기·결정 권한만 가진 승인 전용 서비스 계정(사용자가 대시보드에서 만듦, 서비스 계정 토큰으론 401)이 원문 읽어 승인·거절, 서명·지갑 읽기는 403, 요청 계정은 승인 403·거절 200(같은 Dfns 승인 시험 기록 R15~R19). 승인 전용 계정은 남겨 둠(사용자 결정 대기).
- 2026-11-06: 근거 등록 DFNS-POL-07(승인 전용 서비스 계정 읽기·결정만, 서명·지갑 읽기 403), DFNS-POL-06 보조 R18(승인 그룹 밖 시작자도 거절 가능), DFNS-AUTH-02(서비스 계정은 서비스 계정 토큰으로 못 만듦 — 문서·관찰). 승인 전용 계정·권한·키 파일 정리함.
- 2026-11-12: 표준별 시험 정리본 시리즈(ERC-3009·ERC-2612·EIP-7702·ERC-4337·EIP-712) 1단계 — 목차 `vendor/tests/index.html`·공통 `style.css`·시퀀스 그림 예시. 다음: 주제 문서 하나씩, 그 주제의 옛 정리본은 그때 지움.
- 2026-11-12: 시리즈 2단계 — `vendor/tests/erc3009.html`(경우마다 시퀀스 그림, 토큰별 3009 함수 표), 옛 `sweep-3009-test-summary.html`·시퀀스 그림 예시 지움. 다음: ERC-2612.
- 2026-11-12: 시리즈 3단계 — `vendor/tests/erc2612.html`(Dfns·Fireblocks permit 집금 경우마다 시퀀스 그림, 토큰별 permit 함수 표). 다음: EIP-7702.
- 2026-11-12: 시리즈 4단계 — `vendor/tests/eip7702.html`(Dfns Fee Sponsor·Fireblocks Gasless 대납, 대납 relayer 3009, 대납자 끄기·지우기, 위임 풀기·다른 계약 위임, 스스로 위임, 위임 지갑 userOp — 경우마다 시퀀스 그림). 다음: ERC-4337.
- 2026-11-12: 시퀀스 그림 참여자를 왼쪽 오프체인·오른쪽 온체인 띠로 나눔(erc3009·erc2612·eip7702, 앞으로 erc4337·eip712도). 다음: ERC-4337.
- 2026-11-12: 시리즈 5단계 — `vendor/tests/erc4337.html`(SimpleAccount 두 벤더 키, Base Sepolia 계정 둘, Safe 주인 키 교체·nonce 키 병렬·보낸 주소, Safe 거래 가드·모듈 가드, Dfns 주소 감시 둘, userOp 하나에 이동 여덟, 계정 둘 한 거래(Dfns·Fireblocks), 성공·실패 섞임 — 경우마다 시퀀스 그림), 옛 `erc4337-test-summary.html` 지움. 다음: EIP-712.
- 2026-11-12: 시리즈 6단계(마지막) — `vendor/tests/eip712.html`(Fireblocks Co-Signer 콜백 3009 승인·거절·permit·KRWK·SafeOp·콜백 실패, Dfns 지갑 태그 막기·금액 한도·허용 목록 규칙과 SafeOp 서명·사람 승인자·서비스 계정 승인자·자동 결정·승인 전용 계정 — 경우마다 시퀀스 그림, 끝에 판단 프로그램 비교 표), 옛 `sweep-signing-control-test-summary.html` 지움. 다섯 주제 모두 끝.
- 2026-11-12: 시험 정리본 그림 — 벤더(Dfns·Fireblocks)가 체인에 거래를 내는 곳마다 오프체인→온체인 "거래 제출" 화살표, 서명은 벤더 생명선 메모, 결과는 체인→벤더→시험 코드(erc3009·erc2612·eip7702·erc4337·eip712).
- 2026-11-13: 시험 정리본 다섯 문서 머리의 목차 링크를 select 박스로(이 문서 절·전체 목차·다른 시험 문서로 이동).
- 2026-11-13: 시험 정리본 "이 문서" 절 목록을 왼쪽 사이드바로(넓은 화면 sticky, 1180px 아래는 본문 위 목록), select는 다른 시험 문서만.
- 2026-11-13: 설명서·시험 정리본 합치기 1단계 — `vendor/tests/erc4337.html` 앞에 옛 설명서 ERC-4337 설명 20절(설명 묶음), 다섯 문서 사이드바를 설명·시험 두 묶음으로.
- 2026-11-13: 설명서 합치기 2단계 — `vendor/tests/eip7702.html` 앞에 옛 설명서 EIP-7702 설명 12절, AA 기초는 설명만 있는 `vendor/tests/aa.html`로, 목차 제목 "표준별 설명·시험".
- 2026-11-13: 설명서 합치기 3단계(끝) — 토큰 서명 설명의 ERC-3009·ERC-2612 절은 각 시험 문서 앞으로, 나머지는 설명만 있는 `vendor/tests/token-collection.html`로, `docs/guides` 지움·링크 옮김.
- 2026-11-13: 설명 본문의 옛 설명서 이름(ERC-4337 동작 원리 등)을 지금 문서 이름으로 낱말만 바꿈(14곳).
- 2026-11-13: 설명·시험 내용 리뷰 반영 1단계 — 시험 사실값(erc4337 가스·nonce 키, eip712 시각, eip7702 서명 메모)과 token-collection↔eip712 어긋남.
- 2026-11-13: 내용 리뷰 반영 2단계 — 설명의 기술 범위(Multicall3·3009·2612·7702·4337 서명 대상 등 조건 넣기), eip712 판단 프로그램 표.
- 2026-11-13: 내용 리뷰 반영 3단계 — 주의 문구 뺌, token-collection 시험 묶음(Gas Station 셋), 처음 나오는 말 정의, 단위·되풀이·그림 정리, eip712 설명 묶음.
- 2026-11-13: 설명·시험 문서 화면을 bank-service 다이어그램 문서 모양으로(글꼴·색 토큰·테마 토글·nav·그림 보기 도구·맨 위로·index 카드), 본문 글자 그대로.
- 2026-11-13: 목차·메뉴 묶음 순서 — Account Abstraction(AA 기초·EIP-7702·ERC-4337), 토큰 서명으로 집금(ERC-3009·ERC-2612·토큰 서명 방식), 서명 통제(EIP-712).
- 2026-11-13: 설명·시험이 둘 다 있는 문서에 설명|시험 탭(사이드바·범례도 탭 따라, 주소 hash로 기억), 표 칸 낱말 단위 줄바꿈.
- 2026-11-13: 사이드바 목차 번호(본문 h2도 같은 번호)·간격·지금 읽는 절 표시.
- 2026-11-13: EIP-712 설명 탭에 절 넷(왜 생겼나·어디서 쓰나·서명과 제출이 나뉜다·서명 종류와 통제).
- 2026-11-13: Fireblocks IDC 온프렘 제안 필수 요구사항 초안 `design/fireblocks-onprem-idc-requirements.md`(사용자 전제: 규제 대비·BCM 사용 기능만·Fireblocks·퍼블릭 클라우드 불가·외부 의존 없음, HSM 서명 필수).
- 2026-11-13: Fireblocks IDC 요구사항을 Fireblocks 전달용 필수 요구만으로 다시 씀(인프라 기준, BCM·근거·회신 요청·배경 없음).
- 2026-11-13: Fireblocks IDC 요구사항 다듬기(체인 확장 가능, 보안 지침 추측 뺌, 퍼블릭 클라우드·외부 통신은 1절 한 곳).
- 2026-11-13: Fireblocks IDC 요구사항 9절 — 고객 쪽 설치 방식의 클라우드 구성 요소별 IDC 대체 예, 제품 고정 말고 호환 조건, 기술 용어 원어.
- 2026-11-13: Fireblocks IDC 요구사항 문서 `design/fireblocks-onprem-idc-requirements.md` 삭제(BCM 범위 밖).
- 다음: API 문서 송금 부분 사용자 리뷰(다음 할 일 1).

## 끝난 것
- S0~S2c: 시퀀스 문서 `common`·`account`·`ledger`·`transfer`·`deposit`·`events`(`docs/design/sequences/`).
- 2026-10-30~11-02 송금 리뷰 반영: 같은 키 동시 요청, 사람이 닫기 없앰, Dfns에서 벤더에 생겼는지 모르면 같은 벤더 요청 키로 다시 보내 조회, 출금 Pool은 주소 묶음(돌아가며 고름), 용어 정리.
- 2026-11-02 송금 리뷰 묶음 1: 내부 상태 `DROPPED` 따로 둠(밖과 같은 이름으로 나감), 용어(전파됨·보냄 표시·벤더 요청 키·BCM 원장).
- 2026-11-02 송금 리뷰 묶음 2: 4·5절 제목 줄임, transfer.md 밖 옛 용어(보냄 표시·벤더 요청 키) 맞춤.
- 2026-11-02 송금 리뷰 묶음 4: 선점 해제는 `lease_token`을 비움, 송금 재확인 요청은 선점 없는 열린 송금만 조건부 UPDATE로 당김(`transfer.md` 3·7절).
- 2026-11-02 앱 이름 `bcm-watcher` → `bcm-relay`(이름만).
- 2026-11-02 내부 이동 도착 확인 줄임: BCM이 낸 내부 이동인지만 봄(대조·도착 관찰 저장 없음), 포트 이름 '도착 기록' → '도착 확인', 입금 3.2절에서 보낸 주소도 BCM을 연결 전 재고보다 먼저 가름(`transfer.md` 7절·`deposit.md` 3.2절).
- 벤더 그림 옮김·갱신(`docs/vendor/diagrams/`).
- 2026-11-02 API 출금 요청 설명 정리(표·소제목), 송금 예시 `tid`를 중립 값(`tid-20261026-0001` 꼴)으로.
- 2026-11-02 송금 거래 상태에 `FAILED` 추가(`DROPPED`는 체인에서 빠짐만) — 명세·CORE 약속 문서·`transfer.md` 3.1절. CORE 협의는 사용자.
- 2026-11-02 출금 주소 고르기에 원장 잔고 조건(없으면 가장 오래된 것·경보), 제출 전 원장 잔고 < 출금액이면 `REQUESTED`로 기다림(`transfer.md` 1·4절). 송금 API 설명은 흐름만(칸 규칙은 필드 표·오류 표), API 화면 순서 바꿈.
- 2026-11-02 API 문서 설명 정리(openapi 모든 태그·asyncapi 송금 쪽): 흐름만 설명에, 칸 규칙은 칸 설명·오류 표에만, 항목마다 줄바꿈. API 화면 순서 엔드포인트 → 설명 → 요청 → 응답 → 오류 표.
- 2026-11-02 내부 이동은 요청 하나 = 이동 하나(네트워크 하나·자산 하나)로 되돌림(이동 목록 요청 취소). 정산은 같은 `tid`로 묶고, 실패한 이동은 CORE가 새 `externalTxId`로 다시 요청. `tid`로 송금 조회 `GET /transactions?tid=` 추가 — openapi·`transfer.md` 2·9절·CORE 약속 문서.
- 2026-11-02 계정 추상화(AA) 조사·직접 시험: 두 벤더 키로 4337 묶음, Dfns 7702 묶음, 실패 시 둘 다 안 움직임 — 기록 `docs/vendor/questions/aa-direct-test-2026-11-02.md`(근거 ID 등록 전).
- 2026-11-03 ERC-4337 동작 원리 설명 문서 `docs/vendor/tests/erc4337.html`(일반 설명, 공식 명세와 맞춤).
- 2026-11-03 EIP-7702 동작 원리 설명 문서 `docs/vendor/tests/eip7702.html`(일반 설명, 공식 명세와 맞춤, ERC-4337 문서와 서로 링크).
- 2026-11-03 ERC-4337 설명에 절 넷 추가(이미 있는 것과 직접 정할 것, userOp 만드는 순서, 서명과 제출, userOpHash와 txHash), 그림에 체인 밖·위 영역.
- 2026-11-03 ERC-4337 설명에 절 일곱 추가(스마트 계정이 만들어지는 과정, EntryPoint와 번들러, 가스비는 누가 내나, 가속, 가스가 왜 더 드나, 계정 구현 표준, 4337을 쓰는 이유와 치르는 값), 그림 둘.
- 2026-11-03 ERC-4337 설명에 nonce 절(흐름 그림·단계·쓰이고 안 쓰이는 표)과 "팩토리는 번들러가 관리하지 않음" 소절 추가.
- 2026-11-03 ERC-4337 설명에 nonce 세 가지·getNonce 주의·다루는 nonce 표, "직접 handleOps를 보내면 작은 번들러" 소절, "그래도 키와 주소는 분리된다(배달원 EOA)" 절 추가.
- 2026-11-03 ERC-4337 설명 nonce 절 맨 앞에 "nonce 키란" 소절(키 192비트·순번 64비트 그림, 키 셋 예시), 두 칸 설명을 이 소절로 모음.
- 2026-11-03 설명 문서 정리(`erc4337.html`·`eip7702.html`): 절 순서 개념→흐름→세부→준비→주의점·비교, 사이드 목차(폰은 접는 목차), 반복은 링크, 확인 안 된 서술·이유 문장 뺌. 더한 것: 누가 만들고·배포하고·관리하나 표, 보내는·받는 주소, 바깥 거래와 거래 상태, userOpHash 쓰이는 곳, 전체 흐름 그림에 paymaster, 실패 그림 결과 표.

- 2026-11-03 AA 준비 검토 메모 `docs/design/aa-erc4337-prep.md`(Dfns + ERC-4337로 간다면 준비할 것, 채택 결정 아님).
- 2026-11-03 4337 직접 시험 정리 `docs/vendor/erc4337-test-summary.html`(원 기록 `questions/aa-direct-test-2026-11-02.md`는 그대로, 1회 관찰).
- 2026-11-03 설명 문서 색을 무채색으로(파랑 없음, `docs/vendor/diagrams` 팔레트).
- 2026-11-03 내부 이동 요청을 같은 네트워크·같은 계정 쌍 묶음으로(`tid`·`network`·`from`·`to` + `transactions` 1~10개, 접수는 전부 또는 전무, 멱등·이벤트·조회는 이동마다) — openapi·asyncapi·`transfer.md` 2절·CORE 약속 문서. CORE 안내는 사용자.
- 2026-11-03 ERC-4337 설명 계정 생성 절: 그림을 맨 앞에, 단계 ①~⑥과 소절 순서 맞춤, 그림에 nonce 소비·대납(점선).
- 2026-11-03 직접 시험 정리본을 4337만으로 줄이고 이름을 `erc4337-test-summary.html`로(7702 결과는 원 기록에).
- 2026-11-03 AA 직접 시험 2(Safe + Safe4337Module, Base Sepolia): 같은 주소에서 주인 키 Dfns → Fireblocks 교체, nonce 키 병렬 제출, 스마트 계정이 보낸 입금의 보낸 주소 — 기록 `docs/vendor/questions/aa-direct-test-2026-11-03.md`(근거 ID 등록 전), 정리본·검토 메모 반영(서명 경로 EIP-712, 고객 지갑을 AA로 할 때의 모양 절).
- 2026-11-03 AA 직접 시험 3(Dfns 서명 정책): 시험 지갑에만 건 정책에서 금액 한도·받는 주소 허용 목록 규칙은 SafeOp `Eip712` 서명을 금액·주소와 관계없이 늘 막음(값을 못 뽑음), Transfer API는 규칙대로 — 기록 `docs/vendor/questions/aa-policy-direct-test-2026-11-03.md`(근거 ID 등록 전), 검토 메모 3절·정리본·FQ-09 반영. Fireblocks는 문서만.
- 2026-11-03 4337 직접 시험 정리본에 시험마다 시퀀스 그림 여섯(11-02 기본·실패, 11-03 주인 교체·nonce 키·보낸 주소, Dfns 서명 정책)과 서명 요청 모양 표.
- 2026-11-03 ERC-4337 설명에 "userOp는 데이터, 함수는 따로"(그림·표)와 `signature` 칸 채우는 순서 소절, 서명과 제출 절 표현 고침(서명 값은 `handleOps` 거래 입력 데이터로 올라감).
- 2026-11-03 Dfns AA 질문 3개를 원장에 미문의로(DQ-43 주소 감시 개수·한도, DQ-44 주소 감시 웹훅 전달 시점, DQ-45 서비스 계정 승인자), 문안 `questions/send/dfns-aa-2026-11-03.md`·영문, DQ-11에 SaaS 대납 관찰 한 줄.
- 2026-11-03 AA 직접 시험 4(Dfns 주소 감시 웹훅 전달 시점, Base Sepolia 3회): 주소 감시·지갑 웹훅 모두 사건은 블록 뒤 3~4초, 보냄은 블록 뒤 20~50초 — 기록 `docs/vendor/questions/aa-watch-direct-test-2026-11-03.md`(근거 ID 등록 전). DQ-44를 웹훅 전달 시간 보장만으로 좁힘(문안 한·영). 검토 메모 3절에 Fireblocks Co-Signer 콜백 후보(문서 근거, 좋은 점·단점·확인 전 표). Fireblocks 질문 후보 FQ-28~31 안은 미등록(사용자 확인 대기).
- 2026-11-03 검토 메모 3절 서명 정책에 계정 규칙 후보(문서·소스 근거, 시험 전): Safe v1.4.1 거래 가드는 userOp(모듈 실행)에 안 걸리고, 모듈 가드는 Safe v1.5.0부터 — 후보 표(거래 가드·모듈 가드·Allowance Module·Zodiac Roles v2·Delay·threshold 2, 비교 ERC-7579 hook)에 좋은 점·단점·확인 전, 6절 시험 8. 시험 후보는 보고서에 제안만.
- 2026-11-03 AA 직접 시험 5(Safe 가드, Base Sepolia, 시험 전용 가드): v1.4.1 거래 가드는 userOp를 못 막음, v1.5.0 모듈 가드는 userOp의 받는 주소·한도를 거르고 userOp로 규칙 떼기를 막음(주인 `execTransaction`으로는 뗄 수 있음, 시뮬레이션) — 기록 `docs/vendor/questions/aa-guard-direct-test-2026-11-03.md`(근거 ID 등록 전). Fireblocks Co-Signer 콜백 시험은 정책 서명자 지정·콜백 서버 때문에 시작 전에 막힘 → FQ-28~31 미문의 등록.
- 2026-11-03 Dfns 정책과 거래 서명·컨트랙트 호출 직접 시험: 거래 서명은 늘 막힘, Broadcast는 단순 ETH 송금만 받는 주소를 읽고 토큰 `transfer`·Safe `execTransaction`은 늘 막힘, Transfer API만 규칙대로 — 기록 `docs/vendor/questions/tx-policy-direct-test-2026-11-03.md`(근거 ID 등록 전). 검토 메모 3절에 벤더 정책 후보 표, Fireblocks `TYPED_MESSAGE` Message parameters(Early Access, 도움말 문서)로 1절 줄을 확인 전으로.
- 2026-11-03 AA 검토 메모·직접 시험 정리본 정리: 메모 = 판단·후보·남은 결정(한눈 요약 → 배경·낱말 → 주제별 관찰 → 서명 정책 후보 → 남은 시험·질문), 정리본 = 시험별 관찰(옆 목차, 주소 감시 웹훅·Co-Signer 막힘 절). Fireblocks 콘솔 관찰: Typed message 정책은 Safe·SafeOp를 고를 수 있으나 Message parameters 칸은 Verifying Contract 하나뿐 — 금액·받는 주소는 못 거름.
- 2026-11-03 Co-Signer 콜백 조사(읽기만): 공유 workspace에 콜백이 걸린 기존 Signer API user가 있음(정상 처리면 검사 없이 승인, 본문 전체를 로그·DB에 남김), 그 키는 우리에게 없음. 시험 안 = 정책 규칙 하나(Initiator 우리, Signer = 그 API user)로 본문 보기 — 검토 메모 4.2절. 자동 승인자(API key 승인자)도 Co-Signer 콜백 길(문서).
- 2026-11-03 Co-Signer 콜백 직접 시험(적용 전 멈춤): 공용 Co-Signer 콜백은 콘솔 등록 + workspace owner 승인으로 적용, 승인 전 SafeOp `TYPED_MESSAGE` 1건은 `COMPLETED`(콜백 미적용은 추론, 서버 기록 미확인). 등록하려던 콜백 서버의 로컬 요청 검증키 파일이 공용 Co-Signer 키와 다르고 응답 공개키가 RSA 4096이라 사용자가 등록 요청 취소 — 기록 `docs/vendor/questions/cosigner-direct-test-2026-11-03.md`(근거 ID 등록 전), 메모 4.2절.
- 2026-11-03 Co-Signer 콜백 직접 시험 이어서(T7~T9): 같은 SafeOp는 정책 서명자를 바꾼 뒤에도 서명 캐시로 앞 서명이 돌아옴(FQ-30 일부 답), 서명자를 콜백이 걸린 다른 API user로 바꾼 새 메시지는 `AUTHORIZATION_FAILED`(사용자 관찰: 콜백 서버 미배포로 보임, 원인은 추론). 콜백 본문(FQ-28·29)은 미확인. 메모 4.2에 "오류 응답에도 `requestId`" 조건.
- 2026-11-03 Co-Signer 콜백 본문 확인(T10, 콜백 서버 배포 뒤): 본문에 SafeOp EIP-712 전체(`callData` 포함)가 옴(FQ-28 답), 서명할 해시는 없음(FQ-29 일부 답), Fireblocks 정책 칸은 안쪽 받는 주소·금액을 못 풂. 서명 요청은 `AUTHORIZATION_FAILED`(콜백 서버 DB 저장 실패 → `requestId` 없는 `REJECT`, 사용자 로그 확인) — 메모 4.2에 "저장 실패에도 `requestId` 담은 유효 응답" 조건. 남은 것: `REJECT`·무응답·`RETRY`, 콜백이 `callData`를 풀어 거르는 것. 기록·메모 4.1·4.2·정리본 반영.
- 2026-11-03 Co-Signer 콜백 승인 → 서명 완료(T11): 콜백 서버를 고친 뒤 새 SafeOp가 콜백 `APPROVE` → `COMPLETED`(약 9초), 서명은 SafeOp digest에 대해 시험 vault 주소로 복원(로컬 계산). 정책 3번 규칙은 사용자 결정 대기.
- 2026-11-03 AA 결정 초안 `docs/design/aa-decision-draft.md`(결정 전, 확정 아님): 범위(EVM만)·시기·주소·검사 위치·계정 구현·결과 확인·서명·CORE 영향, 정할 것마다 선택지·근거·추천·결정 전 필요한 것.
- 2026-11-04 한 거래 안 여러 토큰 이동 직접 시험(Base Sepolia, Safe userOp 묶음·벤더 지갑 Multicall3 묶음): Dfns는 이동마다 이력 줄·웹훅(`index` = logIndex, 도착·목록 차례는 logIndex 차례 아님), Fireblocks는 바깥에서 들어온 USDC 이동마다 거래(`blockchainIndex` = logIndex, 목록 역순), vault가 `CONTRACT_CALL`로 보낸 묶음은 `networkRecords`만(순번 칸 없음) — 기록 `docs/vendor/questions/batch-tx-events-direct-test-2026-11-04.md`(근거 ID 등록 전).
- 2026-11-04 AA 결정 초안 7절 정함(사용자): CORE 계약 칸 그대로(userOpHash 안 줌), AA를 쓰면 CORE에 알릴 것 둘 — `txHash`가 송금끼리 같을 수 있음, 실패는 BCM이 안쪽 결과(userOp success)로 판단.
- 2026-11-04 Dfns AA 질문 문안(한·영)·원장 DQ-43·DQ-45에서 요금제 내용 뺌(사용자 지시).
- 2026-11-04 CORE 약속 문서에 '한 거래 여러 이동' 알릴 것 한 줄(이동마다 BCTX·이벤트, 같은 거래 안 도착 순서 없음, `eventId`로 중복, `txHash` 참고용·AA 때 송금끼리 같을 수 있음). asyncapi는 그대로(같은 규칙 있음).
- 2026-11-04 보내는 일반 송금의 logIndex·블록 번호 칸 직접 시험(Base Sepolia): Fireblocks 송금 거래는 `COMPLETED`부터 `blockchainIndex`·`blockInfo.blockHeight`(이번 logIndex 모두 0), Dfns 송금 조회·`wallet.transfer.*` 웹훅엔 없음·지갑 이력·`blockchainevent.detected`엔 보낸·받는 쪽 모두 있음 — 기록 `docs/vendor/questions/outgoing-index-direct-test-2026-11-04.md`(Dfns 쪽 근거 DFNS-TX-25, Fireblocks 쪽 등록 전).
- 2026-11-04 logIndex 원본 값 HTML `docs/vendor/logindex-raw-values-2026-11-04.html`: 묶음 거래·보내는 일반 송금·스마트 계정 입금(11-03 시험 3, 11-02 T18 스마트 계정 둘 → vault 106)의 RPC 영수증·Dfns 이력·송금 조회·웹훅·Fireblocks 조회·웹훅 원 응답 전체(받은 차례, 비밀 값만 가림, 생성 코드 `~/Workspace/aa-test/gen_raw.py`).
- 2026-11-04 logIndex 문서를 보고용으로: 첫 페이지는 요약·결론 표·경우별 설명·순서 그림, 원본 응답은 벤더별 두 페이지(`-fireblocks.html`·`-dfns.html`), 체인 영수증 원본·내부 번호·작성 메모 뺌(생성 코드 `~/Workspace/aa-test/gen_report.py`).
- 2026-11-04 Fireblocks 시험 토큰(TKRW) 자산 등록 직접 시험(Base Sepolia, 사용자 승인): 등록·받는 vault에 켠 뒤 새 입금은 USDC와 같은 칸(`blockchainIndex`·`blockInfo.blockHeight`)으로 잡힘, 등록 전 입금은 거래로 안 생기고 잔고에만 합쳐짐, 받는 vault에서 보낸 주소로 돌려보내기 됨(가스는 그 vault의 Base ETH, 없으면 `INSUFFICIENT_FUNDS_FOR_FEE`) — 기록 `docs/vendor/questions/fireblocks-custom-asset-direct-test-2026-11-04.md`(근거 ID 등록 전), logIndex 보고 문서 5절. 등록한 자산은 유지(사용자 결정 11-04).
- 2026-11-04 logIndex 보고 문서 모양만: 요약을 결론·예외·용어 목록으로, 긴 설명·표 칸은 줄바꿈(내용 그대로).
- 2026-11-04 logIndex 보고 문서 요약 예외: 묶어 보낸 거래 순번 없음은 같은 Fireblocks workspace vault가 보낸 경우로 한정(경우별 관찰), Dfns 송금 조회는 표 아래 참고로.
- 2026-11-04 Fireblocks 거래 목록 거르기(읽기만): 받는 vault 기준(`destId`)엔 vault끼리 일반 송금은 나오고 vault가 컨트랙트로 묶어 보낸 거래는 안 나옴, 보낸 vault 기준(`sourceId`)엔 둘 다 나옴 — `outgoing-index-direct-test-2026-11-04.md` T7·R8·R9, logIndex 보고 문서 요약·1절.
- 2026-11-04 AA 검토 메모 5.1 스마트 계정 입금 주소 미리 만들기·고객 연결, 5.2 벤더가 주소를 모를 때. 결정 초안 2절 단점(입금 감지·스크리닝 확인 전)·8절 남은 시험(오래 쌓인 뒤 계정 생성, 여러 Safe userOp 한 거래, paymaster 계정 생성)·번들러 방식 결정.
- 2026-11-04 벤더 AA 지원 문서 조사(공식 문서만): 두 벤더 모두 ERC-4337·Safe 스마트 계정을 벤더 지갑처럼 관리하는 기능은 문서에서 찾지 못함, EIP-7702는 둘 다 가스 대납 기능에 있음, 읽기 전용 주소 감시는 Dfns만(지갑 한도에 들어감), 감시·바깥 주소 스크리닝은 문서에서 찾지 못함 — AA 검토 메모 3.5·5.1·5.2.
- 2026-11-04 Dfns 주소 감시 직접 시험(Base Sepolia): 체인 활동 없는 Safe 계산 주소에도 감시가 만들어졌고(문서 'must already exist on chain'과 다름), 계정 미배포 상태 입금이 잔고·이력·웹훅(블록 뒤 약 4초)에 보임. 공식 CREATE2 계산 = 팩토리 `eth_call` — 기록 `docs/vendor/questions/dfns-watch-undeployed-direct-test-2026-11-04.md`(근거 ID 등록 전), AA 검토 메모 5.1·5.2.
- 2026-11-04 DQ-43을 조직당 주소 감시 최대 개수로 좁힘(지갑 한도에 들어감·따로 한도 없음은 문서 답) — 원장·발송 문안 한·영.
- 2026-11-04 CORE와 정한 `legSeq`(같은 거래 안 BCTX 번호, 1부터, 바뀌지 않음) — asyncapi 칸·설명·예시, CORE 약속 문서. 구현 코드·DDL 반영은 아직.
- 2026-11-04 AA 결정 초안 7절에 AA에서 `legSeq` 매기기(결정 전 — 체인에 들어간 뒤 매김·묶음은 userOp 하나, 지금 계약과 달라 CORE 재확인 필요).
- 2026-11-04 DQ-47 등록(체인 활동 없는 주소의 Dfns 주소 감시, 미문의) — 원장 wallet.md, AA 발송 문안 한·영 4번.
- 2026-11-04 Dfns 주소 감시 시험 2(입금 먼저, 감시 나중): 감시 전 입금은 잔고·이력·웹훅에 안 나옴(감시 생성 뒤 약 10분까지) — 같은 기록 R6~R9, AA 메모 5.2. 남은 감시 둘·USDC 0.01씩은 그대로(사용자 결정).
- 2026-11-04 Dfns 주소 감시 시험 3: 감시 전 입금이 있는 주소에 새 입금 → 감시 잔고는 체인 잔고(감시 전 몫 포함)와 같아짐, 이력·웹훅은 새 입금만 — 같은 기록 R10~R12, AA 메모 5.2.
- 2026-11-04 직접 시험: 스마트 계정 둘 → Dfns 지갑(11-02 시험 A 받는 쪽만 바꿈) — 동시 제출한 두 userOp가 바깥 거래 하나에, 이동마다 이력 한 줄·`detected` 웹훅 하나(TKRW 포함), `from` = 스마트 계정, `index` = logIndex, 번들러 EOA는 어느 칸에도 없음(`fee`만 바깥 거래 수수료), 실패 묶음은 기록 없음 — `docs/vendor/questions/multi-aa-to-dfns-direct-test-2026-11-04.md`(근거 ID 등록 전).
- 2026-11-04 직접 시험: 스마트 계정 둘 → Fireblocks vault 106 한 거래 입금(Dfns 시험의 받는 쪽만 바꿈) — 두 userOp가 바깥 거래 하나에, 이동마다 들어온 거래 1건·`created`·`status.updated` 웹훅(합쳐지지 않음), `sourceAddress` = 스마트 계정, `blockchainIndex` = logIndex, 등록 안 한 토큰은 거래 없음, 번들러 EOA는 어느 칸에도 없음 — `docs/vendor/questions/multi-aa-to-fireblocks-bundled-direct-test-2026-11-04.md`(근거 ID 등록 전).
- 2026-11-04 직접 시험: 한 거래에 성공·실패 userOp 섞기(계정 A 성공·B 잔고 초과, 받는 쪽 Dfns 지갑·Fireblocks vault 106) — 같은 바깥 거래, A success true·B false, B는 Transfer 로그 없음(가스는 냄), 두 벤더 기록·웹훅엔 A 이동만(순번 = logIndex), 공개 번들러는 실제 실패 callData 가스 추정만 거절 — `docs/vendor/questions/mixed-success-fail-bundle-direct-test-2026-11-04.md`(근거 ID 등록 전).
- 2026-11-04 Dfns Fee Sponsor(7702) 직접 시험(Ethereum Sepolia, 기존 대납자·새 지갑): ETH 0 지갑에서 Transfer API + `feeSponsorId`로 USDC → vault 106 두 번 됨(첫 송금 type 4 위임 `0xa34e…f5c3`·주소 그대로, 다음은 type 2, 거래 `from`·가스 = 대납 지갑), 대납 없으면 생성 때 `Failed`. Dfns 이력·웹훅·Fireblocks 입금의 보낸 주소 = Dfns 지갑, 순번 = logIndex, 수수료 칸 = 대납 지갑이 낸 값, 대납 지갑 이력엔 없음 — `docs/vendor/questions/dfns-fee-sponsor-7702-direct-test-2026-11-04.md`(근거 ID 등록 전), DQ-11에 한 줄.
- 2026-11-04 Dfns Fee Sponsor 질문: DQ-11을 계약·라이선스 조건과 온프렘(AWS-Native 포함)으로 좁힘(테스트넷 뺌), DQ-48(P0, Dfns가 가스를 내고 법정화폐 등으로 청구하는 방식 — 가스비 법정화폐 정산 필요), DQ-49(위임 계약 공식 주소·변경 알림·위임 해제·바꾸기·멈춤 장치) 등록 — 원장 `operations.md`, AA 발송 문안 한·영 5~7번(보내지 않음).
- 2026-11-05 Fireblocks Universal Gasless(7702) 직접 시험(Ethereum Sepolia, 릴레이 = 같은 workspace vault MOB_TEST): Vault accounts usage가 None이면 `useGasless` 요청이 1455, Off by default로 바꾼 뒤 ETH 0 vault에서 USDC → Dfns 받는 지갑 두 번 됨(첫 송금 type 4 위임 `0x0000fb77…b16b`·주소 그대로, 다음은 type 2, 거래 `from`·가스 = 릴레이 vault), `useGasless: false`이면 `INSUFFICIENT_FUNDS_FOR_FEE`. 송금 거래 `feeInfo`에 `paidByRelay`·`relayType` `LOCAL`(`gaslessInfo` 없음), 릴레이 vault에 송금마다 `CONTRACT_CALL` 거래(`externalTxId` = 송금 ID), Dfns 받는 쪽 `from` = vault·`index` = logIndex. 위임 해제는 API·문서에 길 없음 — `docs/vendor/questions/fireblocks-gasless-7702-direct-test-2026-11-05.md`(근거 ID 등록 전, Dfns 비교 표 포함).
- 2026-11-05 Dfns Fee Sponsor 질문 고침: DQ-11은 계약 단계에서 사용자가 다룸·발송 안 함(계약·라이선스 문구 뺌, 온프렘 사용 여부는 원장에), DQ-48에 relayer 따로 지정 질문, DQ-49는 위임 해제·바꾸기 질문 뺌(콘솔에서 됨 — 사용자 확인, 위임 서명 API·type 4 송출 문서 링크) — AA 발송 문안 한·영 5·6번.
- 2026-11-05 Dfns 7702 위임 직접 시험(Ethereum Sepolia, 새 대납자·새 지갑): 대납자 끄기·지우기는 체인 위임을 그대로 두고 그 대납자 송금만 400 "Fee sponsor must be active"(지운 것은 `Archived`·다시 못 켬, 다른 대납자로는 보내짐), 위임 풀기는 지갑 키의 0 주소 `Eip7702` 서명을 가스 있는 다른 지갑이 type 4로 내야 됨(ETH 0 지갑 스스로·`Transaction` + `feeSponsorId` 안 됨), 풀린 지갑은 다음 대납 송금에서 다시 위임, 다른 계약에 위임된 지갑은 `Failed` "EOA is already delegated to a different smart contract" — 기록 `docs/vendor/questions/dfns-7702-delegation-direct-test-2026-11-05.md`(근거 ID 등록 전), DQ-49에 결과 줄.
- 2026-11-05 Dfns AA 발송 문안(한·영) 고침: 주소 감시 최대 개수(DQ-43) 뺌·보류(고객 주소는 AA로 만들지 않음), 웹훅 전달 시간(DQ-44)·체인 활동 없는 주소 감시(DQ-47)는 4337 시험 때 다시로 보류, 새 질문 DQ-50(감시 전 주소의 이력을 가져올 방법) 1번, 가스 청구 "없다면 앞으로 가능해질 수 있는지"로, 위임 계약 질문에서 콘솔·대응 API 뺌(콘솔은 대납 지갑만 관리 — 사용자 정정)과 7702 위임 시험으로 확인한 것 뺌 — 문안 1~4번(DQ-50·DQ-45·DQ-48·DQ-49).
- 2026-11-05 Dfns AA 발송 문안(한·영)에서 감시 전 주소 이력(DQ-50) 뺌 — DQ-50은 묻지 않음(11-04 시험으로 충분, 감시 전 입금은 추적 안 됨으로 정함, 사용자). 인사 문장에서 Address Watch 뺌, 문안 1~3번(DQ-45·DQ-48·DQ-49).
- 2026-11-05 Dfns AA 문안(DQ-45·DQ-48·DQ-49) 보냄(사용자) — 원장 세 질문 `문의함(2026-11-05)`, 문안 머리 메모·README 반영.
- 2026-11-05 Dfns DQ-48 회신(원문·번역)과 우리 답을 원장 `operations.md`에 기록, 상태 회신 받음·후속 대기 — README·AA 결정 초안 10절 맞춤.
- 2026-11-06 Dfns DQ-45 회신(원문·번역)을 `m5-policy.md`에, DQ-48 후속(Tron·Solana 링크·Tron 문서 인용)을 `operations.md`에 기록 — DQ-45 회신 받음, DQ-48은 gas station 업체·연결 방식만 대기. AA 결정 초안 3·8·10절, README 맞춤.
- 2026-11-05 AA 결정 초안에 사용자 결정 반영: 고객 입금 주소는 AA로 만들지 않음(주소 미리 계산·주소 감시 관련 절 보류), EIP-7702 먼저·4337은 나중 시험 때, 7702 관찰 요약(9절)·가스비 법정화폐 정산(10절, DQ-48).
- 2026-11-13 Dfns 새 문서 3개 변환본(영문·한국어): HSM 서명 소개서 v1.2(14쪽)·솔루션 제안서(99쪽, 이미지 쪽은 렌더해 옮김)·거래 서명 보안 흐름(1쪽) — `docs/vendor/source/dfns/`, 원본 PDF 미커밋, 고객사 이름 가림. IDC 문서와의 비교는 보고서에만(문서 수정은 사용자 확인 뒤).
- 2026-11-13 Dfns IDC 정리(`dfns-onprem-idc.md`·IDC 구성도 2개)에 새 문서 3개 사실 반영 — 근거 DFNS-HSM-03~DFNS-HSM-08·DFNS-PROP-01·DFNS-PROP-02·DFNS-FLOW-01 등록, Validation Gate 위치·Governance Engine 검증 범위·Securosys 에어갭·TDX signer·IDC 키트 범위는 Dfns 질문 후보.
- 2026-11-13 Dfns 새 자료(변환본 6개·IDC 정리·근거 9개) 전체 검토 3회: 고객 사례 이름 가림 보강, Governance Engine 지금 검증·roadmap 나눔, 그림 3 순서·번역·근거 쪽 고침.
- 2026-11-16 Dfns IDC 정리·그림: 은행 데이터센터 '개별 계약·별도 범위' 표기 되돌림(사용자: IDC는 유연하게 가능), validation gate는 서명 전으로 정리, Governance Engine 정책 검증 질문은 roadmap 회신 대기로 뺌, 질문 후보는 Securosys 에어갭·TDX signer 둘.
- 2026-11-16 Dfns 워크숍 후속 Slack 회신: 원문·번역 보관(send/dfns-workshop-2026-11-16), 근거 DFNS-ANS-38 ~ DFNS-ANS-43 등록, IDC 정리·그림에 Offline Signer 이중 래핑·활성화 조건·Validation Tool·핫 서명 통제·에어갭 랙형/데스크톱형·SKA blind signing 반영, DQ-51 일부 회신.
- 2026-11-16 시기 질문 빼기(사용자): Dfns가 목표·개발 중을 말한 항목은 '목표: …(근거 ID)'로만 두고 질문·대기 표시를 뺌. Securosys 에어갭 질문 후보는 모델 D true air gap과 SKA 승인자용 Offline Signer·Validation Tool 버전이 같은지만, TDX signer는 가능 여부만.
- 2026-11-16 새 설명 문서 `vendor/tests/tx-signing.html`(거래 서명과 EIP-712 서명, 사용자): EIP-1559 거래 서명·거래 형식·두 서명 비교·집금 두 번 서명 순서·서명값 전달·nonce·유효 기간. '서명 통제' 묶음에서 EIP-712 앞.
- 2026-11-16 표준별 설명·시험 목차: 설명+시험 문서 카드의 절 수가 비던 것 고침(설명·시험 절 수 표시).
- 2026-11-17 표준별 설명·시험 생성기를 저장소로 옮김(`vendor/tests/tools/`, `regen.sh` 한 번으로 html 9개).
- 2026-11-19 Dfns 워크숍 회신 보충: 공식 링크 근거 YUBICO-HSM-01(YubiHSM 2 객체 256개·암호화 export)·APPLE-MIE-01(MIE, A19만 적힘) 등록, IDC 정리·그림 Offline Signer에 앱 변조 시 실행 거부·M5·MIE(Dfns 설명)·단순 중계가 아닌 통제·YubiHSM 객체 제한 반영.
- 2026-11-19 Offline Signer 그림(dfns-offline-signer, 한·영)에 11-16 워크숍 회신 반영: 이중 래핑·2-of-2·임시 객체 삭제, 활성화·앱 보호·M5(Apple 글은 A19만), 정책 엔진·Validation Tool 별개, 랙형·데스크톱형, SKA blind signing·단순 proxy 아님. 서명 상세 그림은 Offline Signer 툴팁만.
- 2026-11-19 서명 영역 상세 은행 IDC판 `vendor/diagrams/dfns-onprem-signing-idc(.en).html` 추가(gen_signing.py가 AWS판과 함께 생성): Kubernetes·PostgreSQL·Vault는 은행 준비, Nitro 쓸 수 없음, 전용 로드 밸런서 IDC 형태 미확인, HSM 후보·저장 방식·Governance Engine·Offline Signer는 IDC 정리 최신 내용.
- 2026-11-19 vendor/diagrams 모든 그림(한·영) 위쪽에 분류 탐색 바(onprem-baseline-idc·onprem-baseline·onprem-aws·공통, 영어판 링크 EN) — `tools/add_nav.py`.
- 2026-11-20 구성도 탐색 바 가독성: 연한 상자, 분류마다 한 줄(회색 배지 + 알약 링크), 지금 그림은 채운 알약, EN은 알약 안 꼬리표, 좁은 화면은 분류 위·링크 아래.
- 2026-11-20 구성도 탐색 바에서 "Baseline" 글자 뺌: 묶음 onprem-idc·onprem-aws·공통, Vault 그림은 onprem-aws로.

## 다음 할 일
1. API 문서 송금 부분 사용자 리뷰 계속(openapi 출금·내부 이동·송금 조회·송금 운영, asyncapi TRANSFER·INTERNAL) → 수정은 모아서 한 브랜치.
2. 사용자 리뷰: `deposit.md`·`events.md`·`account.md`(읽을 순서는 leader가 안내).
3. 운영 설계 O1~O6(처음부터, 기존 명세 참조 안 함): O1 사람이 할 일 목록 → O2 운영 경로·최소 API(사용자 결정) → O3 송금 보류 → O4 입금 보류 → O5 그 밖 → O6 명세·안내.
   - 운영 설계 나중 목록: 대상 밖 토큰 오입금 돌려주기 — Fireblocks: 자산 등록·vault 켜기 → 입금 거래 없이 잔고·체인으로 확인 → 그 주소에 가스 채움 → 송금([직접 시험](vendor/questions/fireblocks-custom-asset-direct-test-2026-11-04.md)). Dfns 돌려보내기는 시험 전. 등록 전 몫의 송금은 미확인.
4. F1(account 모듈 + `bcm-scheduler` 앱 추가) — 표 설계를 먼저 사용자에게 확정.
5. 가속(수동 먼저) — 첫 배포 뒤, 가스 대납 설계와 함께.
6. 나중: 같은 네트워크 여러 자산 이동을 컨트랙트로 묶어 한 거래로(함께 성공·실패) — 컨트랙트 배포·토큰 권한·벤더 시험 필요, sweep 묶음과 함께. AA면 같은 내부 이동 요청을 userOp 하나로 실행해 함께 성공·실패 — 계약 그대로.
   - Fireblocks vault가 컨트랙트로 묶어 보내면 이동별 순번 없음 — 묶음 안 같은 받는 곳·같은 자산 금지 규칙이면 이동 목록(networkRecords)을 받는 곳으로 맞출 수 있음, 묶음 sweep은 AA 쪽 검토.

## 기다리는 것·정할 것
- AA 채택 범위 — 정함(11-05): 고객 입금 주소는 AA로 만들지 않음, EIP-7702 먼저, 4337은 나중 시험 때. 나머지(출금 Pool·옴니버스·운영 자금, 시기)는 결정 초안 [aa-decision-draft.md](design/aa-decision-draft.md). 지금 할 일 없음.
- vendor-tx-policy 결과 대기: 질문 안 DQ-46·FQ-32·FQ-33 등록 여부(보고서 `report-vendor-tx-policy.md`), FQ-33 안은 콘솔 관찰(SafeOp도 Verifying Contract뿐)에 맞게 좁힘.
- Co-Signer 콜백 재시험 — 사용자 결정 대기(콜백 서버 배포 또는 공용 Co-Signer 전용 서버, 응답키 RSA 2048·오류 응답에도 `requestId`). 정책 3번 규칙(시험용)은 결정 뒤 지움.
- Co-Signer 콜백 본문 시험 길 고르기 — 기존 콜백 API user 안(그 팀 동의·기록 접근 필요, 보고서 `report-cosigner-existing.md`) / 우리 콜백 서버 안(요청서 `cosigner-policy-change-request.md`).
- Fireblocks Co-Signer 콜백 시험을 열지(공유 workspace 정책 규칙 추가·공개 콜백 서버 필요) — 사용자 확인. 질문 FQ-28~31(미문의).
- Dfns AA 질문 문의함 3개(DQ-45·DQ-48·DQ-49, 11-05) — DQ-48은 회신 받음·후속 답 대기(gas station 업체·연결 방식, Tron은 TRX 스테이킹 뒤 자원 위임으로 답 받음), DQ-49 회신 받음(11-06), DQ-45 회신 받음(11-05) — 문안 [send/dfns-aa-2026-11-03.md](vendor/questions/send/dfns-aa-2026-11-03.md). 보류 DQ-43·DQ-44·DQ-47(4337 때), DQ-50 닫힘(묻지 않음).
- Fireblocks Gasless 직접 시험 여부 — 사용자 결정(공유 workspace 설정·정책 규칙 필요).
- CORE와 협의: 확인 기한(= 미처리 확정을 불일치로 보는 시간), 503 재시도 정책.
- CORE 안내 문서(Claude Doc "BCM 계약 변경 안내")에 넣을 것: ack 방식, 사람 닫기 없앰(`closedBy`·`OPERATOR_CLOSED`), 출금 Pool 문구, FAILED 상태 추가(DROPPED 뜻 좁힘), 고른 출금 주소의 잔고가 모자라면 채워질 때까지 REQUESTED로 기다림(`from`은 접수 때 정해져 바뀌지 않음), `tid`로 송금 조회 API 추가(`GET /transactions?tid=`), 내부 이동 요청이 같은 네트워크 묶음으로 바뀜(`network`·`from`·`to` 하나 + 이동 목록 1~10개), 한 거래 여러 이동(같은 거래 안 이벤트 순서 없음, `txHash` 참고용).
- 정하지 않음: 벤더 시험 자원 정리, 회수 중 503이 길 때 경보 기준, 운영 Fireblocks 쓰기 한도, 끝날 길 없는 송금 보류 처리(운영 설계).
- 송금 표 설계 때 정할 것: 벤더 응답 기록 표 크기 — 제출·벤더 송금 조회 응답은 늘 남기고, 상태 확인 응답은 상태·판단 칸이 바뀔 때만 남김, 보관 기간 지나면 지움(방법은 DBA와). 원문 전체를 둘지·비밀 가리기도 그때. `tid` 조회용 인덱스도 그때. 송금 상태 확인 간격도 그때 — 웹훅(송금 재확인 요청)이 확인을 앞당기므로 주기 조회는 웹훅 놓침 대비로 길게.
