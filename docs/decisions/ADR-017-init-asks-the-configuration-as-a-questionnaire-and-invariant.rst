.. _adr-017:

ADR-017 — init asks the configuration as a questionnaire, and ``invariant configure`` asks it again
===================================================================================================

.. dec:: init asks the configuration as a questionnaire, and invariant configure asks it again
   :id: DEC_ADR_017
   :status: accepted
   :affects: COMP_CORE_QUESTIONNAIRE, COMP_CLI_CONFIGURE

   - **Status:** Accepted (2026-11-08). Thirteen rulings were made by the user
     on 2026-11-08 (IDEA_044, the design interview, then Q1 to Q5 of the draft
     at acceptance) and are recorded below as decided. Each decision gives the
     design that carries out its ruling. Any choice beyond a ruling is marked
     *recommended*. No question is open.
   - **Date:** 2026-11-08
   - **Supersedes:** nothing. Amends ``docs/architecture/cli.md``
     (``init``, a new ``configure`` command), ``docs/architecture/manifest.md``
     ("Full schema", "Validation", "Resolution order") and
     ``docs/architecture/overview.md`` (two new components). Re-houses
     :need:`ADR-016 <DEC_ADR_016>`
     D4's docs offers as one step of the questionnaire, with their order and
     meaning unchanged. Builds on
     :need:`ADR-014 <DEC_ADR_014>`
     (the config levels of D3, ``store init`` and ``store link`` of D2) and, once it
     lands, on
     :need:`ADR-015 <DEC_ADR_015>`
     D3 (commands derived from CI).

Context
-------

``init`` writes a manifest of nine lines: the project's name, its detected
ecosystems and an enforcement profile, then a comment saying that everything
else has a default and that ``config show --provenance`` prints it (cli.md,
``init``; ``cli/main._init_body``). The only questions it asks are ADR-016 D4's
docs offers, through the ``Prompter`` seam in ``cli/prompts``, and only on a
terminal. Every other setting is found by reading manifest.md and editing
YAML by hand. An adopter does not see the coverage floor, the lane or the
profile they are about to be held to until a gate holds them to it, and has
no way to set a value at the user or store level (ADR-014 D3) except by
knowing the file and the key.

IDEA_044 asks for ``init`` to walk the configuration as a questionnaire that
shows each resolved default with its provenance and lets the user accept it or
enter a value, written at the level the user picks.

Rulings (user, 2026-11-08)
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-017-ruling-1:

1. **Question set: core plus advanced.** The core questions are always
   asked: ecosystems and commands, enforcement profile, lane
   (``methodology.pipeline``), coverage floor, and docs location and
   onboarding (ADR-016 D4's offers become this step, in their existing order
   and with their existing meaning). Then one question, "configure advanced
   settings?", default no, opens agents, guidelines, records and store,
   privacy scope, and session settings. The catalogue of questions and its
   core/advanced split are data, and the levels can change them.

.. _adr-017-ruling-2:

2. **Re-run.** A new command, ``invariant configure [section...]``, runs the
   same questionnaire on an initialised project, whole or by section, with
   the current resolved values as defaults. ``init --force`` keeps its
   meaning, and ``init`` never rewrites an existing manifest for this.

.. _adr-017-ruling-3:

3. **Level.** The target level (ADR-014 D3: user defaults, store, repo) is
   asked once at the start, default repo (the store for a store project).
   Each answer can override it in the advanced step. An answer a level may
   not hold (``project`` and ``records`` at the user level; most keys at the
   pointer) goes to the nearest level that may hold it, and the
   questionnaire says so.

.. _adr-017-ruling-4:

4. **Accepted defaults write nothing.** Only answers that differ from the
   resolved default are written, so defaults keep flowing from the library,
   the adapter, the user level or the store.

.. _adr-017-ruling-5:

5. **Scripted input.** ``--set key=value`` (repeatable) and ``--answers <file.yaml>``, each validated exactly as a typed answer and refused with
   the reason; ``--yes`` accepts every shown default without asking. With none
   of them, a non-interactive ``init`` writes exactly what it writes today
   (ADR-016 ruling H holds for files).

.. _adr-017-ruling-6:

6. **Non-interactive output.** After today's report, a short list of each
   core question's resolved value and provenance, then "run invariant
   configure to change them"; under ``--json`` the same as a ``configuration``
   field. Files unchanged.

.. _adr-017-ruling-7:

7. **Host-neutral.** The catalogue is data. The terminal renders it now.
   ``invariant configure --questions --json`` prints the questions with their
   defaults and provenance, so an agent or the oracle page can ask them its
   own way and return the answers through ``--answers``. No oracle UI is in
   scope.

.. _adr-017-ruling-8:

8. **Validation.** Every answer goes through the manifest's own load
   validation, is refused at entry with its reason, and is asked again.
   Commands are checked for shape only (one line, non-empty, the required
   placeholders such as ``{selector}``) and never run; ``doctor`` reports
   failing commands as it does today.

Rulings at acceptance (user, 2026-11-08), Q1 to Q5 of the draft, each as
the draft recommended:

.. _adr-017-ruling-9:

9. **init's own comment (Q1).** A manifest whose only comment is exactly the
   comment ``init`` writes is treated as comment-free: it is rewritten merged,
   and init's comment is put back. An operator's own comment still stops the
   rewrite.

.. _adr-017-ruling-10:

10. **Two store targets (Q2).** Both are offered: ``store``, the store's own
    level, shared by every repository it serves, and ``store-repo``, this
    repository's block. The default is ``store-repo``.

.. _adr-017-ruling-11:

11. **What a level may change in the catalogue (Q3).** Reorder sections,
    move them between core and advanced, and drop them; replace a question's
    prompt and choices; add plain questions over any manifest key. A step
    may be moved, never defined.

.. _adr-017-ruling-12:

12. **The inherited value at a level that sets the key (Q4).** The key is
    removed from that level, and the questionnaire says so.

.. _adr-017-ruling-13:

13. **Command shape at load (Q5).** No load refusal. A warn-level ``doctor``
    row names each malformed command.

Ruling during increment 3 (user, 2026-12-04), answering that session's
question:

.. _adr-017-ruling-14:

14. **configure is its own plug-in, built.** ADR-033 ruling 25 makes every
    top-level command group a plug-in, so ``configure`` is one in the map,
    after ``init``. The questionnaire engine moves out of ``init``'s paths
    into ``src/invariant/cli/commands/configure/``, that plug-in's real
    entry, which ``init`` and ``configure`` both call; ``init`` requires it.
    It is the first group split out under ``cli/commands/``. Its derived
    findings come from rules the base ruleset does not have, and are
    baselined; ``init``'s and the composition root's old entries for the
    module are pruned.

Inferred by the parent session from the code and the standing preferences,
and recorded here as *recommended*: commands are pre-filled from the
adapter's detection now, and from CI-derived commands once ADR-015 D3 lands,
with no dependency on it (D10). A write at a level reuses the comment rule
of ADR-016 increment 2: a file holding a comment is not rewritten, and the
YAML to add by hand is printed (D5). The questionnaire never commits.

Decisions
---------

- :need:`D1 <DEC_ADR_017_D1>`: The catalogue is data: sections of questions, each over one key
- :need:`D2 <DEC_ADR_017_D2>`: One engine, any renderer
- :need:`D3 <DEC_ADR_017_D3>`: The order of a run
- :need:`D4 <DEC_ADR_017_D4>`: The target level, and the nearest level that may hold an answer
- :need:`D5 <DEC_ADR_017_D5>`: Writes: changed answers only, one write phase, the comment rule
- :need:`D6 <DEC_ADR_017_D6>`: Validation at entry
- :need:`D7 <DEC_ADR_017_D7>`: invariant configure [section...]
- :need:`D8 <DEC_ADR_017_D8>`: Scripted input and the questions as data
- :need:`D9 <DEC_ADR_017_D9>`: What a non-interactive init reports
- :need:`D10 <DEC_ADR_017_D10>`: Pre-fills
- :need:`D11 <DEC_ADR_017_D11>`: Keys, defaults and levels
- :need:`I3 <DEC_ADR_017_I3>`: ADR-017 increment 3 as built: invariant configure and the scripted flags
- :need:`I4 <DEC_ADR_017_I4>`: ADR-017 increment 4 as built: the advanced step, the review, one store, and the questionnaire at the levels

.. toctree::
   :maxdepth: 1

   ADR-017/D1
   ADR-017/I3

Increments
----------

Each increment leaves a project that runs ``init`` without a terminal and
without the new flags exactly as today, files byte for byte, and proves it
with the existing suite. The smallest provable slice comes first, and it is
read-only, as ADR-016's first increment was.

+-----------+----------------------------+------------------------------+
| Increment | Lands                      | Proven by                    |
+===========+============================+==============================+
| Record    | This ADR, accepted with Q1 | Docs only.                   |
|           | to Q5 ruled (rulings 9 to  |                              |
|           | 13); the architecture docs |                              |
|           | note its unbuilt           |                              |
|           | decisions.                 |                              |
|           | **Built.**                 |                              |
+-----------+----------------------------+------------------------------+
| 1         | D1, D2's ``catalogue`` and | On a toy python repository:  |
|           | ``resolve``, D9: the       | non-interactive ``init``,    |
|           | shipped catalogue,         | ``--json`` and ``--dry-run`` |
|           | ``core/questionnaire``,    | writing today's files byte   |
|           | the non-interactive report | for byte, with the core list |
|           | and the ``configuration``  | after the report. A coverage |
|           | field. Writes no file.     | floor set in                 |
|           |                            | ``~/.invariant/config.yaml`` |
|           |                            | (a scratch                   |
|           |                            | ``INVARIANT_HOME``) shown    |
|           |                            | with its ``user:`` label, a  |
|           |                            | store project's value with   |
|           |                            | ``store:``. The              |
|           |                            | ``configuration`` field      |
|           |                            | matching                     |
|           |                            | ``config show --provenance`` |
|           |                            | for every listed key.        |
|           | **Built.**                 |                              |
+-----------+----------------------------+------------------------------+
| 2         | D3 to D6 in interactive    | Through a scripted prompter: |
|           | ``init``: the level        | accepting everything writes  |
|           | question, the core         | a manifest with the project  |
|           | sections, the ``docs``     | block and no ``enforcement`` |
|           | step re-housed, validation | block. Profile ``strict`` at |
|           | at entry, nearest-level    | ``user`` lands in            |
|           | routing, changed-only      | ``defaults:`` only and       |
|           | writes in one phase,       | ``config show`` labels it    |
|           | ``write_user_defaults``,   | ``user:``; a commented user  |
|           | ``--profile`` without a    | file is not rewritten and    |
|           | parser default, the shared | the block is printed.        |
|           | command-shape check and    | ``project.ecosystems`` aimed |
|           | its ``doctor`` row (ruling | at ``user`` lands in         |
|           | 13).                       | ``repo``, saying so. A floor |
|           |                            | of 101 refused with the      |
|           |                            | manifest's reason and asked  |
|           |                            | again. A ``test_one``        |
|           |                            | without ``{selector}``       |
|           |                            | refused at entry, and the    |
|           |                            | same written by hand loading |
|           |                            | and named by a ``doctor``    |
|           |                            | row that warns. ADR-016      |
|           |                            | increment 2's docs-offer     |
|           |                            | tests passing unchanged.     |
|           | **Built.**                 |                              |
+-----------+----------------------------+------------------------------+
| 3         | D7, D8:                    | ``configure lane`` on an     |
|           | ``invariant configure``,   | initialised project showing  |
|           | ``--questions``,           | the current lane with its    |
|           | ``--answers``, ``--set``,  | provenance and writing only  |
|           | ``--yes``, ``--level``, on | a changed one, into a        |
|           | ``configure`` and          | manifest holding only init's |
|           | ``init``.                  | comment (rewritten, the      |
|           |                            | comment put back) and        |
|           |                            | refused, printed by hand,    |
|           |                            | when the operator added one. |
|           |                            | The inherited value answered |
|           |                            | at a level that sets it      |
|           |                            | removing the key and saying  |
|           |                            | so. ``--questions --json``   |
|           |                            | answered back through        |
|           |                            | ``--answers`` writing what   |
|           |                            | the same answers typed       |
|           |                            | write. A refused ``--set``   |
|           |                            | exiting 2 with nothing       |
|           |                            | written. ``init --yes``      |
|           |                            | writing no ``enforcement``   |
|           |                            | block; ``init`` with no flag |
|           |                            | and no terminal unchanged.   |
|           | **Built**                  |                              |
|           | (:need:`DEC_ADR_017_I3`).  |                              |
+-----------+----------------------------+------------------------------+
| 4         | D3.3, D11: the advanced    | A store chosen under         |
|           | step, the review of where  | ``records`` and under        |
|           | each answer goes, the      | ``docs`` making one store. A |
|           | ``store`` step shared with | user-level                   |
|           | ``docs``,                  | ``questionnaire.core``       |
|           | ``questionnaire``          | without ``coverage``         |
|           | overrides at the levels;   | dropping that question, and  |
|           | D10's CI pre-fill where    | a store-level question added |
|           | ADR-015 increment 3 has    | over ``session.push`` asked  |
|           | landed.                    | and validated. A step        |
|           |                            | redefined at a level refused |
|           |                            | at load. ``--level store``   |
|           |                            | and ``store-repo`` writing   |
|           |                            | the store's own level and    |
|           |                            | this repository's block      |
|           |                            | respectively.                |
|           | **Built**                  |                              |
|           | (:need:`DEC_ADR_017_I4`;   |                              |
|           | D10's CI pre-fill waits    |                              |
|           | for ADR-015 increment 3).  |                              |
+-----------+----------------------------+------------------------------+

.. mermaid::

   graph TD
       CLI["cli: init, configure (NEW)"] --> DRIVE["cli/commands/configure: the configure plug-in, drives a run (NEW; ruling 14)"]
       DRIVE --> PROMPTS["cli/prompts: Prompter (unchanged)"]
       DRIVE --> ONB["cli/onboarding: the docs step (ADR-016 D4), store placement"]
       DRIVE --> Q["core/questionnaire: catalogue, defaults, provenance, checks, write plan (NEW)"]
       DRIVE --> WRITERS["core/stores, core/home: level writers, the comment rule"]
       ONB --> DOCS["domains/docs: assess, plan"]
       Q --> CAT[("data/questionnaire/catalogue.yaml (NEW)")]
       Q --> MANIFEST["core/manifest: levels, validate, provenance; questionnaire keys"]
       Q --> MACHINES["core/machines: lane choices"]
       Q --> ADAPTERS["adapters: detect, defaults"]
       AGENT["an agent, or the oracle page later"] -.->|"configure --questions --json, --answers"| CLI

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| The questions hard-coded in      | Ruling 1, 7: the catalogue is    |
| ``init``                         | data, changeable at the levels   |
|                                  | and renderable by any host.      |
+----------------------------------+----------------------------------+
| Writing every answer, defaults   | Ruling 4: a written default pins |
| included                         | the value and stops a user or    |
|                                  | store default from reaching the  |
|                                  | project.                         |
+----------------------------------+----------------------------------+
| Re-running the questionnaire     | Ruling 2: ``init --force`` keeps |
| through ``init`` on an existing  | its meaning; ``configure`` is    |
| manifest                         | the re-run.                      |
+----------------------------------+----------------------------------+
| Asking the level for every       | Ruling 3: once, with per-answer  |
| answer                           | overrides in the advanced step.  |
+----------------------------------+----------------------------------+
| Refusing an answer its level may | Ruling 3: it goes to the nearest |
| not hold                         | level that may, and says so.     |
+----------------------------------+----------------------------------+
| Running a command to check it    | Ruling 8: shape only; ``doctor`` |
|                                  | reports a failing command.       |
+----------------------------------+----------------------------------+
| Refusing a misshapen command at  | Ruling 13: it could stop an      |
| load                             | existing project's manifest      |
|                                  | loading; a warn-level ``doctor`` |
|                                  | row names it instead.            |
+----------------------------------+----------------------------------+
| A step defined at a level        | Ruling 11: a step runs code, and |
|                                  | a level is data.                 |
+----------------------------------+----------------------------------+
| A comment-preserving YAML        | It adds a dependency to a core   |
| library for the writes           | that is PyYAML only (pyproject), |
|                                  | for one writer; the comment rule |
|                                  | already exists and is proven.    |
|                                  | Ruling 9 covers the narrow case  |
|                                  | of init's own comment.           |
+----------------------------------+----------------------------------+
| An oracle or web rendering now   | Ruling 7: the JSON form is the   |
|                                  | seam, and no UI is in scope.     |
+----------------------------------+----------------------------------+

Consequences
------------

- A new adopter sees the floor, lane, profile and docs settings they will be
  held to, with where each comes from, before the first gate holds them.
- An interactive or scripted ``init`` that accepts everything writes a smaller
  manifest than a non-interactive one: no ``enforcement`` block, where today's
  path writes ``profile: standard``. Both resolve the same unless a user or
  store default sets a profile, which is the point of ruling 4. The
  non-interactive path still masks such a default, as it does today.
- ``configure`` makes the user level and the store writable without knowing
  their files, so ``doctor``'s ``user defaults`` row matters more: it is where a
  user-level answer shows up.
- ``init`` gains flags and ``configure`` is new, so the CLI parser test that
  walks every command and the agent-body parser test cover them.
- The catalogue is one more file to keep in step with the manifest: a
  question over a key the manifest drops fails at load (D11), and the suite
  checks the shipped catalogue the same way.

Open questions
--------------

None. Q1 to Q5 were ruled on 2026-11-08 (rulings 9 to 13).
