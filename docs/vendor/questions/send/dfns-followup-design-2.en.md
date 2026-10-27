# Dfns design follow-up 2 (Slack, API behavior thread)

> Internal note (Korean original: [dfns-followup-design-2.md](dfns-followup-design-2.md)) — post in the API behavior thread. Paste the block between the `---` lines.

---

We have three more API questions.

1. When a wallet creation response is lost or returns an error (DQ-17, DQ-33)
Unlike transfers, which use externalId for idempotency, wallet creation has no such mechanism, so when we don't receive a response or get an error, we need a way to tell whether the wallet was actually created. Is there a recovery approach you would recommend in this case? Could you also let us know whether creating a second wallet with the same externalId is rejected, whether a wallet can exist even though Create Wallet returned an error (4xx or 5xx), and which errors guarantee that no wallet was created?
References: Create Wallet https://docs.dfns.co/api-reference/wallets/create-wallet · List Wallets https://docs.dfns.co/api-reference/wallets/list-wallets · API Errors https://docs.dfns.co/api-reference/error-codes

2. What the webhook signature covers (DQ-16)
The docs describe the signature as "HMAC of the received event payload", but the official examples (Node JSON.stringify, Python json.dumps) re-serialize the parsed object before computing it. We receive webhooks in Kotlin (JVM), and re-serialization can differ across languages and libraries in key order and in how numbers and characters are written. Is the signature computed over exactly the bytes sent as the HTTP body, so that we can verify the raw body as received? If not, what serialization rules are used when signing (key order, whitespace, non-ASCII characters and large numbers)?
Reference: Webhooks https://docs.dfns.co/guides/developers/webhooks

3. Recovering missed webhooks (DQ-29)
When we miss a webhook, is there a recommended way to recover the missed events? If we use Wallet History, does it contain every NativeTransfer and ERC-20 event regardless of whether the webhook was delivered, and how far back can we query? The docs text says "confirmed transactions only" while the schema also allows Included, which one is correct? Could you also let us know the default sort order, and whether events can be skipped or duplicated if new ones arrive while we page through? Finally, can List Org Wallet History (startTime and endTime) be used the same way across the whole organization, and is its time range based on block time or indexing time?
References: Get Wallet History https://docs.dfns.co/api-reference/wallets/get-wallet-history · List Org Wallet History https://docs.dfns.co/api-reference/wallets/list-org-wallet-history

Thank you!

---
