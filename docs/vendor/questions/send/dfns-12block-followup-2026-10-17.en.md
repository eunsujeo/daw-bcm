# Dfns — 12-block confirmation follow-up (Slack)

> Internal note (Korean review copy: [dfns-12block-followup-2026-10-17.md](dfns-12block-followup-2026-10-17.md)).
> Status: sent (2026-10-17, user — same thread, after Dfns replied to [dfns-early-detection-followup-2026-10-16.en.md](dfns-early-detection-followup-2026-10-16.en.md)). Dfns replied 2026-10-19 (below).

### Dfns reply received (2026-10-17)

> We confirm Ethereum at 12 blocks (under 3 minutes) so you would get an event from our webhook by then.

### Message sent

---

Thanks, we understand that Ethereum confirms at 12 blocks and the webhook arrives within about 3 minutes. Our concern is that 12 blocks is shorter than Ethereum finality, which takes about 15 minutes, and we treat Confirmed as final settlement. For our on-prem deployment, can we raise the confirmation delay per network ourselves, for example so that Ethereum waits for finalized blocks? And if we do raise it, is there still a way to get an earlier notification when the deposit is included in a block, so we can show customers a pending deposit during those 15 minutes?

---

### Dfns reply received (2026-10-19)

> For on prem we can discuss custom finality set ups.
> Yes for on-prem it's fully configurable, along with early detection.
