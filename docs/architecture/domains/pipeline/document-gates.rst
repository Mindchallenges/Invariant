The gates over the documents
============================

**Built (:need:`ADR-016 <DEC_ADR_016>` D3, increment 1).** ``docs.assessment`` reports the
assessment's gaps (required sections, unnamed source areas, relative links
to missing files) as ``doctor``'s ``docs assessment`` row. It fails on any gap,
listing them by check in its detail with ``invariant docs assess`` as the fix,
and is N/A when ``docs.assess.checks`` is empty. It warns in every profile and
no machine names it, so ``core/machines`` never injects it into a pipeline:
``doctor`` and ``invariant check docs.assessment`` are its only callers.
``core/rules.DOCTOR_ROW_RULES`` names it as a rule reached through a doctor
row whose level the rule's decides, the fourth route by which a graded rule
counts as reachable beside an event, a machine gate and an injection.

**Built (ADR-032 D6, increment 3;** :need:`DEC_ADR_032_I3`\ **).** The design
documents are proven ahead of the code at the boundary where the build
begins. Two halves, one reading of "structural":

- **The snapshot, at the advance that begins the build**
  (:need:`DEC_ADR_032_B169`). A lane names the states its build runs in with
  the ``build`` role (``bugfix``'s ``fixing``, ``spec-first``'s
  ``implementing``); a machine naming none, ``tdd`` among them, reads
  every state with neither the ``design`` nor the ``abandon`` role as one
  (``core/machines.build_states``). ``PipelineDomain.advance``, on the edge
  ``core/machines.begins_build`` names (into a build state from one that is
  not, the first such edge of the pipeline's history, so a retreat into the
  build takes none), asks ``core/rules.design_snapshot``
  once its gates have passed (or been forced), outside the record's lock, and
  appends the answer to ``evidence["design_snapshots"]`` in the save that
  writes the history row. The snapshot names each design document that
  differs from the merge base (path and content digest) and whether any
  structural source does. Design documents are the files under
  ``paths.docs`` and the ``.rst`` pages holding a directive of the decision
  role; in a store project, the store leg's docs as ``docs.updated`` counts
  them. It is the tree's, read by the engine, so no host hook is involved.
  The CLI prints it (``design_snapshot_notice``), and with no design
  document changed says a structural change will fail ``docs.ahead_of_code``
  at review.
- **The gate, entering review.** ``docs.ahead_of_code`` rides the entry of
  every ``review``-role state (``DOCS_FIRST_GATES``). It is N/A on a lane with
  no design state and on a pipeline whose build began with no snapshot
  recorded on an edge into a build state (one started before this was
  built); otherwise it judges the change as ``docs.updated`` does
  (``_structural_change``, the one function both call, over its changed set
  with the untracked files the snapshot reads added) and, for a structural
  change, passes on the first snapshot showing a design document changed,
  unless an earlier one showed source changed with none. A pipeline still
  in a design state, or one whose build has not begun, is judged on the
  live snapshot, the tree now: a lane that goes from design straight to
  review is judged on the snapshot that edge takes.
  It blocks in ``standard`` and ``strict`` and warns in ``loose``. Nothing written later mends it, so
  its fix lines say what does (:need:`DEC_ADR_044_I2`): write the design as it now stands, end the run,
  and start it again on the same branch, where the design is there before the build begins.

.. code:: json

   {
     "from": "reproducing", "to": "fixing", "step": 1,
     "leg": "repo", "answerable": true, "problem": null,
     "docs": [{"path": "docs/architecture/overview.rst", "digest": "3f1a9c0b7d2e"}],
     "source_changed": false
   }

.. mermaid::

   graph LR
       ADV["advance: the first edge into a build state"] --> SNAP["core/rules.design_snapshot"]
       SNAP --> DIFF["what differs from the merge base: dirty_paths, branch_files"]
       SNAP --> STORE["store project: _store_docs_counted on the store leg"]
       SNAP --> STRUCT["_structural_change: source changed?"]
       SNAP --> EV["evidence.design_snapshots, with the history row"]
       EV --> GATE["docs.ahead_of_code, entering review"]
       STRUCT --> GATE
       GATE --> V{"structural?"}
       V -- "no" --> CLEAN["clean"]
       V -- "yes" --> D{"a snapshot shows a design doc?"}
       D -- "yes" --> PASS["clean, naming them"]
       D -- "no" --> FAIL["fail: not changed before the build began"]

**Built (ADR-016 D6, increment 3).** ``docs.area_documented`` is the
incremental onboarding path's landing obligation. ``core/machines`` adds it to
the ``landing`` state's entry set, beside ``docs.updated``
(``DOCS_ONBOARDING_GATES``), only when ``docs.onboarding`` is ``incremental``, for
the reason ``sweep.fresh`` is injected only under a cadence: under any other
mode the rule is N/A, and a project that chose nothing lands exactly as
before. The mode is read from the manifest as it stands, never pinned at
``start``. Asked directly (``invariant check docs.area_documented``) under
another mode, the rule is N/A and names the mode.

Armed, it reads ``core/rules._changed_set`` and keeps the files ``docs.updated``
calls source: outside the docs, not prose, not ``non_source``, not test code an
adapter claims. Each is mapped to the most specific source area holding it
(``domains/docs.owning_area``, over the areas ``assess`` derives: ``areas.from``
and ``exclude`` honoured), and the live assessment of the session's tree (its
worktree, else the checkout in hand) says whether that area is named. Each
unnamed, touched area is owed: the verdict names its path and the doc to
write (``<docs location>/<area name>`` in the format's suffix) and offers
naming it in an existing doc instead. An area already named is never asked,
and a doc written in the same change settles it. No gap list is recorded:
the deterministic assessment is the record.

It is N/A in a ``docs``-lane pipeline (declared, as ``docs.diagrams_current``
reads it), when no source changed, when nothing changed, and when
``docs.assess.checks`` leaves out ``areas``. A file in no area is not asked. An
unestablished changed set fails as it does for ``docs.updated``, and so do
areas that cannot be derived when a touched file is left unplaced, because
an unanswerable question is not a negative answer. With ``records.docs: store`` it reads the store's docs, as the assessment does; reading each leg
from its own tree is ADR-014 increment 4. It warns in ``loose`` and
``standard`` and blocks in ``strict`` (ruling 1); ``enforcement.rules`` sets it
per project.

.. mermaid::

   graph LR
       LAND["landing entry (docs.onboarding: incremental)"] --> RULE["docs.area_documented"]
       RULE --> CS["_changed_set: source files"]
       RULE --> ASSESS["domains/docs.assess on the session's tree"]
       CS --> OWN["owning_area: file to source area"]
       ASSESS --> OWN
       OWN --> V{"area named?"}
       V -- "yes" --> OK["not asked"]
       V -- "no" --> OWED["owed: area and doc to write"]

**Built (:need:`ADR-018 <DEC_ADR_018>` D5, D6, D10, increment 3).** Two rules
join the landing state's entry set of every lane, after ``docs.updated`` and
``docs.diagrams_current`` (``DOCS_FIRST_GATES``): ``docs.builds_strict`` and
``docs.needs_traceable``. Neither runs a command. Both first decide whether
they apply:

- **N/A** while ``docs.needs.state`` is ``migrating`` and ``docs.format`` is not
  ``sphinx``, saying so (D10): a project still on Markdown docs is not built
  by a gate it has no environment for (invariant's own, until increment 7). N/A
  when nothing changed, and when the change touches neither a file under the
  docs project's source directory (in the session's tree) nor the ``docs.needs``
  block of the repository's manifest (compared as parsed YAML against the
  base; a base that cannot be read counts as a change). A migrating project
  with no docs project is N/A; an enforced one fails, naming
  ``docs.needs.srcdir``.
- **The doc leg** (ADR-014 D9, :need:`DEC_ADR_014_B123`). With
  ``records.docs: store`` the change is read on the store leg, as
  ``docs.diagrams_current`` reads it, and the source directory is the one in
  the store's main checkout, whichever tree is asked. An empty store leg is
  N/A, so a code-only session advances; a store doc under the source
  directory makes both gates apply.
- **Not established** (a failure, never N/A) when the changed set cannot be
  read, as for ``docs.updated``: in a store project, when the store leg
  cannot be read, naming why.

Where they apply, both read the record ``invariant docs build`` wrote for the
**digest of the source tree as it stands** (core/needs, ``tree_digest``),
under the project's state root, a store's docs project's included. None,
or only one for an older digest, fails, naming ``invariant docs build``.
``docs.builds_strict`` passes on a green record and otherwise names each
warning by file, line and type (``docs/backlog.rst:9 [docutils] ...``), twenty
at most, then the count. ``docs.needs_traceable`` needs a green record and
reads its ``needs.json``: every need's directive is declared in
``docs.needs.types`` and its id carries its type's prefix, every decision's
status is one of ``docs.needs.decision_statuses``, and every ``require_links``
rule holds, each violation named by need, file and line; an external need is
held to nothing, and a role with no needs is not a failure.

**Fixed (BUG_128, :need:`DEC_ADR_018_B128`).** Each problem carries the
setting that settles it: ``docs.needs.types`` (an undeclared directive, an id
without its type's prefix), ``docs.needs.decision_statuses`` (a decision's
status, or none) or ``docs.needs.require_links`` (a link rule). The message
counts the problems by setting; the detail names twenty taken in turn from
each kind (``core/needs.sample``), so a project with 141 status problems
still sees its five undeclared directives; and the fixes are one line per
kind present (``core/needs.advise``), naming the setting with what the needs
carry (each directive and its count, the statuses decisions carry, and what
the needs failing a rule link to instead, by role and link option), then
``invariant docs build`` after any change. A line offers both ways out, fixing the needs or
describing the project in the setting, and never picks: nothing derives a
setting from the needs or from ``conf.py``, so a hand-built project's real
problems stay named.

Both are ``warn`` in every profile. An enforced project's load raises both to
``block`` (manifest.md), so the same toy project warns while migrating on
``sphinx`` and blocks when enforced, and since increment 5 no level lowers
them again (ruling 19's floor, below).

**Built (:need:`ADR-018 <DEC_ADR_018>` D8, D9, D10, increment 5).** Four more
rules, none of which runs a command:

- **``docs.design_home``**, a pre-tool-use rule on the edit tools. A write to a
  refused home for design is refused, naming ``invariant docs decision new``
  and the docs project's pages: a path under ``docs.needs.refused_paths`` (null:
  ``docs/adr/**``, ``**/ADR-*.md``, ``**/adr-*.md``), or any Markdown file under
  ``paths.docs`` or ``<srcdir>/decisions/``. A user guide elsewhere, a report
  under ``paths.reports``, memory, and the generated files invariant declares
  (the checklist, the instruction files) are written freely.
- **``items.decisions_linked``**, at the hook on what an edit tool writes into
  ``items.path`` or ``items.closed_path``, in ``domains/workitem`` on what an
  ``invariant item`` write adds, and at the landing entry over the lines the
  session added to those stores. Every need id it names with a ``decision``,
  ``requirement``, ``ui`` or ``rule`` type's prefix must be held by the recorded
  build of the tree, or else by the last build recorded; with none recorded,
  it fails naming ``invariant docs build``.
- **``docs.decisions_recorded``**, at the landing entry: each entry of ``session decisions`` that is still a draft fails, naming ``docs decision new`` and
  ``session decisions resolve <n>``, and so does each declared id, or decision
  id the plan's deliverables or the session's commit messages cite, that the
  green record of the tree as it stands does not hold. N/A with no session
  and with nothing declared or cited.
- **``docs.increments_carried``**, at the landing entry (ADR-031 increment
  7, :need:`DEC_ADR_031_D20`): each decision record the session declares or
  whose page it changes, whose record need is ``accepted``, has every row of
  its ``Increments`` table carried: a queue entry in ``queued``, ``started``
  or ``done``, or an open backlog item, naming ``<record id>#<increment>`` in
  its ``increment``, or a run such as ``DEC_ADR_045#2-3``, which names each of
  them (:need:`DEC_ADR_031_D22`); or the row marked ``**Built**``; or marked
  ``**Dropped**`` citing a ruling. A row whose id is not an increment number
  (``Later``, ``Fast follow``) and that cites a ruling is ruled out of the
  record's scope, not an increment, and is owed to nothing
  (:need:`DEC_ADR_031_B177`). It fails naming each increment carried by
  nothing and ``queue add --increment``. N/A with no such record. It blocks
  in ``standard`` and ``strict`` and warns in ``loose``.
- **``docs.mandate_kept``**, at the landing entry: a change moving
  ``docs.needs.state`` in the repository's manifest from ``enforced`` at the
  session's base to anything else (an absent key is ``migrating``) fails, and
  passes only when the user forces the step, with their reason. Any other change
  passes, checked, rather than skipping: a block-level skip on every landing
  of every migrating project would be news that is not news. N/A only with no
  base or no manifest there to compare.

The first three warn in every profile and an enforced load raises them to
``block`` with the two build rules. ``docs.mandate_kept`` blocks in every
profile. Ruling 19's floor holds the five in an enforced project, and
``docs.mandate_kept`` in every project, at ``block``: a lower level is refused at
load (manifest.md), so the reasoned routes are the only ones left:
``invariant override`` at the hook, ``--force --reason`` at the landing, and
``standdown``. The same toy project migrating warns on each of them.

.. mermaid::

   graph LR
       EDIT["edit tool call"] --> HOME["docs.design_home: refused_paths, Markdown under paths.docs or decisions/"]
       EDIT --> LINK["items.decisions_linked: ids in what it writes to an items store"]
       ITEM["invariant item new, transition, residue"] --> LINK
       LINK --> HELD["held: the tree's recorded build, else the last one"]
       LAND2["landing entry, every lane"] --> LINK
       LAND2 --> REC2["docs.decisions_recorded: session decisions, plan and commit ids"]
       LAND2 --> KEPT["docs.mandate_kept: docs.needs.state at base vs tree"]
       LAND2 --> INC["docs.increments_carried: an accepted record's Increments rows"]
       INC -- "not built, dropped, ruled out, or named by an entry or open item" --> NOTQ["fail: queue add --increment"]
       REC2 --> GREEN["the green record of the tree as it stands"]
       REC2 -- "a draft" --> DRAFT["fail: docs decision new, session decisions resolve"]
       KEPT -- "enforced to anything else" --> FORCE["fail: put it back; else the user forces the step"]

.. mermaid::

   graph LR
       LAND["landing entry, every lane"] --> STRICT["docs.builds_strict"]
       LAND --> TRACE["docs.needs_traceable"]
       STRICT --> LEG["the doc leg: repository, or the store leg under records.docs: store"]
       TRACE --> LEG
       LEG -- "unreadable" --> UNEST["fail: not established"]
       LEG --> APPLY{"sphinx or enforced, and srcdir or docs.needs touched?"}
       APPLY -- "no" --> NA["N/A, saying why"]
       APPLY -- "yes" --> DIGEST["tree_digest of the srcdir: the session's tree, or the store's checkout"]
       DIGEST --> REC["record for the digest (invariant docs build)"]
       REC -- "none" --> OWED["fail: invariant docs build"]
       REC -- "red" --> RED["builds_strict: each file, line, type"]
       REC -- "green" --> JSON["needs_traceable: needs.json against types, links, statuses"]
       JSON -- "problems" --> ADVISE["counts and fix lines by setting: types, decision_statuses, require_links"]
