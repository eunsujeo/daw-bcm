# Fireblocks 문의 — 정체 거래 drop이 INVALID_FEE로 실패함 (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [fireblocks-drop-2026-10-27.en.md](fireblocks-drop-2026-10-27.en.md). 원장: [m5-policy.md FQ-27](../m5-policy.md).
> 상태: 준비됨(2026-10-27 사용자 '문안 만들어줘'), 보내지 않음.
> 배경(직접 시험, 테스트넷 workspace·Sepolia — 근거 FB-TX-44, 기록 [nonce-direct-test-2026-10-27.md](../nonce-direct-test-2026-10-27.md) R20·R21·R22): API drop 세 번(feeLevel HIGH, gasPrice 2, gasPrice 100)과 콘솔 drop 한 번이 모두 INVALID_FEE. 같은 정체 거래는 replaceTxByHash 가속으로 풀렸다.
> 보낼 때 거래 ID 하나를 붙인다(콘솔 drop 거래 또는 API drop 거래) — 문안에는 넣지 않았다.

### 본문

---

정체 거래를 drop하는 방법에 대해 여쭙습니다. 출금이 mempool에 걸렸을 때 돈을 보내지 않고 끝낼 수 있어야 해서, drop을 그 방법으로 쓰려고 합니다.

저희 테스트넷 workspace(Ethereum Sepolia)에서 수수료를 낮게 줘서 mempool에 걸린 USDC_ETH_TEST5_0GER 거래에 drop을 불렀습니다. drop 응답은 SUBMITTED와 새 txId, 정체 거래의 replacedTxHash를 돌려주었고, 금액 0의 ETH_TEST5 거래(출발과 목적지가 같은 vault)가 만들어졌습니다. 그런데 이 거래가 5~10초 안에 FAILED, 하위 상태 INVALID_FEE로 끝났고 txHash는 생기지 않았습니다. API에서 feeLevel HIGH, gasPrice 2, gasPrice 100으로 각각 불렀을 때와 콘솔의 Replace stuck transaction에서 Drop(Fast)을 눌렀을 때 모두 같았습니다. 그 vault에는 ETH가 0.045 정도 있었고, 같은 정체 거래는 replaceTxByHash로 가속하면 정상으로 풀렸습니다.

1. 이 경우 INVALID_FEE가 나는 이유가 무엇인가요? 예시 거래 ID를 함께 드립니다.

2. ERC-20 토큰 거래가 정체됐을 때도 drop을 쓸 수 있나요? 쓸 수 있다면 권장하는 호출 방법(feeLevel·gasPrice 등)을 알려 주세요. 쓸 수 없다면, 토큰 출금이 정체됐을 때 돈을 보내지 않고 끝내는 권장 방법이 무엇인지 알려 주세요.

답변이 메인넷에서도 같은지 함께 알려 주시면 감사하겠습니다.

---
