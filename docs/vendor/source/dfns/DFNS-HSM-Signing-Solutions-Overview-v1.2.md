<!-- 원문: Dfns 제공 PDF "HSM signing at DFNS"(14쪽, 표지 표기 "BUSINESS ARCHITECTURE · V1.1 · NOVEMBER 2026", 표지 날짜 3 November 2026, 원본 파일명 "DFNS - HSM Signing Solutions Overview v1.2 2026-11-11.pdf" — 파일 이름은 v1.2, 표지는 V1.1). 로컬 저장 2026-11-13.
     원본 PDF는 저장소에 커밋하지 않는다(로컬 docs/vendor/source/dfns/에만 둠). 원문 표지와 꼬리말에 기밀 표기 있음(옮기지 않음).
     pdftotext로 추출한 원문 문장을 쪽 렌더 이미지와 맞춰 그대로 옮겼고 요약·번역·해석은 넣지 않았다. 원문의 오탈자도 고치지 않았다.
     쪽 경계와 머리말·꼬리말은 주석으로 표시했고, 쪽 번호는 꼬리말 인쇄 번호("Page NN / 14")다.
     원문의 표는 마크다운 표로, 그림은 그림 속 글자를 순서대로 목록으로 옮겼다. 한글 번역본: DFNS-HSM-Signing-Solutions-Overview-v1.2.ko.md -->

<!-- Page 01 (표지) — 머리말: ONCHAIN CORE BANKING -->

BUSINESS ARCHITECTURE · V1.1 · NOVEMBER 2026

# HSM signing at DFNS

State of the solution: signing models, supported hardware, key residency and the controls around each signature

Concept · Key residency · Modes of operation · Vendor support · Model deep dives

<!-- 표지 그림: 세 장비 그림과 그 아래 글자 -->
- ONLINE — connected HSM
- ORCHESTRATED — offline partitions
- AIR-GAPPED — portable station

| CREATED BY | AUDIENCE | CLASSIFICATION | DATE |
|---|---|---|---|
| DFNS Solutions Team | Business and technology decision makers | <!-- 기밀 표기 있음, 옮기지 않음 --> | 3 November 2026 |

<!-- Page 02 — 머리말: HSM SIGNING AT DFNS · EXECUTIVE SUMMARY -->

01 · EXECUTIVE SUMMARY

## One platform, several ways to hold a key

DFNS separates the control plane, which holds users, wallets, policies and approvals, from the signing plane, which is the only place where private keys exist. In the HSM offering, the signing plane runs on hardware security modules owned or rented by the operator. DFNS never holds those keys and never connects into the operator's network.

The same DFNS API, policy engine and wallet model sit in front of every signing model in this document. What changes from one model to the next is where the key lives, how far the hardware sits from the internet, and how long a signature is allowed to take. That makes it possible to combine models in one organisation: an online HSM for operational flows next to an air-gapped tier for reserves.

| | |
|---|---|
| 5 | signing models, from online HSM to fully air-gapped |
| 4 | HSM families supported for online signing: Securosys, Thales, IBM, AWS |
| 2 | signature schemes covering most networks: secp256k1 ECDSA and Ed25519 |
| 0 | inbound connections required into the operator's network |

### The signing models at a glance

| MODEL | MODE | HARDWARE | TYPICAL USE | STATUS |
|---|---|---|---|---|
| A · Connected HSM | Online | Securosys Primus, Thales Luna, IBM Crypto Express, AWS CloudHSM | Operational wallets, payments, treasury flows | AVAILABLE |
| B · IBM Offline Signing Orchestrator | Offline, orchestrated | IBM LinuxONE with Crypto Express | Cold reserves at scale, signed in minutes | AVAILABLE |
| C · DFNS Offline Signer | Offline, airgapped station | Apple MacBook with YubiHSM 2 | Cold storage without a data-centre HSM | AVAILABLE |
| D · Securosys hardware-enforced approvals (SKA) | Online HSM, offline approvers | Securosys Primus with Smart Key Attributes | Quorum and time locks enforced by the HSM itself | DESIGNED |
| E · Thales Luna offline signer | Offline, airgapped server | Thales Luna USB HSM on a Linux host | Air-gapped signing on Thales hardware | PRODUCTION ROLL-OUT |

**What every model shares**
Keys are generated inside certified hardware, and the root key that protects them never leaves it.
Every signature request first passes the DFNS policy engine, which applies approvals, quorums, amount thresholds and address allowlists.
The operator can add its own veto (Validation Gate) and require a cryptographic proof that the request was not altered (Signing Integrity) on the online HSM path.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 02 / 14 -->

<!-- Page 03 — 머리말: HSM SIGNING AT DFNS · CONCEPT -->

02 · CONCEPT

## Two planes, one direction of trust

A DFNS deployment has two planes. The **control plane** is the DFNS platform: the API, authentication, wallets, policies, approvals, transaction construction and broadcasting. It holds metadata and never a private key. The **signing plane** is where keys are created and used. In the HSM offering, the signing plane sits with the operator, next to the operator's own HSM.

<!-- 그림 1: 그림 속 글자를 영역별로 옮김. 점선 상자(optional)는 그림 설명에 따름 -->
- CONTROL PLANE (DFNS-HOSTED)
  - API and dashboard — users, service accounts
  - Policy engine — rules, approvals, quorums
  - Transactions — construction, broadcast
  - HSM proxy — routes jobs to drivers
- outbound mTLS (HSM driver → HSM proxy)
- SIGNING PLANE (OPERATOR-RUN)
  - Validation Gate — optional veto (점선)
  - Governance engine — optional proofs (점선)
  - Key database — sealed wallet keys
  - HSM driver — no listening port
  - PKCS#11 (HSM driver → HSM)
  - HSM — root key, never exported

Figure 1. Connected HSM architecture. The driver opens the only connection, outbound, to DFNS. Dashed elements are optional.

### The three DFNS components on the signing side

**HSM PROXY**
Runs with the DFNS platform. It routes signing and key-generation jobs to the right driver, prefers healthy drivers and fails over when one is lost.

**HSM DRIVER**
Runs in the operator's environment, beside the HSM. It talks to the HSM through the vendor's PKCS#11 or native interface and dials out to the proxy over mutually authenticated TLS. It exposes no listening port.

**HSM CLI**
A break-glass tool kept by the operator. It can sign with the operator's keys directly against the HSM, without DFNS, if the platform is ever unavailable for good.

### Where the control plane runs

Two hosting options apply to every HSM model. In the **hybrid** option, DFNS runs the control plane as a service and the operator runs the HSM and driver. In the **full on-premise** option, the operator also runs the control plane from the DFNS on-premise kit, delivered today for the operator's own AWS account and by engagement for other environments. DFNS does not offer HSM signing on DFNS-hosted hardware.

**Outbound only**
The driver initiates every connection. It works through a corporate HTTP proxy and needs no firewall opening towards the operator's network, which keeps the HSM zone closed to inbound traffic.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 03 / 14 -->

<!-- Page 04 — 머리말: HSM SIGNING AT DFNS · KEY RESIDENCY -->

03 · KEY RESIDENCY

## Key residency chosen per tier

DFNS HSM deployment models let each operator decide where wallet keys reside, per tier and per vendor: sealed outside the HSM under a root key, resident inside the HSM partition, or held on a portable offline station. Each pattern keeps the root key in certified hardware, and each shapes capacity, backup and audit differently, so one organisation can run several side by side.

<!-- 그림 2: 세 칸의 글자를 칸 순서대로 옮김 -->
- Sealed keys — default, every vendor
  - HSM — root key, never exported
  - wrapped (HSM → Operator database)
  - Operator database — sealed wallet keys
- HSM-resident HD master — Thales Luna
  - HSM partition — HD master key
  - wallet keys derived in the HSM
- Offline sealed keys — DFNS Offline Signer
  - YubiHSM 2 — wrap key
  - wrapped, then encrypted (YubiHSM 2 → MacBook)
  - MacBook — Secure Enclave layer

Figure 2. The three residency patterns. Purple objects are signing hardware, which keeps the root key in every pattern.

| PATTERN | HOW IT WORKS | IMPLICATIONS |
|---|---|---|
| **Sealed keys** Default, all vendors | Each wallet key is generated inside the HSM and leaves it only encrypted ("wrapped") under a root key that cannot be exported. The encrypted blobs sit in a database run by the operator. To sign, the HSM unwraps the key internally, signs and discards it. | Unlimited wallets. Any HSM holding the root key can sign, which gives simple scaling and failover. The database and the root-key backup are both required for recovery. |
| **HSM-resident HD master** Thales Luna | A hierarchical deterministic (HD) master key stays permanently on the HSM partition. Wallet keys are derived from it inside the HSM (BIP-32 for secp256k1, SLIP-10 for Ed25519). No encrypted key material leaves the HSM. | No key database. One master can serve many wallets. Backup relies on the vendor's HSM backup procedure. |
| **Offline sealed keys** DFNS Offline Signer | Keys are generated in a YubiHSM 2, exported wrapped under the device's wrap key, then encrypted again under a key held by the laptop's Secure Enclave. They are loaded into the YubiHSM only for the duration of a signature. | Hardware-bound at two layers. A site cannot sign without its own YubiHSM and Mac. Additional sites receive the wrap key through a cloning ceremony. |

HD derivation through the HSM is also available on IBM Crypto Express, with sealed master keys. Import of existing keys into the HSM path is not offered as a standard procedure. Keys are created in the hardware.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 04 / 14 -->

<!-- Page 05 — 머리말: HSM SIGNING AT DFNS · MODES OF OPERATION -->

04 · MODES OF OPERATION

## From seconds to signed by hand

The models differ in how far the signing hardware sits from the network and, as a result, how long a signature takes. Online models sign in seconds and suit operational flows. Offline models trade speed for isolation and suit reserves that move rarely. IBM OSO stands apart among them: its isolated partitions exchange requests in memory, so it keeps an air gap while signing in minutes.

<!-- 그림 3: 세로축 "Isolation: network → air gap", 가로축 "Signing latency: seconds → days"(눈금 seconds · minutes · hours · days). 점은 아래(덜 격리)에서 위(더 격리) 순서로 옮김. D·E는 점선 원 -->
- A — Connected HSM (seconds)
- A+ — Hardened approvals (seconds와 minutes 사이)
- D — Securosys SKA (minutes와 hours 사이, 점선)
- E — Thales offline (hours, 점선)
- B — IBM OSO (minutes)
- C — Offline Signer (hours)

Figure 3. Isolation against signing latency. Models further right add physical steps between approval and signature.

| MODE | WHAT IT MEANS | MODELS |
|---|---|---|
| Online | The HSM is reachable by the driver at all times. A request approved in DFNS is signed within seconds, with no human step after approval. | A · Connected HSM |
| Online, hardened approvals | The same online architecture with stricter people controls: hardware security keys (FIDO2, AAL3) for every approver, larger quorums and time delays in DFNS policies. Often called "warm". | A, configured |
| Online HSM, hardware-enforced quorum | The HSM itself refuses to sign until a quorum of approvers, who may be offline, has signed an approval token, and can enforce a time lock. | D · Securosys SKA |
| Offline, orchestrated | Signing hardware sits in partitions of one IBM LinuxONE machine with no network. The orchestrator moves requests over one-way, in-memory links under its own policy. Nothing is carried by hand, so a signature returns in minutes. | B · IBM OSO |
| Offline, air-gapped station | A dedicated signing station that is never connected. Requests and signatures travel on removable media, and an operator authorises each batch in person. This is the slowest mode, measured in hours. | C · Offline Signer<br>E · Thales offline |

DFNS policies run before any of these steps. An offline signature can only be produced for a request that the DFNS policy engine has already approved and that DFNS has signed for transport.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 05 / 14 -->

<!-- Page 06 — 머리말: HSM SIGNING AT DFNS · VENDOR SUPPORT -->

05 · VENDOR SUPPORT

## Supported hardware and what each one can do

The HSM driver supports the following hardware families. Capabilities differ by vendor because they depend on the cryptographic mechanisms each HSM exposes.

| HSM | SECP256K1 ECDSA | ED25519 | RESIDENCY | ROOT-KEY ROTATION | STATUS |
|---|---|---|---|---|---|
| **Securosys Primus** Appliance or CloudsHSM | Yes | Yes | Sealed | Q4 2026 | AVAILABLE |
| **Thales Luna** Network or PCIe HSM | Yes | Yes | Sealed or HSM-resident | Q4 2026 application-key mode only | AVAILABLE |
| **IBM Crypto Express (EP11)** IBM Z and LinuxONE | Yes | Yes | Sealed | Q4 2026 card-led | AVAILABLE |
| **AWS CloudHSM** Operator's AWS account | Yes | Q4 2026 non-FIPS cluster | Sealed | Q4 2026 | AVAILABLE |
| **Yubico YubiHSM 2** Offline Signer only | Yes | Yes | Offline sealed | No | AVAILABLE |
| **Utimaco** u.trust GP HSM | 2027 | 2027 | Sealed or HSM-resident | Not yet | 2027 |
| **Thales Luna USB** Offline, Linux host (model E) | Yes in the DFNS lab | Not yet | HSM-resident | No | PRODUCTION ROLL-OUT |

<!-- 표 범례 -->
- AVAILABLE — Released and supported in production
- Q4 2026 — Built and in the current release candidate, planned for Q4 2026
- 2027 — In active engineering, planned for 2027
- PRODUCTION ROLL-OUT — Rolling out in production
- DESIGNED — Architecture defined, delivered by engagement

### Reading the matrix

- **Signature schemes.** secp256k1 ECDSA covers Bitcoin, Ethereum and EVM networks, Tron and similar chains. Ed25519 covers Solana, Stellar, Aptos, Sui and similar chains. Schnorr (Bitcoin Taproot), Stark and BLS signatures are not available on any HSM model today.
- **Ed25519 and FIPS.** Ed25519 uses mechanisms that some HSMs restrict in FIPS-approved mode. On AWS CloudHSM, Ed25519 requires a non-FIPS cluster. On Thales Luna, the wrapping mechanisms in use require a partition outside strict FIPS mode.
- **Root-key rotation** lets the operator replace the root wrapping key while signing continues. It is an operator procedure, never automatic, and is planned for Q4 2026.
- **Thales Luna Cloud HSM** and other hosted variants of the listed families use the same integration and are validated per engagement.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 06 / 14 -->

<!-- Page 07 — 머리말: HSM SIGNING AT DFNS · MODEL A · CONNECTED HSM -->

06 · MODEL A

## Connected HSM for online signing

| MODE | HARDWARE | SIGNING TIME | STATUS |
|---|---|---|---|
| Online | Securosys, Thales, IBM, AWS | Seconds | AVAILABLE |

The connected HSM is the base of the HSM offering and the model the others extend. The operator's HSM holds the root key. The DFNS driver beside it receives jobs from DFNS, asks the HSM to generate or sign, and returns public keys and signatures. Wallets, policies and transaction handling are identical to the MPC offering, so applications and approvers see the same API and dashboard.

### How a transfer is signed

1. **Request.** A user or service account initiates a transfer through the DFNS API or dashboard, signing the request with its own credential.
2. **Policy.** The DFNS policy engine evaluates the request and collects any required approvals.
3. **Construction.** DFNS builds the transaction and the exact bytes to sign.
4. **Optional checks.** The driver can call the operator's Validation Gate and verify a Signing Integrity proof before touching the HSM.
5. **Signature.** The HSM unwraps the sealed key internally and signs. The driver returns the signature to DFNS over its outbound link.
6. **Broadcast.** DFNS assembles the signed transaction and broadcasts it, then tracks confirmation.

### Deployment shapes

| SHAPE | DESCRIPTION | FITS |
|---|---|---|
| Driver next to an on-premise HSM | The driver runs on a Linux or Windows server, or a container host, in the operator's data centre beside the appliance. Its identity certificate is issued through a certificate signing ceremony with DFNS. | Securosys Primus, Thales Luna, IBM LinuxONE |
| Driver in a cluster, cloud HSM | The driver runs in the operator's Kubernetes cluster and reaches a cloud HSM through the vendor's client library. | Securosys CloudsHSM, AWS CloudHSM |
| Full on-premise | The operator runs the control plane as well, from the DFNS on-premise kit. | Organisations that host every component |

### Availability and recovery

Several drivers and HSMs can run active-active, provided they share the same root key. The proxy routes around an unhealthy driver and retries a key on another HSM when needed. Recovery relies on two items the operator holds: the HSM backup of the root key, made with the vendor's own tooling, and the database of sealed keys. With both, any compatible HSM can resume signing.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 07 / 14 -->

<!-- Page 08 — 머리말: HSM SIGNING AT DFNS · MODEL B · IBM OSO -->

07 · MODEL B

## IBM Offline Signing Orchestrator for air-gapped signing at speed

| MODE | HARDWARE | SIGNING TIME | STATUS |
|---|---|---|---|
| Offline, orchestrated | IBM LinuxONE, Crypto Express | Minutes | AVAILABLE |

IBM's Offline Signing Orchestrator (OSO) brings air-gapped signing to the pace of an automated process. It runs on IBM LinuxONE, where the signing hardware sits in logical partitions with no network. The partitions exchange data only through HyperSockets: encrypted, in-memory links inside the machine, each carrying traffic in one direction. No cable, removable media or person carries a request across the air gap.

DFNS integrates with OSO through two roles of its HSM driver: a **forwarder** in the connected partition and an **executor** in the isolated partition that holds the Crypto Express card.

<!-- 그림 4: 왼쪽에서 오른쪽 순서로 옮김 -->
- DFNS (HOSTED)
  - HSM proxy — async jobs
- outbound (DFNS forwarder → HSM proxy)
- OPERATOR · IBM LINUXONE (ONE MACHINE)
  - PARTITION 1 — connected
    - DFNS forwarder — relays jobs
  - PARTITION 2 — no network
    - IBM OSO — policy, validators
  - PARTITION 3 — no network
    - DFNS executor
    - Crypto Express
  - Partitions linked only by HyperSockets: encrypted, in-memory channels, one way each

Figure 4. DFNS with IBM OSO. Only the forwarder is connected. OSO and the executor run in partitions without a network.

### Properties

- **Speed with an air gap.** OSO releases requests to the isolated partition under its own policy, approved by OSO validators, with no manual transfer. Signatures return in minutes, where media-based cold storage takes hours.
- **Locked-down partitions.** Each component runs in an IBM Hyper Protect Virtual Server, a Secure Execution enclave. Encrypted deployment contracts stop administrators, and IBM itself, from reading or altering the configuration. Isolated partitions and their HSMs can be powered off between signing windows.
- **Integrity on the isolated side.** The executor verifies the Signing Integrity proof before signing, so a request altered in transit is refused behind the air gap.
- **Key residency.** Keys are sealed under the master key of the Crypto Express card, an HSM certified to FIPS 140-2 Level 4. HD wallets on the OSO path are planned for 2027.

OSO suits operators running, or planning, IBM LinuxONE infrastructure. One machine can host the online tier, model A on Crypto Express, beside the offline partitions. IBM is a DFNS partner and the integration is delivered jointly.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 08 / 14 -->

<!-- Page 09 — 머리말: HSM SIGNING AT DFNS · MODEL C · DFNS OFFLINE SIGNER -->

08 · MODEL C

## DFNS Offline Signer on MacBook and YubiHSM 2

| MODE | HARDWARE | SIGNING TIME | STATUS |
|---|---|---|---|
| Offline, air-gapped station | Apple MacBook, YubiHSM 2, YubiKeys | Hours, per batch | AVAILABLE |

The Offline Signer is a DFNS application for a dedicated Apple Silicon MacBook that never connects to a network. It signs with keys held in a Yubico YubiHSM 2 plugged into the laptop, protected a second time by the laptop's Secure Enclave. It gives operators a cold tier without a data-centre HSM, in hardware that fits in a safe.

<!-- 그림 5: 왼쪽에서 오른쪽 순서로 옮김 -->
- DFNS (HOSTED)
  - Policy engine — approval collected
  - Request batch — approved, DFNS-signed
- OPERATOR · ONLINE
  - Workstation — download, upload
  - signatures back, then broadcast (Workstation → DFNS)
- SD card (Workstation ↔ MacBook)
- OPERATOR · AIR GAP (NO NETWORK)
  - MacBook — Secure Enclave, Touch ID
  - YubiHSM 2 — keys
  - YubiKey — operator touch

Figure 5. Offline Signer flow. Requests and signatures cross the air gap on an SD card.

### Controls

- **Approved before it travels.** Only batches approved by the DFNS policy engine and signed by DFNS for transport are accepted. The station checks that signature and the batch's integrity before signing.
- **Person present.** Each batch is authorised on the station with Touch ID and a touch of the operator's YubiKey.
- **Governed fleet.** Changes to the fleet, such as adding a station or an administrator, need a quorum of administrator YubiKeys (at least two) and are recorded in a hash-chained governance log.
- **Attested keys.** secp256k1 keys carry the YubiHSM's hardware attestation. Ed25519 keys are generated in the same hardware, but the device firmware does not attest them.

### Typical fleet

A production fleet uses at least four cloned stations across separate sites, each with a MacBook, a YubiHSM 2 FIPS and an operator YubiKey, plus four administrator YubiKeys for the fleet. The station is chain-agnostic: it signs the exact bytes DFNS prepared, with secp256k1 ECDSA or Ed25519, and has been exercised on EVM networks and on Solana with durable nonces, which keep a transaction valid while it travels.

The Offline Signer is delivered through an early-access programme. Builds are registered to the operator's own hardware.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 09 / 14 -->

<!-- Page 10 — 머리말: HSM SIGNING AT DFNS · MODEL D · SECUROSYS SKA -->

09 · MODEL D

## Securosys Smart Key Attributes for quorum enforced in hardware

| MODE | HARDWARE | SIGNING TIME | STATUS |
|---|---|---|---|
| Online HSM, offline approvers | Securosys Primus, Transaction Security Broker | Minutes to hours | DESIGNED |

In models A to C, approval quorums are enforced by the DFNS policy engine. Securosys Smart Key Attributes (SKA) add a second, independent quorum inside the HSM itself: each key carries a policy, and the HSM refuses to use the key until enough approvers have signed an approval for that exact request. The policy is enforced by the HSM firmware rather than by software around it.

<!-- 그림 6: 왼쪽에서 오른쪽 순서로 옮김 -->
- APPROVERS (OFFLINE KEYS)
  - Operator groups — e.g. 2 of 5 and 2 of 4
  - DFNS approval — policy outcome
  - Break-glass group — held by operator (점선)
- OPERATOR · HSM ZONE (OPERATOR-RUN)
  - Security Broker — TSB, relays approvals
  - approvals (Security Broker → Securosys Primus)
  - HSM driver — requests signatures
  - PKCS#11 (HSM driver → Securosys Primus)
  - Securosys Primus — key policy: quorum, time lock

Figure 6. Approval flow with SKA. The Transaction Security Broker relays approvals. The HSM verifies every one of them.

### How the policy works

- Each key has rules for use, block, unblock and policy change. A rule is met when every approver group in it reaches its quorum, for example two of five treasury and two of four risk officers.
- Approvers hold their own key pair, on a YubiKey or in the Securosys Authorization App, and sign approval tokens that carry an HSM-signed timestamp. This allows time locks and expiry windows enforced by the HSM.
- In the DFNS design, DFNS is one approver group: a key needs both the DFNS policy outcome and the operator's quorum, with a break-glass group held by the operator.

### Two variants

| VARIANT | DESCRIPTION | TRADE-OFF |
|---|---|---|
| Air-gapped approval | The HSM, broker and driver stay online in the operator's HSM zone. Only the approvers and their keys are offline. | Time locks available. Signs within minutes of quorum. |
| True air gap | HSM, broker and approvers all sit in an isolated room. Requests cross on removable media. | Highest isolation. No time locks and slower operation. |

DFNS has exercised SKA approvals on the Securosys platform, including hardware-key approvers.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 10 / 14 -->

<!-- Page 11 — 머리말: HSM SIGNING AT DFNS · MODEL E · THALES OFFLINE -->

10 · MODEL E

## Thales Luna offline signer in production

| MODE | HARDWARE | SIGNING TIME | STATUS |
|---|---|---|---|
| Offline, air-gapped server | Thales Luna USB HSM, Linux server | Hours, per batch | PRODUCTION ROLL-OUT |

Model E extends the Offline Signer approach to Thales hardware for operators that standardise on Thales. Because Thales provides no Luna client for macOS, the station is a Linux server rather than a laptop. The design runs the signer inside a confidential virtual machine (AMD SEV-SNP), which seals the HSM's operator credentials to that machine so that a copied disk or a modified host cannot unlock the HSM.

### Validated in the DFNS lab

- secp256k1 key generation and signing on a Thales Luna USB HSM through PKCS#11.
- HSM credentials sealed inside the confidential VM and recovered after reboot.
- Thales device certificates and per-key attestation chains.
- Transfer of sealed material between confidential VMs.

Productisation, Ed25519 support and the operator ceremonies build on the Offline Signer. Timing is agreed with each operator per engagement.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 11 / 14 -->

<!-- Page 12 — 머리말: HSM SIGNING AT DFNS · CONTROLS AROUND EACH SIGNATURE -->

11 · CONTROLS

## Controls around each signature

Hardware protects the key. The controls below decide when the key may be used. They stack: a signature happens only when every enabled layer agrees.

1. **DFNS policy engine**
   Rules on amount, destination, asset, time and initiator, with approval quorums by user group. Every user and service-account request is cryptographically signed by its author, and approvers can be required to authenticate with hardware security keys.
2. **Validation Gate**
   An HTTP endpoint run by the operator. The driver sends it the transaction details before signing. Anything other than an explicit approval stops the signature. It lets the operator apply its own compliance, limits or screening independently of DFNS.
3. **Signing Integrity and Governance Engine**
   An engine run by the operator that keeps its own record of users, credentials and permissions and issues a proof for each authorised request. With enforcement on, the driver refuses any request without a valid proof, so a compromised control plane cannot obtain a signature on its own.
4. **Hardware-enforced quorum**
   Securosys SKA policies make the HSM itself require approver signatures and time locks (model D).

| CONTROL | A · CONNECTED | B · OSO | C · OFFLINE | D · SKA | E · THALES |
|---|---|---|---|---|---|
| DFNS policy engine | Yes | Yes | Yes | Yes | Yes |
| Validation Gate | Yes | By engagement | No | By design | No |
| Signing Integrity enforcement | Yes | Yes | 2027 | By design | DESIGNED |
| Hardware-enforced quorum | No | OSO policy | Operator presence | By design | Operator presence |
| Break-glass signing without DFNS | Yes | By engagement | By engagement | By engagement | By engagement |

Break-glass signing with the HSM CLI bypasses every DFNS-side control by design. It is meant for a scenario in which DFNS is no longer available, and is held under the operator's own custody procedures.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 12 / 14 -->

<!-- Page 13 — 머리말: HSM SIGNING AT DFNS · CHOOSING A MODEL -->

12 · CHOOSING A MODEL

## Matching models to requirements

Most institutions combine two models: an online tier for daily flows and an offline or hardware-quorum tier for reserves. The comparison below summarises the trade-offs and shows which models meet common requirements. In the interactive version, ticking a requirement highlights the models that meet it.

| | A · CONNECTED | B · OSO | C · OFFLINE | D · SKA | E · THALES |
|---|---|---|---|---|---|
| Isolation | HSM zone, outbound only | Partitions with no network | Air-gapped station | Offline approvers, optional full air gap | Air-gapped server |
| Signing latency | Seconds | Minutes | Hours, per batch | Minutes to hours | Hours, per batch |
| Throughput | High, scales with drivers | High, automated | Low, per station | Medium | Low, per station |
| Schemes | secp256k1, Ed25519 | secp256k1, Ed25519 | secp256k1, Ed25519 | secp256k1, Ed25519 | secp256k1 |
| Operator effort | HSM operations | LinuxONE and OSO operations | Physical custody of stations | HSM, broker and approver operations | Physical custody of servers |
| Hardware | Existing or new HSM | IBM LinuxONE | MacBook, YubiHSM 2 | Securosys Primus | Thales Luna USB, server |
| Status | AVAILABLE | AVAILABLE | AVAILABLE | DESIGNED | PRODUCTION ROLL-OUT |
| **REQUIREMENT FIT** | | | | | |
| Air-gapped signing hardware | No | Yes | Yes | Variant | Yes |
| Quorum enforced by the HSM | No | No | No | Yes | No |
| Signature within seconds | Yes | No | No | No | No |
| Signature within minutes | Yes | Yes | No | Yes | No |
| No data-centre HSM | No | No | Yes | No | Yes |

### Common combinations

- **Hot and cold on one vendor:** connected Securosys Primus for operations, with SKA-governed keys for reserves.
- **Data-centre HSM and portable cold tier:** connected Thales Luna or AWS CloudHSM, with Offline Signer stations for reserves.
- **IBM estate:** Crypto Express for online signing through model A, and OSO for the cold tier.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 13 / 14 -->

<!-- Page 14 — 머리말: HSM SIGNING AT DFNS · GLOSSARY AND NEXT STEPS -->

13 · REFERENCE

## Glossary and next steps

| | |
|---|---|
| Air gap | Physical separation of signing hardware from any network. Data crosses only through controlled media or ceremonies. |
| Control plane | The DFNS platform: API, authentication, wallets, policies, approvals, transaction construction and broadcasting. Holds no private keys. |
| Driver | The DFNS component that runs beside the operator's HSM and connects outbound to DFNS. |
| HD wallet | Hierarchical deterministic wallet: many keys derived from one master key (BIP-32, SLIP-10). |
| HSM | Hardware security module: certified hardware that generates and uses keys without exposing them. |
| OSO | IBM Offline Signing Orchestrator, which moves signing requests between isolated partitions of an IBM LinuxONE machine over one-way, in-memory links. |
| PKCS#11 | The standard programming interface through which software uses an HSM. |
| Root key | The non-exportable key inside the HSM that encrypts (wraps) wallet keys stored outside it. |
| Sealed key | A wallet key stored outside the HSM, encrypted under the root key, usable only inside the HSM. |
| Signing Integrity | A cryptographic proof, issued by an engine the operator runs, that a signing request is authorised and unaltered. |
| SKA | Securosys Smart Key Attributes: approval policies attached to a key and enforced by the HSM. |
| TSB | Securosys Transaction Security Broker, which collects approvals for SKA keys and relays them to the HSM. |
| Validation Gate | An operator-run endpoint that approves or refuses each signature before the HSM is used. |

### Next steps

1. **Requirements session.** Map the operator's tiers (operational, reserve), approval structure, chains and existing HSM estate to the models above.
2. **Target architecture.** DFNS provides a deployment design for the selected models, covering network zones, high availability and recovery procedures.
3. **Proof of concept.** A test organisation on the DFNS platform signs with the operator's hardware or with equivalent hardware in the DFNS lab.
4. **Delivery.** Certificate ceremony, key generation ceremony, runbooks and operator training.

Statuses reflect the DFNS product on 3 November 2026. Target dates such as Q4 2026 and 2027 are planning indications. They, and items marked lab-validated or designed, are not commitments unless agreed in a contract.

<!-- 꼬리말: DFNS · 3 November 2026 · Page 14 / 14 -->
