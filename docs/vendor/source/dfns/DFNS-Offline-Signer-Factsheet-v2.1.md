<!-- 원문: Dfns 제공 PDF "Offline Signer — Product factsheet" V2.1 (11쪽, SEPT 2026, 2026-09-30 수령, 원본 파일명 "Dfns Offline Signer Product factsheet-2.1.pdf").
     원본 PDF는 저장소에 커밋하지 않는다(로컬 docs/vendor/source/dfns/에만 둠). 원문 표지 꼬리말 표기: "DFNS.CO · EXTERNAL · SHAREABLE · © 2026 DFNS".
     pdftotext로 추출한 원문 문장을 그대로 옮겼고 요약·번역·해석은 넣지 않았다. 원문의 오탈자(resistent, organizations, airgaped 등)도 고치지 않았다. 글꼴 서식은 옮기지 않았고, 상자·단락 제목만 굵게 표시했다.
     쪽 경계와 머리말·꼬리말은 주석으로 표시했고, 쪽 번호는 꼬리말 인쇄 번호다(표지는 번호 없음 → Page 01로 적음).
     원문의 표는 마크다운 표로, 두 단 상자는 제목별 단락으로, 3쪽(인쇄 04)의 흐름 그림은 그림 속 글자를 단계 번호 순서대로 목록으로 옮겼다. 한글 번역본: DFNS-Offline-Signer-Factsheet-v2.1.ko.md -->

<!-- Page 01 (표지, 인쇄 번호 없음) -->

WALLET INFRASTRUCTURE

PRODUCT FACTSHEET · V2.1 · SEPT 2026

# Offline Signer

Run an auditable airgap signing workflow with your own HSMs. Dfns packages requests approved under your corporate policy with a governance signature; an offline signing unit executes them across a physical airgap and returns an attested response for verification. The workflow links your approved requests to verified returned responses while you retain the hardware and keys.

Airgapped HSM signing · Your HSMs · SD-card transport · Policy-governed signing · Hardware attestation · Desktop or rack deployment

**AUDIENCE**
For your security, treasury, risk, and operations teams when you need governed HSM signing through an auditable airgap without giving daily operators reusable signing or administration credentials.

**PURPOSE**
Run your airgap signing with governance and auditability by separating routine activation of approved payloads from reusable HSM signing secrets and administration access.

<!-- 꼬리말: DFNS.CO · EXTERNAL · SHAREABLE · © 2026 DFNS -->

<!-- Page 02 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · CONTENTS · AT A GLANCE -->

## CONTENTS

| | | |
|---|---|---|
| 01 | At a glance | 2 |
| 02 | Positioning — why the Offline Signer exists | 3 |
| 03 | Workflow — how a transaction gets signed | 4 |
| 04 | Deployment models — desktop or rack | 5 |
| 05 | Physical fleet — what sits in your facility | 6 |
| 06 | Security model — two layers of key protection | 7 |
| 07 | Responsibilities — what sits where, and who owns it | 8 |
| 08 | Operational profile — capabilities and limits | 9 |
| 09 | Fit assessment — who it is, and isn't, for | 10 |
| 10 | Go-live — what you have on Day 1 | 11 |

## 01 At a glance

The Dfns Offline Signer is an airgap management solution for your HSMs. Dfns evaluates each request against your corporate policy and packages an approved payload; your operator carries it across the airgap and returns the unit's attested response for verification.

| ATTRIBUTE | VALUE |
|---|---|
| Product | Dfns Offline Signer |
| Category | Auditable airgap management for your HSM signing |
| Typical use | Governed treasury, custody, and settlement operations |
| Form factor | Desktop or rack-mounted offline signing units |
| Control path | Request → policy approval → signed payload → offline execution → verified response |
| Transport | SD card only — the data channel across the airgap |

**Desktop option**
A compact Mac + YubiHSM unit, stored in a safe or secure room between signing sessions.

**Rack option**
An HSM Controller with AMD SEV-SNP and a Bring Your Own HSM in a secured data-center rack.

**The airgap is shared**
Both forms receive instructions and return signing responses by SD card, never over a network.

**The division of control**
You control hardware, HSM keys, and sites. Dfns provides the policy engine, governance-signed instructions, and attestation verification. Daily activation is separate from privileged admin credentials, setup and cloning.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 2 / 11 -->

<!-- Page 03 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · POSITIONING -->

## 02 Why the Offline Signer exists

Running an airgap shouldn't require giving daily operators reusable HSM signing credentials. An HSM protects your keys, but a valid HSM authorisation alone does not express your corporate policy. The Offline Signer makes the signing path auditable from request to response while constraining daily signing at each site to approved transactions only.

**1 One governed, auditable path**
Dfns evaluates each request through your organizations policy gates then packages the approved result in a tamper resistent attested payload. The offline unit executes only such approved payloads and produces authorized signatures from an activated HSM. A single end to end execution thread connects your request, policy decision, offline execution, and resulting transaction in the DFNS platform.

**2 Corporate policy stays in control**
Your corporate policy can express approval workflows, amount and velocity limits, destination controls, and quorum requirements before a payload reaches the airgap. The HSM supplies the cryptographic safeguard; the policy engine supplies the decision about which work is approved.

**3 Operators activate approved work**
Your daily operators carry approved payloads across the airgap and complete the local ceremony to activate signing. They are not issued a directly usable, personal HSM signing or administration secret for routine work. Human identities and approvals remain accountable; privileged setup, backup, and recovery are distinct procedures under your control.

**4 A smaller exposure at each site**
Your HSMs are tangible targets: they need power and controlled places to operate and store them. A desktop unit can be secured in a safe or controlled room; a rack unit needs data-center protections. Limiting routine authority to approved payloads, and using independent signing sites where your deployment calls for them, complements those physical controls and reduces exposure to credential theft, key extraction, and credential misuse.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 3 / 11 -->

<!-- Page 04 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · WORKFLOW -->

## 03 How a transaction gets signed

Each signing batch crosses your airgap twice. The online side prepares, approves, and verifies; the offline side signs approved payloads. The normal signing exchange uses an SD card to carry a payload zip in and its signed, attested response out.

### Signing flow across the airgap

<!-- 그림: 세 열(YOUR TEAM · ONLINE / DFNS PLATFORM / YOUR SITE · AIRGAPPED), 행위자(OPERATOR / PLATFORM / OFFLINE SIGNING UNIT), 가운데 "AIRGAP" 경계. 그림 속 글자를 단계 번호 순으로 옮김. -->

1. Initiate signing batch
2. Policy evaluation
3. Governance signature
4. Download approved payload
5. Carry SD across airgap
6. Verify governance
7. Authorize & sign in HSM
8. Attest response — SD response returns to operator
9. Upload · verify · broadcast

그림 범례: Dfns platform — policy evaluation, governance approval and verification · Your environment — operator, offline signing unit, and HSM · SD card transport — the only airgap channel

A signing batch crosses your airgap twice — outbound as a governance-approved request, inbound as an attested response. The platform record connects your request, its approval, and the response from the registered signing unit. In the configured daily signing workflow, your operators activate this path without receiving reusable HSM signing credentials.

**The unit of work is a batch, not a transaction**
A single SD card can carry hundreds of your grouped signing operations — multi-input UTXO spends, key harvests, proof-of-control challenges — all bundled under one governance signature. The offline signer processes each operation independently and returns a single attested response. This makes the model viable at institutional volumes: one trip to your airgap moves a day's work.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 4 / 11 -->

<!-- Page 05 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · DEPLOYMENT MODELS -->

## 04 Choose the physical deployment model

Both models use the same airgap workflow: the Dfns platform evaluates your policy and issues approved instructions, and your operator carries them by SD card to an offline signing unit. In the configured daily signing workflow, operators activate a path limited to those approved payloads without receiving direct, reusable HSM signing credentials. Choose the physical form that fits your facility and operating model.

**Desktop unit — safe or secure room**
A Mac paired with a YubiHSM. You can store the unit in a safe or secure room between signing sessions, with no rack facility required. It suits teams that want a compact physical unit. Signing sessions require local operator access and any setup needed after storage.

**Rack unit — data-center hosted**
An HSM Controller with AMD SEV-SNP and a Bring Your Own HSM, installed in a secured data-center rack. It suits dedicated facilities and lets you select your HSM. It requires rack space, power, and minimal private networks for the airgaped setup. It remains airgapped: your operator still carries instructions and responses by SD card.

**The airgap is common to both**
Neither deployment receives signing instructions over a network. The physical unit changes; your operator-led SD-card transfer and offline signing workflow do not.

The next section covers both fleet layouts. The detailed security and operating examples that follow use the desktop model.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 5 / 11 -->

<!-- Page 06 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · PHYSICAL FLEET -->

## 05 What sits in your facility

Both fleets use the same offline, operator-led SD-card transfer for signing instructions and responses.

### DESKTOP FLEET

The recommended desktop fleet is four independent units, each at its own site. A unit is one Mac paired to one YubiHSM 2, bound by a cloning operation. Separating storage, network and operating responsibility limits the effect of one site failure and supports continued signing from the remaining units.

| | |
|---|---|
| Sites | 4 min — Fully independent — separate sites, separate operators, no shared infrastructure. |
| Per unit | 2 devices — One Apple Silicon MacBook, one YubiHSM 2, bound by clone operation. Plus YubiKeys and SD cards. |
| Hardware budget | <$25k all-in — Full procurement target for the four-site fleet, excluding shipping and physical security build-out. |
| Factors per sign | 2 hardware — A Touch ID biometric on the airgapped Mac and a physical YubiKey tap. One short ceremony per batch, two distinct hardware factors. |

**Desktop operating practice**
Keep these units offline and powered off when idle. Use physical controls such as operator access logs, witnessed ceremonies, tamper-evident storage, and locked enclosures; do not install endpoint security agents or shared remote-management tooling.

### RACK REFERENCE ARCHITECTURE

The rack reference architecture places a primary and a secondary unit across two secured facilities. Each unit combines an AMD SEV-SNP server for the HSM Controller alongside your enterprise HSM. Instructions and signed responses still move by SD card, so the signing path remains airgapped.

Bring Your Own HSM. Scoped integrations include Thales Luna and Securosys Primus.

| OWNER | RESPONSIBILITY |
|---|---|
| Your team | Provides the two secured facilities and their racks; owns HSM setup, provisioning, replication or cloning, backups, and vendor procedures. |
| Offline Signer | Protects the HSM authentication secrets, injects them securely into the approved HSM Controller, and seals them for controlled later use. |

**Physical security remains essential**
An HSM is a physical target because it must be powered, connected and stored at a known site. Your team needs appropriate facility controls and multi-site security for either fleet.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 6 / 11 -->

<!-- Page 07 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · SECURITY MODEL -->

## 06 How the keys are protected, in two layers

A signing key is never written to disk in the clear and never enters host memory in extractable form. The cryptographic floor is the HSM wrap: its wrap key stays inside the YubiHSM, while separately managed provisioning and backup material support the fleet lifecycle. The Secure Enclave layer binds preparation for use to a specific, registered MacBook and a live operator. Platform governance remains the approval gate.

**Layer 1 — HSM wrap key**
The actual cryptographic protection. The signing key is exported from the YubiHSM as authenticated AES-256-CCM ciphertext under a wrap key that lives inside HSM hardware only — shared across the fleet by clone and never released by the chip. Provisioning and backup material have their own controlled lifecycle.
Bound to · The HSM fleet

**Layer 2 — Secure Enclave wrap**
The local activation gate. The on-disk wrapped blob is also encrypted under a non-exportable P-256 key inside the Apple Secure Enclave of a specific, enrolled MacBook. The private half never enters process memory; Touch ID is required to decrypt. The result: even the act of preparing a key for use must happen on an authorised Mac, with a live operator present.
Bound to · One MacBook

**What a signing ceremony actually does**
Touch ID unlocks the Secure Enclave wrap → the inner wrapped blob exists in main memory briefly → it is handed to the YubiHSM, which unwraps and uses the key under its own hardware-bound wrap → the temporary files and memory artefacts are discarded. The HSM wrap is the cryptographic floor; the SE wrap binds local activation to a specific machine. A separate governance signature on the batch is required before the configured daily signing workflow processes it.

**What this buys you, in one sentence**
A stolen on-disk catalog cannot by itself prepare a key for use: it also needs a registered MacBook and enrolled biometric. An unwrapped blob in memory still needs a fleet HSM to complete the unwrap. In the configured daily-signing role, an operator activates batches that carry a valid governance signature rather than holding direct, reusable HSM signing credentials.

**What the design honestly does not protect against**
An authorised daily operator with all assigned devices and an enrolled fingerprint can activate signing for anything that policy admits. The Dfns policy engine gives your team the governance controls — approval workflows, amount and velocity limits, destination allowlists and quorum rules. Administrative setup, credential management and recovery use a separate lifecycle and custody model. The Offline Signer enforces approved payloads at the site; it does not replace policy, physical security or incident response.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 7 / 11 -->

<!-- Page 08 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · RESPONSIBILITIES -->

## 07 What sits where, and who owns it

The Offline Signer is a joint operating model, not a managed service. Your team procures, holds, and physically operates the signing fleet. Dfns provides the platform that issues authorised work to that fleet, the ceremony that brings it into operation, and the runbooks that keep it running.

**What your team operates**
- Procurement of the four-site fleet (Macs, YubiHSM 2 units, YubiKeys, hubs, SD cards) and ongoing hardware lifecycle.
- Physical security at each site — locked enclosures, access logs, witnessed ceremonies, tamper-evident storage.
- Operator staffing and access policy: who can physically reach a unit, when, and under what dual-control rules.
- HSM backup and credential-management obligations. You hold the wrapping secret exclusively; in the default configuration there is no Dfns-side recovery path.
- Separate custody for administrative and provisioning credentials; daily operators use the daily signing workflow, not those credentials.
- Hardware redundancy. You replace a failed unit through a cloning ceremony when needed.
- The fingerprints enrolled for Touch ID, and the discipline around them.

**What Dfns provides**
- The Dfns platform: policy engine, transaction orchestration, dashboards, API and SDK surfaces.
- The mechanism that issues the governance signature required for every batch the daily signing workflow processes. You configure the policy that determines which requests are approved.
- If applicable, wrapped key material backup. Dfns stores the ciphertext; you hold the only key that can decrypt it.
- Dynamic key registration and metadata storage for your wallets.
- The genesis ceremony, clone ceremony, and recovery ceremony — facilitated by Dfns, witnessed by your team.
- The Mac installer, the install guide, and the operational runbooks for hardware and key ceremony.
- Compliance evidence pack: attestation samples, security model documentation, audit log surfaces.

### QUICK REFERENCE — DIVISION OF CONTROL

| DOMAIN | OWNER | BOUNDARY |
|---|---|---|
| Hardware & sites | Your team | You procure, hold and physically operate the fleet across four independent sites. |
| Wrapping secret | Your team · exclusive | No Dfns-side recovery path in the default configuration. |
| Policy & governance | Your configuration · Dfns mechanism | You define approvals, limits, destinations and quorum rules; every batch in the daily signing workflow requires a platform governance signature. |
| Key ceremonies | Joint | Dfns facilitates genesis, clone and recovery ceremonies; your team witnesses them. |
| Runbooks, installer, evidence pack | Dfns | Dfns delivers and maintains them; your operators execute them. |

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 8 / 11 -->

<!-- Page 09 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · OPERATIONAL PROFILE -->

## 08 Capabilities and limits, in plain language

The Offline Signer is designed for institutional volumes, not retail throughput. The shape of the operational profile reflects that: large batches, infrequent trips to the airgap, supported curves for the chains that matter to institutional operations.

| DIMENSION | PROFILE | DETAIL |
|---|---|---|
| Signature schemes | ECDSA (secp256k1) and EdDSA (ed25519) | Covers Bitcoin, Ethereum and EVM chains, Solana, and the broader set of chains used by institutional digital-asset operations at launch. |
| Verified provenance | Registered HSM identity and key attestation | Asset keys and the HSM identity key are generated non-extractable, with Yubico attestation certificates retained from birth. The certificates establish the hardware provenance of those keys, while registration links the HSM identity to its signing unit and ceremony. |
| Key capacity | Dynamic keychain — generate as many as needed | The system harvests keys on demand using an HSM-bound wrapping secret. There is no pre-allocated key pool to size up or migrate between fleets. |
| Throughput shape | Batched, not streaming | A single SD card can carry hundreds of grouped signing operations under one governance signature. Optimised for "a day's work in one ceremony," not real-time per-transaction signing. |
| Operator interactions | Touch ID + YubiKey touch | Daily signing on the airgapped Mac requires both a biometric on the host and a physical tap on a YubiKey. Two distinct hardware factors, one short ceremony per batch. |
| State model | Your choice — stateless or stateful | Stateless is the default: the offline signer holds no local database, and replay protection plus idempotency are enforced by the Dfns platform via batch IDs that are issued once and never reused. If you require a local audit trail for regulatory or operational reasons, choose a stateful configuration that logs each processed batch on the unit itself at fleet provisioning. |
| Partial failure handling | Per-operation, not all-or-nothing | If a batch contains a mix of valid and invalid signing requests, valid ones complete and invalid ones return a structured error. You see exactly what signed and what did not. |
| Response attestation | Every response signed by the HSM identity key | Each batch response carries a device signature from the registered HSM that produced it. Together with the platform record of the request and approval, this lets you verify the link between an approved batch and its returned response from a known fleet unit. |

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 9 / 11 -->

<!-- Page 10 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · FIT ASSESSMENT -->

## 09 Who the Offline Signer is — and isn't — for

Offline Signer fits when you need governed signing with your own HSMs across a physical airgap. Your team operates the hardware and physical security, with separate procedures for daily signing and privileged administration.

**It fits**
- You need HSM keys held by your team, with corporate policy governing every signing request.
- You run daily or session-based settlement, where batched signing is a feature, not a constraint.
- You need visibility from request and approval through offline execution and returned attestation.
- You run treasury, omnibus, or segregated wallet operations that benefit from a strong physical perimeter.
- You can secure desktop units in controlled storage or rack units in properly managed data-center facilities.
- Your desktop deployment needs a four-site fleet for the documented cloning and redundancy model.

**It doesn't fit (by default)**
- You need real-time retail flows with sub-second signing latency per transaction.
- Your operation cannot maintain local ceremonies, physical access controls, and separate setup or recovery procedures.
- You need chains outside the ECDSA-secp256k1 / EdDSA-ed25519 family at launch.
- You expect a fully managed key recovery service — in the default configuration, Dfns has no path to your wrapping secret.
- Your desktop deployment needs the documented fleet redundancy but cannot sustain four independent sites.
- Design rack deployments around your facility, HSM vendor backup, and redundancy requirements.

**The trade, made explicit**
Batched signing across a physical airgap in exchange for HSMs held by your team, policy-governed requests, and an auditable record from approval to attested response. The model requires deliberate operations and physical security at every signing site.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 10 / 11 -->

<!-- Page 11 — 머리말: OFFLINE SIGNER · PRODUCT FACTSHEET · GO-LIVE -->

## 10 What you have on Day 1 of production

A consolidated view of what you receive the morning after a successful genesis ceremony — across hardware, ceremony artifacts, platform surfaces, and the operational pack.

| DELIVERABLE | DETAIL |
|---|---|
| ✓ 4× airgapped signing units | Mac + YubiHSM 2 pairs, each at an independent site, bound by clone. |
| ✓ 1× witnessed genesis ceremony | Receipt archived, hash recorded, governance key accepted into the fleet's trusted set. |
| ✓ Initial key harvest, sized for you | secp256k1 and ed25519 keys generated under witness and registered with the platform. |
| ✓ HSM identity attestation samples | Hardware provenance certificates verified against Yubico's chain of trust. |
| ✓ Dfns platform tenant, configured | Your policy configuration is live, the governance key is bound to the fleet, and dashboards are available to operators. |
| ✓ Wrapped key backup pipeline | Ciphertext-only backup with Dfns. You retain exclusive control of the wrapping secret. |
| ✓ Hardware procurement guide | Staging environment + production fleet, including IT-allowlist notes for SD card filtering. |
| ✓ Install guide and Mac app installer | Codesigned binary, hardware setup checklist, ceremony scripts. |
| ✓ Operational runbooks | Daily signing, clone procedure, new-MacBook enrollment, incident response, recovery. |
| ✓ Tested break-glass procedure | Recovery scenario rehearsed, including loss of one site and loss of a primary provisioning YubiKey. |
| ✓ Audit and attestation surfaces | Platform records link the request, its approval and the HSM-attested batch response; ceremony receipts are archived and hashed. |
| ✓ Documented threat model | What the Offline Signer protects against, what it doesn't, where operator discipline and policy take over. |

**What this deliverable list deliberately does not include**
Dfns does not deliver the physical security of your sites, the operator staffing to run them, the regulator-facing narrative for your jurisdiction, or your wrapping secret. You retain exclusive control of the cryptographic boundary throughout. Dfns delivers the platform, the ceremony and the integration around the hardware; your team operates the sites, credentials and recovery lifecycle. That distinction matters for your contract and operating model.

<!-- 꼬리말: DFNS · OFFLINE SIGNER FACTSHEET · SEPT 2026 · PAGE 11 / 11 -->
