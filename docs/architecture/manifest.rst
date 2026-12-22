The manifest
============

``.claude/invariant.yaml`` is the only project-aware artifact. Everything the
library does that depends on *this* project is resolved from here or from an
adapter named here. If something about a project cannot be expressed in the
manifest, that is a gap in the library, not a reason to edit installed files.

Full schema
-----------

.. comp:: The project manifest
   :id: COMP_MANIFEST_FILE
   :uses: COMP_CORE_MANIFEST

   ``.claude/invariant.yaml`` and its levels (the user level, a store's, the
   repository's): every key this page lists, loaded and refused by
   ``core/manifest``.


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

``guidelines.injection.on_edit`` (A5 increment 3) says whether an edit
carries, after it lands, the statements of the judgement rules that apply to
the edited file in the current phase. It defaults to true, so a project with
a ruleset gets them without naming the key. False turns off the statements
alone: the new pattern and boundary findings an edit adds are advised either
way, since they are what the landing gate will hold. With it false the edit
layer reads nothing for the statements. It is a boolean; a string, a number
or null is refused at load, since ``"no"`` would read as true and null as false.

``guidelines.injection.oversight`` (ADR-040 D2, :need:`DEC_ADR_040_D2`)
says whether the ``guidelines/index`` block carries the oversight paragraph:
the engine's own text, held once in ``core/guidelines.OVERSIGHT``, stating
how agents are overseen in the project (the user's standing ruling that
verdicts need no signature, the engine's checks on each verdict, and that a
ruling only the user gives is asked for by an agent, never given). It sits
after the block's header and is never counted or cut by ``max_lines``. The
same switch decides whether ``guidelines verdict`` and ``verdicts submit``
end their output with the paragraph's verdicts line. It defaults to true and
resolves through the levels like every key, so a user's ``defaults:`` can
turn it off everywhere; false renders the block as it was before ADR-040.
It is a boolean, refused otherwise at load, as ``on_edit`` is.

``guidelines.verdicts.note_max_chars`` caps the note a judgement verdict
carries (A4 increment 1). The note is inert: recorded for audit and read by
no gate (ADR-012 D5, item 6). ``invariant guidelines verdict`` and ``invariant guidelines verdicts submit`` refuse a note longer than the cap, and one the
privacy scan flags. That scan runs whatever ``privacy.enabled`` and
``privacy.scope`` say, because the note is about to be written into evidence.
``guidelines.verdicts`` is a mapping with this one key. Any other key, and a
cap that is not a positive integer (zero, negative, a string, a boolean), is
refused at load.

The landing gate over those verdicts, ``guidelines.verdicts_complete`` (A4
increment 3), has no key of its own: like ``guidelines.mechanical_clean`` its
level comes from the profile, warn in ``loose`` and ``standard`` and block in
``strict`` (ruling 7), and ``enforcement.rules`` raises it. A manifest naming it
loads only on a build that registers it, so a project raises it after the
build that ships the gate is installed.

**Accepted, not yet built.** :need:`ADR-015 <DEC_ADR_015>` adds ``commands.derived``, the pin of accepted CI-derived commands (D3),
and ``trigger``, ``full_run_budget_seconds``, ``measure_runs`` and ``return_margin``
under ``methodology.gates.schedule`` (D5). Every new key defaults to today's
behaviour. Each key lands with its decision's increment: ADR-014's 2 for D1
to D4, 4 for D5, 5 for D7 and 6 for D8; ADR-015's 3 for D3 and 4 for D5.

**Built (:need:`ADR-017 <DEC_ADR_017>` D11, increment 4; :need:`DEC_ADR_017_I4`).** A top-level
``questionnaire`` block changes the catalogue ``init`` and ``invariant configure``
ask:

.. code:: yaml

   questionnaire:
     core: null        # section ids in order; null: the shipped list,
                       # [home, ecosystems, profile, lane, coverage, docs]
     advanced: null    # null: [agents, guidelines, records, privacy, session]
     sections: {}      # id -> {title, questions: [question ids]}: a new section,
                       # or a shipped one's title or question list replaced whole
     questions: {}     # id -> {key, kind, prompt, choices, choices_from}: a new
                       # plain question (its id is its key), or a shipped one's
                       # prompt and choices

A section left out of both lists is not asked, and still answers to
``configure <section>``. A section's question ids name a shipped question,
a step included (a step may be moved, never defined: ruling 11), or one
under ``questions``; one listed in two sections a run asks is asked once, at
its first place. A new question needs a kind and a prompt; over a shipped
one only the prompt and the choices change. Every default is the shipped
catalogue, which changes no resolved value.

**Built (:need:`ADR-018 <DEC_ADR_018>` increment 3; D1 to D3, D5, D6, D10).** ``docs`` has a ``needs`` block:

.. code:: yaml

   docs:
     diagrams: [mermaid, plantuml]   # a list; one name still loads as a list of one
     needs:
       state: migrating              # migrating | enforced; the default
       types:                        # null: the seven baseline types; a list replaces them whole
         - {directive: component, prefix: COMP_, role: element}
         - {directive: dec,       prefix: DEC_,  role: decision}
         - {directive: instr,     prefix: INSTR_}       # no role: an extension type
       srcdir: null                  # null: the nearest dir at or above paths.docs with a conf.py
       require_links:                # each need of role `from` links to one of role `to`
         - {from: decision, to: element}
         - {from: bug, to: element}
         # - {from: rule, to: decision, via: [decided_by]}   # only through those options
       decision_statuses: [proposed, accepted, superseded, rejected]
       refused_paths: null           # null: docs/adr/**, **/ADR-*.md, **/adr-*.md; a list replaces them

- **``state``** reads ``migrating`` where absent, so upgrading invariant blocks
  nothing. ``enforced`` is written by the migration's last step (D14).
- **``types``** maps the project's sphinx-needs directives to the seven roles
  ``requirement``, ``decision``, ``element``, ``ui``, ``rule``, ``idea`` and ``bug``. Null
  is the baseline: ``req``/``REQ_``, ``dec``/``DEC_``, ``comp``/``COMP_``, ``ui``/``UI_``,
  ``rule``/``RULE_``, ``idea`` and ``bug``, whose prefixes are what the items backend
  mints, ``items.id_prefix`` followed by ``IDEA_`` or ``BUG_``. A list replaces
  the baseline whole, so it names every role.
- **``srcdir``** is the docs project's source directory, read against the
  repository (or the store, under ``records.docs: store``; it is a docs path
  key). Null is the default rule, ``core/needs.default_srcdir``: the nearest
  directory at or above ``paths.docs`` holding a ``conf.py``, strictly below
  the root. ``init`` writes it for a new project, ``invariant-docs`` (ADR-020
  D8, built in its increment 1), and the ``sphinx`` adapter's detection skips
  the directory it resolves to.
- **``require_links``** and **``decision_statuses``** are what
  ``docs.needs_traceable`` holds a built ``needs.json`` to (state_model.md).
- **A docs project built by hand** (BUG_128, :need:`DEC_ADR_018_B128`) is
  described by ``types``, ``decision_statuses`` and ``require_links``, never
  derived from its ``conf.py``: ``needs_types`` names no roles, a status
  ``enum`` is every type's list, and a link rule fitted to the needs as they
  stand would hide the ones it exists to name. ``init`` names the three
  where it finds a ``conf.py`` loading ``sphinx_needs`` at or above
  ``paths.docs`` (over a starter it then does not write, or around a
  ``paths.docs`` already there while the configuration is not ``docs.format:
  sphinx``), with the directives
  it declares beyond the configured types, and writes none of them;
  ``docs.needs_traceable`` names the setting that settles each problem.

Refused at load, naming it: an unknown key under ``docs.needs``; a ``state``
outside the two; in ``types``, an entry that is not a mapping of
``directive``, ``prefix`` and ``role``, a role with no type, an unknown role, a
directive or prefix used twice, a prefix not matching ``^[A-Z][A-Z0-9_]*_$``,
an ``idea`` or ``bug`` role with any type but its own directive, and an item
type whose prefix differs from what the items backend mints; in
``require_links``, an entry with an unknown role, without ``from`` or ``to``, or
whose ``via`` is not a non-empty list; an empty or multi-line
``decision_statuses``; a ``srcdir`` that is not one line; and a ``docs.diagrams``
that is neither a name nor a list of names. **When enforced**, also:
``docs.format`` other than ``sphinx``, ``items.backend`` other than
``sphinx_needs``, ``records.backlog`` differing from ``records.docs``, no docs
project (no ``conf.py`` at or above ``paths.docs`` and no ``srcdir``), and an
``items.path`` or ``items.closed_path`` outside the source directory.

``enforcement.rules`` gains ``docs.builds_strict`` and ``docs.needs_traceable``,
``warn`` in every profile; an enforced project's load raises both to ``block``
from its profile (provenance ``profile:<name> (docs.needs.state: enforced)``),
and a level may still set them until increment 5's floor. ``paths.docs`` keeps
its meaning: the architecture pages.

**Built (:need:`ADR-018 <DEC_ADR_018>` increment 5; D8, D9, D10).** ``docs.needs.refused_paths``
is the globs ``docs.design_home`` refuses a write under (state_model.md):
null is D8's three, ``docs/adr/**``, ``**/ADR-*.md`` and ``**/adr-*.md``, and a
list replaces them whole. Markdown under ``paths.docs`` or
``<srcdir>/decisions/`` is refused beside them whatever the list says. A value
that is not a list of one-line globs is refused at load.
``enforcement.rules`` gains ``docs.design_home``, ``docs.decisions_recorded`` and
``items.decisions_linked``, ``warn`` in every profile and raised to ``block`` by an
enforced load with the two build rules, and ``docs.mandate_kept``, ``block`` in
every profile. All six carry the floor of ``block`` (see "An override either
takes effect or says it did not").

**Accepted, not yet built (ADR-018 D13, increment 8, build 8b).** For a
documentation repository ``docs.needs`` gains ``external``
(:need:`DEC_ADR_018_I8D`). D13's ``home`` is not a key: ``records.docs`` already
says where the docs project lives (:need:`DEC_ADR_018_I8C`).

**Built (:need:`ADR-016 <DEC_ADR_016>` D9, increment 1).** ``docs.assess`` configures the
docs assessment (``invariant docs assess``, cli.md), and ``enforcement.rules``
gains ``docs.assessment``, ``warn`` in every profile:

.. code:: yaml

   docs:
     assess:
       checks: [sections, areas, links]   # any subset; [] turns the assessment off
       sections:                    # required headings, found in any doc
         - Layers
         - Component responsibilities
         - Compliance checklist
       areas:
         from: adapter              # adapter | globs | declared
         globs: []                  # from: globs; each directory a glob matches
         declared: []               # from: declared; [{path, name}], name optional
         exclude: []                # globs held out of every source

The defaults are the docs starter's overview shape, and they change nothing
but ``doctor``'s informational ``docs assessment`` row. ``Manifest`` refuses at
load, naming it, an unknown key under ``docs.assess`` or ``docs.assess.areas``,
an unknown or repeated check, a ``from`` outside the three, a glob that climbs
out of the project, and a declared entry with no project-relative ``path``,
another key, or a ``name`` that is not one line. These are source areas,
directories of the project's code, not ADR-014 D5's lock areas, which are
patterns over the docs.

**Built (ADR-016 D9, increment 2).** ``docs.onboarding`` records how the
gaps are to be closed, chosen by ``init``'s offer (cli.md):

.. code:: yaml

   docs:
     onboarding: off                # off | incremental | all_at_once

``off``, the default, is today's behaviour. ``incremental`` arms
``docs.area_documented`` (increment 3, below); ``all_at_once`` is
provenance for the plan ``docs assess --plan`` records and arms nothing.
YAML reads an unquoted ``off`` as false, so false reads as ``off``; any other
value is refused at load, naming the key and the three modes. Every key
under ``docs`` is now checked: one this build does not read (``format``,
``diagrams``, ``index``, ``require_diagram_update``, ``assess``, ``onboarding``,
``adopt``) is refused naming it.

**Built (ADR-016 D9, increment 3).** ``enforcement.rules`` gains
``docs.area_documented``: ``warn`` in ``loose`` and ``standard``, ``block`` in
``strict``, and any level a project sets there wins over its profile. It is
injected at the landing only under ``docs.onboarding: incremental``, so a
project that sets neither key lands exactly as before (state_model.md, the
docs gates).

**Built (ADR-016 D9, increment 4).** ``docs.adopt`` records an adoption of
existing documentation, written by ``invariant docs adopt`` (cli.md):

.. code:: yaml

   docs:
     adopt:
       mode: null                   # null | in_place | copy
       source: null                 # required with a mode

Null, the default, adopts nothing, and a project setting neither key
behaves exactly as before. Refused at load, naming it: an unknown key under
``docs.adopt``, a mode outside the two, a mode with no source and a source
with no mode (each would load and adopt nothing), and a source that is not
one line. The source is relative to the root ``records.docs`` names, the
repo's or the store's, and a ``..`` climbing out of it is refused. Under
``copy`` it may instead be absolute: a source outside both roots is recorded
as given (D8). Under ``in_place`` an absolute source is refused, because
``paths.docs`` is pointed at it and a path key cannot be absolute (ADR-014
D1), and the source must be ``paths.docs`` itself, spelled either way, or the
mode would say one location while the docs resolve to another. ``docs adopt``
also writes ``docs.format``, the format it detected in the source.

A project's own steps
~~~~~~~~~~~~~~~~~~~~~

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 1; D1 to D4,
:need:`DEC_ADR_021_I1`).** ``steps`` maps a step name to a shell command the
project wants run at one lifecycle point, and each step is a rule,
``step.<name>``:

.. code:: yaml

   steps:
     lint:
       at: pipeline.enter.committed   # one point, below
       run: make lint                 # filled from vars and discover
       level: block                   # block | warn | off; block by default
       owed_exit: 75                  # the exit code that means "cannot run
                                      # now"; unset, nothing is owed
       timeout: 600                   # seconds; past it the run has failed
       summary: lint before landing   # the rule's one line

The points this build runs are before-points, where a failing ``block``
step refuses the action:

- ``pipeline.enter.<state>``: an entry gate of ``<state>`` in every pipeline
  machine that has it, run by ``pipeline advance`` in the session worktree;
- ``session.before_merge``: an entry gate of ``merged``, run by ``session
  merge`` (and ``session transition merged``) in the session worktree,
  before git runs;
- ``session.before_teardown``: an entry gate of ``torn_down``, run by
  ``session teardown`` in the worktree it is about to remove, before
  anything is removed;
- ``session.before_handoff``: run and judged by ``session handoff`` in the
  main checkout, before the note is recorded.

**Built (increment 2, :need:`DEC_ADR_021_I2`).** One after-point, where the
action has happened and cannot be refused:

- ``session.after_merge``: run by ``session merge`` in the main checkout,
  at the merged commit, once the session is ``merged``. The merge stands
  whatever it does. A failing ``block`` step holds ``teardown`` and
  ``handoff`` (an entry gate of ``torn_down``, which ``session handoff``
  judges too) until a run passes or exits owed, and ``invariant step run``
  is how it is run again; the edge into ``torn_down`` never re-runs it. A
  merge that ran none (forced, ``session transition merged``, or from before
  the step was declared) is held the same way, fail closed. A ``warn``
  step's failure is shown and holds nothing.

A forced transition runs no step, and passes its gates, recorded,
as it passes any. A step's run is judged at the tree it ran over, its commit
and everything uncommitted, so a run from before the last edit does not
count; a run whose exit is the step's ``owed_exit`` passes and records a
debt, which the next pass of the step clears ("A project's own steps' runs",
state_model.md). The command receives ``INVARIANT_STEP``,
``INVARIANT_STEP_SESSION`` and ``INVARIANT_WORKTREE``, beside the child
environment every command gets, and never ``INVARIANT_SESSION_ID``. An
after-merge step also receives ``INVARIANT_MERGED_SHA``, the main
checkout's commit when it runs: the merged one at the merge, and the newest
when ``step run`` runs it again.

The section resolves through the config levels like any other, merged by
step name. A manifest that declares no step has no ``steps`` key resolved,
no ``step.*`` rule, and machines exactly as before.

Records and their locations
~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (ADR-014 increment 2, D1).** ``records`` says where each record type
lives. Every key defaults to ``repo``, which is today's layout exactly, so a
project that writes nothing here resolves as it did before the block
existed. Under ``store``, a record's path keys are read against the store root
rather than the project root:

+----------------+-----------------------------------------------------+
| Record         | Its path keys                                       |
+================+=====================================================+
| ``docs``       | ``paths.docs``                                      |
+----------------+-----------------------------------------------------+
| ``backlog``    | ``items.path``, ``items.closed_path``               |
+----------------+-----------------------------------------------------+
| ``guidelines`` | ``guidelines.ruleset``, ``.baseline``,              |
|                | ``.checklist``, the values of ``agents.overlays``,  |
|                | and the policy files that follow it,                |
|                | ``methodology.extra_machines`` and                  |
|                | ``methodology.gates.coverage_baseline``             |
+----------------+-----------------------------------------------------+
| ``memory``     | ``paths.memory``, ``paths.memory_index``            |
+----------------+-----------------------------------------------------+
| ``reports``    | ``paths.reports``                                   |
+----------------+-----------------------------------------------------+
| ``sweeps``     | ``paths.sweeps``                                    |
+----------------+-----------------------------------------------------+
| ``queue``      | ``paths.queue``                                     |
+----------------+-----------------------------------------------------+

``RECORD_PATH_KEYS`` in ``core/manifest`` is that table, and
``store_record_paths`` joins one record's keys onto a store root. A path under
a ``store`` record is **store-relative**: an absolute path, or one with a ``..``
segment, is refused at load naming the key, because a store can be shared
and an absolute path would carry one machine's home directory. The joined
value is absolute, which ``path_for`` and every reader that joins onto the
root already resolve; its provenance stays the level that set it. A record
in the repo keeps the freedom it always had.

Refused at load, each with its reason, rather than loaded to do nothing:

- an unknown record type, and ``manifest``, which is no record: where the
  manifest lives is answered by the config levels (D3);
- a value outside the record's locations (``repo`` or ``store``; ``repo`` or
  ``local`` for ``hooks`` and ``agents``);
- ``user`` for ``hooks`` or ``agents``, which is retired
  (:need:`DEC_ADR_020_D9`): nothing is installed at user level, and the
  refusal names ``local`` and ``repo`` as the two locations that remain;
- a ``store`` record when the project has no store, except, in an in-repo
  project, a record of ``DATA_STORE_RECORDS`` (the queue), which is kept in a
  data store (:need:`DEC_ADR_035_D4`, below);
- in an in-repo project, a ``store`` record outside ``DATA_STORE_RECORDS``,
  the message naming the table, :need:`DEC_ADR_035_D4` and ``invariant store
  migrate --to store`` as the route that moves every record;
- ``items.exempt: false`` with ``records.backlog: store`` (D10): a backlog in a
  store is written in the store's main checkout, which no session branch
  reviews.
- ``items.commit_on_write: true`` with ``records.backlog: store`` or with
  ``items.exempt: false`` (:need:`DEC_ADR_036_D3`, "Declared stores are
  writable stores", below).

**Built (ADR-014 increment 3, D11 as amended by :need:`DEC_ADR_020_D9`;
:need:`DEC_ADR_014_I3`).** ``hooks`` and ``agents`` are not path records:
they say where the host adapter wires the project, and ``core/manifest``
only checks the value. ``repo`` is the committed wiring (``.claude/settings.json``,
``.claude/hooks/``, ``.claude/agents/``). ``local`` is the same ``.claude/``
with nothing committed: the hook entries in ``.claude/settings.local.json``,
each file listed in the clone's ``.git/info/exclude``, the store's main
checkout in ``permissions.additionalDirectories``, and a receipt in the state
root that makes uninstall exact. Each record is read on its own, so hooks
and agents may differ. Under ``agents: local`` no managed guidelines block is
written into an instruction file unless ``guidelines.instruction_files``
names one. ``hosts/claude_code_wiring`` says what each location means for
Claude Code (overview, ``hosts/``).

**Built (:need:`ADR-020 <DEC_ADR_020>` increment 3, the switch;
:need:`DEC_ADR_020_I3`).** These load-time defaults do not move
(:need:`DEC_ADR_020_D2`): an absent key still means ``repo``, and
``paths.docs`` still defaults to ``docs/architecture``. What changed is what
``init`` writes. Its default home is the store, and a fresh store project's
block sets ``records`` explicitly, every data and policy record ``store`` and
``hooks`` and ``agents`` ``local`` (:need:`DEC_ADR_020_D1`;
``core/storemigrate.STORE_HOME_RECORDS``, the same set ``store migrate --to
store`` writes), with ``paths.docs: invariant-docs/architecture`` beside
them; the project and its profile go at the level of a store ``init``
created. ``init --home repo`` writes the in-repo manifest as before. The
configuration is in the repository only while every record is; ``store
migrate`` moves everything together (:need:`DEC_ADR_020_D3`).

**Built (ADR-014 D12, increment 7a; :need:`DEC_ADR_014_I7A`).** ``store
migrate --to store`` makes an in-repo project a store project: the store's
``store.repos.<identity>`` block takes every key ``.claude/invariant.yaml``
sets but ``version``, and ``records`` with every data and policy record
``store`` and ``hooks`` and ``agents`` ``local``. A record's path keys keep
their spelling, now read store-relative, because its files move to the same
relative paths with their history; the docs project's folder moves whole.
A record whose path key is absolute or climbs out of the repository stays
``repo``, since a store path must be store-relative and nothing of it lies in
the repository to move. ``paths.memory_index`` is a name inside
``paths.memory``, not a path of its own. ``config show`` then resolves the
same values, labelled ``store:``, a ``store`` record's paths joined onto the
store root, and the ``sync`` defaults a store project alone layers.

**Built (ADR-014 D12, increment 7b; :need:`DEC_ADR_014_I7B`).** ``store
migrate --to repo`` makes a store project an in-repo one again: its
``.claude/invariant.yaml`` takes every key the store's own level and the
repository's block set, the block winning, less ``store`` and ``records``
(every record ``repo``, the load-time default) and the keys an in-repo
manifest refuses at load, ``sync`` and ``privacy.store``, which stay behind
and are named. A ``store`` record's files return to the same relative paths,
so its path keys keep their spelling, read repository-relative again.
``config show`` resolves the same values, labelled ``repo:``, without the
``sync`` defaults. The user level's ``defaults`` are the operator's and are
not copied. The repository's block leaves the store; the store's own level
never changes, since other repositories may read it.

**Built (ADR-020 increment 1, :need:`DEC_ADR_020_D8`).** A new project's
``init`` writes ``docs.needs.srcdir: invariant-docs`` and ``paths.docs:
invariant-docs/architecture`` explicitly, in the in-repo manifest or in the
store's block for the repository, so neither load-time default moves. A
``paths.docs`` whose source directory would be a content folder (``docs``,
``doc``, ``source``, ``docs/source``, ``doc/source``) is refused for a new
project at ``init``'s location offer, never at load.

**Built (:need:`DEC_ADR_020_D10`).** The guidelines ruleset follows the docs
project: a new project's ``init`` writes ``guidelines.ruleset:
invariant-docs/guidelines/ruleset.yaml`` explicitly, beside the two keys
above, and ``guidelines.ruleset`` keeps its load-time default, null. In a store
project the starter writes the ruleset in the store, beside its docs project,
and its block sets ``records.guidelines: store`` (ADR-014 increment 4c-2,
below).

**Built (:need:`DEC_ADR_020_D11`, the user's unblock ruling, amending
:need:`DEC_ADR_020_D6`).** The in-repo manifest may be kept out of git: untracked,
and hidden through ``.git/info/exclude`` (any ignore source counts). Nothing it
means changes, and ``Manifest.locate`` finds it as before.
``core/manifest.manifest_tracking`` names how git holds it (``committed``,
``local`` or ``uncommitted``); ``session isolate`` copies a ``local`` one into
each new worktree, where the shared exclude keeps the copy out of ``git
status``, and ``doctor``'s ``config home`` row recognises it. The checks that
read the base branch's manifest (``docs.mandate_kept``, the guidelines
baseline's base copy) find none there. To choose it::

   git rm --cached .claude/invariant.yaml   # only if it was committed
   echo .claude/invariant.yaml >> .git/info/exclude

The store a ``store`` record is read against is the one ``Manifest.locate``
found for the project ("Finding the project", below). An in-repo project
does no store lookup (D2: "exactly as today") unless its
``.claude/invariant.yaml`` places a record of ``DATA_STORE_RECORDS`` in a
store; then the store is its **data store**, found through the user level
(:need:`DEC_ADR_035_D5`, below). Every other ``store`` record in an in-repo
manifest is refused.

**Built (ADR-014 D5, increment 4a; :need:`DEC_ADR_014_I4A`).** A store's
``invariant.yaml`` may set ``store.docs_lock``:

.. code:: yaml

   store:
     docs_lock:
       areas:                     # name -> store-relative path patterns
         architecture: [docs/architecture/**]
         guidelines: [docs/guidelines/**, methodology/*.yaml]
       lease_minutes: 30          # the ruled default

A pattern uses the one glob matcher every declared glob uses (``glob_matches``)
and is store-relative: absolute, or climbing with ``..``, is refused naming the
area. An area name is letters, digits, ``.``, ``_`` and ``-``, since it is spelled
``area:<name>`` in a unit key. Two areas whose patterns overlap are refused when
the store's config loads, naming both, so every path has one unit: one
pattern matching the other's text, read as a path (``docs/**`` beside
``docs/architecture/**``). An overlap no pattern text shows (``docs/*.md``
beside ``docs/x*``) is refused, naming both areas, when a path both match is
first resolved to a unit. ``lease_minutes`` is a whole number, at least 1. Any
other ``docs_lock`` key is refused. With no areas declared every path is its
own unit. The lock itself is ``core/doclock`` (overview).

**Built (ADR-014 D9, increment 4c-1; :need:`DEC_ADR_014_I4C1`).** With
``records.docs: store`` the docs gates read the store leg: ``docs.updated``
counts a store doc only when it was committed under a docs-lock span of its
unit that also holds a recorded read in it (or is new in that span), and
``docs.diagrams_current`` reads the store's changed docs. The privacy review
boundary scans the store leg too, with scope spelled store-relative: ``all``,
and each scope keyword whose path resolves into the store. A store project's
design states carry ``store.docs_lock_released`` (state model, the gates
table). Nothing here changes for a project with no store.

**Built (ADR-014 D9, increment 4c-2; :need:`DEC_ADR_014_I4C2`).**
``records.guidelines: store`` loads: the ruleset, the baseline, the
checklist, the overlays and the policy files that follow them are
store-relative and joined onto the store root. The guidelines gates read
them from the **policy tree**, the store's main checkout, and evaluate the
**change tree**, the session's tree in hand, which is the same tree only
for guidelines kept in the repository. Where the project's own level lives
is ``Manifest.location`` (``core/manifest.ManifestLocation``): the in-repo
``.claude/invariant.yaml``, the store's ``invariant.yaml`` for a store
project (its top level overlaid by the repository's ``store.repos`` block,
``ManifestLocation.level``), or the pointer alone. The readers of the base's
manifest (``guidelines.baseline_only_shrinks``, ``docs.mandate_kept``,
``docs.needs``' change, ``config home``, ``docs assess --plan``) read it
there rather than at ``.claude/invariant.yaml``. The user level is in no
base tree, so the guidelines' base reader takes its ``guidelines`` defaults
as they stand now, beneath the level it reads at the base, and resolves
``guidelines.baseline`` and ``guidelines.ruleset`` in the working
configuration's order (D3; :need:`DEC_ADR_014_B141`). A store's base is the
commit where the session's first docs-lock span began, or the store's HEAD
for a session that held none; a store manifest missing there fails. A store
project may set ``guidelines.baseline``; a project defined by a pointer
alone, with no store, still may not, since its baseline could come only
from the user level, which no base holds.

A ``store`` key other than ``repos`` and ``docs_lock`` is refused at load,
naming it. ``sync`` (D7) is its own top-level block ("A store's sync",
below), and ``privacy.store.scan`` (D8) lives in the store's ``privacy``
block ("A store's privacy screen", below).

**Built (:need:`ADR-016 <DEC_ADR_016>` D4, increment 2).** ``init``'s relocate offer
writes another repo ``paths.docs`` into ``.claude/invariant.yaml``, or, for a
store, ``records.docs: store`` with a store-relative ``paths.docs`` into the
store's ``store.repos.<identity>`` block (``core/stores.write_store_settings``).
A store file holding any comment is never rewritten, since the rewrite would
drop it: ``write_store_settings`` writes nothing and answers the YAML block to
merge in by hand, which ``init`` prints (and carries under ``--json`` as
``store_settings_by_hand``) before carrying on.
Because the paragraph above refuses a ``store`` record in an in-repo
manifest, the store choice makes a store project and writes no
``.claude/invariant.yaml``.

**Built (ADR-016 D7, increment 4).** ``docs adopt --mode in_place``
points ``paths.docs`` at a source under the repo root or the project's store
root, because a path key cannot be absolute; in a store project it writes
``records.docs`` too, naming the root the source lies under. ``--mode copy``
copies into the resolved docs location, repo or store, and writes the
receipt there. Both write this repository's own level: the in-repo
manifest, or its block in the store. Docs invariant creates go wherever
``paths.docs`` / ``records.docs`` resolves; there is no separate setting.

**Built (:need:`ADR-027 <DEC_ADR_027>` increment 1, :need:`DEC_ADR_027_D10`).**
``queue`` is a record type: the project's queue of work that runs next,
``paths.queue`` (default ``docs/queue.json``), ``repo`` or ``store``. It is
the one record with no default location of its own: when no level sets
``records.queue``, it takes ``records.backlog``'s value as the configuration
loads (``RECORD_FOLLOWS``), and ``config show`` names it ``default (follows
records.backlog)``. ``DEFAULTS`` therefore carries no ``records.queue``. A
store queue is data, like the backlog, so the docs lock never governs it
(``core/doclock.DATA_RECORDS``). ``store migrate --to store``, which moves
every other record, does not move the queue's file; a project that moves its
records keeps its queue by moving the file by hand. ``store migrate --to store
--records queue`` moves the queue alone into a data store (below).

**Built (:need:`ADR-035 <DEC_ADR_035>` increment 1;
:need:`DEC_ADR_035_D4`, :need:`DEC_ADR_035_D5`, :need:`DEC_ADR_035_D12`,
:need:`DEC_ADR_035_I1`).** An in-repo project may keep its queue in a
**data store** while its configuration, docs and backlog stay in the
repository. Its own level, ``.claude/invariant.yaml``, sets
``records.queue: store``, committed and reviewed like any record location;
the store is found through the user level by the repository's identity
("Finding the project", below), never named in the committed manifest,
since an absolute path there would carry one machine's home directory.

- ``DATA_STORE_RECORDS`` in ``core/manifest`` is the table of records an
  in-repo manifest may place in a data store, each with the decision that
  admitted it: ``queue`` alone (:need:`DEC_ADR_035_D4`). Another data
  record joins as one row and its own decision; a policy record
  (``docs``, ``guidelines``) never does. Any other ``store`` record in an
  in-repo manifest is refused at load, naming the table, ADR-035 and
  ``invariant store migrate --to store``, the route that moves every record.
- ``Manifest.data_store`` is the store as the lookup found it (a
  ``StoreLink``), and ``store_root`` is set from it, so
  ``store_record_paths`` joins ``paths.queue`` onto the data store's root
  and every ``store_root`` reader, each of which asks a record's location
  first, reads the queue there unchanged. ``paths.queue`` is
  store-relative, like any ``store`` record's path.
- ``Manifest.store`` keeps its meaning, "the configuration lives in a
  store", and stays ``None`` for an in-repo project: none of its readers
  (the docs lock, the landing's store leg, the sync, ``store migrate``, the
  questionnaire) sees a data store. ``Manifest.location`` is still the
  in-repo manifest.
- The data store contributes **no configuration level**: nothing of it is
  merged, and ``config show`` labels ``records.queue`` with the repository
  level that set it (``repo:.claude/invariant.yaml``) and prints the data
  store's path on a line of its own. The store's top level is the store's
  own: its ``privacy`` block screens the store's commits through its hooks
  (ADR-014 D8), and ``project`` and every other key there are not read for
  the in-repo project. No ``sync`` defaults are layered, since the
  configuration is not a store's.
- **A clone without the data store loads** (:need:`DEC_ADR_035_D12`). With
  no link for the identity (or no identity at all), or a link naming a
  folder that is absent, ``Manifest.data_store`` is ``None``, the queue's
  path key is left as written, and ``Manifest.unavailable_records`` maps
  ``queue`` to the reason and the command to run (``invariant store link
  <path>``). The readers' refusals are increment 2's: until it lands, a
  reader of the queue that does not ask ``unavailable_records`` still reads
  the repository's ``paths.queue``.

**Built (ADR-035 increment 3; :need:`DEC_ADR_035_D10`,
:need:`DEC_ADR_035_D11`, :need:`DEC_ADR_035_I3`).** ``invariant store migrate
--to store --records queue`` makes the move: planned first
(``core/storemigrate.plan_queue_to_store``), each refusal named; the store
leg written at once, a store with no remote whose ``invariant.yaml`` is
``version`` and ``store.repos.<identity>: {}``, its privacy hooks installed,
committed, and the user level linked; the repository leg a commit on a
parked ``chore``-lane session that sets ``records.queue: store`` in the
project's own level (a line edit, so the file's other bytes stay), deletes
``paths.queue`` and the plan page, and takes the starter's ``plan`` line out
of the docs index. Until that session merges, the in-repo manifest still
names ``repo`` and the main checkout reads its own queue. A project whose own
level already sets ``records.queue: store`` is told so, exit 0.

**Built (ADR-035 increments 4 and 5; :need:`DEC_ADR_035_D10`,
:need:`DEC_ADR_035_D13`, :need:`DEC_ADR_035_I4`, :need:`DEC_ADR_035_I5`).**
The merge of the move's session carries the queue's history and the main
checkout's working changes into the store under the queue's lock, and the
landing's page render runs there. invariant keeps its own queue this way:
its ``.claude/invariant.yaml`` sets ``records.queue: store``, so
``docs/queue.json`` and the plan page beside it live in its data store, and
the repository carries neither; the docs project no longer builds a plan
page.

What the oracle may start (ADR-027)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (:need:`ADR-027 <DEC_ADR_027>` increment 1, :need:`DEC_ADR_027_D12`).**

.. code:: yaml

   oracle:
     chain:
       queue: auto        # auto | propose | off: work from the queue
       backlog: auto      # auto | propose | off: backlog work, mirrored or the fallback (inc 5)
       hours: null        # null (always), or [start, end] in whole local hours
       daily_cap: null    # null: no cap (ADR-038); else chained starts a local day
       prompt: null       # a start's first prompt without a brief; null: the shipped one
       bind_wait: 600     # seconds a hand-over waits for its successor to bind (ADR-038); twice it bounds the oracle's own start (ruling 16)
       kill_after: 10     # seconds the hand-over's end and close-host wait after SIGTERM before SIGKILL (ADR-042)
       failover: 1        # further runnable entries a hand-over, or an idle chain's start, tries after one fails (ADR-042, ADR-038 D21)
       stall_after: 2     # hours without activity before a live session reads stalled (2b)
       mirror: true       # every open backlog item on the queue (increment 5)
       mirror_states: null  # null: each item machine's mirror role; or type -> states
       delivered_states: null  # null: each machine's delivered role; or type -> states (ruling 22)
       reproduce_first: true  # a filed bug's entry starts a reproduction first
       reproduce_prompt: null  # that start's first prompt; null: the shipped one
       health_after: 14400      # seconds a live session runs before the oracle's health check (ADR-038)
       health_reply: 900        # seconds the health check waits for the session's report
       end_window: chained      # chained | all | off: whose final landing ends its window (ADR-031)
       end_window_wait: 10      # minutes, plus 120 s, the chain step lets an ending window end

``queue`` and ``backlog`` say what the oracle may do with work from each
source: start it and notify (``auto``), offer it for one tap (``propose``), or
leave it to the user (``off``). ``hours`` bounds ``auto``: outside
``[start, end)``, which wraps past midnight when ``start`` is the later hour,
an ``auto`` start waits, never proposed (ADR-027 ruling 24); ``propose`` is a
mode only the user sets. Whole hours, so no clock time is
written in a configuration file. Refused at load, naming the key: a mode
outside the three, ``hours`` that is not two different whole numbers from 0
to 24, and any other key under ``oracle`` or ``oracle.chain``. Increment 1
reads these in ``invariant oracle next``; increment 2's chain step acts on
them.

**Built (increment 2,** :need:`DEC_ADR_027_D16`, :need:`DEC_ADR_027_D19`\ **).**
``daily_cap`` is null or a whole number of at least 1: the chained starts the project
may make in one local calendar day; it holds an ``auto`` start, never a
proposal or a start the user asks for. Since ADR-038 increment 1 it is null
by default, no cap (:need:`DEC_ADR_038_D4`, :ref:`ruling 13
<adr-038-ruling-13>`), and when set it withholds a finished session's
hand-over too. ``prompt`` is the first prompt of a
start whose entry has no brief, a template naming ``{ref}``, ``{title}`` and
``{entry}``. ``triage_prompt`` was withdrawn by ADR-038 ruling 5
(:need:`DEC_ADR_038_D3`): a failure queues no triage, and a manifest that
still names it is refused at load, naming the ruling. ``{retry}`` is retired
(ruling 23, :need:`DEC_ADR_027_D77`), and a template naming it is refused at
load. ``prompt`` is one line (it becomes a first prompt);
null takes the shipped sentence (``DEFAULT_CHAIN_PROMPT``), and any other placeholder, a format spec, an
unbalanced brace or a line break is refused at load. A literal brace is
doubled. Every shipped default, ``DEFAULT_REPRODUCE_PROMPT`` too, opens with
"First run invariant session start <task>, invariant session isolate
--execute and invariant session plan add": a chained window binds only to the
session it starts itself (BUG_158, :need:`DEC_ADR_027_D62`). Since ADR-042
increment 2 (BUG_192, :need:`DEC_ADR_042_D8`) each also says that when the
task's session already exists, the window runs ``invariant session resume
<its name>`` instead, which binds it. A project's own
template is taken as written, so it must carry that step too.

**Built (ADR-038 increment 1,** :need:`DEC_ADR_038_D2`,
:need:`DEC_ADR_038_I1`\ **).** ``bind_wait`` is the seconds, a whole number
of at least 1 (default 600), a finished session's hand-over waits for its
successor's invariant session to bind before it closes that window and
launches once more. A continuation's prompt is the shipped
``DEFAULT_CONTINUE_PROMPT``, naming ``{session}``, which opens with
``invariant session resume``; it is no setting.

**Built (ADR-042 increment 1,** :need:`DEC_ADR_042_D2`,
:need:`DEC_ADR_042_I1`\ **).** ``kill_after`` is the seconds, a whole number
of at least 1 (default 10), the hand-over's end waits for the finished
window's ``claude`` to exit after its SIGTERM before it sends SIGKILL to that
one process. It acts only once the successor is bound and every guard of
the end holds; a window the person typed into is asked, never killed. Since
ADR-042 ruling 9 the page's confirmed Close, ``oracle close-host``, waits the
same seconds before its SIGKILL, read from the project the command runs in.
A boolean, zero, a fraction or text is refused at load.

**Built (ADR-042 increment 3,** :need:`DEC_ADR_042_D10`,
:need:`DEC_ADR_042_I3`\ **).** ``failover`` is how many further runnable
entries, a whole number of at least 0 (default 1), a finished session's
hand-over tries after an entry fails, before it leaves the chain idle and
says how to start it; 0 stops at the first failure. A boolean, a negative
number, a fraction or text is refused at load.

**Built (increment 2b,** :need:`DEC_ADR_027_D26`\ **).** ``stall_after`` is
the hours, a number above 0, that a live session may go with no transcript
activity, record change or commit before the oracle's ``stalled`` signal is
raised on it (:ref:`ruling 11 <adr-027-ruling-11>`); ``0.5`` is half an hour.
A boolean, zero, a negative number or text is refused at load.

**Built (increment 5,** :need:`DEC_ADR_027_D45`, :need:`DEC_ADR_027_D49`,
:need:`DEC_ADR_027_D50`\ **).** The whole backlog reaches the chain
(:ref:`rulings 18 to 20 <adr-027-ruling-18>`), on by default in every project:
``backlog`` is ``auto``, and governs the entries the backlog mirror writes as
well as the fallback. ``mirror`` puts every open item in a mirrored state on
the queue, once, by backlog rank; ``mirror_states`` names those states per
item type (``{bug: [filed, reproduced]}``), a type it leaves out not mirrored,
and null takes each machine's ``mirror`` role (the shipped bug machine
``filed`` and ``reproduced``, ideas ``proposed``, ``accepted`` and
``in_progress``). ``reproduce_first`` starts an entry naming a bug in a
``reproduce`` state (``filed``) with ``reproduce_prompt``, a template naming
``{ref}``, ``{title}``, ``{entry}`` and ``{attempt}``, null for
``DEFAULT_REPRODUCE_PROMPT``. Refused at load, naming the key: ``mirror`` or
``reproduce_first`` that is not a boolean, ``mirror_states`` that is not null
or a mapping of ``idea`` or ``bug`` to a non-empty list of state names, and a
``reproduce_prompt`` the prompt rules above refuse. A state the machine does
not have, or a terminal one, is refused when the mirror runs, since a
project's own machine is read then. A project opts out of any of it here:
``mirror: false``, ``backlog: propose`` or ``off``, ``reproduce_first: false``.

**Built (ruling 22, IDEA_082,** :need:`DEC_ADR_027_D66`\ **).**
``delivered_states`` names, per item type, the states in which a queue entry
waiting on an item of that type is met (``{bug: [fixed, verified, closed]}``);
a type it leaves out takes its machine's ``delivered`` role, and null takes
each machine's role (the shipped idea ``done``, the bug ``fixed``,
``verified`` and ``closed``). Refused at load as ``mirror_states`` is: not
null or a mapping of ``idea`` or ``bug`` to a non-empty list of state names.
A state the machine does not have is refused when the wait is read; unlike
``mirror_states``, a terminal state is allowed, since finishing is what it
names.

**Withdrawn (ADR-038 increment 2,** :need:`DEC_ADR_038_D7`\ **).** The
``close_*`` settings below went with ruling 21's ask: a manifest that still
names ``close_ask_after``, ``close_ask_again``, ``close_asks`` or
``close_answer_within`` is refused at load, naming the withdrawal, as
``triage_prompt`` is; ``invariant doctor`` and every other command say so
when they load the manifest. Until then, a landed
chained session's window was asked whether it may close once it had been quiet
``close_ask_after`` minutes; after a "not yet" it is asked again
``close_ask_again`` minutes later, ``close_asks`` times in all; and an ask
with no answer within ``close_answer_within`` minutes goes to the user with
Close and Leave open. The three times are minutes, numbers above 0;
``close_asks`` is a whole number of at least 1. A boolean, zero, a negative
number or text is refused at load. They are read when the window lands, so a
change applies from the next one.

**Built (ADR-038 increment 2,** :need:`DEC_ADR_038_D9`,
:need:`DEC_ADR_038_I2`\ **).** ``health_after`` is the seconds, a whole number
of at least 1 (default 14400, four hours), a live session may run since its
window started, or since its last health check, before the oracle types one
health check into its window; ``health_reply`` is the seconds, a whole number
of at least 1 (default 900), the check waits for the session's ``session
report`` before it notifies the user. A boolean, zero, a negative number,
a fraction or text is refused at load. The chain step reads them per project
on each check.

**Built (ADR-031 increment 1,** :need:`DEC_ADR_031_D3`\ **,**
:need:`DEC_ADR_031_I1`\ **).** ``end_window`` says whose final landing (the
teardown of a session with no deliverable open) ends its own Claude window:
``chained`` (the default), only the session bound to the project's
``current`` chained start in the oracle's ledger, read without its lock, a
ledger that cannot be read or no oracle home reading as not chained;
``all``, every final landing, hand-started and handoff-opened sessions
included; ``off``, none, leaving ruling 21's ask as the only way a landed
chained window closes. ``end_window_wait`` is, since increment 6
(:need:`DEC_ADR_031_D15`), the chain step's bound only: an ``ending`` window
not gone ``end_window_wait`` minutes plus 120 s after its landing falls back
to watching (:need:`DEC_ADR_031_I2`). The landing closer no longer reads it;
it ends the window ``CLOSE_DELAY_SECONDS`` after the teardown unless the
person typed in it. A number above 0. Anything else for either, a boolean included, is refused at
load. Both are read by ``session teardown`` into the landing record, so a
change applies from the next landing; the user level may set them for every
project in the usual layering.

The machine's own limits are not a project's: ``chain.machine_cap`` (unset,
no cap, since ADR-038 increment 1; :need:`DEC_ADR_038_D4`), the most chained
sessions live at once across every project, and
``chain.weekly_usage_max`` (default 95, increment 2b,
:need:`DEC_ADR_027_D25`), the plan's weekly usage in percent at or above
which nothing starts or is proposed on its own, are a top-level block of the
user level, ``~/.invariant/config.yaml``, beside ``defaults`` and ``repos``:

.. code:: yaml

   chain:
     machine_cap: 10
     weekly_usage_max: 95

Any other key under ``chain``, a cap that is not a whole number of at least
1, or a weekly maximum that is not a percentage above 0 and at most 100, is
refused naming the file.

The Recent reviews window (ADR-040)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (ADR-040 increment 3, :need:`DEC_ADR_040_I3`).**

.. code:: yaml

   oracle:
     reviews:
       days: 14     # the landings the oracle page's Recent reviews shows, in days

``days`` is how far back the oracle page's Recent reviews feed reaches for
this project's landings: a whole number of at least 1, refused at load
otherwise, naming the key. It resolves through the levels as ``oracle.chain``
does (the user's ``defaults:``, the store, the repository), so each project's
window is its own; any other key under ``oracle.reviews`` is refused.
Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`) the feed is the Reviews
screen, and the window is how far back it counts.

Agents: the library, the project's own, and overlays
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``agents.library`` lists the shipped agents an install writes (ADR-012, the A6
ruling 11, A6 increment 3): ``init``, ``agents install``, ``assets install``,
``doctor``'s agent rows and ``uninstall --remove-assets`` all read that list
through the one install plan. Leaving a shipped agent out means the library
stops managing it, and ``doctor`` no longer reports it absent. ``agents.local``
names the project's own agents; nothing the library runs touches them, so a
project can drop a shipped agent from ``library`` and own one of that name
under ``local``.

``agents.overlays`` amends a library agent without editing its installed copy
(ADR-012 D8, the A6 rulings 4 to 6). Each entry maps an agent to a YAML file
in the project, read only because it is named there; ``docs/agents/<name>.yaml``
is the convention, and no location is read by default. The file is a
``version: 1`` mapping with an ordered ``operations`` list, each against a
section anchor (``invariant agents show <name> --sections`` lists them):

.. code:: yaml

   version: 1
   operations:
     - append: phase-1            # to the section's end
       text: |
         Also read docs/architecture/payments.md.
     - insert_after: phase-2      # a new section with its own anchor
       id: house-rules
       text: |
         ## House rules
         ...
     - replace: phase-8
       text: |
         ...
     - description_append: Also files work items.

An overlay changes body sections and the description and nothing else, so
``capabilities``, ``model``, ``tools``, ``tier``, ``name`` and ``roles`` are refused by
name, and the refusal of ``tier`` names ``agents.tiers`` as the route. It is policy
(ADR-012 D10), so a path exempt from session isolation is
refused like one outside the project. The install refuses a bad overlay
before writing anything, naming each problem with its fix: an unknown key or
operation, an anchor the agent does not carry (naming the nearest real one),
an inserted id that is already a section, a missing file, and a privacy
finding in the merged text. The installed file's marker records the source's
digest, the overlay's and the body's own, so an install says which of the
library, the overlay or the renderer moved (cli.md, "A managed file the
operator has edited").

**The judge role.** ``agents.roles.judge`` (ADR-040 D6, :need:`DEC_ADR_040_I2`) is empty by
default, and the shipped ``guideline-judge`` is in ``agents.library``, so an
install writes the judge everywhere and arms it nowhere. Setting
``agents.roles.judge: [guideline-judge]`` at any level arms it: in the
project's manifest, its store block, or the user's ``defaults:`` for every
project. Then ``guideline-judge`` records the guideline verdicts,
``compliance-reviewer`` records none and lands, ``agents.judge_agent_ran``
holds the landing (``block`` in ``standard`` and ``strict``), and the
oversight paragraph's verdicts line says that the agent that records
verdicts does not land the change, once ``guidelines render`` has run. Left
empty, nothing changes: the gate is N/A and the review agent judges.
``init`` does not set it, since ``init`` installs no agents unless asked.
A project rolls out with ``invariant agents install``, the role set, then
``invariant guidelines render``.

Drift between these keys and what is installed is a rule,
``agents.rendered_current`` (ADR-012 D8, the A6 ruling 10, A6 increment 4),
and it has no key of its own. It reports every agent ``agents.library`` lists
whose installed copy is not what the host would render now from its source
and its overlay: absent, older (naming the input that moved), edited locally
(naming the overlay fix) or unreadable. A copy differing only in its tier
hint is not among them (see below). It asks the install plan ``agents install --dry-run`` prints, which the CLI supplies from the adapter for
``host.kind``, so a kind with no adapter makes it N/A and keeps it off the
landing. It warns in every profile, and ``enforcement.rules`` retunes it like
any rule. A manifest naming it loads only on a build that registers it.
``doctor``'s ``library agents current`` row is its verdict.

``agents.tiers`` and ``host.tier_map`` are the capability hints (ADR-012 D9, the
A7 rulings 1, 4 and 14). A tier is one of ``light``, ``standard`` or ``deep``. They
are names with no order, so nothing can ask for "at least deep". An agent's
source may state a default, and ``agents.tiers`` is the operator's override of it
for a library agent. A local agent is the project's own file, so it takes no
entry. ``host.tier_map`` turns a tier into this host's own choice:

.. code:: yaml

   host:
     kind: claude_code
     tier_map:
       deep: <your host's name for it>

The value is one line of text the engine never interprets, and core holds no
list of model names. The map ships empty, so every agent runs on the host's
default until an operator says otherwise. No gate reads either key.

The host resolves each library agent when it builds the install plan: ``agents.tiers``,
then the source's tier, then none, and that tier through ``host.tier_map``. The
value becomes one ``model`` line after ``tools:`` in the installed file, and it is
the only line the hint changes. A tier with no map entry, or no tier at all,
writes no line, so an empty map leaves the render alone. A value is written bare
where it reads back as itself and as a double-quoted scalar where it would not,
so ``x: y`` keeps the frontmatter valid (ADR-012, "As built: A7 increment 2"). The same
tier also selects the agent's effort level through ``host.tier_effort``, else
the adapter's entry for it, written as one ``effort`` line after the ``model``
line, or after ``tools:`` where there is none; an agent with no tier writes
none (ADR-039 D4, :need:`DEC_ADR_039_I1`).

**The window model and the forbidden list** (:need:`DEC_ADR_030_D2` to
:need:`DEC_ADR_030_D7`). ``host.window_model`` is the model every window
invariant opens runs on: ``oracle start-session``, chained, triage and
reproduce starts, the dashboard's terminal step and ``session handoff`` all
pass it to the host as ``--model``, unless the person chose one at a start,
or the queue entry the window is launched for names one (its ``model``,
verified at the launch when it stands at or above the user's minimum model,
:need:`DEC_ADR_037_D26`).
``host.forbidden_models`` lists the models no development may run on: a
window or a dispatch asking for one is refused, and a design, review or repro
agent the audit observed on one fails the gate its work would satisfy. An
entry forbids every model whose name holds it, ignoring case. Both are null in
the engine's defaults, which means the host adapter's own (``opus`` and
``[haiku]`` for Claude Code), so core holds no model name; ``[]`` forbids
nothing. Both resolve at the user level like any key, so one ``defaults:``
entry in ``~/.invariant/config.yaml`` covers every project.

**The effort levels** (:need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_D4`,
built by :need:`DEC_ADR_039_I1`). Effort joins the model.
``host.window_effort`` is the level every window invariant opens runs at:
the same windows that carry ``--model`` carry ``--effort <level>``, unless
the person chose a level at a start (``oracle start-session --effort``).
``host.tier_effort`` maps a tier to the level its agents run at, rendered
as each tiered agent's ``effort`` line beside its ``model`` line, so an agent
no longer inherits its parent's level. Both are null in the engine's
defaults, which means the host adapter's (Claude Code: ``high``; ``deep:
high``, ``standard: medium``, ``light: medium``), and a ``tier_effort`` that
leaves a tier out takes the adapter's entry for it. Both resolve at the user
level like any key. A value is one line of text whose meaning is the host's:
Claude Code knows ``low``, ``medium``, ``high``, ``xhigh`` and ``max``,
lowest first, and a launch, an agent render and ``doctor``'s ``effort
levels`` row refuse any other, naming them. Core holds no level name, so
the manifest judges only the shape.

**The launch host** (:need:`DEC_ADR_042_D3`, built by
:need:`DEC_ADR_042_I4`). ``host.launch`` is where every window invariant
opens runs: ``tmux``, the default, a detached tmux session named
``invariant-<name>`` that ends with its Claude and is reached through Remote
Control or ``tmux attach``; or ``terminal``, a new Terminal window whose tab
closes itself (ADR-031 D16). It is read at the root the window opens in,
over the user level, like ``host.window_model``, so one ``defaults:`` entry
covers every project. Which launch hosts exist is the CLI's answer: a launch
with any other value is refused, naming them, before anything is written;
one with ``tmux`` and no ``tmux`` on ``PATH`` is refused naming ``brew
install tmux``. Since :need:`DEC_ADR_042_I7`, ``doctor`` has a ``tmux`` row
where it resolves to ``tmux`` (found with its version, or missing with that
fix, warning), and an interactive ``init`` asks before running ``brew
install tmux``.

**Accepted, not yet built (ADR-039 increments 2 to 4).** ``effort.kinds``,
the level a kind of work raises a window and its deep-tier agents to, never
lowering one (:need:`DEC_ADR_039_D2`; Claude Code: ``adr: max``, ``design:
xhigh``); and a design agent's run recorded below its required level failing
``agents.design_agent_ran`` at ``block`` (:need:`DEC_ADR_039_D6`).

A copy nobody touched that differs from today's render only in those lines, its
``model`` and ``effort`` lines, reads ``tier hint moved``. It is not drift: ``agents.rendered_current`` and ``doctor``'s
``library agents current`` row read it as current, while ``agents install`` still
applies it and says so, and ``doctor``'s ``agent tier hints`` row, outside any gate,
names it. A model line edited by hand breaks the copy's witness and reads as
edited locally, and the fix names these two keys as the route, because an overlay
may not carry a model.

Generated files are declared, and never exempt
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``guidelines.checklist`` is the first key of a third kind (ADR-012 ruling 13).
A declared store is writable because it is exempt from session isolation.
A generated file is writable only by the command that generates it, and it is
**never** exempt: a render is a policy projection and is reviewed on the
session's branch like any edit (cli.md, Conventions). ``guidelines render``
therefore refuses a target that ``session.exempt_paths`` or a declared store
would exempt, through the same ``is_exempt_path`` the isolation rules ask. It
also refuses a target that is the ruleset itself, a suffix that disagrees
with ``docs.format`` (``.md`` for markdown, ``.rst`` for sphinx), and an existing
file at the target that carries no ``invariant-managed`` marker, which render
did not write.

``guidelines.instruction_files`` is the second key of that kind, with one
difference: an instruction file is the project's, and only the managed block
inside it is generated. Render rewrites the text between the block's markers
and nothing else, never inserts a block without ``--insert``, and skips a block
edited by hand unless ``--overwrite-local`` (cli.md, Guidelines). It refuses an
instruction file that is exempt, outside the project, not markdown, or the
ruleset or checklist itself. A null value is the host adapter's default, and
an empty list means no instruction file at all (BUG_161): render writes the
checklist and no block, and the drift rule checks the checklist alone. That is
how a project whose host default is exempt from isolation (a ``CLAUDE.md`` in
``session.exempt_paths``) renders at all, so the refusal for an exempt default
names ``instruction_files: []`` as its fix. The
CLI supplies it from the adapter for ``host.kind``, on the rule context, to the
pipeline domain and to the oracle's gate cache, because nothing below the CLI
imports a host, and a host kind with no adapter has none. The drift rule,
``guidelines.generated_current``, reads both keys through the same render plan
``guidelines render`` writes from, so it judges exactly the outputs render
would write. These files are also where the always-layer warning looks (A5
increment 4): with ``always`` rules in the ruleset and no block in any of them,
``doctor`` warns and the drift rule notes it, naming the files and
``invariant guidelines render --insert guidelines/index``; with no file to look
in, the fix names this key. An explicit empty list is the one exception: the
project chose no standing block, as under ``records.agents: local``, so there
is no warning and the turn index carries the always rules by design.

``guidelines.baseline`` is the third key of that kind (A3 increment 5,
ADR-012 D6). It is the ratchet's record: one line per (rule, path,
fingerprint) with a count, ``rule-id  path  fingerprint  count``, where the
path is everything between the first field and the last two, so a path with
spaces still parses. A line is a comment only when its first non-blank
character is ``#``. Null means no baseline, and every pattern or boundary
finding is new (DN-1). A configured path whose file does not exist is an
error. The file is read in full or not at all, like ``coverage_baseline``: a
line with fewer than four fields, a fingerprint that is not twelve lowercase
hex digits, a count that is not a positive integer, an entry recorded twice
(after the path is normalised), a path outside the project, a rule the
ruleset lacks, and a rule that is not pattern or boundary (DN-4: a cochange
finding has no fingerprint) each fail every gate that reads it, never a
smaller record. So does a path isolation exempts, because a baseline anyone
could widen unreviewed is a relaxation of every rule. Only ``guidelines baseline --record`` and ``--prune`` write it, and the engine never writes it at
the landing. It refuses a target that is the ruleset, the checklist, an
instruction file or a registry, outside the project, or exempt, and text
with a privacy finding (cli.md, Guidelines). It carries no managed marker.

The baseline only shrinks (A3 increment 6, ADR-012 D6).
``guidelines.baseline_only_shrinks`` compares it with the base branch's
committed copy, read through git at the merge base, at the path the base's
own manifest gives for ``guidelines.baseline``. Changing the key to a new file
is therefore compared with the old file, not with nothing. An added entry or
a raised count fails, unless the base configured no baseline, or the entry's
rule is absent from the base's ruleset or has a different ``applies_to``,
``check`` or ``exceptions`` there (DN-6). A stale entry, one for a touched file
recording more findings than the file now holds, fails it too, with
``invariant guidelines baseline --prune`` as the fix (DN-5). An entry follows a
rename git detects, and ``--prune`` rewrites its path (DN-7). A base copy that
does not parse, or that git cannot read, fails the rule rather than admitting
everything. It blocks in every profile, is N/A with no ruleset or no
baseline, and is injected at the landing only when both are configured.

A sweep cadence
~~~~~~~~~~~~~~~

A consuming project ruled that a change never runs the whole test suite or
whole-scheme coverage: the full suite runs once a week, and whatever it finds
becomes a work item. ``methodology.gates.schedule`` is how a project says so
(ADR-010). With ``cadence_days`` set, the gates named in ``gates`` stop demanding
whole-run evidence per change:

+--------------------------+-------------------------------------------+
| Gate                     | Per change, when scheduled                |
+==========================+===========================================+
| ``coverage.meets_floor`` | Every touched source file outside         |
|                          | ``held_paths`` is ADVISORY: named with    |
|                          | its scoped figure, "not measured" or "no  |
|                          | coverage row", never failing. A scoped    |
|                          | figure is a lower bound (one file read    |
|                          | 65% scoped against 97% whole-scheme), so  |
|                          | holding it to the floor would block on a  |
|                          | number known to read low. A change with   |
|                          | nothing held needs no coverage run at     |
|                          | all.                                      |
+--------------------------+-------------------------------------------+
| ``test.all_pass``        | The same logic over the last recorded     |
|                          | run, which is now a scoped one. A red     |
|                          | scoped run still fails: it is a real red, |
|                          | not an under-reading. A green one passes, |
|                          | saying the whole suite is on the cadence. |
+--------------------------+-------------------------------------------+
| ``build.passes``         | N/A, naming the cadence and the last      |
|                          | sweep: the ``targets`` matrix builds on   |
|                          | every sweep (ADR-041 D2, "The targets     |
|                          | block"). A change touching ``held_paths`` |
|                          | still owes its build, judged as before.   |
+--------------------------+-------------------------------------------+

``held_paths`` is the exception a project keeps for itself. A touched file under
one of its globs is held exactly as before, and its evidence must be a FULL
run: ``coverage.meets_floor`` fails on a scoped coverage run for it, and a
scheduled ``test.all_pass`` fails on a scoped green. A run record says which it
was — ``selectors`` and ``scope`` on every ``test_runs`` entry and on
``coverage_run`` — and a record from before the field existed is not taken as
proof of a full run.

The advisory files go through the one split ``coverage_advisory_paths`` uses
(``core.rules._split_advisory``), each carrying its reason, so the two ways of
making the floor advisory cannot drift. ``sweep.no_full_run`` (``warn`` in
``standard`` and ``loose``, ``block`` in ``strict``) reports a full run made on a
change anyway, at ``pipeline test`` and ``pipeline coverage`` without a selector
and at the hook on a shell call; a change touching a held path owes one, and
is not reported. ``invariant sweep run`` holds the gates: it runs the whole
suite on the cadence and files what is new (cli.md, "Sweep"); its records are
committed under ``paths.sweeps``.

``sweep.fresh`` says how old that evidence is (ADR-010 D6). With a cadence it
warns when no sweep is committed on the base branch, or when the last one is
older than ``cadence_days + grace_days`` (``grace_days`` 3 by default, so a weekly
sweep is called stale after day 10), naming the age and the sweep's commit;
its clean verdict names the age too. ``core/machines`` injects it beside each
scheduled gate by gate id, so every transition carrying one reports it; it is
also evaluated by ``invariant check`` and summarised in a ``doctor`` row. It is
``warn`` in every shipped profile and can only be ``warn`` or ``off``: a stale sweep
never stops a change, and the manifest refuses ``block`` or ``ask`` (Validation,
below). Under a scheduled floor the advisory verdict also names, for each
touched file, the last sweep's figure and commit.

**Accepted, not yet built (:need:`ADR-015 <DEC_ADR_015>` D5).** The cadence can also be triggered by
a measurement. With ``trigger: measured`` (the default stays ``declared``), the
named gates are scheduled while the median of the last ``measure_runs`` full
runs (five) exceeds ``full_run_budget_seconds``, and return to per-change below
``return_margin`` (80%) of it. The per-change run must then cover the
adapter's ``related_selectors``, and a change to an adapter's ``global_inputs``
owes a full run. Full runs gain ``duration_seconds`` on their records.
Increment 4 of ADR-015 builds it.

The build gate
~~~~~~~~~~~~~~

**Built (:need:`ADR-041 <DEC_ADR_041>` D1, D2's timeout, increment 1,
:need:`DEC_ADR_041_I1`).** ``commands.build`` (``commands.<eco>.build`` for a
further ecosystem) is the one fast build a change owes. A declared ecosystem's
build is **armed** only when its key is set at a configuration level, the
user's, a store's or the repository's, which is the value's provenance as
``config show --provenance`` prints it (``Manifest.set_by_configuration``,
``core/builds.arming``). An adapter's default (the node adapter's ``npm run
build``, swift_xcode's ``xcodebuild ... build``, sphinx's HTML build) arms
nothing, so a project relying on one lands exactly as before.

.. code:: yaml

   commands:
     build: uv build              # the repository level sets it: python is armed
     node:
       build: npm run build       # set here too: node is armed, recorded apart
   methodology:
     gates:
       build_timeout: 600         # seconds; null (the default) is no bound

- **Recorded.** ``invariant pipeline build`` runs each armed build, one after
  another, and records each in the pipeline's ``build_runs`` (``state_model.rst``,
  the pipeline domain). ``--ecosystem`` runs one.
- **Held.** ``build.passes`` rides the landing entry of every lane that lands
  code (``tdd``, ``bugfix``, ``chore``, ``spec-first`` and a project lane of
  the same shape, never ``docs`` or ``docs-project``). For each armed
  ecosystem it reads the latest build over the tree in hand: passed with no
  hazard is clean; red, timed out or carrying a hazard fails; none, or one
  from before the last edit, fails as missing with the fix ``invariant
  pipeline build``. It is N/A, by name, when nothing is armed, and when every
  file the change touches lies outside the project's code: under a path a
  record key holds (``RECORD_PATH_KEYS``: the docs, the backlog, the
  guidelines records, memory, reports, sweeps, the queue) or in the docs
  project. A manifest, a test, a dependency file or a platform folder is code.
- **The timeout.** ``methodology.gates.build_timeout`` is a positive number of
  seconds or null; anything else is refused at load. A build past it is
  stopped, its process group killed (``run_command``'s timeout), and recorded
  red with ``timed_out: true``. It is never owed.
- **Level.** ``block`` in ``standard`` and ``strict``, ``warn`` in ``loose``.
  Lowering it is a loosening (``enforcement.rulings``).
- **On the cadence.** ``build.passes`` may be scheduled
  (``methodology.gates.schedule.gates``, ADR-041 D2, :need:`DEC_ADR_041_I3`).
  Then a change owes no build unless it touches ``held_paths``, the verdict
  naming the cadence and the last sweep, and the sweep's ``targets`` matrix
  holds the builds ("The targets block", below). The schedule is refused when
  no target carries a ``build``, or when an armed ecosystem has no target of
  its own carrying one.

invariant sets no ``commands.build``, so the gate is N/A in this repository.

The lint gate
~~~~~~~~~~~~~

**Built (:need:`ADR-041 <DEC_ADR_041>` D5, increment 2,
:need:`DEC_ADR_041_I2`).** ``commands.lint`` (``commands.<eco>.lint`` for a
further ecosystem) is armed exactly as a build is: only where a configuration
level, the user's, a store's or the repository's, sets it, never by an
adapter default (``core/builds.arming(manifest, "lint")``).

.. code:: yaml

   commands:
     lint: uv run ruff check .        # the repository level sets it: python is armed
     node:
       lint: npm run lint             # node is armed too, recorded apart

- **Recorded.** ``invariant pipeline lint`` runs each armed lint, one after
  another, and records each in the pipeline's ``lint_runs`` with the findings
  its adapter read (``state_model.rst``, the pipeline domain). ``--ecosystem``
  runs one. A lint has no timeout.
- **Findings.** The ecosystem's adapter reads what the tool printed into
  findings by path, line and code (``lint_findings``): ``python`` reads
  ruff's full and concise formats, ``dart`` and ``flutter`` read ``dart
  analyze``'s and ``flutter analyze``'s lines. A path is made
  project-relative, and one outside the project is dropped. Output a reader
  cannot account for, an adapter with no reader, and an empty list from a
  run that exited non-zero all leave the findings unread.
- **Held.** ``lint.clean`` rides the landing entry beside ``build.passes``,
  in the same lanes, with the same N/A: nothing armed, a change touching
  nothing, or one touching only the docs, the records and the stores. For
  each armed ecosystem it reads the latest lint run over the tree in hand.
  With findings read, it fails on each finding in a file the change touches,
  naming path, line and code, and reports the rest without failing them.
  With findings unread, the exit status decides. None, or one from before
  the last edit, fails as missing with the fix ``invariant pipeline lint``.
- **Level.** ``block`` in ``standard`` and ``strict``, ``warn`` in ``loose``.
  Lowering it is a loosening (``enforcement.rulings``).

invariant sets ``commands.lint`` at its repository level (``uv run ruff
check .``), so python is armed here and every landing of a lane that lands
code owes a ruff run over the tree in hand. Ruff's findings in files the
change does not touch are reported only; a file the change touches must be
clean of them.

The targets block
~~~~~~~~~~~~~~~~~

**Built (:need:`ADR-041 <DEC_ADR_041>` D3, D4, increment 3,
:need:`DEC_ADR_041_I3`).** ``targets`` is the sweep's build matrix. It is a
top-level key, never under ``commands``, so a mapping under ``commands`` is
still only an ecosystem's block (ADR-013). ``commands.build`` stays the one
fast build a change owes; a target that is also the fast one is written
twice.

.. code:: yaml

   targets:
     macos:
       build: flutter build macos
       integration: flutter test integration_test -d {macos_device}
       device: "{macos_device}"
     windows:
       build: tool/vm_windows.sh build      # the project's own runner
       integration: tool/vm_windows.sh integration
       owed_exit: 75                        # the runner's "cannot start"
       timeout: 5400                        # seconds; null is no bound

- **Keys.** A target id matches ``[a-z][a-z0-9_-]*``. ``build`` and
  ``integration`` are command templates, filled as a command is (``vars``,
  ``discover``, ``{result_bundle}``; ``Manifest.target_command``); either may
  be null, not both. ``ecosystem`` names a declared ecosystem, the primary by
  default, and picks the adapter that reads the integration leg.
  ``owed_exit`` is an exit code from 1 to 255, never 126 or 127, and
  ``timeout`` a positive number of seconds or null. ``device`` is one
  placeholder, ``"{name}"``, that ``vars`` or ``discover`` fills, so a device
  is discovered rather than written down, and at least one of the target's
  leg templates must carry it (ADR-041 D6, :need:`DEC_ADR_041_I6`). A leg whose
  template carries it is not read for a device; a leg without it, and a
  target with no ``device``, falls back to its adapter's reading of the
  resolved command.
- **Refused at load**, each naming the key: a ``targets`` or target body that
  is not a mapping, an unknown key, a bad id, both legs null, a leg that is
  neither a non-empty string nor null, an ecosystem the project does not
  declare, an ``owed_exit`` of 0, 126, 127, outside 1 to 255 or not a whole
  number, a timeout that is not a positive number, and a placeholder neither
  ``vars``, ``discover`` nor ``result_bundle`` fills, a leg with a lone brace
  that could never be filled (``{{`` writes a literal one), and a ``device``
  that is not one such placeholder or that no leg template carries. So a typo cannot
  load as a silent nothing (BUG_050's shape). ``targets: {}`` declares no
  matrix.
- **Run on every sweep.** After the suite and the removal matrix, ``sweep
  run`` runs each target's ``build`` and then its ``integration``, each alone,
  through the shared seam, bounded by the target's ``timeout``. Exit 0 is
  ``pass``; the target's ``owed_exit`` is ``owed``; any other exit, a
  timeout, or a command that cannot be formed or started is ``fail``. A build
  passes only without a hazard, on its output or its command; an integration
  leg only when its ecosystem's adapter reads it passed, with no hazard and
  not zero tests. A
  red or owed build leaves its integration leg ``unfilled``; a target with no
  build runs its integration leg directly. Legs get no flaky re-runs, and the
  cadence does not choose which legs run (``state_model.rst``, the sweep
  domain).
- **Owed.** A runner exits with ``owed_exit`` when it cannot start what the
  leg needs, such as an expired VM image. invariant never decides "owed"
  otherwise. An owed leg files nothing and is named in ``sweep run``'s
  output on every sweep that records it; ``sweep.fresh`` warns once it has
  been owed longer than ``cadence_days + grace_days``.

Several ecosystems
~~~~~~~~~~~~~~~~~~

A project may declare more than one ecosystem, ``ecosystems: [python, node]``
for a Python package with a web front end under ``web/``. The first is the
**primary**, and the two halves of the engine treat the list the same way
(ADR-013):

- **Classification stacks.** Every declared adapter is asked whether a path
  is a test, source or inert file, and the first with an opinion answers.

- **Commands are per ecosystem.** The flat ``commands.*`` keys are the
  primary's. Every further ecosystem keeps its own under
  ``commands.<ecosystem>``, with the same command names, filled by its adapter
  and overridden key by key by the manifest:

  .. code:: yaml

     commands:
       test: uv run pytest
       test_one: uv run pytest {selector}
       node:
         test_one: npx vitest run {selector}

- **A scoped run goes to the ecosystem that owns its selectors**, and that
  ecosystem's command runs it and that ecosystem's adapter reads it:

.. mermaid::

   graph TD
       R["pipeline test / pipeline coverage"] --> S{"selectors given, and<br/>more than one ecosystem declared?"}
       S -- no --> P["the primary: flat commands.*,<br/>the primary's adapter"]
       S -- yes --> C{"for each selector: which declared<br/>adapters' owns_selector claim it?"}
       C -- "two or more" --> X1["refused: ambiguous,<br/>nothing run or recorded"]
       C -- "none" --> P2["the primary"]
       C -- "exactly one" --> E["that ecosystem"]
       P2 --> A{"all selectors in<br/>ONE ecosystem?"}
       E --> A
       A -- no --> X2["refused, naming each ecosystem's<br/>selectors; nothing run or recorded"]
       A -- yes --> O["commands.&lt;eco&gt;.test_one / coverage_one,<br/>read by that ecosystem's adapter;<br/>the record names the ecosystem"]

``owns_selector`` reads the selector as a path and answers with the adapter's
own ``is_test_file``, the convention coverage classification already uses.
Python strips a node id's ``::`` suffix first. A selector no adapter claims,
such as ``-k engine`` or an Xcode ``-only-testing:`` id, goes to the primary, so
an ecosystem whose selectors are not paths routes correctly only as the
primary. Selectors spanning two ecosystems are refused for BUG_031's reason:
``test.all_pass`` reads the last run, and one run per ecosystem would let a
partial run stand for the whole requested scope.

What stays with the primary: ``pipeline test`` and ``pipeline coverage`` with no
``--selector``, and ``invariant sweep run``, run and read the primary's whole suite
only. No gate demands a further ecosystem's whole suite yet; IDEA_036 holds
that. ``sweep.no_full_run`` at the hook asks each declared ecosystem about its
own ``commands.test`` / ``commands.coverage`` templates with its own adapter, so
``npm test`` is a full run in a ``[python, node]`` project just as ``pytest`` is. A
node coverage run is reachable and is refused as having measured nothing,
because the node adapter cannot read coverage yet (BUG_018).

Validation refuses a block that would never be read: one naming the primary,
one naming an ecosystem the project does not declare, a non-mapping value for
a declared further ecosystem, an unknown command name in a block, and a
command that is neither a string nor null.

Levels, and where each one can be delivered
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A level is **how a verdict is delivered, not a property of the rule's logic**.
That is what makes D10 and D11 compose: a project retunes policy without
touching code.

+-----------+----------------------------+----------------------------+
| Level     | At ``pre-tool-use``        | At ``stop``, at a          |
|           |                            | transition, in             |
|           |                            | ``invariant check``        |
+===========+============================+============================+
| ``block`` | the call is denied         | work stops                 |
+-----------+----------------------------+----------------------------+
| ``ask``   | the call goes to the       | work stops                 |
|           | **human**, with the        |                            |
|           | verdict as its reason      |                            |
+-----------+----------------------------+----------------------------+
| ``warn``  | the verdict is injected as | reported; nothing stops    |
|           | context; the call proceeds |                            |
+-----------+----------------------------+----------------------------+
| ``off``   | the rule does not run      | the rule does not run      |
+-----------+----------------------------+----------------------------+

**A project's own step** (ADR-021 D1, increment 1) takes its level from
its declaration, ``block`` when it says none, and ``enforcement.rules`` at
any config level re-levels it as it re-levels a registered rule, a lower
level included. A step's level is ``block``, ``warn`` or ``off``; ``off``
also means the lifecycle command does not run it. Its rule binds no host
event, so it is delivered at a transition, in ``session handoff`` and in
``invariant check``, never at ``pre-tool-use`` or ``stop``.

``ask`` is the newest and the one with a seam worth stating. The agent host's
permission contract has always carried an *ask* decision alongside allow and
deny — it routes the call to the operator with the reason attached — and this
library only ever emitted ``deny``, so a rule the project wanted to be *asked*
about had two settings, "stop the work" and "say nothing" (AUTH-01).

Its second row is the important one. **An ``ask`` delivered where there is
nobody to ask stops the work.** The ``stop`` hook's output is a decision the host
acts on, not a question it can put to anyone; a transition gate is evaluated by
a CLI command that may be running unattended. Passing there would mean a level
whose enforcement silently depended on which surface happened to evaluate it,
and this library's standing asymmetry decides that case: a spurious block is
visible and self-correcting, a silent pass is neither. What reaches those
surfaces instead is the override token below.

Loosening a built-in
~~~~~~~~~~~~~~~~~~~~

**Built (:need:`ADR-021 <DEC_ADR_021>` D6 to D8, increment 3,
:need:`DEC_ADR_021_I3`).** A configuration *loosens* a built-in when it sets
a registered rule below its level in the shipped ``standard`` profile
(``ask`` is below ``block``), chooses a profile that sets any rule there
(``loose``; ``strict`` sets none), or lets a ``methodology.extra_machines``
entry shadow a shipped machine, whose gates it then replaces. Each loosening
needs a ruling under ``enforcement.rulings``, keyed by the rule's id,
``profile`` or ``machine.<name>``, and holding ``by``, ``date`` (YYYY-MM-DD)
and ``reason``:

.. code:: yaml

   enforcement:
     rules:
       coverage.meets_floor: "off"
     rulings:
       coverage.meets_floor:
         by: owner
         date: "2026-11-15"
         reason: no coverage tool runs on this project yet

Under ``loose``, one ruling keyed ``profile`` covers every rule the profile
lowers (ruling 6), and a level the project sets no lower than the profile's
rides it; a level below the profile's needs its own. Raising a level,
choosing ``strict``, and re-levelling the project's own step (D1) need
nothing. A floored rule (below) is never loosened, whatever a ruling says.
The loosening is judged on the levels as configured, without
``INVARIANT_PROFILE`` or ``INVARIANT_DISABLE``: they are per-invocation
routes, and IDEA_049 is their own question.

Only the user records a ruling (ruling 3, D7). ``invariant rules loosen``
and ``invariant rules carry-over`` write it after a confirmation at a
terminal, and ``config.rulings_by_user`` refuses an agent's edit that adds
or changes one (cli.rst, "Rules and gates"). Both commands write the
project's own level: its in-repo manifest, or in a store project the
repository's ``store.repos.<key>`` block of the store's ``invariant.yaml``,
so a store serving several repositories is not loosened for the others. A
ruling set at the user level is refused at load: it records one project's
decision, and the user level is every project's default. A loosening set at
the user level is ruled in the project like any other.

A ruling's ``by`` and ``date`` show in ``config show --provenance`` with the
level that holds them, ``rules list`` marks each loosened rule with its
ruling, and ``doctor``'s ``rulings`` row lists what is recorded.

``oracle.chain.common_files`` (ADR-046, accepted, not built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A list of files or folders that two tasks may both change while a batch runs, empty by
default. It adds to what counts as common by itself: the backlog, the architecture pages,
the decision records and what invariant writes. The ruleset, its baseline and the
configuration can never be on it (:need:`DEC_ADR_046_D3`).

Every setting, its order and its lock (ADR-045, accepted, not built)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:need:`DEC_ADR_045` lets every key on this page be changed from the oracle. A
change made there that makes one looser is signed with the user's passkey; at the
Mac's keyboard the typed confirmation stands, as for a check today (its
:ref:`rulings 3 to 5 <adr-045-ruling-3>` and :ref:`27 <adr-045-ruling-27>`).

- **One description** of every key: its name and one sentence in plain words,
  its choices from safest to freest, and its lock (free, looser, always). It is
  data the engine loads (``core/settings``), and the page, ``config show``,
  ``config set``, the edit hook and the landing read it. A key without an entry
  fails the suite (:need:`DEC_ADR_045_D5`). The whole table is
  :need:`DEC_ADR_045_D8`.
- **Two yardsticks, one order.** "Loosening a built-in" above compares a level
  with the ``standard`` profile, at every load. A lock compares a value with
  the one before the change. Both ask ``core/rulings`` which level is looser.
- **``config set``** writes the project's own level, or each project's, or the
  Mac's file for a setting of the Mac; validates the whole result first; keeps
  comments; and commits what it wrote in the main checkout
  (:need:`DEC_ADR_045_D6`).
- **New keys** for an agent's questions (:need:`DEC_ADR_045_D18`,
  :need:`DEC_ADR_045_D22`): ``oracle.questions.where`` (``both``, ``oracle`` or
  ``window_first``; default ``both``), ``oracle.questions.window_minutes``
  (default 10, read under ``window_first``), ``.keep_days`` (default 30),
  ``.incomplete`` (``refuse`` or ``mark``), and for a spoken answer
  (:need:`DEC_ADR_045_D23`) ``.voice_when`` (``standstill`` or ``waiting``),
  ``.voice_after`` (15 minutes, null for never) and ``.voice_hours`` (whole
  hours, 8 to 21).
- **At the landing,** ``config.changes_signed`` refuses a locked key that got
  looser with neither a verified record in ``signed-rulings.jsonl`` nor a new
  confirmation under ``enforcement.rulings`` (``setting.<key>``, with its value), and
  ``config.rulings_by_user`` refuses an agent's edit that would do it
  (:need:`DEC_ADR_045_D7`).

.. mermaid::

   flowchart TD
       C[A change to a setting] --> L{Its lock}
       L -- free --> W[Written]
       L -- looser --> D{Looser than before?}
       D -- no --> W
       D -- "yes, or not comparable" --> S{Signed with the passkey, or confirmed at the Mac's keyboard?}
       L -- always --> S
       S -- yes --> K[Written, the signature or the confirmation kept beside it]
       S -- no --> N[Nothing is written]
       H[A hand edit] --> D2{A locked key got looser?}
       D2 -- no --> G[It lands]
       D2 -- "yes, with no record" --> R[The landing refuses it]

The override token, and why it is a grant rather than a flag
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every gate the CLI evaluates can be passed deliberately — ``session transition --force --reason``, ``pipeline advance --force --reason``, ``item transition --force --reason`` — and each appends an override to the record. For a long time
the gates that actually stop an agent could not be: seven rules fire at
``pre-tool-use`` and five at ``stop``, and a blocking verdict there was final. No
flag, no marker, no prompt, no recorded exception. The only relief was editing
committed project policy, mid-task, to get past a single call (BUG_049).

::

   invariant override <rule.id> --reason '<why>' [--calls N]
   invariant override <rule.id> --clear

It is a **grant written down before the call**, and it has to be, because a
tool call is not a command the operator types: it carries no argument they can
add, and no environment a running host will re-read — a hook subprocess
inherits the environment the host was launched with, which is why
``INVARIANT_DISABLE`` cannot reach one mid-session.

.. mermaid::

   graph TD
       V["a verdict that stops the call"] --> A{"level"}
       A -- "ask, at pre-tool-use" --> H["the human decides, in band"]
       A -- "ask, anywhere else" --> S["work stops"]
       A -- block --> G{"an unspent grant<br/>for this rule?"}
       S --> G
       G -- no --> D["denied — the verdict is the reason"]
       G -- yes --> P["one call passes; the grant is spent"]
       P --> R["appended to session.overrides:<br/>rule, reason, surface"]

Four properties are deliberate:

- **Spending it is recorded**, in the same ``overrides`` list a forced transition
  writes to, naming the rule, the reason and the surface. An override that
  leaves no trace is indistinguishable from the gate never having run.
- **It is spent only where the verdict actually stops something.** A token
  burnt by a rule that was passing anyway would be gone at the moment the
  operator needed it.
- **It is consumed at the delivery surface, never inside ``core/rules``.** A rule
  is a question about the world, and asking it must not change the world.
- **An unspent grant is loud** — ``session status`` prints it above the fold,
  because a held override is enforcement the operator turned off and may well
  have forgotten.

**A grant naming a guideline** (ADR-012 ruling 4, IDEA_031 A3.7). The id may
name a guideline of the project's ruleset instead of a rule:

::

   invariant override <guideline-id> --reason '<why>'

The rule registry stays fixed, so the grant passes one guideline inside its
family gate, ``guidelines.mechanical_clean``, for one evaluation. In that
evaluation the guideline's new blocker findings are reported as passed by
override, naming the grant, and do not block. Everything else stands: its
unanswerable findings, its baselined and excepted ones, every warn finding and
every other guideline's. ``guidelines.baseline_only_shrinks`` reads no such
grant, because its failures concern the baseline, not a guideline. The grant
is refused unless the id names a pattern, boundary or cochange guideline at
``blocker`` in the ruleset of the tree in hand, and ``--calls`` above one is
refused. No guideline id may equal a registered rule id
(``guidelines.ruleset_valid`` refuses one), so the id never means both.

The four properties hold as they do for a rule:

- **Spending it is recorded** in ``session.overrides``, in the shape a rule's
  spend has, with surface ``cli``.
- **It is spent only where the verdict actually stops something:** at a
  ``pipeline advance`` that succeeds while the family gate blocks or asks in
  this project and passed only because of the grant. At ``warn``, or when the
  gate still fails on another finding, the grant is held and the command says
  so.
  A held grant belongs to the session, not to the pipeline: it stays until
  spent or withdrawn, so a later pipeline in the same session whose change has
  a new blocker finding of that guideline spends it, announced in that
  advance. It cannot do so quietly, because ``session status`` and every
  evaluation of the family gate name it; withdraw one you no longer mean with
  ``--clear``.
- **It is consumed at the delivery surface:** the CLI spends it after the
  advance. The gate reads it and never spends it, so ``pipeline gates``,
  ``check``, ``doctor`` and the oracle's gate cache can evaluate the gate as often
  as they like.
- **An unspent grant is loud:** ``session status`` prints it, and every
  evaluation of the family gate names it, used or not.

A grant on a judgement guideline passes its missing, stale or failing verdict
at ``guidelines.verdicts_complete`` and ``guidelines.blocking_verdicts``, and
never a verdict the user overturned (BUG_203, :need:`DEC_ADR_040_B203`): the
override is refused on a guideline the project owns, and a grant held from
before the overturn passes nothing. Only the user, on a guideline the user
owns, may give one over the overturn itself.

``ask`` and the token are not alternatives. ``ask`` puts the human in the loop at
``pre-tool-use`` and reaches nothing else; the token reaches ``stop`` too and
leaves a record, which a host-side approval does not — a human approval arrives
back through the host and is not observable to this library at all.

A store's sync (ADR-014 D7)
~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (:need:`ADR-014 <DEC_ADR_014>` D7, increment 5a,**
:need:`DEC_ADR_014_I5A` **).** A store project resolves a ``sync`` block,
read like any key in D3's order: the user's ``defaults`` below the store's
own level, then the repository's block in the store. Its defaults are the
ruled ones (ruling 7), labelled ``default``, and they are layered into a store
project only, so an in-repo project's configuration carries no ``sync`` block
and reads exactly as before:

.. code:: yaml

   sync:
     pull_at_start: true        # session start, resume and `docs lock` pull first
     push_after_landing: false  # true: push the store after landing, once D8's screen passed it
     offline: warn              # warn | stop: what a failed or timed-out fetch does
     diverged: stop             # the only value in v1 (ruling 9)
     timeout_seconds: 20        # the fetch's time limit; a hung remote is offline

Refused at load, naming the key: a key outside the five, a non-boolean
switch, an ``offline`` or ``diverged`` value outside its choices, and a time
limit that is not a number above 0. ``push_after_landing: true`` was refused
until D8's push scan was built (increment 6), and now loads: ``session
merge`` pushes the store once the session is ``merged``, after the scan. An in-repo project's own
manifest setting ``sync`` is refused too: it has no store to pull. A user
default reaches an in-repo project as every default does (ruling 19), and is
inert there. ``core/storesync`` reads the block (``settings``); the CLI pulls
(``invariant store pull``; ``cli.rst``, ``session start``). The release that
lands the docs (``docs unlock``, D6, increment 5b) fetches when
``pull_at_start`` is on, and ``offline`` decides it as at session start.

A store's privacy screen (ADR-014 D8)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (:need:`ADR-014 <DEC_ADR_014>` D8, increment 6,**
:need:`DEC_ADR_014_I6` **).** Every store commit is scanned before it can
leave, with the **store's own** ``privacy`` block: the one at the top level of
the store's ``invariant.yaml``, read as the commit being judged holds it, so
an ``allow`` entry counts from the commit that adds it and never for an
earlier one. Its keys are the repository's (``patterns``, ``extra``,
``allow``, ``scope``) plus one of its own:

.. code:: yaml

   privacy:                 # the store's invariant.yaml, top level
     scope: [all]           # the default in a store (D8 item 4)
     allow: []              # paths in scoped entries are store-relative
     store:
       scan: false          # ruling 10: honoured only while the store has no remote

- **Scope in a store defaults to ``all``**, since the store is invariant's own
  record and the part of a project that can be shared. A literal entry is a
  store-relative prefix; ``docs``, ``memory`` and ``reports`` resolve through
  the store-relative ``paths.*`` its top level and its repository blocks set.
  A commit's message is always read. The repository's own content is scanned
  only as far as the scope its levels name, as before: the store's default is
  not merged into anyone's configuration.
- **A message is read as a repository commit's is** (DEC_ADR_024_D5,
  BUG_133): the host's declared attribution trailer passes in the message's
  trailer block, and nowhere else ("Privacy allow", below). ``privacy.clean``'s
  store route takes the declarations of the host the project resolves, from
  the rule context; the commit hooks, the ``pre-push`` hook and the push run
  with no project, and take those of the host the store's own level names in
  ``host.kind``, over the user level and the defaults. The ``commit-msg``
  hook reads the message file as bytes, so a line break git does not make
  reaches the scan and admits nothing, and a message holding a comment line,
  which git keeps under ``-m`` and ``-F``, admits nothing either.
- **Where it runs.** ``store push``, push after landing and the store's
  ``pre-push`` hook scan every outgoing commit, the first push after linking a
  remote the whole unpublished history; a finding refuses the push. The
  ``pre-commit`` and ``commit-msg`` hooks scan at commit time. ``privacy.clean``
  reads a store path with this block at the edit, at a commit made in the
  store and at the review boundary (``cli.rst``, ``store push`` and ``store
  hook``).
- **``privacy.store.scan: false``** turns every screen but the push's off (the
  commit hooks, and ``privacy.clean``'s reading of a store path at the edit,
  the commit and the review boundary, which says so), only while the store
  has no remote, and
  ``doctor`` names it as an active exception. Once a remote exists it is
  ignored and ``doctor`` fails until it is removed; a push always scans, and
  while the key is present it scans the whole history. ``privacy.enabled``
  does not turn the store's screen off.
- **Refused at load**, naming the level: ``privacy.store`` that is not a
  mapping, a key other than ``scan``, a ``scan`` that is not a boolean, and
  ``privacy.store`` set at any level but the store's top level (a
  repository's block in the store, an in-repo manifest, the user level),
  where nothing would read it. A store block that does not load at a commit
  refuses the push that would publish it.

Declared stores are writable stores
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``items.path``, ``paths.memory``, ``paths.reports`` and ``paths.sweeps`` are not merely locations —
declaring one is what makes the CLI's write-scope invariant cover it, and what
exempts it from session isolation. ``cli.md`` states the invariant as "the state
root and the stores the manifest declares" (ADR-002 D4) rather than as a list,
so a feature that needs somewhere to write adds a key here instead of adding
an exception there.

The consequence to be aware of: ``paths.reports`` defaults to ``docs/reports``, so
a project that already keeps hand-written prose at that path would find it
exempt from isolation. Point the key somewhere else if so — the exemption
follows the declaration, which is the whole point. ``paths.sweeps`` defaults to
``docs/sweeps`` on the same terms.

**Built (ADR-014 increment 2, D10).** ``items.exempt: false`` with
``records.backlog: store`` is refused at load, with the reason.

**Built (:need:`ADR-036 <DEC_ADR_036>` increment 1; :need:`DEC_ADR_036_D3`,
:need:`DEC_ADR_036_D4`).** ``items.commit_on_write`` (a boolean, ``false`` by
default) keeps the exempt backlog from leaving working changes in the main
checkout. When it is true, each item write made there (``item new``,
``transition``, ``set``, ``residue``) commits the items store's changed paths
alone, by pathspec, on the branch the main checkout has checked out, under
``locks/items.lock`` in the state root, as ``Backlog: <verb> <id>``. A refusal
never fails the write: it is printed on stderr and the next write's commit
takes the paths again. A session worktree's item writes stay on its branch.
The key is refused at load when it is true with ``records.backlog: store``
(a store's main line carries docs-lock spans, :need:`DEC_ADR_035_D6`) or with
``items.exempt: false`` (the backlog is then reviewed on a branch), and any
value but a boolean is refused. The sweep files into the store and commits
its record and its filings itself, unchanged (:need:`DEC_ADR_036_D5`).

**Built (ADR-014 increment 2, D10).** A declared store resolves where its
record lives: under ``records.<type>: store`` the data records' paths (backlog,
memory, reports, sweeps) are joined onto the store's main checkout, so they
are written there. A path there lies under none of the project's checkouts,
which ``_is_outside_project`` in ``core/rules`` already answers as outside the
project, so the isolation rules do not hold it (read, not yet run end to end).

**Built (:need:`ADR-014 <DEC_ADR_014>` D10, D5 increment 4b).** Memory under a
store is outside the docs lock (ruling 20): ``store.docs_lock_held`` answers
N/A for a path under memory, the backlog, reports or sweeps kept in the store,
so a session holding no unit writes them, and ``docs lock`` refuses them as
units (increment 4a). The policy records kept there, ``docs`` and
``guidelines``, are what the lock governs, with any path a declared area
matches, and the store's own ``invariant.yaml``, which holds the guidelines'
``baseline`` and ``ruleset`` keys since increment 4c-2 (:need:`DEC_ADR_014_B143`):
a host's Read or edit of it takes its unit, ``file:invariant.yaml`` unless a
declared area matches it. The CLI's own writes of that file, ``rules loosen``
and ``rules carry-over`` at the user's terminal and ``store migrate`` under
its session, take no unit for it and are never refused by the lock; a
session that holds the unit cannot ``docs unlock`` while such a write is left
uncommitted in the store, as for a doc edited by hand there. Policy records
are never exempt. A whole session in a store project, start to merge, is proved by
increment 2's repository proof, which the user runs on a named repository.

A declared path means the same thing however it is spelled
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The exemption follows the declaration, not the declaration's spelling. A
manifest path is used two ways, and only one of them used to be safe:

- **Joined onto the root** to find a store on disk (``path_for``, the item
  backends). Joining and resolving accepts every spelling, so this half was
  never affected.
- **Compared with a target** to decide whether that target is exempt, in
  scope, or held out of a gate. The target's side of that comparison is its
  project-relative spelling (``_project_relative_forms``), which never starts
  with ``./``, never ends with ``/`` and never carries an empty or ``..`` segment.
  The declaration's side was compared as written. So ``items.path: ./docs/backlog`` exempted nothing: every write to the work-item store in the
  main checkout was refused by an isolation rule that named neither the path
  nor its spelling (BUG_071).

Every comparison now goes through one normaliser, ``project_relative`` in
``core/manifest``, applied to both declared stores and declared globs:

.. mermaid::

   graph TD
       D["a declared path or glob"] --> A{"absolute?"}
       A -- no --> N["normalise: drop ./ and a trailing /,<br/>collapse //, resolve .. lexically"]
       A -- yes --> B{"under one of the project's checkouts?<br/>(manifest root, git top level, main checkout)"}
       B -- yes --> R["spell it relative to that checkout"] --> N
       B -- no --> X["names nothing in the project:<br/>DROPPED, matches nothing"]
       N --> C{"climbs out with ..,<br/>or is the root itself?"}
       C -- "climbs out" --> X
       C -- "the root" --> X
       C -- no --> M["compared with the target's<br/>project-relative spelling"]

+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| Declaration                                   | Where it is compared        | ``x``       | ``./x``           | ``x/``      |
+===============================================+=============================+=============+===================+=============+
| ``items.path``                                | ``_is_exempt`` (isolation,  | exempt      | **was not         | exempt (a   |
|                                               | push barrier, a session's   |             | exempt**; now     | trailing    |
|                                               | first edit)                 |             | exempt            | ``/`` was   |
|                                               |                             |             |                   | already     |
|                                               |                             |             |                   | stripped)   |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``paths.reports``                             | ``_is_exempt``              | exempt      | **was not         | exempt      |
|                                               |                             |             | exempt**; now     |             |
|                                               |                             |             | exempt            |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``session.exempt_paths``                      | ``_is_exempt``              | exempt      | **was not         | **was not   |
|                                               |                             |             | exempt**; now     | exempt**;   |
|                                               |                             |             | exempt            | now exempt  |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.non_source``              | ``coverage.meets_floor``,   | held out    | **was not held    | **was not   |
|                                               | ``docs.updated``            |             | out**; now held   | held out**; |
|                                               |                             |             | out               | now held    |
|                                               |                             |             |                   | out         |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.coverage_exclude``        | ``coverage.meets_floor``    | held out    | **was not held    | **was not   |
|                                               |                             |             | out**; now held   | held out**; |
|                                               |                             |             | out               | now held    |
|                                               |                             |             |                   | out         |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.coverage_advisory_paths`` | ``coverage.meets_floor``,   | advisory    | advisory          | advisory    |
|                                               | ``doctor``                  |             | (normalised from  |             |
|                                               |                             |             | the start)        |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.schedule.held_paths``     | ``coverage.meets_floor``,   | held        | held (normalised  | held        |
|                                               | ``test.all_pass``,          |             | from the start)   |             |
|                                               | ``sweep.no_full_run``       |             |                   |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``paths.sweeps``                              | ``_is_exempt``,             | exempt;     | exempt; read at a | exempt;     |
|                                               | ``sweep run``, and          | read at a   | ref (normalised   | read at a   |
|                                               | ``sweep.fresh`` and the     | ref         | from the start)   | ref         |
|                                               | advisory verdict through    |             |                   |             |
|                                               | ``core.sweep.directory_of`` |             |                   |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``privacy.scope`` entries and the ``paths.*`` | ``privacy.clean``           | in scope    | in scope          | in scope    |
| its keywords name                             |                             |             | (``Path()``       |             |
|                                               |                             |             | already absorbed  |             |
|                                               |                             |             | it)               |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``paths.docs``                                | ``docs.read_architecture``, | every tree  | every tree        | every tree  |
|                                               | ``docs.updated``            |             | (resolved on      |             |
|                                               |                             |             | join)             |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``coverage_baseline`` entries                 | ``coverage.meets_floor``    | matched     | matched           | matched     |
|                                               |                             |             | (``_same_file``); |             |
|                                               |                             |             | ``x`` and ``./x`` |             |
|                                               |                             |             | together are now  |             |
|                                               |                             |             | refused as one    |             |
|                                               |                             |             | file recorded     |             |
|                                               |                             |             | twice             |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+

The spellings the first rows' columns do not show broke the same way and are
fixed by the same change: ``x//y`` and ``x/z/../y`` everywhere, and an absolute
in-project path in ``privacy.scope``, in the stores and globs, and in ``paths.docs``
read from a linked worktree, where the manifest root is the worktree and the
old relativisation answered "outside the project" for a path naming the main
checkout.

**Normalised, not refused at load.** Refusing would have turned a spelling
that already worked — a trailing ``/`` on ``items.path`` — into a manifest that no
longer loads, for every command and every hook, and a spelling the library
can read unambiguously is not an error the operator should be made to fix.
Refusal is the right answer only where reading is ambiguous, and nothing here
is.

**Nothing outside the project is exempted, scoped or excluded.** An absolute
path under none of the project's checkouts, or a relative one whose ``..``
climbs out, is dropped from the comparison rather than matched against
anything. It used to be compared with the absolute spelling a path outside
every checkout falls back to, so ``session.exempt_paths: ["/some/parent/**"]``
answered "exempt" for files in unrelated directories. Such a declaration can
still name a STORE outside the project — joining it onto the root still finds
it — and edits there are outside this project's isolation rules anyway
(``_is_outside_project``). **The project root itself is dropped too**: a store
declared as ``.`` used to exempt nothing, and normalising it must not quietly
make it exempt everything.

``paths.memory`` is listed above among the declared stores, but ``_is_exempt``
does not add it the way it adds ``items.path`` and ``paths.reports``: the default,
``.claude/memory``, is exempt through ``session.exempt_paths``' ``.claude/*``, and a
memory store declared anywhere else is not exempt today. That is a gap between
this section and the code, recorded rather than closed here, because closing
it widens an exemption and is its own decision.

Privacy scope
~~~~~~~~~~~~~

``privacy.scope`` is a list of two kinds of entry:

- **Keywords**, which resolve through ``paths.*`` so the scope follows the
  declaration: ``docs`` → ``paths.docs``; ``memory`` → ``paths.memory`` **and**
  ``paths.memory_index`` (the generated index is a concentrate of exactly the
  text the memory scope protects, and was the unscanned second copy —
  AUD-15); ``reports`` → ``paths.reports`` (the one rendering of the raw stats
  store that leaves the machine); ``commit_messages``, which scans ``git commit``
  messages in every spelling git accepts (DEC_ADR_024_D4): every ``-m`` and
  ``--message[=]``, a value attached (``-mfix``), inside a cluster (``-am``)
  or after an abbreviated long option (``--mess=``), joined as git joins
  them, each a paragraph, so a later ``-m`` is read and the last is the
  trailer block (BUG_132); ``-F <file>`` by reading the file; and each
  ``--trailer`` value. What the command names and git does not write (a value
  a ``--no-message`` drops, every ``-F`` but the last) is read as well, the
  noisy side; the trailer block is read from what git writes. The commit's
  words end at the shell operator that ends the command, and at ``--``, and
  are read as bash hands them to git (quotes removed, ``$'...'`` decoded, a
  backslash-newline joined; an operator character inside quotes is a
  word's). A relative ``-F`` path after a ``cd`` in the same command is
  refused: the hook cannot follow the directory change. A message the gate is configured to scan and
  cannot read (``-F`` on an absent file, ``-F -`` from stdin, a message git
  opens an editor for, a ``-t`` template git writes unedited) FAILS rather
  than passing unread, in the same do-not-relax convention as the git helpers
  (AUD-09), and so does a combination git itself refuses (``-m`` with ``-F``,
  ``-C`` or ``-c``, for one), which makes no commit. Text git copies from a
  commit the repository holds (``-C``, ``--amend --no-edit``, the subject
  ``--fixup`` and ``--squash`` name) is not read: it is in history already.
  When the same command writes the
  ``-F`` file — a ``>``, ``>>`` or ``>|`` redirect (a heredoc-fed ``cat >`` included)
  or a ``tee [-a]`` argument landing on the path git would read — the refusal
  names that cause: the hook runs before the command, so the file cannot
  exist yet, and the remedy is to write it in a separate call first, or use
  ``-m``. Any write it does not recognise keeps the generic wording (BUG_067).
  The one line a message carries that the gate does not read is the host's
  own attribution trailer, in the message's trailer block and in the shape
  the host adapter declares (DEC_ADR_024; "Privacy allow", below); a
  ``--trailer`` value is never admitted as it;
  ``all``, which scans everything.
- **Literal project-relative path prefixes** — any entry that is not a
  keyword. This is how a project widens scope beyond what ``paths.*`` names:
  a repository whose ``paths.docs`` is ``docs/architecture`` can declare ``docs/``
  so its audits and ADRs — committed prose where a leak is just as permanent —
  are scanned too (AUD-15). This library's own manifest does exactly that.

Privacy allow
~~~~~~~~~~~~~

``privacy.allow`` answers a different question from ``privacy.scope``: not which
places are read, but which matches inside them are not findings. It used to
hold only literal values, each exempting any match that contains it wherever
it appears — the right reach for a value that is public everywhere (the
project's own repository address), and far too wide for a place that is
legitimately full of matches. A consuming project's exceptions register
named three such places: vendored third-party canvas assets (every finding
under one prefix), a test tree of reserved-domain URLs and synthetic
identifiers (some patterns only, under one prefix), and captured pages (every
finding under one prefix). Expressed as values, each would have exempted the
same strings in the project's documents too.

So an entry is one of two kinds:

.. code:: yaml

   privacy:
     allow:
       - "github.com/acme/widgets"          # a value, everywhere
       - paths: ["design/vendor/"]         # required, non-empty
         patterns: [links, clock_times]    # optional: only these pattern names
         values: ["example.com"]           # optional: only matches containing one
         reason: "register entry 3"        # required

.. mermaid::

   graph TD
       M["a match, its pattern name,<br/>and the path of the text, if any"] --> T{"on a line of a commit message's<br/>trailer block that a trailer the host<br/>declares admits (DEC_ADR_024)?"}
       T -- yes --> X
       T -- no --> V{"contains a<br/>plain value?"}
       V -- yes --> X["not a finding"]
       V -- no --> P{"does the text<br/>have a path?"}
       P -- "no: a commit message,<br/>a note, a value" --> F["a finding"]
       P -- yes --> R["spell it project-relative<br/>(project_relative, against the root)"]
       R --> O{"inside the project?"}
       O -- no --> F
       O -- yes --> E{"some scoped entry: path under one of its paths<br/>(glob_matches) AND pattern named, if given<br/>AND a value contained, if given?"}
       E -- yes --> X
       E -- no --> D{"is the text the manifest itself, and the match<br/>exactly a value some scoped entry declares?"}
       D -- yes --> X
       D -- no --> F

Seven properties are deliberate:

- **The host's attribution trailer is not an allow entry** (DEC_ADR_024,
  BUG_127). The host adapter declares the trailers it asks agents to append,
  each a token and the whole shape of its value; for Claude Code that is
  ``Claude-Session`` and a link to the host's own ``claude.ai/code/session_``
  path. The CLI hands the declarations to the rule context, and
  ``PrivacyScanner.scan_message`` skips a line only when it sits in the
  message's trailer block (the last paragraph, not the subject, every line
  ``Token: value``; with ``-m``, the last ``-m``), carries a declared token
  spelled exactly, and its
  value matches the declared shape whole. The lines are git's: a message
  holding a line break git does not honour admits nothing. Nothing a project writes is
  needed, and nothing reaches further: the same link in the body, after the
  block, under another token or with more after the session id is a finding,
  as is a forged link under the host's token, and a document, memory, report
  or staged file is read as before. A store commit's message is read the same
  way, by ``privacy.clean`` and by the store's own screen (DEC_ADR_024_D5; "A
  store's privacy screen", above).
- **A scoped entry needs a place.** Text scanned without a path — a commit
  message, a handoff note, a guidelines verdict note, a value the oracle
  masks — is reached by plain values only. The sweep used to scan its commit
  message as though it were a file called ``commit message``; it now scans it
  path-less and only *names* it so in what it prints.
- **Paths are compared project-relative, whatever the caller held.** An
  absolute path is spelled against the manifest root through
  ``project_relative``, the same normaliser every declared path goes through;
  one under no checkout it knows is outside the project and no scoped entry
  reaches it — the noisy side, not the silent one. A relative path is taken
  as already project-relative, which is how every caller spells one (a
  staged path, a path on the review boundary, a generated file's target).
  ``invariant privacy scan`` resolves what was typed against the directory it
  was typed in before scanning, and reports in the spelling it was given.
- **Declared paths are globs, matched by ``glob_matches``.** A prefix is a
  path segment, not a string prefix: ``design/vendor/`` does not reach
  ``design/vendored/``.
- **Every malformed entry refuses the manifest at load** — an unknown key, an
  unknown pattern name, an empty ``paths``, ``patterns`` or ``values``, a missing
  ``reason``, a path that is absolute, climbs out with ``..``, or names the
  project root. Each would otherwise load and match nothing (the finding it
  was written for keeps blocking with no word why) or match everything (the
  root, which a plain value already says more honestly). A bare string given
  for the whole list is refused for the same reason the glob lists are: it
  would be iterated character by character, and a single letter allows
  almost every match. A pattern name that exists but is not enabled is
  accepted; the entry takes effect if the pattern is.
- **``reason`` is required** because a scoped entry is the widest exemption the
  manifest can state, and the manifest is where a reviewer reads it.
- **A manifest does not flag the values it declares** (BUG_110). A scoped
  entry's paths do not reach the manifest that declares the entry, so a values
  list could never be clean once ``privacy.scope`` covered the manifest. When the
  text scanned is the manifest, a match exactly equal to a value of any scoped
  entry is not a finding, whichever pattern it trips and whatever that entry's
  ``patterns`` narrow to, because the value is the operator's own literal. The
  edges are these:

  - **Equality, not the containment a plain value or ``values`` uses elsewhere**,
    so a declared ``10.`` excuses no address beginning with it. Trailing quote,
    comma and bracket punctuation is stripped from the match first, because
    ``links`` runs to the next space. So a URI in a spaced flow list is excused,
    and two written with no space between them are one match that stays a
    finding: the noisy side.
  - **Position is not seen.** The same declared value written elsewhere in the
    manifest, outside the allow list, is excused too.
  - **The values are the loaded list, never the scanned text.** A new
    address-shaped value still needs the inline marker on the edit that first
    adds it, since the edit gate builds its scanner from the manifest on disk,
    which does not hold the value yet. The commit gate reads the same disk, so
    a value that reached it by a route no edit gate saw counts as in force at
    the commit, as a plain allow string already does. This is a property of the
    scanner alone: BUG_063, below, still governs a merge.
  - **The path is the manifest's own**, spelled once at construction through
    ``project_relative`` against the root. ``from_manifest`` hands it over, and a
    scanner built without it has no such excuse. The same value in any other
    file with no covering entry stays a finding.

Out of scope here and still open: BUG_063, a session merge reads
``privacy.allow`` from the manifest the merge replaces, so an entry cannot land
with the content it allows. Scoped entries share that limit; they do not
widen it.

The gate reads every payload shape the edit tools produce: ``content``
(Write), ``new_string`` (Edit), ``edits[].new_string`` (MultiEdit) and
``new_source`` (NotebookEdit). The last two were unscanned while the isolation
rules fired on all four tools, so the same data that blocked a ``Write`` passed
through a ``MultiEdit`` untouched (AUD-06).

Where the gate screens, and why it is not only the edit tools
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Reading edit payloads can only ever cover writes that arrive as an edit
payload. A write made through the shell does not: a ``cat`` heredoc, a ``sed -i``,
a ``cp``, or a generator that emits a document all carry their content in a
``Bash`` command, land in the same file, and used to reach history with the gate
reporting *"nothing in privacy scope was written here"* — a sentence that is
affirmatively false on that route, and indistinguishable from a pass. In one
consuming project whose harness edits Bash-first, that was **every** edit of a
long session (BUG_027).

So the gate screens at a second point, where every route converges:

.. mermaid::

   graph TD
       W["a write"] --> E{"did an edit tool<br/>announce it?"}
       E -- yes --> P["scan the payload<br/>against privacy.scope"]
       E -- "no — shell, generator,<br/>a route nobody enumerated" --> U["not screened yet,<br/>and the verdict says so"]
       U --> C{"git commit"}
       P --> C
       C --> S["scan what is STAGED,<br/>path by path, against privacy.scope"]
       S --> H["history"]
       H --> V{"the review boundary"}
       U --> V
       V --> B["scan what this branch would put into its base<br/>— its commits, its index, its working tree"]
       B --> M["the base branch"]

The commit is the boundary that makes the answer route-independent: nothing in
a staged blob records which tool produced it, so nothing in the gate has to
enumerate them. Five properties of that scan are deliberate:

- **The whole staged blob, not the diff's added lines.** An exemption marker
  reaches a *block* (BUG_045), so a marker on an unchanged line above an added
  one is invisible to a scan of the addition alone — and the gate would block
  on a finding the project had already exempted, at a spot the author cannot
  see in the diff.
- **``privacy.scope`` decides which staged paths are read**, by the same
  project-relative prefix rules as an edit's target. A commit typed in a
  subdirectory names the same blobs, because staged paths are spelled against
  the repository toplevel — but a commit that *redirects git* does not, and
  the two look alike until you ask which index. See below.
- **A staged set or a staged blob that cannot be read FAILS**, in the same
  do-not-relax convention as ``-F`` on an unreadable message (AUD-09). This is
  the one gate whose subject cannot be recovered after the fact.
- **A deleted path is not an unreadable one.** Deletions are excluded from the
  list before any blob is read, so removing a document is not a fail-closed.
- **Bytes that do not decode carry nothing that can leak in text form** — the
  same answer ``PrivacyScanner.scan_file`` and ``invariant privacy scan`` already
  give a binary file. A commit containing a diagram is not a gate no change
  can clear.

Which index — a subdirectory and a ``-C`` are not the same case
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

A commit typed in a subdirectory and a commit typed as ``git -C <other> commit``
both run somewhere other than where the hook is standing, and only the first
one names the same blobs. ``-C`` changes git's working directory for the invoked
command, so it names a *different repository's index*; the gate read ``ctx.cwd``'s
and vouched for the commit anyway, reporting a scan of blobs with no relation
to what was landing (BUG_048). The message half had the smaller version of the
same blindness: a relative ``-F`` name resolved against the wrong directory.

So the repository is resolved from the command before either half runs:

.. mermaid::

   graph TD
       K["git … commit"] --> R{"does the command<br/>redirect git?"}
       R -- "no" --> W["the call's own directory"]
       R -- "-C, repeatable<br/>and cumulative" --> D["resolve each against<br/>the one before"]
       R -- "--git-dir / --work-tree" --> F["FAIL, naming the option<br/>it will not follow"]
       D --> O{"inside this project?"}
       W --> S["scan that index"]
       O -- yes --> S
       O -- "no — an unrelated checkout" --> A["scan the MESSAGE;<br/>say the content was not"]

Three properties of that resolution are deliberate:

- **``-C`` is repeatable and its paths are cumulative**, each resolved against
  the one before, so ``git -C a -C b`` runs in ``a/b``. A reader that took the
  first and stopped would land one directory up — usually a real directory
  with a real index, which makes the mistake a confident scan rather than an
  error anyone notices.
- **``--git-dir`` and ``--work-tree`` are not followed, and say so.** Resolving
  them means reproducing git's own gitdir/worktree pairing, and a half-right
  resolution reports a scan of a tree nobody asked about — the failure being
  fixed. Naming the option and failing closed is the honest floor (AUD-09).
- **A commit into a repository outside this project abstains rather than
  refusing.** ``privacy.scope`` is spelled project-relative, so it describes no
  path in an unrelated checkout and a scan there would report a scan of
  nothing. Refusing instead is what makes a project turn the rule off — which
  turns it off for the project it was meant to govern (``_is_outside_project``).
  The commit *message* is still scanned, and the verdict states that the
  content was not: a pass naming one route and silent about the other is the
  reading the bug was filed against.

The skip sentences were rewritten in the same change, because the false one is
what let the gap survive a long session unnoticed. Each route now states the
limit that actually applies to it: an edit outside scope still says nothing in
scope was written; a commit says no staged path is inside scope; a shell call
that is not a commit says it is not read as it runs and that what it writes is
screened when it is committed. A skip and a pass are different facts, and a
skip that misstates its own reason is the harder of the two to notice
(BUG_020).

The third point: the review boundary
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``privacy.clean`` is named by seven machines at that boundary — as ``session``'s
exit gate on ``reviewed``, and as the entry gate of the landing state
``committed`` in ``tdd``, ``bugfix``, ``spec-first``, ``docs``, ``docs-project``
(ADR-015 D2) and ``chore`` — and for a long time it screened nothing in the
six that predate ``docs-project``. Which side of the edge it sits
on moved with BUG_037 and does not matter here: both are evaluated on a
TRANSITION, and a transition evaluates a rule with an **empty payload** — no
tool name, no edit, no command that could be a commit. Every route the gate
had needed a payload a transition does not have, so the gate that the review
boundary advertises as its privacy check had never read a byte there
(BUG_047). Its abstention was at
least *visible* by then — a block-level skip renders as ``[skip:BLOCK]`` and is
counted apart (BUG_020) — but visible inertness is still inertness.

A review asks a different question from a commit, which is why it needs its own
subject rather than the commit's. A commit is one act with one index; a review
is a claim about a whole branch, and by the time the claim is made the work is
committed by construction — so the index, the only thing the commit route can
see, is normally empty there. The subject is therefore **everything this
session would put into its base branch**:

- the branch's own commits against its base (``git.branch_files``),
- the index and the working tree, for what is not committed yet,
- and whatever file set the session declared.

That union is ``_changed_set``, the same one ``docs.updated``,
``docs.diagrams_current`` and ``coverage.meets_floor`` already read at their own
end-of-phase gates. Reading it through the one helper is the point rather than
an economy: BUG_012 was a single insight implemented in one rule and not
propagated to the three beside it, and a fifth spelling of the same query is
how that recurs. It carries the refusal with it — when no base is recorded,
nothing was declared, and the branch's commits cannot be read, the changed set
is *unestablished* and the gate FAILS rather than skipping, because an
unanswered question is not a negative answer.

Three limits are deliberate, and stated because a control's edges are the part
a reader has to be able to see. Content is read from the **working tree**,
which is what the merge publishes; a path the branch added and later removed
still sits in the branch's history and is not re-read here, having been
screened at the commit that added it — the boundary that could still have
refused it. A path that no longer exists is skipped rather than failed closed,
so a review that deleted a document is not a gate nobody can clear. And a file
that is **untracked** — never staged, never committed — is in none of the three
sources, which is correct rather than a hole: nothing untracked goes into the
base branch, and the moment it is added the index carries it here and the
commit boundary screens it.

**Deliberately unchanged:** ``session.isolated_before_edit``,
``session.no_edit_in_main_checkout`` and ``pipeline.started_before_edit`` share the
same "is this an edit tool" predicate and are therefore blind to the same
route. They now *say* so instead of returning a reason-less N/A, but their
enforcement is untouched: teaching them to refuse shell commands is a
behaviour change that could wedge a live session, and it is its own scoped
decision rather than a rider on this one.

What ``links`` flags
~~~~~~~~~~~~~~~~~~~~

Of the default patterns, ``links`` is the one whose concept is easiest to state
too broadly, so it is stated here: **a link is a URI whose authority names a
network host.** The authority is the axis, not the scheme.

.. mermaid::

   graph TD
       U["a candidate URI"] --> A{"is there an authority<br/>between :// and the path?"}
       A -- "no — bare or three-slash form" --> N["not a link"]
       A -- yes --> H{"does that authority<br/>name a network host?"}
       H -- "a dotted name with a<br/>TLD-like suffix" --> L["a link — flagged<br/>whatever the scheme is"]
       H -- "an IP literal, v4 or bracketed v6" --> L
       H -- "a single label with no dot,<br/>or a placeholder" --> N

An authority names a network host when it is a dotted name ending in a
TLD-like suffix, or an IP literal — v4, or v6 in brackets. Optional userinfo
before it and a port after it change nothing. That is a finding whatever
scheme carries it, which is the half worth keeping: a private scheme aimed at
a real host leaks exactly as much as a web address does, and narrowing the
pattern to an allowlist of the web's own schemes would have stopped catching
it.

An authority names no network host when it is **absent** — the bare ``file://``
form, or the three-slash local-file form — or when it is a single label with
no dot: ``applephotos://asset/<lid>``, ``scan://<uuid>/document``,
``encrypted-media://local/...``. These are documented identifier *formats*
written with placeholders. They address nothing reachable and can leak
nothing, and every one of them used to be a finding, because the pattern
matched anything before a ``://``. On two architecture documents of one
consuming project that came to 26 findings, 20 of them false — which is the
shape the module's own rule warns about: a noisy privacy gate is one that gets
disabled wholesale rather than tuned (BUG_044).

Two consequences of the test being structural, both deliberate:

- A **single-label host** — a loopback name, or a container-network service
  name — is not a finding, with or without a port. Those name the reader's own
  machine or its private network and identify nobody. The rest of that class is
  the accepted residue: a bare intranet hostname parses the same way, and a
  machine name can carry its owner's. It is accepted rather than unnoticed —
  a personal machine reaches a document far more often through its home path,
  which ``home_paths`` still catches.
- A **reverse-DNS identifier** in the authority position *is* a finding.
  Nothing in the text distinguishes it from a hostname, and where the two are
  indistinguishable this pattern errs noisy rather than silent.

The schemeless ``www.`` form and the scp-style ``user@host:path`` a git remote is
written in are separate arms and are unaffected by any of the above. The scp arm
has one excuse of its own, in "What ``emails``, ``clock_times`` and ``durations`` do
not flag" below: a scaled image name with a line number or other word after it.

What ``ip_addresses`` flags
~~~~~~~~~~~~~~~~~~~~~~~~~~~

``links`` is the pattern whose concept is easiest to state too broadly. This one
is the pattern whose concept is easiest to mistake for a *syntax*: **an address,
and not merely four numbers with dots between them.** A dotted quad is a shape
many things wear, and a release plan that numbers its rows four levels deep
wears it exactly — ``#10.14.6.1`` is four integers, every one at or below 255.
Measured in one consuming project's corpus: 55 matches across three documents,
zero of them addresses (BUG_053).

Nothing was broken in the regex, which is the part worth stating plainly. The
pattern matched what it said it matched. What was wrong was its breadth,
against this module's own standing instruction — *a noisy privacy gate is one
that gets disabled wholesale rather than tuned* — and the report is that
sentence coming true: the project had begun suppressing the false matches with
exemption markers, and because a marker reaches to the end of its block
(BUG_045), 58 lines were exempt from a blocking gate to silence four findings.

Two things settle a candidate locally, and only two:

.. mermaid::

   graph TD
       Q["four dotted octets"] --> L{"is it part of a<br/>LONGER dotted run?"}
       L -- yes --> N["not an address"]
       L -- no --> M{"is a reference marker<br/>written hard against it?"}
       M -- "#, § or ¶ with no space" --> N
       M -- "no marker, or a space after one" --> A["an address"]

- **Length.** A run of more than four segments is not an address. ``\b`` could
  not see this: the dot that follows a longer run *satisfies* a word boundary,
  so a five-segment row number yielded its first four segments as a finding.
  This half is structural and is not a judgement call. The guard is spelled
  around the digit rather than around the dot — reject a trailing ``.`` only when
  a digit follows it — because a trailing dot with nothing after it is how
  prose ends a sentence, and the other spelling would have cost every address
  written at the end of one.
- **A reference marker, written with no space.** ``#``, ``§`` or ``¶`` hard against
  the digits marks the number as a row or a section. **Adjacency is the whole
  of the rule**, and it is what keeps this narrow: a marker with a space after
  it opens a heading or a shell comment, either of which may be quoting a real
  address, so a spaced marker leaves the finding standing. The test is anchored
  to the text immediately left of the match rather than searched over the whole
  line, which makes it strictly tighter than the ``_TIME_FALSE_ALARM`` precedent
  it is modelled on.

Worked both ways, in the documentation ranges RFC 5737 reserves. This block
needs the exemption marker for the reason every example here needs one: a
document about what an address looks like cannot state it without writing one
down, and the must-MATCH column is address-shaped by construction.

.. invariant: allow-privacy

+------------------------------+----------------+--------------------------+
| written as                   | verdict        | why                      |
+==============================+================+==========================+
| ``#10.14.6.1``               | not an address | a marker, hard against   |
|                              |                | the digits               |
+------------------------------+----------------+--------------------------+
| ``#10.14.6.1.2``             | not an address | five segments; the       |
|                              |                | marker is not needed     |
+------------------------------+----------------+--------------------------+
| ``1.2.3.4.5``                | not an address | five segments, settled   |
|                              |                | by length alone          |
+------------------------------+----------------+--------------------------+
| ``192.0.2.10``               | an address     | nothing local argues     |
|                              |                | otherwise                |
+------------------------------+----------------+--------------------------+
| ``# 192.0.2.10``             | an address     | the space makes the      |
|                              |                | ``#`` a heading, not a   |
|                              |                | number                   |
+------------------------------+----------------+--------------------------+
| ``reachable at 192.0.2.10.`` | an address     | the trailing dot ends    |
|                              |                | the sentence             |
+------------------------------+----------------+--------------------------+
| ``192.0.2.444``              | not an address | ``444`` is not an octet  |
+------------------------------+----------------+--------------------------+
| ``v1.2.3.4``                 | not an address | held by the boundary     |
|                              |                | before the run           |
+------------------------------+----------------+--------------------------+

**The accepted residue, stated rather than discovered later.** A four-segment
row number written BARE — in a table cell, a field name, a section title — is
indistinguishable from an address by any local rule, and this pattern still
flags it. That is the same call ``links`` makes about a reverse-DNS identifier:
where the text cannot tell two things apart, this gate errs noisy rather than
silent. A project that needs those quiet has ``privacy.allow``; teaching the
engine a project-declared row-id shape is a separate decision and is not
folded in here.

**``_IPV4`` is shared, and the guards are not.** The octet grammar has one
spelling because two patterns need the same notion of an IP literal — this one,
and ``links`` asking whether a URI's authority is one. The narrowing lives on the
``ip_addresses`` entry alone: under a scheme, the authority position has already
proved the number is an address, and a guard that reached ``_IPV4`` would have
cost ``links`` a real class of finding to fix a false one here.

What ``emails``, ``clock_times`` and ``durations`` do not flag
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A consuming iOS project could not widen its scope to its whole tree, because
three shapes in ordinary source read as personal data (BUG_110). Each excuse
is one named constant in ``core/privacy``, reached through ``_excused``, in the
adjacency style of the two sections above. The bullets need the marker, since
each names the shape it excuses and this text lands before the scanner that
excuses it:

.. invariant: allow-privacy

- **A scaled image name is no address.** ``name@2x.png`` is the filename an asset
  catalog writes for each scaled variant. An ``emails`` match whose whole domain
  is a scale factor and an image extension is excused
  (``_IMAGE_SCALE_ADDRESS``). So is the scp arm of ``links`` reading the same name
  with a line number, or any other word, after the colon (``_IMAGE_SCALE_SCP``).
  That one is anchored to the
  shape the scp arm alone produces, because ``links`` swallows the rest of the
  word, and a real URL ending in a scaled image has the same suffix.
- **The portrait ratio, as the whole of a quoted literal, is no time.** ``9:16``
  is the one common ratio that is also a valid time, and it is in reach of both
  ``clock_times`` and ``durations``, so an excuse on one would move the finding to
  the other (``_PORTRAIT_RATIO``). The match must be exactly that value, and the
  characters on its two sides must be the same quote: a double quote, a single
  quote or a backtick.
- **The midnight bound names no moment.** ``24:00`` and ``24:00:00`` are the
  end-of-day bound a date format allows. ``durations`` reads them whole
  (``_MIDNIGHT_BOUND``). ``clock_times`` stops its hour at 23, so on the long form
  it reads only the tail. That tail is excused when the text left of it ends in
  a ``24:`` that is not itself the end of a longer run (``_MIDNIGHT_HEAD``). The
  ``clock_times`` lookbehind is left alone, because tightening it would drop
  every time written after a colon.

Worked both ways. This block needs the marker, because the must-match column
is time-shaped and address-shaped by construction.

.. invariant: allow-privacy

+----------------------------+-----------------------+----------------------+
| written as                 | verdict               | why                  |
+============================+=======================+======================+
| ``name@2x.png``,           | not an address        | the whole domain is  |
| ``name@1.5x.webp``         |                       | a scale and an image |
|                            |                       | extension            |
+----------------------------+-----------------------+----------------------+
| ``name@2x.png:12``,        | not a link            | the same name and    |
| ``name@2x.png:assets/img`` |                       | any word after the   |
|                            |                       | colon, on the scp    |
|                            |                       | arm                  |
+----------------------------+-----------------------+----------------------+
| ``someone@2x.com``,        | an address            | no image extension   |
| ``someone@2x.co.uk``       |                       |                      |
+----------------------------+-----------------------+----------------------+
| ``someone@host.2x.png``    | an address            | the scale is not the |
|                            |                       | whole domain         |
+----------------------------+-----------------------+----------------------+
| ``https://name@2x.png/x``  | a link                | a scheme proves the  |
|                            |                       | authority is a host  |
+----------------------------+-----------------------+----------------------+
| ``git@2x.com:org/repo``    | a link                | no image extension   |
+----------------------------+-----------------------+----------------------+
| ``"9:16"``, ``'9:16'``, a  | not a time            | the exact ratio, the |
| backticked one             |                       | whole of a quoted    |
|                            |                       | literal              |
+----------------------------+-----------------------+----------------------+
| ``at 9:16``, ``"09:16"``,  | a time                | anything else        |
| ``"9:16 PM"``,             |                       |                      |
| ``"9:16:00"``, ``"9:17"``  |                       |                      |
+----------------------------+-----------------------+----------------------+
| a mismatched ``"9:16'``,   | a time                | the two sides        |
| an escaped ``\"9:16\"``    |                       | differ; the noisy    |
|                            |                       | side                 |
+----------------------------+-----------------------+----------------------+
| ``ratio 9:16``             | a duration, when on   | a word excuses a     |
|                            |                       | clock time, and no   |
|                            |                       | word excuses a       |
|                            |                       | duration             |
+----------------------------+-----------------------+----------------------+
| ``24:00``, ``T24:00:00Z``  | neither               | the bound            |
+----------------------------+-----------------------+----------------------+
| ``24:10``, ``124:00``,     | a duration, when on   | not the bound        |
| ``24:01:00``               |                       |                      |
+----------------------------+-----------------------+----------------------+
| ``time:24:00:00``          | a time, on the tail   | the ``24:`` ends a   |
|                            |                       | longer run           |
+----------------------------+-----------------------+----------------------+
| ``T14:00:00Z``,            | a time                | hour 14              |
| ``time:14:05``             |                       |                      |
+----------------------------+-----------------------+----------------------+
| ``T24:00:00+02:00``        | a time, on the offset | only the tail is     |
|                            |                       | excused              |
+----------------------------+-----------------------+----------------------+

**The accepted residue, stated rather than discovered later.** A time written
unpadded, alone in quotes or backticks, at exactly that one minute passes. A
mock duration of exactly the bound no longer trips ``durations``.

The exemption marker, and how far it reaches
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every gate needs an escape hatch for the case it gets wrong, and this one is a
string written into the text being scanned: ``invariant: allow-privacy``. The
spelling lives in exactly one place — ``EXEMPTION_MARKER`` in ``core/privacy`` —
read both by the scanner and by the rule that prints the advice, so the two
cannot come to disagree about it.

**The rule, in one sentence:** a marker exempts its own line; and when nothing
but comment punctuation precedes it on that line, it also exempts the rest of
the block it opens and the whole of the next block, where a block is a run of
consecutive non-blank lines.

.. mermaid::

   graph TD
       M["a line carrying the marker"] --> Q{"anything alphanumeric<br/>to its LEFT?"}
       Q -- yes --> INLINE["INLINE — that line, and no other"]
       Q -- no --> BLOCK["BLOCK — that line,<br/>the rest of its own block,<br/>and the whole of the NEXT block"]
       BLOCK --> STOP["the blank line after the next block<br/>ends the reach; nothing beyond it"]

The inline half is the older of the two and is unchanged. It is the right form
in source code, where every language has an inline comment, and it is what the
``allow`` list is not: ``privacy.allow`` exempts a literal string everywhere it
appears, and a marker exempts a *place*.

The block half exists because the inline form is unwritable in the markup this
gate mostly scans. ``privacy.scope`` defaults to documents, memories and reports
— all prose — and **reStructuredText and Markdown have no inline comment**: a
comment there owns its line. So the only way to exempt a finding in prose was
to append the marker to the prose itself, where it renders into the published
output. One consuming project shipped six of those, visible in its built HTML
as parentheticals, before this was fixed (BUG_045).

**A block and not a line**, because in RST the marker cannot be put next to
what it covers. A comment inserted mid-paragraph *splits the paragraph*; a
comment inserted between list items *ends the list* and starts a second one.
Both change the rendered output, which is the thing the marker exists to leave
alone — so the comment can only go before the whole block, and in practice the
finding is mid-block every time. A one-line reach would exempt nothing that
needs exempting.

**Two blocks and not the rest of the file, or of the section**, because the
reach is the whole risk. A marker is a place a real leak can be parked, so its
cover has to be something a reviewer reading the diff can see the end of. Its
own block is included so that a comment wrapped over two lines covers what
follows it rather than only itself, and the reach runs FORWARD only — a line
above the marker in the same block is still scanned. Blank lines between the
marker and the block it covers are skipped, because RST needs one to close the
comment; what follows them is still exactly one block.

A file can be exempted only by marking every block in it, which is a diff full
of markers rather than a single line nobody notices. That is the intended
trade: the escape hatch is cheap to use honestly and conspicuous to abuse.

Two things the engine deliberately does not know. It does not parse markup, so
whether the marker's line is *really* a comment is the author's problem — a
bullet beginning with the marker is block-scoped and also renders. And a
comment is still source text: Sphinx keeps the marker out of every rendered
page, but a published ``_sources`` mirror or a machine-readable export of the
directive bodies carries the source verbatim, as it does for the inline form.

Where worktrees live
~~~~~~~~~~~~~~~~~~~~

``session.worktree_dir`` exists for hosts that trust one location and confirm
every other. Claude Code, for one, asks before relocating its permission root
into a worktree outside ``.claude/worktrees/``, and that confirmation is
deliberately not suppressible by any permission rule — so a project whose
worktrees sit beside the repository is asked once per session, forever. Pointing
this at the trusted directory ends that, and the trust is decided by path: a
worktree created there by plain ``git worktree add`` is entered without a prompt.

Placing worktrees inside the repository has one consequence worth stating,
because it fails silently rather than loudly. Exempt patterns are matched with
``fnmatch``, whose ``*`` spans path separators, so ``.claude/*`` matches
``.claude/worktrees/wt-1/src/app.py`` — every source file in a worktree placed
there. The isolation rule consults the exemption first and skips on a match, so
the result would not be an error but an absence of enforcement. The library
therefore resolves a path inside a linked worktree against **that worktree
alone**, which is the more accurate reading anyway: a file's project-relative
identity is where it sits in its own checkout, not where its checkout sits. A
directory prefix cannot exempt what is underneath it.

The directory should also be ignored by git, or the main checkout is dirtied by
every live session. Claude Code writes ``.claude/worktrees/`` into
``.git/info/exclude``, which is local to one clone — a project that wants this to
hold on every machine commits the entry to ``.gitignore`` instead.

**Accepted, not built** (:need:`DEC_ADR_034`, accepted 2026-11-27, its
increments queued; IDEA_079). invariant's own project files
move from ``.claude/`` to a fixed ``.invariant/`` folder at the project root:
the in-repo manifest (``.invariant/invariant.yaml``, read before
``.claude/invariant.yaml``, which stays a fallback until every managed
project has migrated), ``paths.memory``'s default, the outside-git state
fallback (a repository's state stays in the git common directory), a store
project's pointer (``.invariant/store.yaml``, read before the root
``.invariant.yaml``), and session worktrees, whose default becomes
``.invariant/worktrees`` (``session.worktree_dir`` still overrides). The
host's own files stay in ``.claude/``. The folder's machine-local parts are
ignored by an invariant-owned ``.invariant/.gitignore`` unless the user opts
out and manages the ignores, and ``invariant
layout migrate`` moves an existing project. Until it is built, this page
describes the manifest as built.

Every key has a default. A minimal usable manifest is three lines:

.. code:: yaml

   version: 1
   project: { name: example, ecosystems: [python] }

Validation
----------

``Manifest.validate()`` runs on every load and refuses, with a named reason: an
unsupported ``version``, an unparseable enforcement level (``block``, ``ask``, ``warn``
or ``off``), an ``enforcement.rules`` KEY naming no registered rule, a non-list
``privacy.scope``, an unknown ``items.backend``, and — because several gates used
to skip, silently and non-blocking, exactly when this was mistyped (AUD-08) —
a ``methodology.pipeline`` that names no shipped or ``extra_machines`` machine.
The three glob lists under ``methodology.gates`` — ``coverage_exclude``,
``non_source`` and ``coverage_advisory_paths`` — must each be a list of strings:
every one of them is a relaxation, and a bare string given for one was iterated
character by character downstream, so ``"web/**"`` contributed a lone ``*`` that
matches every path in the project.
``methodology.gates.build_timeout`` must be null or a positive number of
seconds (ADR-041 D2): ``0``, a negative number, a boolean or a string is
refused, naming the key and the value, so a typo cannot load as a bound that
stops every build at once or as none at all.
A sweep cadence is checked too, because each way it can be wrong is a
setting that loads and quietly keeps demanding the full run it was meant to
retire (ADR-010 D3). ``schedule`` must be a mapping, ``cadence_days`` null or a
positive whole number, ``grace_days`` a whole number of 0 or more, ``gates`` a list
naming only ``coverage.meets_floor``, ``test.all_pass`` or ``build.passes`` (a near
miss is named), and ``held_paths`` a list of globs. A scheduled ``build.passes``
is refused when no declared target carries a ``build``, or when an ecosystem
whose build is armed has no target of its own carrying one: nothing would then
hold the build (ADR-041 D2). ``targets`` is refused as "The targets block"
describes. With a cadence, ``gates`` may not be empty; an
unscheduled ``coverage.meets_floor`` may not be at ``block`` or ``ask``, since its
only satisfying evidence would still be a whole-scheme run; and a scheduled
floor refuses a ``coverage_scope`` other than ``touched`` and a non-empty
``coverage_advisory_paths``. Without one, ``gates`` and ``held_paths`` must be empty,
since they would do nothing. Levels are read resolved — profile, overrides and
``INVARIANT_DISABLE`` — because that is what the gate would do. ``sweep.fresh`` is
refused at ``block`` or ``ask``, with or without a cadence: the user ruled that it
only ever warns, and the engine holds that ruling at load rather than in prose.
``guidelines`` must be a mapping whose keys this build reads (``ruleset``,
``baseline``, ``checklist``, ``instruction_files``, ``injection`` and ``verdicts``). ``ruleset``,
``baseline`` and ``checklist`` are each null or a non-empty path, and ``instruction_files`` is null or a
list of them, empty meaning none (BUG_161); a bare string is refused, as for every declared list.
``records`` is checked as "Records and their locations" above describes.
``injection`` is a mapping whose keys are ``max_lines``, an integer of at least
2 (the block's header and the line that counts what the cap left out),
``on_edit``, a boolean, and ``oversight``, a boolean (ADR-040 D2); any other
key is refused by name. Where
the checklist and the instruction files point is checked by ``guidelines render``, against the tree in hand, not at load. The ruleset's
own contents are not read at load: a manifest is read on every command, and a
ruleset that does not validate is ``guidelines.ruleset_valid``'s verdict, at
the landing and in ``doctor``, naming every problem. A configured path that
names nothing inside the project, or no file in the tree in hand, fails that
rule rather than reading as "no ruleset". The same holds one level down: a
registry file a ``cochange`` rule names (ADR-012's check-kind amendment) is
project content the ruleset points at, not a manifest key. It is read by the
same rule from the same tree, and a missing or invalid registry fails it.
Existence is checked at load; whether the file parses as a machine of the
right *kind* is still the loader's question, and a machine that exists but
cannot load as a pipeline now **fails** the gates that need it
(``pipeline.complete``, ``session.work_would_be_stranded``) rather than being
stepped past. The session machine is read the same way and answers the same
way: ``session.work_would_be_stranded``, ``session.deliverables_complete`` and
``session.branch_is_current`` each need its terminal set to know whether the
session is still in flight, and each FAILS when it cannot be loaded, because a
skip on a rule a project holds at ``block`` reads as a pass.

``agents`` must be a mapping whose keys this build reads (``library``, ``local``,
``roles``, ``overlays`` and ``tiers``).
``library`` and ``local`` are each a list of agent names, none named twice and
none in both; a bare string is refused. ``overlays`` is a mapping of agent name
to a non-empty path, and each name must be in ``library``: an overlay on a
``local`` agent is refused with the fix to edit that agent directly. Where an
overlay points, and what it says, is checked by the install that reads it,
against the tree in hand, not at load. ``tiers`` is a mapping of agent name to one
of ``light``, ``standard`` or ``deep``, and each name must be in ``library``: a ``local``
agent is refused with the fix to remove it, and any other name with the fix to
add it to ``library`` or remove its tier.

``host`` must be a mapping whose keys this build reads (``kind``, ``tier_map``,
``window_model``, ``forbidden_models``, ``window_effort``, ``tier_effort``
and ``launch``). Any
other key is refused by name, because it would load and do nothing, so a
downstream manifest with a stray host key now fails at load (the A7 ruling 14).
``tier_map`` is a mapping whose keys are tiers and whose values are each one line
of text: empty, not a string, or holding a line break, a trailing one included,
is refused. ``window_model`` is null or one such line, and ``forbidden_models``
null or a list of them (ADR-030 D2). ``window_effort`` is null or one such
line, and ``tier_effort`` null or a mapping shaped as ``tier_map`` is: tiers
to one line each (ADR-039 D1). ``launch`` is one such line, never null
(ADR-042 D3). What a value says is never checked. ``kind`` and ``launch``
are not judged at load: the commands that need an adapter or a launcher
refuse a name with none, by name.

**Built (:need:`ADR-021 <DEC_ADR_021>` D1, D2, increment 1).** ``steps`` is
null or a mapping, and each entry is refused, naming it, for: a name not
matching ``[a-z][a-z0-9_]*``; a declaration that is not a mapping; a key
other than ``at``, ``run``, ``level``, ``owed_exit``, ``timeout`` and
``summary``; no ``at`` or no ``run``; an ``at`` that is no point (increment
2 lifted the refusal of ``session.after_merge``); a
``pipeline.enter.<state>`` whose state no lane a pipeline may start in has
(``pipeline_ids``, not only ``methodology.pipeline``); a
``pipeline.enter.<state>`` whose state no lane has an edge into, which is
only ever a lane's initial state (a pipeline starts there and is never
advanced into it, so the step would never run), the refusal naming the
lanes that start in it; an empty ``run``, or
one with a ``{placeholder}`` neither ``vars`` nor ``discover`` fills; a
``level`` other than ``block``, ``warn`` or ``off``; an ``owed_exit`` that
is not a whole number from 1 to 255 (``0`` already means pass); a
``timeout`` that is not a positive number; and a ``summary`` that is not one
line. The steps are checked before ``enforcement.rules``, where a
``step.<name>`` key is known once its step is declared and refused like any
unknown id otherwise. ``INVARIANT_DISABLE`` may name a declared step.

**Built (:need:`ADR-021 <DEC_ADR_021>` D6, D8, increment 3).**
``enforcement.rulings`` is null or a mapping, and each entry is refused,
naming it, for: a value that is not a mapping; a key other than ``by``,
``date`` and ``reason``; one of the three missing or empty; a ``by`` that
is not one line; a ``reason`` that is not text; a ``date`` that is not a
date (a YAML date is read as its ISO text). A ruling whose key the
configuration does not loosen is refused as stale, naming it, and so is a
key that is no rule, ``profile`` or ``machine.<name>``: the record cannot
drift from the configuration. A ruling set at the user level is refused.
A loosening with no ruling is refused, naming ``invariant rules loosen``
with its key and level, once any level of the project carries
``enforcement.rulings``, which ``rules loosen`` and ``rules carry-over``
write (an empty mapping counts). Until then it loads, for one release
(ruling 5, D8): ``Manifest.unruled`` holds it, ``doctor``'s ``rulings`` row
warns and ``rules list`` names it, each pointing at ``invariant rules
carry-over``, and nothing is printed at load, since a manifest is read on
every command. The next release removes the warning and refuses.

**Built (:need:`ADR-017 <DEC_ADR_017>` D6, increment 2).** Every answer the
questionnaire takes is validated by this same ``validate``, as the
configuration it would produce (``core/questionnaire.check``, through a
``Draft`` of the levels resolved by ``from_raw``), so a typed value and a
hand-written one meet one rule. ``methodology.gates.coverage_min`` is refused
at load unless it is a number from 0 to 100, naming the key and the value;
null (no floor) and a quoted number still load, as the gates have always
read them (``float(value or 0)``). Command shape is the exception: it is not
refused at load (ruling 13), and ``doctor``'s ``command shape`` row warns
instead, reading the questionnaire's own check.

**Built (ADR-017 D11, increment 4; :need:`DEC_ADR_017_I4`).** ``questionnaire`` is refused at
load, naming the entry and the level that set it, for a section id the
catalogue and ``sections`` do not hold, a section in both ``core`` and
``advanced``, a question over a key the manifest does not have, a kind
outside the catalogue's, a step defined (``kind: step``) or redefined (a
step's id under ``questions``), ``choices`` on a kind that takes none, and a
key the block does not read. A question over ``docs.format`` is refused too
(:need:`ADR-018 <DEC_ADR_018>` D11: the docs are Sphinx, ruling 1, and no
level asks otherwise). ``validate`` calls ``core/questionnaire.overridden``,
the function ``catalogue(manifest)`` applies the block with, so a load and a
run judge one rule.

An override either takes effect or says it did not
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The rule ids in ``enforcement.rules`` are checked against the registry, and a key
naming nothing is a **refusal at load** carrying the nearest real id.

**Built (:need:`ADR-018 <DEC_ADR_018>` D1, ruling 19, increment 5).** In a project
whose ``docs.needs.state`` is ``enforced``, ``docs.builds_strict``,
``docs.needs_traceable``, ``docs.design_home``, ``docs.decisions_recorded`` and
``items.decisions_linked`` have a floor of ``block``, and ``docs.mandate_kept``
has it in every project, because the change it refuses leaves the project
migrating. A level at any config level setting one lower (``ask``, ``warn`` or
``off``) is refused at load, once ``docs.needs`` itself has loaded, naming ruling 1,
the level that set it and the routes that remain. A ruling does not lower
one either (ADR-021 ruling 1), and the refusal says so when one is recorded
for it. This removes ADR-001
D25's permanent route for those rules only; ``invariant override``,
``pipeline advance --force --reason``, ``invariant standdown`` and ``invariant uninstall`` stand. Neither environment escape is a refusal: ``INVARIANT_PROFILE``
does not lower a floored rule, and ``INVARIANT_DISABLE`` naming one is ignored
with a note on stderr, for the reason below. A migrating project loads any
level for the five, as before.

Only the *value* used to be parsed. ``rule_level()`` answers ``warn`` for any id it
does not hold, so ``privacy_clean: off`` written beside a real ``privacy.clean``
loaded without error, left the real rule at ``block``, and showed a provenance
entry for the typo that read as though the override had taken. ``doctor`` was
green; ``rules list`` shows only real rules, so the discarded key appeared
nowhere (BUG_050).

This is the library's own central claim pointed at its own configuration.
*"Non-compliance is silent"* is the failure it exists to remove, and a
discarded override is that failure aimed at the operator instead of at the
agent — in the one place it costs most, because an override is the single
control this library hands back. The instinct was already written down twice:
``core.rules.evaluate`` fails loudly on a gate naming a rule that does not exist,
*"A gate naming a rule that does not exist would otherwise pass silently
forever"*, and AUD-08 added exactly this check for a mistyped methodology.

Three properties of the check are deliberate:

- **Refused at load, not warned.** A manifest is read on every command, so a
  warning here is printed hundreds of times and read none of them.
- **``INVARIANT_DISABLE`` warns instead, and proceeds.** It is an escape hatch
  reached in a hurry by someone already blocked; refusing to load the whole
  manifest because one token was mistyped would wedge exactly that caller. The
  unknown token is dropped, named on stderr with the nearest real id, and the
  rest of the list applies.
- **``doctor`` survives it.** ``doctor`` is the command someone runs *because* the
  manifest is wrong, and it resolved the manifest before it could report
  anything — so a refusal at load took out the one command that would explain
  it. An unloadable manifest is now a failed ``manifest valid`` row carrying the
  reason.

One consequence worth naming: editing ``methodology.pipeline`` mid-pipeline does
**not** retune the pipeline already running. The methodology is recorded on
the pipeline at ``start`` and the machine is resolved from that record ever
after, so the manifest edit takes effect from the next ``pipeline start``
(AUD-02/AUD-03).

Resolution order
----------------

For any value, later wins:

1. Library defaults
2. Primary adapter defaults (from ``project.ecosystems[0]``), the flat
   ``commands.*`` included
3. Additional adapters, in listed order, each once. Their ``commands`` go to
   their own ``commands.<ecosystem>`` block; anything else they supply fills
   only a key no adapter has set. Layer 3 never writes over layer 2, so the
   primary wins every key it names (ADR-013 D4)
4. Enforcement profile (for rule levels only)
5. The config levels, later wins (ADR-014 D3):

   - 5a. the user's defaults, ``defaults:`` in ``~/.invariant/config.yaml``,
     labelled ``user:~/.invariant/config.yaml`` (built)
   - 5b. the store, labelled ``store:<name>`` and ``store:<name>#<identity>``
     (built)
   - 5c. the repo's own level, ``.claude/invariant.yaml`` (in-repo) or the
     pointer ``.invariant.yaml``, labelled ``repo:<file>`` (built)

6. Environment overrides (``INVARIANT_*``), for one-off escapes

Layer 3 used to merge every adapter's defaults flat, later wins, which
contradicted "the first is primary": for ``[python, node]`` the flat
``commands.test`` resolved to ``npm test`` while the python adapter read its
output (BUG_097).

Layers 5 and 6 are where the operator exercises authority, and they are held to
a different standard than the rest because of it: a rule id either resolves or
is refused by name. See "An override either takes effect or says it did not"
above.

**Built (:need:`ADR-016 <DEC_ADR_016>` D9, increment 1).** Every ``docs.assess`` key resolves
through layer 5's levels, user ``defaults:`` (5a), the store (5b) and an
in-repo project's manifest (5c), with its provenance label in ``config show``,
like any other key. A list is replaced whole by the level above, never
merged. The pointer keeps refusing them, since it holds only ``version``,
``store`` and ``records`` (ruling 11).

**Built (ADR-016 D9, increment 2).** ``docs.onboarding`` resolves the same
way: user ``defaults:``, the store and an in-repo manifest, each with its
label, and the pointer refuses it.

**Built (ADR-016 D9, increment 4).** The ``docs.adopt`` keys resolve the
same way, each with its label, and the pointer refuses them.
``docs.adopt.source`` is refused at the user level, naming the file (ruling
11): where one project's documentation lives is never every project's
default. ``docs.adopt.mode`` is accepted there, and then each project names
its own source.

**Built (:need:`ADR-017 <DEC_ADR_017>` D4, D5, increment 2).** The questionnaire
writes at layer 5's levels: ``user`` (``defaults:``), ``store`` (the store's own
level), ``store-repo`` (its ``store.repos.<identity>`` block) and ``repo``. An
answer equal to the default it was shown with writes nothing (ruling 4);
one equal to what the levels below its level resolve removes the key from
that level when the level sets it, and says so (ruling 12); any other is
written at its level (``core/questionnaire.plan``). An answer its target may
not hold (``project`` and ``records`` at the user level, ``docs.adopt.source``
there too, a policy key at the pointer) goes to the nearest level that may,
searching towards the project's own level first and then away from it
(``route``), and the questionnaire says so. The user level has a writer,
``core/home.write_user_defaults``: merged into ``defaults:``, a removed key
taking its emptied parents with it, ``version`` and ``repos:`` kept, and a file
holding a comment never rewritten (the block to add by hand is returned).
``write_repo_settings`` and ``write_store_settings`` take keys to remove as
well, and a manifest whose only comment lines are exactly ``init``'s
(``core/stores.INIT_COMMENT``, the constant ``init``'s body writes) counts as
holding none: it is rewritten merged and the comment put back at its end
(ruling 9); any other comment, or init's edited, holds the file as before.
At ``init`` the repo level's answers are folded into the manifest it writes.

**Built (ADR-017 D11, increment 4).** ``questionnaire`` resolves at user
``defaults:``, the store's own level, this repository's block and an
in-repo manifest like any key, each with its label in ``config show``;
``core`` and ``advanced`` are lists, replaced whole by the level above, and
``sections`` and ``questions`` merge by id. The pointer refuses it, as it
refuses every policy key. ``--level store`` and ``--level store-repo`` write
the store's own level and this repository's block (``write_store_settings``'
``top`` and ``repo``, each with its removals).

**Built (ADR-017 D2, increment 1): the reading half.** A resolved
``Manifest`` keeps its config levels as read, ``Manifest.levels``, lowest
first, each with the provenance label its values carry (``user:``,
``store:<name>``, ``store:<name>#<identity>``, ``repo:<file>``), so what one level
itself sets can be told from what resolves. ``core/questionnaire`` reads it
for a question's current value at its target level, and reads the levels a
key may be held at off the rules above: the user level refuses ``project``,
``records`` (``core/home.PROJECT_SPECIFIC``) and ``docs.adopt.source``; in a
store project the repo level is the pointer, holding only
``version``, ``store`` and ``records`` (``core/stores.POINTER_KEYS``), and the
store's own level and its block for the repository hold the rest. Nothing is
written, and no resolved value changes.

The user level (ADR-014 D3, 5a)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (increment 2).** ``~/.invariant/config.yaml``, in the directory
``$INVARIANT_HOME`` moves (ADR-007), is the user level of the configuration.
``core/home`` reads it, and is the one resolution of that directory: the
oracle's ``oracle_home`` asks it, so the oracle's index and the user config
always sit side by side. Its shape:

.. code:: yaml

   version: 1
   store_naming: repo        # repo | url (ruling 14); read and checked
   defaults:                 # level 5a: any manifest key, below a project's own
     methodology: {gates: {coverage_min: 85}}
   repos:                    # identity -> store (D2); read and checked
     github.com/acme/widgets: {store: ~/.invariant/stores/widgets}
   chain:                    # the machine's chain limit (ADR-027 D5, increment 2)
     machine_cap: 10
   signing:                  # signed rulings (ADR-037 D2, increment 1)
     wait_minutes: 10
     signers:
       - {name: Ada, key_id: <base64url>, public_key: <base64url>,
          rp_id: mac.example.ts.net, added: "2026-11-30"}
     revoked:                # ADR-037 D13, increment 3
       - {key_id: <base64url>, revoked: "2026-12-04"}
     minimum_model: fable    # ADR-037 D22, increment 7: null = the host adapter's
     model_ladder: [haiku, sonnet, opus, fable]   # lowest first; null = the adapter's

Its ``defaults`` are merged as layer 5a, **below** the project's own manifest,
for in-repo projects too (ruling 19), so a key the project sets always wins.
A profile named there selects the profile unless the project names one. With
no file, or none of these keys written, the level is empty and nothing
resolves differently. Every value it supplies carries the label
``user:<path>``, the home spelled ``~`` where it lies under the user's home
directory, so ``config show --provenance`` names it; ``doctor``'s ``user defaults``
row lists every one with its key, or says there is none
(``Manifest.user_level_values``). A default a higher level overrides changed
nothing, so it is in neither.

``chain`` is the one block that is the machine's, not a default for every
project: ``machine_cap`` bounds the chained sessions live at once across every
project (:need:`DEC_ADR_027_D16`), which no project's level could say; unset,
there is no cap (:need:`DEC_ADR_038_D4`).

``signing`` is the user's own (:need:`DEC_ADR_037_D2`): the signers whose
passkeys may sign a ruling, written only by ``invariant guidelines signer
add`` at a terminal or, for a further key of a name already registered, by
the oracle page's approval (:need:`DEC_ADR_037_D12`); the keys revoked,
written only by ``invariant guidelines signer revoke`` at a terminal
(:need:`DEC_ADR_037_D13`); and how long a ruling command waits for a signature
(``wait_minutes``, 10 by default, at most 120); and, since ADR-037 increment 7
(:need:`DEC_ADR_037_D22`), the model line: a queue entry whose model stands at
or above ``minimum_model`` on ``model_ladder`` is written only once the user
signs it (:need:`DEC_ADR_037_D23`). Each is the host adapter's when absent or
null (Claude Code: ``fable``, on ``haiku``, ``sonnet``, ``opus``, ``fable``);
a model is placed on the ladder as a forbidden model is matched, ignoring
case, and one on no rung counts as at or above the minimum. The line lives
here and in no project level, so no project's configuration moves it.
Refused at load: a key other
than ``signers``, ``revoked``, ``wait_minutes``, ``minimum_model`` and
``model_ladder``; a revoked entry that is not
a mapping of exactly ``key_id`` and ``revoked`` (a date); a key revoked twice,
or both revoked and a signer; a signer that is not a mapping of
exactly ``name``, ``key_id``, ``public_key``, ``rp_id`` and ``added``, each a
non-empty string, ``added`` a date; two signers with one ``key_id``; a
``wait_minutes`` that is not a number above 0 and at most 120; a
``minimum_model`` that is not one non-empty line of text; a ``model_ladder``
that is not a list of non-empty lines of text, or names a rung twice
(ignoring case). An agent's
Edit or Write that changes the block in any way is refused by
``config.rulings_by_user`` (:need:`DEC_ADR_037_I2`), as is any edit of the
signed-ruling log, and ``guidelines.user_rules_ruled`` verifies each signed
ruling a change adds with the keys this block holds.

The user level holds no project-specific keys except ``repos:`` (D3), so a
project's policy is never set by one operator's home directory alone. Refused
at load, naming the file: a key other than ``version``, ``store_naming``,
``defaults``, ``repos``, ``chain`` and ``signing``; another version; a ``chain`` key other
than ``machine_cap``, or a cap that is not a whole number of at least 1; ``defaults.project`` and
``defaults.records``, which say what one project is and where its records live;
a ``repos`` entry that is not a mapping naming a ``store`` path and nothing else;
and a ``store_naming`` other than ``repo`` or ``url``. A file that exists and cannot
be read is refused too; a home that is no directory reads as no user level,
because an unusable home must never change what a project resolves. A
refusal of the merged configuration that a user default contributed to names
the user level and the keys it set, since the project's own manifest never
set them.

``repos`` is what ``Manifest.locate`` reads to find a repo's store, and
``invariant store link`` writes it. ``store_naming`` is read by ``invariant store init`` when it names a new store (ruling 14).

Finding the project: ``Manifest.locate`` (ADR-014 D2)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Built (increment 2).** ``Manifest.locate(start)`` is the only entry point; it
replaced ``find_root`` and ``load``. It walks up from ``start`` and asks two
questions at each level, in this order:

.. mermaid::

   graph TD
       L["a level, from start upward"] --> M{".claude/invariant.yaml here?"}
       M -- yes --> IR["an in-repo project, exactly as before:<br/>5a the user's defaults, 5c that file"]
       IR --> DQ{"does that file place a record of<br/>DATA_STORE_RECORDS in a store?"}
       DQ -- no --> IRD["done: no store lookup"]
       DQ -- yes --> DS["its data store: the user level's<br/>repos.identity.store, no level layered;<br/>none here: the record unavailable"]
       M -- no --> G{"a git top level (.git here)?"}
       G -- no --> U["the next level up"]
       G -- yes --> P{"a pointer .invariant.yaml here,<br/>or does the identity have a store?"}
       P -- neither --> U
       P -- yes --> S["a store project, rooted here:<br/>5a user, 5b store and store#identity, 5c pointer"]
       U --> L
       U -- "past the filesystem root" --> N["nothing found: refused naming<br/>invariant init and invariant store link,<br/>or the defaults when not required"]

The nearest answer wins, so a linked repo nested inside an in-repo project
finds its own store first, and a plain git repository nested in one is
walked past as it always was. A repo names its store at the first of:

1. its pointer's ``store:``, a path, ``~`` expanded, relative to the repo root;
   or a remote (a URL, or git's ``user@host:path``), found through the user
   level's entry for the identity that ``invariant store clone`` registered
   (ADR-014 D7, increment 5a);
2. the user level's ``repos.<identity>.store``, relative to the user config's
   directory, where the identity is the normalised origin, else the local ID
   (D4);
3. the user level's entry for the repo's local ID, when the repo now has an
   origin that entry is not keyed on: a remote added after the link. The
   lookup still answers, and ``doctor``'s ``repo identity`` row says so and
   offers ``invariant store link --update``. Nothing re-keys by itself.

A store that is named and absent, or that has no ``invariant.yaml``, is refused
naming both. The first clone of a store on a machine is explicit (ADR-014 D7,
ruling 18, built in increment 5a): an absent store's refusal names the
command, ``invariant store clone <remote>``, with ``--path`` and the folder
when a path named it, and a pointer naming a remote with no registration here
is refused naming ``invariant store clone`` with that remote. Nothing clones
implicitly. **A store must list the repo under ``store.repos``**,
by its identity, or by its local ID when the pointer names it; otherwise the
lookup refuses, naming the store, the identity and the line to add, so a
wrong link cannot make one project's gates read another project's records.
While a ``store migrate`` is under way (ADR-014 increment 7a), the refusal
also names the session moving the project, its worktree and the commands that
finish it, read from ``<state root>/migrate.json``
(``core/storemigrate.marker_note``): mid-way through ``--to repo``, the main
checkout finds neither home (ADR-020 D3). ``session merge`` and ``session
resume`` run there all the same, reading the project from the session's
worktree (increment 7b).

**Built (ADR-035 increment 1; :need:`DEC_ADR_035_D5`,
:need:`DEC_ADR_035_D12`, :need:`DEC_ADR_035_I1`).** An in-repo project's
**data store.** ``Manifest._in_repo`` asks for a store only when the
in-repo manifest's own ``records`` place a record of ``DATA_STORE_RECORDS``
in one ("Records and their locations", above); an in-repo project that
places none resolves byte for byte as before. The lookup is the user
level's alone, by the repository's identity, the second and third steps
above (``find_store`` with no pointer): the repository pointer is never
read for an in-repo project, and the committed manifest names no path.

- **The guard holds.** The store must list the identity under
  ``store.repos`` (``store_levels``), or the configuration is refused at
  load, naming the store, the identity and the line to add: a wrong link is
  not a missing store.
- **The block is empty.** The repository's entry under ``store.repos`` must
  be ``{}``: a key there is refused at load, naming it, since it would load
  and do nothing. Nothing of the store is layered (no 5b): the in-repo
  manifest stays the project's one level above the user's defaults.
- **Not on this machine.** With no link for the identity, a repository
  with no identity, or a link naming a folder that does not exist, the
  configuration loads: ``Manifest.data_store`` is ``None`` and
  ``Manifest.unavailable_records`` names the record with the reason and
  ``invariant store link <path>``. A folder that exists but holds no
  ``invariant.yaml`` is no store, and is refused as above, as is a store
  that does not list the identity. ``core/stores`` tells the absent folder
  apart by its own refusal, ``StoreAbsent``, a ``ManifestError``.
- ``invariant store link <path>`` is accepted in an in-repo project whose
  manifest places a record in a data store, and writes the user level's
  link as it does for a store project; ``store init`` there is still
  refused. ``doctor``'s ``data store`` row names the store found or not,
  the identity it lists, its hooks, whether its queue path is clean, and,
  with no remote, that the queue lives on this machine only
  (:need:`DEC_ADR_035_D11`).

The levels of a store project (D3), later wins:

+-------+------------------------------+-----------------------------------+
| Level | Source                       | Label                             |
+=======+==============================+===================================+
| 5a    | the user's ``defaults``      | ``user:~/.invariant/config.yaml`` |
+-------+------------------------------+-----------------------------------+
| 5b    | the store's                  | ``store:<name>``                  |
|       | ``invariant.yaml``, without  |                                   |
|       | its ``store`` block          |                                   |
+-------+------------------------------+-----------------------------------+
| 5b    | that file's                  | ``store:<name>#<identity>``       |
|       | ``store.repos.<identity>``   |                                   |
|       | block                        |                                   |
+-------+------------------------------+-----------------------------------+
| 5c    | the pointer's ``records``,   | ``repo:.invariant.yaml``          |
|       | when there is a pointer      |                                   |
+-------+------------------------------+-----------------------------------+

``<name>`` is the store's folder name, shown for reading only: a store is
matched by identity, never by its name. The repo level is never required:
a store project with no pointer resolves from 5a and 5b. The manifest's
``path`` is the pointer when there is one, else the store's ``invariant.yaml``;
its ``root`` is the repo's git top level, where commands run; its ``store`` says
which store, how it was named, and the key it is listed under. The state
root does not move: it is still the repo's git common directory.

**The pointer is minimal by design.** It may hold ``version``, ``store`` and
``records``, and any other key is refused naming it, so a store project's
policy lives in its store and is reviewed there. A pointer alone, with no
store and no link, still makes a project, resolved from the user level and
the library's defaults.

**Refused in a project defined by a pointer alone: ``guidelines.baseline``.**
Until increment 4c-2 the shrink gate read the base branch's manifest at
``.claude/invariant.yaml`` in the repo, so a baseline was refused in any
project whose manifest was not in its repository. It now reads the base's
manifest where the project's level lives (``Manifest.location``), so a store
project's baseline loads (:need:`DEC_ADR_014_I4C2`). A pointer may set no
policy key, so with no store a baseline could come only from the user level,
which no base branch holds; that one case stays refused.

The store's own ``invariant.yaml`` may also not set ``store_naming``: a store is
named when ``store init`` creates it, before any store level exists, so only
the user level's ``store_naming`` is read (ruled 2026-11-06, ADR-014 D2).

A refusal about a project the walk found names it: ``ManifestError`` carries
``project_root`` and ``manifest_path``, which ``doctor`` prints and the CLI's
cross-project lookup uses (ADR-011). Two questions are asked of ``locate``
rather than of a file's existence: ``Manifest.is_project_root(path)``, which
the oracle's five checks ask (ADR-014 D10; an in-repo manifest still answers
by its existence alone, and a store project that does not load is still a
project), and ``set_by_project(key)``, whether the repo or store level set a
value, which the oracle's index asks to decide whether a project named
itself.

``invariant config show`` prints the fully resolved configuration with the
provenance of each value, because "why is this rule blocking me" must be
answerable without reading the library's source.

Adapters
--------

An adapter is a Python class exposing ecosystem knowledge:

.. code:: python

   class Adapter:
       id: str
       def detect(self, root: Path) -> bool: ...
       def default_commands(self) -> dict[str, str | None]: ...
       def parse_test_output(self, stdout: str, stderr: str, code: int) -> TestResult: ...
       def parse_coverage(self, raw: str) -> dict[str, float]: ...
       def source_files(self, changed: list[Path]) -> list[Path]: ...
       def carries_executable_code(self, path: Path) -> bool | None: ...
       def expected_failures_are_strict(self, root: Path, selectors) -> bool | None: ...
       def test_scope_of(self, extra_tokens) -> str | None: ...
       def owns_selector(self, selector: str) -> bool: ...
       def failing_test_ids(self, stdout: str, stderr: str, bundle, *, root) -> list[str] | None: ...
       def selector_for(self, test_id: str, template: str | None) -> str | None: ...   # ADR-041 D9
       def hazards(self) -> list[Hazard]: ...
       def command_hazards(self, command: str, *, device_named: bool = False) -> CommandReading: ...  # ADR-041 D6
       def command_reading(self, command: str, *, device_named: bool = False) -> CommandReading: ...  # asked by every run
       def references(self, path: Path, relative: Path, root: Path) -> list[Reference] | None: ...  # ADR-012 D4
       def can_import(self, relative: Path) -> bool | None: ...  # DEC_ADR_012_B188
       def markers(self, relative: Path, text: str) -> list[Marker] | None: ...  # ADR-041 D7
       def is_generated(self, relative: Path, text: str) -> bool: ...
       coverage_applicable: bool                                   # ADR-015 D1
       coverage_reason: str
       def claims(self, relative: Path, root: Path) -> bool: ...
       def annotate(self, result: TestResult, root: Path) -> TestResult: ...
       def init_settings(self, root: Path) -> tuple[dict, list[str]]: ...
       yields_to_held_content: bool                                # BUG_118
       def holds(self, relative: Path, root: Path) -> bool: ...
       def yields_to(self, root: Path, others) -> bool: ...

``coverage_applicable``, ``claims``, ``annotate`` and ``init_settings`` are ADR-015
D1's, built with the ``sphinx`` adapter (below). Every other adapter keeps the
base answers: coverage applies, nothing is claimed, a run is not annotated and
``init`` writes nothing for it.

``test_scope_of`` is asked by ``sweep.no_full_run`` at the hook, about a shell
call led by the project's own ``commands.test`` or ``commands.coverage`` template:
are the tokens after it the whole suite (``"full"``), a subset (``"scoped"``), or
"cannot tell" (``None``)? Only ``"full"`` fires the rule, so it is claimed only on
positive evidence — the base answer is "full" for nothing extra and doubt for
anything else. Python reads pytest's narrowing arguments (a positional, ``-k``,
``-m``, ``--lf``, ``--ff``, ``--deselect``) and its known non-narrowing options;
Swift reads ``-only-testing:`` and doubts ``-skip-testing:``; node claims nothing
past the bare script (ADR-010 D5).

``owns_selector`` is asked only where several ecosystems are declared, to
route a scoped run (see "Several ecosystems"). It claims a selector only on
positive evidence, from the adapter's test-file convention; ``False`` leaves
the run with the primary.

``failing_test_ids`` is asked by ``sweep run``: which tests failed, each named as
a selector ``commands.test_one`` takes back, so a new red can be re-run alone
and filed under that identity. ``root`` is the project root the run ran in,
for a reader that must place a printed path. Python reads pytest's short
summary (``FAILED`` and ``ERROR`` lines); Swift reads the result bundle's failed
test cases, else the console's failed case lines, as
``<bundle>/<Class>/<method>``; Dart and Flutter read the reporter's ``Failing
tests:`` list (below); node and generic answer ``None``, and the sweep files one
``suite:red`` for a red run instead of guessing at identities (ADR-010 D5).

``selector_for`` is asked by ``sweep run`` before it re-runs a new red alone:
the ``{selector}`` value that runs this one identity through the project's
``commands.test_one`` template, handed in unresolved (``None`` where none is
set). The base answer is the identity quoted as one shell word, which is what
a pytest node id or an ``-only-testing:`` selector needs. ``None`` is "this
identity cannot be re-run alone through this template", and the sweep then
keeps the red and notes that it could not be re-run alone (ADR-041 D9,
:need:`DEC_ADR_041_I5`).

``expected_failures_are_strict`` is asked only by the red-phase recorder, about
a run that exited clean with expected failures counted (``TestResult. expected_failures``). ``True`` lets it record the run as red; only the Python
adapter answers, from a literal ``strict=True`` on the selected files' ``xfail``
marks, and every other adapter says "cannot tell" (ADR-006 D5–D6).

``hazards()`` is the interesting one. It returns known ecosystem traps that the
engine surfaces as context or as pre-flight checks — cases where a command's
exit code does not mean what it appears to mean. The ``swift_xcode`` adapter
ships with several: an exit status that indicates whole test suites were
silently dropped rather than run, a destination argument whose name-based form
resolves to a device that may not exist, and a debug device build whose main
binary carries no symbols so that symbol lookups return empty for every query.

A hazard is not a rule. Rules gate transitions; hazards annotate results so
that a green is not mistaken for proof. ``parse_test_output`` returning
``passed=True`` alongside a hazard flag is how the library says "this looks
green, and here is the specific reason that might be a lie."

A hazard may be a fact about the command rather than its output (ADR-041 D6,
:need:`DEC_ADR_041_I6`). ``Hazard.command`` is a regex over the resolved
command beside ``detect`` over the output, and ``command_hazards`` answers
what a regex cannot read, such as whether an argument names a device. Every
run invariant records, a test, a coverage, a build and a lint run and every
sweep run, asks ``command_reading`` of its resolved command: the hazards it
finds mark the run as an output hazard does, so a test run carrying one fails
``test.all_pass``, a build ``build.passes``, a lint ``lint.clean`` and a sweep
leg reads ``fail``; its notes, such as "cannot tell whether a device is
named" for a command an adapter cannot read, are written on the run.
``device_named`` is set for a sweep leg whose template carries its target's
declared ``device``, so the adapter is not asked whether one is named. The
base claims nothing.

``markers`` is the ``markers`` guideline engine's question (ADR-041 D7): the
suppressions, coverage ignores and golden rewrites a file holds, each
``{kind, name, line}``, read through the adapter's own masks so a marker's
text inside a string never counts, ``None`` where the adapter cannot read the
file. ``is_generated`` says a file is its ecosystem's generator's, which sets
it aside from the marker rules. The base answers ``None`` and ``False``.

``default_commands`` has a quieter failure, and it is the one that costs most
because nothing reports it. A default names a tool; it does not guarantee the
tool is installed. The Python adapter defaults ``lint`` to a bare ``ruff check .``,
which needs ``ruff`` on PATH — where it is absent the command does not fail the
check, it fails to *spawn*, and "the linter could not run" is indistinguishable
in a report from "the linter found nothing". Five consecutive sessions in this
repository recorded lint as NOT RUN and moved on before one of them tried an
invocation that resolved. The node adapter's ``npm run lint`` has the same shape:
it assumes a script the project may never have defined.

The rule is the one ``parse_coverage`` states from the other direction — a
reading that can come back clean for the wrong reason is the one to refuse. A
project overrides the default with an invocation that resolves through a
declared, locked dependency rather than through whatever happens to be on PATH;
pinning is part of the fix, because an unpinned linter moves the finding
baseline without a change to a line of source. An unrunnable gate is worse than
an absent one: an absent gate is visibly absent, while an unrunnable one reads
as a pass.

``parse_coverage`` has a trap of its own, and it is the quiet kind. A reporter's
table layout belongs to the reporter, so a parser keyed to that layout breaks
whenever the layout legitimately varies — and it breaks by returning ``{}``,
which is indistinguishable from "nobody has measured yet". The Python adapter
required exactly two numeric columns, which is coverage.py's non-branch table;
every project setting ``branch = true`` got four, matched nothing, and could
never satisfy a coverage floor at all (BUG_011). The rule is therefore to
anchor on what the adapter does own — the source extension — and to read a
table ROW rather than a column count: the name, then whatever numeric cells
this version emits, then the first percentage. Not "anything up to the first
percentage", which reads ``pytest -v``'s per-test progress line as a
measurement; per ``Hazard.can_overstate``, a reading that can come back HIGH is
the one a parser must refuse.

``carries_executable_code`` is the other three-valued answer, and it is asked
only to explain a coverage row that is **absent**. Reporters emit nothing for
a file with no executable lines — a bare protocol, an enum of cases, a
typealias — and that silence is indistinguishable from a file the run never
measured. ``True`` and ``False`` are claims; ``None`` means "cannot tell", and a
caller deciding whether to *relax* must treat it as "do not relax", exactly as
with ``git.branch_files``. The generic adapter knows no language, so it always
answers ``None``. The two wrong answers are not symmetrical and an
implementation must prefer the first: calling an inert file live costs a
spurious block, which is visible and sends someone to look; calling a live
file inert passes unmeasured code silently.

**Dart and Flutter (:need:`ADR-019 <DEC_ADR_019>`).**
``dart`` and ``flutter`` are detected from ``pubspec.yaml`` (``flutter`` when it
names an ``sdk: flutter`` dependency) and differ only in their runner:

.. code:: yaml

   project:
     ecosystems: [flutter]        # or [dart] for a pure Dart package
   # defaults, for dart (flutter: `flutter test`, `flutter test --coverage`):
   #   test:            dart test
   #   test_one:        dart test {selector}
   #   lint:            dart analyze
   #   coverage:        dart test --coverage-path={result_bundle}/lcov.info
   #   coverage_one:    dart test --coverage-path={result_bundle}/lcov.info {selector}
   #   coverage_report: cat {result_bundle}/lcov.info

The report is written inside the per-run result bundle, which is cleared
before each run, so a run that wrote none is refused rather than read as the
last one. ``parse_coverage`` reads lcov records (``SF:`` ... ``LF:`` ... ``LH:`` ...
``end_of_record``) and summary rows (``<path>.dart  <hit> <found>  <pct>%``) alike.
A project whose coverage command is its own script printing such rows sets
``commands.coverage_report: null``, because the script prints the measurement
itself; left at the default, the report leg reads an empty bundle and the run
is refused. Test counts come from the reporter's closing line per run
(``+P ~S -F: ...``), summed across runs, and ``No tests ran.`` is a hazard.
``carries_executable_code`` answers ``False`` only for a file marked
``// coverage:ignore-file`` and one holding only directives, typedefs, plain
enums and abstract signatures, the shapes the reporter writes no record for.
A package-relative ``SF:`` path suffix-matches a same-named file in another
workspace package, so a workspace reads coverage through rows that name
project paths. Both adapters offer the ``mask`` and ``imports`` guideline
engines for ``.dart`` (ADR-041 D8, :need:`DEC_ADR_041_I4`): a ``pattern`` rule
``in: code``, ``comments`` or ``strings`` reads a ``.dart`` file through one
reader of its comments and strings, and a ``.dart`` edit that changed only
comments or layout is set aside by ``coverage.meets_floor`` and by a cochange
``executable`` trigger. A file that reader cannot finish (an unclosed comment
or string, or interpolation nested past its bound) gets no mask and no
reduction. The docs assessment's source areas are the ``lib/src/``
subdirectories of the root package and of each member of a pub workspace.
A red run's failing tests are read from the reporter's closing ``Failing
tests:`` list, each ``<path>: <full name>`` named ``<project-relative
path>::<full name>``: ``flutter test`` prints the path absolute, and one outside
the project, or one naming no file there, leaves the whole run unnamed
(``suite:red``). Each is re-run alone through ``<path> --name '^<name>$'``, the
name escaped by Dart's regular-expression rules and the whole quoted for the
shell, never ``--plain-name``, which matches a substring; a ``test_one`` that
does not lead with ``dart test`` or ``flutter test`` (a script taking package
folders) gets no selector, and the red is kept. ``test_scope_of`` reads a
positional path, ``--name``/``-n``, ``--plain-name``/``-N``, ``--tags``/``-t`` and
``--exclude-tags``/``-x`` as narrowing, ``--reporter``/``-r``, ``--coverage``,
``--coverage-path``, ``--concurrency``/``-j`` and ``--no-pub`` as leaving the run
full, and anything else as doubt (ADR-041 D9, :need:`DEC_ADR_041_I5`).
``flutter`` reads two hazards from a run's resolved command (ADR-041 D6,
:need:`DEC_ADR_041_I6`): ``flutter_test.update_goldens``, a ``flutter test``
carrying ``--update-goldens``, which passes by rewriting what it compares
against; and ``flutter.no_explicit_device``, a ``flutter test`` of a path under
``integration_test/``, a ``flutter drive`` or a ``flutter run`` with no ``-d``
or ``--device-id``. ``flutter build`` names its target in its subcommand and is
never the second. A command led by neither ``flutter`` nor ``dart`` (a script,
a container or VM runner) is noted "cannot tell whether a device is named"
and raises nothing; a target holds its device through a declared ``device``
instead. Both adapters offer the ``markers`` engine (ADR-041 D7): ``//
ignore:`` and ``// ignore_for_file:`` names, ``coverage:ignore-line``,
``-start``, ``-end`` and ``-file``, and ``autoUpdateGoldenFiles = true`` in code,
each read through the same comments-and-strings reader, and an
``analysis_options.yaml``'s ``analyzer: errors: <name>: ignore``, ``linter:
rules: <name>: false`` and ``analyzer: exclude`` globs, read as YAML. A
``.dart`` file whose first non-blank line holds ``GENERATED CODE - DO NOT
MODIFY BY HAND`` is generated. A Dart or Flutter project's default guidelines
include the three marker rules (``dart.suppression_added``,
``dart.coverage_ignore_added``, ``flutter_test.update_goldens``), which
``invariant guidelines adopt`` adds to a project's ruleset.

**Sphinx (:need:`ADR-015 <DEC_ADR_015>` D1, built in :need:`ADR-018 <DEC_ADR_018>` increment 2).**
``sphinx``, also selected as ``docs``, is for a project whose own content is a
Sphinx project: a documentation repository, with no unit tests and no code to
measure.

.. code:: yaml

   project:
     ecosystems: [sphinx]
   vars:
     srcdir: source               # written by init: the directory holding conf.py
   # defaults:
   #   build:     sphinx-build -E -W --keep-going -n -b html {srcdir} {result_bundle}/html
   #   test:      sphinx-build -E -W --keep-going -n -b linkcheck -D linkcheck_retries=2 {srcdir} {result_bundle}/linkcheck
   #   test_one:  the test, then {selector}
   #   lint, coverage, coverage_one, coverage_report: none

- **Detection.** A ``conf.py`` at the root or under ``docs/``, ``doc/`` or ``source/``
  (each also one ``source/`` deeper). The docs project's source directory is
  skipped, as the engine resolved it (``docs.needs.srcdir``, or its default
  rule) and handed it to the adapter when it was made (``docs_srcdir``,
  ADR-020 D8, built in its increment 1); an adapter told nothing skips
  nothing, never a fixed ``docs/``. ``init`` tells it a new project's
  ``invariant-docs/``, and an existing project's own. So a Python project
  whose only Sphinx tree is its starter-shaped docs project at ``docs/`` is
  ``python``, not ``sphinx``, and a documentation repository keeping its
  content at ``docs/`` is detected as ``sphinx``, its docs project beside it
  in ``invariant-docs/`` (BUG_118's second cause). Two remaining trees are not
  guessed between: ``init`` writes no ``srcdir`` and its report names both.
  A ``pyproject.toml`` or ``setup.py`` beside a content tree does not make the
  repository ``python`` when every ``.py`` file it has (outside the docs
  project, dot directories and virtual environments) is the tree's own:
  ``conf.py``, an ``_ext/`` extension, or anything under a tree below the
  root. Python then yields and the project is ``sphinx`` alone; one more
  module anywhere keeps ``python`` first with ``sphinx`` stacked
  (:need:`DEC_ADR_015_B118`, BUG_118's first cause).
- **Commands.** ``-E`` re-reads every source, because an incremental build
  validates nothing it skips; ``-W`` turns a warning into a failure; ``-n`` is
  nitpicky; ``--keep-going`` reports every warning before failing. A failed
  link is retried once (``linkcheck_retries=2``). The output goes into the
  per-run result bundle under the state root, which the pipeline clears
  before each run, so a build never writes into the tree and two sessions
  never share an output directory. ``{srcdir}`` is a ``vars`` entry ``init`` fills
  in (``init_settings``). When the source directory's ``conf.py`` lists
  ``sphinx_needs`` in ``extensions``, ``init`` also writes ``commands.test`` and
  ``commands.test_one`` with the needs builder after linkcheck, joined with
  ``&&``, each carrying ``-E -W -n``, so sphinx-needs' own warnings fail the
  test. ``conf.py`` is read without running it: ``extensions`` from its literal
  assignments, ``+=``, ``append`` and ``extend``; where it is built at run time
  ``init`` says it could not read it and writes the linkcheck test alone. A
  secondary ``sphinx`` gets the same commands under ``commands.sphinx``.
- **Reading a run.** Every ``WARNING:``, ``ERROR:``, ``CRITICAL:`` and ``SEVERE:``
  line, and every linkcheck ``broken`` line, is a failure, named by document,
  line and warning type (``[ref.doc]``, ``[needs.link_outgoing]``; a docutils
  message carries its type on the line quoting the source). A run with any
  is not passed, whatever its exit status. The executed count is the
  documents each step read (``updating environment: N added, M changed``),
  summed over the steps. The record's note names the first eight failures and
  counts the rest, with the tree's paths spelled from the project.
- **Hazards.** ``sphinx.warnings_not_errors`` (a build without ``-W``: "build
  succeeded, N warnings") and ``sphinx.incremental`` (a build without ``-E``:
  "loading pickled environment") can overstate. ``sphinx.linkcheck_network``
  (a broken link whose reason is a connection, name-resolution or timeout
  error) can only understate. ``conf.py`` settings that narrow what passes
  (``linkcheck_ignore``, ``linkcheck_anchors = False``, ``nitpick_ignore``,
  ``nitpick_ignore_regex``, ``suppress_warnings``) are the project's stated
  choice: ``annotate`` notes each on the run with its pattern count, and none is
  a hazard, so none fails ``test.all_pass``.
- **Coverage is not applicable**, by name. ``coverage_applicable`` is false,
  with the reason "a documentation build executes no measurable lines". For a
  touched file the adapter claims (anything under a source directory, its
  documents, ``conf.py``, templates, static files and extensions; with
  ``conf.py`` at the root, only ``conf.py``, the documents and ``_static`` and
  ``_templates``), ``coverage.meets_floor`` answers *N/A: the sphinx adapter
  declares coverage not applicable, because a documentation build executes no
  measurable lines*, naming the files. Stacked with an ecosystem that has
  coverage (ADR-013), the other files are held to the floor as before, and the
  claimed ones are named in the verdict as set aside. ``doctor`` shows a
  ``coverage`` row, ``not applicable (sphinx)``.
- **Selectors.** ``owns_selector`` claims a document (``.rst``, or a MyST
  ``.md``). Several are appended together, which ``sphinx-build`` reads as the
  documents to write. ``test_scope_of`` is "full" with nothing after the
  command, "scoped" with filenames alone, and doubt for anything else.

**The lane (:need:`ADR-015 <DEC_ADR_015>` D2, built in its increment 2).** A
documentation repository runs ``methodology.pipeline: docs-project``, a shipped
lane: ``drafting``, ``reviewing`` and ``committed``, landing on ``test.all_pass``
(the test above) and ``privacy.clean``, with no red test, no coverage and no
build step (rulings 5 and 6; ``state_model.rst``). ``doctor``'s command rows
follow the lanes the project's sessions can run, ``commands.build`` and
``commands.lint`` are never required (a set one arms ``build.passes`` or
``lint.clean``, which ``docs-project`` does not carry, ADR-041 D1, D5), and an
unset ``commands.coverage`` passes where
every declared adapter declares coverage not applicable (``cli.rst``,
``doctor``).

**Accepted, not yet built (:need:`ADR-015 <DEC_ADR_015>` D3 to D5).** The
derivation of commands from CI (D3, D4). Adapters also gain
``related_selectors(changed)`` and ``global_inputs()`` for the measured cadence
(D5, increment 4). The docs project of ADR-018 is built by ``invariant docs build`` from its own environment, never through ``commands.*`` (ADR-018 D3,
D5; built in increment 3).

Backends for work items
-----------------------

.. comp:: The ``markdown`` items backend
   :id: COMP_ITEMS_MARKDOWN
   :part_of: COMP_CORE_ITEMS

   One Markdown file per item under ``items.path``, with YAML front matter.

.. comp:: The ``json`` items backend
   :id: COMP_ITEMS_JSON
   :part_of: COMP_CORE_ITEMS

   One JSON store of every item.

.. comp:: The ``sphinx_needs`` items backend
   :id: COMP_ITEMS_SPHINX_NEEDS
   :part_of: COMP_CORE_ITEMS

   Items as ``idea`` and ``bug`` needs on an rST page of the docs project, with
   their history in an ``invariant-history`` comment; invariant's own backlog
   (``docs/backlog.rst``).


The item model is fixed; storage is pluggable, so a project keeps whatever
format it already uses.

+------------------+------------------+-----------------+----------------+
| Backend          | Stores as        | Body written in | Notes          |
+==================+==================+=================+================+
| ``markdown``     | One file per     | Markdown        | Default;       |
|                  | item,            |                 | git-native, no |
|                  | frontmatter      |                 | tooling        |
|                  | fields           |                 |                |
+------------------+------------------+-----------------+----------------+
| ``sphinx_needs`` | Directives in a  | rST             | For projects   |
|                  | reStructuredText |                 | already        |
|                  | file             |                 | rendering a    |
|                  |                  |                 | needs graph    |
+------------------+------------------+-----------------+----------------+
| ``json``         | One JSON         | Markdown        | For machine    |
|                  | document         |                 | consumption    |
+------------------+------------------+-----------------+----------------+
| ``none``         | Nothing          | —               | Work-item      |
|                  |                  |                 | domain         |
|                  |                  |                 | disabled       |
+------------------+------------------+-----------------+----------------+

The body format is the backend's own (``body_format``, ADR-018 ruling 20).
``item migrate`` compares the two: the same format moves a body as written,
Markdown to rST converts it through the docs environment's pandoc, and rST
to Markdown is refused for any item carrying a body (cli.md, "Work items").

A backend implements read, write, list, transition-persist, ``add`` (a new item,
with an optional placement it honours or refuses), ``taken_ids`` (every id it
has spent, closed store included) and ``field_refusal`` (why it cannot hold a
field name, if it cannot; ``item set`` asks before it writes,
:need:`DEC_ADR_023_D1`). ``markdown`` and ``json`` hold any plain name;
``sphinx_needs`` refuses the options the need directive itself owns (``tags``,
``links``, ``hide``, ``delete`` and the rest the docs project's ``conf.py`` never
declares as fields), because written there they would act on the need. The lifecycle FSM, and the rules for what
``item new`` may set, live above it in ``domains/workitem``, so switching backends
does not change item semantics. The id scheme (``items.id_strategy``) is shared
by every backend in ``core/items``, and reads ``taken_ids``.

**A transition never drops or rewrites body text**, on any backend: it writes
the status and the history rows and nothing else the item holds. Each backend
carries a round-trip test on the ruled closure path that proves it — the
markdown body byte for byte, the JSON ``body`` value, and on ``sphinx_needs`` a
diff in which the status line is the only line that changes and the only
lines added are the transition's history rows (IDEA_019, BUG_073). A ruling's
``ruling`` and ``evidence`` keys travel in the history rows, so they are kept
wherever history is: in the markdown frontmatter, the JSON document, and the
``sphinx_needs`` entry's history block (below).

**A field change is a row of its own kind** (IDEA_051,
:need:`DEC_ADR_023_D2`). ``item set`` writes the changed fields and one row
per field — ``field``, ``was``, ``now``, ``reason``, ``date`` and, when given,
``evidence`` — and, like a transition, nothing else the item holds: not the
status, the residue, the title or the body. The row has no ``from`` and
``to``, and every backend stores it as it stores any row. On ``sphinx_needs``
the save is the same patch: the changed option's lines, a removed option's
lines or one inserted option line, plus the history block, and every other
byte of the file is unchanged.

The ids a store has spent, and the closed store
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``items.closed_path`` declares a **closed store**: where a project keeps the
entries it has retired out of the open backlog, in the backend's own format —
a reStructuredText file for ``sphinx_needs``, a JSON document for ``json``, a
directory of item files for ``markdown`` — read by the same backend class. It is
unset by default, so a project that keeps one store grows no archive. Agreed
once for both of its readers, BUG_074 (c) and IDEA_019's retirement.

Set, the backend's ``taken_ids()`` is the union of the ids in both stores, and
both questions that need "has this id been spent" ask it: numeric and slug
minting (``next_id``), and the uniqueness check on an explicit id given to ``item new`` (below). A retired id is therefore never minted again and never accepted
again. A declared closed store that does not exist is an **error**, not an
empty store: read as empty, a mistyped path would let minting hand out a retired
id with nothing to say the scan saw nothing.

No transition writes the closed store. The one writer is ``item migrate --closed-path`` (ADR-018 D14, increment 6), which fills a new closed store,
in any backend, with the items in a terminal state, and reads the source's
closed store as well as its open one. Their bodies are converted as the
open store's are (ruling 20). Otherwise reading it is the whole of
what the key does; ``item list``, ``show`` and ``transition`` still read the open
store alone, and the store is not one of the declared writable stores above.
Retiring an entry into it on a closing transition is still deferred — see the
state model, "Retirement is deferred" — and when it lands the key joins
``items.path`` as a declared store.

What ``item new`` writes
~~~~~~~~~~~~~~~~~~~~~~~~

``item new`` files an item in its machine's initial state, and every ``--field``
it is given is either honoured or refused — never dropped, never written twice
(BUG_074 (a)):

.. mermaid::

   graph TD
       F["item new --field k=v ..."] --> P{"each pair key=value,<br/>no key given twice?"}
       P -- no --> R1["refused, nothing filed"]
       P -- yes --> K{"key is status / type /<br/>title / residue / history?"}
       K -- yes --> R2["refused, naming the surface that sets it<br/>(status: item transition)"]
       K -- no --> I{"key is id?"}
       I -- no --> M["minted id from taken_ids()<br/>(open + closed store)"]
       I -- yes --> U{"well-formed, and unspent in<br/>taken_ids(), case-insensitively?"}
       U -- no --> R3["refused, naming the clash<br/>and the store holding it"]
       U -- yes --> X["explicit id replaces the minted one"]
       M --> A["backend.add(item, section, after)"]
       X --> A
       A --> S{"placement named?"}
       S -- "no" --> D["sphinx_needs: after the last entry of its type (BUG_006);<br/>markdown, json: saved as before"]
       S -- "yes, sphinx_needs" --> N{"names exactly one<br/>section / entry?"}
       N -- yes --> W["written at the end of that section's own content,<br/>or directly after that entry"]
       N -- no --> R4["refused, nothing filed"]
       S -- "yes, markdown / json" --> R5["refused: no sections to place in"]

``status`` is refused rather than honoured because a status is reached through a
transition and its gates — ``filed → reproduced`` needs evidence a new item does
not carry — and ``item new`` choosing one would be a route around them. The
others name keys the item model already has its own surface for. The explicit
id's case-insensitive comparison is for the markdown backend, which names a
file after the id: on a case-insensitive filesystem ``bug_001`` and ``BUG_001`` are
one file, and the second save would overwrite the first.

The ``sphinx_needs`` round trip
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A reStructuredText backlog is usually written by hand, so the backend's
guarantee is about bytes, not just fields: **a save rewrites only the lines
holding a value that changed.** A transition replaces the ``:status:`` line (or
inserts one after ``:id:`` if there was none), adds its rows to the entry's
history block (below), and does nothing else — a wrapped
option, its continuation indentation, inline roles, trailing whitespace, the
blank lines around the entry, neighbouring entries and the file's line endings
survive byte for byte. A changed field rewrites that option's lines, a removed
one deletes them, a new one is inserted after the last option; a changed body
replaces the body and keeps the separation from whatever follows. Re-rendering
an entry from its parsed fields is what reflowed wrapped values and dropped the
blank line before the next heading (BUG_065).

**A save never removes or rewrites a line outside the spans it means to
change.** The lines an edit replaces are exactly the lines the read assigned
to that option, the title or the body; a line the read cannot classify belongs
to none of them and is never touched. Before writing, the backend re-reads its
own result: if the entry is not found again, the entry count moved, or the
title, status or a field would read back differently from the item being
saved, or a field the item no longer holds would still read back (an
``item set --unset``, :need:`DEC_ADR_023_D2`), it refuses with an error and
the file is unchanged — a stray line is worse than no write. An item without an id is refused outright. A value or
title holding a line break is written on one line, joined the way a re-read
joins a wrapped value.

Reading follows indentation rather than leading characters. The option block
ends at the first blank line (BUG_007). Inside it, each line is one of three
things:

- **An option** — ``:name:`` at the option column, followed by the value. The
  space after the marker is optional (``:area:value`` reads as ``area`` =
  ``value``, as this backend always has), with one exception: a backtick right
  after the closing colon makes the line an inline role (:literal:`:doc:\`x\``,
  :literal:`:ref:\`y\``, :literal:`:py:func:\`z\``), never an option.
- **A continuation** — any line indented deeper than the option column. It
  continues the line above it whatever it opens with, so a wrapped value
  whose next line begins with an inline role stays in that value.
- **Unclassified** — any other line at the option column (an inline role,
  stray prose). It joins no value and is preserved verbatim by every save,
  and so is a deeper line continuing it.

**Residue is one option, and lossless** (ADR-018 increment 6). Its entries
are joined by ``;``, and an entry's own ``;`` is written ``\;`` and its ``\`` as
``\\``, so an entry holding a semicolon reads back as one entry. Those two are
the only escapes, and any other backslash reads as written, so a residue
written before the escape existed reads as it always has.

Lines are split on CRLF, a lone CR and LF, and each keeps its own terminator
on write, so a CR-only file stays CR-only and a file with mixed endings keeps
them line by line. A form feed, ``\x85`` and the Unicode line and paragraph
separators are not line breaks here: ``str.splitlines`` would split a title on
them and write it back joined by a newline that was never in the file.

A new entry lands after the last entry of its own type, separated from what
precedes and follows it by a blank line (BUG_006); with no entry of that type
it is appended to the end. That is the rule when the caller names no
placement, and it does not parse the document's structure.

A caller can name one (BUG_074 (b)): ``--section "<title>"`` puts the entry at
the end of the section with that title, of any level, and ``--after <id>``
directly after that entry. A **title** is a line at column 0 underlined — and
optionally overlined with the same line — by one punctuation character repeated
at least as long as the title, docutils' own condition for a title it accepts
without complaint; an indented line never is, which keeps directive bodies out.
"The end of the section" is the end of its **own** content — after its last
non-blank line, before the next title of any level — because in
reStructuredText everything after a subsection's title belongs to that
subsection, and the wider reading would file the entry under whichever
subsection came last. A title or id that names nothing, a title two sections
share, and both options at once are refused with the file unchanged; none of
them falls back to the default, because an entry filed in the wrong section is
the commit-shaped repair job the option exists to remove. The markdown and
json backends have no sections and refuse either option.

**History is a comment at the end of the directive body** (BUG_073; the
user-approved option B of 2026-10-21). The rows are the same ones the other
backends store — ``from``, ``to``, ``reason``, ``forced``, and on a ruled transition
``ruling``, ``evidence`` and ``intermediate``; a field row's ``field``, ``was``,
``now``, ``reason``, ``date`` and ``evidence`` — written as YAML, indented one step
under a marker line at the directive's own option column, after a blank line:

.. code:: rst

   .. bug:: A defect
      :id: BUG_001
      :status: fixed

      The body.

      .. invariant-history:
         - from: filed
           to: reproduced
           reason: null
           forced: false
           ruling: maintainer, 2026-11-09
           evidence: 0123456789abcdef0123456789abcdef01234567
           intermediate: true
         - from: reproduced
           to: fixed
           ...

The marker carries **one** colon, and must: ``name::`` is directive syntax,
and an unknown directive is an error a strict Sphinx build fails on, while
``.. invariant-history:`` is a reStructuredText comment. A comment renders
nothing and needs no ``conf.py`` registration (checked against Sphinx 9.1.0,
docutils 0.22.4 and sphinx-needs 8.1.1: the double-colon spelling the option
was first sketched with fails ``-W`` as ``Unknown directive type``).

Reading, the first marker line in the body opens the block, and it runs over
every following line that is blank or indented deeper than the marker; none
of those lines is body, so the body round-trips. Body text a person wrote
after the block is still body and stays where it is. A block that is not
YAML, or not a list of rows, is an **error** naming the entry and the line,
never an empty history: read as empty, the next save would write the item's
empty history over the audit trail.

.. mermaid::

   graph TD
       T["save(item)"] --> B{"body changed?"}
       B -- yes --> R["replace the body span:<br/>new body, then the block"]
       B -- no --> H{"history changed?"}
       H -- no --> N["no history edit"]
       H -- yes --> E{"block present?"}
       E -- no --> I["insert blank line + block<br/>after the entry's last line"]
       E -- yes --> F{"rows left?"}
       F -- yes --> W["rewrite the block's own span"]
       F -- no --> D["remove the block and<br/>the blank line before it"]
       R --> C["re-read: title, status, fields,<br/>history as saved?"]
       N --> C
       I --> C
       W --> C
       D --> C
       C -- no --> X["refused, file unchanged"]
       C -- yes --> O["written"]

Writing, a transition with no block inserts one, blank line first, after the
entry's last non-blank line; with a block, it rewrites the block's own span.
Rows are dumped unsorted and unwrapped, so a re-dump of unchanged rows is the
same bytes and the diff of a transition is its status line plus the rows it
added. A changed body is written with the block put back after it; an
emptied history removes the block and the blank line before it. The re-read
before writing compares history as well, so a row YAML would read back
differently (a tuple becomes a list) is refused with the file unchanged, as
is a row YAML cannot write at all. ``item.history_matches_status`` therefore
reads a ``sphinx_needs`` project's statuses against their recorded history the
way it reads every other backend's.

**Built (:need:`ADR-018 <DEC_ADR_018>` increment 1; D3, D10)** — the history block above.
**Accepted, not yet built (increment 3).** In an enforced project
``sphinx_needs`` is the only items backend,
``items.path`` and ``items.closed_path`` lie under the docs project's source
directory, and ``records.backlog`` equals ``records.docs`` (increment 3).
