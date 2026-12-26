A ruling, asked and committed
=============================

.. comp:: ``cli/commands/guidelines``
   :id: COMP_CLI_GUIDELINES
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_032_D7, DEC_ADR_040_D4, DEC_ADR_045_I19B
   :uses: COMP_DOMAINS_GUIDELINES

   **Owns:** the plug-in ``guidelines``: the six commands that record the user's word on a house rule, ``except``, ``loosen``, ``tighten``,
   ``retire``, ``amend`` and ``add`` (``ruling``), each an entry of ``VERBS``: how its change is planned, its question, and which way past a block it
   is. What they share is once there: the plan shown and its digest, ``--dry-run``, ``--if-plan``, the second plan with the record's id once it is
   signed, and ``--commit``. What a command says and refuses is :doc:`/architecture/interfaces/commands/guidelines-rulings`. The rest of ``invariant
   guidelines`` is still in ``cli/main.py`` (IDEA_072).

   **Never does:** import host code (it is handed its ``Ports``); decide who may rule, or ask for a signature itself.

.. comp:: ``cli/ruling_commit``
   :id: COMP_CLI_RULING_COMMIT
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I19B
   :uses: COMP_CORE_RULES, COMP_CORE_PRIVACY, COMP_CORE_SIGNINGSTORE, COMP_CORE_STORE, COMP_CORE_TEXTFILE, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_CHECKOUTWRITE, COMP_DOMAINS_RECORDCOMMIT, COMP_DOMAINS_SETTINGPLACES

   **Owns:** a ruling written as one commit, for ``guidelines … --commit``: the exact lines it is asked with (``shown``), why it cannot be written and
   committed now (``not_now``: what ``domains/checkoutwrite`` finds, something private in the entry, a page made from the rules that was changed by hand or
   cannot be made of them as they would be), and the write itself (``commit``): the log, the ruleset and every page ``render`` makes, with every
   file put back where it is refused. The pages are made of the rules as they would be, from the text and with nothing written, so a page that cannot be
   made is known before anybody is asked (``core/rules.plan_render``). ``cli/main`` hands the three to the commands, and :need:`COMP_CLI_RULE_WIRING` asks the
   first two for a change that is only shown.

   Functions over an edit and the rules it is of, so no pattern is named.

   **Never does:** plan an edit; ask for a yes; word a reason, which is the command's and the app's.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: guidelines …"]:::component -- "Ports: the domain, the user's yes, the commit" --> RUL["commands/guidelines/ruling"]:::component
       RUL -- "plan_…, write_edit" --> GDOM["domains/guidelines"]:::component
       MAIN -- "the signature, the log kept in hand" --> SIGN["domains/signing"]:::component
       MAIN -- "hands on: the lines, why not now, the commit" --> RC["cli/ruling_commit"]:::component
       RC -- "the pages of the rules as they would be" --> RULES["core/rules"]:::component
       RC -- "whether the checkout can be written, one commit, put back" --> CW["domains/checkoutwrite"]:::component
