``domains/patches``
===================

.. comp:: ``domains/patches``
   :id: COMP_DOMAINS_PATCHES
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D14, DEC_ADR_046_I7
   :uses: COMP_DOMAINS_SHARING, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE, COMP_CORE_SHARING, COMP_CORE_GIT, COMP_CORE_PRIVACY, COMP_CORE_PARTS

   **Owns:** what ``session patch ask``, ``offer``, ``apply``, ``decline``, ``withdraw``, ``list`` and
   ``show`` do: the patch made from the sender's copy, what it is refused for on both sides, putting it
   into the holder's copy, and the file it is kept in, ``sharing/<id>.patch``.

   **Never does:** decide which move is legal or who holds a file (``core/sharing``); read the format of a
   patch itself (it asks ``core/git``, which will apply it); run a test; commit; touch an index.

- **git runs outside the lock.** A patch being put in is marked first, with the time. The
  mark is good for a minute; while it stands the patch is neither sent again nor withdrawn.
- **The same check on both sides,** ``_vet``: the sender hears early, and the holder trusts nothing it
  did not check itself.
- **The holder's pipeline** goes back to its build state before anything is changed
  (``PipelineDomain.back_to_build``).
- **Handed in:** the sharing, session and pipeline domains, and whether a session's turn to land has
  begun.
