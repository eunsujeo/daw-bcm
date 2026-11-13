<!-- 원문: Dfns 제공 PDF 솔루션 제안서(99쪽, 16:9 슬라이드, PDF 생성 2026-11-11). 원본 파일 이름에 고객사 이름이 있어 여기 적지 않는다. 로컬 저장 2026-11-13.
     원본 PDF는 저장소에 커밋하지 않는다(로컬 docs/vendor/source/dfns/에만 둠). 원문 꼬리말에 기밀 표기 있음(옮기지 않음).
     고객사 이름은 가렸다: 우리 은행은 [Customer], 다른 은행은 [Other customer], 벤더가 레퍼런스로 든 고객사(로고 포함)는 [Reference customer]. 벤더·기술 회사·연동 제공자·규제 기관·투자사(15쪽 BACKED BY)·사고 사례 이름은 원문대로 두었고, 같은 회사라도 고객 사례·레퍼런스로 든 곳(IBM 포함)은 [Reference customer]로 가렸다.
     pdftotext로 추출한 원문 문장을 쪽 렌더 이미지와 맞춰 그대로 옮겼고 요약·번역·해석은 넣지 않았다. 원문의 오탈자도 고치지 않았다.
     글자가 추출되지 않는 이미지 쪽(10·11·13·15·17·19·25–39·61·62·76–80·98쪽 등)은 렌더 이미지를 보고 글자를 옮겼다. 글자가 없어 비운 쪽은 없다. 이름 글자가 없는 로고는 개수만 적었다.
     쪽 경계와 머리말은 주석으로 표시했고, 쪽 번호는 PDF 쪽 번호다. 인쇄 번호가 다른 쪽은 주석에 함께 적었다.
     원문의 표는 마크다운 표로, 그림은 그림 속 글자를 순서대로 목록으로 옮겼다. 한글 번역본: DFNS-Solution-Proposal-2026-11.ko.md -->

<!-- Page 01 (표지) -->

[Customer] SOLUTION OVERVIEW

# Stablecoin custody for [Customer]

DFNS infrastructure for the bank’s mobile wallet

<!-- Page 02 — 머리말: AGENDA -->

[Customer] SOLUTION PROPOSAL

## How we address [Customer]’s requirements

A stablecoin wallet in [Customer]’s mobile app, with bank-owned records and Korean hosting.

**Requirements & solution**

| | | 쪽 |
|---|---|---|
| 01 | [Customer] priorities and DFNS fit — Stablecoin wallets, omnibus custody and Korean hosting | 3–15, 23 |
| 02 | Platform and bank integration — APIs, core-ledger integration and product capabilities | 16–22, 24–39 |
| 03 | Deployment and operations — Hosting, signing, data integrity and application services | 40–67 |

**Control & scale**

| | | 쪽 |
|---|---|---|
| 04 | Organizations and segregation — Separate controls within a dedicated bank environment | 68–76 |
| 05 | Security and trust — Zero trust, assurance and recovery | 77–82 |
| 06 | Proposed [Customer] architecture — Bank-hosted baseline and dedicated Korean-cloud option | 83–87 |

**Delivery & evidence**

| | | 쪽 |
|---|---|---|
| 07 | Commercials and delivery — Fixed fees, implementation and responsibilities | 88–92 |
| 08 | Client references — Comparable deployments and operating models | 93–102 |

Page ranges shown below each chapter number

<!-- Page 03 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

OUR UNDERSTANDING / [Customer] WALLET SERVICE

## [Customer]’s stablecoin wallet requirements

A stablecoin service in the existing mobile app, with omnibus custody and dedicated Korean infrastructure.

| ACCOUNT PRIORITY | PROPOSED SERVICE MODEL | DFNS INFRASTRUCTURE |
|---|---|---|
| Mobile wallet | Custodial stablecoin service inside [Customer]’s existing banking app. | Wallet and transaction APIs, authentication and controlled signing behind the bank’s UI. |
| Omnibus custody & Hot cold Recon | Pooled onchain wallets with individual customer balances in the bank’s ledger. | Wallet management, hot / cold signing and transaction events for reconciliation. |
| Korean deployment | Full on-premises baseline. Dedicated AWS Korea or IDC | Bank-held controls, isolated environments and agreed operating responsibilities. |

**OPERATING MODEL** [Customer] owns the mobile experience, customer ledger, liquidity and mint / burn business logic.

<!-- Page 04 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

OUR UNDERSTANDING

## [Customer]’s priority: a bank-controlled stablecoin wallet

An omnibus custody model with the platform and private operational data hosted in Korea.

**Korean hosting and bank control**

**Full on-premises Baseline & Cold Wallet**

**Wallet service inside [Customer]’s mobile app**
Stablecoin balances, transfers and custody workflows.

**Bank-owned records**
Customer entitlements, liquidity and reconciliation.

**Dedicated Korean deployment**
Agreed signing controls, operations and recovery.

<!-- Page 05 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

CUSTODY OPERATING BOTTLENECKS

## Where custody becomes expensive

The cost of custody includes the work between the wallet, the bank and the offline environment.

| A wallet-only stack | Disconnected cold operations | Inflexible architecture |
|---|---|---|
| The bank builds the service around key management. | Manual handoffs and separate evidence trails. | Fixed deployment choices or an unclear cost model. |
| More integration work | More operator effort | Higher change cost |

<!-- Page 06 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

DIGITAL ASSET STRATEGY

## Three strategic choices for digital asset custody

| Build | Buy | Partner |
|---|---|---|
| Develop in-house | Use a licensed custodian | Use a technology provider |

<!-- Page 07 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

THE BANK’S STRATEGIC CHOICE

## Custody: build in-house, outsource or partner

Decide who owns the technology and who carries the operating burden.

**01 BUILD — Build in-house**

POSITIVES
- Full design and security control

NEGATIVES
- Long, complex implementation
- High engineering and staffing cost
- Risk of falling behind
- Risk of monolithic build exposure
- Talent sourcing

**02 OUTSOURCE — Use a custodian**

POSITIVES
- Fast route to launch
- Less internal deployment effort

NEGATIVES
- No stack ownership; hard to switch
- Provider controls roadmap and fees
- Reliance on provider security
- Regulatory risk

**03 PARTNER — Technology partner**

POSITIVES
- Maintained white-label product
- [Customer]-held keys and approvals
- Hybrid or full on-premises
- Full integration into core banking
- Time to market

NEGATIVES
- Initial integration scoping

Full on-premises removes dependence on DFNS hosting; the software and update partnership remains.

<!-- Page 08 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

[Customer] SOLUTION OVERVIEW

## Technology partnership preserves bank control

DFNS provides the platform. [Customer] retains the client relationship and custody operating model.

**Custody fees absorb incremental margin**
A fee on assets or transfers rises as [Customer] grows. The bank gives up recurring margin instead of spreading a fixed software cost over more business.

**New products depend on the custodian’s roadmap**
A new asset, staking partner or approval workflow must fit the custodian’s service. [Customer]’s launch date depends on another company’s priorities.

**Client withdrawals depend on another firm’s decisions**
The custodian can pause withdrawals or restrict a shared wallet. [Customer] faces the client impact but cannot release those assets independently.

**One custody model may fail local requirements**
Key location, cold storage and approval controls may not fit a jurisdiction. [Customer] must secure changes or redesign the setup before it can launch.

**Exit becomes an asset migration project**
New addresses, transfers and unstaking/restaking may be required. A costly, disruptive exit reduces [Customer]’s ability to challenge pricing or terms.

**Incidents pass through an extra support layer**
[Customer] reports to the custodian, which escalates to its technology vendor. The bank waits through an extra handoff to diagnose and resolve incidents.

DFNS supplies the platform. [Customer] retains the custody business, Wallet keys, maker-checker and product decisions.

<!-- Page 09 (장 표지) — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

[Customer] SOLUTION OVERVIEW

# 01 Introduction to DFNS

<!-- Page 10 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT. 본문 글자는 pdftotext로 나오지 않아 렌더한 이미지에서 옮김 -->

EXECUTIVE SUMMARY

## The core banking platform for onchain finance

A shared platform for accounts, assets, controls and evidence across onchain finance.

**Who we are**
Onchain core banking. Blockchain middleware. The orchestration layer between classic and digital assets, run by people who built the old rails and engineered the new ones.

**What we do**
A series of modules to hold, move, control, and prove onchain workflows, from wallets to nodes, transactions, treasury, issuance, policy, governance, workflows, auth, certs, keys, and logs.

**Why it’s different**
Hundreds of fintechs and institutions, from day-one startups to [Reference customer] and [Reference customer]. Banks, brokers, payment services, asset managers, clearing houses, and the public sector.

**Who runs it**
Programmable, interoperable, modular, and built for security and scalability. Powered by our code and certified cryptography. Deliberately tech-only so we never compete with you.

| $200B+ | $10B+ | 20M+ | 100+ | 0 | 99.997% |
|---|---|---|---|---|---|
| assets secured | monthly volume | wallets | integrations | breaches | historical uptime |

<!-- Page 11 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT. 본문은 이미지(로고), 렌더한 이미지에서 옮김. 고객사 로고는 이름 대신 [Reference customer]로 적음 -->

CLIENT ADOPTION

## DFNS powers onchain finance across market segments

Banks, payments companies, fintechs and infrastructure providers build on DFNS.

| $200B+ | 1% | 500+ | 99.997% |
|---|---|---|---|
| client assets secured | of the global stablecoin volume | fintech and institutional clients | historical uptime since 2022 |

| BANKS | PAYMENTS | FINTECHS | TRADING | TOKENIZATION | INFRASTRUCTURE |
|---|---|---|---|---|---|
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |
| [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] | [Reference customer] |

<!-- Page 12 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT. 고객사 로고·이름은 [Reference customer]로 적음 -->

CLIENT REFERENCES

## Selected regulated clients and white-label platforms

Deployment scope for selected references

범례: Full on-premises · Signers on-premises

**Selected Banking Clients**

| 고객 | 배치 범위 |
|---|---|
| [Reference customer] | Moving Signer on-premises |
| [Reference customer] | Full on-premises |
| [Reference customer] | Full on-premises |
| [Reference customer] | Signers to be on-premises |
| [Reference customer] | Planned Full on-premises |
| [Reference customer] | Custom UAE Deployment |

**Selected Singapore Clients**

| 고객 | 배치 범위 |
|---|---|
| [Reference customer] | Moving Signer on-premises |
| [Reference customer] | Moving Signer on-premises |
| [Reference customer] | Signers on-premises |
| [Reference customer] | Signers on-premises |
| [Reference customer] | (배치 범위 표기 없음) |
| [Reference customer] | (배치 범위 표기 없음) |

**Selected White-label and sub-custody Clients**

| 고객 | 설명 | 역할 | 배치 범위 |
|---|---|---|---|
| [Reference customer] | DFNS deploys on premises for megabank | DFNS builds and deploys | Full platform on-premises for [Reference customer] Hardware |
| [Reference customer] | [Reference customer] | DFNS builds and deploys | Full platform on-premises in korea |
| [Reference customer] | Sub-custody for Banks in Japan | DFNS deploys | Offline signers on-premises in Japan & APIs |

<!-- Page 13 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT. 상자 본문은 pdftotext로 나오지 않아 렌더한 이미지에서 옮김 -->

REGULATORY DESIGN

## Built for the rules banks already operate under

Operational controls, infrastructure and evidence support the institution’s regulatory responsibilities.

**Control is the only test that matters**
Custody is defined by who can move assets, not who writes the software. When your keys authorize every transaction, the infrastructure beneath them is not the custodian.

**Infrastructure is not a financial service**
Providing technology to a regulated institution is not itself a regulated activity. Under MiCA, a provider that never controls client keys sits outside the definition of a crypto-asset service.

**Enforcement moved into the transaction path**
Compliance is no longer a report filed afterward. Sanctions screening, policy limits, and Travel Rule data run before a transaction is signed, so what shouldn’t execute, doesn’t.

**Your vendors are the regulator’s concern too**
DORA pulls technology providers into the regulated perimeter. Banks need exit rights, audit rights, and resilience guarantees from the infrastructure they depend on. Ours are built in.

BUILT TO ACCOMODATE
- United States · European Union · Singapore · Hong Kong · UAE · Brazil · Japan · Korea · Australia

BUILT TO FIT
- MiCAR · DORA · Travel Rule · CSDR · Genius Act · Clarity Act · FISMA

<!-- Page 14 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

DELIVERY / ASIA

## APAC implementation and support

A full team in Singapore, supported by global expertise and 24/7 coverage

REGIONAL PRESENCE

| Singapore | Hong Kong | Japan |
|---|---|---|
| Full local team | Office | Set up – Q1 2027 |

**Full team in Singapore**
Local solution design, implementation and integration support, with direct access to global leadership and experts.

**24/7 global support**
Coverage across time zones, backed by global engineering escalation.

<!-- Page 15 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT. 본문은 이미지(사진·로고), 렌더한 이미지에서 옮김. 사람 카드 아래 로고는 이전 소속 회사 로고 -->

TEAM AND BACKERS

## Built by people who have run financial infrastructure

Experience from financial institutions, technology providers and cryptography research.

| 이름 | 직책 | 카드 아래 로고 |
|---|---|---|
| Clarisse Hagège | CEO | Bank of America · Goldman Sachs · Crédit Agricole(CA 로고) |
| Christopher des Fontaines | CO-CEO | techstars · British Red Cross · Super Capital |
| Noah Cornwell | CTO | Gemini · MIK · Boston Technologies |
| Chris Sutton | CPO | mastercard · IBM · zerohash |
| Thibault de Murel | CISO | Google · Stellar · Ministère des Armées |
| Jared Klee | CRO | Bastion · Vouch · IBM |

TEAM COMPOSITION

| Engineering | Security | Solutions | Business |
|---|---|---|---|
| 40% | 20% | 20% | 20% |

BACKED BY
- Further Asset Management · Motive Partners · coinbase · SIG Susquehanna · White Star Capital · #Hashed · Semantic Ventures · bpifrance · Wintermute
- Zerohash · Google · Goldman Sachs · BlackRock · IBM
- Memo Bank · PayPal · Mastercard · Microsoft · AWS
- Thunes · Standard Chartered · Société Générale · Bank of America · Crédit Agricole
- Bitpanda · KKR · SoftBank · Gemini · Circle
- DFINITY · Stellar · Thales · HP · Galaxy

<!-- Page 16 (장 표지) — 머리말: 02 PLATFORM & BANK INTEGRATION -->

[Customer] SOLUTION OVERVIEW

# 02 Solution overview

<!-- Page 17 — 머리말: 02 PLATFORM & BANK INTEGRATION. 본문은 pdftotext로 나오지 않아 렌더한 이미지에서 옮김 -->

FINANCE NEEDS A NEW CORE

## DFNS is the core banking platform for onchain finance

A core banking system does mainly four things: (1) holds accounts, (2) moves assets, (3) enforces the rules, and (4) proves everything to auditors. DFNS is that system, rebuilt for blockchains and token-first operations. Every capability is programmable, governed by one control plane, deployable anywhere. Five hundred institutions, from day-one startups to [Reference customer] and [Reference customer], run on it in production today.

**Hold**
Everything starts with an account. Open one for any client, hold any asset, keep the definitive record of who owns what. Onchain, the account is a wallet.

**Move**
Value exists to move. Payments, transfers, trading, settlement, lending, treasury. Every instruction carried to finality, around the clock, at any volume.

**Control**
No rules, no system. Who may act, on which accounts, within what limits, with whose approval. Enforced before value moves, not reconstructed after.

**Prove**
Trust runs on evidence. Every action attributable, every balance reconcilable, every record ready for auditors, regulators, and clients.

그림(세 층, 위에서 아래로):
- Digital asset ecosystem
- DFNS
- Your existing systems

<!-- Page 18 — 머리말: 02 PLATFORM & BANK INTEGRATION -->

[Customer] INTEGRATION

## The custody layer behind [Customer]’s mobile wallet

The bank owns the app and authoritative ledger. DFNS supplies wallet, signing and transaction infrastructure.

그림(왼쪽 → 가운데 → 오른쪽):

**[Customer] SYSTEMS**
- Mobile banking app — [Customer] wallet experience
- Core banking and ledger — Customer balances and postings
- Identity and risk — KYC, customer controls, fraud
- Treasury and liquidity — Funding, redemption and reporting

→ APIs + SDKs →

**(DFNS)**
- Wallet-as-a-Service · Key Management · Node Management
- Transaction Management · Treasury Management · Tokenization Engine
- Policy Engine · Governance Engine · Workflows
- Authentication · Attestations · Audit Logs

→ Chain services →

**ONCHAIN ECOSYSTEM**
- Stablecoin networks — Approved assets and chains
- Stablecoin issuers — Bank-approved connections
- Liquidity providers — [Customer]-selected providers
- Node connectivity — [Customer] nodes or RPCs

[Customer] owns customer balances and liquidity. DFNS executes governed onchain transactions.

<!-- Page 19 — 머리말: 02 PLATFORM & BANK INTEGRATION. 본문은 pdftotext로 나오지 않아 렌더한 이미지에서 옮김 -->

[Customer] INTEGRATION

## DFNS offers a full API & Solution Suite to build onchain Finance

그림(층별 상자, 위에서 아래로):

**Interface Layer**
- User Interfaces — Web · Mobile · iFrame
- Programming Interfaces — REST · TypeScript · Go · Swift · Kotlin · Python · Java · Rust

**Application Layer**
- Authentication — WebAuthn · Passkeys · Encrypted Passwords · OIDC/SSO/SAML · Personal Access Tokens (PAT) · Social Login · IP Allowlisting
- Policy & Governance — Rules · Roles · Quorums · Limits · Allow Lists · Identity and Access Management (IAM) · Role-Based Access Controls (RBAC) · Verify-Then-Sign · Maker-Checker · Validation Gate
- Workflows & Automations — Approval Flows · Schedulers · Event-Driven Orchestration · Service Accounts · Agents · Conditions
- Wallet-as-a-Service — Multichain access · Balances · Adresses · Omnibus · Org or User-owned · Token Data · Import/Export · Segregated
- Transaction Management — Clear Signing · Batching · Fee Sponsors · ABI Decoding · Finality · Encrypted Tx · Nonce · Broadcast
- Treasury Management — Positions · Rebalancing · Sweeps · Notifications · Swaps · Yield Routing · Reconciliation · Portfolios
- Tokenization Engine — Token Issuance · Burning · Pausing · Token Lifecycle · Smart Contract Import · Minting · Clawback · Function Calling
- Third-Party Integrations — On/off ramps · Yield · Market Data · Tax & Accounting · Exchanges · Payments · Core Banking · Compliance
- Audit Log — Every Action Signed and Recorded · Tamper-Evident · Exportable · Regulator-Ready

**Infrastructure Layer**
- Key Management — Multi-Party Computation (MPC) · CloudHSM · Offline Signers · Hardware Security Modules (HSM) · Trusted Execution Environment (TEE) · Crypto agility · IBM OSO
- Node Management — Bring Your Own Node (BYON) · Queuing · Indexing Engine · Internal RPC · Retries · Status Management · Mapping · Node Routing · Backup Providers · Idempotency
- Attestations — Key Location Proof · Confidential Computing Attestation (AWS Nitro, IBM HPVS, Google CC) · Certifications · Encryption
- Backup & Disaster Recovery — Active-Active Continuity · Multi-Layered Backup Recovery (Offline · Third-Party · Self-Hostable) · Geo-Redundancy · Code Escrow · Fund Escrow

<!-- Page 20 — 머리말: 02 PLATFORM & BANK INTEGRATION -->

API-FIRST / CUSTOM APPLICATIONS

## 400+ APIs support bank-owned products on one platform

[Customer] builds the mobile wallet and business logic on DFNS APIs, within an agreed Korean deployment.

**400+ API endpoints**
The DFNS dashboard uses the same APIs as client applications.

REST APIs and SDKs

그림(위에서 아래로):
- Custodial wallets — Omnibus wallet operations
- Transfers — Deposit and withdrawal flows
- Bank integrations — Ledger and liquidity services
- ↓
- DFNS API PLATFORM — Wallets and key management · Authorization and signing · Transactions and events · Shared security controls
- [Customer] Core Banking

**INTEGRATION SCOPE** Connect the mobile app, customer ledger, liquidity services and compliance controls to DFNS APIs.

<!-- Page 21 — 머리말: 02 PLATFORM & BANK INTEGRATION -->

[Customer] / WALLET OPERATING MODEL

## One API foundation for the stablecoin wallet service

The bank controls the customer experience and financial records. DFNS provides the onchain execution layer.

| Customer experience | Payment operations | Bank services |
|---|---|---|
| Inside the banking app | Omnibus wallets | Liquidity and ledger |
| Balances and transaction history<br>Deposit and withdrawal requests | Bank-owned signing controls<br>Hot and cold wallet operations | Customer entitlements<br>Mint / burn business logic |

SHARED DFNS API STACK / 400+ ENDPOINTS
- Identity, policies and governance
- Wallets and key management
- Wallet and transaction workflows
- Blockchain access, events and audit

**DEPLOYMENT SCOPE** Dedicated Korean environment. Full on-premises is the baseline;

<!-- Page 22 — 머리말: 02 PLATFORM & BANK INTEGRATION -->

CORE BANKING / RECONCILIATION

## [Customer] reconciles omnibus wallets to its Banking ledger

Customer entitlements stay in the bank’s ledger. DFNS supplies transaction status and audit evidence.

그림(왼쪽 → 오른쪽):
- BANK SYSTEM OF RECORD — Core Banking ledger — Individual entitlements · Financial postings
- → Instruction →
- DFNS — Governed Wallet execution — Governed signing and transfers · Events and audit records
- → Transaction →
- BLOCKCHAIN — Blockchain ledger — Pooled onchain holdings · Confirmations and finality
- (BLOCKCHAIN → BANK SYSTEM OF RECORD) CONFIRMED EVENTS AND STATUS RETURN TO THE BANK

| | | |
|---|---|---|
| 01 | Link the instruction | Customer record, DFNS ID, transaction hash |
| 02 | Match the balances | Customer entitlements and omnibus holdings |
| 03 | Handle exceptions | Pending, failed, duplicate and reorg events |

<!-- Page 23 — 머리말: 01 [Customer] PRIORITIES & DFNS FIT -->

KOREA / CONTROL REQUIREMENTS

## Controls for [Customer]’s Korean custody review

Confirm the legal scope and operating requirements for the proposed stablecoin service before launch.

| REQUIREMENT TO CONFIRM | PROPOSED CONTROLS AND RESPONSIBILITIES |
|---|---|
| Business scope & registration<br>Applicable VASP requirements | [Customer] confirms permitted services and required registrations.<br>The technology proposal does not establish regulatory approval. |
| Customer asset protection<br>Segregation and cold custody | Separate bank and customer assets and reconcile entitlements.<br>For in-scope VASPs, the cold-wallet rule is at least 80% by economic value. |
| Korean hosting<br>Account requirement | Host the platform, private data and key management in Korea.<br>Scope backups, support access and any cross-border data flows. |
| AML/CFT & governance<br>Applicable obligations | Connect bank KYC, screening and Travel Rule workflows.<br>Apply approval quorums, limits and auditable transaction controls. |
| Operations & resilience<br>Service-specific obligations | Agree insurance / reserve duties, recovery and incident processes.<br>Test hot / cold operations and retain evidence for bank review. |

Sources: FSC, 25 June 2024; Virtual Asset Business Supervision Regulation, Art. 6. Applicability requires legal review.

<!-- Page 24 (장 표지) — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES -->

[Customer] SOLUTION OVERVIEW

# 02.1 Solution offering Deep dive

<!-- Page 25 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽(pdftotext로 글자 안 나옴), 렌더한 이미지에서 옮김 -->

**Wallet-as-a-Service**

## Wallets are the new bank accounts

**Any account structure**
Company-owned or user-owned, omnibus or segregated, B2C or B2B, any asset class. Mapped to how your business already holds assets.

**Every chain, one model**
100+ blockchains, EVM and non-EVM, public and permissioned. One wallet model across all of them.

**Every custody model**
HSM, CloudHSM, MPC, TEE or other KMS types. Passkeys, biometric scans, PIN codes for users. You choose who holds the keys.

**Humans, systems, and agents**
User-operated, service-operated, or autonomous agents. Every wallet type can run under the limits you set.

그림(코드 창 `wallet.create.ts`, 일부는 앞 창에 가려 잘림):

```
// Create a wallet

POST /v2/wallets
{
  "network":    "EthereumMainne
  "custody":    "org-controlle
  "signingKey": "MPC"
}

201 Created
{
  "id":       "wa_3f8b9c2e",
  "address":  "0x7a2f…c4E1",
  "status":   "Active"
}
  "kind":
"TransactionAmountLimit",
  "configuration": {
    "limit": 10000,
    "currency": "USD"
```

그림(화면 "Create a wallet"):
- Wallet name: Treasury Wallet
- Network: Ethereum
- Add a tag · Add — Treasury · Org-controlled
- Advanced options
- External ID: 945394593459345
- Key Store: MPC - or-yanke-mars-6ulofamogg84s87v
- Cancel · Create

IN PRODUCTION
- [Reference customer] runs self-custody for 1,000,000+ users
- [Reference customer] embeds wallets to onboard institutional funds
- [Reference customer]’s official prediction market runs on DFNS

<!-- Page 26 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Key Management**

## Run any key anywhere

**Born distributed, never whole**
With MPC, keys are created as separated shares, from independent entropy, assembled nowhere. No seed phrase, no master secret.

**Every technology, every curve**
MPC, HSM, TEE, offline, combinable in one setup. Every curve (ECDSA, EdDSA, Schnorr, STARK) and derivation (BIP 34, SLIP 10).

**Cryptography we build ourselves**
Our open-source MPC implementations (CGGMP24, FROST) are peer-reviewed and independently audited. Our protocol (KU25) is patent-pending.

**Recovery without trust**
Multi-layered backups, offline storage, third-party DR, and break-glass export via PKCS#11. Your keys outlive your agreement with us.

그림(코드 창 `KEY.GENERATE.TS`, 일부는 앞 창에 가려 잘림):

```
// Generate a key — sharded,

POST /v2/keys
{
  "scheme":  "ECDSA",
  "curve":   "secp256k1",
  "custody": "MPC"
}

201 Created
{
  "id":        "key_9f3c2e",
  "publicKey": "0x04a1…7d",
  "status":    "Active"
}
```

그림(화면 "key_9f3c…2e", ACTIVE):
- ECDSA · secp256k1 · non-exportable
- Share 01 — MPC NODE · CLOUD A
- Share 02 — MPC NODE · CLOUD B
- Share 03 — HSM · AIR-GAPPED
- distributed across 3 shares · Add

IN PRODUCTION
- [Reference customer] run on DFNS and connects its own HSMs and VMs to the same control plane

<!-- Page 27 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Node Management**

## Every network under control

**Managed node fleet**
DFNS-operated nodes across every supported network, with smart routing, multi-provider redundancy, and automatic failover.

**Bring your own node**
100+ available networks with our nodes, or use your nodes when control, latency, or regulation demands it.

**Indexing engine on top**
Onchain data mapped, normalized, serialized, and deduplicated in real time. Retries, queuing, routing, and idempotency built in.

**Integrity, verified**
Onchain data validated and cross-checked rather than trusted. No single provider’s answer is taken as truth.

그림(코드 창, 일부는 앞 창에 가려 잘림):

```
// Register a node — or use the managed fleet

POST /v2/networks/nodes
{
  "network":  "EthereumM
  "kind":     "managed",
  "routing":  "multi-pro
}

201 Created
{
  "id":       "nod_7d1a4
  "latency":  "42ms",
  "status":   "Healthy"
}
```

그림(화면 "Node fleet", MULTI-REGION):

| NETWORK | PROVIDER | LATENCY | STATUS |
|---|---|---|---|
| Ethereum | Managed | 42ms | Healthy |
| Solana | Managed | 38ms | Healthy |
| Polygon | BYO | 51ms | Healthy |
| Arbitrum | Managed | 64ms | Healthy |

IN PRODUCTION
- DFNS operates the node infrastructure of [Reference customer] Chain for the [Reference customer] Foundation and [Reference customer]: the network where the Digital Dirham stablecoin (DDSC) is issued.

<!-- Page 28 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Transaction Management**

## From intent to finality

**Blockchain fluency**
Transaction formatting, nonce management, fee estimation, and token standards handled per chain behind one consistent API.

**Built for volume**
~0 failure rate. Our APIs can execute 1,000+ transactions per second, manage nonces bump fees, and rebroadcast until final.

**Automation-friendly**
Service accounts initiate under scoped credentials, multi-step transactions can become scheduled or event-driven workflows.

**Tracked to finality**
Signing, broadcasting, and settlement tracked as three separate states, with automatic rebroadcasts and reorg detection.

그림(코드 창, 일부는 앞 창에 가려 잘림):

```
// Broadcast a transa

POST /v2/wallets/wa_3
{
  "to":    "0x9c4e…21
  "value": "1.5 ETH"
}

201 Created
{
  "id":    "tx_7b2d9c
  "state": "Broadcast
  "final": "Pending"
}
```

그림(화면 "tx_7b2d9c", Ethereum · 1.5 ETH → 0x9c4e…21aF):
- 단계: Initiated → Signed → Broadcast → Confirmed(4)
- DELIVERY: Signature, broadcast & settlement tracked as three separate states.
- From: Treasury wallet Base
- Search the Address Book
- Pay the fees with another wallet
- Make this a transfer Offer
- Treasury · Org-controlled
- Reset · Transfer

IN PRODUCTION
- [Reference customer] runs multichain payout flows on DFNS, billions monthly, with drastically reduced failure rates.

<!-- Page 29 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Treasury Management**

## The treasury control tower

**One control plane**
Balances, positions, approvals, and audit across every wallet, chain, and entity. One screen, all assets, in real time.

**Govern like an institution**
One control plane with quorums, policies, limits, and allowlists on every move. The initiator is never the approver.

**Put idle assets to work**
Sweep, rebalance, swap, stake, and route from one surface. Every move under policy, every counterparty replaceable.

**Close the book from your own system**
Continuous reconciliation, not a month-end rebuild. Sync to your ERP, hand auditors a signed record.

그림(코드 창, 앞 창에 가려 앞부분만 보임): `// Move i…` · `POST /v2/…` · `"from":` · `"action…` · `"asset"` · `201 Creat…` · `"id":` · `"policy…` · `"status…`

그림(화면 "Assets Under Custody"):
- 원그래프 가운데: $1,230,708.37 · 23%
- Asset by network
  - Bitcoin

    | Assets | Amount | Price |
    |---|---|---|
    | BTC | 102.345 BTC | $90,035 |
    | BTX | 12.222BTX | $90,035 |

  - Ethereum
  - USDC
  - Solana
  - Other

IN PRODUCTION
- Corporate treasuries access tokenized money market funds through [Reference customer] ($1B in 18 months) with DFNS as the treasury wallet layer.

<!-- Page 30 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 이미지에서 옮김 -->

**Tokenization Engine**

## Wallets are the new securities accounts

**Issue any standard, any chain**
Audited templates or bring your own contracts. ERC-3643, SPL-22, CIP-56, and many other contract standards across 100+ networks.

**Govern like a cap table**
100+ token lifecycle controls, like mint, burn, freeze, claw back, and transfer limits, each under its own policy.

**Distribute to holders and buyers**
Embed passkey wallets for your holders, list into a network of venues and buyers. Issue the asset and place it, on one platform.

**Settle where tokens meet payments**
Coupons, dividends, and redemptions paid to every holder wallet. Token delivery paired with stablecoin settlement, for true DvP.

그림(코드 창, 앞 창에 가려 앞부분만 보임): `POST /v2/to…` · `"standard…` · `"network"…` · `"supply"…` · `201 Created` · `"id":` · `"address"…` · `"status"…`

그림(화면 "USDC", ERC-3643, MULTI-REGION):
- 1,000,000 · held by 1,284 wallets
- Circulating 620K · Treasury 380K
- Mint · Burn · Freeze
- Back

IN PRODUCTION
- [Reference customer] issues USDCx on Canton through DFNS
- [Reference customer] issues BaFin-regulated EUR stablecoins with DFNS.

<!-- Page 31 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽(pdftotext로 글자 안 나옴), 렌더한 그림에서 글자를 옮김 -->

**Workflows**

## Maker, checker, watcher

**Automate routine, escalate the exception**
Service accounts clear the 95% that's safe, humans take the exceptions. Abstain when uncertain, and a human in the same group decides.

**Event to actions**
Every onchain or platform change fires a signed webhook, and every webhook drives a workflow. No polling, no missed event.

**Segregation of duties, enforced**
Policy separates the initiator from the approvers, in quorums you set. Four-eyes or more, made structural, not procedural.

**Audited end to end**
Every action, approval, and API call signed by the identity that made it, and logged. Non-repudiation without paperwork.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `POST /v2/workflows` · `{` · `"trigger": "tran` · `"action": "requ` · `"quorum": "2-of` · `}` · `201 Created` · `{` · `"id": "wf_6c` · `"status": "Armed` · `}`
- wf_6c3e · ACTIVE
- transfer.created → signed webhook
- 1 Service account — Clears the 95% that's safe — automatically.
- 2 Human approval — 2-of-3 quorum · four-eyes · initiator ≠ approver.
- 3 Signed & logged — Every action signed by its identity, recorded.
- Add

IN PRODUCTION — [Reference customer 로고] [Reference customer] runs licensed custody in multiple jurisdictions on DFNS, every operation cleared through maker-checker approvals, without manual ops.

<!-- Page 32 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Policy Engine**

## The control plane for every action

**Rules, in code**
Amounts, velocity, destinations, allowlists, originators. Composable primitives, versioned and deployed like any other infrastructure.

**Approvals that scale**
M-of-N quorums across multiple groups, with service accounts in the mix. Compliance signs off without leaving the dashboard.

**Enforcement by cryptography**
Policy runs inside the signing path, not the application layer. No bypass, no shadow approvers, not even by DFNS.

**Compliance, built in**
Chainalysis, Global Ledger, Elliptic, Sumsub, Notabene and other KYT sources as first-class conditions. Block, freeze, or escalate before signing.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `// Define a` · `POST /v2/pol` · `{` · `"rule":` · `"max":` · `"action":` · `}` · `201 Created` · `{` · `"id":` · `"status":` · `}`
- New Policy · ACTIVE
- 단계: 1. Activity · 2. Rules · 3. Action · 4. Filter · 5 Summary
- Name of the policy: Signature
- Select the kind of activity you want to protect by a policy:
  - Wallet Operation — Signature, Transfer
  - Incoming transaction — Wallet Operation
  - Assign or Modify permissions — Permission
  - Create or Modify a policy — Policies (선택됨)
- Next

IN PRODUCTION — [Reference customer 로고 4개] — The regulated custodians run on it and enforce licensing obligations through DFNS policy engine.

<!-- Page 33 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Authentication**

## Every approval, signed

**Keys in the secure element**
The signing key is generated inside a secure element. DFNS only ever receives the public key and the signature. Never held, never seen.

**Phishing-resistant by design**
Public-key WebAuthn: no password or shared secret to steal. Every action takes a fresh signature, so a stolen session or token signs nothing.

**Non-repudiable by signer**
Every action carries a signature bound to a specific human and device. Who approved what is proven, not logged on trust.

**The root of the proof**
Cryptographically signed, human consent that the Governance Engine can verify and Audit Logs can record. The other modules build on this signature.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `// Sign on device — We` · `POST /v2/auth/challeng` · `{` · `"action": "transfer.` · `"device": "passkey"` · `}` · `201 Created` · `{` · `"id": "ch_1d9` · `"signature": "0x3f…a` · `"status": "Verifi` · `}`
- Sign with your passkey
- Passkeys is a type of credential you — and your users can create to authenticate with DFNS
- MacBook Pro · Secure Enclave — signed 0x3f…a2
- Whitelisted Passkey - Domains (Relying Party ID): Dfns.co · Localhost · google.com
- New Passkey

IN PRODUCTION — [Reference customer 로고 2개] — rus hardware-backed strong authentication across millions of users in Africa and Japan, consumer scale, no shared secrets.

<!-- Page 34 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Governance Engine**

## Sign only what you can prove

**No black-box trust**
Every critical record is committed to a Merkle tree. Change one row and the root breaks, trust fails the moment data changes.

**Intent signed on-device**
Zero keys and credentials held by DFNS. Intent is signed on the user's own device. We cannot forge, replay, or alter it.

**Two components you run**
The Governance Engine validates when a Signer signs onchain transactions. You run both, nothing to sync, and no keys held by DFNS.

**TEEs optional, integrity built in**
The proof is cryptographic, not hardware-bound. Use enclaves if you want them; integrity holds either way.

그림(코드 창과 화면):
- request.verify.ts
- `// Re-prove the chain before signing` · `POST /v2/requests/rq_8f2a/verify` · `200 OK` · `{` · `"request": "rq_8f2a",` · `"chain": "Verified",` · `"signer": "Cleared"` · `}`
- rq_8f2a — intent: transfer · 1.5 ETH → 0x9c4e…21aF — Verifying
- RE-PROVING THE ENTIRE CHAIN OF INTENT
  - Intent signed on-device — passkey signature verified
  - Policy cleared — all conditions passed
  - Quorum met — 2-of-3 approvals collected
  - Chain re-proven — Merkle root intact
- Signer: Cleared — blockchain signer may now sign — two components you run

IN PRODUCTION — [Reference customer 로고 3개] — Run sensitive operations in markets where control and sovereignty are non-negotiable.

<!-- Page 35 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Attestations**

## Proof you can hand an auditor

**TEE attestation**
AWS Nitro, IBM HPVS and other VMs attest that the running code is the measured code published in our manifests, inside an isolated enclave.

**Know your key (KYK)**
Prove where every key lives and which controls bind it (MPC key share, HSM, or enclave) without exposing the key itself.

**Proof of reserves**
Verifiable, point-in-time evidence of asset holdings for auditors, regulators, and counterparties.

**Technical assurance**
End-to-end technical assurance that configured policies are actually enforced. Attestation is the hardware root of that assurance.

그림(코드 창과 화면):
- attestation.get.ts
- `// Prove the environment — measured code` · `GET /v2/attestations/enclave` · `200 OK` · `{` · `"enclave": "AWS Nitro",` · `"measure": "sha384:9f2c…",` · `"match": true` · `}`
- Attestation — att_9f2c — Verified
  - ENCLAVE: AWS Nitro
  - MEASUREMENT: sha384:9f2c…8d
  - MANIFEST: published & matched
  - KEY LOCATION: MPC share · never exposed
- Running code = configured code
- Hardware root of trust · point-in-time proof for auditors & regulators

IN PRODUCTION — [Reference customer] connects confidential VMs to DFNS, where attestation proves the environment guarding institutional assets is the approved one, verifiable by the auditor.

<!-- Page 36 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

**Audit Logs**

## An immutable record of everything

**Independently verifiable**
Each event carries the WebAuthn signature that authorized it. Your auditor recomputes it against the public key, alter any event and it fails.

**Exportable and regulator-ready**
CSV for review, JSON with the key materials for verification. Scheduled exports feed your SIEM, warehouse, or GRC tool, mapped to SOC2.

**Every action, every actor**
Who, what, when, and the signature behind it, for users and service accounts alike. The same passkey signature from the approval, recorded.

**Consolidated across the estate**
One coherent record across chains, wallets, entities, and deployments, not fragments to reconcile.

그림(코드 창과 화면, 코드 창은 오른쪽이 가려짐):
- `// Export the record` · `GET /v2/logs?format=j` · `200 OK` · `{` · `"events": 1284,` · `"signed": true,` · `"export": "SOC2-map` · `}` · `"events": 1283,` · `"signed": true,` · `"export": "policy-s` · `}`
- Audit log — Search... — Filter — Create Role

| Role | Permissions | Action |
|---|---|---|
| ManagedFullAdminAccess | All | Policy set |
| Manager (Template) | Settings | Settings |
| Approver (Template) | Policies, Activity | Policy set |
| Auditor (Template) | View Only | Export |
| CustomRole | Custom | Export |

ESMA — 4 of the 17 MiCA-authorized EMT issuers and ~6% of all MiCA CASPs run on DFNS (Counts per ESMA register, 2026)

<!-- Page 37 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

ONE INTEGRATION, EVERY CHAIN

## 100+ blockchains. One API.

Every network is a first-class citizen. Transaction formatting, indexing, and policy enforcement.
DFNS supports every signature scheme. New chains land in weeks—not quarters.

| Primary Public Blockchains | Permissioned Blockchains | Secondary Public Blockchains |
|---|---|---|
| Arbitrum, Base, Bitcoin, Ethereum, Optimism, Polygon, Solana, Stellar, Tron and more... | Arc, Canton, Ripple, Rayls, Tempo, ADI, Plume, Besu, Codex and more... | Ton, Celo, Aptos, Sui, Cardano, Robinhood, Kaspa, Cosmos and more... |

<!-- Page 38 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

## We integrate. You orchestrate

One marketplace, 100+ providers across all categories. Connect what you already use and what you'll choose next, every connection inheriting your policies.

그림(분류별 제공자 로고와 이름):
- Payments: Bitso, Blindpay, Borderless, Brale, Bridge, Capa, Cobre, Damisa, Depasify, Ramp, Triple A, Trace Finance, Walapay, Yellow Card
- Swaps: Uniswap, Hyperliquid, Circle CCTP
- Staking & allocations: Aave, Colossus, EtherFi, Figment, Kiln, M0, Morpho, Spiko, Yield.xyz
- Smart contracts: Biconomy, WalletConnect, Zerodev
- Trading: Elwood, Talos, Trever, Wyden, Haruko, Semiliquid, BridgeportMQ
- Backups: Circuit, Coincover, Station70
- Compliance: Chainalysis, Elliptic, Global Ledger, NotaBene, Scorechain, Sumsub
- Exchanges: Binance, Coinbase, Kraken, Bitstamp
- Accounting: Bitwave, Cryptio
- Key hardware (HSMs): AWS CloudHSM, IBM, Securosys, Thales, Ultimaco, Yubico
- Market Data: Coingecko, Kaiko
- Tokenization: Apex, Bitbond, Circle Mint, Nomyx, Zoniqx
- Core Banking & Banking-as-a-Service: Mambu, Temenos, Thought Machine, Oracle
- Cloud: Thales Cloud, Google Cloud Platform, IBM Cloud, Microsoft Azure, AWS

<!-- Page 39 — 머리말: 02.1 PLATFORM & BANK INTEGRATION / CAPABILITIES. 이미지 쪽, 렌더한 그림에서 글자를 옮김 -->

INFRASTRUCTURE IS ONLY AS USEFUL AS ITS REACH

## All the liquidity. No lock-in

The closed-network pitch says liquidity lives inside one vendor's club.
DFNS connect you to every venue, counterparty, and rail you choose with no gatekeeper in the flow.

**Payments**
Borderless, Bridge, Ramp, Yellow Card, Triple-A, Bitso, Blindpay, every major corridor.
(로고: Bitso, Blindpay, Borderless, Bridge, Ramp, Yellow Card, Triple A)

**OTC & market makers**
Wintermute, Susquehanna, Hercle, Keyrock, DRW, Cumberland, and other brokers accessible via API.
(로고: Wintermute, Susquehanna, Hercle, Keyrock, DRW, Cumberland)

**Issuance**
Stablecoin mint/redeem (Circle, Tether, USDG, EUR-CV and many other stablecoins).
(로고 4개, 이름 글자 없음)

**Exchanges**
Coinbase, Kraken, Binance, Bitstamp, account connectivity, buy/sell deepening on the roadmap.
(로고: Kraken, Binance, Coinbase, Bitstamp)

**Peer-to-peer**
Uniswap, Hyperliquid, DEX swaps and DeFi access, policy-governed like everything else.
(로고: Hyperliquid, Uniswap)

**Cross-chain**
Circle CCTP, native USDC movement between chains, no wrapped-asset risk.
(로고 5개, 이름 글자 없음)

<!-- Page 40 — 머리말: 03 DEPLOYMENT & OPERATIONS. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03 Deployment options for [Customer]

<!-- Page 41 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

DEPLOYMENT MODELS

## [Customer]'s deployment shortlist

Full on-premises is the baseline. Dedicated AWS Korea is an alternative, subject to bank approval.

| Shared SaaS | Dedicated AWS Korea | Full on-premises |
|---|---|---|
| Outside the current brief | Alternative for bank review | Baseline for [Customer] |
| A shared DFNS-hosted platform is not included in [Customer]'s proposed scope. | An isolated Korean-region environment. | [Customer] hosts the application, Governance Engine and signers in Korea. |
| Shown only as a platform deployment reference. | Agree the account owner, operator, support access and signing placement. | Private cloud or a separately scoped bank data centre. |

Choose the deployment before the pilot. Full on-premises can be the starting point; a hosted-first migration is not required.

<!-- Page 42 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

DEPLOYMENT OPTIONS

## Platform hosting and signing are separate choices

Shared SaaS is outside the brief. Both shortlisted options require an agreed Korean hosting and operating model.

그림(세 상자, 각 상자에서 CONTROL PLANE → SIGNING PLANE 화살표):
- Shared SaaS — CONTROL PLANE: DFNS platform → SIGNING PLANE: DFNS signing
- Dedicated AWS Korea — CONTROL PLANE: Isolated platform → SIGNING PLANE: [Customer] signing — Bank-controlled signing · Alternative for bank review
- Full on-premises — CONTROL PLANE: [Customer] platform → SIGNING PLANE: [Customer] signing — Bank-controlled signing · Baseline in Korea

<!-- Page 43 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

PLATFORM OVERVIEW

## The DFNS technology stack

Application services, governance integrity and blockchain signing.

| Layer | |
|---|---|
| Application layer — Business services and controls | Wallets and Tokenization Engine<br>Transactions, APIs and blockchain connectivity<br>Roles, permissions, policies and approval workflows |
| Data Integrity Layer — Integrity and control layer | Governance keys, Governance Engine & Validation Gate<br>Verify signed intent, credentials and permissions against governed records |
| Signing Layer — Blockchain signing layer | Key Management and Signer<br>HSM, MPC or both for blockchain transaction signing |

<!-- Page 44 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

DEPLOYMENT / INFRASTRUCTURE

## Choice of hardware, cloud and hosting environment

Choose your HSM, any cloud or your own data center. DFNS gives you control over both hardware and hosting.

| | CONSTRAINED DEPLOYMENT MODELS — Cloud-only platforms | CONSTRAINED DEPLOYMENT MODELS — Hardware-bound platforms | DFNS — YOUR INFRASTRUCTURE CHOICE |
|---|---|---|---|
| Where you deploy | Vendor-hosted cloud | Infrastructure tied to prescribed hardware | Any cloud, hybrid or your own data center |
| How you secure keys | Vendor's supported signing stack | Specific HSM vendors or proprietary appliances | Your choice of HSM Hardware & MPC deployment |

No lock in into a cloud vendor or HSM vendor. One set of DFNS APIs and controls
[Customer] can freely choose its operating infrastructure and hardware.

<!-- Page 45 — 머리말: 03 DEPLOYMENT & OPERATIONS -->

PLATFORM MODULARITY

## Deployment choices across the stack

Select the approved Korean hosting model, operator and signing technology.

**01 Deployment**

| | Full on-premises | Dedicated Korea |
|---|---|---|
| Application layer | [Customer]-hosted | Isolated Korean environment |
| Data Integrity Layer | [Customer]-hosted | Bank-controlled in Korea |
| Signer Layer | [Customer]-hosted | Agreed Korean signer setup |

**02 Infrastructure** — Korean location and bank approval
- (AWS 로고) Private AWS Korea
- (Azure 로고) Azure: separate scope
- Bank data centre — Korea / scoped deployment
- Other private — targets: separate scope
- HOSTING TARGETS AND OPERATING RESPONSIBILITIES REQUIRE AGREED SCOPE

**03 Signing**
- MPC — Signing algorithms — CGGMP or KU25
- HSM — Hot AND air-gapped aka Cold — (로고) securosys, THALES, IBM, yubico

<!-- Page 46 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03.1 Signing layer

<!-- Page 47 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING OPTIONS / OVERVIEW

## MPC and HSM in one DFNS solution

MPC and HSM can coexist. Select signer ownership, location and hot / cold operation separately.

그림:
- DFNS wallet platform — MPC and HSM wallets, side by side
- MPC — Distributed key shares
  - SIGNER HOSTING AND OPERATION
  - SaaS — DFNS operates all signers. Shared SaaS is outside this brief.
  - Hybrid — Signers split across operators, in agreed Korean locations.
  - On-premises — [Customer] operates all signers in its Korean environment.
- \+ HSM — Hardware-protected keys
  - DEPLOYMENT: Cloud HSM · On-premises HSM
  - OPERATING MODE: Hot / connected or Cold / offline (air-gapped)

<!-- Page 48 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / MPC

## [Customer] chooses where its MPC signers run

The baseline keeps signers with [Customer]. An approved co-signing setup is a separate design choice.

**ENTIRE QUORUM AT [Customer] — ON-PREMISES MPC**

그림: All MPC shards sit within [Customer] — P1 Share · P2 Share · P3 Share · P4 Share · P5 Share

**Example 3-of-5 reference configuration**
All five shares can run within [Customer]. DFNS holds no share. The signing protocol never assembles the full private key.

**SHARED QUORUM ACROSS OPERATORS — CO-SIGNING**

그림: Optional co-signing model, subject to bank approval — [Customer] 2 shares · DFNS 2 shares · Partner 1 share

**Threshold above each operator's share count**
A 3-of-5 split across 2 / 2 / 1 shares requires more than one operator to sign. Separate administration is essential. Other thresholds can be agreed.

Thresholds and operators are design choices. All selected locations must meet the Korean hosting brief.

<!-- Page 49 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / HSM

## HSM signing with leading hardware providers

[Customer] selects the hardware and operating procedure. DFNS provides integrations and production support.

그림(두 상자, 위에서 아래로):
- Connected signing — Automated requests and responses
  - DFNS platform
  - [Customer]-operated HSM driver
  - [Customer]-controlled HSM
  - Requests and signatures stay within the agreed connected environment.
- Offline signing — Authorized batches and controlled media
  - DFNS platform
  - PHYSICAL AIR GAP
  - Offline signing workstation
  - [Customer]-controlled HSM
  - No live network connection crosses the gap.

Enterprise HSM integration
PKCS#11 support

<!-- Page 50 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / INSTITUTIONAL COLD WALLET

## Offline custody controls for [Customer]

[Customer] selects the HSM and cold-wallet policy. DFNS provides the agreed offline signing and recovery package.

**Hardware-agnostic**
Choose from supported HSM models.
Confirm security certifications, algorithms and operating procedures during design.

**Productized offline wallet**
DFNS supplies the agreed offline signing flow, controller software and operating runbooks.
Hardware and integration scope are confirmed jointly.
Fireblocks KeyLink: agent + HSM integration services.

**Policy-controlled cold signing**
Policy checks and approvals stay in the workflow.
Governance verifies supported signed intent and identity controls before key use.

**Recovery and Backup for HSM failure**
HSM replication, cloning and backup procedures.
Stateless design with hardware-bound wrapped keys.
Recover with the HSM master-key backup and encrypted key database.

BANK ACCEPTANCE Validate cold-storage allocation, offline ceremonies & recovery against the bank's Korean control requirements.

<!-- Page 51 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

SIGNING / INSTITUTIONAL COLD WALLET

## A complete cold wallet, on [Customer]'s choice of HSM

DFNS supplies the software, governance controls and recovery procedures.

그림: DFNS OFFLINE SIGNING FOR [Customer]
- Policies · Approvals · Governance · Audit
- AIR GAP — APPROVED PAYLOAD VIA PHYSICAL MEDIA
- Offline signer + HSM — Verify authorization, then sign
- (점선 화살표) HSM replica / backup — Protect the master wrapping key
- Hardware-bound double wrapped keys stored in an encrypted database

**01 Hardware-agnostic**
Multiple HSM vendors.
FIPS 140-2/-3 Level 3 options.

**02 Maintained HSM integration**
DFNS supplies the agreed controller, deployment package and runbooks.

**03 Recover after HSM failure**
Replication, cloning and backup reduce single-HSM failure risk.

Confirm HSM model, Korean location, offline procedures and recovery evidence during solution design.

<!-- Page 52 — 머리말: 03.1 DEPLOYMENT & OPERATIONS / SIGNING -->

## Signing flow across the air gapped Cold signer

그림(세 칸 시퀀스: YOUR TEAM · ONLINE — OPERATOR / DFNS PLATFORM — PLATFORM / YOUR SITE · AIR-GAPPED — OFFLINE SIGNING UNIT, 가운데 AIR GAP):
1. Initiate signing batch (OPERATOR → PLATFORM)
2. Policy evaluation (PLATFORM)
3. Governance signature (PLATFORM)
4. Download approved payload (PLATFORM → OPERATOR)
5. Carry SD card across air gap (OPERATOR → OFFLINE SIGNING UNIT)
6. Verify governance (OFFLINE SIGNING UNIT)
7. Authorize & sign in HSM (OFFLINE SIGNING UNIT)
8. Attest response (OFFLINE SIGNING UNIT); SD response returns to operator
9. Upload · verify · broadcast (OPERATOR → PLATFORM)

DFNS platform: policy evaluation, governance approval and verification
Your environment: operator, offline signing unit and HSM
SD card transport is the only channel across the air gap.

<!-- Page 53 — 머리말: [Customer] / PROPOSED CUSTODY CONTROL. 인쇄 쪽 번호 없음 -->

## Reconciliation gates buffer liquidity

Each tranche stays two way while its signed reconciliation attestation is current.

그림(왼쪽에서 오른쪽):
- BANK OR APPROVED ATTESTER — Signed statement onchain at each interval (Buffer tranches 위)
- Hot funds — Online signing · Operating liquidity — Available for day-to-day customer flows based on allowed Treshhold
- (Hot funds ↔ Buffer tranches) Two way
- Buffer tranches — Onchain state and last reconciliation per tranche
  - CURRENT ATTESTATION — Two-way transfers allowed
  - RECONCILIATION DEADLINE MISSED — Only cold destinations allowed
- (Buffer tranches → Cold custody) Cold only
- Cold custody — Designated address · Keys held offline — Customer operates the custody hardware

Missed reconciliations reduce usable buffer liquidity as tranches become restricted to cold destinations.

<!-- Page 54 (인쇄 53) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03.2 Data integrity layer

<!-- Page 55 (인쇄 54) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

CUSTODY SECURITY

## Three incidents, three custody failure modes

DFNS analysis of failures in transaction approval, signing authority and key generation.

| Bybit / Safe | Bitget | Coldcard |
|---|---|---|
| 21 February 2025 | 24 September 2026 | 30 July 2026 / initial thefts |
| ~$1.5B | ~$387.5M | ~1,600 BTC |
| ETH stolen, per DFNS analysis | Hot and warm wallets drained | Reported total by early August |
| **Approval interface compromised** | **Forged instructions, valid signatures** | **Weak randomness at key creation** |
| Malicious Safe interface code disguised a transaction that changed the wallet's logic. Authorized signers approved it, giving attackers control. | An attacker controlled the withdrawal server and forged risk-control parameters. The normal signing service signed the transfers. No key theft was found. | A firmware build error routed seed generation to a predictable software generator. Attackers reconstructed keys without accessing victims' devices. |

[Customer] control focus Verify intent, independently validate signing authority, and audit key generation.

Sources: DFNS — The Bybit / Safe Hack; The Bitget Hack; The Coldcard Hack. Links and caveats in speaker notes.

<!-- Page 56 (인쇄 55) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

SECURITY POSTURE

## Secure keys can still sign malicious instructions

Over $1B stolen in suspected DPRK-linked attacks in 2026 alone.¹

**2025 LOSSES BY ATTACK TYPE²**

그림(도넛 그래프, 가운데 76%):
- Infrastructure 76%
- Code exploit 12%
- Protocol attack 9%
- Unknown 2%
- Other 0.4%

$2.2B lost to infrastructure attacks

**BITGET / 24 SEPTEMBER 2026³**

$388M lost. Private keys uncompromised.

그림: Stolen Credentials + missing Policy Integrity → Forged Withdrawals → Wallets sign and transfer

Across incidents, social engineering and compromised access can corrupt approvals and the data sent to signers.²
MPC / HSM protect keys. Independent controls must also verify what is signed and whether policies were altered.

AI raises the stakes — Faster phishing and intrusion increase pressure on connected systems.⁴ Reduce online exposure and isolate critical signing infrastructure.

DFNS contributes to JFSA research on digital asset security and the zero-trust model.

Sources: ¹ Elliptic, 25 Sep 2026. ² TRM 2026 report / JFSA draft (2025 data; rounded). ³ Bitget, 30 Sep 2026. ⁴ UK NCSC.

<!-- Page 57 (인쇄 56) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## Why encryption and backend checks are insufficient

A compromised backend can abuse legitimate access while wallet keys remain secure.

| 1 Compromise the backend | 2 Alter trusted inputs | 3 Request a signature |
|---|---|---|
| Gain application or privileged database access. | Inject credentials or tamper with permissions and policy data. | Submit a signing request without extracting the wallet key. |
| **Database encryption** — Protects confidentiality | **Certified policies** — Assess control design | **Backend verification** — Checks inside the application |
| Legitimate application access can still read and change the data. | Certification does not prove that each live request followed the rules. | A compromised verifier can bypass checks or return a false "passed". |

A "verified" flag from the compromised system is not independent proof of authorisation.

<!-- Page 58 (인쇄 57) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## Independent verification of identity and signed intent

The bank-operated Governance Engine verifies the supported authorization evidence before signing.

| 01 | 02 | 03 |
|---|---|---|
| **Verify governed identity** | **Verify signed intent** | **Authorize key use** |
| The bank-held engine checks user and credential proofs against its signed Merkle root. | Check signed API intent, credentials and permissions against governed records. | Signing follows the supported governance checks and the agreed authorization flow. |

Independent policy / approval verification and exact transaction-hash binding remain roadmap.

<!-- Page 59 (인쇄 58) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## Data integrity for governed identities

Backend policies enforce rules. The Governance Engine verifies supported identity, permission and signed-intent evidence.

그림(왼쪽에서 오른쪽):
- PLATFORM DATA
  - Users and credentials
  - Permissions and signed API intent
  - Policy / transaction-hash checks: roadmap
  - Attack vector — Inject an identity or alter a credential in the database.
- (화살표) Proof + signed intent
- BANK-HELD ENGINE — Trusted signed root
  - Verify governed identity and cryptographic proof via the DFNS Governance Signer.
  - Reject any mismatch in the Merkle tree.
- (화살표) Engine signature
- SIGNER — HSM / MPC
  - Verify the engine's signature before using the wallet key.

<!-- Page 60 (인쇄 59) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY -->

GOVERNANCE ENGINE / INTEGRITY FRAMEWORK

## Merkle proofs validate data against a signed root

The engine recomputes the root from the record and proof. A mismatch rejects the operation.

그림(Merkle 나무, 위에서 아래로):
- root — Signed by the engine · The trusted anchor
- n0 · n1
- h0 · h1 · h2 · h3
- L1 · L2 · L3 · L4 · L5 · L6 · L7 · L8 (L3: Target leaf)
- 범례: Recomputed path to the root · Supplied inclusion proof · Rest of the tree is not needed

Sibling hashes along the path re-derive the signed root. A mismatch rejects the operation.

<!-- Page 61 (인쇄 60) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY. 본문 상자는 이미지(pdftotext로 제목만 나옴), 렌더한 그림에서 글자를 옮김 -->

PRE-TRANSACTION COMPLIANCE

## Transaction screening before broadcast

Screening and validation gates act before the transaction becomes irreversible.

**Pre-signature screening**
AML/KYT via Chainalysis, Elliptic, Sumsub, Global Ledger, or Scorechain, evaluated before signing, not investigated after settlement.

**Travel Rule, built in**
Originator and beneficiary data exchanged through Notabene and partners as part of the transfer flow.

**Validation gates**
Independent pre-signature checkpoints where your own systems or third parties can veto a transaction before it exists.

**Cryptographic audit trails**
Every request, approval, and signature logged as a tamper-evident record; exportable, verifiable, regulator-legible.

<!-- Page 62 (인쇄 61) — 머리말: 03.2 DEPLOYMENT & OPERATIONS / DATA INTEGRITY. 본문 상자는 이미지, 렌더한 그림에서 글자를 옮김 -->

COMPLIANCE CONTROLS

## Compliance controls before transactions are signed

Screening, Travel Rule data, audit records and resilience within the transaction lifecycle.

**01 Stop what shouldn't move**
Sanctions and fraud screening run as a policy condition before signing. A flagged or unauthorized transaction never reaches the chain.
PROOF Policy engine · Governance engine · KYT screening

**02 AML data in the flow**
Originator and beneficiary data travels inside the payload, per Transfer of Funds Regulation requirements.
PROOF Travel Rule data screening

**03 Hand an auditor proof**
Every action is written to a tamper-evident, exportable log, and attestation shows the policies you configured ran. Acceptable evidence, not screenshots.
PROOF Audit Logs · Attestations · Exportable to your SIEM

**04 DORA on resilience and exit**
Active-active continuity, geo-redundancy, self-host data where your regulator requires, and the exit is built in, so you are never locked to a single vendor.
PROOF On-premise deployments · Code escrow · Backups & DRP

<!-- Page 63 (인쇄 62) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER. 장 표지 -->

[Customer] SOLUTION OVERVIEW

# 03.3 Application layer

<!-- Page 64 (인쇄 63) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

DEPLOYMENT OPTIONS

## Two shortlisted application hosting options

Full on-premises is the baseline. Dedicated AWS Korea is an alternative for review.

**Application Layer APIs Services (simplified)**

| Identity & access | Operations | Policy & blockchain | Events & interfaces |
|---|---|---|---|
| Authentication<br>Organizations & users<br>Admin<br>Data & Databases | Wallets, transfers & broadcast<br>Signer coordination<br>Tokenization, Yield, etc | Approval & compliance rules<br>Blockchain integrations<br>Indexing & finalization | Webhooks · market data<br>Metrics & audit visibility<br>User & operator dashboards |

**Dedicated AWS Korea**
An isolated Korean-region deployment.
Agree the platform operator and support model.
Alternative subject to [Customer] approval.

**Hosted by [Customer]**
Full platform in [Customer]'s Korean environment.
The bank operates it. DFNS supplies software updates.
DFNS supplies signed releases, support, and Terraform + Helm deployment tooling.

Shared SaaS is outside the account brief. Korean residency covers private data, backups and agreed support access.

Source: DFNS On-Premise Deployment Overview, v1.0 (September 2026), Sections 01–03, 05 and 09.

<!-- Page 65 (인쇄 64) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

CUSTOMER-HOSTED DEPLOYMENT

## Productized, repeatable on-premises deployment

The documented kit targets a bank-owned AWS account. Physical data centres and other clouds require scoped delivery.

| The DFNS approach | Other solutions: past failed approaches |
|---|---|
| **+ Ready to deploy** — Signed Docker images, Helm charts and Terraform deployment tooling. | **- Past source-code fork model** — Clients received source code and had to package, integrate and deploy their own fork. |
| **+ Repeatable deployment** — Standard package already used in multiple deployments. | **- Hard to deploy and maintain** — Custom changes added maintenance work and risked breaking the deployment and are expensive. |
| **+ One maintained product** — No client fork. DFNS supplies versioned updates and operational runbooks. | **- Difficult upgrades and expensive support** — Updates required code merges, conflict resolution and regression testing. |

| Lower cost | Faster time to market | Easier upgrades |
|---|---|---|
| Less bespoke engineering and ongoing maintenance. | Reuse a repeatable deployment package. | Apply DFNS releases without maintaining a fork. |

<!-- Page 66 (인쇄 65) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

IMPLEMENTATION

## Step 1: On-premises implementation plan and deployment

Agree scope and delivery timing for a bank-hosted stablecoin wallet pilot

| | | |
|---|---|---|
| 01 | Solution design | Stablecoins, omnibus wallets and Korean hosting scope |
| 02 | Deployment and integration | Mobile app, bank ledger, compliance and signing integration |
| 03 | Testing and readiness | Reconciliation, security, recovery and operator acceptance tests |
| 04 | Production and handover | Production approval, controlled launch and operational handover |

Timing follows agreed scope, infrastructure readiness and acceptance criteria.

<!-- Page 67 (인쇄 66) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

OPERATIONS / ON-PREMISES PLATFORM

## Step 2: DFNS maintains the software. [Customer] operates the platform

[Customer] controls access and the promotion of software into its production environment.

**DFNS**
Releases, deployment material, runbooks and agreed engineering support.

**[Customer]**
Production access, infrastructure, operators, monitoring and continuity procedures.

<!-- 그림: 다섯 단계 흐름 -->
1. 01 Receive — Signed release
2. 02 Verify — Integrity checks
3. 03 Test — [Customer] staging
4. 04 Approve — Change control
5. 05 Promote — Rollback ready

<!-- Page 68 (인쇄 67) — 머리말: 03.3 DEPLOYMENT & OPERATIONS / APPLICATION LAYER -->

BUSINESS CONTINUITY

## Step 3: Continuity, recovery and exit

Proposed arrangements for the [Customer] agreement

| | |
|---|---|
| Continued operation | [Customer] operates the platform using documented runbooks and business continuity procedures. |
| Source-code escrow | Access to source code and agreed materials under defined contractual release conditions. |
| Recovery testing | Back up the platform and key recovery material. Rehearse restoration and signing. |
| Exit and wind-down | Data portability, supported recovery material and agreed transition support. |

Scope, release conditions and transition terms to agree with [Customer].

<!-- Page 69 (인쇄 68) — 머리말: 04 ORGANIZATIONS & SEGREGATION · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 04 Organizations and controls within [Customer]

<!-- Page 70 (인쇄 69) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

[Customer] / MULTI-TENANT MODEL

## Separate controls inside a dedicated [Customer] platform

Illustrative organization model for Korean-hosted infrastructure and omnibus custody.

| | |
|---|---|
| One bank security baseline | [Customer] defines the security baseline for its dedicated environment. Separate organizations can reuse the same DFNS platform. |
| Separate permissions and key material | Configure users, wallets, policies and approvals for each operating purpose. Keep customer entitlements in the bank’s authoritative ledger. |
| Separate operational purposes | Retail custody, treasury and testing can use different organizations. The allocation is an illustrative design choice, agreed with [Customer]. |

Logical organizations share the bank’s dedicated application services. They do not imply shared SaaS or a separate onchain wallet for every retail customer.

<!-- Page 71 (인쇄 70) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

TENANT AND ORGANIZATION MODEL

## One bank tenant with separate operating organizations

Illustrative allocation within a dedicated environment. The final organization and key model is agreed during design.

<!-- 그림: 테넌트 아래 조직 네 개와 서명 호스트 -->
- TENANT: [Customer] — Commercial grouping. No wallet keys at this level.
- ORGANIZATION 01 — Custody — Bank-controlled omnibus wallets
- ORGANIZATION 02 — Treasury Operations — Bank-owned assets
  - (01·02 공통) [Customer] signer hosting in Korea — Separate wallet key material for each organization
  - (01에서 점선) Cold HSM where required
- ORGANIZATION 03 — B2B Client — B2B-controlled operations
  - Cold signer host — [Customer] / Client
- ORGANIZATION 04 — Testing — Non-production assets only
  - MPC signer host — Isolated non-production setup

Organizations separate controls. Customer entitlements remain in the bank ledger.

<!-- Page 72 (인쇄 71) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

TENANT AND ORGANIZATION MODEL

## The tenant and organization model

| | |
|---|---|
| Tenant | The top-level reference for controlling your organizations and tenant users. Create and delete organizations, and update the organization settings available at tenant level. |
| Organization | A segregated environment for vaults, wallets, users and policies. Organizations are independent. Users can be invited to more than one organization or operate entirely segregated. |
| Permissions | Role-based restrictions on what users can do. |
| Policies | Rules that gate transaction requests and enforce limits and multi-signature requirements before execution. They can also secure other actions that change an organization. |

<!-- Page 73 (인쇄 72) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

TENANT AND ORGANIZATION MODEL

## Each organization has its own rules and governance

Separate users, roles and controls. This platform capability view does not make every listed integration part of the pilot.

<!-- 그림: 조직 구성 요소 -->
- Users — AuthN / Credentials
- Roles — AuthZ / Permissions
- Policies — Rules / Validations
- Address Book
- Wallets — Vaults · Lock
- Transactions
- Indexer
- Webhooks
- Integrations: KYT Compliance · Staking · Travel Rules · Bridging/Gateway · BYOV · Exchange/OEMS · Market Data · OIDC · Stablecoin Yield · BYO Smart Contract · Payouts · Wallet Connect
- Key Management System (Key Store)

<!-- Page 74 (인쇄 76) — 머리말: 04 ORGANIZATIONS & SEGREGATION -->

MULTI-TENANCY / SUMMARY

## One dedicated platform for [Customer]’s wallet service

Shared bank infrastructure supports separate controls for production custody, treasury and testing.

<!-- 그림: 테넌트 하나와 세 가지 용도 -->
- TENANT: [Customer] — One shared DFNS platform — API stack and application layer · Bank security baseline
  - stablecoin custody & payment Operations — Mobile wallet, omnibus holdings and bank-ledger reconciliation
  - Treasury and liquidity — Separate bank assets, funding and mint / burn business logic
  - Testing and operational readiness — Isolated test assets, recovery drills and acceptance evidence

**Separate controls inside a Korean-hosted bank environment**
Organizations have their own users, data, policies and wallet keys.

<!-- Page 75 (인쇄 77) — 머리말: 05 SECURITY & TRUST · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 05 Security and trust

<!-- Page 76 (인쇄 78) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 pdftotext로 제목만 나와 렌더해 옮겼다 -->

DEFENSE IN DEPTH

## Defense in depth across the operating model

Distinct controls for identity, authorization, keys and recovery.

| | | |
|---|---|---|
| Identity | Every human approval is a signature from a key sealed in the device's secure element, phishing-resistant, non-repudiable, never exported. | RISK REMOVED The stolen credential |
| Authorization | Every action clears policy before anything happens: roles, limits, quorums, segregation of duties, allowlists, checks. | RISK REMOVED The rogue insider |
| Keys | Keys are never fully exposed. MPC across clouds, HSM and TEE where required, credentials and access split across environments. | RISK REMOVED The compromised server |
| Recovery | Multi-layered backups, offline recovery, third-party disaster recovery, code escrow, break-glass export. | RISK REMOVED Dependence on DFNS itself |

<!-- Page 77 (인쇄 79) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다 -->

ZERO TRUST

## Zero trust across every authorization boundary

Requests, approvals and signatures carry cryptographic evidence.

| | |
|---|---|
| Every request is signed | No session cookies. A passkey signs each action at origin, intercepting traffic earns an attacker nothing. |
| Every approval is proof | Quorum decisions are cryptographic artifacts, committed and verifiable, not rows in a database an admin could edit. |
| No key is ever exposed | Key material is born sharded and stays sharded; there is no moment, on any machine, where the complete key exists to steal. |
| Signers believe no one | The signing layer independently re-verifies the entire chain of intent. A fully compromised application layer still cannot sign. |
| DFNS is inside the threat model | the system is engineered so that we cannot move your assets; our own staff face the same gauntlet as everyone else. |

THIBAULT DE LACHÈZE-MUREL, CISO, DFNS
"We built DFNS assuming that one day, someone we trust, an employee, a vendor, even ourselves, would become the attacker. Everything follows from that assumption."

<!-- Page 78 (인쇄 80) — 머리말: 05 SECURITY & TRUST. 이미지 쪽이라 pdftotext로 글자가 나오지 않아 렌더해 옮겼다 -->

STATE-OF-THE-ART

## We write the cryptography. Then we publish it.

Most vendors license their cryptography, or keep it closed and ask you to trust the black box.
DFNS runs its own research lab, and publishes the work. Open cryptography is the only kind worth trusting at institutional scale.

| | |
|---|---|
| Our own protocols | DFNS-built MPC implementations (CGGMP24, FROST), open-source, peer-reviewed, independently audited, plus patent-pending protocol work (KU25). |
| Post-quantum, in progress now | Active research on post-quantum threshold signatures, so the keys you create today survive the cryptography of 2031. |
| Standards, not just products | Contributors to W3C (WebAuthn), NIST, LF Decentralized Trust, and the MPC Alliance, we help write the rules the industry signs by. |
| Every curve, every chain | ECDSA, EdDSA, Schnorr, STARK, cryptographic agility that means no chain is ever architecturally out of reach. |

TEAM — Dr. Jonathan Katz, Dr. Nigel Smart, Dr. Antoine Urban, Dr. Chelsea Komlo, Denis Varlakov, Nikita Sorokovikov and more

<!-- Page 79 (인쇄 81) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다(로고는 글자로 적음) -->

ASSURANCE

## Audited, certified and insured

Certification, independent reviews and insurance provide complementary evidence.

| | |
|---|---|
| Certified | SOC 2 Type I & II · ISO 27001 · ISO 27017 · ISO 27018 audited by MSECB, KPMG and Deloitte. (로고: AICPA SOC, ISO 인증 마크 3개, KPMG, Deloitte., MSECB) |
| Audited & open | Continuous pentesting and reviews by Halborn, Kudelski, Quarkslab, NCC Group, and IBM. (로고: Kudelski Security, Quarkslab, nccgroup, IBM, Halborn) |
| Insured | $15M annual coverage across crime, cyber, and E&O, underwritten by Beazley and Munich Re. (로고: beazley, Munich RE) |

IN PROGRESS — CCSS Level 3 · ISO 22301 · SOC 1 · ISAE 3000

<!-- Page 80 (인쇄 82) — 머리말: 05 SECURITY & TRUST. 본문은 이미지라 렌더해 옮겼다 -->

BUSINESS CONTINUITY

## Continuity, recovery and exit by design

Regional resilience, recovery, escrow and supported exit arrangements.

| | |
|---|---|
| If a region fails | Active-active deployment, geo-redundancy, multi-provider node failover. 99.997% historical uptime since 2022 is the receipt. |
| If data is lost | Multi-layered backup and recovery: offline storage, third-party disaster recovery, self-hostable backups you control. |
| If DFNS disappears | Prepaid financial escrow and code escrow to allow the software and the financial means to run the platform should DFNS go bankrupt. |
| If you choose to leave | Break-glass via key export or PKCS#11. Your keys were always yours; departure is a procedure, not a negotiation. |

REGULATION — EU's MICA and DORA frameworks made vendor exit planning a legal requirement. DFNS is designed to be leavable, which is precisely what makes it safe to commit to.

<!-- Page 81 (인쇄 83) — 머리말: 06 PROPOSED [Customer] ARCHITECTURE · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 06 Proposed [Customer] architecture

<!-- Page 82 (인쇄 86) — 머리말: 06 PROPOSED [Customer] ARCHITECTURE -->

TECHNICAL REFERENCE / FULL PLATFORM

## Full on-premises baseline for [Customer]

Application services, private operational data, governance and signing run in the bank’s Korean environment.

<!-- 그림: [Customer] ENVIRONMENT / KOREA 안의 구성(위 세 상자 → 제어 영역 → 아래 두 상자) -->
- [CUSTOMER] ENVIRONMENT / KOREA
  - [Customer] application — Signed API requests
  - [Customer] operators — Private administrative access
  - [Customer] integrations — Ledger, identity, SIEM and nodes
  - DFNS control plane — Authentication, wallets, policies, signing coordination, chain integration, indexing and events
  - Platform and data — PostgreSQL, Kafka, Redis, Vault or AWS secrets
  - Signing tier — MPC parties or HSM proxy and driver

Infrastructure, platform, product and signing scope are agreed for the approved Korean hosting target.

<!-- Page 83 (인쇄 87) — 머리말: 06 PROPOSED [Customer] ARCHITECTURE. 그림 쪽, 글자를 번호 순서대로 옮겼다(로고는 [Customer]) -->

<!-- 그림: 전체 구성 -->
- [Customer] · one dedicated administrative tenant — Illustrative organizations · bank APIs, web console and SSO — (조직 표시) Treasury · Testing
- [CUSTOMER] ENVIRONMENT / KOREA — Dedicated bank environments · bank-held keys · DFNS software and support
  1. Optional connected tier · MPC — Topology and sites to agree
     - Bank site 1 — MPC signer in a TEE (Nitro or TDX)
     - Bank site 2 — MPC signer in a TEE
  2. Governance and integrity — Connected-signing controls
     - Governance Engine — Verifies governed data and signs trusted state
     - Governance key store — Bank-held engine key, HSM-backed reference
     - Validation Gate — Verifies the engine signature before wallet-key use
     - Identity and permissions today · policy / transaction-hash checks remain roadmap
- 4. DEDICATED PLATFORM / KOREA — Control plane · agreed bank-approved operator
  - Wallets, API and web console — SSO and role-based access
  - Authentication, permissions, policies — Governance queue and proxy
  - Indexing and blockchain nodes — Selected stablecoins and approved networks
  - Bank service integrations — Liquidity and mint / burn business logic
  - Transaction history · events · audit logs
- PHYSICAL AIR GAP — Controlled media only · no live network session
  - Signed batch (아래로) · Signatures + attestation (위로) — Inert media carries requests and results
- 3. DFNS AIR-GAPPED COLD TIER — Bank-operated · bank-held keys — Validate batches and sign offline
  - Bank cold site 1 — Linux or macOS workstation + HSM — Yubico · Thales · Securosys
  - Bank cold site 2 — Linux or macOS workstation + HSM — Yubico · Thales · Securosys
- 범례: Bank environment · bank control / Dedicated platform · agreed operator / (점선) Cold sites, HSM models and operating scope to confirm

<!-- 원문 그림의 "DEDICATED PLATFORM / KOREA" 뒤 번호 4는 원 번호 표시가 제목에 겹친 것이다(pdftotext 출력 "KOREA4"). -->

<!-- Page 84 (인쇄 88) — 머리말: 07 COMMERCIALS & DELIVERY · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 07 Pricing, Delivery and next steps

<!-- Page 85 (인쇄 89) — 머리말: 07 COMMERCIALS & DELIVERY -->

COMMERCIALS / SCOPE TO CONFIRM

## A fixed annual software fee for [Customer]

Indicative annual software pricing, subject to deployment, capacity and a current commercial quote.

[CUSTOMER] COMMERCIAL BASELINE

**Starts From $250,000 per year**
Fixed annual software pricing.
No AUM or basis-point fee.
Confirm the selected deployment scope.

<!-- 그림: 선 그래프 -->
- 제목: Annual software fee / illustrative comparison
- 가로축: Increasing usage
- 오르는 선: Other Wallets
- 평평한 선: DFNS

Infrastructure, HSMs, implementation, support scope and third-party charges must be itemized in the final proposal.

<!-- Page 86 (인쇄 90) — 머리말: 07 COMMERCIALS & DELIVERY -->

NEXT STEP / JOINT SOLUTION DESIGN

## Decisions for [Customer]’s architecture review and pricing

Finalize a Korean-hosted stablecoin wallet scope with clear responsibilities and production acceptance criteria.

| | |
|---|---|
| Deployment | Confirm full on-premises or dedicated AWS Korea. Agree data, backup and support-access boundaries. |
| Signing and controls | Agree MPC / HSM, hot / cold allocation and key ownership. Confirm approvals, recovery and offline ceremonies. |
| Custody integration | Select stablecoins and chains. Map the omnibus model, customer ledger, liquidity flows and reconciliation. |
| Operations and commercials | Confirm pilot acceptance, legal scope and required approvals. Itemize software, infrastructure, services and support. |

<!-- Page 87 (인쇄 91) — 머리말: 07 COMMERCIALS & DELIVERY -->

IMPLEMENTATION / DELIVERY OPTIONS

## Implement directly with DFNS or through a partner

[Customer] can choose who leads delivery. DFNS provides the platform and product support in both models.

**Direct with DFNS** ([Customer] — DFNS)
- DFNS leads the agreed implementation
- Architecture, deployment and integration
- Testing and go-live with your team

**With a DFNS partner** ([Customer] — Partner — DFNS)
- Partner leads implementation and integration
- Custom workflows and bank-system connections
- DFNS provides technical and product expertise as well as support joint Deployment

**Same DFNS platform and ongoing product support**
Software releases, platform expertise and access to DFNS engineering

<!-- Page 88 (인쇄 92) — 머리말: 07 COMMERCIALS & DELIVERY -->

JOINT DELIVERY / PROPOSED RESPONSIBILITIES · ILLUSTRATIVE EXAMPLE

## Bank ownership, implementation and DFNS product support

Confirm the delivery route and responsibility matrix for the mobile wallet, omnibus custody and Korean deployment.

| | DESIGN | BUILD AND INTEGRATE | VALIDATE | OPERATE |
|---|---|---|---|---|
| [Customer] | Product, ledger and legal scope | App, liquidity and bank controls | Acceptance and go-live approval | Accountability and oversight |
| Implementation lead | Solution and integration design | Bank adapters and deployment | Integration and reconciliation tests | Agreed platform operations |
| DFNS | Platform architecture | APIs, software and engineering | Product and recovery support | Releases and product support |

FIRST EVALUATION: THREE ACCEPTANCE GATES
1. Wallet flows tested
2. Omnibus holdings reconciled
3. Controls and recovery accepted

<!-- Page 89 (인쇄 93) — 머리말: 08 CLIENT REFERENCES · [Customer] SOLUTION OVERVIEW (장 표지) -->

# 08 Client references

<!-- Page 90 (인쇄 94) — 머리말: 08 CLIENT REFERENCES. 고객사 로고는 [Reference customer]로 적었다 -->

CLIENT REFERENCES

## Selected clients using DFNS infrastructure

Deployment examples across banking, payments, enterprise technology and custody.

| Custodian | Bank | Bank | Enterprise technology | Neobank / payment provider | Bank + subcustodian |
|---|---|---|---|---|---|
| [Reference customer] / [Reference customer] | UK Tier 1 bank | USA Tier 1 bank | [Reference customer] | [Reference customer] | [Reference customer] + Japanese Megabank |
| Custom build → DFNS partner | Partner from Scratch | Partner Transition | White Label | Custodian Transition → DFNS partner | Custom build → DFNS partner |

<!-- Page 91 (인쇄 95) — 머리말: 08 CLIENT REFERENCES -->

CLIENT CASE STUDY / TIER 1 US BANK

## One digital asset platform across the bank

On-premises deployment with DFNS as technology provider.

Partner with DFNS as technology provider · ON-PREMISES

**USE CASE**
Shared digital asset infrastructure for all business units and departments across the bank.

**WHY THIS APPROACH**
Shared core technology avoids duplicated infrastructure across the group and maintains one group-wide security posture.

**HOW DFNS SUPPORTS IT**
DFNS provides the platform, governance and MPC signing. The bank runs the stack in its own environment and gives internal teams access through shared APIs.

**TECHNOLOGY STACK** — Bank-controlled private AWS deployed On Premises
- Application / control plane — Shared wallet services, APIs and workflows
- Governance Engine — Verification of transaction intent and integrity
- MPC signing — Private signing infrastructure · AWS Nitro

Build the core once. Reuse it across business lines. Retain bank control over governance and signing.

<!-- Page 92 (인쇄 96) — 머리말: 08 CLIENT REFERENCES -->

CLIENT CASE STUDY / TIER 1 UK BANK

## One core platform for two business lines

On-premises deployment with DFNS as technology provider.

Partner with DFNS as technology provider · ON-PREMISES

**USE CASE**
One platform for Token issuance and buy / sell / hold.

**WHY THIS APPROACH**
Keep the platform, governance and key management within the bank’s infrastructure, while building internal knowledge and technology ownership.

**HOW DFNS SUPPORTS IT**
DFNS supplies the control plane and Governance Engine, connected to HSM signing. The bank’s core infrastructure team deploys and operates the stack on-premises.

**TECHNOLOGY STACK** — Bank-owned infrastructure
- Application / control plane — Private AWS · Shared application services
- Governance Engine — Verification of transaction intent and integrity
- HSM signing — Bank-controlled key management and signing

One deployment supports two business lines, with bank-owned infrastructure and HSM signing.

<!-- Page 93 (인쇄 97) — 머리말: 08 CLIENT REFERENCES -->

CLIENT CASE STUDY

## [Reference customer]

On-premises white-label Deployment combining DFNS software and [Reference customer] infrastructure.

DFNS white-label partner · DFNS Software + [Reference customer] infrastructure · ON-PREMISES

**USE CASE**
White-label digital asset platform: DFNS software and [Reference customer] mainframe infrastructure.

**WHY THIS APPROACH**
Leverage DFNS digital asset software within [Reference customer] hardware in one offering on [Reference customer] infrastructure.

**HOW DFNS SUPPORTS IT**
DFNS builds and continues to develop the white-label software platform for [Reference customer], including SWIFT integration.

**TECHNOLOGY STACK** — [Reference customer] mainframe infrastructure
- 100% DFNS white-label platform — Built and continuously developed by DFNS
- [Reference customer] hardware — Mainframe deployment

[Reference customer] combines its infrastructure with a white-label software platform developed and evolved by DFNS.

<!-- Page 94 (인쇄 98) — 머리말: 08 CLIENT REFERENCES. 고객사 이름·로고는 [Reference customer]로 적었다 -->

CLIENT CASE STUDY · [Reference customer]

## [Reference customer]: Custody and sub-custody in Japan

Hybrid deployment. Transition from Fireblocks and an in-house build to DFNS as exclusive technology partner.

Transition from Fireblocks to DFNS · DFNS as exclusive Technology Partner · HYBRID

**USE CASE**
Enterprise custody, bank sub-custody and issuance for a Japanese megabank.

**WHY THIS APPROACH**
The in-house stack was costly, limited across curves and chains, and did not scale.

**HOW DFNS SUPPORTS IT**
Bank-local keys are deployed in Japan, with a DFNS-hosted application. [Reference customer] plans to host the application layer itself in Japan.

**TECHNOLOGY STACK** — [Reference customer] tenant · Shared application
- Hybrid: DFNS-hosted application — Later: hosted and operated by [Reference customer]
  - Japanese Bank — Segregated organization — Bank-local key layer · True cold wallets
  - Future bank org. — Illustrative expansion — Bank-local key layer · True cold wallets

Scale bank sub-custody and issuance with true cold wallets and one shared application platform.

<!-- Page 95 (인쇄 99) — 머리말: 08 CLIENT REFERENCES. 고객사 이름은 [Reference customer]로 적었다 -->

CLIENT CASE STUDY

## Modular infrastructure for payments at scale

Hybrid technology partnership. Transition from BitGo to DFNS.

Transition from BitGo to DFNS · Technology partnership · HYBRID

**USE CASE**
Onchain payments through modular APIs, integrated into [Reference customer]’s Web2 engine.

**WHY THIS APPROACH**
The previous custody provider could not meet [Reference customer]’s Hong Kong needs or use-case flexibility. [Reference customer] wanted local signing and integrity checks within a zero-trust security posture.

**HOW DFNS SUPPORTS IT**
DFNS APIs connect to the Web2 backend. [Reference customer] runs Nitro signing, governance and validation locally; DFNS hosts the control plane.

**TECHNOLOGY STACK**
- DFNS-hosted control plane — Option to move application hosting in-house
- [Reference customer] infrastructure
  - Governance Engine + Validation Gate — Local transaction checks and data integrity
  - MPC signing · AWS Nitro — Keys and signing under [Reference customer] control

Scale with modular APIs, own licensing and direct control of signing and transaction integrity.

<!-- Page 96 (인쇄 100) — 머리말: 08 CLIENT REFERENCES. 고객사 이름·로고는 [Reference customer]로 적었다 -->

CLIENT CASE STUDY · [Reference customer]

## Custody and resale on the DFNS platform

Hybrid technology partnership. Transition from Ripple to DFNS.

Transition from Ripple to DFNS · Technology Partner · HYBRID

**USE CASE**
Custody and DFNS resale, integrated into [Reference customer]’s own platform without white-labeling.

**WHY THIS APPROACH**
Maintaining the custom on-premises stack meant scaling to 50+ people. That operating cost did not fit tight custody margins.

**HOW DFNS SUPPORTS IT**
DFNS supplies the wallet product, chain integrations and wallet application layer. [Reference customer] operates HSMs on-premises.

**TECHNOLOGY STACK**
- DFNS-hosted application layer — Control plane + chain integrations — Integrated into [Reference customer]’s engine
- [Reference customer] on-premises
  - DFNS MPC — Operated by [Reference customer]
- Next: application layer moves on-premises

Scale custody without the staffing burden of maintaining a bespoke platform.

<!-- Page 97 (인쇄 101) — 머리말: 08 CLIENT REFERENCES. 고객사 이름은 [Reference customer]로 적었다 -->

MIGRATION & INTEROPERABILITY

## [Reference customer]: progressive migration from Metaco

Add DFNS for new flows, then move production volume as the architecture proves itself.

| | 01 INITIAL DEPLOYMENT | 02 PARALLEL OPERATION | 03 TARGET STATE |
|---|---|---|---|
| | Metaco is the sole platform | New flows start on DFNS | DFNS becomes primary |
| PRODUCTION | [Reference customer] | [Reference customer] | [Reference customer] |
| Metaco | 100% of flows | Existing flows | Residual / winddown |
| DFNS | Not deployed | New chains + clients | Primary platform |
| | Integrations, runbooks and key material concentrate on one platform. | New products and clients use DFNS. Existing Metaco flows stay in place. | Move production flow by flow. Metaco contracts to residual workloads. |

Introduce DFNS alongside the existing stack. Migrate progressively, without a single cutover.

<!-- Page 98 (인쇄 102) — 머리말: 08 CLIENT REFERENCES. 이미지 쪽이라 pdftotext로 글자가 나오지 않아 렌더해 옮겼다. RUNNING ON DFNS 열의 고객사 로고는 [Reference customer]로 적었다 -->

USE CASE BY USE CASE

## The problem, the client, the number

| USE CASE | THE PROBLEM IT SOLVES | RUNNING ON DFNS | THE PROOF | LENS |
|---|---|---|---|---|
| Stablecoin payouts at scale | Global payouts, slow and costly | [Reference customer] | ~1% of global stablecoin volume | Faster |
| Fiat on/off ramps | Moving money in and out of crypto | [Reference customer] | Global ramp, live | Cheaper |
| Emerging-market payment rails | Correspondent banking gaps | [Reference customer] | Trading with Tradeweb on Canton | Cheaper |
| Self-custody retail banking | Retail wants to own its keys | [Reference customer] | 1,000,000+ users | More inclusive |
| Digital-asset wealth platform | Wealth clients want digital assets | [Reference customer] | 1,000,000+ users | More inclusive |
| Tokenized money-market funds | Reaching investors with onchain yield | [Reference customer] | Over $2B in 2 years | More efficient |
| Funds onchain | Bringing traditional funds onchain | [Reference customer] | Overnight Swap Fund (SAFO) live | More efficient |
| Tokenized real-world assets | Issuing yield-bearing RWAs | [Reference customer] | $2.1B in 2 years | More efficient |
| Tokenized repo & collateral | Collateral trapped in slow settlement | [Reference customer] | Trading with DTCC on Canton | More efficient |
| Multi-jurisdiction bank custody | Serving clients across many regulators | [Reference customer] | Licensed in EU, HK, UAE and SG | More efficient |
| Sovereign digital-asset platform | Sovereign control, no foreign SaaS | [Reference customer] | [Reference customer] launched | More efficient |

<!-- Page 99 (인쇄 114) — 머리말: 09 VENDOR COMPARISON / WRAP-UP (뒤표지) -->

DFNS

# Onchain core banking

Digital asset infrastructure for [Customer]

dfns.co · contact@dfns.co
