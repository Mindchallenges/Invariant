``oracle/signing``
==================

.. comp:: ``oracle/signing``
   :id: COMP_ORACLE_SIGNING
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_ERRORS, COMP_CORE_ROUTES, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING

   **Owns:** the page's side of signed rulings (:need:`DEC_ADR_037_D9`):
   ``SigningPage``, the Signatures view (the open requests with what each
   signs, the pending registrations, the registered signers by name and date
   and never by key (:need:`DEC_ADR_037_S1`), whether this server offers
   signing and why not), the creation options and their challenges, and the attestation
   and the assertion posted back, each checked with ``core/signing`` before
   it is kept in the signing home. Since increment 3
   (:need:`DEC_ADR_037_D12`, :need:`DEC_ADR_037_D15`): which pending
   registrations a registered key of their name may approve, and the
   approval posted back, asked of ``domains/signing.SignerApproval``, which
   writes the signer through the writer the CLI injects, audited

   Increment 5's verdict request card (:need:`DEC_ADR_037_D18`: its
   rejections, its sending back, the kept set's signature) was retired by
   ADR-040 increment 5 (:need:`DEC_ADR_040_I5`)

   Since increment 8 (:need:`DEC_ADR_037_D30`): a ruling's request declined
   with an optional note, no passkey, audited as ``signing-declined``

   A request whose run the page itself began is left out of what waits, only
   while the web agent knows that run (``looked_at``): its user is looking at it
   already (:need:`DEC_ADR_045_I18`)

   A decline may name another way, refused with 400 where the request does not offer it. ``way``
   answers what a ruling asks for in words, from its signed plan alone, with the line that does the
   same at a terminal; of the ways beside the request it takes what follows and nothing else
   (:need:`DEC_ADR_044_I4`)

   **Never does:** write a ruling (the command does); write a signer other
   than by an approval that verified; revoke a key (``guidelines signer
   revoke`` does, at a terminal); offer signing over plain HTTP; import
   ``hosts/``
