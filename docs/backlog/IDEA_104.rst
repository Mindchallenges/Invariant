Ideas from IDEA_104
===================

.. idea:: The Oracle app says which joined entries a task also does
   :id: IDEA_104
   :status: proposed
   :priority: low
   :effort: XS
   :tier: 6
   :area: oracle app, queue lines
   :affects: COMP_ORACLE_LINES

   **Problem:** A task does the work of the entries joined into it, and the Oracle app does not say so. The user cannot see there where a joined entry's work went.

   **Want:** The app names, with the task, the entries whose work it also does.

   **Acceptance:**

   * A task with joined entries shows them in the app.
   * A task with none shows nothing extra.

   **Found:** 2026-12-24, in session 1b193e93 while building ADR-046 increment 8 (commit 34ee8e6).
