The settings file, key by key
=============================

.. comp:: The project manifest
   :id: COMP_MANIFEST_FILE
   :uses: COMP_CORE_MANIFEST

   ``.claude/invariant.yaml`` and its levels (the user level, a store's, the
   repository's): every key this page lists, loaded and refused by
   ``core/manifest``.

The manifest
------------

``.claude/invariant.yaml`` is the only project-aware artifact. Everything the
library does that depends on *this* project is resolved from here or from an
adapter named here. If something about a project cannot be expressed in the
manifest, that is a gap in the library, not a reason to edit installed files.

Full schema
-----------

.. code:: yaml

   version: 1

   project:
     name: example
     ecosystems: [swift]          # selects adapters; the first is primary and
                                  # owns the flat commands.* keys (ADR-013)

   records:                       # where each record type lives (ADR-014 D1):
     docs: repo                   # repo (every default: today's layout exactly)
     backlog: repo                # or store, whose path keys are then read
     guidelines: repo             # against the store root (guidelines since
     memory: repo                 # increment 4c-2, D9). hooks and agents take
     reports: repo                # repo (committed) or local (this clone's
     sweeps: repo                 # .claude/, kept out of git; D11). See
     hooks: repo                  # "Records and their locations" below
     agents: repo

   paths:
     root: .                      # repo root, relative to the manifest's parent's parent
     state: .claude/invariant/state
     docs: docs/architecture      # the docs-first gate reads these
     memory: .claude/memory
     memory_index: MEMORY.md
     reports: docs/reports        # where `stats report --write` puts its artifact
     sweeps: docs/sweeps          # where `sweep run` commits one record per sweep

   commands:                      # adapters supply defaults; these override
     build: null
     test: null
     test_one: null               # {selector} is substituted
     lint: null                     # set at a configuration level, it arms
                                    # lint.clean (ADR-041 D5). See "The lint gate"
     coverage: null                 # runs the suite; {result_bundle} substituted
     coverage_report: null          # optional: reads the measurement, separately
                                    # — a shell reports only the LAST command's
                                    # status, so the two must not be one command
     coverage_one: null             # scoped coverage, {selector} substituted: the
                                    # sibling of test_one, run by `pipeline
                                    # coverage --selector` (ADR-010)
     # <ecosystem>:                 # a FURTHER declared ecosystem's commands, the
     #   test_one: ...              # same names as above; its adapter fills them.
                                    # See "Several ecosystems" (ADR-013)

   docs:
     format: markdown             # markdown | sphinx
     diagrams: mermaid            # mermaid | plantuml | none
     index: docs/index.md
     require_diagram_update: true

   methodology:
     pipeline: tdd                # id of a shipped or project-local FSM file
     extra_machines: []           # project-local FSM yaml paths
     gates:
       coverage_min: 90
       coverage_scope: touched    # touched | affected | all
       coverage_exclude: []       # globs held out of the FLOOR, not the measurement:
                                  # the row is still required and the number still
                                  # reported, and the verdict names every path it set
                                  # aside. Empty by default — excluding anything from
                                  # a floor is a policy decision, and it belongs in a
                                  # diff someone can review.
       non_source: []             # globs the project declares are NOT code. A
                                  # different question from coverage_exclude, and the
                                  # pair is easy to confuse: that one means "measured,
                                  # but not held to the floor"; this one means "no run
                                  # in this project could produce a row for it at
                                  # all", and is applied where the built-in prose and
                                  # config suffixes are — before the missing-row
                                  # check, not after it. `docs.updated` honours it
                                  # too: a non_source path is not "source changed"
                                  # there, and is named the same way. Not needed for
                                  # test code: both gates already hold out what an
                                  # adapter's is_test_file claims (BUG_102). For versioned design
                                  # bundles, fixtures, vendored assets. Every match is
                                  # named in the verdict with the pattern that spent
                                  # it, because this is the project asserting
                                  # something the engine cannot check.
       coverage_baseline: null    # path to a recorded per-file shortfall the floor is
                                  # RATCHETED against. One entry per line,
                                  # `<repo-relative-path> <pct>`, `#` comments and
                                  # blank lines ignored. Below the floor and at or
                                  # above its entry does not block; below its entry is
                                  # a regression and does; no entry fails exactly as
                                  # before. A line that will not parse, an entry
                                  # recorded twice, and a file this key names but no
                                  # root holds are all ERRORS — a record read in part
                                  # drops entries in both directions invisibly. Null
                                  # by default.
       coverage_advisory_paths: []  # globs where the floor is ADVISORY. A touched
                                  # file under one never fails the gate; the verdict
                                  # names it with its figure, flagged when it is under
                                  # the floor, or as "not measured" — never an
                                  # invented number. Everything else is held exactly
                                  # as before. A change touching ONLY advisory paths
                                  # passes with no coverage run, and its message says
                                  # so: the count, the key, and that a coverage run is
                                  # still owed before the list is removed. `doctor`
                                  # names a configured list as an ACTIVE EXCEPTION.
                                  # For a phase that lands new, flag-off code on
                                  # scoped suites; ending the phase is deleting the
                                  # list. Empty by default.
       build_timeout: null        # seconds a `pipeline build` may run; past it the
                                  # build is stopped, its process group killed, and
                                  # recorded red with timed_out (ADR-041 D2). Null:
                                  # no bound. See "The build gate"
       schedule:                  # a sweep cadence (ADR-010). See "A sweep cadence"
         cadence_days: null       # null: none, today's behaviour exactly. A positive
                                  # whole number: the gates below are held by a
                                  # scheduled full run instead of by each change
         grace_days: 3            # how late a sweep may be before sweep.fresh warns
         gates: []                # coverage.meets_floor, test.all_pass and/or
                                  # build.passes (ADR-041 D2)
         held_paths: []           # globs whose touch still owes a FULL run before
                                  # merge. Empty by default

   enforcement:
     profile: standard            # strict | standard | loose
     rules:                       # per-rule overrides on top of the profile
       session.own_file_set_only: block
       memory.index_current: warn
       privacy.clean: ask         # block | ask | warn | off — see "Levels" below
     rulings: {}                  # who allowed each loosening, when and why
                                  # (ADR-021 D6): a rule below its standard
                                  # level, `profile` for the loose profile,
                                  # `machine.<name>` for a shadowing machine.
                                  # Recorded by `rules loosen` and `rules
                                  # carry-over` at a terminal, never by an
                                  # agent's edit (D7). Absent by default; see
                                  # "Loosening a built-in" below

   session:
     exempt_paths: [".claude/*", ".claude/**", "MEMORY.md"]
     worktree_prefix: null        # null derives it from the project directory name
     worktree_dir: null           # null puts worktrees beside the repository;
                                  # a relative value resolves against the repo root,
                                  # so worktrees may live INSIDE it
     push: false                  # is publishing to a remote a session step at all
     plan_stale_days: 7           # how long an OPEN deliverables plan may sit without
                                  # moving before the closeout gate treats the branch as
                                  # stranded rather than parked. A session that spans
                                  # several agent-host sessions rests with commits on its
                                  # branch BY DESIGN, so unmerged work stops being
                                  # evidence of anything on its own; what still separates
                                  # the two cases is whether the plan is being worked.
                                  # Seven days, because the distinction being drawn is
                                  # "paused over a weekend" against "abandoned".

   items:
     backend: markdown            # markdown | sphinx_needs | json | none
     path: docs/backlog.md
     id_prefix: ""                # an ADDITIONAL prefix; the type supplies its own
     id_strategy: numeric         # numeric -> BUG_001 | slug -> BUG_DRAIN_STALLS
     closed_path: null            # where retired entries live, in the backend's own
                                  # format (a file; a directory for markdown). Set,
                                  # minting and an explicit id's uniqueness check
                                  # read it too; declared but absent is an error.
                                  # Read-only today — see "Backends for work items"
     exempt: true                 # work items are data; exempt from isolation
     commit_on_write: false       # true: an item write made in the main checkout is
                                  # committed there as it is made, "Backlog: <verb>
                                  # <id>" (ADR-036 D3); refused with
                                  # records.backlog: store or exempt: false

   memory:
     managed: true
     index_generated: true

   privacy:
     enabled: true
     # The default set is DEFAULT_PATTERNS in core/privacy — the ONE authoritative
     # list, shared with a bare PrivacyScanner() so the two construction paths
     # cannot disagree (AUD-15). `device_ids` is implemented but opt-in: its hex
     # shapes collide with git commit hashes, which documents cite routinely.
     patterns: [home_paths, emails, ip_addresses, tokens, clock_times, links]
     extra: []                    # project-specific regexes
     allow: []                    # plain strings: values exempt everywhere;
                                  # mappings: path-scoped. See "Privacy allow"
     # Keywords resolve through paths.*; any other entry is a project-relative
     # path prefix. See "Privacy scope" below.
     scope: [docs, memory, reports, commit_messages]

   agents:
     library: [feature-architect, compliance-reviewer, guideline-judge, backlog-curator, bug-reproducer]
                                  # what an install covers (ADR-012, the A6
                                  # ruling 11); a name the library does not ship
                                  # is refused by the install
     local: []                    # project-owned agents no install touches; a
                                  # name may not also be in library
     overlays: {}                 # library agent -> overlay path, relative to the
                                  # project (ADR-012 D8). Read only when named: by
                                  # convention docs/agents/<name>.yaml, never an
                                  # implicit default (ruling 6). Never exempt from
                                  # isolation (D10)
     tiers: {}                    # library agent -> light | standard | deep: the
                                  # operator's override of the default its source
                                  # states (ADR-012 D9, the A7 ruling 1). A hint,
                                  # read by no gate
     roles:                       # which agent answers for which pipeline role
       design: [feature-architect]
       review: [compliance-reviewer]
       judge: []                  # unarmed; [guideline-judge] arms the judge
                                  # (ADR-040 D6): it records the verdicts, the
                                  # review agent lands, agents.judge_agent_ran
                                  # holds the landing; see "The judge role"
                                  # below

   host:
     kind: claude_code
     tier_map: {}                 # tier -> this host's own choice for that tier,
                                  # as `deep: <your host's name for it>`: one line
                                  # of text the engine never interprets. Empty
                                  # means the host's default for every agent
                                  # (ADR-012 D9, ruling 10)
     window_model: null           # the model a window invariant opens runs on,
                                  # passed as --model; null = the host adapter's
                                  # default (opus for claude_code). ADR-030 D2, D6
     forbidden_models: null       # models no development may run on, each a
                                  # case-insensitive substring of a model's
                                  # name; null = the adapter's default ([haiku]
                                  # for claude_code), [] = none. ADR-030 D2 to D7
     window_effort: null          # the effort level a window invariant opens
                                  # runs at, passed as --effort; null = the
                                  # host adapter's default (high for
                                  # claude_code). ADR-039 D1, D4
     tier_effort: null            # tier -> the effort level its agents run at,
                                  # rendered as each agent's effort line; null,
                                  # or a tier left out, = the adapter's entry
                                  # (deep: high, standard: medium, light:
                                  # medium for claude_code). ADR-039 D1, D4
     launch: tmux                 # where a window invariant opens runs: tmux, a
                                  # detached session named invariant-<name>, or
                                  # terminal, a Terminal window that closes
                                  # itself. ADR-042 D3

   guidelines:                    # the project's coding guidelines (ADR-012 D3, D13)
     ruleset: null                # path of the one YAML ruleset; null = no
                                  # guidelines, every guidelines.* rule N/A. The
                                  # documented location is inside the docs
                                  # project, <docs project>/guidelines/
                                  # ruleset.yaml: invariant-docs/guidelines/
                                  # ruleset.yaml for a new project, which init
                                  # writes here explicitly (ADR-020 D10), and
                                  # docs/guidelines/ruleset.yaml where the docs
                                  # project is docs/ (ADR-012 ruling 1). Never
                                  # derived at load. Rule content never goes in
                                  # the manifest (D2)
     baseline: null               # the ratchet's record of pre-existing pattern and
                                  # boundary findings (D6); null = no baseline, every
                                  # such finding new (DN-1). A configured file that
                                  # does not exist is an error. Written only by
                                  # `guidelines baseline`; never exempt from isolation
     checklist: null              # where `guidelines render` writes the human
                                  # checklist, in docs.format; null =
                                  # checklist.<md|rst> beside the ruleset, and
                                  # under the mandate (docs.needs.state:
                                  # enforced) <srcdir>/checklist.rst, beside
                                  # rules.rst (ADR-018 D12). A generated file:
                                  # never exempt from isolation
     instruction_files: null      # the .md files carrying the managed
                                  # guidelines/index block; null = the host
                                  # adapter's default (CLAUDE.md for claude_code),
                                  # [] = none (BUG_161). Generated between the
                                  # block's markers only
     injection:
       max_lines: 40              # cap on the guidelines/index block, the turn
                                  # index and what an edit carries, at least 2
       on_edit: true              # an edit carries the statements of the
                                  # judgement rules that apply to it (ADR-012
                                  # D7, the A5 ruling D7); a boolean
       oversight: true            # the guidelines/index block carries the
                                  # engine's oversight paragraph after its
                                  # header, and verdict submissions print its
                                  # verdicts line (ADR-040 D2); a boolean
     verdicts:
       note_max_chars: 280        # cap on a judgement verdict's inert note, a
                                  # positive integer (ADR-012 D5, A4 increment 1)

   steps: {}                      # the project's own steps, by name (ADR-021):
                                  # each a rule step.<name>. Absent by default,
                                  # and absent changes nothing. See "A project's
                                  # own steps" below

   targets: {}                    # the sweep's build matrix, by target id
                                  # (ADR-041 D3): each {build, integration,
                                  # ecosystem, device, owed_exit, timeout}.
                                  # Absent by default, and absent changes
                                  # nothing. See "The targets block" below
