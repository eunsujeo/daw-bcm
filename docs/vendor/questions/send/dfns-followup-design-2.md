# Dfns 설계 후속 질문 2 (Slack, API 동작 회신 스레드)

> 내부 메모 — 설계 후속 회신 스레드([dfns-followup-2026-09-30.md](dfns-followup-2026-09-30.md) 답장 2에서 "더 여쭐 것이 생기면 이 스레드에 남기겠다"고 한 곳)에 단다. 영문판 [dfns-followup-design-2.en.md](dfns-followup-design-2.en.md)의 `---` 사이 블록을 붙인다.
> 순서: 1 = DQ-17·DQ-33(지갑 생성 복구, 지금 구현 중인 M1 범위), 2 = DQ-16(웹훅 서명 대상), 3 = DQ-29(누락 이벤트 복구). 문장은 정본과 다르다. 정본은 주제별 파일이다.
> 정본에서 뺀 것: DQ-17의 Archived 지갑 목록 포함 여부·동시 생성·지갑 멱등 지원 계획·지갑 status(Inactive·Archived) 의미, DQ-33 ③(정책 승인 대기 202 — 정책 활동 종류에 지갑 생성이 없어 내림), DQ-29의 nextPageToken 유효 기간·블록 번호로 거르기·기간 상한. 회신을 보고 필요하면 묻는다.
> 복구 방법은 저희 안(List Wallets 전체 조회 + externalId 대조, 확실하지 않으면 격리)을 먼저 말하지 않고 권장 방법만 묻는다. 목록 조회를 권하면 그때 반영 지연·페이지 일관성(DQ-17 ②·③)을 묻는다. 3번도 권장 방법을 먼저 묻고, 세부는 Wallet History를 쓸 경우로 둔다(List Webhook Events라는 다른 길도 있다).

---

이어서 API 관련 질문 세 가지를 더 여쭙니다.

1. 지갑 생성 응답을 받지 못했거나 오류가 왔을 때 (DQ-17·DQ-33)
출금의 externalId 같은 중복 방지(멱등) 장치가 지갑 생성에는 없어서, 응답을 받지 못하거나 오류를 받았을 때 지갑이 실제로 만들어졌는지 판단할 방법이 필요합니다. 이런 경우 권장하시는 복구 방법이 있을까요? 또 같은 externalId로 지갑을 두 번 만들면 거절되는지, 오류(4xx·5xx)를 돌려줬는데도 지갑이 만들어져 있을 수 있는 경우가 있는지, 반대로 지갑이 만들어지지 않았음을 보장하는 오류는 무엇인지 알려 주시면 좋겠습니다.
참고: Create Wallet https://docs.dfns.co/api-reference/wallets/create-wallet · List Wallets https://docs.dfns.co/api-reference/wallets/list-wallets · API Errors https://docs.dfns.co/api-reference/error-codes

2. 웹훅 서명 검증 대상 (DQ-16)
문서는 서명을 "HMAC of the received event payload"로 설명하지만, 공식 예제(Node JSON.stringify, Python json.dumps)는 파싱한 객체를 다시 직렬화해 서명을 계산합니다. 저희는 Kotlin(JVM)으로 받는데, 다시 직렬화하면 언어·라이브러리마다 키 순서나 숫자·문자 표기가 달라질 수 있습니다. 서명 대상이 HTTP 본문으로 보낸 바이트와 정확히 같아서 받은 본문 그대로 검증해도 되는지, 아니라면 서명할 때 쓰는 직렬화 규칙(키 순서, 공백, 비ASCII 문자와 큰 숫자 표기)이 무엇인지 궁금합니다.
참고: Webhooks https://docs.dfns.co/guides/developers/webhooks

3. 웹훅이 빠졌을 때 복구 (DQ-29)
웹훅을 받지 못했을 때 누락된 이벤트를 되찾는 권장 방법이 있을까요? Wallet History를 쓴다면, 웹훅 전달 성공 여부와 관계없이 NativeTransfer·ERC-20 이벤트가 빠짐없이 들어 있는지, 얼마나 오래된 이벤트까지 조회되는지 궁금합니다. 문서 본문은 "confirmed transactions only"라고 하는데 스키마는 Included도 허용해서 어느 쪽이 맞는지, 기본 정렬 순서는 무엇이고 페이지를 넘기는 사이 새 이벤트가 생기면 빠지거나 겹칠 수 있는지도 알려 주시면 좋겠습니다. 또 Organization 전체를 기간으로 조회하는 List Org Wallet History(startTime·endTime)도 같은 기준으로 쓸 수 있는지, 그 기간은 블록 시각과 인덱싱 시각 중 무엇 기준인지 궁금합니다.
참고: Get Wallet History https://docs.dfns.co/api-reference/wallets/get-wallet-history · List Org Wallet History https://docs.dfns.co/api-reference/wallets/list-org-wallet-history

감사합니다!

---
