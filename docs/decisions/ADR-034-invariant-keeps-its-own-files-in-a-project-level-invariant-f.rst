.. _adr-034:

ADR-034 — invariant keeps its own files in a project-level .invariant folder, session worktrees first
=====================================================================================================

.. dec:: invariant keeps its own files in a project-level .invariant folder, session worktrees first
   :id: DEC_ADR_034
   :status: accepted
   :amends: DEC_ADR_020_D1, DEC_ADR_020_D5, DEC_ADR_020_D11, DEC_ADR_014_D2
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CMD_SETUP, COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE, COMP_CORE_RULES, COMP_CORE_GIT, COMP_CORE_QUESTIONNAIRE, COMP_DATA_QUESTIONNAIRE, COMP_HOSTS_CLAUDE_CODE, COMP_HOSTS_CLAUDE_CODE_WIRING, COMP_CLI_CONFORMANCE, COMP_CLI_ONBOARDING, COMP_CMD_QUEUE

   - **Status:** Accepted (ruling: user, 2026-11-27). Rulings 1 to 12 are
     the user's: 1 to 7 the answers to the design interview of 2026-11-26,
     8 to 11 the answers, the same day, to the four questions this record
     first left open (Questions, below: all resolved), and 12 (the plan
     approved) of 2026-11-27. The design readings, each marked as such,
     were approved with the plan. No question is open.
   - **Date:** 2026-11-26
   - **Backlog:** :need:`IDEA_079`.
   - **Supersedes:** nothing. Amends ADR-020's store home
     (:need:`DEC_ADR_020_D1`: the repository's working tree now gains one
     wholly ignored folder, ``.invariant/``, once a session isolates), its
     ``config home`` row (:need:`DEC_ADR_020_D5`, which names the new path)
     and its local manifest (:need:`DEC_ADR_020_D11`, whose path moves);
     amends ADR-014's lookup (:need:`DEC_ADR_014_D2`, which asks for
     ``.invariant/invariant.yaml`` first). The in-repo manifest stays the
     "commit to share" home ADR-020 made opt-in. Builds on ADR-033's plug-in
     rule (:need:`DEC_ADR_033_D8`, :need:`DEC_ADR_033_D25`: each increment
     names its plug-in) and on its rollout precedent
     (:need:`DEC_ADR_033_I8`, and ADR-031's :need:`DEC_ADR_031_I5`): one
     queued session per other managed project.
   - **Related:** :need:`BUG_116` (init creates and ignores
     ``.claude/invariant/state`` while the state root is the git common
     directory; the same lines are rewritten by increment 2, which takes
     the bug after it is reproduced), :need:`BUG_072` (the memory store's
     isolation exemption, which today holds only through ``.claude/*``),
     IDEA_040 and ADR-014 (records in a store).

Context
-------

invariant keeps its own files in the project's host folder, ``.claude/``,
which belongs to the host (Claude Code). Above all, session worktrees are
created there: invariant's own manifest sets ``session.worktree_dir:
".claude/worktrees"``, chosen because Claude Code asks before moving its
permission root into a directory it does not manage (:doc:`manifest.rst
</architecture/manifest>`, "Where worktrees live"). The host also guards
its own folder, so an agent working in a worktree under ``.claude/`` hits
location-access problems on its ordinary edits, every session, every
task. Invariant's records and state are mixed with the host's own
configuration, which makes the folder neither invariant's nor the host's to
reason about, and ties a host-neutral engine to one host's directory name.

What invariant keeps under ``.claude/`` today, surveyed at ``e091eba``:

- **The in-repo manifest**, ``.claude/invariant.yaml``:
  ``core/manifest.MANIFEST_RELPATH`` (read by ``Manifest.locate`` and by
  ``domains/session._copy_local_manifest``), ``core/storemigrate.MANIFEST_REL``,
  ``core/rulings``' in-repo test, ``hosts/claude_code``'s uninstall plan,
  ``cli/main``'s init and ``cli/migrate``'s messages.
- **Session worktrees** where a project sets ``session.worktree_dir`` there
  (invariant does; the default, ``null``, puts them beside the repository).
- **The memory store**, ``paths.memory``, default ``.claude/memory``, and
  exempt from isolation only because ``.claude/*`` matches it (BUG_072).
- **The outside-git state root**, ``.claude/invariant/state``:
  ``Manifest.state_root`` falls back to it only outside a repository. Inside
  one, state lives in the git common directory, shared by every worktree
  (:doc:`state_model.rst </architecture/state_model>`, "Why the git common
  directory"). ``init`` still creates the unused directory and ignores it
  (BUG_116).
- **A bin candidate**, ``.claude/invariant/bin/invariant``, the last place
  the hook shim looks for the CLI (``hosts/claude_code.SHIM_TEMPLATE``).
  Nothing writes it.
- **Isolation exemptions**, ``session.exempt_paths``' default
  ``[".claude/*", ".claude/**", "MEMORY.md"]``.

What is the host's and stays where the host reads it: ``.claude/agents/``,
``.claude/hooks/``, ``.claude/commands/``, ``.claude/skills/``,
``.claude/settings.json`` and ``.claude/settings.local.json``, written by
``hosts/claude_code`` and ``hosts/claude_code_wiring`` from sources in
invariant's package. ``~/.claude`` (the host's home: transcripts,
``oracle/launchd``'s ``~/.claude/local`` search path) is the host's too.
``oracle/webpage`` and ``oracle/talk`` mention ``.claude`` only as a field
name. No shipped agent template names a ``.claude`` path.

Rulings
-------

The user's answers to the design interview (2026-11-26), as recorded that
day:

.. _adr-034-ruling-1:

**Ruling 1 — what moves.** Everything invariant owns moves to
``.invariant/``: worktrees, runtime state (today ``.claude/invariant/state/``),
the in-repo manifest (``.claude/invariant.yaml`` →
``.invariant/invariant.yaml``), memory (``paths.memory``, ``.claude/memory``),
and invariant's own bin shim if any (``.claude/invariant/bin``). The files a
host loads from its own folder (Claude Code's ``agents/``, ``hooks/``,
``settings.json``, ``settings.local.json``) stay where the host reads them;
the host adapter keeps writing them there, and their sources stay in
invariant's package.

.. _adr-034-ruling-2:

**Ruling 2 — ignore granularity.** ``.invariant/`` itself is committable,
but its machine-local subfolders (``worktrees/``, ``state/``, and anything
else machine-local) are always ignored, so ``.invariant/invariant.yaml`` can
be committed when the user shares the configuration.

.. _adr-034-ruling-3:

**Ruling 3 — ignored by default.** ``init`` writes the ignore lines without
asking; the init questionnaire has an optional answer to opt out; ``doctor``
flags a missing ignore for the machine-local parts.

.. _adr-034-ruling-4:

**Ruling 4 — existing worktrees.** New sessions use ``.invariant/worktrees``.
Live worktrees stay where git recorded them until teardown. A migrate
command moves idle ones with ``git worktree move``, and ``doctor`` reports
leftovers.

.. _adr-034-ruling-5:

**Ruling 5 — other managed projects.** The last increment queues one auto
session per other managed project (as ADR-033 increment 8 did), which runs
the migrate command there and lands through its own review.

.. _adr-034-ruling-6:

**Ruling 6 — old paths.** Lookup reads ``.invariant/`` first and then the
old ``.claude/`` location. ``doctor`` warns about the old location, migrate
moves the files, and the fallback is removed once every managed project has
migrated (that removal is an increment, or a recorded follow-up gated on the
rollouts).

.. _adr-034-ruling-7:

**Ruling 7 — the folder's name is fixed.** ``.invariant`` at the project
root, so it is found before any configuration is read.
``session.worktree_dir`` still overrides where worktrees go.

The user's answers to this record's four open questions (2026-11-26):

.. _adr-034-ruling-8:

**Ruling 8 — the state root.** A repository's state stays in the git common
directory. Only the outside-git fallback moves, to ``.invariant/state``.

.. _adr-034-ruling-9:

**Ruling 9 — the store pointer moves into the folder.** The root
``.invariant.yaml`` moves into the folder as ``.invariant/store.yaml``.
Lookup reads the old root file during the fallback period, migrate moves
it, and the fallback's removal covers it too.

.. _adr-034-ruling-10:

**Ruling 10 — opting out means the user manages the ignores.** A user who
opts out at ``init`` manages the ignores: invariant writes no ignore file,
and ``doctor`` shows the choice as information, not a warning.

.. _adr-034-ruling-11:

**Ruling 11 — the host adapter declares the location trusted.** If the
real-host check shows a prompt at ``.invariant/worktrees``, the host
adapter declares the location trusted in the host's own settings, through a
host seam (for Claude Code, for example ``permissions.additionalDirectories``
in ``.claude/settings.json``). The rest of invariant stays host-neutral.

.. _adr-034-ruling-12:

**Ruling 12 — the plan is approved** (2026-11-27). Asked to approve the
plan, the user chose "Approve": the decisions and their design readings
stand; increments 1 to 7 run in order, one session each, queued auto; and
increment 8, the fallback's removal, is queued as a proposal gated on the
rollouts.

Decisions
---------

Every decision below is accepted. A decision that carries a ruling cites
it; everything else in it is a *design reading*, marked as such, approved
with the plan (ruling :ref:`12 <adr-034-ruling-12>`).

- :need:`D1 <DEC_ADR_034_D1>`: Owners: core/layout names the folder and its parts; every reader asks it, none spells a path
- :need:`D2 <DEC_ADR_034_D2>`: The folder: .invariant at the project root, fixed; what moves and what stays
- :need:`D3 <DEC_ADR_034_D3>`: The ignore: one invariant-owned .invariant/.gitignore, written by default, with an opt-out answer
- :need:`D4 <DEC_ADR_034_D4>`: Lookup: .invariant first, then the legacy .claude path; the new path wins and doctor names the old
- :need:`D5 <DEC_ADR_034_D5>`: Worktrees: .invariant/worktrees by default; live ones stay; worktree_dir still overrides
- :need:`D6 <DEC_ADR_034_D6>`: The migrate command: invariant layout migrate, planned and refused first, a reviewed commit, then the machine-local moves
- :need:`D7 <DEC_ADR_034_D7>`: doctor names the legacy location, two manifests, an unignored machine-local part and leftover worktrees
- :need:`D8 <DEC_ADR_034_D8>`: The host adapter keeps the host's files where the host reads them; only invariant's paths inside them change
- :need:`D9 <DEC_ADR_034_D9>`: Rollout: one queued auto session per other managed project, which runs the migrate command there
- :need:`D10 <DEC_ADR_034_D10>`: The legacy fallback is removed in its own increment, queued only after every rollout has landed
- :need:`D11 <DEC_ADR_034_D11>`: invariant moves itself through its own migrate command, as an increment of its own
- :need:`D12 <DEC_ADR_034_D12>`: Each increment names its plug-in; the migrate command is a new plug-in, layout

.. toctree::
   :maxdepth: 1

   ADR-034/D1

Increments
----------

Approved by the user on 2026-11-27 (ruling :ref:`12 <adr-034-ruling-12>`).
Increments 1 to 7 are queued auto, in order; increment 8 is queued as a
proposal, gated on every rollout of increment 7 having landed
(:need:`DEC_ADR_034_D10`). Each is sized for one session, lands on its own, and edits its
architecture pages before its code (``docs.ahead_of_code``). Scoped test
runs only (:need:`DEC_ADR_010_D10`), each increment's selectors named
below; a held path (``tests/conftest.py``, ``pyproject.toml``,
``uv.lock``) touched owes the one full run.

.. list-table::
   :header-rows: 1
   :widths: 5 40 20 35

   * - Inc
     - Builds
     - Plug-in, layer
     - Deliverable test (scoped)
   * - 1
     - ``core/layout`` (D1, D2): the parts table, ``resolve`` with the
       legacy fallback, the ignore file's text; ``Manifest.locate`` asking
       ``.invariant/invariant.yaml`` first and the pointer at
       ``.invariant/store.yaml`` first (D4, ruling 9); the defaults
       (``paths.memory``, ``session.exempt_paths``, the outside-git state
       fallback) through it; ``core/storemigrate``, ``core/rulings`` and
       ``core/rules`` reading it. Docs first: ``manifest.rst`` (schema,
       locate's diagram), ``overview.rst`` (where things live, the new
       component and its arrows), ``state_model.rst`` (the fallback).
     - host; Entities
     - New ``tests/test_adr_034_layout.py``; ``tests/test_manifest.py``,
       ``tests/test_adr_014_locate.py``, ``tests/test_adr_020_local_manifest.py``,
       ``tests/test_adr_014_migrate.py``, ``tests/test_adr_021_rulings.py``,
       ``tests/test_rules.py -k exempt``, ``tests/test_adr_014_identity.py``,
       ``tests/test_adr_014_user_level.py``. A project with only
       ``.claude/invariant.yaml`` loads unchanged; a pointer at either path
       links its store; one with only the new
       file loads; both present reads the new; memory resolves to the
       legacy folder only while the new one is absent.
   * - 2
     - ``init`` writes ``.invariant/invariant.yaml`` (repo home) and the
       folder's ignore file without asking (D3); the questionnaire's
       ``layout`` section and ``layout.ignore``; ``doctor``'s ``invariant
       folder`` row and ``config home``'s new paths (D7). Takes
       :need:`BUG_116` once ``bug-reproducer`` has proved it: ``init``
       creates the resolved state root only, and writes no root
       ``.gitignore`` line for a root under ``.git``. Docs first:
       ``cli.rst`` (Setup, ``init``, ``doctor``).
     - init, doctor (code in ``cli/main.py``: host, composition root);
       Frameworks & Drivers
     - New ``tests/test_adr_034_init_doctor.py``;
       ``tests/test_questionnaire.py``, ``tests/test_questionnaire_interactive.py``,
       ``tests/test_adr_020_local_manifest.py``, BUG_116's committed proof.
       A fresh ``init --home repo`` writes nothing under ``.claude/`` but
       what the user chose to install; the opt-out writes no ignore file;
       doctor warns on each of D7's four cases, and opted out shows the
       ignore case as information, never a warning.
   * - 3
     - The host adapter (D8): the shim's bin candidates, uninstall's
       manifest path; ``store migrate`` both ways at the new manifest and
       pointer paths; ``cli/conformance`` and ``cli/onboarding``. The
       real-host check (D5) with ``worktree_dir`` set to
       ``.invariant/worktrees`` explicitly, and, if the host prompts there,
       the trust seam and the Claude Code settings entry (ruling 11);
       recorded in the as-built decision either way. Docs first:
       ``cli.rst`` (hooks, uninstall, store migrate, the wiring entry).
     - hooks, uninstall, store (host code); Interface Adapters and
       Frameworks & Drivers
     - ``tests/test_host_claude_code.py``, ``tests/test_adr_014_local_wiring.py``,
       ``tests/test_adr_014_migrate.py``, ``tests/test_adr_014_migrate_to_repo.py``,
       ``tests/test_conformance_engine.py``. ``--to repo`` writes
       ``.invariant/invariant.yaml``; ``--to store`` removes either and
       writes ``.invariant/store.yaml``; a rendered shim names
       ``.invariant/bin`` before the legacy candidate; with the seam, the
       trust entry is rendered under both wiring modes, is in the receipt,
       and ``uninstall`` removes it and nothing else.
   * - 4
     - Worktrees under ``.invariant/worktrees`` by default (D5):
       ``isolation_plan``, ``isolate`` writing the ignore file (not when
       opted out), the local manifest copied to the new path;
       ``worktree_dir`` still overriding. Docs first: ``manifest.rst``
       ("Where worktrees live"), ``state_model.rst`` (isolation).
     - session (code in ``domains/session`` and ``cli/main.py``: host);
       Use Cases
     - New ``tests/test_adr_034_worktrees.py``; ``tests/test_domains.py -k
       isolat``, ``tests/test_bug_062_repro.py``,
       ``tests/test_cross_root_attribution.py``. A new session's worktree
       is under ``.invariant/worktrees`` and ignored; opted out, no ignore
       file is written; a set ``worktree_dir`` wins; a session isolated at
       the legacy place merges and tears down; an ``.invariant/*``
       exemption does not exempt a worktree's source file.
   * - 5
     - ``invariant layout status`` and ``layout migrate`` (D6):
       ``core/layoutmigrate``'s plan and refusals, the reviewed commit leg,
       ``--finish`` with ``git worktree move`` for idle worktrees and the
       session records updated, the store leg, the outside-git case; the
       ``layout`` plug-in's map entry (D12). Docs first: ``cli.rst`` (a
       ``layout`` section), ``overview.rst`` (the component),
       ``state_model.rst`` (a moved worktree's record).
     - layout (new); Entities (planner) and Frameworks & Drivers
       (command)
     - New ``tests/test_adr_034_layout_migrate.py`` and the plug-in's own
       tests under its root; removal runs ``absent:layout``,
       ``locked:layout``, ``empty``. In a toy repository with a legacy
       manifest, memory, an explicit ``.claude/worktrees``, one live and
       one idle worktree, and a store project's root pointer: the plan names
       every move; the commit leg moves
       the files with history; ``--finish`` moves the idle worktree and
       leaves the live one, named; a second run moves nothing.
   * - 6
     - invariant migrates itself (D11): the command run here, reviewed and
       merged, ``--finish`` from the main checkout; the guide, README and
       remaining architecture text brought level.
     - none (configuration and docs); host for any source line touched
     - ``invariant doctor`` shows no ``invariant folder`` warning but live
       worktrees; ``invariant docs build`` strict passes; the next session
       isolates under ``.invariant/worktrees``.
   * - 7
     - Rollout (D9): one auto queue entry per other managed project, each
       brief written for that project; the fallback removal (D10) queued
       here as a proposed entry gated on them. No engine code.
     - none; no source touched
     - Per project, in that project's own session: ``layout migrate`` lands
       through review, ``--finish`` runs, and ``doctor`` shows no legacy
       location.
   * - 8
     - The fallback removed (D10), started only after every rollout entry
       is done.
     - host; Entities and Interface Adapters
     - ``tests/test_adr_034_layout.py``, ``tests/test_manifest.py``,
       ``tests/test_adr_014_locate.py``, ``tests/test_host_claude_code.py``.
       A project with only ``.claude/invariant.yaml``, or only a root
       ``.invariant.yaml`` pointer, is refused naming ``invariant layout
       migrate``; doctor names a stray legacy file as
       unread.

Questions
---------

All four questions this record first left open were answered by the user
on 2026-11-26; none is open.

1. **State inside a repository** (D2). Resolved by ruling
   :ref:`8 <adr-034-ruling-8>`: a repository's state stays in the git
   common directory; only the outside-git fallback moves.
2. **The store pointer** (D2, D4, D6, D10). Resolved by ruling
   :ref:`9 <adr-034-ruling-9>`: it moves to ``.invariant/store.yaml``,
   with the root file read during the fallback period.
3. **The opt-out and doctor** (D3, D7). Resolved by ruling
   :ref:`10 <adr-034-ruling-10>`: opted out, the user manages the
   ignores, invariant writes none, and ``doctor`` shows the choice as
   information.
4. **The host's prompts at the new location** (D5, D8). Resolved by ruling
   :ref:`11 <adr-034-ruling-11>`: if the real-host check (increment 3)
   shows a prompt, the host adapter declares the location trusted in the
   host's own settings through a host seam.

Consequences
------------

- A session's worktree is invariant's, under ``.invariant/worktrees/``, and
  an agent working in it edits outside the host's guarded folder.
- ``.claude/`` holds only the host's files; ``.invariant/`` holds only
  invariant's. A host other than Claude Code gets the same folder.
- One module answers where invariant's project files are, so a later part,
  or the fallback's removal, is one row and one function.
- Projects whose worktrees sat beside the repository now get them inside
  it, under a dot folder git ignores.
- Until the fallback goes, every reader looks in two places; ``doctor``
  names every project still on the old layout.
- The store home's working tree gains one folder, ignored but for a
  pointer, once a session isolates; invariant keeps one entry at the
  repository root.
- A project that opted out of the ignore owns it: ``doctor`` informs and
  never warns.
- If Claude Code prompts at the new location, its settings file gains one
  entry the library owns; no other host and no engine module learns of
  it.
- Moving a worktree breaks absolute paths inside it (a virtual
  environment); migrate names them and never moves a live one.
