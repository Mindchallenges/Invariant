.. _adr-012:

ADR-012 — The guidelines domain, and the model-agnostic contract it rests on
============================================================================

.. dec:: The guidelines domain, and the model-agnostic contract it rests on
   :id: DEC_ADR_012
   :status: accepted
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_VERDICTS

   - **Status:** Accepted. IDEA_031 deliverable A0. The user ruled on all
     thirteen questions on 2026-10-27 ("Rulings" below), overriding one
     recommendation: the ratchet is always pure, and there is no Boy-Scout switch
     (ruling 5, D6). A1–A8 build it in the order the consumption table gives,
     and each increment's as-built note records what landed. The check-kind
     amendment was accepted the same day, with its own rulings table (DN-A1 to
     DN-A14). A4 closed with increment 8, whose design and three rulings
     (a to c) are the user's. A5 closed with increment 4, built to the user's
     twelve A5 rulings (D1 to D12, under D7): all three layers of ruling 8 are
     built. A6 closed with increment 5, built to the user's fourteen A6 rulings
     (under D8) in five increments: the shipped agents are host-neutral sources
     rendered per host, amended by overlays, watched for drift, and their bodies
     ask the engine for the guidelines. A7 closed with increment 4, built to the
     user's fourteen A7 rulings (under D9): tiers are hints no gate reads, the
     audit record is evidence no rule can see, and the D1 test holds both.
   - **Amended 2026-11-11 by** :need:`ADR-020 <DEC_ADR_020>`, ruled by the
     user (its ruling 9, D10). Ruling 1's ``docs/guidelines/ruleset.yaml``
     holds for existing projects only: a new project's ruleset follows its
     docs project, at ``<docs.needs.srcdir>/guidelines/ruleset.yaml``, so
     ``invariant-docs/guidelines/ruleset.yaml``, which ``init`` names in
     ``guidelines.ruleset`` explicitly. The privacy-scope reason ruling 1
     gave is corrected: the ``docs`` scope keyword reaches ``paths.docs``
     alone, so the ruleset file is screened only where ``privacy.scope``
     names its folder. Ruling 1, D3 and D13 are amended in place.
   - **Amended 2026-11-22 for BUG_115** by :need:`DEC_ADR_012_B115`: DN-6
     judges a rule the pin lacks against the tree's ruleset, and the pin
     governs every rule it holds, so a change that adds a judgement guideline
     can answer it with a recorded verdict.
   - **Amended 2026-11-23 for BUG_161** by :need:`DEC_ADR_012_B161`:
     ``guidelines.instruction_files`` may be an empty list, meaning no
     instruction file, so a project whose host default is exempt from
     isolation can render; the always-layer warning stays silent for it.
   - **Amended 2026-12-22 for BUG_188** by :need:`DEC_ADR_012_B188`: a file of
     a kind that cannot import has no references, so a ``boundary`` rule
     passes it. A file that can import and that no adapter reads stays
     unanswerable.
   - **Date:** 2026-10-27
   - **Supersedes:** nothing. Extends ADR-001 (scripted state over prose rules)
     from the workflow to the coding guidelines themselves, and ADR-003 (where an
     agent-role gate may sit) from "an agent ran" to "each rule received a cited
     verdict". Adds a domain beside ``memorystore`` and ``sweep``, a ruleset file, a
     baseline file and a family of ``guidelines.*`` rules. Settles IDEA_031's open
     questions on vague verdicts and on where regex stops.

Rulings (2026-10-27)
--------------------

+----+--------------------------------+-----------------------------------+
| #  | Question                       | Ruling                            |
+====+================================+===================================+
| 1  | Where the ruleset lives by     | ``docs/guidelines/ruleset.yaml``, |
|    | default                        | with the generated checklist      |
|    |                                | beside it: project content,       |
|    |                                | inside the ``docs/`` privacy      |
|    |                                | scope, outside the default        |
|    |                                | isolation exemptions (D3, D10).   |
|    |                                | **Amended 2026-11-11 by ADR-020** |
|    |                                | D10 (its ruling 9), for new       |
|    |                                | projects only: a new project's    |
|    |                                | ruleset follows its docs project, |
|    |                                | ``<srcdir>/guidelines/``          |
|    |                                | ``ruleset.yaml``, so              |
|    |                                | ``invariant-docs/guidelines/``    |
|    |                                | ``ruleset.yaml`` after ``init``.  |
|    |                                | Existing projects keep the path   |
|    |                                | above. The privacy reason holds   |
|    |                                | only where ``privacy.scope``      |
|    |                                | names the folder (D3, amended).   |
+----+--------------------------------+-----------------------------------+
| 2  | Ruleset format                 | YAML, like the manifest and the   |
|    |                                | machines. No new dependency (D3). |
+----+--------------------------------+-----------------------------------+
| 3  | Check kinds and engines in v1  | The core set with no syntax tree: |
|    |                                | ``engine``, ``pattern`` (regex),  |
|    |                                | ``cochange``, ``judgement``, and  |
|    |                                | ``boundary`` through the import   |
|    |                                | graph where an adapter can        |
|    |                                | answer. Syntax tree and symbol    |
|    |                                | index are deferred, and the rules |
|    |                                | needing them run as cited         |
|    |                                | judgement (D4).                   |
+----+--------------------------------+-----------------------------------+
| 4  | A single guideline's level     | ``severity: blocker | warn`` per  |
|    |                                | rule in the ruleset, the family   |
|    |                                | gates' levels in the profiles,    |
|    |                                | and ``invariant override`` may    |
|    |                                | name a guideline id as well as a  |
|    |                                | rule id (D12).                    |
+----+--------------------------------+-----------------------------------+
| 5  | Does touching a file forfeit   | **Always a pure ratchet**,        |
|    | its baseline                   | overriding the recommended        |
|    |                                | ``guidelines.boy_scout`` switch.  |
|    |                                | Touching a file never forfeits    |
|    |                                | its baseline and only new         |
|    |                                | findings block. Stale entries in  |
|    |                                | a touched file are still pruned   |
|    |                                | in the same change, so the        |
|    |                                | baseline only shrinks. No         |
|    |                                | manifest switch (D6, D13).        |
+----+--------------------------------+-----------------------------------+
| 6  | A vague verdict                | Refused at submission, naming the |
|    |                                | predicate that failed. It never   |
|    |                                | enters evidence, and the landing  |
|    |                                | gate sees the rule as unanswered  |
|    |                                | (D5).                             |
+----+--------------------------------+-----------------------------------+
| 7  | Default levels                 | Split in ``standard``:            |
|    |                                | ``ruleset_valid``,                |
|    |                                | ``baseline_only_shrinks`` and     |
|    |                                | ``edit_in_lane`` block;           |
|    |                                | ``mechanical_clean``,             |
|    |                                | ``verdicts_complete`` and         |
|    |                                | ``generated_current`` warn.       |
|    |                                | ``strict`` blocks all but         |
|    |                                | ``generated_current`` (D12).      |
+----+--------------------------------+-----------------------------------+
| 8  | What reaches the agent         | Layered and capped: the managed   |
|    |                                | block holds the rule index plus   |
|    |                                | ``always`` rules; per turn, the   |
|    |                                | index for the current role; per   |
|    |                                | edit, the matching rules'         |
|    |                                | statements (D3, D7).              |
+----+--------------------------------+-----------------------------------+
| 9  | Deny a blocker pattern at      | No in v1. Mechanical findings are |
|    | ``PreToolUse``                 | advisory at the edit and held at  |
|    |                                | the landing gate (D7).            |
+----+--------------------------------+-----------------------------------+
| 10 | Tier to model                  | Tier names only, plus an optional |
|    |                                | operator-owned ``host.tier_map``, |
|    |                                | empty by default, rendered by the |
|    |                                | host adapter (D9, D13).           |
+----+--------------------------------+-----------------------------------+
| 11 | The ruleset-edit lane          | The ``docs`` methodology plus     |
|    |                                | ``guidelines.edit_in_lane``, and  |
|    |                                | a cited ADR for a mechanically    |
|    |                                | large edit (D10).                 |
+----+--------------------------------+-----------------------------------+
| 12 | The harness's second host      | A scripted CLI driver (no model)  |
|    |                                | beside Claude Code run under at   |
|    |                                | least two models (D11).           |
+----+--------------------------------+-----------------------------------+
| 13 | Render and prune against the   | A third write class in cli.md:    |
|    | CLI's write-scope rule         | generated files the manifest      |
|    |                                | declares, writable only by these  |
|    |                                | commands and never exempt from    |
|    |                                | isolation (D3).                   |
+----+--------------------------------+-----------------------------------+

Decisions
---------

- :need:`D1 <DEC_ADR_012_D1>`: The model-agnostic contract
- :need:`D2 <DEC_ADR_012_D2>`: Ownership: invariant owns format, lifecycle and enforcement; the project owns content
- :need:`D3 <DEC_ADR_012_D3>`: One machine-readable ruleset per project; everything a human reads is generated from it
- :need:`B161 <DEC_ADR_012_B161>`: An empty instruction_files list means no instruction file
- :need:`B188 <DEC_ADR_012_B188>`: BUG_188: a file of a kind that cannot import has no references
- :need:`D4 <DEC_ADR_012_D4>`: Five check kinds; v1 ships four of them in full and one in part
- :need:`D5 <DEC_ADR_012_D5>`: Judgement rules are answered by cited verdicts, and the engine checks the citations, never the prose
- :need:`B115 <DEC_ADR_012_B115>`: DN-6 judges a rule the pin lacks against the tree, and the pin governs every rule it holds
- :need:`D6 <DEC_ADR_012_D6>`: The ratchet: existing violations are baselined, new ones block, and the baseline can only shrink
- :need:`D7 <DEC_ADR_012_D7>`: Phase-scoped injection: a rule reaches the agent in the states whose role it names
- :need:`D8 <DEC_ADR_012_D8>`: Host-neutral agent definitions, rendered per host, with project overlays (A6)
- :need:`D9 <DEC_ADR_012_D9>`: Capability tiers are hints, never gates (A7)
- :need:`D10 <DEC_ADR_012_D10>`: A ruleset edit goes through its own lane (A8)
- :need:`D11 <DEC_ADR_012_D11>`: The conformance harness proves the contract (A1)
- :need:`D12 <DEC_ADR_012_D12>`: Where the domain sits
- :need:`D13 <DEC_ADR_012_D13>`: Manifest keys

.. toctree::
   :maxdepth: 1

   ADR-012/context
   ADR-012/D1
   ADR-012/D3
   ADR-012/B161
   ADR-012/D4
   ADR-012/D5
   ADR-012/B115
   ADR-012/D8
   ADR-012/D9
   ADR-012/D10
   ADR-012/cochange-registry-form
   ADR-012/siblings-in-the-backlog

Rulings (DN-A, 2026-10-27)
--------------------------

+--------+------------------------------+---------------------------------+
| #      | Question                     | Ruling                          |
+========+==============================+=================================+
| DN-A1  | Where a boundary's source    | The rule's ``applies_to``. The  |
|        | side is declared             | check adds only the target      |
|        |                              | list.                           |
+--------+------------------------------+---------------------------------+
| DN-A2  | What a boundary target names | Project-relative path globs     |
|        |                              | only. Third-party imports are   |
|        |                              | outside the kind in v1.         |
+--------+------------------------------+---------------------------------+
| DN-A3  | A boundary's polarity        | **Either a ``forbid`` deny-list |
|        |                              | or an allow-only ``only`` list, |
|        |                              | exactly one of the two per      |
|        |                              | rule**, overriding the          |
|        |                              | recommended deny-list only.     |
|        |                              | There is no carve-out form.     |
+--------+------------------------------+---------------------------------+
| DN-A4  | How a cochange says which    | An explicit                     |
|        | form it is                   | ``form: pair | registry``,      |
|        |                              | which selects the key set.      |
+--------+------------------------------+---------------------------------+
| DN-A5  | The shapes of a pair's       | Exactly one of ``all_of``,      |
|        | ``then``                     | ``any_of`` and ``each``.        |
|        |                              | ``each`` is a path template     |
|        |                              | over ``{path}``, ``{dir}``,     |
|        |                              | ``{name}``, ``{stem}`` and      |
|        |                              | ``{suffix}``.                   |
+--------+------------------------------+---------------------------------+
| DN-A6  | The trigger's                | Required, one of ``any``,       |
|        | ``when.change``              | ``added`` and ``executable``.   |
+--------+------------------------------+---------------------------------+
| DN-A7  | The registry file's format   | invariant's own versioned YAML, |
|        |                              | with entries ``id``, ``paths``, |
|        |                              | ``status`` (``open`` or         |
|        |                              | ``resolved``), ``class`` and    |
|        |                              | ``note``.                       |
+--------+------------------------------+---------------------------------+
| DN-A8  | What a registry class can    | ``blocker`` or ``warn``, plus   |
|        | produce                      | an optional fix. "Stop and ask" |
|        |                              | is a blocker whose fix says so. |
+--------+------------------------------+---------------------------------+
| DN-A9  | When a registry is validated | By ``ruleset_valid``. It is     |
|        |                              | read whole or refused, and a    |
|        |                              | missing file fails.             |
+--------+------------------------------+---------------------------------+
| DN-A10 | The judgement ``evidence``   | ``citation``, ``test``,         |
|        | values                       | ``either`` or ``both``.         |
+--------+------------------------------+---------------------------------+
| DN-A11 | Judgement ``scope``          | Required, ``diff`` or ``file``, |
|        |                              | with no default.                |
+--------+------------------------------+---------------------------------+
| DN-A12 | Mechanical N/A conditions in | ``no_added_match: {in, match}`` |
|        | v1                           | and ``no_executable_change``.   |
|        |                              | Claims stay allowed as declared |
|        |                              | ``not_applicable_when`` entries |
|        |                              | (D5).                           |
+--------+------------------------------+---------------------------------+
| DN-A13 | A ``candidates`` hint on     | Deferred. Not in v1.            |
|        | judgement                    |                                 |
+--------+------------------------------+---------------------------------+
| DN-A14 | When ``boundary`` with       | A2 increment 2 validates the    |
|        | ``imports`` is accepted      | schema. The check that a        |
|        |                              | configured adapter offers       |
|        |                              | ``imports`` lands in A3, beside |
|        |                              | ``references``. ``symbols``     |
|        |                              | stays refused.                  |
+--------+------------------------------+---------------------------------+
