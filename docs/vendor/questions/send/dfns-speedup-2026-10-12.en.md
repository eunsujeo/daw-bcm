# Question to Dfns — final signal and timestamps of a sped-up transfer (Slack)

> Internal note (Korean original: [dfns-speedup-2026-10-12.md](dfns-speedup-2026-10-12.md); ledger: [submission.md DQ-18](../submission.md), [onprem.md DQ-27](../onprem.md)). Paste the block between the `---` lines.
> Status: ready (user 2026-10-12), not sent.
> (2026-10-13) Not to be sent — superseded by dfns-combined-2026-10-13.en.md.

### Message

---

We have four questions about transfers that used Speed Up Transfer. We plan to use it to resend withdrawals with a higher fee, and we need to determine automatically when and how a sped-up transfer ended.

1. When the Speed Up transaction is included in a block, does the original transfer (Get Transfer) change to Confirmed? In our sandbox test, the Speed Up transaction received wallet.transaction.confirmed, but the original transfer we read right after the speed-up was Broadcasted with the original txHash, and during about 30 minutes of watching no wallet.transfer.confirmed or failed arrived for it. In this case, what is the official signal that the transfer has completed? Can we treat the transfer as completed when the transaction referenced by replacementId is Confirmed?

2. If the original transaction is included first, when and in what state does the Speed Up transaction end? In our test the original transfer became Confirmed, and the losing Speed Up transaction only received wallet.transaction.failed ("nonce too low") about three and a half hours later. We'd like to know whether a failure notification always arrives for the losing transaction, and within what time, so that we don't hold the withdrawal result for too long.

3. For a sped-up transfer, do the txHash, dateBroadcasted and dateConfirmed in Get Transfer refer to the original transaction or the Speed Up transaction? We want to put the transaction that was actually included, and its time, in our events.

4. Can Speed Up be called more than once for the same transfer? If so, does replacementId point to the latest transaction? Please also let us know whether calling it again after a lost response creates only one transaction (idempotent). We want to avoid duplicate transactions when a response is lost, and to track the chain of replacements correctly if we speed up more than once.

Please also tell us which deployment model and platform release your answers apply to.

---
