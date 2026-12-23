invariant oracle chain
======================

::

   invariant oracle chain parallel PROJECT [--entries Q<n>,...] [--limit N]
                          [--add Q<n>] [--off] [--to <signer>] [--dry-run] [--json]
   invariant queue add ... --parts <part> | queue parts Q<n> (<part>... | --clear)
                       (either also takes --unknown --why <line>)
   invariant session parts <part>... | --unknown --why <line>
   invariant session patch ask|offer|apply|decline|withdraw|list|show
   invariant session turn [--wait <minutes>] [--give-back | --show]
       Accepted (ADR-046 D2, D10, D14, D16, D22), not built. Run several of
       a project's queued entries side by side for one batch: asked at a
       terminal or signed on the oracle to switch on, add or raise, free to
       lower or switch off. An entry says beforehand which files it changes;
       a task that needs another's file sends it a patch; sessions land one
       at a time. That heavy runs wait for each other, in a batch or not, is
       built (`pipeline run`, on the page of the pipeline commands). A task that has not said which files it changes keeps its place,
       says them first with `session parts`, and is kept or put back.

   invariant oracle chain status [PROJECT] [--json]
   invariant oracle chain pause PROJECT [--reason "<line>"] [--json]
   invariant oracle chain resume PROJECT [--json]
   invariant oracle chain start PROJECT [--entry Q<n> | --item <id>] [--json]
       Built (ADR-027 increment 2; --item, increment 3; waits, increment 7,
       DEC_ADR_027_D69). `status` also lists each queued entry that waits,
       "Q220 waits on Q215 (queued), IDEA_081 (accepted)", and its JSON
       carries "waiting": [{"entry", "ref", "waits": [{"on", "state",
       "why"}]}] per project; a queue that cannot be read is said there. A
       bare `start` passes over a waiting entry as the chain does; --entry
       starts one anyway and prints which waits it overrides. Since ADR-038
       ruling 14 (DEC_ADR_038_D11, D12) a bare `start` walks as the
       hand-over does: an entry held by a loop above what it would start
       refuses it (exit 2), naming the loop, the wait to drop and --entry;
       a wait only lower entries can meet starts that dependency.
       Since ADR-038 ruling 15 (BUG_201, DEC_ADR_038_D22) a project's line
       opens with what the chain is: "PAUSED: <why>", "stuck: <why, and what
       happens next>", "starting", "running" or "idle". Stuck is said of a
       followed start whose window is not there: "stuck: the window of Q1
       IDEA_1 has been gone since <time>; the next try to reopen it,
       number 2, is at <time>", or, with no try left, what to run by hand. A paused chain
       whose job lost its window says both. JSON adds "status" ("paused",
       "stuck", "starting", "running", "idle") and "why" (the same words, or
       null) to each project; an idle chain with work to start says what it
       waits for: when it starts by itself, the open window that holds the
       queue, by name, the limit that withholds it, or that its starts did not
       come up ("idle: Q7 IDEA_9 is next, and waits while the window demo-x is
       open here"). Since ADR-046 increment 4 (DEC_ADR_046_D8) "current"
       and "landed" are lists in JSON, each start with its "lost". One start
       prints as before; with several the line counts them, "1 stuck, 2
       running: <why>; following 3 starts", and each has a line below it. The
       ledger is only
       as true as the watcher that keeps it, so a last line says when no
       watcher has written for three intervals, and JSON adds "watcher":
       {"stale", "age"}. PROJECT is matched as `projects remove`
       matches; one the index does not name, or a root that lost its
       manifest, is refused (exit 2). `status` prints each project's chain
       (every registered one, or PROJECT): paused and why, the start it
       follows, the day's starts against oracle.chain.daily_cap, and the
       machine's live chains against chain.machine_cap; a chain ledger that
       cannot be read exits 3 naming it. JSON: {"projects": [{"key", "name",
       "paused", "resumed", "current", "proposed", "started_today",
       "daily_cap", "starts"}], "machine_live", "machine_cap",
       "notices_owed"}. `pause` stops the project's chain until `resume`; one
       already paused keeps its first reason. `resume` lifts a pause, and a
       stop report made before it no longer pauses; it retries nothing, and
       one not paused says so; both exit 0. Since ADR-038 ruling 15 it also
       renews the three tries to reopen the followed job's window, and the
       starts of an idle chain that stopped trying (ruling 16), paused or
       not, and says so; JSON adds "renewed" (true or false). JSON: {"project", "paused"} and
       {"project", "was"}. `start` is the user's start, which accepts a
       proposal: the --entry named (a queued one, else exit 2), or the
       --item named (a ready backlog item no queue entry names, in any state,
       else exit 2: a backlog proposal accepted from the phone,
       DEC_ADR_027_D34), else the queue's first queued entry whatever its
       mode, else the backlog's first ready item no entry names; --entry and
       --item are exclusive. No limit holds it. It opens the window
       exactly as `oracle start-session` does, marks the entry started and
       records it as a chained start (by: user) the watcher follows. Refused
       (exit 2) with nothing to start, or while the project has a live
       chained window: a chained start the ledger follows, or a waiting
       window (a landed window whose hand-over was withheld), which the
       refusal names with `invariant session next` to run there (ADR-038
       ruling 1, increment 2). A launch that fails exits 1, and is marked
       failed as any failure is.
       JSON: {"project", "started": {"entry", "ref", "name", "pid"},
       "actions"}.
       Since increment 2b `status` also prints the plan's weekly usage
       against chain.weekly_usage_max and whether it holds the chain; JSON
       adds "usage": {"weekly", "five_hour", "read_at", "weekly_usage_max",
       "hold", "greenlight"} and "weekly_usage_max".
       Built (ADR-031 increment 1, D12, DEC_ADR_031_I1): each project's
       line says "N started today (M chained)" before its daily cap. N is
       the project's session records created on the machine's local day,
       torn-down and abandoned ones included, read through an inert store
       from its state root (a record written before `created` existed is
       not counted, and a root whose configuration does not load reads
       "?"); M is the ledger's starts that day, the number the daily cap
       still counts alone. JSON adds "sessions_today" (null for that root)
       and "chained_today" to each project; "started_today" stays.
       Built (ADR-046 D18, increment 5): while a heavy run is going on this
       machine, of any project, `status` says which, for how long, and who
       waits for it, each on a line of its own ("heavy runs: the tests of
       <task>, 2 minutes so far", "  waits: the build of <task>, 40 seconds
       so far"); JSON adds "heavy_runs": {"running", "waiting"}.

   invariant oracle chain greenlight [--json]
       Built (ADR-027 increment 2b, ruling 10, D25). Lets the chain go ahead
       while the plan's weekly usage cannot be read (no status line, or a
       reading older than 30 minutes), for the whole machine, until a fresh
       reading arrives. Refused (exit 2) while a fresh reading is at or over
       chain.weekly_usage_max; with nothing held, nothing is recorded (exit
       0). JSON: {"greenlit", "was"} or {"greenlit": false, "why"}.

   Withdrawn by ADR-038 increment 2 (DEC_ADR_038_D7): `oracle chain
   continue|retry|close` (the stall's verbs; the health check replaces the
   nudge) and `oracle chain consent|close-window|leave-open` (ruling 21's
   ask; a landed window that does not end itself is kept open for the
   user). argparse refuses each as an unknown verb (exit 2).

   invariant oracle chain yield PROJECT [--entry Q<n>] [--to N] [--json]
       Built (ADR-027 ruling 23, BUG_162, DEC_ADR_027_D74). Puts PROJECT's
       chained start back on the queue without counting a failure, stalled
       or not: its bound session must be work-free (still registered, with
       no worktree, branch, plan or files). It closes the window through
       close-host's checks (a window already gone is said), puts the same
       entry back queued at position N, else where it stands, records the
       start yielded and releases the session, then abandons the session
       ("yielded to the queue by the user"). No failed mark, no triage, no
       retry spent. --entry names the start, and is needed when the chain
       follows more than one; left out then, the refusal lists them
       (DEC_ADR_046_D8). Refused (exit 2), writing nothing: no chained start, no
       session bound yet, a session that did work (abandon it with `session
       transition --id ID abandoned`), or N outside the queue. JSON: {"project", "actions",
       "abandoned"}.
