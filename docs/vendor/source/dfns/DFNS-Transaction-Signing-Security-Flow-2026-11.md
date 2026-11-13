<!-- 원문: Dfns 제공 PDF "Transaction Signing Security Flow"(1쪽 그림, PDF 생성 2026-11-04, 원본 파일명 "Transaction-Signing-Security-Flow-Revised.pdf"). 로컬 저장 2026-11-13.
     원본 PDF는 저장소에 커밋하지 않는다(로컬 docs/vendor/source/dfns/에만 둠). 원문에 기밀 표기 있음(옮기지 않음).
     원문 하단 문구에 다른 은행 이름이 있어 [Other customer]로 가렸다. 다른 은행용으로 만든 그림을 다시 쓴 문서다.
     pdftotext로 추출한 글자를 쪽 렌더 이미지와 맞춰 순서를 정했고, 요약·번역·해석은 넣지 않았다. 그림 속 글자를 단계 번호 순서대로 목록으로 옮겼다(왼쪽 곁가지·오른쪽 차단 상자는 해당 단계 아래에 적음).
     한글 번역본: DFNS-Transaction-Signing-Security-Flow-2026-11.ko.md -->

<!-- Page 1 (1쪽, 인쇄 번호 없음) -->

TRANSACTION SIGNING

# Transaction Signing Security Flow

Compliance control pipeline: intent creation to onchain broadcast

1. **Transaction Request** — User initiates transfer via API
2. **Intent Created** — Server constructs the transaction intent: recipient, amount, chain, asset. UI cannot alter it after creation.
   - 오른쪽 설명: Server-side construction / UI is an API client, not a trust boundary
3. **WebAuthn Passkey Signs Intent** — Hardware-bound passkey signs intent as cryptographic proof of approval. Cannot be phished, replayed, or exported.
   - 오른쪽 상자: Blocks phishing
4. **Permission and Authorization Engine** — Every endpoint has specific read/write permissions. Granular authorization system configurable to compliance and security requirements of each customer.
   - 오른쪽 상자: Blocks privilege escalation
5. **Policy Engine** — Pre-execution evaluation. Every action checked before signing. Fail-closed: unknown recipients blocked, not skipped.
   - 왼쪽 곁가지: Amount limits / Velocity limits / Whitelist (fail-closed) / Time-of-day / Quorum
   - 오른쪽 상자: Blocks governance attack
6. **Compliance Prescreening** — AML, sanctions, and Travel Rule checks before signing. All providers fail-closed: screening blocks by default, not skips.
   - 왼쪽 곁가지: Chainalysis / Scorechain / Global Ledger / Notabene Travel Rule
   - 오른쪽 상자: Blocks illicit flows
   - 6 → 7 화살표 글자: Create transaction bytes using transfer details and chain data
7. **Governance Engine Validation** — Merkle tree integrity, permission check, rule validation. Independent signing key verifies database state against intent.
   - 오른쪽 상자: Blocks tampering
8. **Tier?** (갈림 마름모)
   - 왼쪽: **HSM Cold Signing** — Air-gapped | On-premise — 95% of customer assets
   - 오른쪽: **MPC Ceremony** — Distributed threshold signing — 5% operational tier
9. **Validation Gate** — Last-mile check before onchain broadcast
10. **Onchain Broadcast** — Signed transaction submitted to network

범례: Control flow(보라 화살표) · Signing output(초록 화살표) · Rejection gate(분홍 상자)

Source flow reproduced for discussion. Allocation and validation scope to confirm for [Other customer].
