<!-- 원문: Dfns 제공 PDF "Goveng Integrity Model"(governance engine 슬라이드, 2쪽, 2026-08 수령, 원본 파일명 "governance-engine-slides.pdf").
     원본 PDF는 저장소에 커밋하지 않는다(로컬 docs/vendor/source/dfns/에만 둠).
     원문은 여러 칸으로 나뉜 도식 슬라이드라, 문단으로 다시 엮으면 읽는 순서를 추측하게 된다. 그래서 쪽마다 pdftotext -layout 출력(원문 배치 그대로)을 텍스트 블록에 옮겼다.
     요약·번역·해석은 넣지 않았고, 글자 간격이 벌어진 제목(예: "DF N S · G O V ER N A N CE EN G I N E")도 추출된 그대로 두었다. 쪽 번호는 원문 오른쪽 위의 인쇄 번호(01 / 02, 02 / 02)다.
     맨 위 제목은 슬라이드 본문이 아니라 PDF 문서 속성(Title)에서 가져왔다. 원문과 단어 단위로 대조해 확인했다(2026-09-29). -->

# Goveng Integrity Model

<!-- Page 01 (인쇄 번호 01 / 02) -->

```text
DF N S · G O V ER N A N CE EN G I N E                                                                                                                                                                                                                  01 / 02



Nothing changes, and nothing gets signed, without proof
The customer's engine keeps one 32-byte Merkle root. Every operation must prove itself against it.



                                                             D F N S I N F RAS T RU C T U RE                                                                              C U S T OME R P RE MI S E S
                                                             treated as untrusted                                                                                         the trust anchor



                   END USER                                     Backend + databases (auth, permissions, wallets)                                                             goveng-server (the engine)
                                                                Emits pending changes and signing requests; the signed intent travels with them.                             Stores only the 32-byte root and an Ed25519 key sealed in an HSM or
                                                                                                                                                                             AWS KMS. No user data. Verifies everything, then signs the new root or
                                                                                                                                                                             the transaction hashes.
    Signs the intent with their own passkey                     goveng-proxy
    or API key: the exact endpoint path plus
                                                                Holds the full Merkle tree and audit trail. Builds inclusion proofs, forwards intents, and
    the SHA-256 of the exact request body.
                                                                re-derives every new root itself: any mismatch blocks the whole org.                                         On-prem signer (hsm-driver)
                                                                                                                                                                             Refuses to touch the signing HSM unless the engine's Ed25519
                                                                                                                                                                             signature verifies.




User action: one signature covers one exact          Proofs in: signed intent + Merkle proofs over mTLS. The engine dials out, so the customer opens no inbound    Signatures out: signed root (entity changes) or signed hashes (transactions), verified
request; it cannot be replayed or repointed.         port.                                                                                                         downstream.


WH AT TH E EN G I N E V ER I F I ES , I N O R DER , B EF O R E S I G N I N G A N Y TH I N G


  1 · inclusion                                           2 · intent                                        3 · authorization                                 4 · rules                                          5 · rollback
  Signer is in the tree                                   Signature and binding                             Signer holds the right                            Business invariants                                State only advances
  Merkle proofs for the signing user and                  Verifies the passkey signature, then that the     An in-tree chain (assignment → permission         Active user and credential, identity bound to      Monotonic root and data-model versions,
  credential against the engine's own root.               challenge commits to the exact path and           → operation set) must grant every operation       the signed payload, and a credCounter that         two-phase ceremonies, stale-restore
  The public key is read from the proven leaf,            payload hash. Tampered bodies fail closed.        the route requires. Unmapped routes fail          rejects credentials injected outside               alarms, and replication to a backup that
  never from the request.                                                                                   closed.                                           registration.                                      never regresses.




Result: even with DFNS fully compromised, governed data cannot be forged, altered or rolled back silently. No valid user signature, no state change, no transaction signature.
```

<!-- Page 02 (인쇄 번호 02 / 02) -->

```text
DF N S · G O V ER N A N CE EN G I N E                                                                                                                                                                                                     02 / 02



Identity and permissions are proven; policies are still trusted
Transaction signing is hard-blocked by the engine; the governed tree is what that gate checks against; policies are not covered yet.



     BLOC KE D I F T HE E NGI NE RE FU SE S                                             GOVE RNE D I N T HE SI GNE D T RE E                                           NOT GOVE RNE D YE T


   Transaction signing                                                             Authentication & permissions                                                     Policies & predicates
   The strongest guarantee: the engine sits in the signing path itself.            Five datasets become Merkle leaves, each frozen to an exact field                Enforced by the DFNS backend only. No leaf, no tamper evidence.
                                                                                   list (below).
      The on-prem signer will not use the blockchain key without the                                                                                                   Policy definitions, approvals and quorums live outside the tree;
      engine's signature: no engine approval, no transaction. Ever.                     Every mutation needs a user-signed intent plus a Merkle proof,                 the engine does not evaluate them yet.
                                                                                        then a new engine-signed root.
      Before co-signing, the engine proves the signer and credential                                                                                                   Permission predicates (amount caps, time windows) are deferred
      are in the tree, active, and permissioned for the route.                          Authorization is re-enforced: the engine replays the backend's                 while their data model settles.
                                                                                        permission check against governed leaves only.
      Deactivated or unproven identities can never obtain a signature.                                                                                                 Also out: orgs, resource ownerships, SSO settings, token hashes.
                                                                                        Deletes and archives are governed too: revoking an assignment
                                                                                        is a proven leaf removal, never a silent drop.


   Coming next: the engine will also verify that each signed hash matches the      This tree is what the signing gate checks. An identity or permission DFNS        Roadmap: policy governance (definitions, then approval verification) is the
   exact transaction the user approved.                                            cannot prove in the tree never reaches a blockchain key.                         next phase of the integrity framework.




   GOVE RNE D F I E LD S, F ROZ E N PE R D ATA MOD E L

   users                                            credentials                                    permissions                                   operation sets                                 assignments
   id, orgId, kind, email, username,                credUuid, kind, credData, userId,              id, orgId, name, status, isImmutable,         id, orgId, name, operations                    id, permissionId, identityId,
   registrationCode,                                isActive, origin, relyingPartyId               isArchived, operationSetId, kind                                                             isImmutable, isArchived
   registrationCodeExpirationDate, isActive,
   isArchived, externalId, isServiceAccount,
   + credCounter (engine-injected)




Permissions prove who may do what. Predicates and policies decide under which conditions. Today the engine proves the former and trusts DFNS for the latter: that is the roadmap boundary.
```
