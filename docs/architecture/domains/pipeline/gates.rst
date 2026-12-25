Which gates ride on which step
==============================

Details that are load-bearing rather than incidental:

- **The read gate is an exit gate, not an entry gate.** A pipeline starts *in*
  its design state, so an entry gate there would be evaluated before any work
  had happened and could never fail — a gate that looks present and enforces
  nothing. The check that means something is "you may not leave design until
  you have read the docs."

- **A fresh project has something to read.** The read gate blocks on an empty
  ``paths.docs``, and ``init`` used to leave a new project exactly there: ``doctor``
  red on the directory, the first ``advance`` blocked, nothing to read and
  nothing saying what to write. ``init`` now writes a starter when the
  directory is absent, since ADR-018 D11 a sphinx-needs docs project around
  ``overview.rst``, and the gate stays at ``block``. The fix for a
  gate nobody can satisfy is to make it satisfiable, not to lower it.

- **Injection is by role, not by state name.** A methodology this library has
  never seen still receives the gates, provided it labels its states. A
  methodology that declares *no* design state — ``chore`` — is asserting there is
  no design content, and is exempt from the read gate and from the
  design-agent gate (BUG_064, below) but not from the update gate or the
  review-agent gate. That exemption is deliberate: forcing an architecture read onto a
  formatter pass makes ``chore`` useless and pushes people to ``none``, which drops
  every gate. A narrower rule that gets used beats a broader one that gets
  bypassed.

- **A document has as many spellings as the repository has trees, and the read
  gate accepts all of them.** An isolated session holds two copies of
  ``docs/architecture/overview.md``, and the two steps a read must survive used
  to prefer opposite ones: recording keeps only the spelling that identified
  the reader, which is the worktree's, while matching resolved its docs root
  from whichever tree the CLI was invoked in. Run from the shared checkout the
  two accepted sets were disjoint — a ``block`` gate closed against every read
  the track could perform (BUG_046). Matching now reduces to the docs
  directory of *every* working tree of this repository, so the verdict no
  longer depends on where the question was asked from. It stops there: another
  checkout's ``docs/architecture`` is not this project's, however alike the paths
  look.

- **An exit gate is asked its question after the commit.** Anything evaluated
  on leaving a state runs when that state's work is, by construction, already
  committed, so a gate that asks "what changed" by reading the working tree
  and the index alone sees nothing and returns *not applicable* — every time,
  in exactly the state it was written for. Three sources answer between them:
  the working tree and index (work in progress), the branch's own commits
  (work already committed in this phase), and the session's declared file set
  (the only one left when there is no base to diff against). All three, or the
  gate is inert where it matters most. This is ``core/rules._changed_set``, read
  by ``docs.updated``, ``docs.diagrams_current`` and ``coverage.meets_floor``; it is
  one function rather than three because it was three, and two of them were
  wrong for as long as they existed (BUG_012).

- **A store project's changed set has two legs (ADR-014 D9, increment 4c-1;**
  :need:`DEC_ADR_014_I4C1`\ **).** ``_changed_set(ctx, leg)`` reads the
  repository leg by default, which is everything above, so coverage and tests
  are unchanged. Guideline selection reads the repository leg together with
  the store paths changed since the session's ``started_at_sha`` (the store's
  commits since then and its uncommitted changes, spelled store-relative), so a
  work item kept in the store brings the rules naming the backlog into play
  (BUG_142, :need:`DEC_ADR_014_B142`); a session with no ``started_at_sha``
  reads its spans' paths and the uncommitted changes instead, and an
  unreadable store leaves the selection with no file filter. The store leg is the commits inside
  the session's docs-lock spans, each kept to its unit, plus a held unit's
  uncommitted paths. With ``records.docs: store``, ``docs.updated`` takes
  "source changed" from the repository leg and counts a store doc only when
  it was committed under a span of its unit that also holds a recorded read
  in it, or is new in that span; ``docs.diagrams_current``, and since
  BUG_123 ``docs.builds_strict`` and ``docs.needs_traceable``, read the store
  leg; the privacy review boundary reads both. An unreadable span makes the
  leg unanswerable, which fails, as above.

- **In a store project the design state is left with the docs lock
  released.** ``store.docs_lock_released`` is injected as an exit gate on
  every state with the ``design`` role, beside ``docs.read_architecture``,
  and only where the project has a store, so an in-repo project's machines
  are unchanged. It blocks in every profile while the session's lease holds
  a unit or waits for one. The read, the design and the doc update are one
  cycle under the lock (ADR-014 D5): the doc update is committed in the
  store at the end of design, and the code work runs after the release.

- **A store's guidelines are read in the store, the change in the
  repository (ADR-014 D9, increment 4c-2;** :need:`DEC_ADR_014_I4C2`\ **).**
  Under ``records.guidelines: store`` the ruleset, the baseline and the
  checklist are read from the store's main checkout, and every guideline is
  evaluated over the repository leg, as above. ``guidelines.baseline_only_shrinks``
  reads the base's manifest where the project's level lives, the store's
  ``invariant.yaml``, and the base copy in the store at the commit where the
  session's first docs-lock span began, or at the store's HEAD when the
  session held none: the lock gates every write the session could have made
  there. A store manifest missing at that commit fails rather than reading
  as "no baseline configured".

- **An empty answer and an unanswerable question are different verdicts.**
  When no source could speak — the commits unreadable, nothing declared — the
  set is empty for a reason that is not "nothing changed". Those gates fail
  and say so instead of skipping, because a skip on a ``block``-level gate reads
  as a pass, and an unanswered question is not a negative answer.

- **"What changed" has one answer; "is it structural" deliberately does not
  share coverage's.** ``docs.updated`` used to call everything outside
  ``paths.docs`` source, so a backlog record, a release plan or a ``LICENSE``
  demanded an architecture-doc edit nobody could honestly write, and the chore
  lane's first non-code change needed ``--force`` (BUG_064). It now holds out
  prose (``.md``, ``.rst``, ``.txt``), extensionless repository metadata by whole
  name (``LICENSE``, ``NOTICE``, ``CODEOWNERS``, …) and the project's ``non_source``
  globs, naming every ``non_source`` match in its verdict. It does NOT borrow
  the coverage gate's full unmeasured set: that set answers "could a run
  measure this", and configuration, markup and stylesheets are unmeasurable
  without being unstructural — a machine YAML in ``data/machines/``, an API
  contract or an entry-point table changes a diagram with no code beside it,
  and still reads as source here.
  Test code is the one kind of CODE it holds out, and only where a declared
  ecosystem's adapter claims the path through ``is_test_file`` — the same
  convention the coverage gate keys on. A bugfix whose defect lived in a test
  harness touched nothing but the suite and the backlog, and could leave
  ``verifying`` only by ``--force`` (BUG_102). The architecture docs describe the
  product's components, seams and flows; the suite that measures them is not
  one of them, which is ADR-006 D2's reading of a repro-only commit applied to
  a fix. Chosen over an acknowledgement route (that would make every test-only
  fix carry a manual step for a question with one answer) and over a declared
  "test-only" pipeline flag (a claim the diff already settles with positive
  evidence, so declaring it adds a way to be wrong and nothing to check). The
  open cost is a project that does document its harness: each held-out test
  path is named in the verdict, so the reviewer still sees it, and any
  non-test path beside it keeps the block. No adapter, no claim — a project
  declaring no ecosystem holds out nothing.

- **A gate on a sweep cadence stays where the machine puts it.** Scheduling
  ``coverage.meets_floor`` or ``test.all_pass`` (``methodology.gates.schedule``,
  ADR-010) changes what the gate demands per change, not which states carry
  it: the floor turns advisory outside ``held_paths``, and the suite gate judges
  the change's scoped run. Every recorded run says whether it was ``full`` or
  ``scoped``, which is what lets a held path demand a full one.

- **A recorded run keeps what its discovery found** (BUG_093). Every entry of
  ``test_runs``, a ``pipeline test`` run or a coverage run, carries
  ``discovered``: ``{key: value}``, each placeholder of its command that a
  ``discover`` entry resolved (``Manifest.discovered_in``), and nothing ``vars`` or
  the run itself supplied. A discovery may resolve only in the session's own
  shell (its own exported simulator, say), so the oracle replays these values
  to the project's discovery when the phone re-runs the session's tests
  (oracle.md, "``oracle/recommend``"). The field is additive: a record older
  than it loads without it, and the oracle reads such a run as one it cannot
  replay where discovery is needed. It lives under the state root, which is
  machine-local and never committed or rendered; the oracle shows a value the
  project's privacy patterns flag only masked.

- **``sweep.fresh`` rides beside a scheduled gate, by gate id.** With a cadence,
  ``core/machines`` adds it to every entry or exit set naming a scheduled gate
  (``Machine.inject_beside``), so the transition that once demanded whole-run
  evidence reports how old the sweep holding it is. By id rather than by role,
  because the concern belongs to the gate: a project machine that put
  ``test.all_pass`` on an exit set gets it there. No cadence injects nothing, so
  ``pipeline gates`` never lists a rule that cannot apply. It warns and never
  blocks; the manifest refuses it at ``block`` or ``ask`` (ADR-010 D3 item 5, D6).

- **The ``guidelines.*`` landing gates ride the landing entry when a ruleset
  is configured.** ``core/machines`` adds ``guidelines.ruleset_valid`` to the
  ``landing`` state's entry set
  (``GUIDELINES_GATES``) only when ``guidelines.ruleset`` is set, for the reason
  ``sweep.fresh`` is injected only under a cadence: with no ruleset the rule is
  N/A, and a ``block``-level skip on every landing would be a change on every
  project that has not opted in (ADR-012 D3, ruling 7). A pipeline that
  pinned a ruleset at ``start`` keeps them whatever the manifest says later,
  as it keeps its methodology; one that pinned nothing, and a record older
  than the pin, follow the manifest as it stands (see the pin above).
  ``guidelines.generated_current`` rides beside it in the same set (A2
  increment 5): it compares every generated output with what ``guidelines render`` would write now and warns on drift in every profile, so it reports
  and never refuses the landing. It reads the host's default instruction
  files from the rule context, which ``PipelineDomain`` is handed by the CLI.
  ``guidelines.mechanical_clean`` rides there too (A3 increments 3 and 4),
  and so does ``guidelines.verdicts_complete`` (A4 increment 3): every
  judgement guideline the change owes a verdict has one that still holds,
  read from ``evidence["verdicts"]`` and checked again against the tree at
  the landing. Both warn in ``loose`` and ``standard`` and block in ``strict``,
  and a grant naming a guideline passes that guideline at its family gate
  (see "The two override lists").
  ``guidelines.baseline_only_shrinks`` (``BASELINE_GATES``, A3 increment 6)
  joins the same entry set only when ``guidelines.baseline`` is configured as
  well. With no baseline it is N/A, and it blocks in every profile. The
  baseline key is read as the manifest stands, not pinned, because clearing
  it shrinks what is honoured rather than widening it.

- **A guideline gate that fails says on which rules, as data** (:need:`DEC_ADR_044_I1`).
  ``guidelines.mechanical_clean``, ``guidelines.verdicts_complete`` and
  ``guidelines.blocking_verdicts`` fill ``Verdict.stopped``: each rule, what stands against it and
  where. Any other gate stops on itself, and fills it only where it knows more. No gate's fix lines
  name a way past it (:need:`DEC_ADR_044_I2`): they say how the cause is fixed. What else there is to
  do is asked of that data: :doc:`/architecture/functions/gates/ways-past-a-block`.

- **``guidelines.blocking_verdicts`` is asked once more when the session lands**
  (:need:`DEC_ADR_046_D17`): at its review and its merge, because the main branch may
  have come in since the pipeline landed. It is not asked of a lane without a landing
  state, nor of one that ended in another state, nor once the main branch holds the
  work. A gate that holds there has a way out without moving the pipeline: its landing
  state still takes a test run and a verdict until the session has merged. If that verdict
  is a fail, the fix is another pipeline.

- **``agents.rendered_current`` rides the landing entry where ``host.kind`` has
  an adapter** (ADR-012 D8, the A6 ruling 10, A6 increment 4). It reports
  each library agent whose installed copy is not what the host would render
  now: absent, installed from an older version (naming which input moved),
  edited locally (naming the overlay fix) or unreadable. A copy differing only
  in its tier hint counts as current (the A7 ruling 6), because no gate reads a
  hint. It warns in every profile and installs nothing. Its answer is the host's install plan, the
  one ``agents install --dry-run`` prints, which the CLI hands ``PipelineDomain``
  as a callable (``host_agent_plan``), because no domain imports a host.
  ``core/machines`` injects ``AGENT_CURRENCY_GATES`` only when the domain holds
  that plan (``load_pipeline_machine(..., host_agents=True)``), so a project
  whose ``host.kind`` has no adapter, where the rule would be N/A, never lists
  it. A pinned or overridden methodology keeps it.
