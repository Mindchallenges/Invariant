``domains/parts``
=================

.. comp:: ``domains/parts``
   :id: COMP_DOMAINS_PARTS
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D2, DEC_ADR_046_I3
   :uses: COMP_CORE_PARTS, COMP_DOMAINS_SESSION

   **Owns:** taking parts from whoever declares them: split at commas, each vetted as a brief is
   (one line, scanned for private content), checked by ``core/parts``, and looked up on the
   disk; and what is said of them (``declared``, ``vet_reason``).

   **Never does:** write the queue; refuse a path because it is not there.

- **A path through a link** is kept together with the place it leads to in the repository, so
  that a file with two names is not taken for two files.
- **Said of a part:** that it is not there yet, and that it lies in a common file and keeps
  nobody waiting.
- **The reason** an entry gives for not knowing its parts is vetted the same way.
