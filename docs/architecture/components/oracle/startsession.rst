``oracle/startsession``
=======================

.. comp:: ``oracle/startsession``
   :id: COMP_ORACLE_STARTSESSION
   :part_of: SUB_ORACLE

   **Owns:** what ``invariant oracle start-session`` decides before it launches
   (IDEA_030, ADR-009 D16): the name, the facts shown and the refusals, kept
   apart from the launch so the panel's confirm sheet and the dashboard show
   the same facts from the same functions. The ``Starter`` carries the
   person's model text to ``prepare`` and the prepared answer's ``model``
   back to ``again``, and names no model itself (:need:`DEC_ADR_030_D6`); the
   same for the effort level, ``prepare``'s sixth argument and the answer's
   ``effort`` (:need:`DEC_ADR_039_D4`, :need:`DEC_ADR_039_I1`). What the
   ``assess`` document says of a project's windows: ``open_windows``,
   ``find_started`` and, since BUG_201, ``job_window``, whether one job's
   window is open, beside it, gone or unknown (:need:`DEC_ADR_038_D18`), and
   ``holding_window``, the open window that holds an idle chain, by name
   (:need:`DEC_ADR_038_D21`). And how long a first message may be (``MAX_PROMPT``), for today's page,
   the app and ``--prompt-file`` alike (:need:`DEC_ADR_045_I26D`). The app reaches ``prepare`` through :need:`COMP_CLI_TALK_WIRING`
   and never ``launch``: it begins the command.

   **Never does:** launch a host; the CLI injects the launcher from
   ``hosts/claude_code_launch``.
