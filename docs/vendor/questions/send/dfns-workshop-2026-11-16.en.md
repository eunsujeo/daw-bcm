# Dfns — workshop follow-up: double-wrapped keys, cold and hot signing controls, in-HSM quorum (Slack)

> Internal note (Korean review copy: [dfns-workshop-2026-11-16.md](dfns-workshop-2026-11-16.md)).
> Status: workshop held by another member of our team while the user was on leave. The recap below was posted in Slack the day after the workshop, and Dfns replied in the same thread. Received 2026-11-16 (date the user shared). Names and handles are replaced by roles.

### Our team's recap (posted the day after the workshop)

> Thank you for our workshop yesterday and sharing newest information on your solution design.
>
> Quick recap on some open topics from yesterday:
>
> Double-wrapped keys: keys are exported from the signing HSM in double wrapped form, stored in a database, to address HSM storage limits and strengthen access control. [Dfns solutions] could you share here why and how you design this?
> Cold signing: whether the second wrapping layer is controlled through an Apple M5-based environment together with YubiHSM. [Dfns solutions] could share here as wel why we picked the Mac.
> Hot signing: how the equivalent protection and authorization controls are implemented there. [Dfns solutions]
> Quorum enforcement: policy enforced inside the HSM, not through a proxy. You currently see SKA + SLIP-10 at the key-management layer, plus a separate application-level policy layer, as the most robust approach. I looped in [Dfns Securosys lead] who working very closely with securosys and our [Reference customer].

### Dfns reply received (2026-11-16)

> Greetings [our team] and team,
>
> 1/ Regarding double wrapped keys:
>
> A YubiHSM holds a limited number of resident objects and does not provide the native HD wallet seed and child derivation this model needs. The Offline Signer therefore keeps a dynamic catalog of HSM-bound asset keys outside the HSM. The asset keys in that catalog remain encrypted through key wrapping.
>
> 1. The YubiHSM wraps each asset key under the fleet wrapping key. The resulting blob remains encrypted and can be imported only by an authorized HSM in the fleet..
> 2. At key generation, the authorized Mac encrypts that already-wrapped blob again with a catalog key derived from fleet material protected by the Mac Secure Enclave..
> 3. During a normal signing session, the authorized Mac removes the outer layer and the YubiHSM imports and uses the inner wrapped key. The temporary HSM object is removed after use..
> This creates two access domains for catalog-backed key use: the authorized Mac unlocks the outer catalog layer, and the fleet YubiHSM unwraps and uses the inner key. It is a logical two-of-two control over that path that creates a hard boundary for control; the HSM cannot sign for assets without an authorized Mac and the Mac equally cannot use key material without the HSM.
>
> Note: Transaction approval by policy remains a separate control and is managed through the DFNS policy engine; policy enables generating a properly approved transaction. The proposed Validation Tool is designed to mitigate the risks of clear signing in the airgap workflow; validation is a defense in depth integrity check.
>
> 2/ Regarding cold signing and the MacOS + YubiHSM selection
>
> The YubiHSM 2 or YubiHSM 2 FIPS 2.4 module provides direct key access and integrity-rated cryptography. The unit has received the highest standard of FIPS 140-3 for cryptographic integrity and physical tamper. An operational YubiKey is an independent access credential. All keys are HSM-bound and signing operations take place only in the YubiHSM.
>
> Operating an air gap means controlling both the asset key and the credentials that activate the HSM. Uncontrolled application credentials can otherwise permit direct signing of unauthorized messages. The Offline Signer processes only a DFNS-attested requests batch prepared by the normal DFNS workflow, giving the station a local veto over untrusted or altered input.
>
> The converse also holds: a fleet YubiHSM cannot be activated for signing by an unauthorized control machine. The Secure Enclave binds non-exportable fleet and authentication material to the enrolled Mac for registration and decryption during the transaction-signing flow.
>
> Code deployment and integrity are the next major risks after key misuse. Software that authenticates to an HSM must resist tampering and fail closed in the presence of crashes or other violations. Apple code signing and Gatekeeper provide this bar in macOS; if protections were disabled or the binary tampered with, macOS would refuse to run the application. All of the above controls around authorized instructions and credential misuse could be trivially bypassed by tampering with the binary without the Apple integrity features here.
>
> As such, Macbook login, Touch ID and an operational YubiKey are all strictly enforced to activate the HSM for signing. Signed and notarized code, the hardened runtime, and Keychain access controls protect the application, the controls and credentials involved.
>
> Apple Silicon M5 and MIE provide defense in depth for HSM credentials and temporary session secrets, including YubiKeys, PINs, and passphrases. In a memory-corruption event, M5 safeguards prevent manipulation and exfiltration of secrets from the Offline Signer application.
>
> 3/ Regarding Hot signing: briefly, the controls for online MPC or online HSM processing are similar but depend on the deployment model. They both share DFNS policy enforcement for constructing a transaction, an attested payload for integrity in transit, the option for use with Governance Engine for maker/checker integrity reviews of policy and users as well as validation gate for final byte level transaction review
>
> 4/ Regarding in HSM quorum enforcement:
>
> Broadly we see multiple types of airgap deployments but they fall into two categories with different budgets and profiles: racked and desktop. A Securosys Primus unit will need to be housed in a secure rack with a control unit with primary and secondary units; whereas the MacOS + YubiHSM desktop setup could be stored in a safe with many durable replicas. Our goal is to operate similar controls and capabilities but it is certainly the case that there are pros and cons to each; this is why we are supporting both rack focused and desktop focused solutions.
>
> Quorum enforced policy through a system like Securosys SKA is strong; we are actively working with multiple customers on the use of SKA for exactly this reason. SKA signatures reduce the risk of HSM credential misuse when the SKA approver credential is held separately from the HSM credential. When comparing this setup to other online HSMs which only offer a passphrase or a certificate for application authentication the SKA has clear advantages.
>
> One disadvantage of only using the SKA approach, however, is that the HSM is still operating at the message signer level and not at the crypto transaction level. When approving a message the SKA credential is not strictly approving a digital asset transaction - send 1 ETH from A to B - but instead is approving the low level hash of instructions. Out of the box the approver is blind signing the request. To improve this review we are building a version of the Offline Signer and Validation Tool that would present the SKA approver the direct transaction bytes and implied operation (i.e., send 1 ETH from A to B). We see this as a meaningful improvement; signing risk only goes away if the SKA approver can verify what the transaction is doing at the time they sign it.
>
> SKA as a secondary signing authority - beyond the credential - is a similar signature mechanism withholding mechanism as the double wrapped keys in Offline Signer. The HSM on its own cannot process a signing request, first because an operator doesn't have the means of unlocking the Yubikey without the Mac but also second because the key is not present in the YubiHSM. Instead, the Offline Signer authenticates the payload and only then does it prompt the Secure Element to decrypt the outer layer of the key for HSM import. As such the controls in the Offline Signer should not be categorized as just a proxy, they are strict gates that are required to get a signature.
