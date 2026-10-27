# Dfns — 조기 감지 후속 문의 (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [dfns-early-detection-followup-2026-10-16.en.md](dfns-early-detection-followup-2026-10-16.en.md).
> 상태: 보냄(2026-10-16, 사용자 — 2026-10-01 스레드, 2026-10-14 모아 보내기의 1번 회신에 이어서).
> 회신(2026-10-17): 이 문의의 답은 다음 후속 문의 기록 [dfns-12block-followup-2026-10-17.md](dfns-12block-followup-2026-10-17.md)의 '받은 회신(2026-10-17)'에 있다(같은 스레드).

### 받은 회신(2026-10-16) — 요약

- Confirmation Delay와 `wallet.blockchain_event.transfer.included` 지원 네트워크는 [Supported Networks](https://docs.dfns.co/networks)에 있다.
- Bitcoin처럼 확인 2번에 20분 넘게 걸리는 네트워크에서는 조기 감지로 거래가 있을 수 있음을 미리 알리지만, Confirmation Delay를 다 채울 때까지 finality로 보지 않는다.
- 회신은 Ethereum·Base를 직접 말하지 않았다. 같은 표에서 두 네트워크(테스트넷 포함)는 Early detection 칸이 비어 있다 — BCM은 조기 감지를 기대하지 않는 것으로 해석한다(내부 해석, 벤더의 명시적 미지원 답 아님). 2026-10-14의 2번(온프렘 Confirmation Delay 설정·변경 공지)에는 답하지 않았다.

### 보낸 문안 — 뜻

- 답이 됐다: 지금 Ethereum·Base는 조기 감지가 없어 Confirmation Delay 뒤에만 입금을 받는다.
- 후속 질문: 우리는 Confirmed를 확정으로 쓰니 Ethereum은 finality(약 15분 — [ethereum.org Single slot finality](https://ethereum.org/roadmap/single-slot-finality/) "about 15 minutes")까지 기다려야 하고, 그러면 느린 네트워크가 되어 그동안 입금 대기를 보여 주고 싶다. Ethereum·Base에도 조기 감지를 켤 수 있는가, 계획이 있는가?
