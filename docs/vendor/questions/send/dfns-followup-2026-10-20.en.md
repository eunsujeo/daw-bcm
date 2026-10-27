# Dfns — early detection on Ethereum·Base, data center deployment (Slack)

> Internal note (Korean review copy: [dfns-followup-2026-10-20.md](dfns-followup-2026-10-20.md)).
> Status: sent by the user (2026-10-20). DQ-38 (early detection) and DQ-40 (data center deployment) in one message. Dfns replied 2026-10-20 (below); follow-up sent the same day (below); Dfns replied 2026-10-21 (below — two replies, the first on early detection and Confirmation Delay, the second on the data center infrastructure).

### Message

---

Hi team, thanks for your continued help. We have a couple of follow-up questions.

Early detection on Ethereum and Base. We'd like to understand why early detection (a webhook when a transfer is included in a block) is not offered by default on Ethereum and Base. Is it because your existing clients generally don't treat the "included, not yet confirmed" stage as important for their users, or is there another reason such as reorg risk? It would also help to know how your existing clients usually handle deposits before confirmation, for example whether they hide them or notify users some other way. We're deciding whether to show an "incoming deposit" status to our users, and this will help us decide whether to enable early detection on-prem.

Data center deployment. Some banks can only install on-premise depending on regulation, so we are planning for both an AWS deployment and a deployment in a bank's own data center. Can the Dfns on-prem platform (the Baseline profile) be installed and run in a bank's own data center, without AWS? If so, the deployment overview describes Vault auto-unseal with AWS KMS. In a data center without AWS, how is Vault unsealed, for example with an HSM? And does the deploy kit (Terraform and Helm charts) support a non-AWS environment, or would we need to build the infrastructure layer (Kubernetes, PostgreSQL, Kafka, Redis) ourselves?

---

### Dfns reply received (2026-10-20)

> The time to confirmed hasn't been a meaningful issue so there's been no reason to have an early event on Ethereum or Base.
> Yes you can deploy independent of AWS, you have the baseline profile components listed. Vault setup seal/unseal is customer dependent on how they want to deploy it, the platform used vault as a service. HSM/Transit/Shamir unseal can all be used dependent on the banks security guidelines.Our api-platform kit which we provide is designed to be platform independent.

### Follow-up sent (2026-10-20, user — same thread; edited in Slack the same day to cover the whole infrastructure layer, final text below)

---

Thanks, this is very helpful. The deployment overview says hand-built clusters aren't supported, so in a bank's data center would the kit provision the infrastructure as well (Kubernetes, PostgreSQL, Kafka, Redis), or can it be installed on infrastructure the bank already runs?

---

### Dfns replies received (2026-10-21, relayed by the user)

Early detection and Confirmation Delay (the user relayed it with this thread; which earlier message it answers is not stated):

> 1. wallet.blockchain_event.transfer.included. This webhook is only sent for incoming transfers seen in a block that is not yet finalized (status Included), and only on networks with Early detection enabled. That is the Early detection column on docs.dfns.co/networks. Ethereum and EthereumSepolia do not have it enabled today, so on those networks you only get wallet.blockchainevent.detected (the Confirmed status), which matches what you saw. Where it is enabled, you get Included first, then Confirmed for the same transfer, so show the pending state on Included and settle on Confirmed.
>
> 2. On-prem Confirmation Delay. The delay is a per-network setting in the platform only, so on-prem deployments won't change anything right now. Which network are you looking at updating?

Data center infrastructure (answer to the follow-up above; a Dfns staff member was named as the contact for details — name omitted):

> it would not provision the infra, [a Dfns engineer] can help provide more details.
> the platform kit has an escape hatch that allows to specify externally managed infrastructure components (kubernetes, Postgres, etc)

### Reply sent (2026-10-21, user — answer to "Which network are you looking at updating?")

---

Thanks, that's clear. We're mainly looking at Ethereum and Base mainnet, but we haven't settled on the exact values yet. We'll come back to you once we've decided. Testnets can stay as they are.

---

### Follow-up sent (2026-10-21, user — same thread, right after the reply above; DQ-41)

---

One more question, about reorgs before Confirmed. For an outgoing transfer that has been broadcast and included in a block, if that block is reorged out before the transfer reaches Confirmed, what happens to the transfer status and which webhook do we receive? Does it go back to Broadcasted, move to Failed, or stay as it is until it is included again? And for deposits on networks with early detection, if an Included transfer is reorged out, is there an event for that, or does Confirmed simply never arrive? We want to make sure we never treat a dropped withdrawal as sent, or resend one that may still be included later.

---

### Dfns reply received (2026-10-22, relayed by the user — DQ-41)

> Hello ! we do not notify on reorg, we setup the confirmation delay so that "confirmed" transactions are past a reasonable reorg point and will really be final. Early detection on the other end may give you "wrong" information. Always consider the final state before crediting or retrying ("confirmed" or "failed"), all other are transition states and may change.
