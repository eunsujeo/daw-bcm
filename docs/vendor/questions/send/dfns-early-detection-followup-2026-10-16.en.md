# Dfns — early detection follow-up (Slack)

> Internal note (Korean review copy: [dfns-early-detection-followup-2026-10-16.md](dfns-early-detection-followup-2026-10-16.md)).
> Status: sent (2026-10-16, user — reply in the 2026-10-01 thread, after Dfns answered question 1 of [dfns-combined-2026-10-13.en.md](dfns-combined-2026-10-13.en.md)).
> Reply (2026-10-17): recorded in the next follow-up, [dfns-12block-followup-2026-10-17.en.md](dfns-12block-followup-2026-10-17.en.md) ("Dfns reply received (2026-10-17)", same thread).

### Dfns reply received (2026-10-16)

> The confirmation delays are listed here https://docs.dfns.co/networks along with which networks support wallet.blockchain_event.transfer.included. For networks like bitcoin where 2 confirms can be over 20 minutes the early detection used to notify that transaction may be available but we don't consider that it's reached finality until it hits the full confirmation delay

### Message sent

---

Thanks, that answers it — early detection isn't available on Ethereum or Base today, so we only get the deposit after the confirmation delay.

One follow-up: we treat Confirmed as final, so on Ethereum we'd want the delay to cover finality, which takes about 15 minutes. That makes Ethereum a slow network for us, much like Bitcoin, and we'd want to show customers a pending deposit in the meantime. Could early detection (wallet.blockchain_event.transfer.included) be enabled for Ethereum and Base, or is it on the roadmap?

---
