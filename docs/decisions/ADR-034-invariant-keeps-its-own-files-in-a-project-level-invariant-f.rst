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

.. dec:: Owners: core/layout names the folder and its parts; every reader asks it, none spells a path
   :id: DEC_ADR_034_D1
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_CORE_MANIFEST, COMP_DOMAINS_SESSION, COMP_CORE_STOREMIGRATE, COMP_CORE_RULES, COMP_HOSTS_CLAUDE_CODE, COMP_CMD_SETUP

   *Design reading.* Today six modules spell ``.claude`` paths of
   invariant's own, and no component owns "where invariant's project files
   are". A behaviour with no documented home is itself a finding, so this
   record declares one owner rather than editing six constants.

   - **``core/layout``** (new, Entities): the folder's name,
     ``.invariant``, and a table of its parts, each a value with its
     relative path, its legacy path under ``.claude/`` and whether it is
     machine-local (:need:`DEC_ADR_034_D2`); ``resolve(root, part)``, the
     one lookup with the legacy fallback (:need:`DEC_ADR_034_D4`); and the
     text of the folder's own ignore file (:need:`DEC_ADR_034_D3`). Pure: it
     reads the filesystem only to answer which of two paths exists, and
     writes nothing.
   - **Readers ask it**: ``core/manifest`` (``locate``, the defaults,
     ``state_root``'s outside-git fallback), ``core/storemigrate`` and
     ``core/rulings`` (the in-repo manifest's path),
     ``domains/session`` (the worktree default, the local manifest copy),
     ``core/rules`` (the default exemptions) and ``hosts/claude_code`` (the
     shim's bin candidate, uninstall's manifest path). ``MANIFEST_RELPATH``
     and ``MANIFEST_REL`` become ``core/layout``'s, re-exported nowhere: the
     callers are edited, with no compatibility shim (the project's
     no-backcompat rule).
   - **Writers stay where they are.** ``cli`` (``init``, ``doctor``, the
     migrate command) writes the folder and its ignore file;
     ``domains/session`` creates worktrees; the host adapter writes host
     files. ``core/layout`` hands each the path.
   - **Arrows.** New, each inward: ``core/manifest``, ``core/storemigrate``,
     ``core/rulings`` and ``core/rules`` → ``core/layout`` (same layer);
     ``domains/session`` → ``core/layout`` (Use Cases → Entities);
     ``hosts/claude_code`` → ``core/layout`` (Interface Adapters →
     Entities); ``cli`` → ``core/layout``. ``core/layout`` imports nothing
     of invariant's but ``core/git``'s read-only helpers.
   - **SOLID.** Single responsibility: ``core/layout`` answers only where
     invariant's project files are; the manifest still owns what they say.
     Open/closed: a new part is a new row in the table, not a branch in a
     reader. Liskov and interface segregation: no interface is added or
     widened. Dependency inversion: policy (``core``, ``domains``) depends
     on the table it owns; the host adapter depends inward on it.
   - **Pattern.** The parts are Value Objects
     (``patterns.rst#domain.value-object``): immutable rows compared by
     value. The lookup is a plain ordered search, no pattern; the migration
     plan follows ``core/storemigrate``'s plan-then-apply shape
     (:need:`DEC_ADR_034_D6`).

.. dec:: The folder: .invariant at the project root, fixed; what moves and what stays
   :id: DEC_ADR_034_D2
   :status: accepted
   :part_of: DEC_ADR_034
   :amends: DEC_ADR_014_D2
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_HOSTS_CLAUDE_CODE

   Rulings :ref:`1 <adr-034-ruling-1>`, :ref:`7 <adr-034-ruling-7>`,
   :ref:`8 <adr-034-ruling-8>` and :ref:`9 <adr-034-ruling-9>`.

   The parts, as ``core/layout`` lists them:

   .. list-table::
      :header-rows: 1
      :widths: 22 26 30 22

      * - Part
        - Path
        - Legacy path (read as a fallback)
        - Kind
      * - manifest
        - ``.invariant/invariant.yaml``
        - ``.claude/invariant.yaml``
        - committable
      * - store pointer (a store project's link, ADR-014 D2)
        - ``.invariant/store.yaml``
        - ``.invariant.yaml`` at the repository root
        - committable
      * - memory (``paths.memory``'s default)
        - ``.invariant/memory``
        - ``.claude/memory``
        - committable
      * - worktrees (``session.worktree_dir``'s default)
        - ``.invariant/worktrees``
        - ``.claude/worktrees``, and beside the repository
        - machine-local
      * - state (``state_root``'s outside-git fallback)
        - ``.invariant/state``
        - ``.claude/invariant/state``
        - machine-local
      * - bin (the hook shim's last candidate)
        - ``.invariant/bin/invariant``
        - ``.claude/invariant/bin/invariant``
        - machine-local

   - **Fixed name, found first** (ruling 7). ``.invariant`` is not a
     setting: ``Manifest.locate`` must find it before any level is read. No
     host name enters the choice; a project on any host gets the same
     folder.
   - **Not the per-user home** (*design reading*). The user-level
     directory, ``~/.invariant`` (``$INVARIANT_HOME``; ADR-007, ADR-014),
     shares the name but never holds an ``invariant.yaml``, so ``locate``
     walking up through the home directory cannot take it for a project.
     ``init`` refuses a project rooted at the home directory itself, where
     the two folders would be one.
   - **What stays** (ruling 1). The host's files stay where the host reads
     them, written by the host adapter from invariant's package:
     for Claude Code ``.claude/agents/``, ``hooks/``, ``commands/``,
     ``skills/``, ``settings.json`` and ``settings.local.json``. The hook
     shims stay in ``.claude/hooks/``; only the bin candidate inside them
     moves.
   - **State in a repository** (ruling 8). The default state root of a
     project in a git repository stays the git common directory: it is the
     one place every worktree resolves alike (:doc:`state_model.rst
     </architecture/state_model>`), and a state root under ``.invariant/``
     in each checkout would hide a session from the worktree it just
     created. Only the outside-git fallback moves, to ``.invariant/state``.
     An explicit ``paths.state`` naming the legacy fallback is rewritten by
     migrate (:need:`DEC_ADR_034_D6`); any other explicit value is the
     project's and is left as written.
   - **The store pointer** (ruling 9). A store project's pointer moves from
     ``.invariant.yaml`` at the repository root to
     ``.invariant/store.yaml`` (*design reading*: the name says what it
     points at, and keeps ``invariant.yaml`` the one name for a project's
     own level). ``core/stores.POINTER`` becomes ``core/layout``'s part;
     ``read_pointer`` reads through ``resolve``. A pointer stays as
     committable as at the root today, and one kept local is hidden by an
     exclude line at its new path. invariant then keeps exactly one entry
     at the repository root.
   - **A store's own memory.** ``paths.memory`` resolves against the store
     root in a store project, so the default moves there too; the store's
     ``.claude/memory`` is read through the same fallback and moved by
     migrate's store leg.
   - **Exemptions.** ``session.exempt_paths``' default gains
     ``.invariant/*`` and ``.invariant/**`` beside the ``.claude`` patterns,
     which stay for the host's files. A path inside a linked worktree is
     still resolved against that worktree alone (``core/rules``,
     ``_project_relative_forms``), so ``.invariant/*`` cannot exempt a
     worktree's sources, exactly as ``.claude/*`` cannot today.

.. dec:: The ignore: one invariant-owned .invariant/.gitignore, written by default, with an opt-out answer
   :id: DEC_ADR_034_D3
   :status: accepted
   :part_of: DEC_ADR_034
   :amends: DEC_ADR_020_D1
   :affects: COMP_CMD_SETUP, COMP_CORE_QUESTIONNAIRE, COMP_DATA_QUESTIONNAIRE, COMP_CORE_GIT, COMP_DOMAINS_SESSION

   Rulings :ref:`2 <adr-034-ruling-2>` and :ref:`3 <adr-034-ruling-3>`.

   - **One file inside the folder** (*design reading*). The ignore lines
     are written to ``.invariant/.gitignore``, a file invariant owns and
     marks as managed, never to the project's root ``.gitignore``. It lists
     every machine-local part of the table (``worktrees/``, ``state/``,
     ``bin/``), so a later part is ignored by rewriting one file invariant
     owns rather than by editing a file the project owns. ``.invariant/``
     itself, the manifest and the memory store stay committable (ruling 2).
   - **The store home** (*design reading*). A store project commits nothing
     of invariant's in the repository (:need:`DEC_ADR_020_D1`), but its
     session worktrees now live in the repository's ``.invariant/``. There
     the file reads ``*`` and ``!store.yaml``: everything in the folder,
     the file included, is ignored but the pointer (ruling 9), so the
     working tree shows nothing new and ADR-020's promise holds for what is
     committed. ``store migrate`` rewrites the file in the
     direction it moves.
   - **Who writes it**, unless the project opted out (ruling 10).
     ``init`` without asking (ruling 3); ``session isolate`` when a
     worktree is about to be created in ``.invariant/`` and the file is
     absent, so a project that never re-runs ``init`` does
     not get a second checkout as one enormous untracked directory; and the
     migrate command. All three write ``core/layout``'s text, through one
     writer.
   - **The opt-out** (rulings 3 and 10). The questionnaire's advanced part
     gains a ``layout`` section with one question over a new manifest key,
     ``layout.ignore`` (default ``true``): "Ignore invariant's machine-local
     folders in git?". ``false`` means the user manages the ignores: no
     writer (``init``, ``isolate``, migrate) creates or rewrites the file,
     and none writes an ignore line anywhere else. ``--set
     layout.ignore=false`` answers it as any key.
   - **What doctor checks** (rulings 3 and 10). Whether git ignores each
     machine-local part that exists, through ``core/git.is_ignored``, so any
     ignore source counts (the folder's file, the root ``.gitignore``,
     ``.git/info/exclude``, the global excludes file). With the default,
     an unignored part is a warning. Opted out, the row is information:
     it states the choice and lists which parts git ignores and which it
     does not, and never warns (:need:`DEC_ADR_034_D7`).

.. dec:: Lookup: .invariant first, then the legacy .claude path; the new path wins and doctor names the old
   :id: DEC_ADR_034_D4
   :status: accepted
   :part_of: DEC_ADR_034
   :amends: DEC_ADR_014_D2
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CMD_SETUP

   Ruling :ref:`6 <adr-034-ruling-6>`.

   - **``Manifest.locate``** asks at each level, in this order:
     ``.invariant/invariant.yaml``, then ``.claude/invariant.yaml``, then the
     git top level's store or pointer, as today, the pointer read at
     ``.invariant/store.yaml`` and then at the legacy root
     ``.invariant.yaml`` (ruling 9). The nearest level still wins; within a
     level, the new path wins. ``ManifestLocation``'s ``pointer`` kind names
     whichever path was read.
   - **Both present.** The new file is read; the old one is not merged.
     ``doctor``'s ``config home`` row warns, naming both and the one read
     (*design reading*: two files that both claim to be the project's level
     would otherwise be merged silently or refused for a duplicate the user
     cannot see).
   - **Every other part** resolves the same way through
     ``core/layout.resolve``: the new path when it exists, else the legacy
     path when that exists, else the new path (so a fresh write lands in
     the new place). An explicit setting (``paths.memory``, ``paths.state``,
     ``session.worktree_dir``) is read as written and never redirected.
   - **Refusals and messages** name the new path, and the legacy one where
     the fallback was what was found.
   - **Removal.** The fallback is removed by :need:`DEC_ADR_034_D10`, after
     every managed project has migrated.

.. dec:: Worktrees: .invariant/worktrees by default; live ones stay; worktree_dir still overrides
   :id: DEC_ADR_034_D5
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_MANIFEST_FILE

   Rulings :ref:`4 <adr-034-ruling-4>` and :ref:`7 <adr-034-ruling-7>`.

   - **The default** of ``session.worktree_dir`` becomes ``.invariant/worktrees``,
     resolved against the repository root, for every project. A project
     that set the key keeps its value (ruling 7); one that wants the old
     place beside the repository sets ``..``.
   - **A new session's worktree** is placed there by
     ``domains/session.isolation_plan``. ``isolate`` writes the folder's
     ignore file first when it is absent and not opted out
     (:need:`DEC_ADR_034_D3`), and copies a local manifest to the worktree's
     ``.invariant/invariant.yaml`` (:need:`DEC_ADR_020_D11`'s copy, at the
     new path).
   - **A live worktree stays** where git recorded it until its teardown
     (ruling 4). Nothing reads a worktree's location from the setting: the
     session record and git's own worktree list carry it, so a session
     isolated before the change merges and tears down as before.
   - **The host's trust** (ruling 11). Claude Code confirms before moving
     its permission root into a directory it does not manage
     (:doc:`manifest.rst </architecture/manifest>`, "Where worktrees
     live"). Whether a worktree under ``.invariant/worktrees/`` triggers
     that confirmation, or a folder-trust prompt in a window the oracle
     launches there, is checked on a real host in increment 3, with
     ``worktree_dir`` set to the new place explicitly, before increment 4
     flips the default. If it prompts, the host adapter declares the
     location trusted (:need:`DEC_ADR_034_D8`); the result is recorded in
     increment 3's as-built decision either way. The engine's choice of
     folder names no host.
   - **Other tools in the tree.** A worktree inside the repository is a
     second checkout under the root. ``.invariant`` is a dot folder, which
     most tools skip by default, as they skip ``.claude`` today, and the
     ignore file covers tools that honour git's ignores. Projects whose
     default was beside the repository see this for the first time; it is
     named in the release notes the migrate command prints.

.. dec:: The migrate command: invariant layout migrate, planned and refused first, a reviewed commit, then the machine-local moves
   :id: DEC_ADR_034_D6
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_CLI_MIGRATE, COMP_CORE_STOREMIGRATE, COMP_DOMAINS_SESSION, COMP_CMD_SETUP, COMP_CORE_GIT

   Rulings :ref:`4 <adr-034-ruling-4>`, :ref:`5 <adr-034-ruling-5>` and
   :ref:`6 <adr-034-ruling-6>`.

   - **The command** (*design reading*). A new command group, ``invariant
     layout``, with ``layout status`` (the parts, where each resolves and
     whether it is the legacy path) and ``layout migrate``. A group of its
     own because it is neither a store move (``store migrate`` moves
     between homes; this moves within one) nor a check (``doctor`` reads
     and never writes). Under ADR-033 it is its own plug-in, ``layout``
     (:need:`DEC_ADR_034_D12`).
   - **Planned before anything is written**, as ``core/storemigrate`` plans
     ``store migrate``: a new ``core/layoutmigrate`` (Entities) returns the
     moves as values and every refusal with its reason (a target that
     exists with different content, a dirty main checkout, a store leg
     whose store is locked), and nothing is written when any refusal holds.
     ``--dry-run`` prints the plan.
   - **The committed leg lands through review** (ruling 5). In a git
     repository the command starts a chore-lane session, parked and
     isolated, as ``store migrate`` does, and commits on its branch: the
     manifest and the memory store moved with ``git mv`` (history kept), the
     folder's ignore file, a manifest key whose value names a legacy path
     rewritten (``session.worktree_dir: .claude/worktrees`` removed so the
     default applies, ``paths.memory`` and ``paths.state`` moved), and the
     lines ``init`` once wrote to the root ``.gitignore`` for the legacy
     state root removed when they match exactly. Lines the project wrote
     are named, never edited. Until the merge the main checkout reads the
     legacy files and the worktree the new ones, which the fallback makes a
     consistent state, so no half-way refusal is needed.
   - **Opted out** (ruling 10), the commit leg writes no ignore file and
     the plan says so.
   - **The machine-local leg runs after the merge**, as ``layout migrate
     --finish`` in the main checkout (``store migrate``'s ``finish``
     shape): each **idle** session worktree outside the resolved worktree
     directory is moved with ``git worktree move`` and its session record's
     ``worktree`` updated in the same save; the outside-git state and a bin
     candidate are moved. Idle means no host process is rooted in the
     worktree, by the host probe the CLI already injects for the oracle,
     and no lock on its session's records is held. A worktree that cannot
     be shown idle is never moved: it is left, listed, and moves on a later
     run or ends at its teardown (ruling 4). A moved worktree's
     environments built with absolute paths (a Python ``.venv``) are named
     for rebuilding, through the adapter that knows them.
   - **The store pointer** (ruling 9): the root ``.invariant.yaml`` moved
     to ``.invariant/store.yaml`` with ``git mv`` when it is committed, or
     moved and its exclude line rewritten when it is local.
   - **A store leg**, for a store project whose store holds the legacy
     memory folder, is written in the store under the docs lock, as
     ``store migrate``'s store leg is.
   - **Outside a repository** there is no session to review: the command
     moves the files in place and says so.
   - **Re-runnable.** A second run with nothing to move says so and exits
     0.

.. dec:: doctor names the legacy location, two manifests, an unignored machine-local part and leftover worktrees
   :id: DEC_ADR_034_D7
   :status: accepted
   :part_of: DEC_ADR_034
   :amends: DEC_ADR_020_D5
   :affects: COMP_CMD_SETUP

   Rulings :ref:`3 <adr-034-ruling-3>`, :ref:`4 <adr-034-ruling-4>` and
   :ref:`6 <adr-034-ruling-6>`.

   Rulings :ref:`9 <adr-034-ruling-9>` and :ref:`10 <adr-034-ruling-10>`
   shape two of its cases.

   A new ``invariant folder`` row (*recommended*: it warns and never fails,
   so ``doctor``'s exit code is unchanged), and the ``config home`` row's
   paths renamed:

   - **Legacy location in use**: each part resolved through the fallback,
     named with ``invariant layout migrate``.
   - **Two manifests or two pointers**: ``.invariant/invariant.yaml`` beside
     ``.claude/invariant.yaml``, or ``.invariant/store.yaml`` beside the
     root ``.invariant.yaml``, naming the one read (:need:`DEC_ADR_034_D4`).
   - **Unignored machine-local part**: a machine-local part that exists and
     git does not ignore, naming the file that would ignore it
     (:need:`DEC_ADR_034_D3`). A warning with the default; with
     ``layout.ignore: false`` (ruling 10) it is information only: the row
     states that the user manages the ignores and lists each part as
     ignored or not.
   - **Leftover worktrees**: a session worktree outside the resolved
     worktree directory, live or idle, named with its session; an idle one
     names ``layout migrate --finish``.
   - The ``config home`` row (:need:`DEC_ADR_020_D5`) names
     ``.invariant/invariant.yaml``; a local manifest
     (:need:`DEC_ADR_020_D11`) is hidden by the same exclude line at its new
     path.

.. dec:: The host adapter keeps the host's files where the host reads them; only invariant's paths inside them change
   :id: DEC_ADR_034_D8
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_HOSTS_CLAUDE_CODE_WIRING, COMP_CLI_MIGRATE, COMP_CLI_CONFORMANCE, COMP_CLI_ONBOARDING

   Rulings :ref:`1 <adr-034-ruling-1>` and :ref:`11 <adr-034-ruling-11>`.

   - **Unchanged**: where ``hosts/claude_code`` and
     ``hosts/claude_code_wiring`` install shims, settings entries, agents,
     commands and skills; the ``local`` wiring's receipt in the state root
     and its ``.git/info/exclude`` lines (ADR-014 D11); ``session isolate``
     rendering the wiring into each worktree.
   - **Changed**: the shim template's last candidate is
     ``.invariant/bin/invariant`` (the legacy candidate stays in the list
     until :need:`DEC_ADR_034_D10`); the comment in the shim names
     ``.invariant/invariant.yaml``; ``uninstall --remove-manifest`` removes
     the manifest ``core/layout`` resolves; ``store migrate --to repo``
     writes ``.invariant/invariant.yaml`` and ``--to store`` removes
     whichever the project has; ``cli/conformance``'s fixture and
     ``cli/onboarding``'s text follow.
   - **The trust seam** (ruling 11), built only if increment 3's real-host
     check shows a prompt at the new location. The engine hands the host
     adapter one value, the resolved worktree directory, where it already
     renders the wiring (``init``'s host install, ``hooks install``,
     ``session isolate``); it names no host and asks nothing back. The
     Claude Code adapter renders one more entry beside the hook entries it
     owns: the directory under ``permissions.additionalDirectories``, or
     whichever key the check shows the host honours, in
     ``.claude/settings.json`` under ``records.hooks: repo`` or
     ``settings.local.json`` under ``local``. The entry is recorded as the
     library's (in the ``local`` receipt, ADR-014 D11), so ``doctor``'s
     wiring row checks it and ``uninstall`` removes exactly it; every other
     key in the settings file stays the project's. A host with no such
     concept renders nothing. *Pattern:* the existing wiring render is a
     Strategy per host (``patterns.rst#gof.strategy``); the seam adds one
     input to it, not a new abstraction.
   - Shims already installed in a project keep working: they run the CLI
     found on ``PATH`` first, and the legacy candidate stays until the
     fallback goes. ``hooks install`` rewrites them, as any upgrade does.

.. dec:: Rollout: one queued auto session per other managed project, which runs the migrate command there
   :id: DEC_ADR_034_D9
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_CMD_QUEUE

   Ruling :ref:`5 <adr-034-ruling-5>`, in the shape of
   :need:`DEC_ADR_033_I8` and :need:`DEC_ADR_031_I5`.

   - **No engine code.** The last build increment adds one queue entry per
     other registered project with ``invariant queue add --project <key>``,
     auto (the user asked for the rollout). Each session runs in its
     project, never from this repository: ``invariant layout migrate``,
     review and merge, then ``layout migrate --finish``, and a ``doctor``
     with no ``invariant folder`` warning but the live worktrees it names.
   - **Each brief is written for its project**, from that project's own
     state (its home, its ``worktree_dir``, its live sessions), and lives
     only in that project's queue. This repository records no other
     project's name, brief or content.
   - **Placed where that project's plans put it**, not at a fixed position.
   - **IDEA_079 stays accepted** until every rollout lands and the fallback
     is removed (:need:`DEC_ADR_034_D10`).

.. dec:: The legacy fallback is removed in its own increment, queued only after every rollout has landed
   :id: DEC_ADR_034_D10
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_CORE_MANIFEST, COMP_HOSTS_CLAUDE_CODE, COMP_CMD_SETUP

   Ruling :ref:`6 <adr-034-ruling-6>`, which allows either form; this
   record takes the increment (*design reading*), because a follow-up left
   unscheduled is how a fallback becomes permanent.

   - **What goes**: ``core/layout``'s legacy column and ``resolve``'s
     second answer, ``locate``'s second question, the shim's legacy
     candidate, the root ``.invariant.yaml`` pointer read (ruling 9) and the
     ``.claude`` exemption patterns that only covered invariant's own files
     (the host's stay). ``doctor`` keeps a row that
     names a legacy file still on disk as unread, with the migrate command;
     ``layout migrate`` keeps moving such files.
   - **When**: queued by the rollout increment as a *proposed* entry in
     this repository, whose brief says to start it only when every
     rollout entry is done; the user accepts it then. Its first act checks
     the other projects' queue entries and stops, naming them, if one has
     not landed.

.. dec:: invariant moves itself through its own migrate command, as an increment of its own
   :id: DEC_ADR_034_D11
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_MANIFEST_FILE, COMP_DOMAINS_SESSION

   *Design reading.* invariant is the first managed project to migrate,
   and the worked example for the rollout briefs.

   - Run ``invariant layout migrate`` here: ``.claude/invariant.yaml`` →
     ``.invariant/invariant.yaml``; ``session.worktree_dir:
     ".claude/worktrees"`` and its comment removed, so the default applies;
     the folder's ignore file written; the root ``.gitignore``'s
     ``.claude/invariant/state/`` and ``.claude/worktrees/`` lines removed
     (the second is the project's, named by the plan and removed in this
     session's own edit, since live worktrees stay ignored by
     ``.git/info/exclude``).
   - The user guide (``docs/guide/*.md``), ``README.md`` and every
     architecture page still naming a moved path are brought level.
   - The worktree the migrating session runs in is itself under
     ``.claude/worktrees`` and live, so it stays there until its teardown;
     ``--finish`` runs from the main checkout after the merge and moves the
     idle ones.

.. dec:: Each increment names its plug-in; the migrate command is a new plug-in, layout
   :id: DEC_ADR_034_D12
   :status: accepted
   :part_of: DEC_ADR_034
   :affects: COMP_CMD_SETUP, COMP_CMD_SESSION

   ADR-033's rule (:need:`DEC_ADR_033_D8`, :need:`DEC_ADR_033_D25`).

   - Until IDEA_069 to IDEA_077 move the command groups out of
     ``cli/main.py``, the groups' code there is host and the composition
     root; an increment touching ``init``, ``doctor``, ``session``,
     ``hooks``, ``uninstall`` or ``store`` code in ``cli/main.py`` names
     that plug-in and owes the ``empty`` removal run for host source.
   - **``layout`` is a new plug-in**, built in its own root from the start
     (*design reading*): ``src/invariant/cli/commands/layout/``, entry
     ``__init__.py`` registering the parser at the composition root,
     ``requires: []``, ``surface: []``, the kit's ``tests`` part, data
     policy ``on_remove: keep`` (it owns no data). Its map entry is added in
     its increment beside the other groups', by the route ADR-033
     increment 7 used, and its removal runs ``absent:layout``,
     ``locked:layout`` and ``empty`` are owed there.
   - ``core/layout`` and ``core/layoutmigrate`` are host (Entities): the
     manifest, the session domain and the host adapter read the former, so
     no plug-in may own it.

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
