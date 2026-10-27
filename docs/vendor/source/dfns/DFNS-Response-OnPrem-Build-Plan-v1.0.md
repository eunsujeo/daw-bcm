<!-- 원문: Dfns 서면 회신 PDF "DFNS Response to [Customer]’s On-Premise Build Plan" v1.0 (6쪽, 2026-09-29 수령, "Confidential, shared under NDA").
     원본 PDF는 저장소에 커밋하지 않는다(로컬 docs/vendor/source/dfns/에만 둠). 고객사명은 모두 [Customer]로 바꿨다(원문 대문자 표기는 [CUSTOMER]).
     그 밖의 원문 문장은 그대로 옮겼고 요약·번역·해석은 넣지 않았다. 글꼴 서식(굵게 등)은 옮기지 않았고, 쪽 경계와 머리말·꼬리말은 주석으로 표시했다.
     줄 끝 하이픈으로 나뉜 단어(MPC-only 등)는 이어 붙였고, 표지의 글자 간격 표기는 붙여 적었다. 원문과 단어 단위로 대조해 확인했다(2026-09-29). -->

<!-- Page 01 -->

ONCHAIN CORE BANKING

VENDOR RESPONSE · V1.0 · SEPTEMBER 2026

# DFNS Response to [Customer]’s On-Premise Build Plan

BULK WALLETS · NITRO SIGNER · AWS SUBSTRATE · HSM KEYS · DISASTER RECOVERY · AIR-GAPPED COLD TIER

VALIDATION GATE · SECURITY AUDITS · REFERENCES · SUPPORT & SLAS · RELEASE CADENCE · CODE ESCROW

dfns.co — Prepared for [Customer] Digital Asset Business Team · Confidential, shared under NDA

<!-- Page 02 — DFNS RESPONSE · [CUSTOMER] ON-PREMISE BUILD PLAN · INTRODUCTION · PRODUCT AND DEPLOYMENT -->

This is the DFNS answer to the build plan [Customer] shared. It answers the open questions raised in the deck and, as the deck requested, flags the points in the plan that do not match the on-premise product. The dates and figures follow [Customer]’s plan and can be adjusted together.

## 01 Product and deployment

### 1.1 Which on-premise release includes Bulk Create Wallets; can a bulk batch target an HSM keystore, or is HD derivation MPC-only

Bulk Create Wallets is a standard platform API and is included in the on-premise product. Any application-tier bundle at 2.0.10 or later has it, so [Customer]’s 2.0.15 target is fine. [Customer] does not need it for its custody model, however. DFNS offers a Bulk Create Wallets endpoint, but the recommended approach is to create individual keys directly through the wallet API, on an MPC or an HSM keystore, with the bulk endpoint left optional. HD derivation is not MPC-only: Thales HSMs support HD wallets today, and Securosys will follow.

- Recommended model, individual keys. Individual keys are created directly through the wallet API. They work on an MPC or an HSM keystore. This is the recommended DFNS model for custody, and it is what [Customer]’s cold tier of individual keys on Luna already uses. The bulk endpoint is not needed for it.
- The bulk endpoint, optional, for derived keys. POST /wallets/bulk-create returns 202 with a job handle. A worker then processes the job in chunks and shows progress through progress endpoints. It creates HD-derived keys at scale, up to 1,000,000 per master key, on EVM, Tron and Solana. [Customer] would use it only to create derived keys at scale, not independent keys.
- HD on the HSM path. HD derivation is not limited to MPC. Thales HSMs support HD wallets today, and Securosys support is coming, so derived keys can also be held on the HSM tier. For the cold tier, DFNS still recommends individual keys.

### 1.2 Is the Nitro Enclave signer (v2.22.0) available in the full on-premise kit today, and what does it change in L1 sizing

Yes. The Nitro Enclave MPC signer is in the on-premise product, and signer v2.22.0 has Nitro Enclave support. The MPC 3-of-5 cluster runs 5 signer nodes, and with Nitro each node runs inside a Nitro enclave. This is a signing-tier (L4) choice that also affects the AWS (L1) configuration, as below. It does not change the L3 application layer or the L1 application node group.

- Sizing change, signing tier. Nitro does not change the application node group. On the signing side, it needs Nitro-capable EC2 for the 5 signer nodes, because enclaves require it. Each enclave reserves some vCPU and memory from its host instance, so the instances are sized to leave that room. The signing tier is a fixed size for the 3-of-5 group, not autoscaled. Nitro signer builds default to arm64 and must match the host architecture.
- Other AWS (L1) resources. Nitro also uses an AWS KMS key, gated by PCR8 attestation, and Secrets Manager entries to seal the signer core keys. Because of this sealing, Nitro needs the AWS-Native secrets backend, which is a day-0 choice. [Customer] already plans AWS-Native, so the choices are consistent.
- Signer HA. The 3-of-5 threshold is the main availability layer, and Nitro does not change it. Any 3 of the 5 nodes can produce a signature, so the cluster keeps working if some nodes are down. In addition, each of the 5 nodes can run more than one instance, so each node can be made redundant.

<!-- DFNS · Confidential, shared under NDA · Page 02 / 06 -->

<!-- Page 03 — DFNS RESPONSE · [CUSTOMER] ON-PREMISE BUILD PLAN · PRODUCT AND DEPLOYMENT -->

### 1.3 Which Terraform root creates the AWS-Native IAM, KMS, and Secrets Manager resources

The L1 substrate root (10-substrate) creates them, through its AWS-Native module, when the native secrets backend is selected.

- What it creates. It creates the per-service IAM roles (IRSA), the application-crypto KMS keys, and the empty Secrets Manager entries. They live at L1 so the keys and ARNs stay in place after any reinstall of the layers above. L1 passes ARNs and aliases to L3, never credentials, and L3 then fills the entries.
- Secrets and certificates. On the AWS-Native profile, services read Secrets Manager directly through IRSA. Edge TLS uses Route 53 and ACM. Mesh certificates are handled by Istio.

### 1.4 HSM path: key pre-generation throughput on Thales Luna, keystore backup and restore, and the operational maturity of the v0.1.x driver

Pre-generation works as [Customer] read it, using top-up. Throughput is measured per partition. The restore ceremony is a delivery item. The v0.1.x versions cited in the plan are an old generation.

- Pre-generation. The driver starts with a target key count per scheme. It creates only the missing keys (the top-up). It saves the wrapped key blobs in batches, then serves them read-only. Key IDs are stable, and running out returns a clear error. Pre-generated keys are individual keys, which is what a cold tier needs.
- Throughput. Thales Luna key-generation speed depends on the partition and the hardware, so DFNS measures it on [Customer]’s own partition during delivery, instead of giving a generic number.
- Backup and restore. To recover, you need both the HSM root wrap key and the keystore database. Neither one alone is enough. HSM-native partition backup protects the key material; standard database backup protects the keystore database. DFNS provides the restore ceremony as a delivery item.
- Operational maturity. The current driver train adds Thales Luna V1/SKS support, HD on-token for Luna, persistent mode, the validation gate on the HSM path, an arm64 proxy, and fault-injection tests across several setups. Partition policy and partition type (V0 or V1/SKS) are day-0 HSM design choices, made once with DFNS.
- Two drivers and architecture. For production, two drivers share the HSM root wrap key across an HSM pair and share the load on a pull model. The driver runs on amd64, while the application tier runs on arm64. This matches [Customer]’s plan.

<!-- DFNS · Confidential, shared under NDA · Page 03 / 06 -->

<!-- Page 04 — DFNS RESPONSE · [CUSTOMER] ON-PREMISE BUILD PLAN · PRODUCT AND DEPLOYMENT · COLD TIER, ASSURANCE AND SUPPORT -->

### 1.5 Recommended DR shape for a single-region country (Seoul only); status of multi-region

For a single AWS region such as Seoul, DFNS recommends multi-AZ high availability in-region, plus backup and restore, as the baseline. DR is the area with the most options, and DFNS would explore the right level with [Customer], including a second location in Korea (below). Because the deployment runs in [Customer]’s own account, [Customer] chooses the final DR setup.

- In-region resilience. A three-AZ VPC, a three-broker Kafka cluster, a multi-AZ database, and a fixed three-zone pod spread. Signing keeps working if any single signer or HSM endpoint is down.
- Backups. [Customer] should back up three things: the deployment configuration; the platform database and its keys; and the signer database and its wrapping keys. For the signers, recovery needs the wrapping keys and the database together, neither alone.
- Second location in Korea, cross-cloud. For a second location in Korea, AWS Seoul (4 AZ) can be paired with a single-zone Azure deployment in Busan. DFNS supports Azure for some parts of the platform today, and aims to support full deployments in Azure. Because Busan is a single zone, the DR level is a choice, from data backup in Busan to running services there for a full DR failover. DFNS and [Customer] would size this together, with the DR runbook and RTO/RPO targets, in a Phase-0 architecture workshop.

## 02 Cold tier, assurance, and support

### 2.1 Scope and deliverables for an offline (air-gapped) cold tier on the HSM path, and how policy controls extend to it

An offline (air-gapped) cold tier on the HSM path is scoped per engagement, which is the Phase-0 scoping [Customer] asked for. DFNS proposes a dedicated session with its Airgap team, at a time that suits [Customer], to capture the full requirements. DFNS can support many models, with Thales as [Customer]’s preferred vendor, or other vendors if [Customer] is interested, for example Securosys or Yubico.

- The offline-signer model. One model DFNS supports is an offline signer. A lightweight application runs on an air-gapped computer or workstation that is connected to the HSM. The operations team exports the pending signature requests from the API to an SD card, carries the card to the offline computer, and signs the requests there. They then bring the signed payloads back and upload them to the API, which checks them and broadcasts the transactions. The offline computer never connects to the network. Deliverables for this model include the offline signer app, which runs on Mac and Linux, and which enables additional security features such as whitelisting, segregation of duties, and policy-based multi-operator signing. DFNS can provide additional documentation on the offline signer if needed.
- Design fit. [Customer]’s design uses a hot tier on MPC with HD and a cold tier of individual keys on Luna. This matches what DFNS ships. Cold-tier keys are individual wrapped keypairs. Backup is a database copy plus a Luna partition backup. Any driver that holds the same root wrap key can serve them. Offline signing against a network-isolated Luna is supported.
- A design point to keep. Individual keys are the recommended model for the cold tier, which [Customer]’s design already uses. Moving key material between stores, for example a sweep from the MPC hot tier to the Luna cold tier, is a separate export and import step, not an in-place move. [Customer] should plan for this in its hot-to-cold sweep design.
- Policy coverage. Cold-tier transactions still fall under the policy engine and the broader Governance Engine security framework. Because the policy engine runs at the API layer, each transaction is created and approved there before it is exported for offline signing, so the same policy controls apply to cold-tier transactions as to hot-tier ones.

<!-- DFNS · Confidential, shared under NDA · Page 04 / 06 -->

<!-- Page 05 — DFNS RESPONSE · [CUSTOMER] ON-PREMISE BUILD PLAN · COLD TIER, ASSURANCE AND SUPPORT -->

### 2.2 Validation gate on premise: supported configuration and how it coexists with policy-engine approvals

The validation gate is fully supported on-premise as standard signer configuration on current releases. It works alongside the policy engine as a second, independent control.

- Configuration. The gate is turned on by configuration: a gate URL, an optional HMAC secret, and TLS or mTLS options. It is exposed in the signers Helm chart and per-instance Terraform. On the Nitro path, the gate URL is on the enclave’s fail-closed egress allowlist.
- Semantics. HTTP 200 allows the request. Any other response blocks it, and a connection failure also blocks it. The gate is fail-closed, so there is no signature without a 200. It runs before signing, and before key export on the MPC path. The request sent to the gate includes the transaction hash, key ID, operation kind, public key, HD path and child public key, and the caller’s context. The gate is available from the current driver train and covers signing on the HSM path.
- Policy-engine coexistence. The validation gate sits at the signer. The platform policy engine and User Action Signing run before it, upstream, and both must pass. The platform can approve, and [Customer]’s gate can still block. On the MPC hot tier, the validation gate is [Customer]’s own control on the signing plane. End-to-end operation is wired in current platform releases.

### 2.3 External audit reports for the MPC protocols; roadmap dates for policy and limit tamper-evidence

DFNS shares its third-party audit and penetration-test reports with [Customer] in the due diligence portal. It also provides on-platform tamper-evidence through the Governance Engine.

- Audit documentation. The DFNS independent security audit and penetration-test reports, including for the MPC protocols, are available to [Customer] under NDA in the DFNS due diligence portal.
- Tamper-evidence today. The Governance Engine is an independent tamper-checker that [Customer] runs itself. It keeps per-organization Merkle trees over governed records, signs the roots, and checks inclusion proofs at signing time. It verifies integrity on its own, separate from the rest of the platform, so [Customer] does not have to trust the platform’s own components for critical operations. Today it covers users and credentials.
- Roadmap. Tamper-evidence for policies, including limits and quorums, is delivered by the Governance Engine, targeted for end of 2026. This extends the coverage it already provides for users and credentials.

### 2.4 Production references where the control plane runs in the customer’s account, and whether a reference call is possible

DFNS has production customers that run DFNS infrastructure inside their own hosting environment, in their own cloud account. Reference customers with this model include Tier 1 banks in the UK and the US, among others. DFNS does not share customer names without their consent, so a reference call is set up under NDA once the reference agrees, at a time that suits all parties.

<!-- DFNS · Confidential, shared under NDA · Page 05 / 06 -->

<!-- Page 06 — DFNS RESPONSE · [CUSTOMER] ON-PREMISE BUILD PLAN · CORRECTIONS & SOURCE-CODE ESCROW -->

## 03 Corrections to the build plan

As the deck asked (“please flag anything that does not apply to the on-premise distribution”), these are the points where the plan, or the documents it cites, do not match the delivered on-premise product. None of them is a blocker.

| AREA | CORRECTION |
|---|---|
| Architecture 2/4, secret store | In the AWS-Native profile, External Secrets Operator and cert-manager are not supported. |
| Open Questions 1/2, HSM driver | The driver versions cited, v0.1.43 and v0.1.46, are an old generation. The validation gate on the HSM path was added in driver 1.3.0 and is not in those versions. The current train is 1.6.0. The references should be updated to the release train that will actually be delivered. |
| Roles, division of work | DFNS can offer deployment assistance, acceptance testing, DR rehearsal, and hypercare as part of a Professional Services engagement. These include a joint test plan, end-to-end verification, sandbox-to-production proving, recovery and redeploy drills, a hypercare window with a full-rollout decision, and day-2 handover covering certificate rotation, upgrades, and the drill calendar. |

## 04 Source-code license and escrow

Code escrow is an optional add-on for enterprise clients, set up per client. Each client signs a three-party agreement (“Replicate+”) with DFNS and NCC Group Escrow Ltd, under a master agreement DFNS has with NCC. The deposit holds the source code, a scaled-down copy of the hosted environment, infrastructure code (Terraform, Docker and machine images, configs), and data and docs. The code is released if DFNS winds down.

<!-- DFNS · Confidential, shared under NDA · Page 06 / 06 -->
