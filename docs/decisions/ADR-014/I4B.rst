ADR-014: I4B to I5A
===================

As built: increment 4b (2026-11-11)
-----------------------------------

Enforcement and attribution at the host, as the architecture docs describe
them (``state_model.rst``, "Attribution" and the session domain's rules;
``cli.rst``, ``docs lock``, ``invariant hook``, ``invariant context`` and
``oracle list``; ``overview.rst``, ``core/doclock``, ``core/rules``,
``domains/session``, ``oracle/scan``, ``oracle/signals`` and
``hosts/claude_code``; ``manifest.rst``, "Declared stores are writable
stores"; ``oracle.rst`` and ``oracle-panel.rst``, the signals and their
words). Where the build settles what the text left open:

.. dec:: ADR-014 increment 4b as built: the lock enforced and attributed at the host
   :id: DEC_ADR_014_I4B
   :status: accepted
   :part_of: DEC_ADR_014
   :affects: COMP_CORE_DOCLOCK, COMP_CORE_RULES, COMP_CORE_STORES, COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE, COMP_CLI_MAIN, COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS, COMP_ORACLE_PANEL

   - **What the lock governs.** A store policy path: one under a policy
     record kept in the store (``docs``, which includes ``docs.needs.srcdir``,
     and ``guidelines``, overlays included), or one a declared area matches,
     so an area may reach files no record names. The data records kept there
     (memory, the backlog, reports, sweeps) are outside it, which is ruling
     20 at the host: ``store.docs_lock_held`` answers N/A for them, naming
     the ruling. The store's own ``invariant.yaml`` and its git directory are
     not governed: neither is something an agent designs against, and the
     engine reads the configuration through its own code, not a tool call.
     ``core/doclock.classify`` is that one reading, asked by the rule and by
     the grant alike.
   - **The on-access grant covers reads and edits.** D5 spoke of reads; a
     write takes the same grant, which is what makes "a new file outside every
     area is its own unit, taken when it is first written" hold. It is made
     by the session domain before the pre-tool-use rules run, since a rule
     only reads. A unit is granted when nobody holds it and nobody queues for
     it, and when the session's lease waits for no unit sorting before it: a
     grant never waits, but holding a unit that sorts after one the lease
     waits for would break the order every wait relies on. The hook never
     queues; a refusal names ``docs lock``, which queues or backs off as
     ruling 21 says.
   - **Granted only on proof.** The grant writes the lease on the session's
     behalf, so it is made only for a session the call proves (explicit,
     host, target, prompt, cwd). A session the call only guesses (``origin``)
     is still checked by the rule against the holder, and is refused when it
     does not hold the unit, which is D5's "holding the lock does not turn a
     guess into a proof" read from the other side. A call that resolves to no
     session is ungoverned, as at every pre-tool-use rule.
   - **A read carries its lease.** A store policy path's ``docs_read`` row is
     ``{"path", "lease", "unit"}``; every other row stays the path, so an
     in-repo project's evidence, and every reader of it, is unchanged. For
     docs kept in a store, ``docs.read_architecture`` counts a row only when
     its lease is one of the session's spans' leases (held or held before),
     and its failure counts the reads it set aside.
   - **Another project's store is unplaced, not routed.** D5 had
     ``_foreign_project`` reach a store path's repository through
     ``store.repos`` and the user config. Neither names a checkout: both map
     an identity to a store. The lease record names the unit's holder and
     its state root, but taking the holder as the call's session would be the
     lock standing in for attribution, which D5 forbids. So a path in the
     host project's own store is home, and one in another project's store
     (``core/stores.store_root_of``, asked when no project claims the path) is
     unplaced with reason ``store``, recorded nowhere, and a Read of one says
     so, which is ADR-011's answer for any path no live worktree contains.
   - **The hooks' heartbeat** is written by ``invariant hook`` for every event
     but SessionStart, through the session domain, at most once a minute, for
     the session the host resolves to. SessionStart writes nothing, as it
     never has.
   - **The new holder is told, read only.** A unit the lease holds with no
     open span on the store leg was passed on by a release since the session
     last looked. The turn context (SessionStart and every prompt) says so
     until the session's next store call or ``docs`` command opens the span;
     the oracle raises ``docs_granted``, an alert in the "Needs you" group,
     once per hand-over. Nothing on those paths writes the session record.
   - **The oracle's views** read the lease record once per store project per
     scan (``oracle/scan.docs_lock_views``): each session row carries its
     held units (age, queue, staleness, unseen) and the unit it queues for;
     ``oracle list`` prints a ``docs`` line for each, the TUI the signals,
     and the panel and page a chip for each signal and the units under
     "Technical details". ``lease_host_alive``, the holder's liveness from
     its attention sidecar, moved from the CLI into ``oracle/scan``, which
     owns the sidecar; the CLI still hands it to the session domain.
   - **Attribution of a store commit** is 4a's: derived from a span's sha
     range and its unit's paths, with no commit trailer written or read.
     Nothing in 4b writes a commit.
   - **A hook pays for the lock only where it governs.** Hooks fire on every
     tool call, so the rule and the session domain classify the path against
     the store's ``read_config`` first and build a ``DocsLock`` only for a
     governed path; a memory, config or outside path opens no lease record.
     The lock finds the store's git directory from disk
     (``identity.common_dir_of``), asking git only when that cannot answer,
     so the heartbeat every hook writes spawns no subprocess.
   - **In-repo projects are unchanged.** The grant, the heartbeat and the
     turn context's lines cost one attribute read; ``store.docs_lock_held``
     answers N/A; ``docs_roots`` and the docs gate read as before. The rule
     blocks in every profile, as the isolation rules do.

The proof is ``tests/test_adr_014_docs_lock_host.py``, on 4a's two toy
repositories linked to one store, with memory kept in the store and each
session bound to its own host, driving ``invariant hook`` as Claude Code
would. The first session's Read of an architecture doc takes
``area:architecture`` in the hook call and opens its span; the second
session's Read is refused naming the unit, the holder and the command, and
takes nothing; queued, it is refused naming its position; when the first
releases, the second's next prompt and SessionStart say the unit was passed
to it, its Read is allowed and recorded with the lease and the unit, and
``docs.read_architecture`` passes; once its span is open the notice turns
to "holding". A Write to memory by a session holding no unit is accepted,
and the rule names ruling 20. Also: an edit of a held unit passes and of a
busy one is refused; a new file outside every area is taken when first
written; the store's ``invariant.yaml`` and git directory are not governed;
an unresolved call is ungoverned; a stale holder is named with the takeover;
a grant never puts a unit after one the lease waits for, and grants one
before it; a guessed session is refused and granted nothing; an overlap only
a path shows is refused naming the areas; reads without a lease, or none,
fail the docs gate, and a lease held before still counts after release; the
lease row is written once; the hooks refresh a stale-looking heartbeat and
SessionStart does not; a Read of another project's store from an in-repo
project is recorded nowhere and said; the oracle's rows, list lines, signals,
chip and technical lines; an in-repo project's rule N/A and its
``docs_roots`` unchanged.

As built: increment 4c-1 (2026-11-11)
-------------------------------------

D9's gates per leg and D5's release before implementation, as the
architecture docs describe them (``state_model.rst``, the gates table and
"Domain: pipeline"; ``overview.rst``, ``core/rules`` and ``core/machines``;
``manifest.rst``, "Records and their locations"). Where the build settles
what the text left open:

.. dec:: ADR-014 increment 4c is split; 4c-1 as built: the gates read each leg, and the lock is released before implementation
   :id: DEC_ADR_014_I4C1
   :status: accepted
   :part_of: DEC_ADR_014
   :affects: COMP_CORE_RULES, COMP_CORE_DOCLOCK, COMP_DOMAINS_SESSION

   - **The split.** Increment 4c was too large for one reviewable change,
     so it is built as 4c-1 and 4c-2 (the increments table above). Decided
     2026-11-11 by the parent session, on the basis of the 4a, 4b and 4c
     split: 4c-1 the gates per leg and the lock released, 4c-2 the
     guidelines in a store. Two choices 4c-2 makes were decided with the
     split and are built there: a session that held no span compares the
     baseline against the store's current HEAD, since the lock gates every
     write it could have made; and a CLI write into store policy
     (``guidelines render``, ``guidelines baseline --prune``, the starter)
     takes 4b's on-access grant, or refuses naming ``docs lock``.
   - **The store leg is read from the spans.** ``_changed_set(ctx, leg)``
     takes the leg, the repository leg by default, so every reader that
     names none (coverage, tests, guideline selection, the stale-entry
     check) reads exactly what it read before. The store leg is, for each
     span on the session's store leg, the store's diff from its
     ``acquired_at_sha`` to its ``released_at_sha`` (to the store's HEAD
     while it is open), kept to the span's unit, plus a held unit's
     uncommitted paths. Its paths are absolute, in the store's main
     checkout. A span git cannot read, or one naming no sha, makes the leg
     unanswerable, never empty; a session with no span has an empty leg,
     which is an answer.
   - **A store doc counts when it is committed under a span with its
     read.** Under ``records.docs: store``, ``docs.updated`` takes "source
     changed" from the repository leg, as before, and counts a doc of the
     store leg when it was committed under a span of its unit whose lease
     and unit a ``docs_read`` row names, or when it was no file at the
     span's ``acquired_at_sha``. An uncommitted doc never counts: the gate
     blocks until the store carries the update. One counted doc clears it,
     as one doc alongside does in-repo; a doc set aside is named in the
     detail either way. A ``docs_read`` row carries no time, so a unit taken
     again under the same live lease pairs with a read made under either
     span: the lease and the unit are what the record holds.
   - **The doc leg for diagrams.** ``docs.diagrams_current`` reads the store
     leg when the docs are kept in a store, and the repository leg
     otherwise.
   - **Privacy reads every leg.** At the review boundary,
     ``privacy.clean`` scans the store leg's content from the store's main
     checkout, where it already is, beside the repository leg's. Scope is
     spelled store-relative there: ``all``, and each keyword whose path
     resolves into the store (``docs``, ``memory``, ``reports``). A literal
     prefix is spelled against the repository and reaches no store path;
     the store's own ``privacy`` block is D8's, increment 6.
   - **``store.docs_lock_released``** is an exit gate on every state with
     the ``design`` role, injected by ``core/machines`` only in a store
     project (``STORE_LOCK_GATES``), as ``sweep.fresh`` is only where it can
     apply, so an in-repo project's machines are unchanged. It blocks in
     every profile. It fails while the session's lease holds a unit, is
     queued for one or still wants one, and names ``invariant docs unlock``;
     since ``docs unlock`` refuses a unit with uncommitted changes, passing
     it means the doc update is on the store's main line.
   - **The agent.** The library feature-architect's Phase 7 says that,
     under a store docs lock, the doc update ends design (written, committed
     in the store, released) before Phase 5's first advance, and Phase 5
     points there. In a project whose docs are in its repository nothing
     moves. invariant's installed copy was re-rendered by ``invariant agents
     install``. Heap's copy is behind the library until Heap runs its own
     ``agents install``; ``agents.rendered_current`` says so there, as a
     warning.

The proof is ``tests/test_adr_014_per_leg_gates.py``, on 4b's two toy
repositories linked to one store, each session bound to its own host. A
``conf.py`` change is held by ``docs.updated``; a doc read under the lock and
written but not committed still holds it, named as uncommitted; committed in
the store under the span holding the read, it clears, and stays clear after
the release. A doc committed under a span with no read is set aside, naming
it, until the read is made under the same span; one committed after the
release counts for nothing; a file new in the span needs no read. Also: the
store leg's paths, open and committed, and the repository leg untouched by
them; an empty leg without a span; an unreadable span making the leg
unanswerable and the gate fail; ``docs.diagrams_current`` failing a doc
without a diagram and passing one with; the review boundary refusing a home
path committed to a store doc, naming a clean one as scanned, and not
scanning a store path outside scope; ``store.docs_lock_released`` failing a
held unit and a queued session, naming ``docs unlock``, and passing with no
lease; the gate on the design state of ``tdd``, ``bugfix``, ``spec-first`` and
``docs`` in a store project and nowhere on ``chore``; and an in-repo
project's machines without it, the rule N/A and the store leg empty.

As built: increment 4c-2 (2026-11-14)
-------------------------------------

D9's guidelines half, as the architecture docs describe it (``manifest.rst``,
"Records and their locations" and "Finding the project"; ``overview.rst``,
``core/manifest``, ``core/rules``, ``domains/session`` and
``domains/guidelines``; ``state_model.rst``, "Domain: pipeline"; ``cli.rst``,
``init``, ``guidelines render``, ``guidelines baseline`` and ``check``). Where
the build settles what the text left open:

.. dec:: ADR-014 increment 4c-2 as built: the guidelines read from their own tree, and the shrink gate's base in the store
   :id: DEC_ADR_014_I4C2
   :status: accepted
   :part_of: DEC_ADR_014
   :amends: DEC_ADR_020_D10
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_SESSION, COMP_DOMAINS_DOCS, COMP_HOSTS_CLAUDE_CODE, COMP_CMD_SETUP, COMP_CMD_GUIDELINES, COMP_CLI_ONBOARDING

   - **The manifest's location is a property.** ``Manifest.location`` is a
     ``ManifestLocation``: the checkout the project's own level lives in, its
     path there and its kind. ``repo`` is ``.claude/invariant.yaml`` in the
     repository; ``store`` is the store's ``invariant.yaml`` in the store's
     main checkout, whatever pointer named the store, since a pointer may set
     no policy key; ``pointer`` is ``.invariant.yaml`` for a project defined
     by its pointer alone. ``ManifestLocation.level`` reads what that file
     sets for this repository: for a store, its top level overlaid by its
     ``store.repos.<key>`` block, as D3's level 5b resolves. The base readers
     ask it rather than ``MANIFEST_RELPATH``: the shrink gate,
     ``docs.mandate_kept`` (which, in a store project, now compares the
     store's level at the store's base with its main checkout), the
     ``docs.needs`` change ``docs.builds_strict`` looks for (the repository's
     manifest only), ``onboarding.carries_manifest``, ``docs assess --plan``'s
     refusal and ``doctor``'s ``config home`` row. ``manifest_tracking`` takes
     the location's path.
   - **Two trees.** The policy tree is where the guidelines records are read
     and rendered: the store's main checkout under ``records.guidelines:
     store``, else the tree in hand (``guidelines_tree``, with
     ``policy_relpath`` spelling a record's path there). The change tree is
     the tree in hand (``change_tree``), whose files every guideline is
     evaluated over. The ruleset and its registries, the pin, the baseline,
     the checklist and the rules page are the policy tree's; the findings,
     the advisories at the edit, the verdict facts, the touched files and the
     baseline's ``--record`` and ``--prune`` scans are the change tree's; the
     instruction files are the repository's, and are compared with the
     ruleset or the checklist only when those are in the same tree. A path
     in the project's store is never exempt from review, since the docs lock
     governs it, unless it lies under a data record kept there. The overlays
     follow the guidelines record in the host, read store-relative from the
     store's main checkout.
   - **The shrink gate's base.** The base's manifest and the guidelines
     records kept in the store are read in the store at the
     ``acquired_at_sha`` of the session's earliest docs-lock span, the store
     as the session found it before it wrote anything under the lock. A
     session that held no span compares against the store's HEAD, as decided
     with the split (:need:`DEC_ADR_014_I4C1`). Guidelines records kept in the
     repository are still read at the merge base, even when the manifest is
     the store's. Renames stay the repository's, since an entry names a code
     path. A store manifest missing at that commit fails the rule, naming the
     commit; it is never "no baseline configured". A span naming no sha, and
     a store HEAD git cannot read, fail too. The base's paths are read
     against the record's location as the manifest stands now; a record that
     moved between the base and now is ``store migrate``'s (increment 7).
   - **CLI writes into store policy.** ``SessionDomain.docs_write`` takes the
     on-access grant (``grant_free``) for each unit a write is about to touch,
     in key order, for the session the call resolves to, and records the
     spans, as decided with the split. A unit it cannot have refuses the whole
     write with exit 2 and nothing written, naming the unit, its holder and
     ``invariant docs lock``. A session the call only guesses is granted
     nothing and must already hold the unit, as at the host (4b). With no
     session, which is ``init``'s case and a shell outside every session,
     there is no lease to write under: the write goes ahead only into units
     nobody holds or queues for, so it can never change docs another session
     is designing against. ``domains/guidelines`` receives the check as an
     ``admit`` callable from the CLI and imports no other domain for it.
     ``--dry-run`` takes no unit.
   - **The refusals.** ``records.guidelines: store`` loads, and a store
     project may set ``guidelines.baseline``. A project defined by a pointer
     alone, with no store, may still not: its level may set no policy key,
     so the baseline could only come from the user level, which no base
     holds.
   - **The store starter.** ``init`` writes the starter's ruleset in the
     store, at ``ruleset_location(<srcdir>)`` under the store root, and the
     repository's block in the store gains ``records.guidelines: store`` and
     ``guidelines.ruleset``. This amends :need:`DEC_ADR_020_D10`'s "a store
     project still gets no ruleset". The starter's paths are checked against
     the store's lock first, with no session: a held or queued unit leaves the
     starter unwritten, with a note naming the holder.
   - **Unchanged.** An in-repo project's location is ``repo`` and both of its
     trees are the tree in hand, so invariant and Heap resolve, render and
     gate exactly as before; invariant's pin stays ``02ed45e4db9d``.

The proof is ``tests/test_adr_014_guidelines_store.py``, on 4b's two toy
repositories linked to one store, widgets keeping its ruleset and baseline in
the store. A baseline raised under the lock and committed in the store is
refused, naming the span's commit; one pruned by ``guidelines baseline
--prune``, which takes the unit on access, is accepted as shrinking. Also: a
session with no span compared against the store's HEAD; growth committed
before the first span read as the base; the first span's commit kept as the
base after a unit is taken again; a store manifest absent at the base
failing; a repository rename followed; the ruleset read from the store and
the pin store-relative; the change scanned in the repository with the store
baseline holding its finding; ``guidelines render`` writing the checklist into
the store under a grant, then current; an edit advised against the store
ruleset; a write into a unit another session holds refused naming ``docs
lock``, a dry run taking no unit, a write with no session admitted only into a
free unit, and a repository path not governed; ``Manifest.location`` for a
store and an in-repo project; ``init`` writing a store project's ruleset in
the store, where ``guidelines.ruleset_valid`` reads it; and this repository's
pin unchanged. ``tests/test_adr_014_locate.py`` keeps the pointer-only
refusal.

As built: increment 5a (2026-11-15)
-----------------------------------

D7's sync, as the architecture docs describe it (``manifest.rst``, "A
store's sync" and "Finding the project"; ``cli.rst``, ``store pull``,
``store clone``, ``session start``, ``session resume``, ``session status``
and ``docs lock``; ``overview.rst``, ``core/storesync``, ``core/git``,
``core/stores`` and ``domains/session``; ``state_model.rst``, the record's
``store_pull`` and "User-level state"). Where the build settles what the text
left open:

.. dec:: ADR-014 increment 5 is split; 5a as built: the store's sync, its pull, its replay and its first clone
   :id: DEC_ADR_014_I5A
   :status: accepted
   :part_of: DEC_ADR_014
   :affects: COMP_CORE_STORESYNC, COMP_CORE_GIT, COMP_CORE_STORES, COMP_CORE_MANIFEST, COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CLI_MAIN

   - **The split.** Increment 5 was about twice the size of each 4x slice,
     so it is built as 5a and 5b (the increments table above). Decided
     2026-11-15 by the parent session, choosing the sync-first order: 5a is
     D7, sync; 5b is D6, landing. D6's release fetches, reads the store's
     state and stops on "the same same-file check" D7 names, so 5a builds
     each once and 5b adds no git machinery.
   - **Sync has its own owner.** ``core/storesync`` holds the settings, the
     pull and its states, the replay, the same-file check and the clone's
     review, because ``core/stores`` never clones, pulls or pushes a store.
     ``core/git`` gains ``fetch``, ``clone``, ``fast_forward`` and
     ``rebase`` as named writes, as ``commit_only`` is one. The calls that
     reach a remote run with ``GIT_TERMINAL_PROMPT=0``, a batch-mode ssh and
     the time limit, so a prompt or a hung remote reads as unreachable. Only
     the CLI calls it: a hook never pulls.
   - **The settings resolve in D3's order, in a store project only.** The
     user's defaults sit below the store's level, as every 5a value does, so
     "overridable per user" means a machine's default that the store did not
     set. The ruled defaults are layered, labelled ``default``, only when the
     project has a store. An in-repo project carries no ``sync`` block, and
     its own manifest setting one is refused, since it has no store to pull.
   - **``push_after_landing: true`` is refused** at load until increment 6.
     D7 pushes "after D8's scan", and D8 is increment 6: a push with nothing
     screening it cannot ship, the same reasoning as D9's interim refusal.
   - **The states.** Behind fast-forwards; ahead carries on; offline warns
     and the session records ``store_pull: stale``, which ``session status``
     shows, or stops under ``sync.offline: stop``; diverged stops. A stop at
     session start registers no session, at resume moves no binding, and at
     ``docs lock`` takes no unit; exit 2 in each. Two cases the text did not
     name: a remote with no copy of the branch yet carries on as ahead, and
     a store with no remote pulls nothing and says so.
   - **Behind over an uncommitted change it would move stops.** When the
     incoming commits touch a path that has uncommitted changes in the
     store's main checkout, the fast-forward is not attempted, and the
     command stops naming the paths. Ruling 9 says never resolve by
     yourself, and a holder's half-written edit is not invariant's to
     overwrite.
   - **``store pull``** pulls now, whatever ``pull_at_start`` says, and
     exits 1 when it could not. **``--replay``** replays the unpublished
     commits on top of the remote. It stops, moving nothing, when a file
     changed on both sides since the merge base, printing both diffs. It
     also stops when the main checkout has uncommitted changes, and **while
     any unit of the store's docs lock is held**, naming each with its
     session: a replay rewrites the commits a span's shas name (D9's store
     leg), so a held unit's span would read another machine's commits as its
     own.
   - **A pointer naming a remote** is found through the user level's entry
     for the repository's identity, which ``store clone`` registers. With
     none, the lookup stops naming ``invariant store clone <remote>``. A
     store a path names and that is absent names the command with
     ``--path``. Nothing clones implicitly (ruling 18).
   - **``store clone``** stages the clone beside its target and shows each
     ``commands.*`` key with its provenance label, the lanes and the
     repositories. It asks at a terminal, or takes ``--yes``. A run with no
     terminal and no ``--yes`` is declined: the staging copy is removed and
     nothing is registered, because confirming by default would make ruling
     18's review a formality. Registration is all or nothing, and an identity
     already linked to another store refuses the clone before anything moves.
     The folder follows ``store_naming``; a remote naming no host (a local
     path, ``file://``) has no URL form and takes the repo form.
   - **Not built here.** Ruling 22, a pulled store that changes a declared
     command named at session start, is not in 5a's row. It is owed in 5b
     (its row above, ruled 2026-11-15), and the pull's ``before`` and
     ``after`` shas are the seam it reads.
   - **Unchanged.** An in-repo project resolves, starts, resumes and locks
     exactly as before: no ``sync`` block, no pull, and ``store_pull`` null on
     its records.

The proof is ``tests/test_adr_014_sync.py``. It uses a toy repository linked
to a store published to a local bare remote, and a colleague's clone of that
remote; offline is a remote path that does not exist, so nothing reaches a
network. At session start: behind fast-forwards and says so, ahead carries
on, in step says so, offline warns and records ``store_pull: stale``, which
``session status`` names, and offline under ``sync.offline: stop`` stops
registering nothing. Diverged stops, naming ``store pull --replay``, with no
session registered and no branch moved. Also: pull at start off fetches
nothing; a store with no remote pulls nothing; behind over an uncommitted
change on an incoming path stops, naming it; resume and ``docs lock`` pull
first, and a divergence refuses each; ``store pull`` clears a stale record;
``--replay`` puts an unpublished commit on top of the remote, stops on the
same file showing both diffs, and is refused while a unit is held; the
same-file check names only files changed on both sides. On a fresh
``INVARIANT_HOME``, a pointer to an absent remote store stops session start
with ``invariant store clone <remote>``, and a pointer to an absent path names
the command with ``--path``. ``store clone --yes`` shows each declared
command with its label, the lane and the repositories, registers them, and
the pointer then resolves and a session starts. A declined clone, with no
terminal or answered no, registers nothing and leaves no staging copy. A
clone of no store, of an unreachable remote, or of one whose repository is
linked elsewhere is refused, and so is a taken name. The settings: the ruled
defaults in a store project, none in an in-repo one, an in-repo manifest
setting ``sync`` refused, the store's level winning over a user default, and
each bad value refused. ``tests/test_adr_014_locate.py`` now expects the clone
command where it expected increment 5's refusal.
