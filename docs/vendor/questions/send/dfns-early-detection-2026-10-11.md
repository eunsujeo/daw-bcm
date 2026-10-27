# Dfns 문의 — Ethereum·Base 입금 조기 감지와 Confirmation Delay (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [dfns-early-detection-2026-10-11.en.md](dfns-early-detection-2026-10-11.en.md). 원장: [webhooks.md DQ-38](../webhooks.md) · [finality.md DQ-03](../finality.md) · [onprem.md DQ-25](../onprem.md).
> 상태: 준비됨(2026-10-11 사용자 "이건 물어봐야겠다"), 보내지 않음.
> (2026-10-13) 보내지 않기로 함 — dfns-combined-2026-10-13.md로 정리(남긴 질문은 거기에, 뺀 이유도 거기에).
> 배경:
> - Automate Deposits 문서: `wallet.blockchain_event.transfer.included`(status Included)는 early detection을 지원하는 네트워크에서 블록에 들어가자마자 온다. Supported Networks 표의 Early detection은 Bitcoin·Bitcoin Cash·Dogecoin·Ethereum Classic·Litecoin만 Yes이고 Ethereum·Base는 표시가 없다.
> - 직접 시험(묶음 G 실행 4, 2026-10-11, SaaS EthereumSepolia): 모든 이벤트(`*`)를 구독한 웹훅에 transfer.included는 0건, detected만 Confirmed로 블록 뒤 약 1~2.5분에 왔다([dfns-direct-test-2026-10-10-g.md](../dfns-direct-test-2026-10-10-g.md) R10). 바깥(Fireblocks vault)에서 보낸 입금도 같았다(묶음 K, [dfns-direct-test-2026-10-11-k.md](../dfns-direct-test-2026-10-11-k.md) R1 — detected 1건, 블록 뒤 약 55초).
> - 같은 표의 Confirmation Delay는 Ethereum 12블록·Base 10블록이다. BCM은 Confirmed를 정산(입금완료)으로 쓰므로 Delay ≥ 그 네트워크 finality가 운영 전제다(finality.md DQ-03, 배포 전 점검 목록 1).
> - 사용자가 말한 이유: 고객에게 "입금 중" 상태를 먼저 보여 주고 싶다(DAWBC 흐름 — 입금중·입금완료 두 단계).

### 본문

---

Ethereum과 Base 입금 알림에 대해 세 가지 여쭙습니다. 고객에게 확정 전 "입금 중" 상태를 먼저 보여 주고, Confirmed는 정산으로 쓰려고 합니다.

1. Ethereum과 Base에서 Confirmed 전에 들어온 입금을 고객에게 보여 주려면 어떤 방법을 권하시나요?

2. Supported Networks 표에서 Ethereum과 Base는 Early detection이 표시되어 있지 않고, EthereumSepolia에서 모든 이벤트를 구독해 시험했을 때도 같은 조직 지갑끼리 보낸 입금과 바깥(다른 커스터디)에서 보낸 입금 모두 wallet.blockchain_event.transfer.included는 오지 않고 wallet.blockchainevent.detected(Confirmed)만 왔습니다. Ethereum과 Base에서 이 웹훅을 받을 방법(설정이나 온프렘 옵션)이나 지원 계획이 있나요?

3. 온프렘에서 네트워크별 Confirmation Delay를 저희가 정할 수 있나요? Confirmed를 정산으로 쓰려면 Ethereum은 finality 이상으로 두어야 해서 확인이 필요합니다. 이 값이 바뀌면 release 노트 등으로 미리 알려 주시는지도 알려 주세요.

답변이 어느 배포 모델·platform release에 해당하는지도 함께 알려 주세요.

---
