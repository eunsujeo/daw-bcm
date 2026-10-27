# Questions — leg index on both sides of a transfer between our own wallets (Fireblocks, Dfns; Slack)

> Internal note (Korean original: [internal-move-2026-10-13.md](internal-move-2026-10-13.md); ledger: [webhooks.md FQ-24, DQ-39](../webhooks.md)). Two separate messages, one per vendor — paste each block between the `---` lines.
> Status: ready (user 2026-10-13), not sent.
> (2026-10-13) Not to be sent — superseded by dfns-combined-2026-10-13.en.md.

### Message — Fireblocks

---

We have two questions about sending tokens (ERC-20) between vaults in the same workspace. Our service matches the sending and receiving records as one transfer so that the receiving side is not processed as a customer deposit by mistake.

1. When vault A sends to an address of vault B (destination ONE_TIME_ADDRESS), is an incoming transaction for vault B always created in addition to the outgoing one, with the same txHash? Please also tell us whether the same applies when the destination is VAULT_ACCOUNT. In our test with ONE_TIME_ADDRESS, a separate incoming transaction was created and its source.type was UNKNOWN.

2. Is the blockchainIndex of the outgoing transaction always equal to that of the incoming transaction (the on-chain Transfer log index)? It was equal in our test. We'd also like to know whether both sides change together when the transaction is re-included in a different block. We plan to match the two records by this value.

Please also tell us which workspace settings or version your answers apply to.

---

### Message — Dfns

---

We have a question about sending tokens (ERC-20) between wallets in the same organization. Our service matches the sending and receiving records as one transfer so that the receiving side is not processed as a customer deposit by mistake.

Is the index of the sending wallet's Out event always equal to the index of the receiving wallet's In event (in wallet.blockchainevent.detected and in Wallet History)? It was equal in our sandbox test. Please also tell us what on-chain value index comes from (for example, the Transfer log index), and whether both sides change together when the transaction is re-included in a different block. We plan to match the two records by this value.

Please also tell us which deployment model and platform release your answers apply to.

---
