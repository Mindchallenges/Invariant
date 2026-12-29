What a read asks of a project
=============================

A read of the machine asks a project's own files for its settings, its backlog, its queue and its house rules. Several readers need the same of them
(:need:`DEC_ADR_050_D9`), and each used to keep its own copy for a minute.

.. mermaid::

   flowchart LR
       CV["chainview"] --> PR["projectreads"]
       RD["reads"] --> PR
       RV["reviews"] --> PR
       RV --> KR["keptrules"]
       CW["cli/rule_wiring, the Settings screen"] --> KR
       PR -- "once a look" --> OL["core/onelook"]
       KR --> GL["core/guidelines: load"]

.. comp:: ``oracle/projectreads``
   :id: COMP_ORACLE_PROJECTREADS
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_ONELOOK, COMP_CORE_MANIFEST, COMP_CORE_QUEUE, COMP_DOMAINS_WORKITEM

   **Owns:** what the readers of a look ask of the project at a folder, each read once in that look and not kept beyond it: its settings
   (``settings_of``), its work items with how each stands for a wait (``backlog_of``), and where its queue lies (``queue_of``).
   ``places_of`` begins what git has to say of a project ahead of who needs it. What cannot be read raises, and each reader says so in its own way.

   **Never does:** write; keep something from one look to the next; decide what an item's standing means.

.. comp:: ``oracle/keptrules``
   :id: COMP_ORACLE_KEPTRULES
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_GUIDELINES

   **Owns:** ``KeptRules``, a Proxy (``patterns.rst#gof.proxy``) for ``core/guidelines.load``, with its arguments and its errors: a ruleset is read into rules again only where
   something it was made from is another now. That is all of these, and each is looked at each time: its own text, the text of every file it
   names (the registries and the catalogue), what else the load was given (the engine's checks, the adapters' engines and globs), and the project's files where the load asked for them.
   It keeps the last one of each file, and nothing of a load that was refused. The rules are values that cannot be changed, so everybody gets the same ones.

   **Never does:** serve a gate, a landing or a command: these load a ruleset themselves.
