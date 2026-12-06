.. _adr-035:

ADR-035 — An in-repo project may keep its queue in a data store, with the plan page beside it
=============================================================================================

.. dec:: An in-repo project may keep its queue in a data store, with the plan page beside it
   :id: DEC_ADR_035
   :status: accepted
   :amends: DEC_ADR_020_D3, DEC_ADR_014_D2, DEC_ADR_014_D12, DEC_ADR_032_D11, DEC_ADR_032_I6
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CORE_STORES, COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CMD_QUEUE, COMP_CMD_SESSION, COMP_CMD_SETUP, COMP_CORE_RULES, COMP_DATA_AGENTS

   - **Status:** Accepted (ruling: user, 2026-11-27). Rulings 1 to 6 are
     the user's, all of 2026-11-27: 1 and 2 given with the task (the route
     and the plan page's home), 3 to 5 the answers to the three questions
     this record first left open (Questions, below: all resolved), and 6
     the acceptance. Each ruling is recorded as an accepted decision need
     (:need:`DEC_ADR_035_D1`, :need:`DEC_ADR_035_D2`,
     :need:`DEC_ADR_035_D16` to :need:`DEC_ADR_035_D19`). The design
     readings, each marked as such, were accepted with the record (ruling
     :ref:`6 <adr-035-ruling-6>`). No question is open.
   - **Date:** 2026-11-27
   - **Backlog:** IDEA_080 (the reverse move) and IDEA_081 (the backlog's move); the work is queue entry Q149 (a free label).
     Related: :need:`IDEA_053` (``store migrate --records`` within a store
     project, which this record does not build), :need:`IDEA_040` (the
     store umbrella), :need:`IDEA_078` (only the user pauses the queue).
     Two follow-up ideas are to be filed by the user's direction: moving the
     queue back into the repository (ruling :ref:`4 <adr-035-ruling-4>`)
     and moving the backlog into the data store (ruling
     :ref:`5 <adr-035-ruling-5>`).
   - **Supersedes:** nothing. Amends ADR-020's one-home rule
     (:need:`DEC_ADR_020_D3`: an in-repo project may keep its *data*
     records, the queue first, in a store, while the configuration and
     every policy record stay in the repository) and its ``--records``
     paragraph; ADR-014's lookup (:need:`DEC_ADR_014_D2`: an in-repo
     project does a store lookup when its manifest names a data store) and
     its migration (:need:`DEC_ADR_014_D12`: ``--to store --records queue``
     for an in-repo project); ADR-032's plan page
     (:need:`DEC_ADR_032_D11`, :need:`DEC_ADR_032_I6`: the page lives beside
     the queue in a data store, with the docs in the repository). Builds on
     ADR-027's queue record (:need:`DEC_ADR_027_D2`,
     :need:`DEC_ADR_027_D10`, :need:`DEC_ADR_027_D18`,
     :need:`DEC_ADR_027_D22`) and ADR-014's data records
     (:need:`DEC_ADR_014_D10`). Independent of ADR-034
     (:need:`DEC_ADR_034`): the key this record adds sits in the project's
     own level wherever that file lives, and the data store is found
     through the user level, never through the pointer ADR-034 moves.

Context
-------

The queue (ADR-027) is a committed record. In a project that keeps its
records in its repository, ``records.queue`` follows ``records.backlog``
to ``repo``, and the queue is read and written in the **main checkout**
whatever worktree the command runs in (:need:`DEC_ADR_027_D10`). Every
write renders the plan page beside it (:need:`DEC_ADR_032_I6`). The
oracle's chain step writes the queue through the CLI's ``ChainHands``
(:need:`DEC_ADR_027_D18`) about once a minute while it mirrors the
backlog, starts, marks and fails entries, and the compliance-reviewer's
memory/config sync commits ``paths.queue`` and the page as ``Queue:``
commits on the base branch when a session lands (:need:`DEC_ADR_027_D22`).

Between landings, the main checkout therefore carries tracked changes to
``docs/queue.json`` and ``docs/plan.rst`` almost all the time. ``invariant
sweep run``, the whole-suite run on a cadence (ADR-010), is refused "with
a tracked change", so the queue's own writes keep the sweep from running
on invariant's main checkout.

What the code allows today, read at ``f1976e2``:

- ``records.queue: store`` is a valid value (``core/manifest``,
  ``RECORD_LOCATIONS``), but only for a project that has a store. An
  in-repo manifest does no store lookup (``Manifest.locate`` answers at
  ``.claude/invariant.yaml`` before any store is asked, ADR-014 D2), so
  any ``store`` record in it is refused at load: "this project has no
  store" (``Manifest._validate_records``). ADR-020 D3 states the rule: the
  configuration lives in the repository only while every record does.
- ``store migrate --to store`` moves the configuration and every data and
  policy record together; its record list (``core/storemigrate.PATH_RECORDS``)
  does not include the queue, so the queue file is not moved at all
  (manifest.rst, "Records and their locations"). ``--records`` is refused
  in both directions as "in no increment yet" (``cli/migrate.refuse_records``).
- ``core/queue.plan_page`` returns no page when ``records.docs`` and
  ``records.queue`` name different homes, because nothing would commit a
  page written into the other tree (:need:`DEC_ADR_032_I6`).
- invariant has no store: ``invariant store status`` says "not linked",
  and no store exists on this machine.
- ``Manifest.store`` (a ``StoreLink``) means "this project's configuration
  lives in a store": about eighty readers across ``core``, ``domains`` and
  ``cli`` branch on it (the docs lock, the landing's store leg, the sync,
  ``store migrate``'s refusals, the questionnaire). ``Manifest.store_root``
  is the root ``store`` records are joined onto; its readers each ask a
  record's location first.
- A store record's data paths are written in the store's main checkout and
  are outside every session's isolation (:need:`DEC_ADR_014_D10`); the docs
  lock never governs them (``core/doclock.DATA_RECORDS``, ADR-014 ruling
  20). Nothing commits a data record written into a store today.

Rulings
-------

The user's rulings of 2026-11-27, in the user's words as relayed with
the task:

.. _adr-035-ruling-1:

**Ruling 1 — route: a queue-only store.** A new ADR amends ADR-020 D3 so
an in-repo project may keep data records (the queue first) in a store while
its configuration, docs and backlog stay in the repository. Build ``store
migrate --records queue`` (or the narrowest equivalent), create a store for
invariant, and move the queue with its ids, states, next counter and
unknown keys preserved. Docs and backlog stay in the repo.

.. _adr-035-ruling-2:

**Ruling 2 — plan page: rendered in the store beside the queue** (amending
ADR-032's "same home" rule); the repository copy ``docs/plan.rst`` is
removed. Main stays clean; the page leaves the repo's Sphinx build.

The user's answers to this record's three open questions, and its
acceptance, the same day:

.. _adr-035-ruling-3:

**Ruling 3 — no remote.** The store gets no remote. Nothing is pushed;
the queue lives on one machine (D11 as drafted).

.. _adr-035-ruling-4:

**Ruling 4 — the reverse move is not built now.** ``store migrate --to
repo --records queue`` stays refused. A follow-up idea is filed for it.

.. _adr-035-ruling-5:

**Ruling 5 — the queue only.** ADR-035 stays queue-only. A follow-up idea
for moving the backlog into the data store is filed.

.. _adr-035-ruling-6:

**Ruling 6 — accepted.** ADR-035 is Accepted, every decision in it with
it.

Decisions
---------

Every decision below is accepted. D1, D2 and D16 to D19 record the
rulings; every other decision is a *design reading*, marked as such and
accepted with the record (ruling :ref:`6 <adr-035-ruling-6>`).

.. dec:: Ruling 1: an in-repo project may keep its queue in a store; configuration, docs and backlog stay in the repository
   :id: DEC_ADR_035_D1
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_020_D3
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE

   Ruling :ref:`1 <adr-035-ruling-1>`, the user's (2026-11-27).

   - ADR-020 D3's "the configuration lives in the repository only while
     every record does" now reads: while every **policy** record does
     (``docs``, ``guidelines``), and every data record but those an in-repo
     project may keep in a **data store** (:need:`DEC_ADR_035_D4`). The
     configuration still has one home.
   - ``store migrate`` gains the narrowest route that moves one data record
     of an in-repo project into a store, the queue, with its history and
     every byte of the record: ids, states, ``next``, ``mirrored`` and keys
     this build does not know (:need:`DEC_ADR_035_D10`).
   - invariant gets a store and moves its queue there
     (:need:`DEC_ADR_035_D13`). Its docs and backlog stay in the repository.

.. dec:: Ruling 2: the plan page is rendered in the store beside the queue, and leaves the repository's Sphinx build
   :id: DEC_ADR_035_D2
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_032_D11, DEC_ADR_032_I6
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_RULES

   Ruling :ref:`2 <adr-035-ruling-2>`, the user's (2026-11-27).

   - ADR-032's "the page lives only where ``records.docs`` and
     ``records.queue`` name the same home" gains one case: with the queue in
     a data store, the page is written beside the queue in that store
     (:need:`DEC_ADR_035_D8`).
   - The repository's copy, ``docs/plan.rst`` for invariant, is removed, and
     the docs project no longer builds it.

.. dec:: Owners: core/manifest says which records a data store may hold; core/stores finds it; domains/queue writes and commits through an injected seam
   :id: DEC_ADR_035_D3
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_MANIFEST, COMP_CORE_STORES, COMP_CORE_STOREMIGRATE, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CLI_MIGRATE, COMP_CMD_QUEUE

   *Design reading.* Each behaviour the change needs has an owner already;
   only one seam is new.

   - **``core/manifest``** (Entities) owns which records an in-repo project
     may place in a data store (``DATA_STORE_RECORDS``, a table:
     :need:`DEC_ADR_035_D4`), the lookup of that store at load, and the
     new attribute ``Manifest.data_store`` (a ``StoreLink``). It sets
     ``store_root`` from it, so the existing record-path join
     (``store_record_paths``) and every ``store_root`` reader, each of which
     asks the record's location first, work unchanged. ``Manifest.store``
     keeps its meaning, "the configuration lives in a store", and stays
     ``None`` for an in-repo project: none of its readers changes.
   - **``core/stores``** (Entities) owns finding a store by identity
     (``find_store``, unchanged), creating one (``init_store``, which gains
     the data-store body: no ``project`` block) and the one new write,
     ``commit_paths(root, paths, message)``: stage exactly ``paths`` with a
     pathspec and commit them in the store's main checkout, through
     ``core/git``.
   - **``core/queue``** (Entities) keeps the format, the path and the page;
     ``plan_page`` gains the data-store case (:need:`DEC_ADR_035_D8`).
   - **``domains/queue``** (Use Cases) keeps every edit. It gains two
     things: it resolves the queue's path under the queue's lock
     (:need:`DEC_ADR_035_D7`), and after each write and render it hands the
     written paths to an injected **record committer**
     (:need:`DEC_ADR_035_D6`). The protocol is the domain's own;
     ``QueueDomain`` never imports ``core/stores``' writer by name.
   - **``core/storemigrate``** (Entities) plans the queue's move and its
     refusals, as it plans the full move; **``cli/migrate``** (Frameworks &
     Drivers) sequences it, its session and its landing
     (:need:`DEC_ADR_035_D10`).
   - **The CLI** composes: where it builds ``QueueDomain`` (the queue
     commands, ``ChainHands``, the landing's re-render) it injects the
     store committer when the queue is in a data store, and the no-op one
     otherwise.

   **Arrows**, each inward or within a layer: ``domains/queue`` →
   its own ``RecordCommitter`` protocol (same module); ``cli`` →
   ``core/stores.commit_paths`` (Frameworks & Drivers → Entities), wrapped
   as the committer it injects; ``core/stores`` → ``core/git`` (same
   layer); ``core/manifest`` → ``core/stores`` (same layer, an arrow that
   exists). No arrow into the oracle or the hosts is added; the oracle
   still reads the queue and writes nothing (:need:`DEC_ADR_027_D9`).

   **SOLID.**

   - *Single responsibility:* ``core/manifest`` answers where a record
     lives, ``core/stores`` how a store is found, created and committed,
     ``domains/queue`` what an edit does; the committer only commits.
   - *Open/closed:* another data record joins a data store as one row of
     ``DATA_STORE_RECORDS`` plus its own decision, with no branch in a
     reader; a committer for another backend is another implementation of
     the protocol.
   - *Liskov substitution:* the no-op and the store committer share one
     contract (take the written paths and a message; never raise into the
     edit; answer a note when they could not commit), and the domain never
     asks which it holds.
   - *Interface segregation:* the protocol has one operation, shaped by its
     one caller.
   - *Dependency inversion:* the domain owns the protocol; the git detail
     implements it in ``core/stores`` and is injected by the CLI, the
     composition root.

   **Patterns.** The record committer is a Strategy
   (``patterns.rst#gof.strategy``) injected by the composition root
   (``patterns.rst#enterprise.dependency-injection``); the no-op committer
   is a Null Object (``patterns.rst#domain.null-object``).
   ``Manifest.data_store`` is a value the manifest already holds the
   shape of (``StoreLink``); no other abstraction is added.

.. dec:: Which records: the queue only, as a table open for later rows; policy records never
   :id: DEC_ADR_035_D4
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_020_D3
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE

   *Design reading*, ruling :ref:`1 <adr-035-ruling-1>` ("the queue first").

   - ``DATA_STORE_RECORDS`` in ``core/manifest`` holds ``queue`` alone. An
     in-repo manifest setting ``records.<record>: store`` for any record
     outside it is refused at load, as today, the message naming the table,
     this record, and ``store migrate --to store`` as the route that moves
     everything.
   - **Policy records never** (``docs``, ``guidelines``): they are
     configuration, reviewed with the code on the session branch, and the
     docs lock exists for them (ADR-014 D5). A data store has no docs lock
     (:need:`DEC_ADR_035_D9`).
   - **Another data record later** (``backlog``, ``memory``, ``reports``,
     ``sweeps``) is one row and its own decision: each has rules of its own
     (``items.exempt`` for the backlog, the memory check, the sweep record's
     ``git commit --only`` from the main checkout) that this record does not
     settle. Ruling :ref:`5 <adr-035-ruling-5>` keeps this record to the
     queue; moving the backlog is a follow-up idea
     (:need:`DEC_ADR_035_D18`).

.. dec:: The data store is named by the in-repo manifest's records block and found through the user level by identity; its levels are not layered
   :id: DEC_ADR_035_D5
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_014_D2
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CORE_STORES, COMP_CMD_SETUP

   *Design reading.*

   - **The key** is ``records.queue: store`` in the project's own level, the
     in-repo manifest, committed and reviewed like any record location
     (ADR-014 D1). Every clone reads the same answer.
   - **The store** is found through ADR-014 D2's second level: the user
     level's ``repos.<identity>.store``, which ``store link`` and ``store
     migrate`` write, keyed on the repository's identity (ADR-014 D4). An
     absolute path to a store never enters the committed manifest (it
     would carry one machine's home directory, and the privacy screen
     flags it). The repository pointer is not read for an in-repo project,
     as today: ``locate`` answers at the in-repo manifest.
   - **The lookup runs only when it is owed.** ``Manifest._in_repo`` asks
     ``find_store`` only when the loaded records name ``store`` for a
     record in ``DATA_STORE_RECORDS``; an in-repo project that names none
     resolves byte for byte as before (ADR-020 D2).
   - **The guard holds.** The store must list the identity under
     ``store.repos`` (ADR-014 D2), so a wrong link cannot make one
     project's queue another's.
   - **No configuration comes from it.** A data store contributes no level
     (D3's 5b is not layered): the project's policy stays in the
     repository (ruling 1). The repository's block in the store must be
     empty, ``{}``; a key there is refused at load, naming it, since it
     would load and do nothing. The store's top level is the store's own:
     ``privacy`` (the store's screen, ADR-014 D8) is read from it as for
     any store; ``project`` and every other key there are not read for an
     in-repo project. ``config show`` labels ``records.queue`` with the
     repository level that set it and prints the data store's path on its
     own line.
   - **``doctor``** gains a ``data store`` row: the store found (or not),
     the identity it lists, its hooks installed, and whether its queue
     paths are clean (:need:`DEC_ADR_035_D6`).

.. dec:: Each queue write is committed in the data store's main checkout, under the queue's lock; nothing is committed on the repository's base branch
   :id: DEC_ADR_035_D6
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_027_D22
   :affects: COMP_DOMAINS_QUEUE, COMP_CORE_STORES, COMP_CMD_QUEUE, COMP_DATA_AGENTS

   *Design reading.* Two routes were weighed: leave the store's copy
   dirty for the reviewer's sync to commit at the next landing (today's
   shape, moved), or commit each write where it is made. The second is
   taken: a data store has no session leg, no docs lock and no other
   writer, so the queue's lock already serialises every commit; the
   store's commit hooks screen each one (ADR-014 D8); and no state between
   landings is left for a later agent to reconcile.

   - **What is committed.** After each ``domains/queue`` write and its page
     render, still under ``locks/queue.lock``, the store committer stages
     exactly the queue file and the page (a pathspec, never ``-A``) and
     commits them in the store's main checkout. Every chain write
     (``ChainHands``: ``begin``, ``mark``, ``fail``, ``mirror``,
     ``reproduced``) goes through the same domain, so it is committed the
     same way; ``ChainHands`` itself does not change
     (:need:`DEC_ADR_027_D18`).
   - **The message** is ``Queue: <verb> <entry id>[, <entry id>...]``
     (``add Q212``, ``mark Q149 done``, ``mirror Q213, Q214``), one line,
     with no clock time, no path and no brief text, since the commit may be
     pushed later. The git author is the store's configured identity.
   - **Never fails the edit.** The record is already written when the
     commit runs. A commit that fails (a hook's privacy finding, git
     refusing) leaves the paths uncommitted, is kept on the domain's
     ``notes`` and printed on stderr, as a page refusal is
     (:need:`DEC_ADR_032_I6`); the next write's commit takes the paths
     again, so nothing is lost. ``doctor``'s ``data store`` row names
     uncommitted queue paths. ``--no-verify`` is never passed.
   - **Nothing on the base branch.** With ``records.queue: store``, the
     main checkout's ``paths.queue`` is not the queue: the reviewer's
     memory/config sync, which commits ``paths.queue`` and the page only
     under ``records.queue: repo`` (:need:`DEC_ADR_027_D22`), finds
     nothing, and no ``Queue:`` commit is made on the base branch. The
     compliance-reviewer source gains one sentence saying so, and the
     agents are re-rendered.
   - **A home store is unchanged.** A project whose configuration lives in
     a store keeps today's behaviour for its queue: the committer is the
     no-op one, because a store holding docs carries the docs lock's spans,
     which a commit on its main line mid-span would enter. Extending
     commit-at-write to home stores is a later decision of its own.

.. dec:: Paths: the data store's queue resolves from any worktree, and the domain resolves it under the lock
   :id: DEC_ADR_035_D7
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_ORACLE_CHAINVIEW

   *Design reading.*

   - ``core/queue.queue_path`` keeps its shape: a ``store`` record's path
     is already joined onto the store root, an absolute path, returned as
     is; the store root comes from the user level, which every worktree of
     the clone reads alike. ``paths.queue`` keeps its spelling,
     ``docs/queue.json``, now store-relative (ADR-014 D1), since the move
     carries the file to the same relative path (:need:`DEC_ADR_035_D10`).
   - ``domains/queue`` resolves the path **after** it takes the queue's
     lock, not before: ``core/queue.editing`` takes a resolver rather than
     a path. A writer that was waiting on the lock while the queue changed
     home writes to the new home. The lock stays in the state root, the
     git common directory, which every worktree and the oracle share.
   - **The oracle** reads through ``Manifest.locate`` and ``queue_path`` as
     it does (``oracle/chain``, ``oracle/chainview``), so it follows the
     move with no change of its own.

.. dec:: The plan page in a data store: beside the queue file, its linked items plain text, read by docs.plan_current there
   :id: DEC_ADR_035_D8
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_032_I6
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_RULES, COMP_CMD_QUEUE

   Ruling :ref:`2 <adr-035-ruling-2>`; the rest is a *design reading*.

   - **Where.** ``core/queue.plan_page`` answers, for a queue in a data
     store, ``plan.rst`` in the queue file's own directory
     (``docs/plan.rst`` in invariant's store, beside ``docs/queue.json``).
     It belongs to no docs project, so ``docs.format`` and the docs
     project's source directory are not asked. The existing cases are
     unchanged: both records in the repository, or both in a home store,
     give the docs project's page; a queue in the repository with the docs
     in a store still gives none, with its reason.
   - **Its links.** The page is built by no Sphinx project, so it is
     rendered with an empty set of needs: every linked item is plain text,
     the existing fallback (:need:`DEC_ADR_032_I6`), and nothing in it can
     fail a build. The ids are still checked where they enter: ``queue
     add`` and ``queue link`` refuse a work-item ref or a ``serves`` that
     names no open item (:need:`DEC_ADR_027_D10`). No second validation is
     added.
   - **Its format** stays rST under the managed marker and the queue's
     digest, the same renderer, so one function writes both kinds of page.
   - **``docs.plan_current``** reads the page where ``plan_page`` says, and
     judges it as today (marker, hand edit, the digest it names), at
     ``warn``; the ``plan page`` row of ``doctor`` follows.
   - **The repository's page** leaves the docs project: the repository leg
     of the move deletes it and removes ``plan`` from the docs index's
     toctree where the index carries the starter's line; an index the
     project wrote otherwise is named for the user to edit
     (:need:`DEC_ADR_035_D10`). The docs project's own pages keep every
     ``:need:`` they had; none links into the page.

.. dec:: No docs lock on a data store; its privacy screen is the store's own, and an imported history is screened at a push
   :id: DEC_ADR_035_D9
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_STORES, COMP_CORE_RULES, COMP_CMD_SETUP

   *Design reading.*

   - **No docs lock.** A data store holds no docs record, and data records
     are outside the lock (ADR-014 ruling 20); ``core/doclock.store_of``
     keeps answering from ``Manifest.store``, which is ``None`` for an
     in-repo project, so no session takes a unit and
     ``store.docs_lock_released`` stays N/A.
   - **Isolation.** The data store's queue paths lie under none of the
     project's checkouts, so the isolation rules do not hold them
     (manifest.rst, "Declared stores are writable stores"); the store is a
     declared store for its data paths only.
   - **What is screened.** The ``ref`` and ``brief`` are vetted at ``queue
     add`` with the repository's patterns, as today; the page's text is
     privacy-scanned before it is written (:need:`DEC_ADR_032_I6`). The
     store migrate command installs the store's ``pre-commit`` and
     ``commit-msg`` hooks when it creates the store, as ``store migrate
     --to store`` does, so each commit of :need:`DEC_ADR_035_D6` is
     screened with the store's own ``privacy`` block (scope ``all``,
     ADR-014 D8).
   - **The imported history** (``git fast-import``) runs no commit hook;
     ADR-014 D8's push scan reads every unpublished commit before a first
     push. With no remote (:need:`DEC_ADR_035_D11`) nothing is pushed.
     ``privacy.store.scan: false`` is not written.

.. dec:: store migrate --to store --records queue: the store first, the repository leg reviewed, the queue carried at the merge under the queue's lock
   :id: DEC_ADR_035_D10
   :status: accepted
   :part_of: DEC_ADR_035
   :amends: DEC_ADR_014_D12, DEC_ADR_020_D3
   :affects: COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE, COMP_CMD_SETUP, COMP_CMD_SESSION, COMP_CORE_QUEUE

   Ruling :ref:`1 <adr-035-ruling-1>`; the sequence is a *design reading*.

   ::

      invariant store migrate --to store --records queue [--store <path>] [--dry-run]

   - **Accepted** only in an in-repo project's main checkout, at its top
     level, and only for records in ``DATA_STORE_RECORDS``. ``--to repo
     --records`` stays refused (ruling :ref:`4 <adr-035-ruling-4>`,
     :need:`DEC_ADR_035_D17`), and ``--records`` in a store
     project stays refused, naming :need:`IDEA_053`.
   - **Planned before anything is written** (``core/storemigrate``, a
     ``QueueToStorePlan`` beside ``ToStorePlan``), each refusal named, exit
     2, nothing written: not in-repo; a record outside the table; the
     project's own level not committed, or with uncommitted changes (the
     repository leg edits it); the target store listing this identity with
     a non-empty block, or as a home; the identity linked to another store;
     the store behind or diverged from a remote (ADR-014 D7); a queue file
     absent; and an existing ``plan.rst`` in the store without the marker.
     The queue's **working** changes in the main checkout are not refused:
     they are the chain's, and they are carried (below).
   - **The store leg first** (ADR-014 ruling 8), written at once: the
     store created at ``--store`` or the default path
     (:need:`DEC_ADR_035_D11`) with a body of ``version`` and
     ``store.repos.<identity>: {}``, its hooks installed, its
     ``invariant.yaml`` committed, and the user level linked. Nothing reads
     the store yet: the main checkout's manifest still says ``repo``.
   - **The repository leg**, a commit on a chore-lane session the command
     starts parked and isolated, as ``store migrate`` does: the project's
     own level sets ``records.queue: store``; the queue file and the page
     are deleted; the docs index loses ``plan``
     (:need:`DEC_ADR_035_D8`). It lands through review like any change.
     The chain keeps writing the main checkout's queue meanwhile: nothing
     pauses (only the user pauses the queue, :need:`IDEA_078`).
   - **The carry, at the merge.** ``session merge`` for the move's session
     (named by the migrate marker and the session record's ``migrate``)
     takes ``locks/queue.lock`` before the fast-forward and, holding it:

     1. carries the history of the queue file and the page from the main
        checkout's ``HEAD`` into the store (``core/storemigrate.transfer``,
        same relative paths, the original commits);
     2. writes the main checkout's working bytes of both files over the
        store's copies when they differ, and commits them in the store
        (``Queue: carried over at the move``);
     3. checks ``queue_digest`` of the store's queue against the main
        checkout's working queue, and that every entry's id and state, the
        ``next`` counter, ``mirrored`` and every unknown key are equal;
     4. discards the main checkout's working changes to the two files,
        which the store now holds, so the fast-forward that deletes them
        is not refused;
     5. fast-forwards, as every merge does; the manifest now names the
        store;
     6. releases the lock. A writer that waited resolves the new home
        (:need:`DEC_ADR_035_D7`). The landing's page render then runs in
        the store and is committed there.

     A failure in steps 1 to 4 moves the store's branch back to the commit
     it had before step 1 (no one else writes it: the lock is held),
     restores nothing in the main checkout (step 4 had not run, or ran
     last), refuses the merge naming the step, and leaves the session to
     ``session merge`` again. A failure at step 5 is any merge's, and the
     store's carried copy is harmless: nothing reads it until the manifest
     names the store, and the next attempt carries again from step 1 over
     an already-equal copy.
   - **Rebases.** The move's branch deletes two files the base branch's
     ``Queue:`` commits may change. A rebase that meets a modify/delete on
     either keeps the deletion: the merge carries the base branch's
     content anyway. The reviewer's brief for the move's session says so.
   - **Re-runnable and reversible in part.** A second run in a project
     whose queue is already in a data store says so and exits 0. Moving the
     queue back is not built (ruling :ref:`4 <adr-035-ruling-4>`): a
     follow-up idea carries it.

.. dec:: invariant's store: the default path, no remote, nothing pushed
   :id: DEC_ADR_035_D11
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_STORES, COMP_CMD_SETUP

   Ruling :ref:`3 <adr-035-ruling-3>` (:need:`DEC_ADR_035_D16`) settles
   the remote; the path is a *design reading*.

   - **Where.** ``store migrate`` creates the store at ADR-014 D2's
     default, ``<invariant home>/stores/<name>`` (``$INVARIANT_HOME``
     moves it), named by the user level's ``store_naming`` (``repo`` by
     default: the repository's name, with ADR-014 D2's collision rule).
     ``--store`` picks another path.
   - **No remote, nothing pushed** (ruling 3). The store is created with no remote;
     ``sync.push_after_landing`` is not set; ``store push`` has nothing to
     push to. ``session start``'s pull at start has no remote to fetch and
     says nothing.
   - **The consequence, said loudly** by the command's output and by
     ``doctor``'s ``data store`` row: the queue now lives on one machine.
     Another clone, on another machine or in CI, reads
     ``records.queue: store`` and finds no store (:need:`DEC_ADR_035_D12`);
     before the move, the queue rode with the repository's pushes.

.. dec:: A clone with no data store loads; only the queue's readers refuse, naming how to link it
   :id: DEC_ADR_035_D12
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_MANIFEST, COMP_DOMAINS_QUEUE, COMP_CORE_RULES, COMP_CMD_SETUP, COMP_ORACLE_CHAINVIEW

   *Design reading.* Today a ``store`` record with no store refuses the
   whole configuration at load. For a data record that would stop every
   command in every clone without the store, CI and the test suite's own
   reads of the repository included, over a record most commands never
   read.

   - **The manifest loads.** When the in-repo manifest names a data store
     and the lookup finds none (no link), or the link names a folder that
     is absent, ``Manifest.data_store`` is ``None`` and
     ``Manifest.unavailable_records`` names ``queue`` with the reason and
     the command to run (``invariant store link <path>``, or ``store clone
     <remote>`` once a remote exists).
   - **The readers refuse**, loudly and never silently: every ``queue``
     command exits 2 naming the reason; ``ChainHands`` refuses, which the
     chain step treats as a refusal today (:need:`DEC_ADR_027_D18`); the
     oracle's chain view shows "queue not on this machine"; ``docs.plan_current``
     is N/A naming why; ``doctor``'s ``data store`` row warns. Nothing
     falls back to the repository's ``paths.queue``.
   - **A store that is found but does not list the identity** is still a
     refusal at load (ADR-014 D2's guard): that is a wrong link, not a
     missing store.

.. dec:: invariant moves its own queue in the last increment, and proves the main checkout stays clean
   :id: DEC_ADR_035_D13
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_MANIFEST_FILE, COMP_CMD_QUEUE

   Ruling :ref:`1 <adr-035-ruling-1>`; the proof is a *design reading*.

   - Run ``invariant store migrate --to store --records queue`` in
     invariant's main checkout; the reviewed repository leg sets
     ``records.queue: store`` in ``.claude/invariant.yaml`` (or
     ``.invariant/invariant.yaml`` if ADR-034 has landed by then), deletes
     ``docs/queue.json`` and ``docs/plan.rst``, and removes the Plan
     toctree from ``docs/index.rst``; the merge carries the queue.
   - **The proof**, recorded in the increment's as-built decision:

     - the store's queue and the main checkout's queue before the move have
       the same ``queue_digest``, and the same entries in the same order
       with the same ids and states, the same ``next`` and ``mirrored``;
     - ``git log -- docs/queue.json`` in the store shows the repository's
       original queue commits;
     - after a real queue write (the chain's next write, or a ``queue
       link`` and ``--clear`` pair on one queued entry, which burns no id),
       ``git status --porcelain`` in the main checkout is empty, and the
       store's log shows the write's commit;
     - ``invariant sweep run --dry-run`` is not refused for a tracked
       change made by the queue;
     - ``invariant docs build`` strict passes without the page.
   - The guide, ``README.md`` and the architecture pages that name
     ``docs/queue.json`` or ``docs/plan.rst`` as invariant's are brought
     level, and the "accepted, not built" notes this record adds are
     replaced by the as-built text.

.. dec:: Other managed projects: generic, nothing rolled out
   :id: DEC_ADR_035_D14
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CLI_MIGRATE, COMP_CORE_MANIFEST

   *Design reading.*

   - Every part of this record is generic and host-neutral: any in-repo
     project can run the command, on any host, and the design names no
     host, project or machine.
   - A project whose configuration lives in a store already keeps its queue
     there (``records.queue`` follows ``records.backlog``,
     :need:`DEC_ADR_027_D10`), and is unchanged
     (:need:`DEC_ADR_035_D6`).
   - No rollout is queued: no other project asked for the move. A project
     that wants it runs the command in its own session.

.. dec:: Each increment names its plug-in; the store and queue code is host until its group moves out
   :id: DEC_ADR_035_D15
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CMD_QUEUE, COMP_CMD_SETUP, COMP_CMD_SESSION

   ADR-033's rule (:need:`DEC_ADR_033_D8`, :need:`DEC_ADR_033_D25`),
   read as :need:`DEC_ADR_034_D12` reads it.

   - The ``queue``, ``store`` and ``session`` groups' code is still in
     ``cli/main.py`` (IDEA_072 and IDEA_073 move them), so it is host code
     and the composition root: an increment touching it names that plug-in
     and owes the ``empty`` removal run for host source.
   - ``core/manifest``, ``core/stores``, ``core/storemigrate``,
     ``core/queue`` and ``domains/queue`` are host (Entities and Use
     Cases): the oracle, the session domain and many commands read them, so
     no plug-in may own them. ``cli/migrate`` is host too.
   - No plug-in and no map entry is added.

.. dec:: Ruling 3: invariant's data store has no remote; nothing is pushed
   :id: DEC_ADR_035_D16
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_STORES, COMP_CMD_SETUP

   Ruling :ref:`3 <adr-035-ruling-3>`, the user's (2026-11-27). The store
   is created with no remote and nothing is pushed; the queue lives on one
   machine, as :need:`DEC_ADR_035_D11` draws it, and a clone elsewhere reads
   the queue as unavailable (:need:`DEC_ADR_035_D12`).

.. dec:: Ruling 4: the reverse move is not built now and stays refused
   :id: DEC_ADR_035_D17
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE

   Ruling :ref:`4 <adr-035-ruling-4>`, the user's (2026-11-27). ``store
   migrate --to repo --records queue`` is refused, naming this record and
   the follow-up idea filed for it (:need:`DEC_ADR_035_D10`).

.. dec:: Ruling 5: ADR-035 stays queue-only; the backlog's move is a follow-up idea
   :id: DEC_ADR_035_D18
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_MANIFEST

   Ruling :ref:`5 <adr-035-ruling-5>`, the user's (2026-11-27).
   ``DATA_STORE_RECORDS`` holds ``queue`` alone (:need:`DEC_ADR_035_D4`);
   moving the backlog into the data store is a follow-up idea, which adds
   its row and settles the backlog's own rules.

.. dec:: Ruling 6: ADR-035 is accepted, every decision in it with it
   :id: DEC_ADR_035_D19
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_MANIFEST, COMP_DOMAINS_QUEUE, COMP_CLI_MIGRATE

   Ruling :ref:`6 <adr-035-ruling-6>`, the user's (2026-11-27). The record
   and every decision in it are accepted, the design readings included.
   The increments below are sized for one session each, in order.

Increments
----------

Each is sized for one session, lands on its own, and edits its
architecture pages before its code (``docs.ahead_of_code``). Scoped test
runs only (:need:`DEC_ADR_010_D10`), each increment's selectors named
below; a held path (``tests/conftest.py``, ``pyproject.toml``,
``uv.lock``) touched owes the one full run. Accepted with the record
(ruling :ref:`6 <adr-035-ruling-6>`); they run in order.

.. list-table::
   :header-rows: 1
   :widths: 5 40 20 35

   * - Inc
     - Builds
     - Plug-in, layer
     - Deliverable test (scoped)
   * - 1
     - ``DATA_STORE_RECORDS`` (D4); ``Manifest._in_repo``'s data-store
       lookup through the user level, the guard, the empty block, no levels
       layered (D5); ``Manifest.data_store``, ``store_root`` set from it,
       ``Manifest.store`` unchanged; ``unavailable_records`` (D12);
       ``config show``'s line and ``doctor``'s ``data store`` row. Docs
       first: ``manifest.rst`` ("Records and their locations", "Finding the
       project"), ``overview.rst`` (``core/manifest``'s responsibility).
     - store, doctor, config (code in ``cli/main.py``: host); Entities
     - New ``tests/test_adr_035_data_store.py``; ``tests/test_manifest.py``,
       ``tests/test_adr_014_locate.py``, ``tests/test_adr_014_identity.py``,
       ``tests/test_adr_014_user_level.py``. An in-repo project naming no
       data store resolves as before; ``records.queue: store`` with a link
       joins ``paths.queue`` onto the store and leaves ``Manifest.store``
       ``None``; ``records.backlog: store`` in-repo is still refused; a
       non-empty block is refused; no link, or an absent folder, loads with
       ``queue`` unavailable; a store not listing the identity refuses. **Built**
       (:need:`DEC_ADR_035_I1`).
   * - 2
     - The record committer (D3, D6): ``core/stores.commit_paths``, the
       domain's protocol, the CLI injecting it; the path resolved under the
       lock (D7); ``plan_page``'s data-store case and the empty needs set
       (D8); the readers' refusals when unavailable (D12);
       ``docs.plan_current`` there. The compliance-reviewer source's one
       sentence, agents re-rendered. Docs first: ``cli.rst`` ("The queue"),
       ``overview.rst`` (``domains/queue``, ``core/queue``, ``core/stores``
       and the new arrow).
     - queue (code in ``cli/main.py``: host); Entities and Use Cases
     - New ``tests/test_adr_035_queue_store.py``;
       ``tests/test_adr_027_queue.py``, ``tests/test_adr_027_inc5.py``,
       ``tests/test_adr_031_inc3.py``, ``tests/test_adr_032_plan_page.py``,
       ``tests/test_rules.py -k plan_current``,
       ``tests/test_agent_rendering.py``. In a toy repository linked to a
       toy data store: ``queue add`` writes and commits the queue and the
       page in the store, with the message's shape, and leaves the
       repository's ``git status`` empty; a chain hand's write is committed
       the same way; a hook's refusal leaves the edit made and noted; a
       home store's queue is not committed; the page's linked item is plain
       text; unavailable, every queue command exits 2 naming the link.
       **Built** (:need:`DEC_ADR_035_I2`).
   * - 3
     - ``store migrate --to store --records queue``'s plan and refusals
       (D10), the store leg (D11: default path, data-store body, hooks, the
       link), the repository leg on its parked session (the key, the two
       deletions, the index line). ``--to repo --records`` and a store
       project's ``--records`` still refused. Docs first: ``cli.rst``
       (``store migrate``), ``manifest.rst``.
     - store (code in ``cli/main.py`` and ``cli/migrate.py``: host);
       Entities and Frameworks & Drivers
     - New ``tests/test_adr_035_migrate_queue.py``;
       ``tests/test_adr_014_migrate.py``,
       ``tests/test_adr_014_migrate_to_repo.py``. Each refusal names its
       reason and writes nothing; the store is created with no remote,
       lists the identity with ``{}``, carries hooks and a committed
       ``invariant.yaml``; the session's commit carries exactly the key,
       the deletions and the index line; until the merge, the main
       checkout still reads its own queue. **Built**
       (:need:`DEC_ADR_035_I3`).
   * - 4
     - The carry at the merge (D10 steps 1 to 6) under the queue's lock,
       the undo on failure, a waiting writer resolving the new home (D7).
       Docs first: ``state_model.rst`` (a queue move's landing),
       ``cli.rst`` (``session merge``).
     - session, store (host); Entities and Frameworks & Drivers
     - Extends ``tests/test_adr_035_migrate_queue.py``;
       ``tests/test_adr_020_*`` for the migrate marker's readers. In a toy
       repository whose main checkout holds committed and working queue
       changes: after the merge the store's queue has the same digest,
       ids, states, ``next``, ``mirrored`` and unknown keys; ``git log`` in
       the store shows the original commits; the main checkout's ``git
       status`` is empty; a failure at each of steps 1 to 4 leaves the
       store's branch where it was and the merge refused. **Built**
       (:need:`DEC_ADR_035_I4`).
   * - 5
     - invariant moves its own queue (D13): the command run here, the
       session reviewed and merged, the proof recorded; the guide,
       ``README.md`` and the architecture pages brought level; this
       record's "not built" notes replaced.
     - none (configuration and docs); host for any source line touched
     - D13's proof: digests and ids equal before and after; a real queue
       write leaves ``git status --porcelain`` of the main checkout empty;
       ``sweep run --dry-run`` is not refused by the queue;
       ``invariant docs build`` strict passes. **Built**
       (:need:`DEC_ADR_035_I5`).

Questions
---------

All three questions this record first left open were answered by the user
on 2026-11-27; none is open.

1. **A remote for the store** (D11, D12). Resolved by ruling
   :ref:`3 <adr-035-ruling-3>`: no remote, nothing pushed; the queue lives
   on one machine.
2. **Moving the queue back** (D10). Resolved by ruling
   :ref:`4 <adr-035-ruling-4>`: ``--to repo --records queue`` is not built
   now and stays refused; a follow-up idea carries it.
3. **The backlog next** (D4). Resolved by ruling
   :ref:`5 <adr-035-ruling-5>`: this record stays queue-only; a follow-up
   idea carries the backlog's move.

Consequences
------------

- invariant's main checkout carries no queue writes: the chain's writes,
  a session's ``queue add`` and the landing's page render all commit in the
  store, so the sweep is no longer refused by the queue.
- There are no more ``Queue:`` commits on invariant's base branch; the
  queue's history continues in the store, from the original commits.
- The plan page is no longer part of the docs build and carries no links.
- An in-repo project gains a second git repository to keep: the store,
  found per machine through the user level. With no remote (ruling 3) it is
  on one machine only.
- A clone without the store loads and works; only the queue is
  unavailable there, said by every reader.
- ``Manifest.store`` keeps one meaning; the data store is a second,
  narrower attribute, so no reader of the first changes.
- The backlog's working changes in the main checkout remain until the
  follow-up idea for the backlog is built (ruling 5).

As built
--------

.. dec:: ADR-035 increment 1 as built: DATA_STORE_RECORDS, the in-repo data store's lookup, unavailable_records, config show's line and doctor's data store row
   :id: DEC_ADR_035_I1
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_MANIFEST, COMP_CORE_STORES, COMP_CMD_SETUP

   The build settles what D4, D5 and D12 left open for this increment.
   Every item below is a *design reading*; none changes a ruling.

   - **The table.** ``DATA_STORE_RECORDS`` maps each record an in-repo
     manifest may place in a data store to the decision that admitted it:
     ``{"queue": "DEC_ADR_035_D4"}``. A later record is one row and its own
     decision; no reader branches on the record's name.
   - **When the lookup runs.** Only when the in-repo manifest's own
     ``records`` place a record of the table in ``store``; the user level
     may set no ``records`` (``defaults.records`` is refused), so the in-repo
     file is the one level asked. With none, ``_in_repo`` resolves exactly as
     before and ``find_store`` is never called.
   - **Absent, not refused.** ``core/stores`` raises ``StoreAbsent``, a
     ``ManifestError``, for a named store whose folder does not exist, so the
     store projects' refusal (naming ``store clone``) is unchanged while the
     in-repo lookup reads it as not on this machine. A folder that exists
     with no ``invariant.yaml`` stays a refusal: it is a wrong link, as a
     store that does not list the identity is. A repository with no identity
     at all reads as no link.
   - **No fallback in this increment.** While the queue is unavailable its
     path key is left as written; the queue's readers refuse in increment
     2, so until then a reader that does not ask ``unavailable_records``
     reads the repository's ``paths.queue``. No project sets
     ``records.queue: store`` before increment 3's move exists.
   - **``store link`` in an in-repo project.** It was refused in every
     in-repo project; D12 names it as the command a clone runs, so it is
     accepted where the in-repo manifest places a record in a data store,
     read from the file without loading it, so a wrong link can be
     replaced. ``store init`` stays refused in every in-repo project.
   - **The doctor row** passes always and warns on a store not on this
     machine, a hook missing and an uncommitted queue path; a refusal at
     load is ``manifest valid``'s. The queue's path is checked alone: the
     plan page beside it is increment 2's (:need:`DEC_ADR_035_D8`). With no
     remote it says the queue lives on this machine only, without warning,
     since ruling 3 chose it.
   - **Plug-in.** The ``store``, ``config`` and ``doctor`` code is in
     ``cli/main.py``, host and composition root (:need:`DEC_ADR_035_D15`);
     ``core/manifest`` and ``core/stores`` are host. No plug-in or map entry
     is added, and the change owes the ``empty`` removal run.

.. dec:: ADR-035 increment 2 as built: the record committer, the path resolved under the lock, the page beside the queue, the readers' refusals
   :id: DEC_ADR_035_I2
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_STORES, COMP_CMD_QUEUE, COMP_CORE_RULES, COMP_DATA_AGENTS

   The build settles what D3, D6, D7, D8 and D12 left open for this
   increment. Every item below is a *design reading*; none changes a ruling.

   - **The writer.** ``core/stores.commit_paths(root, paths, message)``
     takes absolute or store-relative paths and refuses, as a value, one
     outside the store. It asks ``core/git.changed_under`` first, so an edit
     that changed nothing (a strand of an entry no longer queued, a render
     that found the page current) makes no commit, then commits through
     ``core/git.commit_only``: the paths added by pathspec, ``git commit
     --only``, the store's hooks run. It answers ``None`` when it committed
     or had nothing to commit and the reason otherwise; it never raises.
   - **The seam.** ``domains/queue.RecordCommitter`` is a protocol of one
     operation, ``commit(paths, message) -> str | None``; ``NoCommit`` is its
     Null Object and ``QueueDomain``'s default, so every builder that injects
     nothing (the tests, a reader) commits nothing. The CLI's
     ``_queue_of(manifest)`` is the one place a ``QueueDomain`` is built for
     the queue commands, ``ChainHands``, the landing's re-render, ``session
     brief`` and the yield's position check: it injects ``StoreRecordCommitter`` (the CLI's
     wrapper of ``commit_paths``) only when ``Manifest.data_store`` is set and
     ``Manifest.store`` is ``None``.
   - **The message's ids.** The ids are the entries the edit changed, added
     or removed, compared under the lock, in id order; an edit that only
     reorders (``move``) names the entry it moved. ``mark`` adds the state
     (``Queue: mark Q9 done``); ``render``, which changes no entry, is
     ``Queue: render``. The verbs are the domain's method names, the chain's
     ``after_reproduce`` spelled ``reproduced``.
   - **The note.** A committer's note is kept on ``notes`` as "queue not
     committed: <reason>" and the CLI prints it on stderr with the page's
     notes; ``ChainHands`` keeps it on the domain, as it keeps a page
     refusal. The landing's re-render prints it as one of its lines.
   - **The resolver.** ``core/queue.editing(resolve, lock_store, after)``
     calls ``resolve`` once the lock is held; the domain hands it the bound
     ``queue_path``. ``mirror`` and ``render``, which take the lock
     themselves, read the path inside it.
   - **Unavailable.** ``core/queue.queue_path`` raises ``QueueUnavailable``
     (a ``UsageError``, exit 2) with "queue not on this machine: <reason>",
     the reason ``Manifest.unavailable_records`` holds, which names
     ``invariant store link <path>``. Since every reader asks
     ``queue_path``, this is the one refusal: the CLI's builder asks it
     before anything else, so every queue command refuses before it vets or
     reads; ``ChainHands`` refuses through the same builder; the oracle's
     chain view and chain step show the error they already show for an
     unreadable queue, which is the line D12 names, so the oracle is
     unchanged. ``plan_page`` answers no page with the same reason, so
     ``docs.plan_current`` is N/A naming it; ``session.brief_accounted`` and
     ``docs.increments_carried``, which read the queue too, are N/A on it
     rather than failing a review in a clone without the store.
   - **The page.** ``core/queue.in_data_store`` says the queue is an in-repo
     project's data store's; ``plan_page`` answers ``plan.rst`` beside the
     queue file there before ``docs.format`` is asked, and the domain renders
     it with an empty needs set, creating the file's directory when a render
     comes before the queue's first write. ``core/doclock.data_paths`` is unchanged: it
     answers from ``Manifest.store``, which a data store leaves ``None``.
   - **The agents.** The compliance-reviewer source's memory/config sync
     says that with ``records.queue: store`` it finds no queue on the base
     branch and makes no ``Queue:`` commit; the agents are re-rendered with
     ``invariant agents install``.
   - **Plug-in.** The ``queue`` code is in ``cli/main.py``, host and
     composition root (:need:`DEC_ADR_035_D15`); ``core/queue``,
     ``core/stores``, ``core/rules`` and ``domains/queue`` are host. No
     plug-in or map entry is added, and the change owes the ``empty``
     removal run.

.. dec:: ADR-035 increment 3 as built: store migrate --to store --records queue, its plan and refusals, the store leg and the repository leg on a parked session
   :id: DEC_ADR_035_I3
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CORE_STOREMIGRATE, COMP_CLI_MIGRATE, COMP_CMD_SETUP, COMP_CMD_SESSION

   The build settles what D10 and D11 left open for this increment. Every
   item below is a *design reading*; none changes a ruling.

   - **The plan.** ``core/storemigrate.plan_queue_to_store`` answers a
     ``QueueToStorePlan`` beside ``ToStorePlan``, or ``QueueAlreadyMoved``
     when the project's own level already sets ``records.queue: store`` (the
     command says so, naming the store or why it is not on this machine, and
     exits 0), or raises ``MigrateRefused`` naming every reason. The checks
     about where it runs (``_placed``) and a store project's refusal, which
     names :need:`IDEA_053`, come first and alone; a record outside
     ``DATA_STORE_RECORDS`` is refused naming the table before anything is
     read; every other reason is collected and named together.
   - **Which store.** ``--store``, else the store the user level already
     links the identity to, else the default path (``plan_store_path``: the
     user level's ``store_naming``, ADR-014 D2's collision rule, a default
     already listing the repository refused naming ``--store``). An existing
     store is refused where it lists the identity with settings, and **as a
     home**: its own level names a ``project``, or it lists any repository
     with settings, since a home store's main line carries docs-lock spans a
     commit at write would enter (:need:`DEC_ADR_035_D6`). An existing store
     that does not list the identity gains ``store.repos.<identity>: {}``,
     committed, refused where that rewrite would drop a comment or its
     ``invariant.yaml`` has uncommitted changes; one that lists it with
     ``{}`` is written nothing.
   - **The queue file** must be tracked at ``HEAD`` under ``paths.queue``, a
     path inside the repository: an absent, untracked or outside file is the
     "queue file absent" refusal, since the repository leg deletes the
     committed file and the merge carries its history. The plan page is
     deleted only where ``HEAD`` tracks it; with ``docs.format`` not
     ``sphinx`` there is none. The store's page is ``plan.rst`` beside the
     queue's store path, and one there without the managed marker refuses.
   - **The key** is set by a text edit of the project's own level, the file
     ``Manifest.location`` names: ``queue: store`` replaces a ``queue:``
     line or is inserted under a block-style ``records:``, or a ``records:``
     block is appended; the result is parsed back and used only when it reads
     as the file with ``records.queue: store`` and nothing else changed. Any
     other shape (a flow-style ``records``) is refused in the plan, naming the
     line to add by hand. So the commit carries the key's lines alone.
   - **The index line.** Where the docs project's ``index.rst`` holds the
     starter's toctree line, ``   plan``, the line goes, and a toctree it
     leaves with no entry goes with it (invariant's ``Plan`` toctree,
     :need:`DEC_ADR_035_D13`). An index that lists ``plan`` any other way is
     not edited: the output names it for the user to edit.
   - **The store leg**, in D10's order: the store created (``git init``,
     ``version`` and ``store.repos.<identity>: {}``), the privacy hooks
     installed (``pre-commit``, ``commit-msg``, ``pre-push``, as ``store
     migrate --to store`` installs them), ``invariant.yaml`` committed through
     those hooks, the user level linked. No remote is added and nothing is
     pushed; with no remote the output's second line says the queue will live
     on this machine only.
   - **The repository leg** runs on a parked, isolated ``chore``-lane session,
     ``store migrate queue to store``; the session's ``migrate`` record and
     the marker carry ``records: [queue]``, and the commit carries exactly the
     own level, the deleted queue file and page, and the index. The store leg
     is recorded landed at the store's ``HEAD``.
   - **Until increment 4.** ``session merge`` and ``session resume`` refuse a
     queue move's session before git runs, naming increment 4, whatever
     ``--force`` says: a fast-forward without the carry would delete the
     queue with nothing in the store. A move already under way (the marker
     names an unfinished session) refuses a second one (the refusal of the
     merge and the resume is replaced by the carry,
     :need:`DEC_ADR_035_I4`). While the move is
     pending, ``doctor``'s ``config home`` row does not read the linked data
     store, or the move's target, as a second home.
   - **``--dry-run``** prints the plan and writes nothing; it is built for
     ``--records queue`` alone, and refused with a whole move.
   - **Refused as before.** ``--to repo --records`` names
     :need:`DEC_ADR_035_D17` and :need:`IDEA_080`.
   - **Plug-in.** The ``store`` and ``session`` code is in ``cli/main.py``,
     host and composition root (:need:`DEC_ADR_035_D15`); ``cli/migrate``,
     ``core/storemigrate`` and ``domains/session`` are host. No plug-in or map
     entry is added, and the change owes the ``empty`` removal run.

.. dec:: ADR-035 increment 4 as built: the carry at the merge under the queue's lock, its undo, and a waiting writer asking the home under the lock
   :id: DEC_ADR_035_I4
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_CLI_MIGRATE, COMP_CORE_STOREMIGRATE, COMP_DOMAINS_QUEUE, COMP_CORE_GIT, COMP_CMD_SESSION

   The build settles what D7 and D10 left open for this increment. Every
   item below is a *design reading*; none changes a ruling.

   - **Which session.** The move's session is one whose ``migrate`` names
     ``records`` and is unfinished, and the marker names that session. A
     records move the marker does not name, or names with other records, is
     refused before git runs, whatever ``--force`` says: the carry would not
     know where the move stands. Every other session merges as before.
   - **Where it runs.** After the ``session.before_merge`` steps and the
     ``merged`` gates, so a refused gate carries nothing, and immediately
     before ``git switch`` and ``git merge --ff-only``: ``cli/migrate.carrying``
     takes the state root's ``locks/queue.lock`` and holds it until the
     fast-forward returns. A branch the base already contains carries
     nothing. The carry itself is ``core/storemigrate.carry_queue``; the CLI
     only sequences it.
   - **What is carried.** The roots the repository leg deletes (the
     ``migrate`` record's ``roots``: the queue file and the plan page), at
     the session's base, which the main checkout must have checked out (step
     1 refuses otherwise); the queue is ``paths.queue`` as the main checkout
     resolves it. The page's history and bytes are carried only where the
     page lies beside the queue, which is where the store keeps it
     (:need:`DEC_ADR_035_D8`, ``carry_rels``): a page elsewhere would be a
     copy nothing reads, so the landing's render writes the store's page
     instead. Its working changes are discarded at step 4 either way. Step 1
     also refuses where the store's copies of the roots carry an uncommitted
     change, so the undo never removes what it did not write.
   - **The working bytes** (step 2) are read once, before step 1 writes
     anything, and kept: written over the store's copies where they differ, committed through
     ``core/stores.commit_paths`` with ``Queue: carried over at the move``,
     the store's hooks run; its note is the step's failure. A queue file
     missing from the main checkout's working tree refuses the step; a page
     missing is skipped, since the landing's render writes it.
   - **The check** (step 3, ``queue_differences``) parses both copies and
     names each difference: ``queue_digest``, the entries' ids and states in
     order, ``next``, ``mirrored``, the top-level keys this build does not
     know and each entry's.
   - **The discard** (step 4) is one git command, ``restore_paths`` of the
     roots from the base in the main checkout. D10 says the undo restores
     nothing there because step 4 had not run or ran last; should git stop
     part way, the undo writes the bytes step 2 held back where they no
     longer match, so the main checkout never loses a write.
   - **The undo** (``_undo``): ``reset_soft`` of the store's branch to the
     commit before step 1, then ``restore_paths`` of the roots from it, so
     the branch, the index and the working copy of the two files are as they
     were. The refusal is a ``CarryRefused`` (exit 2): "refused at step <n>
     of the queue's carry (<what>)", the reason, the store's commit, and
     that nothing was merged; an undo that itself fails is named with the
     commit to reset to by hand. No failed merge is recorded
     (``landing.failed`` stays unset): the session stays where it was.
   - **A failed fast-forward** (step 5) is any merge's, recorded as one; the
     carry writes the working bytes it held back into the main checkout
     before the lock is released. Step 4 had discarded them, and with the
     move not merged the main checkout's queue is still the one the chain
     reads, so without them the chain would read the queue as it was at the
     base and could, say, start an entry again. The store's copy keeps them
     too, so nothing is lost on either side.
   - **Idempotent.** Once step 4 has run, the marker records ``carried``:
     the base's commit and the store's. The next attempt, after a failure at
     step 5, carries only ``<carried base>..<base>`` where both recorded
     commits are still in their branches' histories, else the whole history
     again; an empty range carries no commit, and step 2 then writes nothing
     over an equal copy, so a retry with nothing new adds no commit.
   - **A waiting writer** (D7). Increment 2 resolved the path under the lock
     from the manifest the writer had loaded, which a writer that waited out
     the landing would still read as ``records.queue: repo``.
     ``domains/queue`` now asks an injected ``QueueHome`` factory once the
     lock is held, in every edit, ``mirror`` and ``render``, and takes the
     manifest and committer it answers (an Abstract Factory,
     ``patterns.rst#gof.abstract-factory``: the two must come from one home).
     The CLI's factory locates the project again from its root and pairs the
     manifest with its committer; a project that no longer resolves keeps
     the pair the domain had, and so does one whose configuration changed
     home (``store migrate`` without ``--records``), whose landing is
     ADR-014's and leaves a home store's queue as it was
     (:need:`DEC_ADR_035_D6`). So the waiting writer, and the landing's page
     render after the merge, write and commit in the store. A writer waits
     at most the lock's timeout, as for any long edit, and the chain step
     reads a timeout as a refusal and tries again on its next tick.
   - **``session resume``.** It has no refusal of its own any more: finishing
     a failed merge runs the same landing, so it carries as ``session merge``
     does, over an equal copy; a move's session that never tried to merge
     resumes as any parked session.
   - **The finish.** Once merged, ``finish`` records the move complete and
     removes the marker, saying "store migrate --to store --records queue is
     complete: the queue resolves from data store <name>". The move's output
     says the merge carries the queue, in place of increment 3's line.
   - **Plug-in.** The ``session`` and ``store`` code is in ``cli/main.py``,
     host and composition root (:need:`DEC_ADR_035_D15`); ``cli/migrate``,
     ``core/storemigrate``, ``core/git`` and ``domains/queue`` are host. No
     plug-in or map entry is added, and the change owes the ``empty``
     removal run.

.. dec:: ADR-035 increment 5 as built: invariant's queue moved into its data store, the proof, and the move's edits keeping every byte outside their lines
   :id: DEC_ADR_035_I5
   :status: accepted
   :part_of: DEC_ADR_035
   :affects: COMP_MANIFEST_FILE, COMP_CMD_QUEUE, COMP_CORE_STOREMIGRATE, COMP_CORE_GIT

   The build carries out D13 and records its proof. Every item below is a
   *design reading* or a recorded fact; none changes a ruling.

   - **The run.** ``invariant store migrate --to store --records queue``
     was run in invariant's main checkout on 2026-11-29. It created data
     store ``invariant`` at the default path (``<invariant home>/stores/<repo
     name>``, :need:`DEC_ADR_035_D11`) with no remote, installed its privacy
     hooks (``pre-commit``, ``commit-msg``, ``pre-push``) and landed the
     store leg at ``a2bade17a2a4``. The repository leg was a commit on the
     parked chore session ``36531415``, ``e5407bef449a``: ``records.queue:
     store`` in ``.claude/invariant.yaml``, ``docs/queue.json`` and
     ``docs/plan.rst`` deleted, the ``Plan`` toctree out of
     ``docs/index.rst``. It was reviewed and merged. The merge said it
     carried the queue into data store ``invariant`` with 11 commits of
     history and the working copies committed (``Queue: carried over at the
     move``), and that the main checkout's working changes to the two files
     were discarded; then that the move was complete. The landing's page
     render then committed ``Queue: render`` in the store.
   - **Digests and ids.** Before the move the main checkout's queue had
     ``queue_digest`` ``b8b13b7c213b``: 186 entries, ``next`` 237, 102
     mirrored, top-level keys ``entries``, ``mirrored``, ``next`` and
     ``version``. The store's queue after the carry has the same digest, the
     same entries in the same order with the same ids and states, the same
     ``next`` and the same ``mirrored``.
   - **History.** ``git log -- docs/queue.json`` in the store shows the
     repository's 11 queue commits, carried with their messages and content,
     before ``Queue: carried over at the move``. ``git fast-import`` gives
     them new ids; the content and the order are the originals'.
   - **A real queue write.** ``queue link`` of one queued entry to an item,
     then ``queue link --clear`` of the same entry (which burns no id), each
     committed in the store (``Queue: link <entry id>``, twice). The store's
     status was clean after each, the main checkout's ``git status
     --porcelain`` was empty, and the digest was back to ``b8b13b7c213b``.
   - **The docs build.** ``invariant docs build`` passes strict without the
     page (docs digest ``8e3590ac08f1``). ``doctor``'s ``data store`` row is
     ok (hooks installed, the queue's path clean, no remote: the queue lives
     on this machine only), and its ``plan page`` row reads the store's page
     current.
   - **The sweep.** ``invariant sweep run --dry-run`` in the main checkout
     at the commit after the move (2026-11-29) was not refused: the queue
     left no tracked change there. It ran ``commands.coverage``, 14201 tests
     executed, 7 failing, and exited 0, writing, filing and committing
     nothing, as a dry run does. Four of the seven, in
     ``tests/test_adr_014_migrate_to_repo.py``, were on the base branch
     before this increment and are BUG_173's; one, in the oracle's TLS
     tests, is unrelated to this record. The other two were this move's
     own: ``tests/test_adr_032_plan_page.py`` checked the repository's queue
     and plan page, which the move deleted. They now check what D2, D8 and
     D13 draw: the repository keeps no queue file and no page, its docs index
     lists no ``plan`` and its own level sets ``records.queue: store``; where
     the data store is on this machine, the page ``plan_page`` names lies
     beside the queue there, is current against it and carries no
     ``:need:`` role, both read from one commit of the store and nothing
     written there; where it is not (CI, another clone), that part is
     skipped naming :need:`DEC_ADR_035_D12`, never failed and never read
     from the repository instead.
   - **Observed, not a defect: the page stale at the merge.** The merge
     printed ``plan page docs/plan.rst: stale``. That line is the landing's
     page render itself (:need:`DEC_ADR_035_D10`, step 6), saying it found
     the store's page out of date and wrote it: the ``Queue: render``
     commit. The carried page was the repository's, rendered with the docs
     project's needs, so its linked items were ``:need:`` roles; the store's
     page is rendered with an empty needs set, every linked item plain text
     (:need:`DEC_ADR_035_D8`). The render's diff changes those cells and the
     managed digest alone, and both pages name the same queue digest,
     ``b8b13b7c213b``. So the first render in a data store rewrites a page
     carried from a docs project whenever an entry links an item, as
     designed, and ``doctor`` then reads it current.
   - **The defect the move exposed: the docs index lost its last newline.**
     The repository leg's commit dropped ``docs/index.rst``'s final newline,
     restored by hand on the base branch afterwards. ``plan_queue_to_store``
     read the docs index and the project's own level at ``HEAD`` through
     ``core/git.file_at``, which answers git's output stripped; the edits
     (``without_starter_plan``, ``with_record_location``) keep every byte
     they are handed, so the stripped tail was written back. The starter's
     index, whose ``plan`` line ends the file, and a manifest the edit
     appends to hide it; an index with a toctree after ``plan``, as
     invariant's, and an own level whose ``records`` block is not last do
     not. The plan now reads both files through ``core/git.blob_at``, the
     exact bytes, decoded as UTF-8; a blob that does not decode is read as
     unreadable, as ``file_at`` reads it. ``file_at`` keeps its contract for
     its other readers (the sweep, the rules), which compare two revisions'
     text and are not written back. No function is added to ``core/git``.
   - **Plug-in.** None: the move is configuration and docs. The lines
     touched in ``core/storemigrate`` are host (:need:`DEC_ADR_035_D15`); no
     plug-in or map entry is added, and the change owes the ``empty``
     removal run.
