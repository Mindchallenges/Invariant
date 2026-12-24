``core/signingstore``
=====================

.. comp:: ``core/signingstore``
   :id: COMP_CORE_SIGNINGSTORE
   :part_of: SUB_ENGINE

   **Owns:** where signing state is kept (:need:`DEC_ADR_037_D8`):
   ``SigningHome``, a ``JsonStore`` over ``<invariant home>/signing/``,
   owner-only, holding the requests, their signatures, the pending
   registrations (each filed with the nonce its approval signs,
   :need:`DEC_ADR_037_D12`), the page's creation challenges (each issue
   dropping the expired ones, BUG_175) and the spent-nonce ledger
   (``spend_nonce``, ``nonce_spent``) under one lock; ``RulingLog``, the append-only ``signed-rulings.jsonl``
   beside the ruleset, its write admitted by an injected callable
   (:need:`DEC_ADR_037_D4`), and its read, ``RulingLog.records``: each
   record by its id, and how many lines did not read
   (:need:`DEC_ADR_037_I2`)

   Increment 5's verdict request (:need:`DEC_ADR_037_D18`: ``reject``,
   ``rejections``, ``send_back``, the kept set beside a signature,
   ``decision``) was retired by ADR-040 increment 5 (:need:`DEC_ADR_040_I5`)

   Since increment 8 (:need:`DEC_ADR_037_D29`): a ruling's request declined
   on the page (``decline``, ``declined``; ``signing/declines/<id>.json``),
   refused once the request is signed, spent, expired or declined, and
   never signed after; a declined request is neither spent nor open, so
   ``find`` still answers it for its digest and ``open_requests`` leaves it
   out

   A request may carry its parts and the run of the page that filed it; both
   stay on this Mac (:need:`DEC_ADR_045_I17`, :need:`DEC_ADR_045_I18`)

   It keeps the ways a request carries as they were when it was filed, and with a decline the way the
   user wants instead, once the request answers for it (:need:`DEC_ADR_044_I4`)

   **Never does:** verify a signature (``core/signing`` does); decide when a
   request is filed or a record written (``domains/signing`` does)
