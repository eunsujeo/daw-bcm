# 문의 — 우리 지갑끼리 이동할 때 보낸 쪽·받는 쪽의 이동 번호 (Fireblocks·Dfns, Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [internal-move-2026-10-13.en.md](internal-move-2026-10-13.en.md)(벤더별 두 덩어리). 원장: [webhooks.md FQ-24·DQ-39](../webhooks.md).
> 상태: 준비됨(2026-10-13 사용자 — M3-B (나) 목록 N2·N4를 vendor-qa가 맡음), 보내지 않음.
> (2026-10-13) 보내지 않기로 함 — dfns-combined-2026-10-13.md로 정리(남긴 질문은 거기에, 뺀 이유도 거기에).
> 배경:
> - M3-B 내부 이동(델타정산)은 BCM 주소에서 BCM 주소로 보낸다. 받는 쪽에도 입금 관찰이 생기므로, 같은 이동인지 맞춰서 입금 이벤트를 내지 않으려 한다(ADR-0044 U12 ② 자동 대조). 그 관문이 "보낸 쪽과 받는 쪽의 이동 번호가 같다"는 벤더 근거다.
> - 직접 시험(묶음 O T14, Sepolia USDC): Fireblocks vault → vault(ONE_TIME_ADDRESS)에서 보낸 거래와 들어온 거래의 `blockchainIndex`가 같았고 영수증 logIndex와 같았다. 들어온 거래 source.type은 UNKNOWN. Dfns 지갑 → 지갑에서 Out·In 사건의 `index`가 같았다(근거 FB-TX-28·DFNS-HIST-07, direct-test — 보장이 아님).
> - 공개 문서에는 두 값이 같다는 말이 없다(M3-B 계획 N2), Fireblocks vault 사이 이동에서 들어온 거래가 따로 생기는지도 없다(N4).

### 본문 — Fireblocks

---

같은 workspace의 vault끼리 토큰(ERC-20)을 보낼 때에 대해 두 가지 여쭙습니다. 저희 서비스는 보낸 쪽과 받는 쪽 기록을 같은 이동으로 맞춰서, 받는 쪽이 고객 입금으로 잘못 처리되지 않게 하려고 합니다.

1. vault A에서 vault B의 주소로 보낼 때(목적지 ONE_TIME_ADDRESS), 보내는 거래와 별도로 vault B에 들어온 거래가 항상 하나 생기고 두 거래의 txHash가 같나요? 목적지를 VAULT_ACCOUNT로 지정할 때도 같은지 알려 주세요. 저희 시험에서는 ONE_TIME_ADDRESS로 보냈을 때 들어온 거래가 따로 생겼고 source.type은 UNKNOWN이었습니다.

2. 그때 보내는 거래와 들어온 거래의 blockchainIndex는 항상 같은 값인가요(체인의 Transfer 로그 번호)? 저희 시험에서는 같았습니다. 블록이 바뀌어 다시 포함될 때도 두 쪽이 함께 새 값으로 바뀌는지 알고 싶습니다. 이 값으로 두 기록을 맞추려 합니다.

답변이 어느 workspace 설정이나 버전에 해당하는지도 함께 알려 주세요.

---

### 본문 — Dfns

---

같은 organization의 지갑끼리 토큰(ERC-20)을 보낼 때에 대해 여쭙습니다. 저희 서비스는 보낸 쪽과 받는 쪽 기록을 같은 이동으로 맞춰서, 받는 쪽이 고객 입금으로 잘못 처리되지 않게 하려고 합니다.

보낸 지갑의 Out 사건과 받은 지갑의 In 사건(wallet.blockchainevent.detected와 Wallet History)에서 index는 항상 같은 값인가요? 저희 sandbox 시험에서는 같았습니다. index가 체인의 무엇(예: Transfer 로그 번호)에서 오는지, 블록이 바뀌어 다시 포함될 때 두 쪽이 함께 바뀌는지도 알려 주세요. 이 값으로 두 기록을 맞추려 합니다.

답변이 어느 배포 모델·platform release에 해당하는지도 함께 알려 주세요.

---
