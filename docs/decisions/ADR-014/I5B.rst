ADR-014: I5B to B123
====================

As built: increment 5b (2026-11-15)
-----------------------------------

D6's landing and ruling 22, as the architecture docs describe them
(``cli.rst``, ``docs unlock``, ``session start``, ``session status``,
``session transition``, ``session merge``, ``session resume`` and
``session teardown``; ``state_model.rst``, the record's ``landing`` and
"Domain: session"; ``overview.rst``, ``domains/session``, ``core/git``,
``core/doclock`` and ``core/storesync``). It adds no git machinery: the
release is 5a's pull with ``--replay``. Where the build settles what the
text left open:

.. dec:: ADR-014 increment 5b as built: the docs land at release, the repo at merge, and a half-landed session is finished or held
   :id: DEC_ADR_014_I5B
   :status: accepted
   :part_of: DEC_ADR_014
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CORE_GIT, COMP_CORE_DOCLOCK, COMP_CORE_STORESYNC, COMP_CLI_MAIN

   - **The release is 5a's replay.** ``docs unlock`` first asks which held
     units it would release and refuses a dirty one before anything reaches
     the remote (``DocsLock.releasable``). When it releases any, it pulls
     the store as ``store pull --replay`` does: with pull on and a remote, a
     fetch; behind fast-forwards; past a remote that moved, the unpublished
     commits are replayed on top, unless a file changed on both sides since
     the merge base, which stops the release with both diffs and every unit
     still held (exit 2). The merge base is at or before the span's start,
     so the check is at least as strict as D6's "since the span's start".
     Offline warns and releases (``store_pull: stale``), or stops under
     ``sync.offline: stop``. Releasing only a unit the session queues for
     pulls nothing.
   - **The release replays over units other sessions hold.** A release
     never waits on another session (D5), and refusing it while another
     session holds a unit would let two sessions each block the other's
     release. ``store pull --replay``, which an operator runs by choice,
     keeps 5a's refusal. A held unit's span then also covers the remote's
     commits in its unit, which ruling 9's check found to touch no file
     changed here. The replay rewrites the holder's unpublished commits,
     its span's ``acquired_at_sha`` among them; the old commits stay in the
     store's object database, so its span, its store leg and its base
     still read, and its own release lands its own commit. A held unit's
     uncommitted edit stops the release instead, since the replay needs a
     clean main checkout.
   - **The landing record** is ``landing: {store, repo, failed}``, kept in a
     store project only; an in-repo session's stays null, and its merge,
     failed or not, records nothing new. ``store`` is the store's sha at the
     release that left the session holding no unit, cleared when it takes a
     unit again (D5's re-read rule makes those docs unlanded until the next
     release). ``repo`` is the base's sha after the merge. ``failed`` is
     ``{at, detail, head, base}`` of the last repo merge that failed,
     cleared when the merge lands.
   - **Half-landed is "docs landed, code pending"**, as the Consequences
     section reads it: ``session status`` says *docs landed, code pending*
     while the store leg has landed and the repo has not, and *half-landed*,
     naming the store's sha and git's reason, once a repo merge failed. A
     store session with no docs landed whose merge failed is named as such,
     not as half-landed.
   - **``session merge`` lands the store first.** Units still held at the
     merge are released through the same release, and a stop there merges
     nothing. A repo merge that fails is recorded before the command exits,
     naming ``session merge`` and ``session resume``.
   - **Finishing.** ``session merge``, or ``session resume`` after the
     binding has moved, finishes a session with a failed merge. The record
     is checked against git first: the store must still contain
     ``landing.store`` (``git.is_ancestor``), else the finish stops with the
     recorded sha and the store's HEAD, and ``session merge --force``
     finishes it anyway with the override recorded (rule
     ``session.landing``). A branch the base already contains, merged by
     hand, is recorded without merging again. Resume prints its binding line
     first in every case, and exits 1 when the finish stops, the session
     still half-landed.
   - **Abandon is held while the docs landed and the code did not**, both
     states above. ``session transition abandoned`` is refused (exit 2)
     naming the store commits that would stay; ``--force --reason``
     abandons it, recording the commits in an override and printing them.
     ``session reap`` and ``session repair`` skip such a session, since they
     abandon without being asked. Nothing is rolled back (ruling 8).
   - **Ruling 22 compares the resolved values.** Session start and resume
     read every ``commands.*`` value the project resolves before the pull
     and again after a pull that moved the store, and name each that
     differs, old and new, in the output and as ``commands_changed`` under
     ``--json``. A store value that the repository's own level overrides
     changes nothing that runs and is not named. Nothing blocks. The turn
     context is not extended: the command's output is what the agent that
     ran it reads.
   - **Unchanged.** An in-repo project starts, releases nothing, merges,
     fails a merge, resumes and abandons exactly as before, and its records
     carry ``landing: null``.

The proof is ``tests/test_adr_014_landing.py``, on a toy repository linked to
a store published to a local bare remote, with a colleague's clone. A release
over a remote that moved replays the span's commit on top and records
``landing.store``; one over the same file stops showing both diffs, the unit
kept and nothing landed; a release with nothing written fast-forwards and
lands. Also: offline warns and releases, or stops under ``sync.offline:
stop``; pull off fetches nothing; no remote releases as before; a dirty unit
is refused before any fetch; another session's held unit does not stop the
replay; a queued want pulls nothing; a unit taken again clears the landing;
one of two units released lands nothing. A merge records both legs; a merge
forced to fail by a file in its way leaves the session half-landed, which
``session status`` names; ``session resume`` finishes it (the forced repo-leg
failure of the increment's row), and so does ``session merge``; a finish that
fails again exits 1 still half-landed; a store whose landed commit was
rewritten stops the finish with both shas until ``merge --force``; a branch
merged by hand is recorded without merging again; units still held land the
store first at merge, and a conflict there merges nothing. Abandon is refused
naming the store commits and forced naming them again; reap and repair hold
the session. Session start names a command the colleague's pushed change set,
old and new, and resume does too; a pull that changes no command names none;
an in-repo start names none and its failed merge records nothing.

As built: increment 6 (2026-11-15)
----------------------------------

D8's privacy screen, as the architecture docs describe it (``manifest.rst``,
"A store's privacy screen" and "A store's sync"; ``cli.rst``, ``store push``,
``store hook``, ``store init``, ``store link``, ``session start``, ``session
merge`` and ``doctor``; ``overview.rst``, ``core/storescan``,
``core/storesync`` and ``core/git``). It lifts 5a's interim refusal of
``sync.push_after_landing: true`` (:need:`DEC_ADR_014_I5A`). Where the build
settles what the text left open:

.. dec:: ADR-014 increment 6 as built: every store commit screened at the push, the commit and the edit
   :id: DEC_ADR_014_I6
   :status: accepted
   :part_of: DEC_ADR_014
   :affects: COMP_CORE_STORESCAN, COMP_CORE_STORESYNC, COMP_CORE_GIT, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CMD_SETUP, COMP_CMD_SESSION, COMP_CLI_MAIN

   - **The screen has its own owner.** ``core/storescan`` reads the store's
     block and scans; ``core/storesync`` pushes, and pushes only what the
     screen passed. The screen reaches no network, so the git hooks may call
     it; ``storesync`` still never runs in a hook. ``core/git`` gains
     ``push`` as a named write, called only after the screen.
   - **The store's block is its top level.** The screen reads ``privacy`` at
     the top of the store's ``invariant.yaml`` as the judged commit holds it
     (the index, for the commit hooks; the working tree, at the edit and the
     review). ``scope`` defaults to ``all``; a literal entry is a
     store-relative prefix, and ``docs``, ``memory`` and ``reports`` resolve
     through the store-relative ``paths.*`` of its top level and its
     repository blocks. Content is narrowed by the scope; **a commit's
     message is always read**, since D8 names content and message both.
     ``privacy.enabled`` does not turn the store's screen off: ruling 10's
     key is the one relaxation. A block that does not load at a commit, and
     any answer git cannot give, refuses.
   - **``privacy.store`` is the store's top level's alone.** Set at any other
     level (a repository's block in the store, an in-repo manifest, the
     user level) it is refused at load, naming the level, as is a value
     that is not ``{scan: <bool>}``.
   - **The relaxation's reach.** ``privacy.store.scan: false``, honoured only
     while ``git remote`` lists none, turns off the commit hooks and
     ``privacy.clean``'s reading of store paths (edit, commit, review), the
     verdict saying so. A push always scans: a push names a destination even
     with no remote configured. While the key is present a push scans the
     whole history, not just the unpublished commits (D8 item 3), and
     ``doctor``'s ``store privacy`` row warns while it is honoured and fails
     once a remote exists, until the key is removed.
   - **What a push publishes.** ``store push`` and push after landing push
     ``HEAD`` to the branch it tracks, the commits being those the remote's
     tracking refs do not reach, so the first push after linking a remote
     reads the whole unpublished history. The ``pre-push`` hook reads git's
     ref lines: a named remote leaves out what its tracking refs reach, a
     push to a URL only the remote's sha; a deletion publishes nothing.
   - **The hooks.** ``pre-commit``, ``commit-msg`` and ``pre-push`` are written
     to ``.git/invariant/hooks`` in the store's common directory, and its
     local ``core.hooksPath`` names that directory, so a global hooks path
     cannot skip them and a linked worktree fires them. Each runs the build
     that installed it (the interpreter and the package's directory), else
     an ``invariant`` on ``PATH``, else refuses: the screen fails closed.
     Then it runs the store's own hook of the same name in ``.git/hooks``, so
     setting ``core.hooksPath`` costs a store none of its hooks. A local
     ``core.hooksPath`` already naming somewhere else is never overwritten;
     the install says so and ``doctor`` fails. They are installed or repaired
     by ``store init``, ``store link`` (also when already linked), ``store
     clone``, ``store push`` and ``session start`` in a store project.
     ``--no-verify`` skips the commit hooks; every push still screens.
   - **The routes.** ``privacy.clean`` spells a path in the project's store,
     or in any store a path lies in (``store_root_of``), against that store
     and reads it with that store's block: an edit into a store doc, a
     commit made in a store (no longer foreign), its message, and the store
     leg at the review boundary. The repository's own scope no longer
     decides which store paths are read.
   - **``store push`` from inside the store.** Run with no repository around
     it, the store's own level gives the ``sync`` settings. Exit 0 when
     pushed or in step; 1 with no remote, refused, or a push git did not
     make; 2 in an in-repo project.
   - **Push after landing** runs at the end of every ``session merge`` that
     reaches ``merged``, the forced one included, since the screen is what
     guards it. It is not part of the landing: refused or failed, the
     session stays ``merged``, the merge exits 0, and the output names
     ``invariant store push``.
   - **Unchanged.** An in-repo project has no store: no hooks, no push, no
     ``store privacy`` row, and ``privacy.clean`` reads its paths exactly as
     before.

The proof is ``tests/test_adr_014_push_scan.py``, on a toy repository linked
to a store published to a local bare remote. A home path committed past the
commit hooks is refused at push from a host (``invariant store push`` from the
repository, naming the commit with the text redacted, and push after landing,
the session staying ``merged`` and the output naming ``store push``), from a
shell (a plain ``git push`` in the store, through its ``pre-push`` hook) and
from inside the store (``invariant store push`` run there); a home path in a
message is refused too, and a clean push publishes. Also: the first push
after linking a remote reading the whole unpublished history; ``pre-commit``
and ``commit-msg`` refusing a home path, from a linked worktree too and under
a global hooks path; the store's own hook still running; a missing hook
repaired by session start and by ``store link``; a local hooks path elsewhere
named, not overwritten; no invariant reachable failing closed; the default
scope ``all``, a narrower scope leaving a path unread; an allow entry counted
from its own commit and not for an earlier one; a block that does not load at
a commit refusing; the relaxation honoured without a remote, named by
``doctor``, ignored once a remote exists with ``doctor`` failing, and a push
while it is present reading the whole history; ``privacy.clean`` reading an
edit, a commit and its message in the store with the store's block; and each
bad ``privacy.store`` refused at load. ``tests/test_adr_014_per_leg_gates.py``
now reads the store leg with the store's scope, and
``tests/test_adr_014_sync.py`` no longer expects 5a's refusal.

As built: increment 7a (2026-11-15)
-----------------------------------

D12's ``--to store`` with ADR-020 D3, as the architecture docs describe it
(``cli.rst``, ``store migrate``; ``manifest.rst``, "Records and their
locations" and "Finding the project"; ``overview.rst``, ``core/storemigrate``,
``cli/migrate``, ``core/git``, ``core/storesync``, ``domains/session`` and
``hosts/claude_code``; ``state_model.rst``, the record's ``migrate``). Where the
build settles what the text left open:

.. dec:: ADR-014 increment 7 is split; 7a as built: store migrate --to store, as a session the command starts
   :id: DEC_ADR_014_I7A
   :status: accepted
   :part_of: DEC_ADR_014
   :amends: DEC_ADR_014_D12
   :affects: COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE, COMP_CORE_GIT, COMP_CORE_STORESYNC, COMP_CORE_MANIFEST, COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE, COMP_CMD_SETUP

   - **The split.** Increment 7, with ADR-020 increment 2, was the largest
     remaining increment, so it is built as 7a and 7b (the increments table
     above). Decided 2026-11-15 by the parent session, on this session's
     proposal: 7a is the shared machinery and ``--to store``, with the
     refusals that hold in either direction; 7b is ``--to repo``, the
     half-landed main checkout finished by resume, the refusals of that
     direction (the root ``conf.py`` one among them) and ADR-020 increment 2's
     record. Until then ``--to repo`` and ``--records`` are refused, exit 2.
   - **The lane is a session the command starts.** ``store migrate`` starts
     its own session, parked as ``docs assess --plan`` parks its plan (no host
     bound, its output never printing ``session <id> (``), isolates it, and
     starts a ``chore`` pipeline on it: a move has no design content. The
     repository leg is one commit on its branch, reviewed and landed by
     ``session merge`` like any change; ``session resume <name>`` picks it up.
     The worktree resolves as a store project, so ``docs.builds_strict`` and
     ``docs.needs_traceable`` read the session's store leg
     (:need:`DEC_ADR_014_B123`).
   - **The store leg lands first, at once** (ruling 8). The block is written
     in the store's ``invariant.yaml``; a new store is created and committed
     straight away, since a store with no commit gives the docs lock no sha
     to open a span at. The moved paths' history is carried with ``git
     fast-export <HEAD> -- <roots>``, the stream re-aimed at a temporary ref
     on the store's HEAD, every ``data <n>`` length honoured so a blob that
     reads ``reset ...`` stays a blob, imported, fast-forwarded onto and the
     ref deleted. It is written under the session's docs-lock grants, read as
     the session's worktree now resolves (a store project), and the units are
     released at once, which sets ``landing.store``; a move that wrote no
     policy path takes no unit, and ``landing.store`` is the store's HEAD.
   - **The link is written at once.** The in-repo manifest is found first
     until the merge (D2), so nothing resolves differently in the main
     checkout, while the session's worktree, which no longer carries it,
     resolves the store.
   - **Wiring converts after the repository leg lands, never before.**
     Before the merge the committed ``.claude/settings.json`` and a new
     ``settings.local.json`` would both fire. The repository leg removes the
     committed wiring (each shim, this library's settings entries, the
     settings file when nothing else is left in it, and each library agent as
     installed; an agent edited since is the project's work, stays committed
     and is named); once ``session merge`` or ``session resume`` lands it,
     ``cli/migrate.finish`` installs the same kinds as ``local``.
   - **A migrate session keeps its landing record** and a ``migrate`` field,
     whichever home the tree in hand resolves to: the main checkout reads
     ``.claude/invariant.yaml`` until the merge, so the landing record, kept
     for a store project only since 5b, would otherwise never say the move
     is half-landed. A failed repository merge is recorded and finished by
     ``session merge`` or ``session resume``; abandon is held while the store
     leg has landed, as for any session.
   - **A state-root marker names the moving session.** ``<state
     root>/migrate.json`` is written with the ``migrate`` field and removed
     when the move finishes or is abandoned. ``Manifest.locate``, refusing a
     store that does not list the repository, adds the session and the
     commands that finish it; ``core/manifest`` imports nothing of a domain
     for it.
   - **What moves.** Every data and policy record becomes ``store`` and keeps
     its path keys' spelling, now store-relative; the docs project's folder
     moves whole. A record whose path key is absolute or climbs out of the
     repository stays ``repo``, named, since a store path must be
     store-relative and nothing of it is in the repository.
     ``paths.memory_index`` is a name inside ``paths.memory``. ``hooks`` and
     ``agents`` become ``local`` (ADR-020 D1). The block is every key
     ``.claude/invariant.yaml`` sets but ``version``, checked to resolve from
     the store before anything is written. Ignored files under a moved folder
     stay in the working tree and are named.
   - **The refusals beyond D3's list** (exit 2, nothing written): a target
     path already in the store (never written over, never merged, as D3
     says of ``--to repo``); a store ``invariant.yaml`` holding comments a
     rewrite would drop, or with uncommitted changes; the repository linked
     to another store; a named folder that is no store and not empty; a
     detached head; a run from a linked worktree. A store behind or diverged
     is read by fetching and comparing (``storesync.standing``), and nothing
     is pulled; offline warns, or refuses under ``sync.offline: stop``.
   - **Unchanged.** Without the command, nothing changes for an in-repo
     project or a store project: no ``migrate`` field, no marker, and the
     landing record kept for a store project only, as before.

The proof is ``tests/test_adr_014_migrate.py``, on a toy in-repo project
written by ``invariant init --host-install`` with its wiring committed and a
docs history with a side branch merged in. ``store migrate --to store``
creates the store with the same relative paths and the same file bytes, ``git
log -- <path>`` showing the original commits, the merged side note among
them; links the repository at once while the main checkout still reads
``repo:``; parks and isolates the session with ``docs_landed`` and the
marker; and commits the repository leg, after which the worktree resolves
``store:``. After ``session merge`` the main checkout resolves the same
values, labelled ``store:``; the wiring is local, in
``.claude/settings.local.json`` and ``.git/info/exclude``; and ``git status``
is clean in the repository and in the store. Also: a named existing store
keeps its other repository and its own level; a failed repository merge is
half-landed and finished by ``session resume``; a project with no wiring
gets none; an edited agent stays committed and named; an absolute memory
path keeps ``memory`` in the repository; a folder named with ``--store`` and
absent becomes the store; a failure part way names what was done. Each
refusal exits 2 with the repository, the user level, the stores, the
sessions and the marker as they were: below the top level, outside a project,
from a linked worktree, a store project, the manifest changed or not
committed, a detached head, a moved path or the committed wiring changed, a
store already listing the repository (named and default), the repository
linked elsewhere, a target path in the store, a commented or uncommitted
store file, a folder that is no store, a ``docs/`` docs project, a store
behind and then diverged, a unit another session holds, and ``--to repo`` and
``--records``. The stream rewriter keeps a blob that begins with ``reset`` and
refuses a stream cut short; the transfer carries a file that begins with
``reset`` with its two commits, leaves nothing outside its paths, and moves
nothing when a file is in its way. The marker names its session in the
refusal and is cleared by an abandon.

As built: the BUG_123 fix (2026-11-15)
--------------------------------------

D9's store leg for the docs project's two gates, as the architecture docs
describe it (``state_model.rst``, the docs project's strict build and the
two legs; ``overview.rst``, ``core/needs`` and ``core/rules``; ``cli.rst``,
``store migrate``). Increment 4c-1 moved ``docs.updated`` and
``docs.diagrams_current`` onto the doc leg; ``docs.builds_strict`` and
``docs.needs_traceable``, written for ADR-018 increment 3 before that leg
existed, still refused every store-project session with a non-empty
repository changed set as "not established". Where the fix settles what the
text left open:

.. dec:: The docs project's gates read the doc leg, and the build record stays in the project's state root
   :id: DEC_ADR_014_B123
   :status: accepted
   :part_of: DEC_ADR_014
   :amends: DEC_ADR_014_I7A
   :affects: COMP_CORE_RULES, COMP_CORE_NEEDS, COMP_DOMAINS_DOCS, COMP_CLI_MIGRATE

   - **The doc leg, picked as ``docs.diagrams_current`` picks it.** Under
     ``records.docs: store`` both gates read the store leg: the commits
     inside the session's docs-lock spans, kept to each span's unit, and a
     held unit's uncommitted paths. An empty store leg is N/A, and so is one
     that touches neither the docs project's source directory nor
     ``docs.needs``, so a code-only session advances without ``--force``.
     Only a store leg git cannot read fails, naming why, with the verdict
     ``docs.updated`` gives the same leg. An in-repo project reads the
     repository leg exactly as before.
   - **The source directory is found in the store's main checkout.**
     ``core/needs.srcdir_of`` reads ``docs.needs.srcdir``, or its default
     rule against ``paths.docs``, against the store root whichever tree is
     asked (``docs_store_root``), since a store has no worktree per session
     (D5). Before, a store project with no ``docs.needs.srcdir`` had no docs
     project at all, so ``invariant docs build`` refused there too.
   - **The record for a store tree's digest is the project's.** ``invariant
     docs build`` run from the repository writes the record under the
     project's state root, the repository's git common directory, and both
     gates, ``docs.decisions_recorded`` and ``items.decisions_linked`` read
     it there. Not the store's: a digest names the source tree's bytes, so
     where the record is kept changes nothing it proves, and keeping it with
     the project needs no write from a repository into the store's git
     directory, which every repository linked to the store shares. The cost
     is that two repositories sharing one docs project each build it once.
   - **Diagnostics are spelled from the store.** A store docs project's
     build names each file from the store's checkout (``docs/...:4``), never
     the machine's path to it.
   - **Retired with it.** ``store migrate``'s advice to pass the two gates
     with ``pipeline advance committed --force --reason``, and the known
     limit :need:`DEC_ADR_014_I7A` and ``cli.rst`` recorded: the migrate
     session's moved docs project is judged against its own build.

The proof is ``tests/test_bug_123_docs_build_store_leg.py``, on 4b's two toy
repositories linked to one store. The reproducer's test, unchanged: a
code-only session with an empty, readable store leg is N/A for both gates.
Then, with a docs project on sphinx in the store: the source directory
resolves in the store from either tree, from ``paths.docs`` alone too; a doc
committed under the lock with no build recorded fails both gates naming
``invariant docs build``; a green build, recorded in the widgets
repository's state root and not the store's, passes both; a red one fails
``docs.builds_strict`` naming the file and line spelled from the store, and
``docs.needs_traceable`` for want of a green build; a record for the tree
before a later commit does not count; and an unreadable span fails both
naming why. Where ``INVARIANT_TEST_SPHINX_BUILD`` names a ``sphinx-build``
with sphinx-needs, a real strict build of the store's docs project passes
and then fails on a broken reference. ``tests/test_adr_014_migrate.py`` now
asserts the override advice is gone.
