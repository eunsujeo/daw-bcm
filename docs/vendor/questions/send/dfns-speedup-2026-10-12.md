# Dfns 문의 — Speed Up 한 전송의 최종 신호와 시각 (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [dfns-speedup-2026-10-12.en.md](dfns-speedup-2026-10-12.en.md). 원장: [submission.md DQ-18](../submission.md) · [onprem.md DQ-27](../onprem.md).
> 상태: 준비됨(2026-10-12 사용자 '추천대로 진행' — M3-A 가속 Dfns 확정의 관문), 보내지 않음.
> (2026-10-13) 보내지 않기로 함 — dfns-combined-2026-10-13.md로 정리(남긴 질문은 거기에, 뺀 이유도 거기에).
> 배경(직접 시험, SaaS sandbox·Sepolia — 근거 DFNS-TX-07·DFNS-TX-11):
> - 묶음 N(ETH): Speed Up 거래(별도 `SpeedUpTransaction`)가 이겨 확정됐는데, 가속 뒤 저장된 원 전송 조회는 `Broadcasted`·원 txHash·`replacementId`였다(마지막 원 응답 23:08:02Z). 약 30분 관찰이 끝날 때까지 원 전송의 `wallet.transfer.confirmed`·`failed`는 사건 목록에 없었고 시험은 미종결(leftPending)로 끝났다([replace-direct-test-2026-10-12-n.md](../replace-direct-test-2026-10-12-n.md) R6).
> - 묶음 O(USDC): 원 전송이 이겨 `Confirmed`·원 txHash·`replacementId`(진 가속)였고, 진 가속 거래는 약 3시간 32분 뒤 `wallet.transaction.failed`("nonce too low")가 왔다([token-direct-test-2026-10-12-o.md](../token-direct-test-2026-10-12-o.md) R9).
> - 쓰임: BCM은 가속한 Dfns 송금을 확정·실패로 자동 판단하지 못하고 보류한다(ADR-0044, 설계 13절 미정 항목). 이 답이 그 관문이다.

### 본문

---

Speed Up Transfer를 쓴 전송에 대해 네 가지 여쭙습니다. 출금에서 수수료를 올려 다시 보내는 기능으로 쓰려는데, 가속한 전송이 언제 어떻게 끝났는지를 자동으로 판단해야 해서 확인이 필요합니다.

1. Speed Up 거래가 블록에 들어갔을 때 원 전송 객체(Get Transfer)는 Confirmed로 바뀌나요? 저희 sandbox 시험에서는 Speed Up 거래는 wallet.transaction.confirmed가 왔는데, 가속 직후 조회한 원 전송은 Broadcasted·원 txHash였고, 약 30분 지켜보는 동안 원 전송의 wallet.transfer.confirmed·failed는 오지 않았습니다. 이 경우 전송이 끝났다는 공식 신호는 무엇인가요? replacementId가 가리키는 거래가 Confirmed면 그 전송이 완료된 것으로 봐도 되나요?

2. 원 거래가 먼저 블록에 들어가면 Speed Up 거래는 언제 어떤 상태로 끝나나요? 저희 시험에서는 원 전송이 Confirmed가 되고, 진 Speed Up 거래는 약 3시간 반 뒤에야 wallet.transaction.failed("nonce too low")가 왔습니다. 진 거래의 실패 알림이 항상 오는지, 얼마 안에 오는지 알고 싶습니다. 송금 결과를 너무 오래 미루지 않으려고 합니다.

3. Speed Up 한 전송에서 Get Transfer의 txHash·dateBroadcasted·dateConfirmed는 원 거래와 Speed Up 거래 중 어느 쪽 값인가요? 실제로 블록에 들어간 거래와 시각을 이벤트에 실으려고 합니다.

4. 같은 전송에 Speed Up을 여러 번 부를 수 있나요? 그때 replacementId는 마지막 거래를 가리키나요? 응답을 받지 못했을 때 다시 불러도 거래가 하나만 생기는지(멱등)도 알려 주세요. 응답을 잃었을 때 이중 거래를 만들지 않고, 여러 번 가속하게 되면 대체 거래를 정확히 이어 추적하려고 합니다.

답변이 어느 배포 모델·platform release에 해당하는지도 함께 알려 주세요.

---
