Inspections, wired
==================

.. comp:: ``cli/review_wiring``
   :id: COMP_CLI_REVIEW_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I26B
   :uses: COMP_ORACLE_REVIEWS, COMP_ORACLE_REVIEWACTIONS, COMP_CORE_VERDICTS

   **Owns:** what ``oracle-reviews`` is lent of the reads of the landings: all of the last days, one landing's findings, each with the key it is sent back by or none, and the most letters a note may have. All three are asked of the scan the app's reads were made of.

   **Never does:** import a module of the feature, whose entry ``cli/main`` hands over; word anything; read a landing itself.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _ORACLE_FEATURES"]:::component --> WIRE["cli/review_wiring"]:::component
       MAIN -- "hands over, with what is lent" --> I["oracle/inspections"]:::component
       WIRE -- "Reviews: read, verdicts" --> R["oracle/reviews"]:::component
       WIRE -- "offers" --> RA["oracle/reviewactions"]:::component
       MAIN -- "the scan for private text" --> WA["oracle/webactions"]:::component
