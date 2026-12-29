House rules, wired
==================

.. comp:: ``cli/rule_wiring``
   :id: COMP_CLI_RULE_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I19B
   :uses: COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CORE_ROUTES, COMP_DOMAINS_GUIDELINES, COMP_CLI_RULING_COMMIT, COMP_ORACLE_CONTRACT, COMP_CORE_MANIFEST, COMP_CLI_RUN_WIRING

   **Owns:** what the app's house rules ask of a project, the filling of ``oracle/rulebook``'s port ``RuleDesk`` (an Adapter,
   ``patterns.rst#gof.adapter``), ``HouseRules``. It reads a project's ruleset for each look, through :need:`COMP_ORACLE_KEPTRULES`, and gives it as a ``Book`` of
   plain facts: how each rule holds, who checks it, where, whose word stands on it, its passes, and for each act the plain sentence
   ``core/guidelines`` refuses it with. It says whether a file is there and the rule looks at it, and which of its lines break the rule now,
   by the evaluator the baseline is recorded with
   (``core/rules.breaks_in_file``), or that nobody can tell. It makes the plan of a change with the planners the commands use, so what is shown is
   what they would write, and gives the command that writes it: held to that plan, committed, in that project. The exact lines, and
   why it could not be committed now, it asks of :need:`COMP_CLI_RULING_COMMIT`, as the commands do. The words of a new or a
   changed rule go to the command in a private file (``HandedFiles`` of :need:`COMP_CLI_RUN_WIRING`).

   **Never does:** word a sentence of the screen (a reason goes as one of ``Drafted.refused``); write a ruleset or a page of one, which the command does;
   import a module of the feature, whose contract alone it reads.
