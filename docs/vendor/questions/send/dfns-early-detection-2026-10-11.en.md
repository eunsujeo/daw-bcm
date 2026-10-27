# Question to Dfns — early detection and Confirmation Delay for Ethereum and Base (Slack)

> Internal note (Korean original: [dfns-early-detection-2026-10-11.md](dfns-early-detection-2026-10-11.md); ledger: [webhooks.md DQ-38](../webhooks.md), [finality.md DQ-03](../finality.md), [onprem.md DQ-25](../onprem.md)). Paste the block between the `---` lines.
> Status: ready (user 2026-10-11), not sent.
> (2026-10-13) Not to be sent — superseded by dfns-combined-2026-10-13.en.md.

### Message

---

We have three questions about deposit notifications on Ethereum and Base. We'd like to show customers a pending deposit before confirmation, and treat Confirmed as settlement.

1. On Ethereum and Base, what do you recommend for showing customers a deposit before it is Confirmed?

2. In the Supported Networks table, Early detection isn't marked for Ethereum or Base, and in our EthereumSepolia tests with a webhook subscribed to all events, wallet.blockchain_event.transfer.included never arrived, both for a deposit from another wallet in our org and for a deposit from an external custody wallet; only wallet.blockchainevent.detected (Confirmed) did. Is there a way to receive this webhook on Ethereum and Base (a setting or an on-prem option), or a plan to support it?

3. On-prem, can we set the Confirmation Delay per network ourselves? To treat Confirmed as settlement we need Ethereum at or above finality, so we'd like to confirm this. Please also let us know whether changes to this value are announced in advance, for example in release notes.

Please also tell us which deployment model and platform release your answers apply to.

---
