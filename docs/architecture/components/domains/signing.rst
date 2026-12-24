``domains/signing``
===================

.. comp:: ``domains/signing``
   :id: COMP_DOMAINS_SIGNING
   :part_of: SUB_USE_CASES

   **Owns:** the signed route of a ruling (:need:`DEC_ADR_037_D1`,
   :need:`DEC_ADR_037_D7`): ``RulingSigning`` picks the signer, finds or
   files the request for a confirmation's digest, has it announced, waits
   for its signature, verifies it, spends its nonce and appends the record
   to the log, over the ports it owns (``SigningDesk``, ``SignedLog``) with
   the clock, the sleep and the notice injected; ``SignerEnrolment`` turns
   a pending registration into a signer through an injected writer
   (:need:`DEC_ADR_037_D2`), refusing a revoked key; ``SignerApproval``
   does the same on a verified signature from a key of the registration's
   own name, spending its nonce through the ``NonceLedger`` port
   (:need:`DEC_ADR_037_D12`); ``revocable``, which key a revocation names
   and why it is refused (:need:`DEC_ADR_037_D13`)

   ``pick_signer``, D7's choice of the signer asked, which
   ``RulingSigning`` and ``cli/signed_entries`` share. Increment 5's
   ``VerdictSigning`` (:need:`DEC_ADR_037_D17`, :need:`DEC_ADR_037_D19`),
   its ``VerdictDesk`` port, ``Decided``, ``Returned`` and ``PlanChanged``
   were retired by ADR-040 increment 5 (:need:`DEC_ADR_040_I5`)

   Since increment 8 (:need:`DEC_ADR_037_D29`): ``RulingSigning`` reads a
   decline through ``SigningDesk.declined`` and answers ``Declined`` (the
   request and the user's note) beside ``Signed`` and ``Waiting``: at once
   for a found request declined and not expired, and at the next read
   during a wait

   ``RulingSigning.confirm`` takes ``ready``, asked once a signature is there
   and before it is spent: a reason answers ``Held``, and the same command run
   again uses the signature; a signed change may have several parts, and a
   request asked for again is found by them (:need:`DEC_ADR_045_I17`)

   ``confirm`` takes ``choices``, a function that answers the ways of the case. It is called only when
   a request is filed. ``Declined`` carries the way asked for instead (:need:`DEC_ADR_044_I4`)

   **Never does:** ask at a terminal or know a file (the CLI and the stores
   do); write the ruling itself
