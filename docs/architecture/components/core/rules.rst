``core/rules``
==============

.. comp:: ``core/rules``
   :id: COMP_CORE_RULES
   :part_of: SUB_ENGINE

   **Owns:** The rule registry: each rule is an id, a bound host event, an evaluation
   function, and a level; the guidelines render plan (``plan_render``,
   ``RenderRefused``), because ``guidelines.generated_current`` asks what
   ``guidelines render`` would write, and the one reading of
   ``guidelines.injection.oversight`` it and the verdict submission share
   (``oversight_lines``, ``oversight_on_submit``, :need:`DEC_ADR_040_D2`),
   which carries the judged sentence only where a judge role is configured
   (``judge_configured``, the one reading of ``agents.roles.judge`` it and
   ``agents.judge_agent_ran`` share, :need:`DEC_ADR_040_I2`); the role gates
   (``GATED_ROLES``: ``agents.design_agent_ran``,
   ``agents.review_agent_ran`` and ``agents.judge_agent_ran``, the last N/A
   where no judge is configured or no guidelines ruleset is,
   :need:`DEC_ADR_040_D6`);
   what a pipeline pins of the ruleset at
   ``start`` (``ruleset_pin``), read as ``ruleset_valid`` reads it; every read
   ``guidelines.mechanical_clean`` needs (the changed files from the tree in
   hand, their bytes, the adapters' masks, references and executable text, and
   the change's history from ``git``), handed to ``core/findings`` as
   callables; what the ruleset's load is handed besides the registered ids
   and the offered engines: the adapters' source globs and a callable listing
   the tree's files, which the plugins map's derived rules read
   (:need:`DEC_ADR_033_I2`), and the same listing handed to ``core/findings``
   for the ``exists`` kind, with ``--prune`` keeping a baseline entry at a
   folder that still exists (:need:`DEC_ADR_033_I3`); the verdict plan (``plan_verdicts``, ``VerdictPlan``,
   ``VerdictRefused``, A4 increment 1), every read D5's checks need gathered as
   ``core/verdicts``' ``Facts``, nothing recorded;
   ``guidelines.verdicts_complete`` (A4 increment 3), which reads the same
   ``Facts`` and asks ``core/verdicts`` how each owed judgement rule stands,
   through ``read_standings`` and ``standings_verdict``, the one read
   ``guidelines verdicts show`` prints too (``StandingsRead``,
   ``StandingsRefused``, A4 increment 4); reading the ratchet baseline in full
   or failing (``load_baseline``), what ``guidelines baseline`` would write
   (``plan_baseline``, ``BaselineRefused``), and ``doctor``'s summary of it
   (``baseline_summary``); the always-layer warning (ADR-012 A5.4, the A5
   ruling D12): when the ruleset has ``always`` rules and no instruction file's
   ``guidelines/index`` block carries them, ``doctor``'s row
   (``always_layer_summary``) and the note ``guidelines.generated_current``
   adds, both read from the render plan, whose instruction files are the
   manifest's or the host default the context carries;
   ``guidelines.baseline_only_shrinks``' reads of the base branch at the merge
   base (its manifest's two ``guidelines`` paths, its baseline in full or
   failing, its ruleset with registries read there) and the admission of growth
   DN-6 allows; the edit-time advisory (``edit_advisory``, ADR-012 A3.8), a
   projection of ``guidelines.mechanical_clean``'s pattern and boundary
   findings over one edited file with the ratchet applied, silent without a
   ruleset and never raising; the edit layer's statements (``edit_guidelines``,
   ADR-012 A5.3), the judgement rules the current state's phases select for one
   edited file through ``core/guidelines.select``, silent without a ruleset or
   with ``guidelines.injection.on_edit`` false, and never raising; the file
   scope guideline selection reads (``touched_paths``, ADR-012 A5.1), the
   session's declared plus changed files project-relative, through
   ``_changed_set``, and in a store project the store paths changed since the
   store leg's ``started_at_sha``, committed or not, spelled store-relative
   (``_store_since_start``; without the sha, the spans' paths and the
   uncommitted changes; unreadable, no file filter; :need:`DEC_ADR_014_B142`); the library agents' currency (``agents_currency``,
   ``AgentCopy``, ADR-012 A6.4), the one judgement ``agents.rendered_current``
   and the host's ``library agents current`` row give, over a host install plan
   handed in as a callable (``RuleContext.host_agent_plan``); the
   forbidden-model check (:need:`DEC_ADR_030_D3`, :need:`DEC_ADR_030_D4`):
   ``RuleContext.forbidden_agents``, compared by ``core/modelline.forbidden_entry``,
   derived from the audit record before ``_without_audit`` removes it,
   against ``RuleContext.forbidden_models``, the list the CLI hands in; the
   role gates and ``test.new_test_fails`` fail on it, and ``evaluate``
   delivers that failure at ``block`` whatever the gate's configured level,
   through the verdict's ``floor`` (``_delivered_level``,
   :need:`DEC_ADR_030_D5`);
   the store's docs
   lock at a tool call (ADR-014 D5, increment 4b): ``store.docs_lock_held``,
   which refuses a Read or an edit of a store policy path whose unit the
   session does not hold, and ``docs.read_architecture`` counting, for docs
   kept in a store, only the reads whose ``docs_read`` row names a lease one of
   the session's spans ran under; ``docs_roots`` naming the store's main
   checkout for such docs; the changed set per leg (ADR-014 D9, increment
   4c-1, :need:`DEC_ADR_014_I4C1`): ``_changed_set(ctx, leg)``, the
   repository leg by default and the store leg (``_store_leg``) the commits
   inside the session's docs-lock spans, each kept to its unit through
   ``doclock.in_unit``, plus a held unit's uncommitted paths;
   ``docs.updated`` counting a store doc only when committed under a span
   whose lease and unit a ``docs_read`` row names, or new in that span;
   ``docs.diagrams_current`` reading the doc leg; the privacy review boundary
   scanning the store leg from the store's main checkout; and
   ``store.docs_lock_released``, the design state's exit gate in a store
   project, failing while the session's lease holds or waits for a unit;
   ``config.rulings_by_user`` (ADR-021 D7, increment 3), the ``pre-tool-use``
   rule refusing an edit tool call whose result adds or changes an
   ``enforcement.rulings`` entry in a file a config level is read from,
   asked of ``core/rulings``, and, since ADR-032 increment 2, a ``ruled``
   entry in the configured guidelines ruleset or the catalogue it names
   (``changed_ruled``), and, since ADR-037 increment 2
   (:need:`DEC_ADR_037_I2`), any change to the user config's ``signing``
   block (``changed_signing``) and every edit of the signed-ruling log
   beside the ruleset; ``guidelines.user_rules_ruled``, the ruleset
   compared with the base branch's copy read where the shrink gate reads
   the baseline's, asking ``core/guidelines.unruled_changes``, the plugins
   block included (:need:`DEC_ADR_033_I5`), and re-verifying each signed
   ruling the change adds (``core/guidelines.rulings_in``): its record in
   the log (``core/signingstore``'s ``RulingLog.records``), verified with
   the signer's key from the user config (``core/signing.verify_record``,
   ``core/home.signers_of``) and bound to the ruling
   (``core/guidelines.plan_holds_ruling``), :need:`DEC_ADR_037_I2`; the base branch's SDK version
   handed to ``core/findings`` as the ``SdkBase`` callable beside
   ``Fitness``, read the same way and only when ``plugins.sdk-semver``'s
   compat run is red; and
   ``guidelines.blocking_verdicts``, ``read_standings``' blocker standings
   judged at block (``blocking_verdict``), and since ADR-040 increment 4 a
   rule whose standing ``holds_any_severity`` (the user's overturn), its
   fix the standing's own ``fix`` (:need:`DEC_ADR_040_I4`); why a guideline
   takes no override (``guideline_override_refusal``, the one refusal), a
   verdict the user overturned on a rule the project owns included, the
   overturn standing on a rule over the session's pipelines
   (``user_overturn``, ``RuleContext.earlier_pipelines``), the digest of a
   session's change it is told by (``session_change``) and the held grants
   given over it (``grants_over_overturn``), :need:`DEC_ADR_040_B203`; the session's
   own landing (:need:`DEC_ADR_046_D17`, :need:`DEC_ADR_046_I6`): ``session.tested_as_landed``,
   whether what came in from the base branch was tested and its documents built over
   the tree that lands, with the line to run, and ``guidelines.blocking_verdicts``
   asked there, with what the pipeline's own landing was passed on
   (``passed_at_landing``); tasks side by side (:need:`DEC_ADR_046_D13`, :need:`DEC_ADR_046_D14`,
   :need:`DEC_ADR_046_D22`, :need:`DEC_ADR_046_I7`), three rules over
   ``core/sharing``'s record that apply only while a batch is on:
   ``session.shared_file_asked``, an edit of a file another task holds, at the tool
   call; ``session.patches_settled``, what still holds a landing; and
   ``session.parts_declared``, a worktree for a task that has not said its files; ``plugins.removal_proven``
   (:need:`DEC_ADR_033_I4`), the removal runs a change owes
   (``core/guidelines.removal_owed`` over the changed set, the edited build
   profiles read against the base branch's ruleset where
   ``guidelines.user_rules_ruled`` reads it) each answered by
   ``core/findings.fitness_answer`` over the pipeline's ``test_runs``,
   ``removal_matrix`` (the matrix the sweep runs, the ruleset loaded from
   the checkout in hand), and the stale-matrix half of ``sweep.fresh``;
   the target matrix's halves of ``sweep.fresh`` (:need:`DEC_ADR_041_I3`):
   a last sweep with no ``builds`` where ``targets`` is declared, and each
   leg ``core/sweep.owed_legs`` finds owed past ``cadence_days +
   grace_days``, all joined into the one warning;
   ``build.passes`` (:need:`DEC_ADR_041_I1`), N/A when no build is armed
   (``core/builds.arming``) or when every touched path is outside the
   project's code (under a path a record key of the manifest holds, or in
   the docs project), else each armed ecosystem's latest build over the tree
   in hand answered by ``core/builds.build_answer``, and, scheduled on a
   sweep cadence, N/A naming the cadence and the last sweep unless the
   change touches ``held_paths`` (:need:`DEC_ADR_041_I3`); ``lint.clean``
   (:need:`DEC_ADR_041_I2`), N/A by the same code (``_code_change``), else
   each armed ecosystem's latest lint run over the tree in hand answered by
   ``core/lints.lint_answer`` against the files the change touches;
   whether a guideline is
   ``owner: user`` for ``invariant override`` (``user_owned_guideline``),
   :need:`DEC_ADR_032_I2`;
   the guidelines' two trees (ADR-014 D9, increment 4c-2,
   :need:`DEC_ADR_014_I4C2`): the policy tree a ruleset, baseline, checklist
   and registry are read from and rendered into (``guidelines_tree``,
   ``policy_relpath``; the store's main checkout under
   ``records.guidelines: store``) and the change tree a guideline is
   evaluated over (``change_tree``), and the shrink gate's base read where
   the project's level lives (``_base_trees``, ``_store_base``); a project's
   own steps as rules (ADR-021 D3, increment 1): ``step_spec``, the rule a
   declared step is, built from the manifest at each lookup and never added
   to the registry, which ``evaluate``, ``rule_spec`` and ``rules_for`` (what
   ``rules list`` and ``check`` read) consult; its verdict reads the latest
   run recorded over the tree the step judges, and runs nothing; an
   after-merge step's verdict is the hold on a merged session
   (``_after_merge_verdict``, ADR-021 D5, increment 2), judged at the
   session's merged commit, read from the step's record when the branch is
   gone and held, fail closed, when neither says it
   (:need:`DEC_ADR_021_B144`); ``privacy.clean``'s reading of a ``git commit``
   message (``_extract_commit_message``): every source git writes it from,
   each ``-m`` joined as git joins them, read, or the commit refused where
   the message cannot be read or git itself refuses the combination
   (:need:`DEC_ADR_024_D4`); docs-first ahead of the code
   (:need:`DEC_ADR_032_I3`): ``_structural_change``, the one reading of a
   structural change that ``docs.updated``, ``docs.area_documented`` and
   ``docs.ahead_of_code`` share; ``_store_docs_counted``, which store docs
   ``docs.updated`` counts, shared with the snapshot; ``design_snapshot``,
   the design documents differing from the merge base (paths and digests,
   the store leg in a store project) and whether structural source does,
   read for ``domains/pipeline`` to record; ``design_snapshot_notice``, the
   lines the advance that begins the build prints; and ``docs.ahead_of_code``,
   judging a structural change against the snapshots recorded where the
   build began (:need:`DEC_ADR_032_B169`);
   ``docs.plan_current`` (:need:`DEC_ADR_032_I6`), the plan page's queue
   part judged against the queue record's digest through
   ``core/queue.page_standing``, bound to no event and injected into no
   pipeline, reached through ``doctor``'s ``plan page`` row
   (``DOCTOR_ROW_RULES``)

   Since ADR-031 increment 7 (BUG_172): ``session.brief_accounted``
   (:need:`DEC_ADR_031_D17`), on the session machine's ``reviewed`` entry,
   asking the queue whether a started entry names the session and whether its
   ``brief`` holds; ``docs.increments_carried`` (:need:`DEC_ADR_031_D20`), on
   the landing entry, reading each accepted record the session declares or
   changes through ``core/docformat.rst_increments`` and the queue and backlog
   through ``core/queue`` and ``core/items``; a row ``rst_increments`` reads
   as ruled out of scope is owed to nothing (:need:`DEC_ADR_031_B177`).

   Since BUG_202 (:need:`DEC_ADR_042_D13`): ``session.no_machine_wide_kill``,
   the ``pre-tool-use`` rule that refuses a shell command ``core/kills`` reads
   as signalling processes by name or command line, and words what it would
   have reached and the way to one's own processes by recorded pid.

   Since ADR-046 increment 5 (:need:`DEC_ADR_046_D18`,
   :need:`DEC_ADR_046_I5`): ``session.heavy_run_in_turn``, the
   ``pre-tool-use`` rule that refuses a shell call ``core/heavycommands``
   reads as starting the project's own test, coverage or build command. It
   gathers those commands from the manifest, for each ecosystem whose adapter
   says its runs use every core, and names the two ways that wait their turn:
   the ``pipeline`` command that records such a run, where there is one to
   record it, and ``pipeline run``. ``full_run_in`` is public, since
   ``pipeline run`` asks ``sweep.no_full_run`` about its command as well.

   Since ADR-037 increment 5 (:need:`DEC_ADR_037_D16`): the turn index
   reads the pinned rules when the tree moved off the pin and asks
   ``core/verdicts.refused_on_pin``, so the hook names the rules a verdict
   is refused on exactly as P1 refuses them; ``VerdictPlan`` carries the
   tree's digest and its ``pin_judgements``.

   With several ecosystems declared, ``test.all_pass`` and
   ``coverage.meets_floor`` ask the one that owns each touched file
   (``touched_sources``, over ``core/suites`` and ``Adapter.owns_path``), and
   ``sweep.fresh`` names one the last sweep did not run
   (:need:`DEC_ADR_045_I3`). ``questions.filed`` and ``questions.settled`` keep
   an agent to a filed question (:need:`DEC_ADR_045_I8`), the first from
   ``question_tool``, the host's own tool and whether the user is reached with a filed
   question another way (:need:`DEC_ADR_045_B236`). A call that asks what the task filed
   passes, while it is open and Oracle can close the dialog
   (:need:`DEC_ADR_045_B236B`); these facts are the tool's,
   which the CLI hands in; ``session.no_window_close`` keeps an agent from closing
   an open session's window (:need:`DEC_ADR_045_I7`).

   ``config.changes_signed`` (:need:`DEC_ADR_045_I17`), last on the session
   machine's ``merged`` entry and ``block`` in every profile, is a thin function
   here: it finds the commits the change is compared with, hands them over as a
   ``Landing`` and gives back the ``Answer`` of ``core/settings_landing`` as its
   verdict. ``config.rulings_by_user`` asks ``core/settings_edit`` the same way
   about a text an edit would leave. Two facts come from outside in
   ``RuleContext`` and are passed on: ``setting_facts``, what models and lists are
   compared by, and ``mac_settings``, what is looser in the user's own file than
   they allowed.

   What every rule declares (:need:`DEC_ADR_044_I2`): ``title``, what must hold in plain words,
   and ``returns``, whether what it lets through comes back. ``rule`` does not take one without.
   ``check_override_refusal`` says which of them no one-time pass goes over. ``RULING_GATES`` are the
   gates a ruling on a house rule or a plug-in settles.

   What stops a guideline gate, as data (:need:`DEC_ADR_044_I1`): ``Verdict.stopped``, one
   ``Stopped`` for each rule, which ``guidelines.mechanical_clean``,
   ``guidelines.verdicts_complete`` and ``guidelines.blocking_verdicts`` set where they fail, their
   fix lines saying only how the cause is fixed; ``guideline_override_refusal`` answering a
   ``Refusal``, a plain sentence beside the command's text; and ``KnownList``, the entries
   of the known list and why it may not take what a rule finds, the main branch's copy read once
   for all the rules asked about, asked of ``plan_baseline`` and of the admission
   ``guidelines.baseline_only_shrinks`` reads.

   ``breaks_in_file``, the findings of one rule that a program checks in one file, by the evaluator a baseline is
   recorded with, without those that have a pass; or that nobody can tell, where the file cannot be read or what checks the rule names no
   line. ``ruleset_as``, the ruleset a text would make in the file's place, of which ``plan_render`` plans the pages where it is handed one
   (:need:`DEC_ADR_045_I19B`).

   **Never does:** Decide policy — levels come from the manifest; write a
   generated file (``domains/guidelines`` does); evaluate a guideline itself
   (``core/findings`` does); decide whether a loosened setting was allowed
   (``core/settings_landing`` and ``core/settings_edit`` do); say how a block is passed
   (``core/routes`` does); take a docs-lock unit (``domains/session`` grants
   one before the rule reads)

The two ``domains → core/rules`` arrows are how a state machine's gates get
evaluated: a gate names a rule id, and the domain that owns the transition asks
the registry for the verdicts. ``PipelineDomain.advance`` has worked this way
from the start; ``SessionDomain._advance`` joined it when AUD-05 found the
session machine's gates were read by two hardcoded CLI call sites instead of by
the one function every transition passes through. ``MANIFEST → PRIVACY`` carries
two names. ``DEFAULT_PATTERNS``, the single authoritative default pattern set,
so the manifest's default and a bare ``PrivacyScanner()`` cannot drift apart
(AUD-15). And ``parse_allow``, so a malformed ``privacy.allow`` entry refuses the
manifest at load rather than at the first scan (manifest.md, Privacy allow).
The dashed ``PRIVACY → MANIFEST`` is the other direction of the same pair: a
path-scoped allow entry is compared through ``project_relative`` and
``glob_matches``, the one spelling and the one matcher every declared path goes
through, rather than a third copy of either. It is imported at call time, as
``MANIFEST → GIT`` is, because the module-level arrow already runs the other
way.

**One plan for all generated pages** (:need:`DEC_ADR_047_D8`). ``plan_render`` decides all that
``guidelines render`` would write before the first write, and ``guidelines.generated_current``
judges by the same plan. Each kind of page is one ``PagesPlan``: the page at its own address, its
parts, and the parts an earlier render left. One function checks every page: the privacy scan,
the managed marker, the exemption from isolation. A part is told from a project's own file by its
marker and by the line naming the page it belongs to. The plan writes nothing.

**Items on several pages** (:need:`DEC_ADR_047_D7`). At the landing, ``items.decisions_linked`` does not
call a line new that the items stores, or a page the items have left, held at the base of the change:
a cut or a move carries lines from one page to another.

**The two rules on pages** (:need:`DEC_ADR_047_D2`). ``docs.page_size`` and ``docs.page_level`` stand after
``docs.updated`` at every landing. Both read the change on the leg the docs are on, with the commits it is
compared with: the merge base, or in a store where each docs-lock span that changed a page began. A base
git cannot read is a failure, never a pass. Both are N/A until ``core/pagecheck.levels_owed`` names no level
(ADR-047 ruling 9). A signpost is neither a doc read (``docs.read_architecture``) nor a doc updated
(``docs.updated``, the design snapshot), except that a page this change made a signpost still counts as read.
