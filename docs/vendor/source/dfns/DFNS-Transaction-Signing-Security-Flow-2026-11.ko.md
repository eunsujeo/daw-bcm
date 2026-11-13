<!-- 한글 번역본: DFNS-Transaction-Signing-Security-Flow-2026-11.md(원문 변환본)를 옮겼다. 원문과 다르면 원문이 맞다.
     번역만 했고 요약·해석·추가 설명은 넣지 않았다. 제품·기술 용어(WebAuthn, passkey, Policy Engine, Governance Engine, Validation Gate, MPC, HSM, Merkle tree 등)는 원어를 살렸다. -->

<!-- Page 1 -->

TRANSACTION SIGNING

# 거래 서명 보안 흐름

컴플라이언스 통제 파이프라인: intent 생성부터 온체인 브로드캐스트까지

1. **거래 요청** — 사용자가 API로 이체를 시작한다
2. **Intent 생성** — 서버가 거래 intent(수신자, 금액, 체인, 자산)를 만든다. 생성 뒤에는 UI가 바꿀 수 없다.
   - 오른쪽 설명: 서버 쪽 생성 / UI는 API 클라이언트일 뿐, 신뢰 경계가 아니다
3. **WebAuthn passkey가 intent에 서명** — 하드웨어에 묶인 passkey가 승인의 암호학적 증명으로 intent에 서명한다. 피싱·재사용(replay)·반출할 수 없다.
   - 오른쪽 상자: 피싱 차단
4. **Permission and Authorization Engine** — 모든 엔드포인트에 읽기·쓰기 권한이 따로 있다. 고객마다 컴플라이언스·보안 요구에 맞춰 설정할 수 있는 세분된 권한 체계.
   - 오른쪽 상자: 권한 상승 차단
5. **Policy Engine** — 실행 전 평가. 모든 동작을 서명 전에 확인한다. Fail-closed: 모르는 수신자는 건너뛰지 않고 막는다.
   - 왼쪽 곁가지: 금액 한도 / 속도(velocity) 한도 / 화이트리스트(fail-closed) / 시간대 / 정족수(quorum)
   - 오른쪽 상자: 거버넌스 공격 차단
6. **컴플라이언스 사전 검사** — 서명 전 AML·제재·Travel Rule 검사. 모든 제공자가 fail-closed: 검사는 건너뛰지 않고 기본적으로 막는다.
   - 왼쪽 곁가지: Chainalysis / Scorechain / Global Ledger / Notabene Travel Rule
   - 오른쪽 상자: 불법 흐름 차단
   - 6 → 7 화살표 글자: 이체 내용과 체인 데이터로 거래 바이트를 만든다
7. **Governance Engine 검증** — Merkle tree 무결성, 권한 확인, 규칙 검증. 독립된 서명 키가 DB 상태를 intent와 대조해 검증한다.
   - 오른쪽 상자: 변조 차단
8. **Tier?** (갈림 마름모)
   - 왼쪽: **HSM 콜드 서명** — 에어갭 | 온프레미스 — 고객 자산의 95%
   - 오른쪽: **MPC ceremony** — 분산 임계값 서명 — 5% 운영 tier
9. **Validation Gate** — 온체인 브로드캐스트 전 마지막 확인
10. **온체인 브로드캐스트** — 서명된 거래를 네트워크에 제출한다

범례: 제어 흐름(보라 화살표) · 서명 결과(초록 화살표) · 거절 지점(분홍 상자)

논의용으로 옮겨 그린 원본 흐름. 비율과 검증 범위는 [Other customer]에 맞춰 확인 필요.
