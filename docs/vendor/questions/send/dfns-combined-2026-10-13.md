# Dfns 문의 — 모아 보내기 (Slack, 한글 검토본)

> 내부 메모 — 영문 발송본: [dfns-combined-2026-10-13.en.md](dfns-combined-2026-10-13.en.md). 보내지 않은 Dfns 문안을 한 메시지로 합치고(사용자 2026-10-13 "Dfns 질문은 한번에"), 함께 검토해 실측으로 처리할 수 있는 것은 뺐다(사용자 2026-10-13 — 실측대로 설계·구현).
> - 남긴 것: 1번 조기 감지 웹훅이 오는 경우(DQ-38 — 문구는 사용자 수정), 2번 온프렘 Confirmation Delay(DQ-03·DQ-25).
> - 뺀 것과 이유:
>   - 가속 전송의 최종 신호·진 가속의 실패 알림(DQ-18): 실측대로 처리 — 원 전송의 replacementId가 가리키는 가속 거래가 Confirmed면 확정(묶음 N R6, DFNS-TX-07), 원 전송이 Confirmed면 원 거래로 확정(묶음 O R9, DFNS-TX-11). 확정 시각은 이긴 쪽 객체의 dateConfirmed — 가속 거래가 이긴 경우 그 웹훅 본문에 dateConfirmed가 있었다(묶음 N R9).
>   - 가속 여러 번·응답 유실 때 다시 부르기(DQ-18 4번): 가속은 한 번(U9) — 다시 부르기의 멱등은 직접 시험으로 본다.
>   - 지갑끼리 이동의 index 일치(DQ-39): 실측대로(묶음 O R4, DFNS-HIST-07) — 어긋나면 받는 쪽 보류(안전한 쪽).
>   - Wallet History 빠짐없음·페이지·Org 이력(DQ-29): 웹훅과 이력은 같은 벤더 기록이라 답이 와도 남는 위험이 크게 줄지 않음 — 벤더 기록 누락은 온체인 대사로 메운다(사용자 2026-10-13).
> 상태: 보냄(2026-10-14, 사용자 — 2026-10-01 설계 후속 회신 스레드에 이어서).

### 본문

---

오랜만에 이 스레드에 이어 여쭙습니다. 입금 웹훅과 온프렘 Confirmation Delay에 대해 두 가지 질문이 있습니다.

1. wallet.blockchain_event.transfer.included는 어떤 경우에 오나요? EthereumSepolia에서 모든 이벤트를 구독해 시험했을 때는 같은 조직 지갑끼리 보낸 입금과 바깥(다른 커스터디)에서 보낸 입금 모두 이 웹훅이 오지 않고 wallet.blockchainevent.detected(Confirmed)만 왔습니다. 고객에게 확정 전 "입금 중"을 먼저 보여 주려고 해서, 이 웹훅을 받을 수 있는 경우를 알고 싶습니다.

2. 온프렘에서 네트워크별 Confirmation Delay를 저희가 정할 수 있나요? Confirmed를 정산으로 쓰려면 Ethereum은 finality 이상이어야 합니다. 이 값이 바뀌면 release 노트 등으로 미리 알려 주시나요?

답변이 어느 배포 모델·platform release에 해당하는지도 함께 알려 주세요.

---
