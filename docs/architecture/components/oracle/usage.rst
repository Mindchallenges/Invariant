``oracle/usage``
================

.. comp:: ``oracle/usage``
   :id: COMP_ORACLE_USAGE
   :part_of: SUB_ORACLE

   **Owns:** the plan's usage as a host-neutral fact (:need:`ADR-027
   <DEC_ADR_027>` ruling 10, :need:`DEC_ADR_027_D24`, :need:`DEC_ADR_027_D25`):
   ``PlanUsage``, its file ``<oracle home>/oracle/usage.json``
   (``record_usage``, ``read_usage``), ``weekly_max`` from the user config,
   and the pure ``hold``: missing, stale or without a weekly figure holds as
   ``unknown`` until a greenlight, at or over the cap as ``over``. ``unchecked`` is the third word a read has for it: the limit itself cannot be
   read, so nothing can be said of the two. The app says what it
   found on a screen of its own (:need:`COMP_ORACLE_BUDGET`).

   **Never does:** parse a host's output (``hosts/claude_code_usage`` does,
   the CLI joins them), start or hold anything itself.
