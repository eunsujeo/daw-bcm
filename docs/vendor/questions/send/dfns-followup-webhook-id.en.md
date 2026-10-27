# Follow-up to Dfns — which id to dedupe webhooks on (Slack, upgrade answer thread)

> **Not sent (decided 2026-10-01): a confirmation question whose answer would not change the design. Check at the on-premise operations workshop if needed.**

> We handle it with the current design. Duplicates are filtered with the observation-layer keys in architecture 4.2: vendor entities use (providerOrigin, entityKind, entityId, providerStatus), chain events use (network, txHash, index, wallet, direction, asset), and chain events without an index are quarantined rather than processed automatically (DQ-09). Among missed webhooks, on-chain movements are found as candidates by reconciling with Wallet History, and other events (transfer Requested or Failed, signatures, policies, wallet creation and so on) are recovered by querying the entity itself. Events that cannot be identified well enough are quarantined per DQ-09. Completeness, paging consistency and on-premise scope of Wallet History stay unconfirmed until DQ-29 and the target release are checked, so reconciliation results are not applied automatically.

> Internal note (Korean original: [dfns-followup-webhook-id.md](dfns-followup-webhook-id.md)) — post in the environment and tools thread where the upgrade behavior was answered. Paste the block between the `---` lines.

---

We'd like to confirm how we apply your advice on duplicate webhooks.

1. Deduplicating (DQ-07)
From the docs, each retry gets a new Webhook Event ID with the same data, so we plan to dedupe on the object inside data, such as the transfer id together with its status, or the txHash and index for chain events. Is that the approach you recommend? Also, when a webhook is redelivered after a pod hand-off, does it keep the same Webhook Event ID?

2. Events that are never delivered (DQ-28)
For webhooks whose automatic retries run out, we plan to find missed on-chain movements in Wallet History, as you suggested for reconciliation, and recover other events by querying the entity itself. Is that the recommended approach on-premise as well?

---
