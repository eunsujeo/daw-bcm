# First questions for Dfns (Slack, 2026-09-29)

> Internal note (Korean original: [dfns-first-contact.md](dfns-first-contact.md)) — post the first block as the main Slack message and the second as a thread reply. Design questions follow later (dfns-followup-design.en.md).

### Main message — greeting

---

Hi, I'm the person in charge of Blockchain Infra on our side — nice to meet you, and I look forward to working with you.

We're planning to integrate our custody wallet backend with Dfns full on-premise (Enterprise AWS-Native backend), running on our own nodes (Ethereum and Base, including testnets). Our main language is Kotlin, so we'll be using the Java SDK.

There are a few things we'd like to check before we start our design, so I'll begin by leaving some questions about our environment and tooling in this thread. It would help a lot if you could also mention whether each answer applies to SaaS or on-premise, and which release it's based on. (The IDs in parentheses are just our internal references.)

---

### Thread reply — environment and tools

---

Environment and tools

1. Public documentation vs. on-premise (DQ-21, DQ-10)
Is there a way to tell which release the public documentation (docs.dfns.co) is based on? If anything behaves differently on the AWS-Native on-premise release we'll deploy (≥ 1.935), could you let us know what differs?
References: Dfns-provided document "On-Premise Deployment Overview v1.0" p.07·p.11·p.17 · Dfns-provided document "Deployment Backends (Baseline vs AWS Native) v1.0" p.02 · Deployment Models https://docs.dfns.co/advanced/deployment-models · Supported Networks https://docs.dfns.co/networks · Idempotency https://docs.dfns.co/api-reference/idempotency · Get Wallet History https://docs.dfns.co/api-reference/wallets/get-wallet-history

2. Java SDK (DQ-01)
Since our main language is Kotlin, we'll integrate through the Java SDK (dfns-sdk-java).
① Is there a timeline for the SDK moving out of Beta? In the meantime, what level of support do you offer for production use?
② Which SDK version (or commit) should we use for a given on-premise release? Are there any known limitations when using it from Kotlin?
References: Java SDK https://docs.dfns.co/sdks/backend/java · dfns-sdk-java https://github.com/dfns/dfns-sdk-java

3. Getting started before our nodes are ready (DQ-32)
Setting up nodes in our own infrastructure will take some time, so we'd like to proceed in stages. During development and validation, would it be possible to connect local testnet nodes that we run ourselves (Sepolia, and Base Sepolia using Sepolia as its L1)?
References: Dfns-provided document "On-Premise Deployment Overview v1.0" p.13·p.14·p.16 · Supported Networks https://docs.dfns.co/networks · Nodes and clients https://ethereum.org/en/developers/docs/nodes-and-clients/ · Run a Base Node https://docs.base.org/base-chain/node-operators/run-a-base-node

4. Deployment handbook and runbooks (DQ-30)
Your On-Premise Deployment Overview mentions that the deployment bundle includes a deployment handbook and per-topic runbooks. So far we have been reviewing with the public documentation and the overview materials you shared. We're leaning toward AWS-Native but are also evaluating Baseline, so to help us review our design in detail, would it be possible to see the handbook and runbooks for both backends (AWS-Native and Baseline) in advance?
References: Dfns-provided document "Deployment Backends (Baseline vs AWS Native) v1.0" p.02·p.03 · Dfns-provided document "On-Premise Deployment Overview v1.0" p.02·p.11·p.15·p.17

Thank you!

---
