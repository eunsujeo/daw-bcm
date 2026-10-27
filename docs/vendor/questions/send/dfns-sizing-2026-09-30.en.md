# Dfns sizing question (Slack, budget planning)

> Internal note (Korean original: [dfns-sizing-2026-09-30.md](dfns-sizing-2026-09-30.md)) — post in the environment and tools thread. Paste the block between the `---` lines.

---

We'd like to ask about the infrastructure size of an AWS-Native deployment so we can plan our budget. We understand the sizing runbook is shared after the contract, so we're only asking for what we need for budgeting.

From the on-prem overview, we understand the reference deployment uses roughly 32 on-demand vCPUs on an arm64 node group, with Aurora Serverless v2, MSK and ElastiCache. Could you share the reference deployment's resource list? We'd like to know the instance type and count for the EKS application nodes, the instance type for the signer nodes with and without Nitro Enclave, the Aurora ACU range and storage, the MSK broker type, count and storage, and the ElastiCache node type and count. We'd also like to know what load (number of wallets, daily transactions) the reference deployment is sized for, and whether there is a rough monthly AWS cost or a range from similar deployments. Finally, can a development and validation environment be smaller than production, and if so, what is the minimum setup?

We'd also like to include the HSM path in the budget. We are considering Thales Luna for the cold tier, so we'd like to know how many HSMs and partitions production needs, including backup, and whether the development and validation environment also needs an HSM. Could you also let us know the recommended size and number of amd64 hosts for the hsm-driver, the recommended size of the keystore PostgreSQL, and the bandwidth and latency the link between the driver and the cluster needs if the HSM sits in our own data center? If you have information to compare this with AWS CloudHSM, that would help too.

Thank you!

---
