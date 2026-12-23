.. _adr-036:

ADR-036 — A backlog write in the main checkout is committed on the base branch as it is made
============================================================================================

.. dec:: A backlog write in the main checkout is committed on the base branch as it is made
   :id: DEC_ADR_036
   :status: accepted
   :affects: COMP_DOMAINS_WORKITEM, COMP_DOMAINS_RECORDCOMMIT, COMP_CORE_ITEMS, COMP_CORE_GIT, COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CMD_ITEMS, COMP_DOMAINS_SWEEP, COMP_DATA_AGENTS

   - **Status:** Accepted on the route (ruling: user, 2026-11-29). Ruling
     :ref:`1 <adr-036-ruling-1>` is the user's answer to the question this
     record's design first stopped on: which of three routes keeps backlog
     writes from dirtying the main checkout. It is recorded as an accepted
     decision need (:need:`DEC_ADR_036_D1`). Every other decision is a
     *design reading*, marked as such; the user may overrule any of them.
     D2 to D8 are built (:need:`DEC_ADR_036_I1`). D9 is taken over by
     :need:`DEC_ADR_046_D12`, which the user accepted on 2026-12-23: the
     switch is on, its proof is owed (:need:`DEC_ADR_036_I2`).
   - **Date:** 2026-11-29
   - **Backlog:** :need:`IDEA_081` (re-worded under ruling 1); the work is
     queue entry Q211 (a free label). Related: :need:`DEC_ADR_035`
     (the queue in a data store, whose ruling 5 kept that record queue-only
     and asked for this follow-up), :need:`IDEA_053`, :need:`IDEA_040`.
   - **Supersedes:** nothing. Leaves ADR-018's rule that the items store is
     in the docs build (:need:`DEC_ADR_018_D3`) as it is. Builds on
     ADR-035's record committer (:need:`DEC_ADR_035_D3`,
     :need:`DEC_ADR_035_D6`), ADR-014's exempt backlog
     (:need:`DEC_ADR_014_D10`) and ADR-010's sweep, which commits its own
     record and the items it files (:need:`DEC_ADR_010_D9`).

Context
-------

``items.exempt`` holds the backlog out of session isolation (state model,
"The store the gates cannot sit in front of"): every session and the user
file and move items, and a write made in the main checkout stays there as
a working change until someone commits it. ``backlog-curator`` commits its
own filings as ``Backlog: <ID> — <title>``; transitions, field changes and
residue made in the main checkout wait for a later hand commit. In
invariant's history since 2026-11-01 there are 38 ``Backlog:`` commits, 8
``Queue:`` commits and no ``Memory:`` or ``Config:`` commit.

``invariant sweep run`` refuses a main checkout with any tracked change
(ADR-010 ruling 11). ADR-035 moved the queue into a data store, so the
queue no longer dirties main; the backlog still does
(:need:`DEC_ADR_035`, Consequences).

The follow-up ADR-035 asked for (ruling 5, :need:`DEC_ADR_035_D18`) was
filed as moving the backlog into the data store as well. That does not
carry over: invariant is an enforced sphinx-needs project, and
:need:`DEC_ADR_018_D3` keeps the items store inside the docs build
(``records.backlog`` must equal ``records.docs``, refused at load
otherwise). Its 255 entries carry 224 ``decided_by`` and ``affects`` links
that ``docs.needs_traceable`` checks in the build's ``needs.json``, and
decision pages link into it with ``:need:``. The queue never was in the
build. Moving the backlog would either be refused at load or take it out
of the build, losing that traceability; with no remote for the data store
(:need:`DEC_ADR_035_D16`), a build that reached into the store would fail
in every other clone.

Three routes were put to the user: (A) move the backlog into the data
store and out of the docs build; (B) move it and have the docs build read
the store's page; (C) keep it in the repository and commit each write on
the base branch as it is made.

Rulings
-------

.. _adr-036-ruling-1:

**Ruling 1 — route C** (the user, 2026-11-29): keep the backlog in the
repository and commit each backlog write on the base branch as it is
made: a pathspec-only commit under an items lock, ``Backlog: <verb>
<id>``, never failing the edit. ADR-018 is not touched.

The user also answered "yes, take the defaults" to a second question
that applied only to routes A and B (the data store's defaults). It binds
nothing here.

Decisions
---------

.. dec:: Ruling 1: the backlog stays in the repository; each write made in the main checkout is committed on the base branch as it is made
   :id: DEC_ADR_036_D1
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DOMAINS_WORKITEM, COMP_CMD_ITEMS

   Ruling :ref:`1 <adr-036-ruling-1>`, the user's (2026-11-29).

   - The backlog does not move. ``records.backlog`` keeps its values, and
     ADR-018 D3's rule stands: in an enforced project the items store is
     in the docs build.
   - A backlog write made in the main checkout is committed there, on the
     branch the main checkout has checked out, as it is made: a pathspec
     commit of the items store alone, under an items lock, with the
     message ``Backlog: <verb> <id>``. The commit never fails the edit.
   - :need:`IDEA_081` is re-worded to want a clean main checkout rather
     than a move; its title and acceptance follow.

.. dec:: Owners: domains/workitem commits through an injected committer and lock; the committer protocol is shared with the queue; core/git commits the changed paths
   :id: DEC_ADR_036_D2
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DOMAINS_WORKITEM, COMP_DOMAINS_RECORDCOMMIT, COMP_DOMAINS_QUEUE, COMP_CORE_ITEMS, COMP_CORE_GIT, COMP_CORE_STORES, COMP_CMD_ITEMS

   *Amended 2026-12-23 by* :need:`DEC_ADR_047_D7`: ``store_paths()`` of a ``sphinx_needs``
   store may be a folder too; a write that cuts a page changes two files, committed together.

   *Design reading.* Each behaviour has an owner already; one module is
   new, and holds what two domains share.

   - **``domains/recordcommit``** (Use Cases, new) holds the
     ``RecordCommitter`` protocol and ``NoCommit``, its Null Object, which
     ADR-035 put in ``domains/queue`` (:need:`DEC_ADR_035_I2`). They moved
     here unchanged, because ``domains/queue`` imports ``domains/workitem``
     and the work-item domain cannot import the queue's. ``domains/queue``
     imports them from here.
   - **``domains/workitem``** (Use Cases) keeps every item write. It gains
     an injected committer and an injected write guard (a context-manager
     factory, the lock). ``new``, ``transition``, ``set_fields``,
     ``add_residue`` and ``clear_residue`` each save and then commit under the
     guard. Committer notes are kept on ``notes``. With nothing injected,
     the domain commits nothing and takes no lock, as before.
   - **``core/items``** (Entities) answers what a backend writes
     (``store_paths()``, on the ``Backend`` protocol: the items path, a file
     or the markdown backend's directory; none for the ``none`` backend)
     and whether a project's writes here are committed
     (``commits_on_write(manifest)``, :need:`DEC_ADR_036_D3`).
   - **``core/git``** (Entities) gains ``commit_changed(cwd, paths,
     message)``, the body ``core/stores.commit_paths`` had: ask
     ``changed_under``, commit those paths through ``commit_only``, answer
     ``None`` or why not, never raise. ``core/stores.commit_paths`` keeps its
     refusal of a path outside the store and calls it. One function now
     owns "commit exactly these paths if they changed".
   - **The CLI** (the composition root) builds every ``WorkItemDomain`` the
     item commands use (``Context.items``). Where ``commits_on_write``
     answers yes, it injects ``CheckoutCommitter`` (its wrapper of
     ``commit_changed`` at the project root) and the guard
     ``locks/items.lock`` in the state root. Otherwise it injects nothing.

   **Arrows**, each inward or within a layer: ``domains/workitem`` →
   ``domains/recordcommit`` and ``domains/queue`` →
   ``domains/recordcommit`` (within Use Cases); ``domains/workitem`` →
   ``core/items`` (exists); ``cli`` → ``core/git.commit_changed`` (Frameworks
   & Drivers → Entities), wrapped as the committer; ``cli`` →
   ``core/items.commits_on_write``; ``core/stores`` → ``core/git`` (exists).

   **SOLID.**

   - *Single responsibility:* ``core/items`` says where items are written
     and whether those writes are committed; ``core/git`` commits;
     ``domains/workitem`` says what an edit does; the committer only
     commits; the guard only serialises.
   - *Open/closed:* committing is a new implementation behind the
     protocol, and the domain gains no branch on the project's
     configuration. Another record that commits at write takes the same
     protocol.
   - *Liskov substitution:* ``NoCommit``, ``StoreRecordCommitter`` and
     ``CheckoutCommitter`` share one contract (take paths and a message,
     never raise into the edit, answer a note when they could not commit).
     Neither domain asks which one it holds.
   - *Interface segregation:* the protocol keeps its one operation;
     ``store_paths`` is one read every backend can answer.
   - *Dependency inversion:* both domains depend on the protocol their own
     layer owns; the git detail is injected by the CLI.

   **Patterns.** The committer is the Strategy ADR-035 named
   (``patterns.rst#gof.strategy``), injected by the composition root
   (``patterns.rst#enterprise.dependency-injection``); ``NoCommit`` is its
   Null Object (``patterns.rst#domain.null-object``). The guard is a
   context-manager factory handed in by the same root (dependency
   injection); no other abstraction is added.

.. dec:: The switch: items.commit_on_write, false by default, refused where a commit on the base branch would be wrong
   :id: DEC_ADR_036_D3
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CORE_ITEMS

   *Design reading.* Committing on the base branch is a change to how a
   project's history is made, so it is a choice each project makes. The
   default keeps today's behaviour (ADR-020 D2's rule for new keys).

   - ``items.commit_on_write`` is a boolean, ``false`` by default. Any
     other value is refused at load.
   - **Refused at load when it is true** with ``records.backlog: store``
     (a store's main line can carry docs-lock spans, which a commit at write
     would enter, :need:`DEC_ADR_035_D6`), and with ``items.exempt: false``
     (the backlog is then reviewed with the code on a session branch, and a
     commit on the base branch would bypass that review). Each message names
     the key, the other key and why.
   - ``core/items.commits_on_write(manifest)`` is true only when the key is
     set, the backend is not ``none``, and the project root is the main
     checkout of a git repository (``core/git.in_linked_worktree`` answers
     ``False``). A session worktree's item writes stay on its branch and
     land with it, as today. A root git cannot place commits nothing.

.. dec:: What is committed: the items store's changed paths, by pathspec, under locks/items.lock, as Backlog: <verb> <id>; the edit never fails because of it
   :id: DEC_ADR_036_D4
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DOMAINS_WORKITEM, COMP_CORE_GIT, COMP_CMD_ITEMS

   Ruling :ref:`1 <adr-036-ruling-1>`; the detail is a *design reading*.

   - **The lock.** The guard is ``locks/items.lock`` in the state root,
     which every worktree, the oracle and the main checkout share. It is
     held over the save and the commit, so two writers in the main checkout
     commit one after the other. Gates and link checks run before it is
     taken, and it is never nested. A writer that cannot take it within the
     state store's lock timeout fails as any locked edit does, and writes
     nothing.
   - **What.** The backend's ``store_paths()``, joined onto the project
     root, as pathspecs: only what ``git status`` reports changed under them
     is added and committed with ``git commit --only``, so nothing else the
     index holds is committed and nothing outside the items store is. An
     earlier uncommitted change to the store (a hand edit) goes into the
     same commit, which is how a failed commit is picked up by the next
     write. The repository's own hooks run; ``--no-verify`` is never passed.
   - **The message** is one line, ``Backlog: <verb> <id>``: ``new <id>``,
     ``transition <id> <state>``, ``set <id>``, ``residue <id>``. It carries
     no title, no clock time and no path. The verbs are the domain's
     writes.
   - **Never fails the edit.** The item is saved before the commit runs. A
     refusal (git busy with its own index lock, a hook's finding, a
     detached ``HEAD``) is kept on the domain's ``notes`` as "backlog not
     committed: <reason>" and printed on stderr by the item commands, which
     exit as the edit did. A committer that raises is caught and noted the
     same way.
   - **Nothing is pushed**, and the commit's branch is whichever the main
     checkout has checked out, the base branch in the normal course. A
     session branch based on an older base rebases over these commits as it
     does over ``Backlog:`` commits made by hand today.

.. dec:: The other writers: a worktree's writes, item migrate, the sweep and the readers keep their behaviour
   :id: DEC_ADR_036_D5
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DOMAINS_SWEEP, COMP_DOMAINS_QUEUE, COMP_DOMAINS_WORKITEM

   *Design reading.*

   - **A session worktree's item writes** are not committed by the domain
     (:need:`DEC_ADR_036_D3`): they are on the session's branch and are
     committed and reviewed with it.
   - **``item migrate``** writes a new store on a staged copy, inside a
     migration session; it commits nothing, as before.
   - **The sweep keeps its one commit.** ``domains/sweep`` builds its own
     ``WorkItemDomain`` with no committer, files every finding, and commits
     its record and the items it filed together as ``Sweep: ...``
     (:need:`DEC_ADR_010_D9`). With ``items.commit_on_write`` on, the
     sweep's filings stay in that one commit, and the clean tree it demands
     before it runs is what this record keeps.
   - **Readers** (``domains/queue``'s mirror and ranks, the oracle's chain
     and chain view) build a ``WorkItemDomain`` only to read, and are
     unchanged.

.. dec:: The agents: backlog-curator commits only what an item command left; the reviewer's sync makes no Backlog commit
   :id: DEC_ADR_036_D6
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DATA_AGENTS

   *Design reading.*

   - **backlog-curator** files with ``item new``. Where the switch is off it
     commits by hand, as ``Backlog: <ID> — <title>``. Where ``invariant config show``
     reports ``items.commit_on_write = True``, each item command has already
     committed its own write in the main checkout. The curator commits only
     what is still dirty under the items store (a hand edit of a body), with
     the same subject, and when nothing is dirty there is nothing to commit.
   - **compliance-reviewer's** memory/config sync (Phase 8c) never took the
     backlog. Its source says so in one sentence: with
     ``items.commit_on_write`` on, a backlog write in the main checkout is
     already committed, so the sync finds none and makes no ``Backlog:``
     commit. The agents were re-rendered through the project's render path
     (``invariant agents install``).

.. dec:: What else would keep the sweep from running on main: nothing that recurs, once the queue and the backlog commit their own writes
   :id: DEC_ADR_036_D7
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DOMAINS_SWEEP

   *Design reading*, the answer to :need:`IDEA_081`'s open question, read
   from invariant's history and configuration on 2026-11-29.

   - The queue and its plan page commit in the data store (ADR-035).
   - The backlog commits at write (this record).
   - Memory is not in the repository (``memory.managed: false``). The
     sweep's own record, ``paths.sweeps``, is written and committed by the
     sweep. ``.claude/agents`` and ``.claude/hooks`` change only when the
     agents are re-rendered, which a session does and commits.
     ``.claude/invariant.yaml`` changes through reviewed sessions.
   - So nothing recurring dirties the main checkout. A hand edit left
     uncommitted still does, and the sweep names it, as it should.

.. dec:: Plug-in: the item code is host and the composition root; no map entry is added
   :id: DEC_ADR_036_D8
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_CMD_ITEMS, COMP_DOMAINS_WORKITEM

   ADR-033's rule (:need:`DEC_ADR_033_D8`), read as
   :need:`DEC_ADR_035_D15` reads it.

   - The ``item`` group's code is in ``cli/main.py`` (the plug-in's root,
     ``cli/commands/item``, does not exist), so it is host and the
     composition root. ``core/items``, ``core/git``, ``domains/workitem``,
     ``domains/recordcommit``, ``domains/queue`` and ``domains/sweep`` are
     host.
   - No plug-in and no map entry is added. Each increment owes the
     ``empty`` removal run for host source.

.. dec:: invariant turns the switch on in increment 2 and proves its main checkout stays clean
   :id: DEC_ADR_036_D9
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_MANIFEST_FILE, COMP_CMD_ITEMS

   *Design reading*, following :need:`DEC_ADR_035_D13`.

   - Increment 2 sets ``items.commit_on_write: true`` in invariant's
     ``.claude/invariant.yaml``, in a reviewed session. Once it is merged,
     the proof is run in the main checkout and recorded in the increment's
     as-built decision:

     - a real item write in the main checkout (an ``item set`` of a
       field on one open item and its ``--unset``, or a residue
       ``--add`` and ``--clear``) leaves ``git status --porcelain`` empty,
       and ``git log`` shows one ``Backlog:`` commit for each;
     - every entry, its status and its history read the same before and
       after (``item list`` and each ``item show``, compared), since nothing
       moved;
     - the sweep's own check before it runs does not refuse the tree for a
       tracked change (first written as ``sweep run --dry-run``, which runs
       the whole suite: :need:`DEC_ADR_036_I2`);
     - ``invariant docs build`` strict passes.

Increments
----------

Each is sized for one session, lands on its own, and edits its
architecture pages before its code (``docs.ahead_of_code``). Scoped test
runs only (:need:`DEC_ADR_010_D10`).

.. list-table::
   :header-rows: 1
   :widths: 5 40 20 35

   * - Inc
     - Builds
     - Plug-in, layer
     - Deliverable test (scoped)
   * - 1
     - ``domains/recordcommit`` (the protocol moved); the work-item domain's
       committer, guard and ``notes``; ``core/items.store_paths`` and
       ``commits_on_write``; ``core/git.commit_changed`` and
       ``core/stores.commit_paths`` calling it; ``items.commit_on_write`` and
       its refusals; the CLI's ``CheckoutCommitter``, the guard and the
       notes on stderr; the sweep's own commit kept; the backlog-curator
       and compliance-reviewer sources, agents re-rendered. Docs first:
       ``manifest.rst``, ``state_model.rst``, ``overview.rst``.
     - item (code in ``cli/main.py``: host); Entities and Use Cases
     - New ``tests/test_adr_036_backlog_commit.py``;
       ``tests/test_adr_035_queue_store.py``, ``tests/test_domains.py``,
       ``tests/test_sweep_domain.py``, ``tests/test_git.py``,
       ``tests/test_agent_rendering.py``. In a
       toy repository: each item write in the main checkout commits the
       items store alone with its message and leaves ``git status`` empty;
       another staged path stays staged and uncommitted; a worktree write
       commits nothing; the switch off commits nothing; a failing commit
       leaves the edit made and noted; the refusals at load; the sweep's
       filings stay uncommitted for its own commit. **Built**
       (:need:`DEC_ADR_036_I1`).
   * - 2
     - invariant turns the switch on and records the proof
       (:need:`DEC_ADR_036_D9`); this record's design readings brought to
       their as-built text. Built with :need:`DEC_ADR_046`'s increment 2; the
       proof is owed (:need:`DEC_ADR_036_I2`).
     - none (configuration); host for any source line touched
     - D9's proof: a real item write leaves the main checkout clean, the
       entries read the same, the sweep's check does not refuse the tree,
       ``invariant docs build`` strict passes.

Consequences
------------

- With the switch on, the main checkout carries no backlog writes between
  landings, and the nightly sweep is no longer refused by the backlog.
- ``Backlog:`` commits come from the item commands themselves, one per
  write, in place of the curator's and the user's hand commits; the
  history is finer-grained.
- Sessions rebase over more base-branch commits. That is today's shape,
  since the hand commits were already on the base branch.
- Nothing moves, so the docs build, the traceability gates, every clone
  and CI keep the backlog exactly as before.
- A project that does not set the key behaves exactly as before.

As built
--------

.. dec:: ADR-036 increment 1 as built: the shared committer seam, the work-item domain's commit under the items lock, items.commit_on_write and its refusals
   :id: DEC_ADR_036_I1
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_DOMAINS_WORKITEM, COMP_DOMAINS_RECORDCOMMIT, COMP_DOMAINS_QUEUE, COMP_CORE_ITEMS, COMP_CORE_GIT, COMP_CORE_STORES, COMP_CORE_MANIFEST, COMP_CMD_ITEMS, COMP_DATA_AGENTS

   The build settles what D2 to D6 left open for this increment. Every
   item below is a *design reading* or a recorded fact; none changes the
   ruling.

   - **The seam.** ``domains/recordcommit`` holds ``RecordCommitter`` and
     ``NoCommit``, moved unchanged from ``domains/queue``, which imports
     them from there, so ``domains.queue.NoCommit`` is the same object.
   - **The domain.** ``WorkItemDomain(manifest, committer=None,
     guard=None)``. One private step, ``_persist(write, verb, id, tail)``,
     makes every write: under ``guard()`` it runs the save, then hands
     ``backend.store_paths()`` and ``Backlog: <verb> <id>[ <state>]`` to the
     committer. A reason, or an exception the committer raises, becomes
     "backlog not committed: <reason>" on ``notes``. With nothing injected
     the guard is ``contextlib.nullcontext`` and the committer ``NoCommit``.
   - **The backends.** ``store_paths()`` joined the ``Backend`` protocol:
     the open store's path for every file-backed store (the markdown
     backend's directory included), and ``[]`` for the ``none`` backend. The
     closed store is never named, since no write reaches it.
   - **The decision.** ``core/items.commits_on_write(manifest)``: the key is
     ``True`` (checked with ``is``), the backend is not ``none``, and
     ``core/git.in_linked_worktree`` of the root answers ``False``. A root
     git cannot place (``None``) commits nothing.
   - **The writer.** ``core/git.commit_changed(cwd, paths, message)``:
     ``changed_under`` and then ``commit_only``, answering ``None`` or why
     not. ``core/stores.commit_paths`` keeps its refusal of a path outside
     the store and then calls it, so its behaviour is unchanged.
   - **The composition.** ``cli/main._items_of(manifest, store)`` is what
     ``Context.items`` answers. Where ``commits_on_write`` holds, it injects
     ``CheckoutCommitter(manifest.root)`` (paths made relative to the root,
     one outside it refused as a value) and ``store.lock("items.lock")``,
     which is ``locks/items.lock`` in the state root. Every item command
     prints the domain's ``notes`` on stderr with its link-check warnings,
     ``residue --clear`` included, and exits as the write did.
   - **The switch.** ``items.commit_on_write`` defaults to ``False`` in
     ``DEFAULTS``. ``Manifest._validate_items_commit`` runs after the
     records check and refuses a value that is not a boolean, ``true`` with
     ``records.backlog: store``, and ``true`` with ``items.exempt: false``,
     each message naming both keys and ADR-036 D3.
   - **The sweep** is unchanged: it builds ``WorkItemDomain(manifest)``
     with nothing injected, so its filings stay for its one ``Sweep:``
     commit whatever the switch says (:need:`DEC_ADR_036_D5`).
   - **The agents.** The backlog-curator source says to commit only what
     an item command left dirty under the store when the switch is on. The
     compliance-reviewer's sync step says the backlog is never one of its
     paths. Both were re-rendered with ``invariant agents install``, and
     ``tests/test_agent_rendering.py`` pins the two rewrites
     (``ADR_036_I1``).
   - **Plug-in.** None added (:need:`DEC_ADR_036_D8`). The change owes the
     ``empty`` removal run for host source.

.. dec:: ADR-036 increment 2 as built: invariant's own switch is on; the proof is run in its main checkout once this is merged
   :id: DEC_ADR_036_I2
   :status: accepted
   :part_of: DEC_ADR_036
   :affects: COMP_MANIFEST_FILE, COMP_CMD_ITEMS

   Built in :need:`DEC_ADR_046`'s increment 2 (:need:`DEC_ADR_046_D12`). *Design reading.*

   - **The switch** is ``items.commit_on_write: true`` in ``.claude/invariant.yaml``. In a
     session's worktree it changes nothing (:need:`DEC_ADR_036_D3`).
   - **The proof is owed.** It needs the main checkout with the switch merged, which no
     session's worktree is. Whoever lands the increment runs it after the merge and before the
     session is torn down. This page may only be changed in a session, so the four results are
     not written here: they are kept as the closing evidence of :need:`IDEA_081`, which can be
     closed then and stays open until then.
   - **The write it uses** is a residue added to one open item and cleared again. An ``item set``
     and its ``--unset`` would leave two rows in the item's history, and the entries would no
     longer read the same.
   - **The sweep is asked, not run.** ``sweep run --dry-run`` runs the whole suite and only
     files nothing. What the proof needs is the check the sweep makes before it runs.
