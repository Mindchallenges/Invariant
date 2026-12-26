Inspections, for the app
========================

The engine's half of the plug-in ``oracle-reviews`` (:need:`DEC_ADR_045_I26B`): what the agents found on work that has landed. What the screens say is
:doc:`/architecture/interfaces/oracle-app/inspections`; what is read of a landing, :doc:`reviews`; how a finding goes back, :doc:`/architecture/functions/reviews/one-landing`.

.. comp:: ``oracle/inspections``
   :id: COMP_ORACLE_INSPECTIONS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_ROUTES, COMP_ORACLE_CONTRACT, COMP_CORE_PLAINWORDS, COMP_CORE_ERRORS

   **Owns:** the feature's entry, ``contribution``: the routes ``/inspections`` and ``/landing``, the names of the two screens and the count of landings. ``InspectionPage`` puts both screens together: which landing is
   named and which is counted, a finding's row with whether it can be sent back and why not, and what is technical in it. Its words are tables: why a landing is worth a look, how a finding stands, how a pass is called, one row each. What it reads is lent to it (``Lent``): the landings
   of the last days, one landing's findings with the key each is sent back by, and how many letters a note may have.

   **Never does:** decide which finding can be sent back; file a follow-up; put a path, an id or an agent's name into a sentence; import the module that reads the landings.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/reviews"]:::component -- "/api/v1/inspections, /landing" --> I["oracle/inspections"]:::component
       APP -- "/api/v1/confirm, /act, /job" --> AR["oracle/actionroutes"]:::component
       AR --> WA["oracle/webactions"]:::component
       WA -- "the key, the step" --> RA["oracle/reviewactions"]:::component
       WA -- "wording" --> SW["oracle/stepwords"]:::component
       RA --> R["oracle/reviews"]:::component
       W["cli/review_wiring"]:::component -. "fills Lent" .-> I
       W --> R
       W --> RA
       I -- "whose colour, a title" --> READS["oracle/reads"]:::component
       AR -- "whose landing it was" --> RA
