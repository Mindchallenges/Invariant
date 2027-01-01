invariant oracle chain
======================

::

   invariant oracle chain parallel PROJECT [--entries Q<n>,Q<a>-Q<b>...]
                          [--limit N] [--to <signer>] [--dry-run] [--json]
   invariant oracle chain parallel PROJECT --add Q<n>... [--to <signer>]
   invariant oracle chain parallel PROJECT --limit N [--to <signer>]
   invariant oracle chain parallel PROJECT --off
       Built (ADR-046 increment 8, DEC_ADR_046_D10). Run PROJECT's queued
       entries side by side for one batch, at most N at a time (4): every
       one queued now, or those of --entries, and what they wait for. When
       the last one has landed the project runs one task at a time again.
       It prints the plan: which start first, which say their files first,
       which run by themselves at their place, what each of the others
       waits for, what joined and what was left out, how many tasks from
       the backlog may fill a free place, the sessions running by hand,
       what this machine measures now, and the entries that could be one
       session (`queue join`). --dry-run prints that and changes nothing.
       With a batch on, --add takes in further entries and --limit changes
       the limit. Switching on, --add and a higher limit need your yes:
       asked [y/N] at a terminal, no passkey and no name; anywhere else
       signed on the oracle page as a ruling is, --to naming the signer. A
       lower limit, --off and --dry-run take effect at once. Nothing running
       is ever ended: after --off nothing new starts, and the batch is over
       when the last one has landed. Refused (exit 2), writing nothing: no
       entry could be in it, a batch is on already, none is on (--add,
       --off), an entry that is not queued, --add or --off with another
       option, a limit under 2 or over this machine's cores, and a queue
       that changed since the plan was confirmed. A chain ledger that cannot
       be read exits 3. Not confirmed, not signed yet or declined: exit 1. JSON:
       {"project", "plan": {"entries": [{"entry", "ref", "how", "why"}],
       "joined", "left_out", "limit", "backlog", "by_hand", "machine",
       "offers"}, "written", "signed"}; for a batch that is on {"project",
       "batch", "written", "signed"}.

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
       mode, else the backlog's first ready item no entry names and the user
       did not dismiss (DEC_ADR_045_B287; by --item it is taken); --entry and
       --item are exclusive. No limit holds it. It opens the window
       exactly as `oracle start-session` does, marks the entry started and
       records it as a chained start (by: user) the watcher follows. Refused
       (exit 2) with nothing to start, or while the project has a live
       chained window: a chained start the ledger follows, or a waiting
       window (a landed window whose hand-over was withheld), which the
       refusal names with `invariant session next` to run there (ADR-038
       ruling 1, increment 2). A launch that fails exits 1, and is marked
       failed as any failure is. While a batch is on --entry names one of
       its entries, started where a place and its files are free, else
       refused with what holds it; without --entry it is refused, since the
       batch starts by itself (ADR-046 D7).
       JSON: {"project", "started": {"entry", "ref", "name", "pid"},
       "actions"}.
       Since increment 2b `status` also prints the plan's weekly usage
       against chain.weekly_usage_max and whether it holds the chain; JSON
       adds "usage": {"weekly", "five_hour", "read_at", "weekly_usage_max",
       "hold", "greenlight"} and "weekly_usage_max".
       Built (ADR-051 increment 1): under storage.starts_from it says how much
       is free and that nothing starts by itself ("space: only 44 GB are free
       on this machine, and nothing starts or is proposed on its own until 50
       are (storage.starts_from); a start by hand still runs"), and so does
       the line of each project whose next task waits. JSON adds "space":
       {"free", "holds_starts", "holds_runs"}, with free in GB or null.
       `oracle next` names it as the limit "space".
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
       While a batch is on (ADR-046 D21) a project's line opens "side by
       side, 3 of 4 places taken, 6 to go", and below it stand one line for
       each task that runs (`running`, `asks you`, `stuck`, `opening`,
       `looking`), what holds every start now (`waiting`), and each entry
       that does not run yet with why (`next`):
         running   Numbers without doubles, 24 minutes
         asks you  The ledger follows several starts, 2 hours
         looking   The Sphinx theme: which files it changes
         next      Heavy runs: waits for Numbers without doubles, which is
                   changing core/rules.py
       Switched off, the line reads "side by side, 1 of 4 places taken, 2
       entries stay on the queue", and each of these stands on a line that
       begins with `later` and says so. While the
       chain is paused or a limit holds it, the entry that is next says that
       it waits for that.
       JSON adds "batch" to the project: {"limit", "since", "by",
       "winding", "running", "to_go", "hold", "tasks": [{"kind", "entry",
       "ref", "seconds", "says"}], "passed": [{"entry", "ref", "kind",
       "why"}]}, and "batches", the last finished ones. A "hold" is {"kind",
       "why", "says"}: it says whether nothing new starts, or only the
       oracle starts nothing.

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
