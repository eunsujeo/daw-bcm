# Dfns 1차 질문 (Slack, 2026-09-29)

> 내부 메모 — 첫 대화라 환경·도구 4건(질문 ID 5개, DQ-21·DQ-10은 한 항목으로 묶음)만 보낸다. Slack에는 인사말을 본 메시지로 남기고, 이 4건을 스레드 답글로 단다. 설계 질문 5건은 회신 뒤 [dfns-followup-design.md](dfns-followup-design.md)로 따로 보낸다. 영문판 [dfns-first-contact.en.md](dfns-first-contact.en.md)의 `---` 사이 블록을 하나씩 붙인다(링크는 옮기면서 정리).
> 첫 대화용으로 어조를 다듬어 **문장은 정본과 다르다.** DQ-10·DQ-21·DQ-01·DQ-32·DQ-30은 정본의 일부만 묻는다 — DQ-10 ①~③(확정·멱등·이벤트 필드), DQ-21의 OpenAPI 명세 요청, DQ-01 ①(Maven Central·semver), DQ-32 ②(운영 노드 전환), DQ-30의 DR·노드·secret runbook 유무와 ②③은 2단계에서 묻는다. 나머지 질문은 전체 목록([dfns-2026-09-28.md](dfns-2026-09-28.md), 1차 ID는 "1차 질문", 설계 후속 ID는 "설계 후속" 표시)이다.

### 본 메시지 — 인사

---

안녕하세요, Blockchain Infra 담당자입니다. 만나서 반갑습니다. 앞으로 잘 부탁드립니다.

저희는 수탁 지갑 백엔드를 Dfns full on-premise(Enterprise AWS-Native 백엔드)와 자체 운영 노드(Ethereum·Base, 테스트넷 포함) 환경에 연동하려고 합니다. 주 언어는 Kotlin이라 Java SDK를 사용할 예정입니다.

설계를 시작하기 전에 확인하고 싶은 것이 몇 가지 있어, 먼저 환경·도구 관련 질문을 이 스레드에 남기겠습니다. 답변이 SaaS와 온프렘 중 어느 쪽 기준인지, 어느 release 기준인지도 함께 알려 주시면 큰 도움이 됩니다. (질문 옆 괄호 안 ID는 저희 내부 참조용입니다.)

---

### 스레드 답글 — 환경·도구

---

환경·도구

1. 공개 문서와 온프렘의 차이 (DQ-21, DQ-10)
공개 문서(docs.dfns.co)는 어느 release를 기준으로 쓰였는지 알 수 있을까요? 저희가 배포할 AWS-Native 온프렘(release ≥ 1.935)에서 공개 문서와 다르게 동작하는 부분이 있다면 알려 주실 수 있을까요?
참고: Dfns 제공 자료 「On-Premise Deployment Overview v1.0」 p.07·p.11·p.17 · Dfns 제공 자료 「Deployment Backends (Baseline vs AWS Native) v1.0」 p.02 · Deployment Models https://docs.dfns.co/advanced/deployment-models · Supported Networks https://docs.dfns.co/networks · Idempotency https://docs.dfns.co/api-reference/idempotency · Get Wallet History https://docs.dfns.co/api-reference/wallets/get-wallet-history

2. Java SDK (DQ-01)
주 언어가 Kotlin이라 Java SDK(dfns-sdk-java)로 연동하려 합니다.
① SDK가 Beta에서 벗어나는 일정이 있을까요? 그 전까지 프로덕션 사용은 어느 수준까지 지원해 주시나요?
② 온프렘 release에 맞춰 어떤 SDK 버전(또는 커밋)을 쓰면 될까요? Kotlin에서 쓸 때 알려진 제약이 있을까요?
참고: Java SDK https://docs.dfns.co/sdks/backend/java · dfns-sdk-java https://github.com/dfns/dfns-sdk-java

3. 노드 준비 전 진행 방법 (DQ-32)
저희 인프라에 노드를 구축하는 데 시간이 조금 걸려, 단계별로 진행하고 싶습니다. 개발·검증 단계에서는 저희가 직접 띄운 로컬 테스트넷 노드(Sepolia, 그리고 Sepolia를 L1으로 쓰는 Base Sepolia)를 연결해도 될까요?
참고: Dfns 제공 자료 「On-Premise Deployment Overview v1.0」 p.13·p.14·p.16 · Supported Networks https://docs.dfns.co/networks · Nodes and clients https://ethereum.org/en/developers/docs/nodes-and-clients/ · Run a Base Node https://docs.base.org/base-chain/node-operators/run-a-base-node

4. 배포 handbook·runbook (DQ-30)
귀사의 온프렘 개요 문서(On-Premise Deployment Overview)에 배포 번들에는 deployment handbook과 주제별 runbook이 포함된다고 되어 있습니다. 저희는 지금 공개 문서와 공유해 주신 개요 자료로 검토하고 있고, 백엔드는 AWS-Native를 1순위로 보면서 Baseline도 함께 검토하고 있습니다. 설계를 자세히 검토할 수 있도록 두 백엔드(AWS-Native·Baseline)의 handbook과 runbook을 미리 볼 수 있을까요?
참고: Dfns 제공 자료 「Deployment Backends (Baseline vs AWS Native) v1.0」 p.02·p.03 · Dfns 제공 자료 「On-Premise Deployment Overview v1.0」 p.02·p.11·p.15·p.17

감사합니다!

---
