What may be done from the app
=============================

Today's page and the app run an action through the same steps: ``oracle/chainview`` says what
the state allows, ``oracle/webactions`` asks, confirms, runs and records it. Three modules add
what the app's sheets need (:need:`DEC_ADR_045_I7`).

.. comp:: ``oracle/deeds``
   :id: COMP_ORACLE_DEEDS
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_QUEUE, COMP_CORE_SUGGESTIONS, COMP_ORACLE_CHAIN, COMP_ORACLE_CLOSEHOST, COMP_ORACLE_SIGNALS, COMP_ORACLE_WAITS, COMP_ORACLE_MOMENTS

   **Owns:** ``DEEDS``, a table of the actions a task's sheet adds to the chain's: ``first``,
   ``unwait``, ``unwait_behind``, ``remove_behind``, ``retry``, ``yield``, ``done``,
   ``close``, and of a suggestion one for each time it can be put off for, ``bring_back`` and
   ``dismiss_all`` (:need:`DEC_ADR_045_B287`). Those of a task that waits are not for a suggestion.
   ``let_loose`` is what a dismissal does to the items the suggestions serve: whether one is held by nothing else then, and what the project's setting does with it. An entry says on what it is offered in which state, the command it runs, and
   its words. A command that writes the queue names the queue's digest, so an entry that
   moved, started or was edited since is refused by the command itself. ``closable`` says
   which sessions' windows may be closed from here. A deed planned, confirmed and run is a
   Command (``patterns.rst#gof.command``).

   **Never does:** run anything; read a file; offer what the command would refuse.

.. comp:: ``oracle/deedwords``
   :id: COMP_ORACLE_DEEDWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_DEEDS, COMP_ORACLE_CLOSEHOST, COMP_ORACLE_MOMENTS

   **Owns:** what the app says of an action, by the action it is about: the sheet of each of
   the chain's own (``SHEETS``), its sentence where that depends on what it is about (``BY_FACTS``), where on the Mac it runs (``PLACES``), what is so once it is
   done, a sentence each (``DONE``), both where a task that stops waiting for one thing goes on waiting for another (``LETS_GO``), which the shared words of ``deeds`` do not tell apart, until when a suggestion was put off, what closing a conversation did (``OUTCOMES``), why something was not done (``WHYS``), and what is said of an action refused before it ran (``REFUSALS``,
   :need:`DEC_ADR_045_I26B`). Each says whether anything was done; where the sheet says it itself, ``actionroutes`` leaves it out of the reason. A reason none
   of them knows is not shown as it came: the output beside it has it.

   **Never does:** word today's page or the terminal.

.. comp:: ``oracle/actionroutes``
   :id: COMP_ORACLE_ACTIONROUTES
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_WEBACTIONS, COMP_ORACLE_DEEDWORDS, COMP_ORACLE_STEPWORDS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_REVIEWACTIONS, COMP_ORACLE_DEVICES, COMP_ORACLE_READS, COMP_CORE_PLAINWORDS

   **Owns:** ``/confirm``, ``/act`` and ``/job`` over ``RemoteActions``, whose nonce, one
   action at a time and audit lines stay as they are: an Adapter
   (``patterns.rst#gof.adapter``) from its documents to the contract's values, the chain's own
   actions in ``deedwords``' words and every step in ``stepwords``'. Behind "Exact command and folder" stands the line a terminal is opened with too, and why a command failed ends with the number it gave (:need:`DEC_ADR_045_I27B`). A job says whose it was, and ``ran`` lists what a
   device ran on one row (:need:`DEC_ADR_045_I14B`). ``/job`` lets go of
   what was read of the machine once an action has ended, after it has named whose it was; what is sent does so by
   :need:`COMP_ORACLE_AHEAD`'s ``over``.

   **Never does:** decide what may run.
