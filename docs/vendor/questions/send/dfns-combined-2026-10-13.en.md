# Questions to Dfns — combined (Slack)

> Internal note (Korean review copy with what was removed and why: [dfns-combined-2026-10-13.md](dfns-combined-2026-10-13.md)). Paste the block between the `---` lines.
> Status: sent (2026-10-14, user — in the 2026-10-01 thread).

### Message

---

Hi team, following up on this thread after a while — we have two more questions, about deposit webhooks and the on-prem Confirmation Delay.

1. In which cases is wallet.blockchain_event.transfer.included sent? In our EthereumSepolia tests with a webhook subscribed to all events, it never arrived, both for a deposit from another wallet in our org and for a deposit from an external custody wallet; only wallet.blockchainevent.detected (Confirmed) did. We'd like to show customers a pending deposit before confirmation, so we want to know when we can receive this webhook.

2. On-prem, can we set the Confirmation Delay per network ourselves? We treat Confirmed as settlement, so we need Ethereum at or above finality. Are changes to this value announced in advance, for example in release notes?

Please also tell us which deployment model and platform release your answers apply to.

---
