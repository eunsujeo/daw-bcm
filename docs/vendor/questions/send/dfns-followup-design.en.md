# Design follow-up questions for Dfns (Slack, after the environment answers)

> Internal note (Korean original: [dfns-followup-design.md](dfns-followup-design.md)) — post in the same thread after the environment and tools questions are answered.
> Omitted from the source question DQ-13 ①: whether Transfer Asset and Broadcast Transaction share the same externalId space — the MVP only uses Transfer Asset for withdrawals. Kept in the Korean source file for the later (M5) sweep work.

---

Following up, here are a few questions about API behavior.

1. How far externalId prevents duplicate withdrawals, and for how long (DQ-13)
We plan to use externalId as the idempotency key for withdrawals. From the documentation, we understand that it is 1–50 characters, that reusing it on a different wallet returns 409, and that once a transfer reaches a terminal status (Confirmed, Failed, Rejected) the externalId is permanently bound to it.
① Can an externalId be used only once across the whole Organization (orgId)?
② Does it also hold with no time limit before a terminal status (Pending, Executing, Broadcasted)? Could resending the same request much later ever create a new transfer?
References: Idempotency https://docs.dfns.co/api-reference/idempotency · Transfer Asset https://docs.dfns.co/api-reference/wallets/transfer-asset

2. Checking a transfer by externalId after a lost response (DQ-05)
If we don't receive the withdrawal response, we don't know the transferId, so we'd like to check whether the transfer was created using the externalId we hold, without resending the request.
① Can we look up a transfer by externalId in List Transfers? If not, is it something you'd consider adding?
② If we currently need to scan the wallet's full transfer list, what is the default sort order? Can items be skipped or duplicated if new transfers are created while we page through?
③ Does a transfer appear in the list right after the request is accepted?
References: List Transfers https://docs.dfns.co/api-reference/wallets/list-transfers · Get Transfer https://docs.dfns.co/api-reference/wallets/get-transfer · Idempotency https://docs.dfns.co/api-reference/idempotency · dfns-sdk-java WalletsClient https://github.com/dfns/dfns-sdk-java/blob/aa54832889ec57388b3eed5390a183a1786b5098/src/main/java/co/dfns/sdk/wallets/WalletsClient.java

3. Finality for withdrawals (DQ-19)
We're planning to treat a withdrawal as final when we receive the on-chain event for the same transaction (wallet.blockchainevent.detected, direction: Out, status Confirmed), because the transfer request's Confirmed is described as "included in a block".
① Just to make sure we read this correctly: Transaction Monitoring describes the transfer request's Confirmed as "Successfully included in a block", while the wallet.transfer.confirmed webhook page says "confirmed on chain" and links to the per-network Confirmation Delay. Does the transfer request's Confirmed mean inclusion in a block, or that the Confirmation Delay has passed?
② Is the on-chain event emitted for every withdrawal, without exception?
③ What is the recommended key for linking the transfer request to that event (txHash or something else)?
④ Can wallet.transfer.confirmed and the on-chain event arrive in either order?
References: Transaction Monitoring https://docs.dfns.co/guides/developers/transaction-monitoring · Blockchain event detected https://docs.dfns.co/api-reference/wallets/blockchain-event-detected · Transfer confirmed https://docs.dfns.co/api-reference/wallets/transfer-confirmed

4. Reorgs after Confirmed (DQ-15)
After the Confirmation Delay has passed and we've received wallet.blockchainevent.detected with status Confirmed, could a reorg still remove the transaction or include it in a different block? If so, which event or status tells us? Or can we assume nothing is reverted once the delay has passed?
References: Supported Networks https://docs.dfns.co/networks · Automate Deposits https://docs.dfns.co/solutions/automate-deposits

5. Meaning of Failed and safe retries (DQ-04)
We'd like to confirm our understanding of Failed. Transaction Monitoring describes it as "signing/broadcast failed, or execution reverted on-chain", while the Idempotency page describes it as a failure after the transaction was included in a block. The answer decides whether we can safely resend a failed withdrawal.
① Which meaning applies to Failed in the API and webhooks?
② Is there a field that shows the failure happened before broadcast (e.g. no txHash or dateBroadcasted)?
③ Could a transaction reported as Failed still be mined later?
④ Up to which state is it safe to abort or cancel and then resend as a new request without risking a double withdrawal?
References: Transaction Monitoring https://docs.dfns.co/guides/developers/transaction-monitoring · Idempotency https://docs.dfns.co/api-reference/idempotency · Abort Transfer https://docs.dfns.co/api-reference/wallets/abort-transfer · Cancel Transfer https://docs.dfns.co/api-reference/wallets/cancel-transfer

---
