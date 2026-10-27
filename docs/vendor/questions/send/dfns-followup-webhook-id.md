# Dfns 되묻기 — 웹훅 중복을 거르는 id (Slack, 업그레이드 답 스레드)

> **보내지 않음(2026-10-01 사용자 결정) — 답이 와도 설계가 바뀌지 않는 확인 질문이라 담당자 피로를 줄이려고 보내지 않는다. 필요하면 온프렘 운영 워크숍에서 확인한다.**

> 지금 설계로 처리한다. 중복은 architecture 4.2의 관찰 층 키로 거른다 — 벤더 엔티티는 (providerOrigin, entityKind, entityId, providerStatus), 체인 사건은 (network, txHash, index, wallet, direction, asset)이고, index가 없는 체인 사건은 자동 처리하지 않고 격리한다(DQ-09). 놓친 웹훅 가운데 온체인 이동은 Wallet History 대사로 후보를 찾고, 그 밖의 사건(전송 Requested·Failed, 서명, 정책, 지갑 생성 등)은 해당 엔티티를 조회해 복구한다. 사건 식별이 부족하면 DQ-09에 따라 격리한다. Wallet History의 완전성·페이지 일관성·온프렘 범위는 DQ-29와 대상 release 확인 전까지 미확정이라 대사 결과를 자동 반영하지 않는다.

> 2026-10-01 고쳐 씀(사용자): "말씀과 문서가 다르다"는 구조는 따지는 질문처럼 읽힐 수 있어, 문서로 이해한 것과 우리가 할 방식을 먼저 밝히고 맞는지 확인받는 형식으로 바꿨다. 문서에 이미 있는 것(재시도마다 새 ID·같은 data, retryOf는 직전 실패 이벤트, 소진은 nextAttemptDate 없음, 수동 재시도 endpoint 없음, 기록 31일)은 다시 묻지 않는다. dead-letter queue 재처리·보관은 뺐다 — 필요하면 온프렘 운영 워크숍에서 묻는다.
> 감사 인사는 먼저 보내는 [dfns-thanks-2026-10-01.md](dfns-thanks-2026-10-01.md) 답장 2에 있어, 이 문안의 첫 문장에서는 뺐다.
> 내부 메모 — 다른 Dfns 담당자가 업그레이드 동작을 답한 환경·도구 스레드에 단다. 영문판 [dfns-followup-webhook-id.en.md](dfns-followup-webhook-id.en.md)의 `---` 사이 블록을 붙인다.
> 이유: 업그레이드 답(DFNS-ANS-20)은 "웹훅이 중복될 수 있으니 event id로 거르라"고 했다. 그런데 공개 문서는 재시도마다 새 Webhook Event가 자기 고유 ID로 만들어진다고 한다(DFNS-WH-04, [Webhook Events](https://docs.dfns.co/api-reference/webhook-events) "Webhook Event Deliveries & Retries"). 어떤 id로 걸러야 같은 이벤트를 하나로 묶을 수 있는지가 BCM 수신 멱등의 기준이라 묻는다(DQ-07·DQ-09). (이력) 이 이유는 처음 판 기준이다. 처음 판의 2번은 dead-letter queue 항목의 온프렘 재처리·id·보관을 물었으나(DQ-28, 문서 리뷰 44차 Minor), 2026-10-01 확인 형식으로 고쳐 쓰면서 뺐다. 지금 판의 2번은 재시도가 끝난 온체인 이동을 Wallet History 대사로 찾는 방식이 맞는지 확인하는 질문이다.

---

웹훅 중복에 대한 조언을 어떻게 적용할지 확인하고 싶습니다.

1. 중복 거르기 (DQ-07)
문서를 보면 재시도마다 data는 같고 Webhook Event ID만 새로 붙어서, data 안의 대상 값(예: 전송 id와 그 상태, 체인 사건이면 txHash와 index)으로 중복을 거르려 합니다. 이 방식이 권하시는 방식이 맞을까요? 또 pod가 넘겨받으면서 다시 보낸 웹훅은 같은 Webhook Event ID를 쓰나요?

2. 끝내 전달되지 않은 이벤트 (DQ-28)
자동 재시도가 끝난 웹훅 가운데 온체인 이동은, 대사의 기준이라고 하신 Wallet History로 찾고, 그 밖의 사건은 해당 엔티티를 조회해 되찾으려 합니다. 온프렘에서도 이 방식을 권하시나요?

---
