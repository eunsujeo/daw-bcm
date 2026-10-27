# Follow-up to Dfns — identifying on-chain events (DQ-09) (Slack, design follow-up 2 thread)

> Status (2026-10-01): not to be sent — in a SaaS deposit observation, `index` matched the on-chain log index, so we will not ask (webhooks.md DQ-09).

<details><summary>History note — guidance before the deposit observation (not sent now)</summary>

> Internal note (Korean original: [dfns-followup-2026-10-01.md](dfns-followup-2026-10-01.md)) — post in the design follow-up 2 thread (API behavior thread). Paste the block between the `---` lines. **Not sent yet — on hold until a SaaS deposit test checks the index on Erc20Transfer events (decided 2026-10-01). We only handle stablecoins, so the question will be rewritten for ERC-20 if still needed.**
> Question at the time: DQ-09 only. Not asked (decided 2026-10-01): DQ-17 (immediate List Wallets visibility; the answer would not change the design, which quarantines instead of recreating) and DQ-33 (errors guaranteeing no wallet was created; every creation error stays unknown and is checked against the list). Earlier versions of this file are kept as a history note in the Korean original.

</details>

---

We have a question about identifying on-chain events (DQ-09).

We plan to deduplicate deposits by the transaction hash and the event index. In the public schema, index is optional, so is index always present in wallet.blockchainevent.detected events on EVM networks such as Ethereum and Base, and if not, when can it be missing? Also, if one transaction has two or more movements with the same wallet, direction, asset and amount, which field tells them apart?

---
