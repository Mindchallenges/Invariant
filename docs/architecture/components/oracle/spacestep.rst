``oracle/spacestep``
====================

.. comp:: ``oracle/spacestep``
   :id: COMP_ORACLE_SPACESTEP
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_051_D8, DEC_ADR_051_D9, DEC_ADR_051_D11, DEC_ADR_051_I1
   :uses: COMP_CORE_SPACE, COMP_ORACLE_NOTIFY, COMP_ORACLE_APPADDRESS

   **Owns:** the free space as one step of the watcher sees it, the two alerts and what was said of them before, and
   when the open conversations' folders are looked at again.

   **Never does:** look at a folder itself; judge a limit (``core/space`` does); hold a start (``oracle/chainstep`` does, by the
   same reading); wait for the look it begins; name a task, a project or a file in an alert.

- **One reading a step.** The watcher asks at the beginning of a step, and the chain's step after it is handed the same reading. The
  limits are read with it, out of the user's file. Where that file cannot be read the usual ones hold for the alert, and the chain is held for the file itself.
- **What was said** stands in the ledger of the alerts, ``oracle/alerts.json``, in a block ``space`` of its own beside ``alerts``: that ledger's
  entries go when a look at the projects no longer sees them, which this one must not. It is written under the same lock in the same writing, so no further file is
  opened. An alert that could not be sent is not noted, and is tried at a later step. That none of the others keeps it back is the watcher's to see to (:need:`COMP_ORACLE_WATCHER`).
- **The folders** are looked at every hour, at the first step of a watcher, and at once when new tasks begin to be held, but not within ten minutes of the last look
  (``SHORTEST_SECONDS``): around the limit the space can cross it at every step. One that was due within them is made up after them, if it is still short then. The look is a program of its own (``cli/space_wiring``), begun and left alone, at the lowest priority. The step asks
  for one and is told whether that is settled; where one is still going it asks again at its next step, which costs no program.

Built as it is, the step costs one question to the system and one opened file more. A test counts both.
