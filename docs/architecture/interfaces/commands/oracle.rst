``invariant oracle list``
=========================

A one-shot scan of every registered project, or of ``--project NAME``, printed
as a status table: a project line with its scan time, then one line per row
flagged ``ALERT``, ``note`` or ``ok`` with its signals, and a ``next`` line with the
recommended command and where to run it. No ``Context`` is built, so it runs
from any directory. See :doc:`cli.md </architecture/cli>`, "Oracle".

Oracle
------

The machine-wide view of every invariant project (IDEA_012; see
:doc:`oracle.md </architecture/oracle>` and ADR-007). These commands read and write the
user-level index, not a project's state, so none of them needs a manifest:
they run from any directory.

::

   invariant oracle projects list [--json]
       Every registered project: name, root, how it arrived, and its state-root
       key. The JSON result is {"home", "projects": [{"key", "root", "name",
       "via"}]}.

   invariant oracle projects add [PATH] [--json]
       Register the project governing PATH (default: here) by hand, `via:
       manual`. Idempotent: a project already registered — from any of its
       worktrees, or through another manifest in the same repository, since the
       key is the state root — is reported and left as it was. No manifest at or
       above PATH is a usage error (exit 2). JSON: {"added", "project"}.

   invariant oracle projects remove KEY [--json]
       Drop one entry from the index. KEY is tried as the state-root key, then
       as a root (relative to here, or absolute), then as a project name; the
       first rung with a hit wins. A name shared by several entries is refused
       with every candidate's key, and a KEY matching nothing is refused (exit
       2) — a typo should not read as a removal. Nothing in the project is
       touched. JSON: {"removed"}.

   invariant oracle projects prune [--dry-run] [--json]
       Drop every entry whose root no longer carries a manifest. --dry-run names
       them and writes nothing. JSON: {"pruned": [...], "dry_run"}.

   invariant oracle list [--project NAME] [--json]
       Scan every registered project once, read-only, and print each live
       session with its hosts, each orphan host, each leaked worktree and each
       project that could not be read, with the signals each raises and the
       one next step recommended for it. --project narrows to one project,
       matched as `projects remove` matches (key, root, then name); a NAME
       matching nothing is a usage error (exit 2). The text is a status table:
       a line per project with its scan time, then a line per row flagged
       ALERT, note or ok, and a `next` line naming the recommended command and
       the directory to run it in, and under it the gates owed when they are
       known. It never runs one. The gates of each idle session with a running
       pipeline are evaluated once, read-only, in the session's worktree, and
       the wait for them is bounded by a 10-second timeout; they add detail to
       the recommendation and never raise an alert. Exit 0 whatever the rows
       say: it is a query. An oracle older than the installed invariant (a
       profile naming a rule this build lacks, or, for a long-lived process,
       the installed tree changed since it started) is one line under the
       table, "oracle OLDER than the installed invariant: <why>; not read:
       <projects>", and a project it could not read for that reason has no
       rows and no error row (BUG_089). JSON: {"home", "now", "oracle":
       {"skew": {"reasons", "started", "installed", "rules", "detail"} | null,
       "unread": [<project name>]}, "projects": [{"project", "unread",
       "scanned_at", "elapsed", "rows": [{<row>, "signals": [{"kind",
       "severity", "alert", "detail", "key", "cause"}], "recommendation":
       {"label", "argv", "cwd", "kind", "env", "detail"} | null, "gates":
       {"pipeline_state", "owed": [{"rule_id", "level", "message", "blocks",
       "to", "fix"}], "stale", "timed_out", "error"} | null, "turn_state":
       "busy" | "waiting" | "idle"}]}]}. turn_state is whether the row's current
       host is mid-turn (oracle.md, "Mid-turn").
       Built (ADR-014 D5, increment 4b): in a store project a session row
       carries `docs_lock`, {"held": [{"unit", "since", "held_seconds",
       "queue", "stale", "new"}], "waiting": {"unit", "position", "holder"} |
       null}, or null with no lease; the text adds a `docs` line per held unit
       (its age, queue, "passed to it; not yet seen", STALE and why) and one
       for the unit it queues for. A unit passed to a session it has not
       seen raises the `docs_granted` alert; a queue place is the
       `docs_queued` marker.

Watch
-----

::

   invariant oracle watch [--once] [--interval 5] [--stuck-minutes 20] [--no-notify] [--no-chain] [--json]
       Every --interval seconds: scan every registered project, write the
       snapshot (<oracle home>/oracle/snapshot.json — the `oracle list --json`
       document plus version, generated, watcher_pid and interval), and post one
       notification per rising edge of an alert, de-duplicated through the
       ledger (<oracle home>/oracle/alerts.json). An edge alerts once; a
       condition that clears and returns alerts again; markers never notify.
       --once runs one tick and exits, and a failure in it is this command's
       error (exit 3 for a home it cannot write). Without --once it runs until
       interrupted (exit 0), a failed tick is logged to stderr and the next one
       runs, and the text prints only ticks with news; --json prints one line
       per tick. Without --once it also restarts itself when invariant changes
       under it (BUG_089): once the installed tree has changed and held still
       for 5 s, it runs the same command again in the same process, between two
       ticks (exit 75 if that exec fails, for launchd to start it again). The
       snapshot carries "build", the stamp of the tree the watcher started from.
       --stuck-minutes is the threshold for `stuck`. --no-notify posts
       nothing: the edges it sees are recorded as owed, and a later watcher that
       notifies delivers them. Gates are evaluated as `list` evaluates them, in
       worker threads the loop never waits for; an answer that finishes between
       ticks is the next tick's. --once waits for them, up to the timeout. Both numbers must be positive (exit 2).
       After the alerts, every tick (--once included) runs the chain step
       (ADR-027 increment 2, oracle.md "The chain step"): it follows the
       session it started in each project, and starts, proposes or holds the
       next one; a failed start is triaged (ruling 9). --no-chain leaves the
       chain to another watcher; --no-notify keeps its notices owed. JSON:
       {"snapshot", "ledger", "rows", "elapsed", "alerts": [{"key", "project",
       "subject", "kind", "severity", "detail", "since", "notified"}],
       "chain": [{"project", "action", "detail"}]}; an action is started,
       proposed, held, bound, done, failed or paused, and since increment 2b
       stalled, nudged, not nudged or still stalled; text mode prints each as
       a CHAIN line. A "held" with project "chain" is the machine's weekly
       usage hold (ruling 10). Since ADR-038 increment 2 the step starts
       nothing and pauses nothing: its actions are bound, done, failed,
       yielded, let go, mirrored, proposed, stranded, held (the usage hold
       only), kept, ended itself, told (the waiting window's line), health
       check, health answer, reopened (a crashed window resumed) and not
       reopened. Since ADR-038 ruling 16 also started again: an unpaused
       chain with nothing open for ten minutes starts its next entry itself;
       idle is said once when its starts did not come up and it stops trying.
       Since ruling 15 (BUG_201) also adrift
       (a started entry with no session), and stuck (the job's window cannot
       be told or another window may hold it); not reopened is a try that
       waits or the end of the tries, naming which.
       After the chain step, every tick runs the reaper (ADR-042 increment
       6, oracle.md "The reaper"): a Claude invariant launched in one of its
       own tmux sessions (invariant-<name>) whose invariant session is torn
       down or abandoned, idle, and kept by nothing (not typed into after
       the end, not the waiting window, not --keep-open, and for a torn-down
       session not oracle.chain.end_window; an abandoned session's window is
       ended whatever end_window says, ADR-042 ruling 10; a window whose
       session has no record is kept) is ended as the hand-over ends a window
       (SIGTERM, then SIGKILL after oracle.chain.kill_after seconds), then its
       tmux session. JSON adds "reaped": [{"project", "action", "detail"}],
       an action reaped or not reaped; text mode prints each as a REAP line.
       Each end it asks for is one line in <oracle home>/web/actions.log.

.. comp:: The oracle commands
   :id: COMP_CMD_ORACLE
   :part_of: COMP_CLI_MAIN

   The command group for the machine-wide oracle's commands (ADR-007, ADR-008,
   ADR-009); each command's contract is in this section.
