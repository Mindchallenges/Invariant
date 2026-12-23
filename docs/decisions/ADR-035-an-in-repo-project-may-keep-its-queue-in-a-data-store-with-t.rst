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

What the code allows today, read:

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

- :need:`D1 <DEC_ADR_035_D1>`: Ruling 1: an in-repo project may keep its queue in a store; configuration, docs and backlog stay in the repository
- :need:`D2 <DEC_ADR_035_D2>`: Ruling 2: the plan page is rendered in the store beside the queue, and leaves the repository's Sphinx build
- :need:`D3 <DEC_ADR_035_D3>`: Owners: core/manifest says which records a data store may hold; core/stores finds it; domains/queue writes and commits through an injected seam
- :need:`D4 <DEC_ADR_035_D4>`: Which records: the queue only, as a table open for later rows; policy records never
- :need:`D5 <DEC_ADR_035_D5>`: The data store is named by the in-repo manifest's records block and found through the user level by identity; its levels are not layered
- :need:`D6 <DEC_ADR_035_D6>`: Each queue write is committed in the data store's main checkout, under the queue's lock; nothing is committed on the repository's base branch
- :need:`D7 <DEC_ADR_035_D7>`: Paths: the data store's queue resolves from any worktree, and the domain resolves it under the lock
- :need:`D8 <DEC_ADR_035_D8>`: The plan page in a data store: beside the queue file, its linked items plain text, read by docs.plan_current there
- :need:`D9 <DEC_ADR_035_D9>`: No docs lock on a data store; its privacy screen is the store's own, and an imported history is screened at a push
- :need:`D10 <DEC_ADR_035_D10>`: store migrate --to store --records queue: the store first, the repository leg reviewed, the queue carried at the merge under the queue's lock
- :need:`D11 <DEC_ADR_035_D11>`: invariant's store: the default path, no remote, nothing pushed
- :need:`D12 <DEC_ADR_035_D12>`: A clone with no data store loads; only the queue's readers refuse, naming how to link it
- :need:`D13 <DEC_ADR_035_D13>`: invariant moves its own queue in the last increment, and proves the main checkout stays clean
- :need:`D14 <DEC_ADR_035_D14>`: Other managed projects: generic, nothing rolled out
- :need:`D15 <DEC_ADR_035_D15>`: Each increment names its plug-in; the store and queue code is host until its group moves out
- :need:`D16 <DEC_ADR_035_D16>`: Ruling 3: invariant's data store has no remote; nothing is pushed
- :need:`D17 <DEC_ADR_035_D17>`: Ruling 4: the reverse move is not built now and stays refused
- :need:`D18 <DEC_ADR_035_D18>`: Ruling 5: ADR-035 stays queue-only; the backlog's move is a follow-up idea
- :need:`D19 <DEC_ADR_035_D19>`: Ruling 6: ADR-035 is accepted, every decision in it with it
- :need:`I1 <DEC_ADR_035_I1>`: ADR-035 increment 1 as built: DATA_STORE_RECORDS, the in-repo data store's lookup, unavailable_records, config show's line and doctor's data store row
- :need:`I2 <DEC_ADR_035_I2>`: ADR-035 increment 2 as built: the record committer, the path resolved under the lock, the page beside the queue, the readers' refusals
- :need:`I3 <DEC_ADR_035_I3>`: ADR-035 increment 3 as built: store migrate --to store --records queue, its plan and refusals, the store leg and the repository leg on a parked session
- :need:`I4 <DEC_ADR_035_I4>`: ADR-035 increment 4 as built: the carry at the merge under the queue's lock, its undo, and a waiting writer asking the home under the lock
- :need:`I5 <DEC_ADR_035_I5>`: ADR-035 increment 5 as built: invariant's queue moved into its data store, the proof, and the move's edits keeping every byte outside their lines

.. toctree::
   :maxdepth: 1

   ADR-035/D1
   ADR-035/D15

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
