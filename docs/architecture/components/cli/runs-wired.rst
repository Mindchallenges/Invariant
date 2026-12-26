The runs of the app, wired
==========================

.. comp:: ``cli/run_wiring``
   :id: COMP_CLI_RUN_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I26C, DEC_ADR_045_I19B
   :uses: COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_HOME

   **Owns:** what every feature that begins a command from the app needs of this Mac, once for all: its ``SignedRuns`` over the page's own signing desk, which say of a request that its user is looking at it, beside what the runs of
   the other features say (``signed_runs``), so it does not matter which feature is made first; the check of a passkey's answer by that desk (``signs``); and the private files
   a command reads words from (``HandedFiles``). Such a file is the user's alone, under ``web/handed/`` in Oracle's folder. It is written right before its command starts and deleted once somebody asks how that went, or with the device's next change; what a start of
   Oracle finds there from before, of the same kind, is deleted too.

   **Never does:** know what a run is about; start a command itself: how one is started is handed in.

How it works
------------

.. mermaid::

   flowchart LR
       SW["cli/setting_wiring"]:::component --> RW["cli/run_wiring"]:::component
       SO["cli/signoff_wiring"]:::component --> RW
       RU["cli/rule_wiring"]:::component -- "HandedFiles" --> RW
       AW["cli/adding_wiring"]:::component --> RW
       RW --> RUNS["oracle/signedruns: SignedRuns"]:::component
       RW -- "checked, and looked at" --> DESK["oracle/signing: SigningPage"]:::component
       RW -- "write_private" --> HOME["oracle/home"]:::component
