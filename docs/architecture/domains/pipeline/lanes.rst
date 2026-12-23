The pipeline and its lanes
==========================

.. comp:: The ``tdd`` pipeline machine
   :id: COMP_MACHINE_TDD
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/tdd.yaml``: the default lane: designing, red, green,
   refactor, reviewing and the landing. It names no ``build`` state: its
   build begins on the edge out of design, into ``red``
   (:need:`DEC_ADR_032_B169`). ``core/machines`` injects the docs-first
   gates into it, and ``build.passes`` and ``lint.clean`` at its landing (:need:`DEC_ADR_041_I1`,
   :need:`DEC_ADR_041_I2`).

.. comp:: The ``bugfix`` pipeline machine
   :id: COMP_MACHINE_BUGFIX
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/bugfix.yaml``: a bug's lane, triaging and reproducing to a
   proof (``reproduced`` is an outcome, ADR-006), then fixing, verifying and
   the landing. ``fixing`` carries the ``build`` role, so the design
   documents written while reproducing are ahead of the code
   (:need:`DEC_ADR_032_B169`). ``core/machines`` injects the docs-first
   gates into it, and ``build.passes`` and ``lint.clean`` at its landing (:need:`DEC_ADR_041_I1`,
   :need:`DEC_ADR_041_I2`).

.. comp:: The ``chore`` pipeline machine
   :id: COMP_MACHINE_CHORE
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/chore.yaml``: mechanical work with no design content (a
   rename, a formatter pass, a dependency bump): doing, reviewing and the
   landing. ``core/machines`` injects the docs-first gates into it, and
   ``build.passes`` and ``lint.clean`` at its landing (:need:`DEC_ADR_041_I1`,
   :need:`DEC_ADR_041_I2`).

.. comp:: The ``docs`` pipeline machine
   :id: COMP_MACHINE_DOCS
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/docs.yaml``: a docs-only change: drafting, reviewing and the
   landing. ``core/machines`` injects the docs-first gates into it.

.. comp:: The ``docs-project`` pipeline machine
   :id: COMP_MACHINE_DOCS_PROJECT
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/docs-project.yaml`` (:need:`ADR-015 <DEC_ADR_015>` D2,
   ruling 5; built in increment 2): a change to a documentation repository,
   one whose own content is a Sphinx project: drafting, reviewing and the
   landing, ``committed``, whose entry gates are ``test.all_pass`` (the
   ``sphinx`` adapter's strict link check and needs validation) and
   ``privacy.clean``. It owes no red test and no coverage, and the landing
   runs no ``commands.build`` (ruling 6): it writes in its design state and
   has no work state, so neither ``build.passes`` nor ``lint.clean`` is
   injected (:need:`DEC_ADR_041_I1`, :need:`DEC_ADR_041_I2`). ``reviewing`` is ungated and
   ``reviewing -> drafting`` is a retreat. ``core/machines`` injects the
   docs-first and agent gates into it by role, as into every lane.

.. comp:: The ``spec-first`` pipeline machine
   :id: COMP_MACHINE_SPEC_FIRST
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/spec-first.yaml``: design-heavy work whose specification is
   the deliverable: designing, specified, implementing, reviewing and the
   landing. ``implementing`` carries the ``build`` role, so the spec written
   in ``specified`` is ahead of the code (:need:`DEC_ADR_032_B169`).
   ``core/machines`` injects the docs-first gates into it, and
   ``build.passes`` and ``lint.clean`` at its landing (:need:`DEC_ADR_041_I1`,
   :need:`DEC_ADR_041_I2`).

.. comp:: The ``none`` pipeline machine
   :id: COMP_MACHINE_NONE
   :part_of: COMP_DOMAINS_PIPELINE

   ``data/machines/none.yaml``: the escape hatch, one state and no gates, so a
   project that disagrees with every shipped methodology still uses the session
   and work-item domains. ``core/machines`` injects the docs-first gates into
   it.

One task's progress through the configured methodology. Scoped to a session;
a session runs pipelines one at a time.

The methodology is **pinned to the pipeline at ``start``**: the record carries
the machine id, and every later operation — ``status``, ``gates``, ``advance``, and
the rules that read the record (``pipeline.complete``,
``session.work_would_be_stranded``) — resolves the machine from the record,
falling back to the manifest only for records that predate the pin. This is
what makes ``pipeline start --methodology <id>`` safe (the override used to
live only in the memory of the ``start`` call, wedging every later invocation —
AUD-02) and what makes the gate set un-swappable by a mid-pipeline edit to
``methodology.pipeline``, which is an isolation-exempt manifest line (AUD-03).
A pinned machine that can no longer be loaded fails the gates that need it
rather than skipping; the one permitted escape is ``pipeline start``, which
archives the unusable record rather than discarding it.

The guidelines ruleset is **pinned the same way** (ADR-012 D3, A2 increment
6). With ``guidelines.ruleset`` configured, ``start`` records ``ruleset`` on the
pipeline: ``{"path", "digest", "error"}``, read through ``core.rules.ruleset_pin``,
which is ``load_ruleset`` from the tree in hand, registries included. So the pin
is exactly what ``guidelines.ruleset_valid`` reads.

.. mermaid::

   sequenceDiagram
       participant C as CLI (pipeline start)
       participant P as pipeline
       participant R as rules
       participant G as core/guidelines
       C->>P: start(session, cwd)
       P->>R: ruleset_pin(context: manifest, session worktree or cwd)
       alt no guidelines.ruleset
           R-->>P: None: nothing pinned, the manifest keeps deciding
       else it loads
           R->>G: load(path, registered, root)
           G-->>R: Ruleset (digest of the ruleset's own bytes)
           R-->>P: {path, digest, error: null}
       else it does not load
           R-->>P: {path, digest: null, error: why} (DN-D)
       end
       P->>P: save the record; the pipeline starts either way

- **The digest is the ruleset's own**: the first twelve hex digits of the
  SHA-256 of its bytes, the hash every verdict will record (A4). A registry
  a ``cochange`` rule names is read with the ruleset, so a broken one makes the
  ruleset unloadable at start, but its bytes are not in the digest: a registry
  is read as it stands after the change.
- **An unloadable ruleset is recorded, not refused** (ruling DN-D). The
  pipeline starts, the record says why, and the landing refuses it through
  ``guidelines.ruleset_valid``, which reads the ruleset the change lands. A
  ruleset repaired inside the change therefore lands, which is how the
  ruleset lane (ADR-012 D10) lands a repair; the pin keeps the record that
  the pipeline started without one.
- **What the pin holds on.** The ``guidelines.*`` landing gates ride a pipeline
  that pinned a ruleset whatever the manifest says now, so clearing
  ``guidelines.ruleset`` (an isolation-exempt manifest line, like
  ``methodology.pipeline``) cannot drop them mid-pipeline. Their verdicts then
  say what they can see. The comparison of the pinned digest with the
  current one is A4's, for verdicts (DN-D, A4 DN-6 below). The pin governs
  every rule it holds and nothing repins: with the tree moved off it, a
  verdict on a rule the change edited is refused at submission and read as
  stale by ``guidelines.verdicts_complete``, while a rule the pin holds
  unchanged is still judged against the pin and a rule the pin lacks against
  the tree (:need:`DEC_ADR_012_B115`). The pinned rules are read where the
  pinned bytes are, the pin's path at the base, so the record holds no more
  than ``{"path", "digest", "error"}``.
- **Nothing pinned, nothing changes.** With no ruleset at start the field is
  null and the manifest decides, as before. A record written before the field
  existed loads with it null and is read the same way, so no record is
  migrated.

Shipped methodologies:

+----------------+--------------------------+------------------------------+
| id             | For                      | Shape                        |
+================+==========================+==============================+
| ``tdd``        | Default. Test-first      | designing → red → green →    |
|                | development              | refactor → reviewing →       |
|                |                          | committed                    |
+----------------+--------------------------+------------------------------+
| ``spec-first`` | Design-heavy work where  | designing → specified →      |
|                | the spec is the          | implementing → reviewing →   |
|                | deliverable              | committed                    |
+----------------+--------------------------+------------------------------+
| ``bugfix``     | Proving a reported       | triaging → reproducing →     |
|                | defect is real before    | fixing → verifying →         |
|                | fixing it                | committed, or reproducing →  |
|                |                          | reproduced                   |
|                |                          | (``red_phase: reproducing``) |
+----------------+--------------------------+------------------------------+
| ``chore``      | Mechanical work with no  | doing → reviewing →          |
|                | design content           | committed                    |
+----------------+--------------------------+------------------------------+
| ``docs``       | Prose, records, backlog  | drafting → reviewing →       |
|                | entries — nothing to     | committed                    |
|                | test or diagram          |                              |
+----------------+--------------------------+------------------------------+
| ``docs-``      | A documentation          | drafting → reviewing →       |
| ``project``    | repository's change,     | committed, landing on        |
|                | landing on its strict    | ``test.all_pass`` and        |
|                | test with no build step  | ``privacy.clean``            |
|                | (ADR-015 D2)             |                              |
+----------------+--------------------------+------------------------------+
| ``none``       | Escape hatch — a single  | working                      |
|                | state, no gates          |                              |
+----------------+--------------------------+------------------------------+

``docs-first`` is not in this list because it is not a methodology (D12). It is a
pair of gates the engine injects into whichever methodology is configured:
``docs.read_architecture`` leaving the design state, ``docs.updated`` entering the
landing state (with ``docs.diagrams_current``, and ADR-018's
``docs.builds_strict``, ``docs.needs_traceable``, ``docs.decisions_recorded``,
``items.decisions_linked`` and ``docs.mandate_kept`` beside it), and, since
ADR-032 increment 3, ``docs.ahead_of_code`` entering the review state, judged
on the design snapshot taken where the build begins (below). A methodology cannot opt out of it; a project can only retune
the gates' level, and even that is discouraged.

A note on ``docs``, because the reasoning generalises. A documentation-only
change run through ``tdd`` blocks on three gates it cannot satisfy in principle —
no implementation means no test could have failed first, no code means nothing
to measure, and a change adding no component cannot honestly update a diagram —
and none can be acknowledged, because they block. ``advance --force`` was the
only route, and a tool that teaches ``--force`` as routine has spent the thing it
exists for.

Applicability is **declared, not inferred**. A caller choosing a methodology is
making a claim that can be wrong and can be reviewed; a rule reading the diff's
file extensions would be guessing, and would guess wrong on the change that adds
a doc and a schema together. Privacy still blocks and the docs are still read
and updated — only the diagram gate steps aside, and only for a pipeline that
has declared there is no structure to draw.

A proof is an outcome: ``bugfix``'s ``reproduced``
--------------------------------------------------

.. mermaid::

   stateDiagram-v2
       [*] --> triaging
       triaging --> reproducing
       reproducing --> fixing: test.new_test_fails
       reproducing --> reproduced: test.new_test_fails, privacy.clean
       reproducing --> not_reproducible
       fixing --> verifying: test.all_pass
       verifying --> committed: landing gates
       verifying --> fixing
       reproduced --> [*]
       not_reproducible --> [*]
       committed --> [*]

(``abandoned`` is reachable from every non-terminal state and omitted.)

``reproducing`` has stopping authority, and the ``bug-reproducer`` role uses it:
it proves the bug, commits the red test wrapped in a strict expected-failure
marker, and never fixes. Until BUG_066 the only terminals reachable from there
without fixing were ``not_reproducible`` and ``abandoned`` — both false about a
proof that fired — so ``pipeline.complete`` refused the session and its proof
could not reach the base branch until its fix did. ``reproduced`` is that
outcome: terminal, reached from ``reproducing`` only, priced at the recorded
red run and a clean privacy scan. It deliberately does not carry the
``landing`` role, whose docs and agent gates ask for a diagram a test-only
commit cannot honestly change and for a design and review this outcome does
not claim (ADR-006 D2). The fixer starts a fresh pipeline later and records
red against the proof, which is then on the base branch (D3).

The proof also has to read as red. A strict expected failure that fails exits
clean, so on exit status alone the reproducer's run recorded as a pass. The
recorder behind ``pipeline test`` now reads it as a counted failure — in the
machine's ``red_phase`` only, for a run that named a ``--selector``, when the
adapter confirms every expected-failure marker in the selected files is
strict. The record keeps its real ``exit_code`` and says ``read_as_red: true``.
Every other phase records the exit status, because in a green run a strict
expected failure still failing is the tripwire holding, not a failure. Only
the Python adapter can confirm strictness, from a literal ``strict=True`` in the
source, since pytest's output prints strict and non-strict expected failures
identically; the other adapters answer "cannot tell", and in those ecosystems
the red run is recorded with the wrapper off (ADR-006 D4–D6).
