# Fireblocks question — dropping a stuck transaction fails with INVALID_FEE (Slack, English, to send)

> Internal note — Korean review copy: [fireblocks-drop-2026-10-27.md](fireblocks-drop-2026-10-27.md). Ledger: [m5-policy.md FQ-27](../m5-policy.md). Status: ready, not sent.
> Attach one transaction ID when sending (the console drop or an API drop) — not included in this text.

---

We have a question about dropping a stuck transaction. When a withdrawal gets stuck in the mempool we need a way to end it without sending the funds, and we would like to use drop for that.

In our testnet workspace (Ethereum Sepolia) we called drop on a USDC_ETH_TEST5_0GER transaction that was stuck in the mempool because of a low fee. The drop response returned SUBMITTED with a new txId and the stuck transaction's hash as replacedTxHash, and a zero-amount ETH_TEST5 transaction from the vault to the same vault was created. However, that transaction ended as FAILED with sub-status INVALID_FEE within 5 to 10 seconds, and no txHash was created. The result was the same when we called it via the API with feeLevel HIGH, with gasPrice 2 and with gasPrice 100, and when we used Drop (Fast) in the console's Replace stuck transaction dialog. The vault held about 0.045 ETH, and the same stuck transaction was released normally when we boosted it with replaceTxByHash.

1. What causes INVALID_FEE in this case? An example transaction ID is attached.

2. Can drop be used when an ERC-20 token transaction is stuck? If so, what is the recommended way to call it (feeLevel, gasPrice, etc.)? If not, what is the recommended way to end a stuck token withdrawal without sending the funds?

We'd appreciate it if you could also tell us whether the answer is the same on mainnet.

---
