# Dfns 설계 후속 질문 (Slack, 환경·도구 회신 뒤)

> 내부 메모 — 1차 환경·도구 질문([dfns-first-contact.md](dfns-first-contact.md))에 회신이 온 뒤 같은 스레드에 단다. 영문판 [dfns-followup-design.en.md](dfns-followup-design.en.md)의 `---` 사이 블록을 붙인다.
> 첫 대화용으로 어조를 다듬어 문장은 정본과 다르다. 정본은 주제별 파일이다.
> 정본에서 뺀 것: DQ-13 ①의 "Transfer Asset과 Broadcast Transaction이 같은 externalId 공간을 쓰는가" — MVP 출금은 Transfer Asset만 쓰고 Broadcast Transaction 경로가 없어서다(ADR-0003에는 SDK 타입 언급만 있음). 후속(M5) Sweep처럼 Broadcast Transaction을 쓰게 될 때 물으려고 정본 DQ-13에는 남겼다.

---

이어서 API 동작 관련 질문 몇 가지를 남깁니다.

1. externalId로 중복 출금을 막을 수 있는 범위와 기간 (DQ-13)
출금 요청에 externalId를 중복 방지(멱등) 키로 쓰려 합니다. 문서에서 1~50자이고, 다른 지갑에 같은 값을 쓰면 409이며, 최종 상태(Confirmed·Failed·Rejected)가 되면 그 전송에 영구히 묶인다는 것을 확인했습니다.
① 같은 externalId는 Organization(orgId) 전체에서 한 번만 쓸 수 있나요?
② 최종 상태가 되기 전(Pending·Executing·Broadcasted)에도 기한 없이 유지되나요? 한참 뒤에 같은 요청을 다시 보내면 새 전송이 만들어질 수 있나요?
참고: Idempotency https://docs.dfns.co/api-reference/idempotency · Transfer Asset https://docs.dfns.co/api-reference/wallets/transfer-asset

2. 응답이 유실됐을 때 externalId로 전송 확인 (DQ-05)
출금 응답을 받지 못하면 transferId를 알 수 없어, 다시 보내지 않고 저희가 가진 externalId로 그 전송이 만들어졌는지 확인하고 싶습니다.
① List Transfers에서 externalId로 조회할 수 있을까요? 지금 없다면 추가해 주실 계획이 있으신가요?
② 지금은 지갑의 전송 목록을 끝까지 조회해야 한다면, 기본 정렬 순서는 무엇인가요? 페이지를 넘기는 사이 새 전송이 생기면 항목이 빠지거나 겹칠 수 있나요?
③ 요청이 접수된 직후 목록에 바로 나타나나요?
참고: List Transfers https://docs.dfns.co/api-reference/wallets/list-transfers · Get Transfer https://docs.dfns.co/api-reference/wallets/get-transfer · Idempotency https://docs.dfns.co/api-reference/idempotency · dfns-sdk-java WalletsClient https://github.com/dfns/dfns-sdk-java/blob/aa54832889ec57388b3eed5390a183a1786b5098/src/main/java/co/dfns/sdk/wallets/WalletsClient.java

3. 출금 확정 기준 (DQ-19)
출금은 같은 거래의 온체인 이동 이벤트(wallet.blockchainevent.detected, direction: Out, status Confirmed)를 받았을 때 확정으로 보려 합니다. 전송 요청의 Confirmed는 문서에서 "블록에 포함됨"으로 설명되어 있기 때문입니다.
① 저희가 제대로 읽었는지 확인하고 싶습니다. Transaction Monitoring은 전송 요청의 Confirmed를 "Successfully included in a block"으로, wallet.transfer.confirmed 웹훅 문서는 "confirmed on chain"으로 설명하며 네트워크별 Confirmation Delay를 안내합니다. 전송 요청의 Confirmed는 블록에 포함된 시점인가요, Confirmation Delay가 지난 시점인가요?
② 온체인 이동 이벤트는 출금마다 빠짐없이 발행되나요?
③ 전송 요청과 이 이벤트를 연결할 때 권장하는 키는 무엇인가요(txHash 등)?
④ wallet.transfer.confirmed와 이 이벤트가 순서를 바꿔 도착할 수 있나요?
참고: Transaction Monitoring https://docs.dfns.co/guides/developers/transaction-monitoring · Blockchain event detected https://docs.dfns.co/api-reference/wallets/blockchain-event-detected · Transfer confirmed https://docs.dfns.co/api-reference/wallets/transfer-confirmed

4. 확정 뒤 reorg (DQ-15)
Confirmation Delay가 지나 wallet.blockchainevent.detected(status Confirmed)를 받은 뒤에도 reorg로 거래가 빠지거나 다른 블록에 다시 포함될 수 있을까요? 그렇다면 어떤 이벤트나 상태로 알 수 있나요? 아니면 Delay가 지난 뒤에는 되돌려지지 않는다고 봐도 될까요?
참고: Supported Networks https://docs.dfns.co/networks · Automate Deposits https://docs.dfns.co/solutions/automate-deposits

5. Failed의 의미와 안전한 재시도 (DQ-04)
Failed의 의미를 저희가 바르게 이해했는지 확인하고 싶습니다. Transaction Monitoring은 "서명·브로드캐스트 실패 또는 온체인 revert"로, Idempotency 문서는 블록에 포함된 뒤의 실패로 설명합니다. 어느 쪽이냐에 따라 실패한 출금을 다시 보내도 되는지가 달라집니다.
① API와 웹훅의 Failed는 어느 의미인가요?
② 브로드캐스트 전에 실패했다는 것을 알 수 있는 필드가 있나요(txHash나 dateBroadcasted가 없는 경우 등)?
③ Failed로 보고된 거래가 나중에 채굴될 수 있나요?
④ 어느 상태까지는 abort·cancel 뒤 새 요청으로 다시 보내도 이중 출금이 되지 않나요?
참고: Transaction Monitoring https://docs.dfns.co/guides/developers/transaction-monitoring · Idempotency https://docs.dfns.co/api-reference/idempotency · Abort Transfer https://docs.dfns.co/api-reference/wallets/abort-transfer · Cancel Transfer https://docs.dfns.co/api-reference/wallets/cancel-transfer

---
