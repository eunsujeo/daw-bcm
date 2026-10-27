# Replies to Dfns (Slack, 2026-09-30)

> Internal note (Korean original: [dfns-followup-2026-09-30.md](dfns-followup-2026-09-30.md)) — post reply 1 in the environment and tools thread (item 3, DQ-34, was not sent; corrected 2026-10-01), and reply 2 in the API behavior thread. Paste each block between the `---` lines separately.

### Reply 1 — to the environment and tools answers

---

Thank you for the answers. They help us a lot in deciding our environment setup. We'd like to share a bit of context and ask two more questions.

1. Connecting a local node (DQ-32)
Thanks for pointing us to node providers. The reason we asked about connecting a local node is that regulatory requirements make it difficult for us to use an external node provider, so we wanted to check whether we could use a node running locally for development and validation. Just sharing this for context.

2. Behavior during upgrades (DQ-30)
We understand upgrades switch to new pods without a pause. Since we don't yet know the internal architecture in detail, we'd like to ask: during that switch, can webhooks be duplicated or missed, are transfers in progress (signing or broadcasting) affected, and do releases that change the DB schema run safely while the old and new versions overlap?

3. How we receive new versions (DQ-34)
The on-prem overview describes three ways to receive images (pulling from the Dfns registry, replicating into our own repository, and offline OCI tarballs), and notes that upgrades arrive the same way. We expect to download new versions on our corporate network and move them into the production environment, so we'd like to check a few things with our network team. How is the offline package actually delivered to us? And if we download from JFrog Artifactory, what are the address and port, is there a fixed IP, and how does authentication work?

Thank you!

---

### Reply 2 — to the API behavior answers

---

Thank you for the detailed answers. With idempotency, withdrawal finality and the safe-resend rules laid out this clearly, we can reflect them in our design right away. We'll follow up in this thread if anything else comes up.

---
