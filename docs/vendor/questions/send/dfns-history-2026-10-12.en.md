# Question to Dfns — Wallet History completeness, paging and Org history (Slack)

> Internal note (Korean original: [dfns-history-2026-10-12.md](dfns-history-2026-10-12.md); ledger: [webhooks.md DQ-29](../webhooks.md)). Paste the block between the `---` lines.
> Status: ready (user 2026-10-12), not sent.
> (2026-10-13) Not to be sent — superseded by dfns-combined-2026-10-13.en.md.

### Message

---

Following your 2026-10-01 answer on Wallet History (Wallet History is the source of truth for reconciliation, retention is unlimited, keyset paging in descending blockNumber order, and the Org history range uses on-chain block time), we have three more questions. We recover missed webhooks from failed events in List Webhook Events, and we'd like to use Wallet History reconciliation to cover what that can't.

1. Does Wallet History include every transfer, even one for which no webhook event was created? In our sandbox tests, Wallet History and wallet.blockchainevent.detected were the same set with the same values for the periods when we had a webhook. We'd like to know whether a webhook event can fail to be created, and if so, whether the transfer still appears in Wallet History. Whether reconciliation can close this gap depends on this.

2. How long is a nextPageToken valid, and can it be reused? If a new transfer happens while we are paging, can items be skipped or duplicated? We plan to read the full history periodically, so we need to know that a deposit arriving mid-read won't be missed.

3. Does List Org Wallet History return the same set of transfers, with the same guarantees (questions 1 and 2), as the per-wallet Wallet History? We'd like to use Org history to reconcile by time range regardless of the number of wallets. In our tests the rows matched.

Please also tell us which deployment model and platform release your answers apply to.

---
