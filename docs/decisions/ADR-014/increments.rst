ADR-014: Increments (continued) to Late units and pulled commands (rulings 21 and 22)
=====================================================================================

.. mermaid::

   graph TD
       CLI[cli] --> LOC["core/manifest: locate, levels, records"]
       LOC --> GIT[core/git]
       LOC --> USERCFG[("~/.invariant/config.yaml: user level, repo -> store")]
       LOC --> STORECFG[("store/invariant.yaml: store level")]
       CLI --> SESSION["domains/session: legs, docs lock units and lease, landing record"]
       SESSION --> STORELOCK[("store/.git/invariant/locks/docs.json")]
       SESSION --> GIT
       RULES["core/rules: changed set per leg"] --> LOC
       RULES --> GIT
       ORACLE["oracle/index, scan, gates"] --> LOC
       HOSTS["hosts/claude_code: wiring_plan(repo or local)"] --> CLI
       STORE[("store: a git repository")] -. git hooks call .-> CLI

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| In-repo ``.invariant/`` per repo | Run in IDEA_040: the files still |
|                                  | land in the repo.                |
+----------------------------------+----------------------------------+
| A shared parent directory        | Run in IDEA_040: no repository   |
|                                  | at the parent, so no sessions.   |
+----------------------------------+----------------------------------+
| Root commit, or path, as the     | D4: shallow clones and merged    |
| identity                         | histories (run), and moves.      |
+----------------------------------+----------------------------------+
| A store worktree and branch per  | Replaced by ruling 13: parallel  |
| session (this record's earlier   | doc branches let one session     |
| draft)                           | design against docs another is   |
|                                  | changing. Its costs, policy      |
|                                  | landing before review and        |
|                                  | serialised design, are stated in |
|                                  | D5.                              |
+----------------------------------+----------------------------------+
| One docs lock per store (the     | Replaced by ruling 16: sessions  |
| next draft)                      | on unrelated areas of one store  |
|                                  | would wait for each other.       |
+----------------------------------+----------------------------------+
| Waiting for units in any order   | Two sessions could each hold     |
|                                  | what the other waits for. Ruling |
|                                  | 16 fixes one global order.       |
+----------------------------------+----------------------------------+
| Cloning a store implicitly, from | Ruled out (18): a store names    |
| a pointer or at session start    | commands the gates run, so its   |
|                                  | first arrival is shown first.    |
+----------------------------------+----------------------------------+
| A pluggable sync backend         | Ruled out (3).                   |
+----------------------------------+----------------------------------+
| Calling ``invariant hook``       | Run: degraded output in every    |
| directly from user settings      | unlinked repo, and about 0.24 s  |
|                                  | per call.                        |
+----------------------------------+----------------------------------+
| Agents scoped to a launch only   | D11: a plain ``claude`` would    |
|                                  | have the gates and no agents.    |
+----------------------------------+----------------------------------+
| User-level hooks, shim and       | Replaced 2026-11-10 by ADR-020   |
| agents (this record's D11 as     | ruling 8: never install          |
| first accepted)                  | globally; the user decides per   |
|                                  | project.                         |
+----------------------------------+----------------------------------+
| Pull in the SessionStart hook    | Its 15 seconds must never wait   |
|                                  | on the network.                  |
+----------------------------------+----------------------------------+
| Repo leg first at landing;       | Ruled out (8).                   |
| rollback of a landed store       |                                  |
+----------------------------------+----------------------------------+
| Merging hunks of a file changed  | Ruled out (9).                   |
| on both sides                    |                                  |
+----------------------------------+----------------------------------+

Consequences
------------

- An in-repo project resolves exactly as before, except for user defaults the
  user chooses to write, which sit below its own settings and are named by
  ``config show`` and ``doctor`` (D3, ruling 19).
- A store project's repo commits nothing of invariant's, or only the pointer
  if one is chosen. Its git directory carries the identity ID, the runtime
  state and, when the user installed the wiring, the exclude lines; none is
  tracked.
- Amended 2026-11-10 (ADR-020 D9): no Claude Code session outside a wired
  project sees anything of invariant's. A project the user chose to wire
  carries its hooks and agents in its own ``.claude/``, and uninstall takes
  exactly those back out. (As first accepted, every session on the machine
  ran a user-level shell walk per hook event.)
- Sessions on one store take turns at each area of the docs: one reads,
  designs and writes an area at a time, sessions on different areas run side
  by side, and their code work runs in parallel afterwards. A session
  is routinely half-landed (docs landed, code pending), in a recorded,
  resumable state.
- What leaves the machine from a store passes one scan, whatever route made
  the commit.

Late units and pulled commands (rulings 21 and 22)
--------------------------------------------------

The draft's six questions were ruled on 2026-11-05 (rulings 16 to 20). The
two questions those rulings raised were ruled the same day (rulings 21 and
22). Their designs follow. No question is open.

- **Ruling 21 (D5). A unit discovered mid-design.** A session that
  holds some units finds, mid-design, that it must read another, whose key
  sorts before one it holds. Waiting for it would break the global order.
  Ruled: declare up front, try a late unit without waiting, and back off in
  order when it is busy.

  1. The normal path is up front: the design phase names its units and
     ``docs lock`` takes them in order (D5).
  2. A late unit that sorts after every held unit is queued for as usual.
  3. A late unit that sorts before a held one is tried without waiting. It is
     granted if it is free with an empty queue: a grant that never waits adds
     no edge to any wait-for cycle, so it cannot deadlock.
  4. If it is busy, the engine backs off for the session. It releases every
     held unit that sorts after the wanted one, voids the reads made under
     those spans, and queues the session for the wanted unit followed by the
     released ones, in order. The session re-reads each released unit after
     it gets it back, as the one-lease rule already requires. The back-off
     refuses while a unit it would release carries uncommitted changes, and
     names them. The session first commits that unit's finished update,
     which releases it normally, or discards its edit.

  Rejected: releasing everything and starting over (it throws away units
  that are not in the way); and declaring up front only, with no late units
  (a design cannot always know which docs it will need).

- **Ruling 22 (D7). A pulled store that changes a command.** The
  first clone shows the store's commands, but a later automatic pull can
  change one, and the gates would then run a command this operator has not
  seen. Ruled: the pull stays automatic, as ruled, and session start
  names every ``commands.*`` value the pull changed, old and new, in its output
  and context. It does not block, because the change reached the store's main
  line through another session's gates. This matches ADR-015 ruling 2, under which
  a CI edit never silently changes a gate.
