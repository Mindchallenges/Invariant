Ideas from IDEA_031
===================

.. idea:: invariant owns the format, lifecycle and enforcement of coding guidelines
   :id: IDEA_031
   :status: in_progress
   :priority: high
   :effort: XL
   :tier: 2
   :area: domains, adapters, hosts, manifest, docs/adr

   **The want.** invariant owns the format, the lifecycle and the enforcement of
   a project's coding guidelines, including the guideline parts of its
   ``CLAUDE.md``. The project keeps owning the content. Today a consuming project
   (Heap) carries its compliance rules as prose: a 36-rule list plus a
   Boy-Scout rule, enforced by hand-edited agent copies and by whichever model
   happens to read them. Nothing checks that a rule was applied, a verdict
   cannot be audited against the diff, and editing a rule is ungated.

   **Standing goal: invariant is model-agnostic.** Determinism comes from the
   engine (state machines, mechanical checks, schema-validated evidence), never
   from pinning a model. Gates judge evidence, not which model produced it. This
   extends :need:`ADR-001 <DEC_ADR_001>`
   (scripted state over prose rules) to the guidelines themselves, and
   :need:`ADR-003 <DEC_ADR_003>` (where an agent-role
   gate may sit) to per-rule verdicts.

   **Deliverables (the numbering carries the build order):**

   - **A0 — ADR (docs lane).** The guidelines domain and the model-agnostic
     contract: ruleset file format and location; three check kinds, pattern,
     boundary (import layering) and judgement; a verdict schema with
     citations; capability tiers as hints only; a host-neutral agent format.
   - **A1 — Conformance harness.** Fixed scenarios with known verdicts (a seeded
     violation, a missing test, a docs-first breach, a vague verdict), runnable
     through any host and model. The same verdict is expected on every run.
   - **A2 — Ruleset core.** Loader, ``doctor`` validation, a generated rst
     checklist and managed, marker-delimited ``CLAUDE.md`` sections, and a drift
     rule for a hand-edited generated file.
   - **A3 — Mechanical checkers.** Pattern and boundary checks per ecosystem
     adapter (regex first), with a baseline file and a ratchet modelled on the
     coverage ratchet and on :need:`IDEA_028 <IDEA_028>`.
   - **A4 — Verdict contract.** A per-rule verdict schema from the design and
     review agents; citations validated against the diff; the gate blocks on a
     missing or vague verdict; the ruleset's version hash recorded in evidence.
   - **A5 — Phase-scoped rule injection** through the host adapter.
   - **A6 — Host-neutral agent definitions** rendered per host adapter. Project
     overlays replace edited agent copies, and ``doctor`` reports drift.
     Background: :need:`BUG_051 <BUG_051>`, :need:`BUG_021 <BUG_021>`.
   - **A7 — Capability tiers in the manifest.** Model and host recorded in
     evidence for audit only, with a test that no gate reads them.
   - **A8 — Ruleset edits gated** through the docs lane, plus an ADR when the
     edit is large.

   **Heap adoption (pointer only).** B1 classify Heap's compliance rules (36 +
   Boy-Scout) into the three kinds; B2 Heap ruleset, generated checklist and
   managed ``CLAUDE.md``; B3 baseline, then warn to block; B4 library agents plus
   an overlay, retire or thin-wrap Heap's precommit and review-and-commit agents,
   keep testflight-publisher local; B5 the conformance suite against Heap with
   two or more models. The full B entries go in Heap's own backlog, filed from a
   host session rooted in Heap, not from here.

   **Order.** The :need:`BUG_040 <BUG_040>` fix (its ADR first) and A0 come first.
   Then A1 and B1 in parallel; A2, then A3, then A4. B2 and B3 after A2 and A3.
   B4 after A6. B5 last. A5, A7 and A8 anywhere after A4. Sequencing set by the
   user on 2026-10-26: :need:`IDEA_030 <IDEA_030>` is finished before any of this
   starts, and :need:`IDEA_032 <IDEA_032>` (scheduled sweep, T1) goes ahead of the
   BUG_040 fix and A0.

   **Acceptance:**

   - A project declares its rules in one ruleset file; ``doctor`` rejects a
     malformed ruleset, and a hand-edit to a generated checklist or a managed
     ``CLAUDE.md`` section is reported as drift.
   - A pattern or boundary violation added on top of the baseline blocks the
     gate; an existing violation recorded in the baseline does not, and fixing
     one shrinks the baseline for good.
   - A review that leaves a judgement rule without a verdict, or cites a line
     the diff does not contain, cannot leave review.
   - The conformance scenarios return the same verdicts across every run and
     across at least two models and hosts.
   - Nothing in a gate's outcome changes when only the recorded model or host
     changes.

   **Architecture sketch:**

   - A new guidelines domain beside the existing domains
     (:doc:`overview.md </architecture/overview>`, "Component responsibilities").
   - Pattern and boundary checkers under the ecosystem adapters, and agent
     rendering and rule injection under ``hosts/``.
   - Ruleset location, check levels and capability tiers in the manifest
     (:doc:`manifest.md </architecture/manifest>`).

   **Risks / open questions:**

   - Blocked by :need:`BUG_040 <BUG_040>`: a cross-repository host records no
     agent-ran evidence, so A4's verdict gate would wedge the same way in any
     consuming project driven from another root.
   - How strict "vague verdict" is, mechanically, without the engine itself
     judging prose. A0 has to settle it.
   - Boundary checks per ecosystem may outgrow regex quickly; A3 starts there and
     the ADR should say where it stops.
   - The size of the umbrella: each A item is likely its own track and may later
     be split into its own entry.

   **Why now / why this tier:**

   High value (every session in every consuming project goes through the
   guidelines; it turns prose rules into gated evidence), XL effort as a
   multi-phase programme with an ADR first. T2 Strategic by the user's call.

   **A0 landed** as :need:`ADR-012 <DEC_ADR_012>`
   in commit 7c5ed6d: all thirteen questions ruled, an always-pure ratchet with
   no Boy-Scout switch. A1 to A8 are unbuilt. The item stays ``proposed`` until its
   first build increment can cite a ruling commit for the ruled route to
   ``in_progress``.

   A1 increment 1 landed (dc48851): engine-layer conformance harness, three
   scenarios. A1 increments 2–6 are tracked here, not in a session.

   - Increment 2: after A2 (ruleset fixtures, malformed-ruleset scenario). The
     malformed-ruleset scenario landed with A2 increment 1; the fixtures for the
     kinds A2 increment 2 validates are still owed.
   - Increment 3: done, landed with A3: the seeded-pattern, missing-test,
     baselined, baseline-grown and fixed-not-pruned scenarios.
   - Increment 4: the scenarios are done, landed with A4 increment 7:
     vague-verdict, judgement-fail, judgement-fail-standard, stale-verdict and
     engine-answers. The model/host permutation test landed with A7 increment 4,
     which discharges this increment.
   - Increment 5: the scripted CLI driver plus ``invariant conformance run|show``,
     after A4.
   - Increment 6: Claude Code under two or more models, after A4 and A6.

   **A3 landed** on main on 2026-10-29 from session 864db3ee, in nine
   increments; the final commit is 3d41370. What landed:

   - lexical masks and a path-aware ``executable_text``, which fixed
     :need:`BUG_103 <BUG_103>`;
   - Python import references;
   - the ``guidelines.mechanical_clean`` gate over pattern, boundary and cochange;
   - the baseline file with ``guidelines baseline --record/--prune``;
   - ``guidelines.baseline_only_shrinks``;
   - override by guideline id;
   - an edit-time advisory at PostToolUse;
   - this repository's dogfood ruleset: two layering boundary rules, no
     baseline.

   A follow-up chore (303c85b) raised ``guidelines.mechanical_clean`` to block in
   this repository. A1 increment 3's conformance scenarios landed with A3.

   User rulings: all 17 A3 design recommendations accepted, recorded in
   :need:`ADR-012 <DEC_ADR_012>`'s
   as-built notes. The dogfood ruleset is two rules covering all four
   hand-written layering scans. No ``CLAUDE.md`` for now; revisit with A5.

   Known accepted gap: removing ``guidelines.baseline`` in one landing and
   re-adding a grown one in a later landing is admitted. A8's gated ruleset
   edits close it.

   Follow-ups filed, both unscheduled: :need:`BUG_104 <BUG_104>` (a
   whitespace-named file is invisible to the gates) and
   :need:`IDEA_038 <IDEA_038>` (a node lexer).

   Next: A4 (verdict contract), in design in session c181f22d.

   **A5 closed** in session 59bb4d65, in four increments: phase-scoped
   selection and ``guidelines show --phase`` (ed52faf), the turn layer
   (991fe2a), the edit layer and ``guidelines.injection.on_edit`` (145e6a5), and
   the always-layer warning with this closure (A5.4). All three layers of
   ADR-012 ruling 8 are built: the managed ``guidelines/index`` block, the turn
   index, and the statements an edit carries beside its findings. When a
   ruleset has ``always`` rules and no instruction file carries the block,
   ``doctor`` warns and ``guidelines.generated_current`` notes it, both naming
   ``invariant guidelines render --insert guidelines/index``.

   User rulings: the twelve A5 rulings (D1 to D12), recorded in
   :need:`ADR-012 <DEC_ADR_012>`
   under D7. Per D11 this repository still has no ``CLAUDE.md``, and its ruleset
   has no always rules; revisit when one is added. Subagents get only the edit
   layer until A6 renders the agents (D9).

   **A6 closed** in session 58e4b6c1, in five increments: one asset classifier
   and one install plan, with :need:`BUG_106 <BUG_106>` fixed (3b52b34, fd92bc6),
   the neutral agent format and the Claude Code renderer (662984b), overlays and
   the ``agents.*`` keys (e971cdf), the ``agents.rendered_current`` drift rule
   (aa418f2), and the agent bodies onto the engine with this closure (A6.5).
   The shipped agents are host-neutral sources rendered per host and amended by
   overlays rather than edited copies. ``feature-architect`` reads ``invariant guidelines show --phase design --touched`` before it plans, and
   ``compliance-reviewer`` answers the guidelines through ``guidelines show --phase review --touched``, ``check guidelines.mechanical_clean``, ``guidelines verdicts show`` and one ``guidelines verdict`` per owed rule, pasting the standings into
   its report. Both fall back to the checklist on the engine's no-ruleset line.
   A test parses every command a shipped body names.

   User rulings: the fourteen A6 rulings, recorded in
   :need:`ADR-012 <DEC_ADR_012>`
   under D8. Ruling 14 holds: no gate on the design read. Ruling 13's migration
   helper (draft an overlay from an edited copy) is to be filed as its own idea.

   A6 unblocks Heap B4 (the downstream library agents and their overlays) and
   A1 increment 6 (Claude Code under two or more models). This repository's own
   installed agents are reinstalled after the merge.

   **A7 closed** in session 5cb38a2f, in five increments: the tier vocabulary and
   the manifest keys (A7.1), the tier renderer and the classifier state (A7.2), the
   audit record (A7.3), the record's lock with BUG_107 (A7.3b), and the D1 test with
   this closure (A7.4). A tier is a hint
   in the agent source with ``agents.tiers`` as the override, and it becomes a model
   only through the operator's ``host.tier_map``, empty as shipped. Model and host are
   recorded in ``evidence.audit``, which ``RuleContext`` removes before any rule runs.

   The D1 test discharges A1 increment 4's owed test and meets the acceptance line
   that a gate's outcome does not change when only the recorded model or host does.
   It is a source scan plus replays over hostile records, four configurations and a
   consistent rename. It proves engine independence only. Whether models agree is
   the driven layer's question, A1 increments 5 and 6.

   The test found one real read: a malformed ``agents_run_how`` made ``record_agent_run``
   raise and lose the run, which moved both role gates at the landing. The user
   chose to fix the writer rather than narrow the test, so a field of the wrong shape
   reads as empty. The same fix went into ``agents_run``, ``docs_read``, ``test_runs``,
   ``verdicts``, ``guidelines_landings`` and ``acknowledged``, and ``stamp_verdict_agent``
   now skips a malformed list. ``apply_acknowledgements``, the one reader that had no
   net under it, now treats a malformed ``acknowledged`` as acknowledging nothing.

   User rulings: the fourteen A7 rulings, recorded in ADR-012 under D9. This
   repository's own manifest and ``tier_map`` stay empty, and its installed agents are
   reinstalled after the merge.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: A0 landed as ADR-012 (7c5ed6d) with the user's 13 rulings; the user approved building the plan
        forced: false
        ruling: the user, 2026-10-27 (ADR-012 rulings)
        evidence: 7c5ed6d78ad62ba791721b83abaa7e4f0b837566
      - from: accepted
        to: in_progress
        reason: 'First build increment landed: A1 increment 1 in dc48851'
        forced: false

.. idea:: Whole-suite and whole-scheme coverage move to a scheduled sweep
   :id: IDEA_032
   :status: done
   :priority: high
   :effort: L
   :tier: 1
   :area: core/rules, core/manifest, cli, domains/items

   **The want.** A project can move whole-suite and whole-scheme coverage evidence
   off the per-change path and onto a scheduled sweep, and the engine enforces the
   split rather than prose. A consuming project (Heap) ruled on 2026-10-26: a
   change never runs the whole test suite or whole-scheme coverage, in any case;
   the full suite plus coverage runs once a week; every new red or floor drop
   becomes a follow-up work item.

   **Why.** In that project ``coverage.meets_floor`` is block with
   ``coverage_scope: touched``, but its coverage command cannot be narrowed with
   ``-only-testing``, because a scoped run is only a lower bound: one file measured
   65% scoped against 97% whole-scheme (that project's own coverage-scope defect).
   So every change that touches shared code is forced into a whole-scheme run of
   45 minutes or more. ``test.all_pass`` is already warn there.
   ``methodology.gates.coverage_advisory_paths`` (:need:`IDEA_028 <IDEA_028>`) covers
   only new code under declared subtrees, so it cannot answer this.

   **Proposed shape.**

   1. **Scoped per-change evidence.** A change's test evidence comes from its
      affected suites. ``test.new_test_fails`` (RED-first) still blocks, unchanged.
   2. **Gates on a cadence.** The manifest can put ``coverage.meets_floor`` and
      ``test.all_pass`` on a schedule. Per change, ``coverage.meets_floor`` then
      reports the scoped figure as advisory, or is satisfied by a fresh sweep; it
      never blocks on a scoped lower bound. Once a cadence is configured, no
      per-change gate may require whole-suite or whole-scheme evidence, and
      manifest validation refuses a config that would.
   3. **Full-run detection.** The engine detects a session running the full suite
      or the whole-scheme coverage command on a change, and refuses or warns
      (level decided in design).
   4. **Sweep command** (name decided in design, e.g. ``invariant sweep run``): runs
      the full suite plus coverage, diffs against the last recorded sweep, and
      files each new red or floor drop through ``invariant item`` with the commit
      range since the last sweep. An item still broken from an earlier sweep is
      not filed twice.
   5. **Freshness rule.** When the last recorded sweep is older than the cadence
      (7 days) plus a grace margin, the engine warns. It does not block.
   6. **Manifest surface.** A cadence value; which gates move to the schedule; an
      optional path-glob allowlist that still owes a pre-merge full run (the
      consuming project has not ruled on it; default empty). This generalises
      ``coverage_advisory_paths`` rather than adding a parallel mechanism; whether
      that key is kept or retired is a design question.

   **v1 scope (user ruling 2026-10-26).** IN: cadence mode for
   ``coverage.meets_floor`` and ``test.all_pass`` (items 1 to 3 and 6), the sweep
   command with diff and auto-filing (4), the freshness rule (5). OUT, fast
   follow: automatic bisect of a new red to its commit; until then the commit
   range is always recorded on the filed item.

   **Acceptance:**

   - With a cadence configured, a change touching shared code lands on its
     scoped evidence alone; ``coverage.meets_floor`` shows the scoped figure as
     advisory and does not block, while a new test that does not fail first
     still blocks.
   - A manifest that configures a cadence and also leaves a per-change gate
     requiring whole-suite or whole-scheme evidence is refused at load, naming
     the gate.
   - A session that runs the full suite or whole-scheme coverage command on a
     change is refused or warned, by the configured level.
   - The sweep command, run twice across a commit range that introduces one
     failing test and one floor drop, files exactly two items, each carrying the
     commit range; a third run with both still broken files nothing new.
   - With the last sweep older than 7 days plus the grace margin, the engine
     warns on every per-change check and names the age; it never blocks for it.

   **Architecture sketch:**

   - Cadence and gate-scheduling rules in ``core/`` beside the existing coverage
     levers (:doc:`overview.md </architecture/overview>`, "Component
     responsibilities"); the per-file advisory/held split already used by
     ``coverage_advisory_paths`` is the seam to generalise.
   - A new sweep subcommand (:doc:`cli.md </architecture/cli>`) that files
     through the work-item domain.
   - Cadence, scheduled gates and the allowlist in the manifest schema
     (:doc:`manifest.md </architecture/manifest>`), with ``doctor`` naming an
     active cadence.
   - Sweep records stored as evidence so freshness and the diff have a baseline.

   **Related:**

   - :need:`IDEA_028 <IDEA_028>` (done) is generalised and superseded by this.
   - :need:`IDEA_031 <IDEA_031>` sibling: shares the A3 ratchet idiom; no dependency.
   - :need:`IDEA_011 <IDEA_011>` sibling coverage lever.
   - :need:`BUG_040 <BUG_040>` sibling, not a blocker.
   - Background on unsatisfiable coverage gates: :need:`BUG_026 <BUG_026>`,
     :need:`BUG_036 <BUG_036>`, :need:`BUG_039 <BUG_039>`, :need:`BUG_085 <BUG_085>`.

   **Order.** User ruling 2026-10-26: this idea comes first on this host, then
   :need:`BUG_040 <BUG_040>` together with :need:`IDEA_031 <IDEA_031>` A0.

   **Risks / open questions:**

   - Whether "this run is the whole suite" can be detected per ecosystem without
     false positives, and whether detection refuses or warns by default.
   - The grace margin's length.
   - Keep or retire ``coverage_advisory_paths`` once cadence mode lands.
   - Whether the pre-merge full-run allowlist is wanted at all (no ruling yet).
   - A flaky test in the sweep (e.g. :need:`BUG_081 <BUG_081>`) would be filed as a
     new red; dedup by test identity has to tolerate that.

   **Closing obligation.** When the engine part lands, record the landing commit
   in this entry and send a short note back to the Heap session named
   s-1-sync-foundations saying it has shipped.

   **Landed 2026-10-26.** v1 merged to main at ac73b18, in three increments:
   e417275 (cadence mode, manifest validation, held_paths, coverage_one and
   --selector, sweep.no_full_run), 8fbf143 (invariant sweep run|status|show,
   committed records under docs/sweeps, auto-filing with sweep_key and
   sweep_range) and ac73b18 (sweep.fresh, the advisory verdict naming the last
   sweep, agent guidance, docs). Design: ADR-010. Fast follow: automatic bisect.

   **Why now / why this tier:**

   High value: every change in the consuming project that touches shared code
   currently pays a 45-minute-plus whole-scheme run. L effort (cross-layer: rules,
   manifest, a new command, evidence store). T1 Ship next, priority high, by the
   user's call.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: null
        forced: false

.. idea:: swift_xcode records one scoped run over several selectors
   :id: IDEA_033
   :status: proposed
   :priority: high
   :effort: M
   :tier: 2

   Under a sweep cadence (IDEA_032, ADR-010) a change records its evidence
   scoped — ``invariant pipeline test --selector <affected tests>`` and ``invariant pipeline coverage --selector <affected tests>`` — and the compliance reviewer
   is told never to use the bare forms. A Swift project on the shipped
   ``swift_xcode`` defaults cannot follow that guidance once the affected set is
   larger than one selector: ``swift_xcode`` deliberately does not override
   ``Adapter.join_selectors``, so ``joined_selectors`` refuses any second
   ``--selector`` before anything runs (``pipeline test``, ``pipeline coverage``, and
   the sweep's re-run). Running one selector per invocation is not a workaround:
   ``test.all_pass`` reads only the LAST run, so a red leg followed by a green one
   reads as green — the reason BUG_031 rejected it. What is left is the full
   suite, which is exactly what ``sweep.no_full_run`` exists to discourage. The
   proposal: let ``swift_xcode`` record ONE scoped run over several selectors,
   revisiting BUG_031's decision with a way to know the template's shape rather
   than guessing it.

   **Acceptance:**

   - On the shipped ``swift_xcode`` defaults, ``invariant pipeline test --selector A --selector B`` runs one ``xcodebuild`` invocation that executes the tests of
     both A and B, and records a single run whose ``selectors`` lists both.
   - The same holds for ``invariant pipeline coverage --selector A --selector B``
     through ``commands.coverage_one``.
   - A project whose ``test_one`` / ``coverage_one`` template has been rewritten in a
     shape the adapter cannot recognise still gets today's refusal naming every
     selector, having run and recorded nothing — never a silently wrong command.
   - No input yields a single ``-only-testing:`` flag whose value is a
     comma-joined selector set.
   - A failing selector in the set makes the one recorded run red, so
     ``test.all_pass`` fails.

   **Architecture sketch:**

   - ``adapters/swift_xcode`` — a ``join_selectors`` that renders the repeated
     ``-only-testing:`` form, guarded so it answers only when it can tell the
     template is the shape it renders for (e.g. the template is the shipped
     default, or the manifest declares how selectors join, such as a
     per-selector fragment the placeholder expands).
   - ``domains/pipeline`` — ``joined_selectors`` unchanged in contract (adapter
     answers or the caller refuses); the sweep's re-run benefits for free.
   - Manifest — only if the chosen guard is a declared join form; then a
     documented key in docs/architecture/manifest.md.

   **Risks / open questions:**

   - How the adapter knows the template's shape. BUG_031's objection stands: a
     rendering right for the default and wrong for a rewritten template is the
     same defect one layer along. Pick between "recognise the default" and "the
     project declares the join"; the second is more general, the first needs no
     config.
   - Zero-executed ambiguity: a set where one selector matches nothing still
     executes the others, so the run's total is not zero and the unmatched
     selector goes unnoticed. Decide whether a per-selector executed count is
     needed (the ``.xcresult`` bundle can attribute tests to targets/classes) or
     whether that is a follow-up.
   - BUG_038: a swift-testing selector can scrape as zero executed; a mixed set
     inherits that until BUG_038's counting half lands.
   - xcodebuild command-line length on a large affected set.

   **Why now / why this tier:**

   IDEA_032 shipped (ac73b18) and made scoped runs the per-change norm; Swift
   projects on the defaults are the one ecosystem that cannot follow it for a
   multi-selector change, so this is a medium-value item with a strong unlock.

   **Related.** :need:`BUG_031 <BUG_031>` (the decision revisited), :need:`IDEA_032 <IDEA_032>`
   (the guidance it unblocks), :need:`BUG_038 <BUG_038>` (zero-count ambiguity under
   swift-testing). Raised by a consuming Swift project wiring IDEA_032; its
   report of a comma-joined ``-only-testing:`` value did not reproduce from
   ``--selector`` alone (that spelling is unconfirmed).
