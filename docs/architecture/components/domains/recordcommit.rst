``domains/recordcommit``
========================

.. comp:: ``domains/recordcommit``
   :id: COMP_DOMAINS_RECORDCOMMIT
   :part_of: SUB_USE_CASES

   **Owns:** What commits a record's written paths, shared by the domains
   that write data records (:need:`DEC_ADR_036_D2`): the ``RecordCommitter``
   protocol (one operation, ``commit(paths, message)``, answering ``None`` or
   a note; a Strategy) and ``NoCommit``, its Null Object, moved here from
   ``domains/queue`` (:need:`DEC_ADR_035_I2`) so ``domains/workitem`` can
   take it too

   Since ADR-037 increment 5: ``record_verdicts`` appends, in its one write,
   the verdicts judged against the pin while the tree moved to
   ``evidence["pin_judgements"]`` (:need:`DEC_ADR_037_D16`); the signed
   records it also appended for a verdict request (:need:`DEC_ADR_037_D17`)
   went with that request in ADR-040 increment 5 (:need:`DEC_ADR_040_I5`), and a pipeline
   recorded before keeps its ``evidence["signatures"]`` as written

   **Never does:** Commit anything itself, or know git: the implementations
   are injected by the CLI
