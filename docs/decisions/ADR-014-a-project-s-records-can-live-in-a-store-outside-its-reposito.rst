.. _adr-014:

ADR-014 — A project's records can live in a store outside its repository
========================================================================

.. dec:: A project's records can live in a store outside its repository
   :id: DEC_ADR_014
   :status: accepted
   :affects: COMP_CORE_STORES, COMP_CORE_HOME, COMP_CORE_MANIFEST

   - **Status:** Accepted (2026-11-05). Twenty-two rulings were made by the
     user on 2026-11-05 and are recorded below as decided. Each decision gives
     the design that carries out its ruling. Any choice beyond a ruling is
     marked *recommended*. No question is open. Amended at acceptance by the
     user's ruling the same day: the store example's ``publish`` key, which no
     decision defined, is dropped (pushing is ``sync.push_after_landing``, D7),
     and D7's ``pull_at_start`` cites ruling 7. A further amendment, ruled 2026-11-06,
     widens D9's interim refusal to ``guidelines.baseline`` (D9), and reads
     ``store_naming`` from the user level only (D2): a store's own setting has
     nothing to read it, since the store does not exist when its name is chosen.
   - **Amended 2026-11-10 by** :need:`ADR-020 <DEC_ADR_020>`, ruled by the
     user. The store becomes ``init``'s default home (ADR-020 D1), which
     amends ruling 1's "In-repo stays the default" as init's default only;
     the load-time defaults do not move. Ruling 17's user-level wiring is
     replaced: nothing is installed at user level, ``init`` asks per project,
     and a store project is wired locally (ADR-020 D9). D1's ``hooks`` and
     ``agents`` locations, D11 and increment 3 below are amended in place to
     that design, and D12 gains the configuration's move (ADR-020 D3).
   - **Date:** 2026-11-05
   - **Supersedes:** nothing. Amends ``docs/architecture/overview.md``
     ("Where things live at rest"), ``docs/architecture/manifest.md`` ("Resolution
     order", "Declared stores are writable stores"), ``docs/architecture/state_model.md``
     ("Attribution", the session record), ``docs/architecture/oracle.md``
     (``ProjectIndex``), ``docs/architecture/cli.md`` (session merge and teardown) and
     ``docs/guide/installation.md`` ("Several projects, one machine"). It extends
     ADR-011 to more than one git repository per session. The gates a
     documentation repository needs, its adapter, deriving commands from CI, and
     heavy suites are covered by :need:`ADR-015 <DEC_ADR_015>`.

Rulings (user, 2026-11-05)
--------------------------

.. _adr-014-ruling-1:

1. **What moves.** Each record type has its own location setting, so a
   project can move all of its records or only some. The types are the
   manifest, the architecture docs, the backlog, the guidelines, memory,
   reports, sweeps, hooks and agents. In-repo stays the default.

.. _adr-014-ruling-2:

2. **Repo-to-store mapping.** Any mapping is allowed. A store can serve one
   repo or many, and a repo names the store it uses.

.. _adr-014-ruling-3:

3. **Store location and type.** A store can be at any path, and
   ``~/.invariant`` is the default. Git is the only sync mechanism, and a
   remote is optional. There is no pluggable backend.

.. _adr-014-ruling-4:

4. **Config levels.** User defaults in ``~/.invariant`` are overridden by the
   store, and the store is overridden by an optional pointer in the repo.
   Provenance shows where each value came from. The repo level is never
   required.

.. _adr-014-ruling-5:

5. **Repo identity.** The normalised origin URL comes first, so a clone on
   another machine finds the same store. A repo with no remote falls back to
   a generated ID in its local git config, which never touches tracked files.

.. _adr-014-ruling-6:

6. **Cross-repo sessions.** Multi-repo sessions are designed now, so that
   nothing blocks them, and built later. The first build is one repo per
   session plus its store.

.. _adr-014-ruling-7:

7. **Sync.** It is configurable, with safe defaults. Pull at session start is
   on, push after landing is off, an offline pull warns and continues, and a
   diverged store stops the command.

.. _adr-014-ruling-8:

8. **Landing.** The store lands first, then the repo. If the repo merge
   fails, the session records the half-landed state and resuming finishes
   it. There is no rollback.

.. _adr-014-ruling-9:

9. **Team use.** Before landing, invariant pulls the store and replays the
   session's store changes on top. If the same file changed on both sides, it
   stops and shows the conflict. It never resolves a conflict by itself.

.. _adr-014-ruling-10:

10. **Privacy.** Every store commit is scanned before it can be pushed, with
    the store's own allow list and scope. A store with no remote can relax
    this in config.

.. _adr-014-ruling-11:

11. **Migration.** One command moves a project's records from the repo to a
    store, or back, and keeps their history. invariant and Heap stay as they
    are unless that command is run.

.. _adr-014-ruling-12:

12. **Hosts.** The design is host-neutral. The store and the lookup know
    nothing about hosts, and each host adapter decides how to wire itself from
    outside the repo. Claude Code is built first.

.. _adr-014-ruling-13:

13. **Docs isolation (ruled after the first twelve, same day).** A session
    takes an exclusive lock on the store's docs for the whole
    read-design-write cycle. It takes the lock when it starts reading the
    documentation and releases it only after it has finished updating them.
    Other sessions wait for the release, then read, update and unlock in turn.
    This replaces a store worktree per session.

.. _adr-014-ruling-14:

14. **The default store name (same day).** A store's folder is named after
    the repo by default. A naming setting, at user or store level, selects the
    URL form instead: the protocol is dropped and slashes become underscores.
    If the repo-name default collides with an existing store, the second store
    falls back to the URL form automatically, and invariant reports that it
    did. A store is matched by repo identity (D4), never by its folder name.

.. _adr-014-ruling-15:

15. **The scope of privacy (same day).** The server, organisation, username
    and repo name are not private: a developer's identity is well known.
    Privacy is about the user's private content, such as sample data taken
    during development or the contents of user-reported bugs, which must not
    end up in code or records. Store names and URLs therefore need no
    allow-listing and no placeholder. The store's push-time scan (ruling 10)
    stays.

.. _adr-014-ruling-16:

16. **The docs lock is per area (the draft's Q6, same day).** The draft's
    lock design is accepted, with one change: the lock is taken per area,
    not per store.

    - Areas are declared in the store's config as path patterns. A doc
      outside every declared area is locked on its own, per file.
    - A session locks the areas it reads.
    - A session that needs several areas takes them in one fixed global
      order, so that two sessions can never deadlock.
    - Unchanged from the draft: a 30-minute lease with a heartbeat; a
      takeover only with a recorded reason; a visible first-in, first-out
      queue per area, with no spinning; reads refused without the lock; read
      and write bound to one lease; code work in parallel after release; the
      lock machine-local in v1. The store sync's conflict stop (ruling 9) is
      the cross-machine guard until a later version.
    - The rule underneath is ruling 13: reading, designing and writing the
      docs is atomic, so agents always work from current docs.

.. _adr-014-ruling-17:

17. **Host wiring at user level (the draft's Q3 and Q4, same day).
    Replaced 2026-11-10 by ADR-020 ruling 8:** nothing is installed at user
    level, and D11 is amended to a per-project install. The ruling as given:
    ``invariant host install --scope user`` may edit the user's Claude Code settings (hooks
    and ``permissions.additionalDirectories``) and may install guarded
    user-level agents. ``invariant host uninstall --scope user`` removes exactly
    what was added, and nothing else. An in-repo project (invariant, Heap)
    must never fire twice.

.. _adr-014-ruling-18:

18. **The first store clone is explicit (the draft's Q5, same day).** The
    first clone of a store on a machine is always an explicit command, and it
    shows the commands the store declares before anything can run them. Later
    pulls at session start are automatic (ruling 7).

.. _adr-014-ruling-19:

19. **User defaults reach in-repo projects (the draft's Q1, same day).**
    User-level defaults apply to in-repo projects too, below the repo's own
    settings. ``config show`` and ``doctor`` name every value that came from the
    user level.

.. _adr-014-ruling-20:

20. **Memory under a store (the draft's Q2, same day).** Memory under a store
    is exempt from isolation and from the docs lock.

.. _adr-014-ruling-21:

21. **A unit discovered mid-design (raised by ruling 16, same day).** Try
    without waiting, else back off in order: a late unit is granted at once
    if it is free; if it is busy, the session releases only the held units
    that sort after it, queues for the wanted unit and then the released ones,
    and reads them again once regained. The back-off refuses while a unit it
    would release has uncommitted changes. Designed under "Late units and
    pulled commands" below.

.. _adr-014-ruling-22:

22. **A pulled store that changes a command (raised by ruling 18, same
    day).** The pull stays automatic and the session proceeds; session start
    names every changed command, old and new, in its output and context.

Decisions
---------

- :need:`D1 <DEC_ADR_014_D1>`: Each record type has a location: repo or store
- :need:`D2 <DEC_ADR_014_D2>`: Stores, and how a repo finds one
- :need:`D3 <DEC_ADR_014_D3>`: Three config levels, each with its provenance
- :need:`D4 <DEC_ADR_014_D4>`: Repo identity: the normalised origin URL, else a local config ID
- :need:`D5 <DEC_ADR_014_D5>`: The store's docs are locked per area for the whole read-design-write cycle
- :need:`D6 <DEC_ADR_014_D6>`: Landing: the store's docs land at release, the repo at merge; a half-landed state is normal and resumable
- :need:`D7 <DEC_ADR_014_D7>`: Sync is configurable, with the ruled defaults
- :need:`D8 <DEC_ADR_014_D8>`: Privacy: every store commit is scanned before it can leave
- :need:`D9 <DEC_ADR_014_D9>`: Gates read the tree each record lives in
- :need:`D10 <DEC_ADR_014_D10>`: Declared stores, exemptions and the oracle
- :need:`D11 <DEC_ADR_014_D11>`: Hosts: a neutral seam; Claude Code wires each project locally, only when asked
- :need:`D12 <DEC_ADR_014_D12>`: Migration: one command each way, history kept
- :need:`I3 <DEC_ADR_014_I3>`: ADR-014 increment 3 as built: local wiring, its receipt, and init's question
- :need:`I4A <DEC_ADR_014_I4A>`: ADR-014 increment 4 is split; 4a as built: the lease, its units and its CLI
- :need:`I4B <DEC_ADR_014_I4B>`: ADR-014 increment 4b as built: the lock enforced and attributed at the host
- :need:`I4C1 <DEC_ADR_014_I4C1>`: ADR-014 increment 4c is split; 4c-1 as built: the gates read each leg, and the lock is released before implementation
- :need:`I4C2 <DEC_ADR_014_I4C2>`: ADR-014 increment 4c-2 as built: the guidelines read from their own tree, and the shrink gate's base in the store
- :need:`I5A <DEC_ADR_014_I5A>`: ADR-014 increment 5 is split; 5a as built: the store's sync, its pull, its replay and its first clone
- :need:`I5B <DEC_ADR_014_I5B>`: ADR-014 increment 5b as built: the docs land at release, the repo at merge, and a half-landed session is finished or held
- :need:`I6 <DEC_ADR_014_I6>`: ADR-014 increment 6 as built: every store commit screened at the push, the commit and the edit
- :need:`I7A <DEC_ADR_014_I7A>`: ADR-014 increment 7 is split; 7a as built: store migrate --to store, as a session the command starts
- :need:`B123 <DEC_ADR_014_B123>`: The docs project's gates read the doc leg, and the build record stays in the project's state root
- :need:`I7B <DEC_ADR_014_I7B>`: ADR-014 increment 7b as built: store migrate --to repo, finished from the main checkout
- :need:`B143 <DEC_ADR_014_B143>`: The store's invariant.yaml is under the docs lock, its own unit
- :need:`B141 <DEC_ADR_014_B141>`: The guidelines' base reader resolves the user level beneath the base's own
- :need:`B142 <DEC_ADR_014_B142>`: Guideline selection reads the store files changed since the session started

.. toctree::
   :maxdepth: 1

   ADR-014/context
   ADR-014/D1
   ADR-014/D7
   ADR-014/increments
   ADR-014/I4B
   ADR-014/I5B
   ADR-014/I7B

Increments
----------

Each increment leaves in-repo projects unchanged, and proves that with the
existing suite. Increment 1 is this record. ADR-015's increments interleave
after increment 2.

+-----------+---------------------------------+----------------------------+
| Increment | Lands                           | Proven by                  |
+===========+=================================+============================+
| 1         | This ADR and ADR-015, with the  | Docs only.                 |
|           | rulings.                        |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 2         | D1 to D4: ``records``,          | The user's step 2: one of  |
|           | ``Manifest.locate``, identity,  | the four repos, linked     |
|           | the three levels with           | from the home side,        |
|           | provenance, user defaults below | running a docs-lane        |
|           | an in-repo project's settings   | session from start to      |
|           | (ruling 19),                    | merge, with the repo       |
|           | ``store init / link / status``, | afterwards holding only    |
|           | the oracle's five checks (D10). | its own commit (the spike  |
|           | Guidelines records refused      | walked this on a toy       |
|           | under ``store`` (D9).           | tree). In this repository, |
|           |                                 | a user default shown by    |
|           |                                 | ``config show`` with its   |
|           |                                 | ``user:`` label and listed |
|           |                                 | by ``doctor``, and a key   |
|           |                                 | the repo sets winning over |
|           |                                 | it.                        |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 3         | D11 for Claude Code, as amended | In a store project with    |
|           | by ADR-020 D9 (2026-11-10):     | ``local`` wiring:          |
|           | ``records.hooks`` / ``agents``  | ``git status`` empty after |
|           | ``local`` (``user`` retired),   | install; a host in the     |
|           | ``.claude/settings.local.json``,| main checkout and one in a |
|           | shims and agents under          | session worktree each      |
|           | ``.claude/``, the               | firing once. Uninstall     |
|           | ``.git/info/exclude`` lines,    | leaving                    |
|           | permissions, the install        | ``settings.local.json``    |
|           | receipt, isolate rendering into | and ``.git/info/exclude``  |
|           | worktrees, doctor rows;         | byte for byte as before,   |
|           | ``linked-repos.txt`` removed.   | and an agent file edited   |
|           |                                 | after install left in      |
|           |                                 | place and named. A scratch |
|           |                                 | ``HOME`` with no setting   |
|           |                                 | written. invariant and     |
|           |                                 | Heap unchanged.            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 4         | Split on 2026-11-11             | The union of the three     |
|           | (DEC_ADR_014_I4A) into 4a, 4b   | rows below.                |
|           | and 4c, built in that order.    |                            |
|           | Together: D5 (legs, areas and   |                            |
|           | per-file units, the global      |                            |
|           | order, the lease, per-unit      |                            |
|           | queues, takeover and rules, the |                            |
|           | mid-design back-off of ruling   |                            |
|           | 21, attribution) and D9 (gates  |                            |
|           | per leg, reads and writes under |                            |
|           | one span, store bases). Memory  |                            |
|           | outside the lock (ruling 20).   |                            |
|           | The guidelines refusal lifted.  |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 4a        | The lease and its CLI, no hooks | Two sessions on one store  |
|           | and no gates:                   | reading the same area: the |
|           | ``store.docs_lock`` read,       | second queued until the    |
|           | overlapping areas refused at    | first releases, then       |
|           | load, unit keys and the global  | granted. Reading different |
|           | order, the lease record, grant, | areas, both granted at     |
|           | queue and hand-over in one      | once. Opposite-order       |
|           | locked write, heartbeat and     | requests both completing   |
|           | staleness (time and a dead      | with no deadlock. An       |
|           | host), ``--take-over            | overlapping area           |
|           | --reason``, ``docs unlock``     | declaration refused at     |
|           | refusing uncommitted changes,   | load. A stale lease taken  |
|           | ruling 21's back-off,           | over only with a reason.   |
|           | ``--wait``; the session's store |                            |
|           | leg and its spans, units        |                            |
|           | released at landing, teardown   |                            |
|           | and abandon, units in ``session |                            |
|           | status`` and ``list``.          |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 4b        | Enforcement and attribution:    | The second session denied  |
|           | ``store.docs_lock_held`` with   | a doc read until the first |
|           | the on-read grant, memory       | releases, then granted. A  |
|           | outside the lock, ``docs_read`` | memory write by a session  |
|           | rows carrying lease and unit,   | holding no unit, accepted. |
|           | ``docs.read_architecture``      |                            |
|           | taking reads under a lease,     |                            |
|           | ``docs_roots`` and              |                            |
|           | ``_foreign_project`` for store  |                            |
|           | paths, the hook heartbeat, the  |                            |
|           | new holder told (SessionStart,  |                            |
|           | turn context, the oracle's      |                            |
|           | alert), the oracle's list,      |                            |
|           | panel and page.                 |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 4c        | Split on 2026-11-11             | The union of the two rows  |
|           | (DEC_ADR_014_I4C1) into 4c-1    | below.                     |
|           | and 4c-2, built in that order.  |                            |
|           | Together: D9 (gates per leg,    |                            |
|           | reads and writes under one      |                            |
|           | span, store bases),             |                            |
|           | ``store.docs_lock_released`` on |                            |
|           | design states, both guidelines  |                            |
|           | refusals lifted, the store      |                            |
|           | starter writing a ruleset, the  |                            |
|           | library feature-architect's doc |                            |
|           | update moved to the end of      |                            |
|           | design under a store docs lock, |                            |
|           | invariant's copy re-rendered.   |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 4c-1      | Gates per leg and the lock      | A ``conf.py`` change held  |
|           | released: ``_changed_set`` per  | by ``docs.updated`` until  |
|           | leg, ``docs.updated`` pairing a | a doc is committed under a |
|           | span with its read,             | span that also holds the   |
|           | ``docs.diagrams_current``       | read. invariant and Heap   |
|           | reading the doc leg, the        | unchanged.                 |
|           | privacy review boundary reading |                            |
|           | every leg,                      |                            |
|           | ``store.docs_lock_released`` on |                            |
|           | every design state of a store   |                            |
|           | project, the library            |                            |
|           | feature-architect's doc update  |                            |
|           | moved to the end of design      |                            |
|           | under a store docs lock,        |                            |
|           | invariant's copy re-rendered.   |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 4c-2      | Guidelines in a store: the      | A grown store baseline     |
|           | manifest's location a property, | refused. invariant's       |
|           | the guidelines readers' policy  | ruleset pin unchanged.     |
|           | tree split from the change's    |                            |
|           | tree, the shrink gate reading   |                            |
|           | the store's base, both          |                            |
|           | guidelines refusals lifted, the |                            |
|           | store starter writing a ruleset |                            |
|           | at the docs project's           |                            |
|           | guidelines folder (ADR-020      |                            |
|           | D10). Decided with the split,   |                            |
|           | built here: a session that held |                            |
|           | no span compares against the    |                            |
|           | store's current HEAD; CLI       |                            |
|           | writes into store policy take   |                            |
|           | 4b's on-access grant, or refuse |                            |
|           | naming ``docs lock``.           |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 5         | D6 and D7: release with fetch   | A forced repo-leg failure  |
|           | and the same-file check, the    | finished by resume. A      |
|           | landing record, half-landed     | same-file conflict at      |
|           | resume, sync settings,          | release shown, with the    |
|           | ``store pull --replay``, the    | units kept. Offline,       |
|           | explicit ``store clone``. Split | behind, ahead and          |
|           | on 2026-11-15                   | diverged, each with its    |
|           | (DEC_ADR_014_I5A) into 5a and   | message. On a fresh        |
|           | 5b, built in that order.        | ``INVARIANT_HOME``, a      |
|           |                                 | pointer to an absent store |
|           |                                 | stopping session start     |
|           |                                 | with the clone command;    |
|           |                                 | ``store clone`` showing    |
|           |                                 | the declared commands, and |
|           |                                 | a declined clone           |
|           |                                 | registering nothing.       |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 5a        | D7, sync: the ``sync``          | Offline, behind, ahead and |
|           | settings, ``core/storesync``    | diverged, each with its    |
|           | with ``core/git``'s fetch as a  | message. On a fresh        |
|           | named write, the four states at | ``INVARIANT_HOME``, a      |
|           | session start, resume and       | pointer to an absent store |
|           | ``docs lock``, the same-file    | stopping session start     |
|           | check as one function, ``store  | with the clone command;    |
|           | pull --replay``, ``store        | ``store clone`` showing    |
|           | clone`` and the absent-store    | the declared commands, and |
|           | stop.                           | a declined clone           |
|           |                                 | registering nothing.       |
|           |                                 | invariant and Heap         |
|           |                                 | unchanged.                 |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 5b        | D6, landing: the release        | A forced repo-leg failure  |
|           | fetching first and stopping on  | finished by resume. A      |
|           | 5a's same-file check, the span  | same-file conflict at      |
|           | commits replayed on top, the    | release shown, with the    |
|           | landing record, half-landed     | units kept. A command a    |
|           | resume and abandon, and ruling  | pull changed, named at     |
|           | 22: session start naming every  | session start, old and     |
|           | ``commands.*`` value a pull     | new. invariant and Heap    |
|           | changed, old and new.           | unchanged.                 |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 6         | D8: push scan, store git hooks, | A home path refused at     |
|           | store-aware routes, the         | push from a host, from a   |
|           | no-remote relaxation.           | shell and from inside the  |
|           |                                 | store.                     |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 7a        | D12 with ADR-020 D3, split      | A toy in-repo project      |
|           | (decided 2026-11-15 by the      | moved to a store: ``config |
|           | parent session,                 | show`` the same, labelled  |
|           | :need:`DEC_ADR_014_I7A`):       | ``store:``; path history   |
|           | ``store migrate --to store``,   | intact;                    |
|           | the shared machinery            | ``invariant-docs/`` moved  |
|           | (``core/storemigrate``: the     | with no path rewritten;    |
|           | plan, the history both ways,    | wiring committed to local; |
|           | the either-direction refusals,  | ``git status`` clean in    |
|           | the marker), the                | both homes; each refusal   |
|           | command-started ``chore``-lane  | exit 2 with nothing        |
|           | session, the committed wiring   | written. invariant and     |
|           | made local after the merge, and | Heap unchanged.            |
|           | ``--to store``'s own refusals.  |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| 7b        | ``--to repo``: the keys         | The round trip ADR-020's   |
|           | materialised, the store's entry | table lists, ``--to        |
|           | and records removed, the        | store`` then ``--to        |
|           | user-level link removed, local  | repo``, labelled           |
|           | wiring made committed, the      | ``store:`` then ``repo:``. |
|           | half-landed main checkout       | invariant and Heap         |
|           | refusing and finished by        | unchanged.                 |
|           | resume, its refusals with the   |                            |
|           | root ``conf.py`` one; ADR-020   |                            |
|           | increment 2 recorded.           |                            |
|           | **Built.**                      |                            |
+-----------+---------------------------------+----------------------------+
| Later     | More than one repo leg per      | Not built here. D5's list  |
|           | session (:ref:`ruling 6         | and D6's per-leg landing   |
|           | <adr-014-ruling-6>`).           | are the seams.             |
+-----------+---------------------------------+----------------------------+
