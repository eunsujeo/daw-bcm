# Dfns — 12블록 확인 후속 문의 (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [dfns-12block-followup-2026-10-17.en.md](dfns-12block-followup-2026-10-17.en.md).
> 상태: 보냄(2026-10-17, 사용자 — 같은 스레드, 2026-10-16 조기 감지 후속 문의의 회신에 이어서). 회신 받음(2026-10-19, 아래).

### 받은 회신(2026-10-17) — 요약

- Ethereum은 12블록(3분 미만)에서 확인하므로 그때까지 웹훅 이벤트를 받는다.
- 조기 감지를 Ethereum·Base에 켤 수 있는지·계획은 직접 답하지 않았다. 12블록이 Ethereum finality(약 15분)보다 짧다는 점에도 답하지 않았다.

### 보낸 문안 — 뜻

- 12블록·약 3분 안에 웹훅이 온다는 점은 이해했다.
- 걱정은 12블록이 finality(약 15분 — [ethereum.org Single slot finality](https://ethereum.org/roadmap/single-slot-finality/))보다 짧은데 Confirmed를 최종 정산으로 쓴다는 것.
- 질문: 온프렘에서 네트워크별 Confirmation Delay를 직접 늘릴 수 있는가(예: Ethereum은 finalized 블록까지), 늘렸을 때도 블록 포함 시점에 미리 알림을 받아 15분 동안 입금 대기를 보여 줄 방법이 있는가.

### 받은 회신(2026-10-19) — 요약

- 온프렘에서는 확정 설정(custom finality)을 맞춤으로 정하는 것을 Dfns와 상의할 수 있다.
- 온프렘에서는 이것이 조기 감지(early detection)와 함께 모두 설정할 수 있다(fully configurable).
- 답하지 않은 것: 설정을 바꿀 때 이미 인덱싱 중인 거래에 어떻게 적용되는지, 조기 감지가 Ethereum·Base에서 어떤 이벤트로 오는지(`transfer.included` 등), SaaS 공개 값이 바뀔 때의 공지.
- 원문: [영문 발송본](dfns-12block-followup-2026-10-17.en.md)의 2026-10-19 회신.
