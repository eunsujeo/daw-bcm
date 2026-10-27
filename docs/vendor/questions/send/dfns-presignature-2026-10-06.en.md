# Question to Dfns — ECDSA pre-signature conditions (Slack)

> Internal note (Korean original: [dfns-presignature-2026-10-06.md](dfns-presignature-2026-10-06.md); ledger: [onprem.md DQ-36](../onprem.md)). Paste the block between the `---` lines.
> Status: on hold until M3 design (user decision 2026-10-06), not sent.

### Message

---

We have three short questions about ECDSA pre-signatures. We're assessing signing latency on-prem and whether to enable the validation gate, and we use one account key for wallets on several EVM networks, so we need to confirm these points.

1. In the on-prem MPC signer, are ECDSA pre-signatures enabled by default? Can they be turned on or off?

2. When the validation gate is enabled, are all ECDSA signatures produced without pre-signatures? If so, roughly how much does signing latency increase?

3. If we use one key for wallets on several EVM networks (via signingKey.id), can pre-signatures still be used with that key?

Please also let us know which deployment model and platform release your answers apply to.

---
