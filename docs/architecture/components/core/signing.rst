``core/signing``
================

.. comp:: ``core/signing``
   :id: COMP_CORE_SIGNING
   :part_of: SUB_ENGINE

   **Owns:** what a signed ruling is and how it is checked
   (:need:`DEC_ADR_037_D5`): ``Confirmation`` (the planned confirmation, its
   canonical JSON and its digest), ``challenge``, ``Signer``,
   ``SignedRecord``, the CBOR reader the authenticator's bytes need,
   ``read_registration`` (an attestation checked into a credential: the
   client data, the RP id hash, the flags, the COSE key) and
   ``verify_assertion`` (a WebAuthn assertion checked against a signer's
   key with ``cryptography``); ``read_record`` and ``verify_record``, a
   logged record re-verified on its own at the landing: its plan's digest,
   its signer's key, the assertion over the challenge
   (:need:`DEC_ADR_037_I2`); ``Registration``, a pending registration as a
   value: its approval plan, digest and challenge, its expiry, the signer
   it becomes (:need:`DEC_ADR_037_D12`); ``SigningRefused``, naming why

   Increment 5's verdict request (:need:`DEC_ADR_037_D17`: ``kept_digest``,
   a request's ``kind`` and ``challenge(kept)``, a record's ``kept`` and
   ``rejected``) was retired by ADR-040 increment 5 (:need:`DEC_ADR_040_I5`): every request
   is a ruling's, its challenge over the plan's digest

   Since increment 8 (:need:`DEC_ADR_037_D29`, :need:`DEC_ADR_037_D31`):
   ``Decline``, a ruling's request declined on the page as a value (when,
   and the user's note), and ``SigningDeclined``, the refusal that carries
   the request and the note, so a caller tells a decline from every other
   refusal

   ``Part``, one project's share of a signed change
   (``patterns.rst#domain.value-object``): its identity, its file before and
   after and sixteen random digits, whose fingerprint alone is in the plan, so a
   record in one project's log tells no reader which other projects it was for;
   ``own_part`` proves a logged record is about the project that asks
   (:need:`DEC_ADR_045_I17`)

   A request may carry ``choices``, the ways of its case as ``core/routes`` answers them, beside its
   plan and so in neither digest, challenge nor record. ``SigningRequest.instead`` answers the way a
   decline names, or refuses it, and ``Decline`` and ``SigningDeclined`` carry it as ``route``
   (:need:`DEC_ADR_044_I4`)

   **Never does:** read or write a file; ask anyone anything; implement a
   cryptographic primitive (``hashlib`` and ``cryptography`` do)
