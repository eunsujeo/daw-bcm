# Dfns 문의 — ECDSA pre-signature 사용 조건 (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [dfns-presignature-2026-10-06.en.md](dfns-presignature-2026-10-06.en.md). 원장: [onprem.md DQ-36](../onprem.md).
> 상태: 보류(M3 설계 때 판단, 2026-10-06 사용자 결정), 보내지 않음.
> 배경:
> - Dfns 변경 기록(MPC signer v2.16.3)에 "ECDSA pre-signatures can no longer be used with HD derivation or raw signing"이 있고, validation gate 문서는 gate를 켜면 pre-signature를 쓰는 서명 요청을 거절한다고 하며, 그 이유로 signer가 그 요청의 키 식별 정보를 고객 handler에 줄 수 없다고 적는다(DFNS-SIGNER-01). HD 파생·raw signing에서 쓸 수 없는 이유는 변경 기록에 없다.
> - BCM은 계정마다 키 하나를 여러 EVM 네트워크 지갑에 같이 쓴다(ADR-0016). 이 키에서 pre-signature를 쓸 수 있는지는 문서에 없다.
> - 사용자 결정(2026-10-06): pre-signature에 대해 문의한다.

### 본문

---

ECDSA pre-signature에 대해 세 가지 여쭙습니다. 온프렘의 서명 지연과 validation gate 도입을 판단하려는 것이고, 저희는 계정 키 하나를 여러 EVM 네트워크 지갑에 같이 쓰는 구성이라 확인이 필요합니다.

1. 온프렘 MPC signer에서 ECDSA pre-signature는 기본으로 켜져 있나요? 끄거나 켤 수 있나요?

2. validation gate를 켜면 모든 ECDSA 서명이 pre-signature 없이 처리되나요? 그때 서명 지연은 어느 정도 늘어나나요?

3. 키 하나로 여러 EVM 네트워크 지갑을 만들어(signingKey.id) 쓰면, 그 키에서도 pre-signature를 쓸 수 있나요?

답변이 어느 배포 모델·platform release에 해당하는지도 함께 알려 주세요.

---
