ADR-012: ``cochange``, registry form to Consequences
====================================================

``cochange``, registry form
---------------------------

"Is a changed file under ``applies_to`` listed in an open entry of a registry,
as the registry stands after this change?" Reading the registry *after* the
change makes it a co-change. The same change that fixes a file strikes it from
its entry, or marks the entry resolved, which clears the finding. That is the
downstream rule's own instruction ("update the registry in the same change").

+--------------+---------------------+----------+---------------------+
| Key          | Type                | Required | Validation          |
+==============+=====================+==========+=====================+
| ``kind``     | ``cochange``        | yes      |                     |
+--------------+---------------------+----------+---------------------+
| ``form``     | ``registry``        | yes      |                     |
+--------------+---------------------+----------+---------------------+
| ``registry`` | path string         | yes      | Project-relative,   |
|              |                     |          | inside the project, |
|              |                     |          | never a bare ``.``. |
|              |                     |          | The file must exist |
|              |                     |          | and validate, and   |
|              |                     |          | ``ruleset_valid``   |
|              |                     |          | reads it (DN-A9).   |
|              |                     |          | Its edits take the  |
|              |                     |          | ruleset lane (D10). |
+--------------+---------------------+----------+---------------------+
| ``outcomes`` | mapping, class to   | yes      | Non-empty. Each     |
|              | result              |          | value is            |
|              |                     |          | ``blocker`` or      |
|              |                     |          | ``warn``. Every     |
|              |                     |          | ``class`` an open   |
|              |                     |          | entry carries must  |
|              |                     |          | have an outcome. An |
|              |                     |          | entry with no       |
|              |                     |          | outcome is refused, |
|              |                     |          | never read as       |
|              |                     |          | passing.            |
+--------------+---------------------+----------+---------------------+
| ``fixes``    | mapping, class to   | no       | It is shown as the  |
|              | string              |          | finding's fix, for  |
|              |                     |          | example "scope a    |
|              |                     |          | refactor session;   |
|              |                     |          | do not rewrite the  |
|              |                     |          | family at commit".  |
|              |                     |          | Each key must also  |
|              |                     |          | be a key of         |
|              |                     |          | ``outcomes``.       |
+--------------+---------------------+----------+---------------------+

The registry file's format is owned by invariant (D2) and is versioned:

+----------------------+-------------------+----------+-------------------+
| Key                  | Type              | Required | Validation        |
+======================+===================+==========+===================+
| ``version``          | integer           | yes      | ``1``             |
+----------------------+-------------------+----------+-------------------+
| ``entries``          | list              | yes      | May be empty.     |
+----------------------+-------------------+----------+-------------------+
| ``entries[].id``     | string            | yes      | Unique, no        |
|                      |                   |          | whitespace.       |
+----------------------+-------------------+----------+-------------------+
| ``entries[].paths``  | list of path      | yes      | Non-empty,        |
|                      | strings           |          | project-relative  |
|                      |                   |          | paths, not globs. |
|                      |                   |          | A registry names  |
|                      |                   |          | files.            |
+----------------------+-------------------+----------+-------------------+
| ``entries[].status`` | string            | yes      | ``open`` or       |
|                      |                   |          | ``resolved``.     |
|                      |                   |          | Only ``open``     |
|                      |                   |          | entries produce   |
|                      |                   |          | findings.         |
+----------------------+-------------------+----------+-------------------+
| ``entries[].class``  | string            | yes      | Project-chosen,   |
|                      |                   |          | such as           |
|                      |                   |          | ``contained``. It |
|                      |                   |          | is mapped by the  |
|                      |                   |          | rule's            |
|                      |                   |          | ``outcomes``.     |
+----------------------+-------------------+----------+-------------------+
| ``entries[].note``   | string            | no       | Inert. It is      |
|                      |                   |          | rendered and read |
|                      |                   |          | by no gate.       |
+----------------------+-------------------+----------+-------------------+

.. code:: yaml

   # In the ruleset. Item 35.
   - id: quality.duplication-registry
     section: quality
     title: A touched file is not left in an open duplication entry
     statement: >
       A touched file listed in an open entry of the duplication registry is
       resolved in the same change, and struck from the entry.
     severity: blocker          # the ceiling; outcomes choose per class
     phases: [design, review, landing]
     applies_to: ["App/**/*.swift"]
     check:
       kind: cochange
       form: registry
       registry: docs/guidelines/duplication.yaml
       outcomes: {contained: blocker, scoped-refactor: blocker, advisory: warn}
       fixes:
         scoped-refactor: stop and scope a refactor session; do not rewrite the family at commit

.. code:: yaml

   # docs/guidelines/duplication.yaml
   version: 1
   entries:
     - id: DUP-07
       paths: [App/Storage/MediaStore.swift, App/Storage/ThumbnailStore.swift]
       status: open
       class: contained
       note: two copies of the suffix-normalising reader; adopt the shared one

An outcome may not exceed the rule's ``severity``. A ``blocker`` outcome under a
``warn`` rule is refused, so one value still gives a rule's ceiling. A
``scoped-refactor`` class maps to ``blocker`` with a fix that says to stop.
"Stop and ask" is a fix the finding states. It is not a separate engine
result (DN-A8).

``judgement``
-------------

"Does the change honour this rule?" It is answered by a cited verdict (D5).
These keys are what D5's validity checks read. There is no ``candidates``
hint in v1 (DN-A13), so a judgement check carries no regex of its own
outside a mechanical N/A condition.

+-------------------------+----------------+-----------------+---------------------------------+
| Key                     | Type           | Required        | Validation                      |
+=========================+================+=================+=================================+
| ``kind``                | ``judgement``  | yes             |                                 |
+-------------------------+----------------+-----------------+---------------------------------+
| ``evidence``            | string         | yes, no default | ``citation``, ``test``,         |
|                         |                |                 | ``either`` or ``both``. It sets |
|                         |                |                 | what a ``pass`` or ``fail``     |
|                         |                |                 | must rest on (D5, check 2). Its |
|                         |                |                 | absence is D3's refusal of "a   |
|                         |                |                 | judgement rule with no          |
|                         |                |                 | ``evidence`` declaration".      |
+-------------------------+----------------+-----------------+---------------------------------+
| ``scope``               | string         | yes, no default | ``diff`` (at least one cited    |
|                         |                |                 | range must meet a line the diff |
|                         |                |                 | adds or changes) or ``file`` (a |
|                         |                |                 | cited range may lie anywhere in |
|                         |                |                 | a touched file) (D5, check 3).  |
+-------------------------+----------------+-----------------+---------------------------------+
| ``not_applicable_when`` | list of        | no              | Absent or empty means ``na`` is |
|                         | conditions     |                 | not available, and the verdict  |
|                         |                |                 | must be ``pass`` or ``fail``    |
|                         |                |                 | (D5, check 5).                  |
+-------------------------+----------------+-----------------+---------------------------------+
| ``[].id``               | string         | yes             | Unique within the rule, with no |
|                         |                |                 | whitespace, because             |
|                         |                |                 | ``--na-condition`` takes it as  |
|                         |                |                 | one argument.                   |
+-------------------------+----------------+-----------------+---------------------------------+
| ``[].claim``            | string         | one of two      | A sentence the project wrote.   |
|                         |                |                 | The agent picks its id, and the |
|                         |                |                 | pick is recorded for audit and  |
|                         |                |                 | the harness.                    |
+-------------------------+----------------+-----------------+---------------------------------+
| ``[].mechanical``       | mapping        | one of two      | The engine answers it, and no   |
|                         |                |                 | verdict is asked for. Exactly   |
|                         |                |                 | one of:                         |
|                         |                |                 | ``no_added_match: {in, match}`` |
|                         |                |                 | (no line the diff adds in the   |
|                         |                |                 | rule's files matches; the regex |
|                         |                |                 | must compile), or               |
|                         |                |                 | ``no_executable_change: true``  |
|                         |                |                 | (no rule file's                 |
|                         |                |                 | ``executable_text`` changed).   |
+-------------------------+----------------+-----------------+---------------------------------+

.. code:: yaml

   # Item 13, the cardinality invariant.
   - id: data.single-open-library
     section: data
     title: Only one library is open at a time
     statement: >
       No code path holds two per-library database or blob-root handles at once.
       A switch closes the current library before it opens the next.
     severity: blocker
     phases: [design, review]
     applies_to: ["App/Storage/**/*.swift", "App/Library/**/*.swift"]
     check:
       kind: judgement
       evidence: both            # cite where it holds, and name the test that proves it
       scope: diff
       not_applicable_when:
         - id: no-handle-code
           mechanical:
             no_added_match: {in: code, match: '\b(openLibrary|DatabaseQueue|blobRoot)\b'}
         - id: read-only-path
           claim: The change only reads through an already-open library and opens nothing.

   # Item 5 while the syntax engine is deferred: the regex rule, written as cited judgement.
   - id: di.views-no-concrete-services
     section: di
     title: Views never touch concrete services or singletons
     statement: >
       A view never reaches a concrete service or a shared singleton. It takes
       what it needs through the injected dependency container.
     severity: blocker
     phases: [design, review]
     applies_to: ["App/UI/**/*.swift"]
     check:
       kind: judgement
       evidence: citation
       scope: diff
       not_applicable_when:
         - id: no-executable-change
           mechanical: {no_executable_change: true}

Changes this makes elsewhere in the record
------------------------------------------

- **D3, the validation list** gains these refusals, which A2 increment 2
  makes:

  - a ``boundary`` with neither or both of ``forbid`` and ``only``, or with an
    engine other than ``imports``;
  - a ``cochange`` with no ``form``, or a ``then`` naming zero or two shapes;
  - a template token outside the five;
  - a registry that is missing or does not validate, or an open class with
    no outcome;
  - a judgement with no ``evidence`` or no ``scope``;
  - a duplicate condition id, and a condition that is neither or both of
    ``claim`` and ``mechanical``.

- **D4, ``boundary``.** The table row and the kind's paragraph name both
  polarities. ``references`` returns each target with its line (above).
  ``ruleset_valid`` checks that a configured adapter offers ``imports`` from A3
  onward (DN-A14).
- **D4, ``cochange``.** The registry form's file format and its outcomes are
  the ones above (DN-A7, DN-A8).
- **D10.** A registry a ruleset names is already in the ruleset lane. This
  amendment makes "names" concrete: the ``registry`` key.
- **``core/guidelines``.** ``Check`` gains the fields of the three kinds, and
  ``VALIDATED_KINDS`` grows to all five.
- **The consumption table** below names what A3 and A4 take from this
  amendment.

Increments, and the order in which A1–A8 consume these decisions
----------------------------------------------------------------

+----------------------+----------------------------+------------------------+
| Deliverable          | Consumes                   | Can start when         |
+======================+============================+========================+
| A1 conformance       | D1, D11; the scenario      | A0 accepted. The       |
| harness              | fixtures use D3's format   | engine layer grows as  |
|                      | and location (rulings 1,   | A2–A4 land; the driven |
|                      | 2) and D5's schema (ruling | layer needs A4         |
|                      | 6); the driven layer's     |                        |
|                      | hosts (ruling 12)          |                        |
+----------------------+----------------------------+------------------------+
| A2 ruleset core      | D2, D3 (format, location,  | A0 accepted            |
|                      | validation, rendering,     |                        |
|                      | managed sections, drift,   |                        |
|                      | pin, the generated-file    |                        |
|                      | write class), D13's        |                        |
|                      | ``guidelines.ruleset``,    |                        |
|                      | ``checklist``,             |                        |
|                      | ``instruction_files``;     |                        |
|                      | rulings 1, 2, 4            |                        |
|                      | (``severity`` in the       |                        |
|                      | schema), 8 (managed-block  |                        |
|                      | content), 13; the          |                        |
|                      | check-kind amendment's     |                        |
|                      | schemas and the registry   |                        |
|                      | file (DN-A1 to DN-A12, and |                        |
|                      | DN-A14's schema half)      |                        |
+----------------------+----------------------------+------------------------+
| A3 mechanical        | D4 (engine, regex pattern, | A2                     |
| checkers             | import-graph boundary,     |                        |
|                      | cochange; where regex      |                        |
|                      | stops), D6 (baseline, pure |                        |
|                      | ratchet, stale-entry       |                        |
|                      | prune), D12's override by  |                        |
|                      | guideline id, D13's        |                        |
|                      | ``guidelines.baseline``;   |                        |
|                      | rulings 3, 4, 5, 7, 9, 13  |                        |
|                      | (``baseline --prune``);    |                        |
|                      | from the check-kind        |                        |
|                      | amendment, evaluating      |                        |
|                      | ``boundary`` in both       |                        |
|                      | polarities with            |                        |
|                      | ``references`` returning   |                        |
|                      | each target's line, the    |                        |
|                      | adapter-offers-``imports`` |                        |
|                      | check (DN-A1 to DN-A3,     |                        |
|                      | DN-A14), and evaluating    |                        |
|                      | both ``cochange`` forms    |                        |
|                      | against the registry as it |                        |
|                      | stands after the change    |                        |
|                      | (DN-A4 to DN-A9)           |                        |
+----------------------+----------------------------+------------------------+
| A4 verdict contract  | D5 (schema, validity,      | A3, because mechanical |
|                      | vagueness, staleness,      | findings share the     |
|                      | gate), the ruleset hash    | record shape           |
|                      | from D3; rulings 6, 7;     |                        |
|                      | from the check-kind        |                        |
|                      | amendment, the judgement   |                        |
|                      | keys a verdict is checked  |                        |
|                      | against (``evidence``,     |                        |
|                      | ``scope``, declared        |                        |
|                      | claims) and the engine's   |                        |
|                      | own answer to the          |                        |
|                      | mechanical N/A conditions  |                        |
|                      | (DN-A10 to DN-A12)         |                        |
+----------------------+----------------------------+------------------------+
| A5 phase-scoped      | D7, D13's ``injection``;   | after A4               |
| injection            | rulings 8, 9               |                        |
+----------------------+----------------------------+------------------------+
| A6 host-neutral      | D8, D13's                  | after A4; the agent    |
| agents and overlays  | ``agents.overlays``        | bodies switch to       |
|                      |                            | ``guidelines show``    |
|                      |                            | and                    |
|                      |                            | ``guidelines verdict`` |
+----------------------+----------------------------+------------------------+
| A7 capability tiers  | D1 item 2 (the             | after A4; the test can |
|                      | no-gate-reads-it test),    | land with A4           |
|                      | D9, D13's ``agents.tiers`` |                        |
|                      | and ``host.tier_map``;     |                        |
|                      | ruling 10                  |                        |
+----------------------+----------------------------+------------------------+
| A8 gated ruleset     | D10, D13's location rule;  | after A4               |
| edits                | rulings 1, 11              |                        |
+----------------------+----------------------------+------------------------+

This is the order IDEA_031 already records: A1 alongside the downstream
classification, then A2, A3, A4, with A5, A7 and A8 after A4 in any order, and
the downstream agent migration after A6. The downstream adoption (its ruleset,
baseline and overlays) is filed in that project's own backlog from a host
rooted there.

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| Pin a model per agent for        | Contrary to the user's standing  |
| determinism                      | goal. Determinism from a model   |
|                                  | is determinism nobody can        |
|                                  | verify, and it breaks the day    |
|                                  | the model changes.               |
+----------------------------------+----------------------------------+
| Keep the prose checklist as the  | A prose table has no schema to   |
| source and parse it              | validate, and the engine would   |
|                                  | be parsing a document format it  |
|                                  | does not own. Converting once is |
|                                  | cheaper than parsing forever.    |
+----------------------------------+----------------------------------+
| Put rule content in the manifest | Mixes the operator's enforcement |
|                                  | configuration with the project's |
|                                  | guidelines, and puts content     |
|                                  | under ``.claude/``, which is     |
|                                  | exempt from isolation by         |
|                                  | default.                         |
+----------------------------------+----------------------------------+
| One registry rule per guideline, | Makes the rule registry          |
| minted from the ruleset          | project-dynamic and multiplies   |
|                                  | ``rules list`` by every          |
|                                  | project's guideline count. A     |
|                                  | family gate with per-guideline   |
|                                  | severity, and an override that   |
|                                  | may name a guideline, keeps the  |
|                                  | registry fixed (ruling 4).       |
+----------------------------------+----------------------------------+
| A ``guidelines.boy_scout``       | The recommendation, overruled    |
| manifest switch, off by default  | (ruling 5). A switch is an       |
|                                  | engine mode that turns a file's  |
|                                  | old findings into blockers the   |
|                                  | moment it is edited, which       |
|                                  | punishes the edit rather than    |
|                                  | the violation and rewards        |
|                                  | leaving a file alone. The pure   |
|                                  | ratchet already guarantees       |
|                                  | nothing new gets in and every    |
|                                  | fix is pruned.                   |
+----------------------------------+----------------------------------+
| Always touch-means-own           | Stricter still: every project    |
|                                  | would owe a full clean-up of     |
|                                  | every file it edits, so a gate   |
|                                  | that strict is the one that gets |
|                                  | switched off on day one          |
|                                  | (Context). A project that wants  |
|                                  | it writes it as a cited          |
|                                  | judgement guideline.             |
+----------------------------------+----------------------------------+
| Accept a vague verdict and       | Puts invalid evidence on record  |
| record it as ``vague``, or with  | for a gate or the harness to     |
| a warning                        | filter later. Refusing at the    |
|                                  | door keeps evidence clean by     |
|                                  | construction (ruling 6).         |
+----------------------------------+----------------------------------+
| Deny a blocker pattern finding   | Blocks mid-edit on a state the   |
| at ``PreToolUse``                | edit may be about to fix, and a  |
|                                  | ``cochange`` cannot be judged    |
|                                  | before its second file. Advisory |
|                                  | at the edit, held at landing     |
|                                  | (ruling 9).                      |
+----------------------------------+----------------------------------+
| A default tier-to-model table    | Puts model ids back into shipped |
| shipped by each host adapter     | assets, which D1 item 3 forbids. |
|                                  | The operator's ``host.tier_map`` |
|                                  | is the only route (ruling 10).   |
+----------------------------------+----------------------------------+
| Render to stdout and let the     | The first makes fixing drift a   |
| agent write the files, or make   | model's act; the second exempts  |
| generated files declared stores  | generated files from isolation,  |
|                                  | so they land unreviewed. A third |
|                                  | write class keeps both           |
|                                  | reviewable (ruling 13).          |
+----------------------------------+----------------------------------+
| A syntax tree or symbol index in | An external tool per ecosystem   |
| v1                               | before any project has adopted.  |
|                                  | The rules needing them run as    |
|                                  | cited judgement until the        |
|                                  | engines ship (ruling 3).         |
+----------------------------------+----------------------------------+
| Let the engine judge whether a   | That is the engine judging       |
| verdict's prose is adequate      | prose, which is a model by       |
|                                  | another name, inside a gate.     |
|                                  | Adequacy is measured by the      |
|                                  | harness against known answers.   |
+----------------------------------+----------------------------------+
| Accept free-text N/A             | It is the uncited ``[N/A]`` the  |
|                                  | current checklist already        |
|                                  | produces. A declared condition   |
|                                  | is the smallest change that      |
|                                  | makes it auditable.              |
+----------------------------------+----------------------------------+
| Baseline by line number          | Every unrelated edit above a     |
|                                  | finding would make it "new".     |
+----------------------------------+----------------------------------+
| Inject the whole checklist into  | Recreates the static rulebook    |
| the instruction file             | ADR-001 retired.                 |
+----------------------------------+----------------------------------+
| Regex for every boundary         | Cannot see a Swift module's      |
|                                  | folder-to-type references; it    |
|                                  | would pass violations silently.  |
+----------------------------------+----------------------------------+
| A new methodology for ruleset    | The ``docs`` lane already        |
| edits                            | carries every gate a policy edit |
|                                  | needs. One rule is cheaper than  |
|                                  | one more machine to keep in step |
|                                  | (ruling 11).                     |
+----------------------------------+----------------------------------+
| Claude Code only, under several  | Host neutrality would be argued, |
| models                           | not tested. A scripted driver    |
|                                  | tests it today at no model cost  |
|                                  | (ruling 12).                     |
+----------------------------------+----------------------------------+

Consequences
------------

- A project with no ruleset sees no change. Every ``guidelines.*`` rule is N/A
  and nothing is injected or rendered.
- A project that adopts a ruleset gets its checklist and its managed
  instruction-file sections generated, drift reported, new mechanical findings
  held at the landing gate, and every judgement rule answered with a verdict
  the engine can check against the diff.
- The ratchet is always pure (ruling 5). Pre-existing findings never block,
  whether or not the change touches their file, and the baseline shrinks only
  as fixes prune it. A project that wants Boy-Scout ("touch means own") can
  express it as a cited judgement guideline in its own ruleset, for example
  a rule over its touched files whose verdict cites the baseline entries the
  change retired. It is not an engine mode. B1 counted the downstream
  project's Boy-Scout scope among the items the engine already owns; under a
  pure ratchet its touch-means-own half has no engine gate to point at, so
  that project's adoption decides whether to keep it as a judgement
  guideline.
- A review report stops being the only record. Verdicts and findings are
  pipeline evidence with citations and the ruleset hash, readable by an audit
  and by the harness.
- Judgement is still made by a model. The engine guarantees it was made, per
  rule, about real lines in the change, under the ruleset that was in force.
  It does not guarantee it was made well; the harness measures that, per model.
- The shipped agents change shape (host-neutral source, rendered per host, no
  model id), and edited agent copies in a consuming project become overlays.
  The first install after A6 reports each edited copy as drift with a fix.
- "The six state domains" becomes seven, and the overview, state model,
  manifest and CLI documents gain their sections as each increment lands, not
  in this record.
- Costs: a ruleset, a baseline and overlay files to maintain; a mask and a
  references question per ecosystem adapter; a driven conformance run that
  costs model time. A syntax tree and a symbol index are deferred, so until
  they land five pattern rules and the downstream boundary rules run as cited
  judgement rules.
