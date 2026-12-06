.. _adr-031:

ADR-031 — A finished session ends its own window, and a window the user keeps no longer holds the chain
=======================================================================================================

.. dec:: A finished session ends its own window, and a window the user keeps no longer holds the chain
   :id: DEC_ADR_031
   :status: accepted
   :amends: DEC_ADR_027, DEC_ADR_027_D1, DEC_ADR_027_D15, DEC_ADR_018_D9, DEC_ADR_027_D5, DEC_ADR_027_D8, DEC_ADR_027_D10, DEC_ADR_027_D22, DEC_ADR_027_D30, DEC_ADR_027_D47, DEC_ADR_027_D53, DEC_ADR_027_D54, DEC_ADR_027_D59, DEC_ADR_027_D61, DEC_ADR_005, DEC_ADR_005_D7
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CLI_HOST_CLOSE, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_ATTENTION, COMP_ORACLE_STARTSESSION, COMP_CORE_MANIFEST, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CMD_QUEUE, COMP_DATA_AGENTS, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_CMD_ORACLE

   - **Status:** Accepted (2026-11-25). Rulings 1 to 13 are the user's:
     1 to 3 settled on IDEA_064 when it was filed, 4 to 12 the answers to the
     design interview of 2026-11-22, and 13 (the plan approved) the answer of
     2026-11-25. The design-pass readings, each marked as such, are confirmed
     by :ref:`ruling 13 <adr-031-ruling-13>`. Increments 1 to 5 are queued,
     one session each, in order. Increments 1 and 2 are built
     (:need:`DEC_ADR_031_I1`, :need:`DEC_ADR_031_I2`). Amended 2026-11-26
     by rulings 14 and 15 (IDEA_068): the landing closer ends the window the
     way a handoff does, with the person's prompt as its only guard
     (:need:`DEC_ADR_031_D15`, amending D4 and D5), and a window invariant
     launched closes itself when its Claude ends (:need:`DEC_ADR_031_D16`).
     Increment 6 builds both (:need:`DEC_ADR_031_I6`). Increment 3 is built
     (:need:`DEC_ADR_031_I3`): a session's follow-up goes on the queue by
     rank, and ``session handoff`` is deprecated and named by no shipped text.
     Increment 4 is built (:need:`DEC_ADR_031_I4`): the phone says a window
     is ending itself or still working, counts the windows kept open and the
     day's starts, and its card and sheet say the chain goes on beside a kept
     window. Increment 5 is built (:need:`DEC_ADR_031_I5`): a migration
     chore is queued in each other managed project still chaining through
     ``session handoff``, to run in that project's own session.
     Amended 2026-11-28 by rulings 16 to 21 (BUG_172): a chained session
     accounts for its brief before it lands, the chain marks its entry done
     only when the brief is met or the rest is carried, and an accepted
     record lands only when each of its increments is carried
     (:need:`DEC_ADR_031_D17` to :need:`DEC_ADR_031_D21`). Increment 7
     builds them and is built (:need:`DEC_ADR_031_I7`).
   - **Date:** 2026-11-22
   - **Supersedes:** nothing. Amends :ref:`ADR-027 ruling 7
     <adr-027-ruling-7>` and :ref:`ruling 21 <adr-027-ruling-21>`, with
     :need:`DEC_ADR_027_D5`, :need:`DEC_ADR_027_D8`,
     :need:`DEC_ADR_027_D10`, :need:`DEC_ADR_027_D22`,
     :need:`DEC_ADR_027_D30`, :need:`DEC_ADR_027_D47`,
     :need:`DEC_ADR_027_D53`, :need:`DEC_ADR_027_D54`,
     :need:`DEC_ADR_027_D59` and :need:`DEC_ADR_027_D61`; deprecates
     :need:`DEC_ADR_005` (``session handoff``) and reuses
     :need:`DEC_ADR_005_D7`'s closer for a second caller. Builds on
     :need:`DEC_ADR_030_D6` unchanged.

Context
-------

ADR-027 moved the choice of what runs next to the oracle: a finishing
session queues its successor and ends, and the watcher's chain step starts the
next queue entry once the project is free (ruling 7). "Free" means one at a
time: no live session and no live Claude window in the project
(:need:`DEC_ADR_027_D5`). A chained session that lands is torn down, but its
window stays open, and that window holds the project. Ruling 21 (IDEA_062)
lets the oracle close such a window: after 5 quiet minutes it types a
question into the tab, and closes the window when the session answers with
``invariant oracle chain consent --close``. A window the user typed into
after the teardown is the user's: it is never asked or closed, and it holds
the project until the user closes it.

On 2026-11-22 this stalled invariant's own chain. A landed window showed
"landed: users" in ``oracle chain status`` and three queued entries could
not start. Meanwhile another managed project rolled on without the stall,
because each of its finished sessions ran ``session handoff``, which opens
the next window and ends its own (:need:`DEC_ADR_005_D7`). That path is the
one ruling 7 retired for agents. It also bypasses the chain: its starts
honour no cap, follow no queue order, and are not counted, so chain status
showed no starts in that project on a day when several sessions ran.

The user asked for one built-in mechanism in which a finished session ends
its own window and the oracle starts the next queue entry, for every managed
project (IDEA_064).

Rulings
-------

Settled with the user on IDEA_064 (2026-11-22):

.. _adr-031-ruling-1:

**Ruling 1 — a final landing ends the window.** After a final landing (the
teardown of a session whose plan is complete) the session exits on its own.
Its consent to close is an engine record made at the landing, never read
from transcript text, and its window ends the way a handoff ends a window
(:need:`DEC_ADR_005_D7`'s closer). The oracle sees the window gone and starts
the next queue entry within seconds, under the chain's caps, queue order and
start count. The oracle still decides what runs next; ruling 7 stays in that
sense.

.. _adr-031-ruling-2:

**Ruling 2 — a window the user typed into stays open but stops holding the
chain.** A landed window the user typed into after the landing stays open
and is never closed, and it no longer counts against one at a time: the next
session starts beside it. This amends ADR-027 ruling 21 and "an open window
holds the chain".

.. _adr-031-ruling-3:

**Ruling 3 — one mechanism for every managed project.** A project still
chaining through ``session handoff`` moves to queue-and-end in its own
session, not in invariant's repository, and its hand-off instructions are
retired.

The user's answers to the design interview (2026-11-22):

.. _adr-031-ruling-4:

**Ruling 4 — telling a typed-into window apart.** The engine stamps the
person's prompt count (the attention record's ``prompts``) at the teardown,
and the closer checks it again just before it ends the host. A prompt after
the landing cancels the exit, and the window becomes the user's. Prompts made
during the session itself do not keep it open. In the user's words, also
"an ongoing prompt before landing so if the landing of the session's own job
came, but there are still tasks that are running it should wait for them to
land, and then session should not be closed automatically". So a window
with work still running at the landing (a turn in progress beyond the
landing's own, background tasks, a prompt the user sent) is never closed
automatically.

.. _adr-031-ruling-5:

**Ruling 5 — what ongoing work holds.** For that ongoing-work case, the chain
holds the project only until the running work finishes (the turn idle, no
background tasks). Then the window counts as the user's, stays open, and the
next session starts beside it.

.. _adr-031-ruling-6:

**Ruling 6 — bounds.** There is no cap on landed windows the user keeps; they
never hold the project. Only a landed chained window qualifies. A window the
user started by hand still holds its project as it does today. The machine
cap and the daily cap still bound starts.

.. _adr-031-ruling-7:

**Ruling 7 — ruling 21 becomes the fallback.** Ruling 21's quiet period, its
typed consent ask and its phone notice (Close, Leave open) are kept, as a
fallback only: for a landed chained window that did not end itself (the host
has no closer, the exit failed, the setting is off, a session older than
this record). How Leave open treats the chain is left to the design, weighed
against ruling 2 (:need:`DEC_ADR_031_D9`).

.. _adr-031-ruling-8:

**Ruling 8 — whose windows end themselves.** By default only a chained
session ends its own window; a session the user started by hand keeps its
window. It is configurable per project: ``oracle.chain.end_window: chained |
all | off``, default ``chained``. ``all`` includes hand-started sessions and
sessions a handoff opened; ``off`` ends none, and ruling 21's ask is then the
only way a landed chained window closes.

.. _adr-031-ruling-9:

**Ruling 9 — a follow-up goes on the queue by rank.** In the user's words:
"the handoff idea was something before we introduced the queue on Oracle and
then normal scenario there is no need for handoff by the session because
Oracle knows what to run next, but if session needs a follow up, which is
not in the queue, so the session can add a new queue [entry], which will get
prioritized according to its priority in the queue." Settled: a session's
follow-up is placed by the rank of its item (tier, priority, id:
:need:`DEC_ADR_027_D47`'s rule, ``core/queue.rank_key``) among the ranked
entries; hand-queued entries keep their places. A follow-up with no work item
(a free label) must name a priority (``--priority high|medium|low``) and is
placed as an item of that priority.

.. _adr-031-ruling-10:

**Ruling 10 — handoff is deprecated.** ``session handoff`` keeps working for
now, for the user's own use (context resets), marked deprecated, and is
removed in a later ADR once nothing uses it. No agent instruction and no
shipped template names it. A window a handoff opens is counted in chain
status and holds one at a time like any window started by hand.

.. _adr-031-ruling-11:

**Ruling 11 — chain status counts every start.** Chain status shows every
session started in the project ("N started today (M chained)"). The daily
cap counts chained starts only.

.. _adr-031-ruling-12:

**Ruling 12 — the model guard is unchanged.** Every new window keeps
ADR-030's forbidden-model guard: every launch goes through
``_open_claude_window`` with ``--model``, and is refused when the model is
forbidden (:need:`DEC_ADR_030_D6`). A self-exit opens no window.

The user's ruling of 2026-11-25, answering the question asked in another
session:

.. _adr-031-ruling-13:

**Ruling 13 — the plan is approved.** Asked to approve this record's plan,
the user chose "Approve and queue": the plan stands as written, and
increments 1 to 5 run in order, one session each. In the user's words:
"whenever the job in a session is done and the session is torn down, its
Claude window also exits, as part of the pipeline." The decisions and their
design-pass readings stand, among them the teardown as the consent
(:need:`DEC_ADR_031_D2`), the task that carries the landing
(:need:`DEC_ADR_031_D5`), Leave open no longer holding
(:need:`DEC_ADR_031_D9`), an untiered free label ranking last
(:need:`DEC_ADR_031_D10`) and "started" as a session record created that
day (:need:`DEC_ADR_031_D12`); ``oracle.chain.end_window`` defaults to
``chained`` (:need:`DEC_ADR_031_D3`).

The user's rulings of 2026-11-26 (IDEA_068), after BUG_164, BUG_166,
BUG_167 and BUG_168 kept the landing closer's wait from ever passing:

.. _adr-031-ruling-14:

**Ruling 14 — handoff-style, keep one guard.** After the final teardown the
window is ended after ``CLOSE_DELAY_SECONDS``, the way ``session handoff``'s
close ends its host, unless the person typed in the window since the landing.
That prompt count is the only guard: the background ledger, the carrier and
the turn state no longer decide it. The same-process checks (the same
``claude``, the same start, the same tty) still run before the signal. The
closer launches no successor; the oracle chains.

.. _adr-031-ruling-15:

**Ruling 15 — the window goes when its Claude ends, and not by the oracle.**
In the user's words: "After Claude window is closed, Oracle should close the
terminal window, which is useless, or kill it", and later: "Or if you have a
better way to kill it, do it that way. It should not be Exactly, on Oracle."
A window invariant launched closes itself when its Claude ends by any route
(the landing closer, a handoff, the person quitting, a crash), leaving no
"[Process completed]" tab and no idle shell. The terminal app sits behind a
port, Terminal.app first. The tab close in ``end_then_close_tab`` stays only
as the fallback for windows invariant did not launch.

The user's answers of 2026-11-28 to the design interview on BUG_172 (a
chained session landed part of its brief and its entry was marked done; an
accepted record's increments were on neither the queue nor the backlog):

.. _adr-031-ruling-16:

**Ruling 16 — a chained session says what of its brief landed.** A new verb,
``invariant session brief met``, or ``invariant session brief left "<one
line>" --carried-by <id>...``, recorded on the session; a gate,
``session.brief_accounted``, blocks before the merge until it is recorded.

.. _adr-031-ruling-17:

**Ruling 17 — an unaccounted remainder fails the entry, triaged without a
retry.** A chained session that landed with no account, or said it left
work and named nothing that carries it: its entry is marked failed and a
triage goes at the head of the queue, with no retry.

.. _adr-031-ruling-18:

**Ruling 18 — every chained session owes the account.** Every session a
started queue entry names, triage and reproduce sessions included.

.. _adr-031-ruling-19:

**Ruling 19 — an increment is named by a structured reference.**
``<record need id>#<increment>``, set with ``queue add --increment`` and on a
backlog item with ``item set``. The open entries already carrying increments
(Q155, Q156, Q215 to Q219) are given theirs.

.. _adr-031-ruling-20:

**Ruling 20 — built, deferred and dropped.** An increment is built when a
done queue entry names it or its row is marked Built; deferred when a
backlog item carries it; dropped only when its row cites a user ruling.

.. _adr-031-ruling-21:

**Ruling 21 — checked from now on, and backfilled once.** A record is
checked when a session declares it or changes its page. In this fix, once:
the built rows of every accepted invariant record are marked, and every
unbuilt increment found is queued as a proposal, never auto.

**Amended by** :ref:`ADR-027 ruling 24 <adr-027-ruling-24>` (the user,
2026-12-02: "stop putting proposals"): a backfill like this one queues each
unbuilt increment as a normal entry, or leaves it on the backlog; it never
queues a proposal. The entries this backfill wrote (Q223 to Q235) are normal
entries on the queue today.

Decisions
---------

.. dec:: The engine records the landing, the CLI schedules the exit through a host seam, the oracle follows
   :id: DEC_ADR_031_D1
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CLI_HOST_CLOSE, COMP_ORACLE_CHAINSTEP

   Each part has the owner ADR-027 D9 and ADR-007 already give its kind:

   - **The consent is an engine record.** ``domains/session`` writes the
     landing record on the session record, in the teardown's own save
     (:need:`DEC_ADR_031_D2`). It names no host and no model: a host session
     id, a prompt count, task ids and a few words.
   - **The exit is the CLI's, through a host seam.** ``cmd_session_teardown``
     asks the seam ``_landing_closer`` for the host that ran it. For Claude
     Code that is the process ``CLAUDE_PID`` names, ended by
     ``cli/host_close``'s detached closer (:need:`DEC_ADR_031_D4`,
     :need:`DEC_ADR_031_D5`). ``CLAUDE_PID``, the Terminal tab and the
     per-process records stay in ``hosts/claude_code_launch`` and in
     ``cli/host_close``'s ``claude_code_seams``, where they are today.
   - **The oracle follows.** The chain step reads the landing record through
     an inert store, as ``chain.session_landed`` reads the teardown's
     heartbeat today, and acts on what it says (:need:`DEC_ADR_031_D6` to
     :need:`DEC_ADR_031_D9`). It writes no project record and types nothing
     on this path.
   - No arrow is added: ``domains/`` imports neither ``oracle/`` nor
     ``hosts/``; the CLI reads the attention record (``oracle/attention``)
     and hands the counts down as values; ``oracle/`` imports no host. The
     exit does not need the oracle to be running.

.. dec:: A final teardown writes the landing record, the consent the closer acts on
   :id: DEC_ADR_031_D2
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_ORACLE_ATTENTION

   *The design pass's reading of ruling 1's "recorded at the landing": the
   command is ``session teardown`` itself, the one the compliance-reviewer
   already runs in FINAL mode (Phase 8d), so no agent text changes for it.*

   - ``invariant session teardown`` on a session whose plan is complete (no
     open deliverable, or no plan: :need:`DEC_ADR_027_D1`'s "done") writes
     ``landing`` on the session record in the same save that moves it to
     ``torn_down``. A teardown with a deliverable open (only a forced merge
     gets there) writes none: that session did not finish, and it ends no
     window.
   - ``landing`` holds: ``at`` (the teardown's epoch, the ``heartbeat`` it
     stamps); ``host`` (the bound host session id); ``prompts``, the person's
     prompt count from the host's attention record at that moment, ``null``
     when the record cannot be read; ``background``, the ids of the open
     entries in that record's background ledger, ``null`` likewise;
     ``carrier``, the work that ran the teardown (``main`` for the window's
     own turn, ``task`` with its id for a background task, ``null`` while
     unknown), supplied by the host (:need:`DEC_ADR_031_D5`); ``exit``,
     what was decided (:need:`DEC_ADR_031_D3`): ``scheduled``, ``kept_open``
     (``--keep-open``), ``no_closer`` (no host the seam can end), ``off`` (the
     setting) or ``not_chained``; ``wait``, the bound of
     :need:`DEC_ADR_031_D5` in seconds; and ``outcome`` and ``outcome_at``,
     ``null`` until the closer writes them.
   - ``--keep-open`` on ``session teardown`` opts one landing out, as on
     ``session handoff``. It records ``kept_open``, so a chained window that
     did not end itself still meets ruling 21's fallback.
   - The landing's own work is not ongoing work: the turn that ran the
     teardown, and the background task that carried it when the landing runs
     in one (the compliance-reviewer usually does). Its prompt is already in
     the stamp, and its end is what the closer waits for.
   - The record is kept across builds that predate it by the round-trip
     contract (BUG_061), as ``handoffs`` and ``reports`` are.
   - *Weighed against:* a new command the reviewer runs after the teardown
     (one more step an agent can forget), and recording the consent in the
     chain ledger (a project with no oracle running still ends its window, and
     the oracle is a reader of session records, not their writer).

.. dec:: Whose landing schedules an exit is oracle.chain.end_window, judged at the teardown
   :id: DEC_ADR_031_D3
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CORE_MANIFEST, COMP_CMD_SESSION, COMP_ORACLE_CHAINSTEP

   - ``oracle.chain.end_window`` is ``chained`` (the default), ``all`` or
     ``off`` (ruling 8). ``oracle.chain.end_window_wait`` is minutes, a number
     above 0, default 10 (:need:`DEC_ADR_031_D5`). Anything else is refused at
     load. Both are per project, read at the teardown into the landing record,
     so a change applies from the next landing (as :need:`DEC_ADR_027_D60`'s
     numbers are).
   - **Chained** is a fact of the chain ledger: the session is the one bound
     to its project's ``current`` chained start (:need:`DEC_ADR_027_D15`).
     The teardown command reads the ledger without its lock
     (``chainstep.read_ledger``, as ``oracle next`` reads it). A ledger that
     cannot be read, or no oracle home, reads as not chained, so under
     ``chained`` nothing is ended: it errs toward an open window.
   - ``all`` schedules the exit for every final landing: chained,
     hand-started and handoff-opened sessions alike. ``off`` schedules none.
   - *The design pass's reading:* the setting is the project's, under
     ``oracle.chain``, because the windows it ends are the chain's to count;
     the machine's user configuration may set it for every project in the
     usual layering.

.. dec:: The exit is a host seam; Claude Code's is the handoff's detached closer on CLAUDE_PID
   :id: DEC_ADR_031_D4
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CMD_SESSION, COMP_CLI_HOST_CLOSE, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   *Amended by* :need:`DEC_ADR_031_D15` *(ruling 14): the closer no longer
   waits for the landing's own work; its one guard is the prompt count. By*
   :need:`DEC_ADR_031_D16` *(ruling 15), the tab close is skipped for a
   window invariant launched, which closes itself.*

   - ``_landing_closer`` is a seam beside ``_handoff_closer``, which the suite
     replaces for every test, so no test ends a process. It answers the host
     to end, or none. For ``host.kind: claude_code`` it is the process
     ``CLAUDE_PID`` names (``claude_code_launch.HOST_PID_ENV``), accepted only
     when ``ps`` names it ``claude`` and its host session is the landing's
     ``host``. A subagent's shell call (the compliance-reviewer's) carries its
     window's ``CLAUDE_PID``, so the reviewer's teardown names the window that
     ran it.
   - With a host to end, the command starts ``cli/host_close`` as a detached
     process (``DetachedCloser``, its own session, none of the command's
     streams) in a new landing mode, handing it the pid, the session and its
     state root, the stamp and the wait. It prints one line saying the window
     will end once the landing's own work is over, and how to keep it (``--keep-open``).
   - No host to end (no ``CLAUDE_PID``, a pid that is not ``claude``, another
     host session, a host kind with no closer) records ``no_closer`` and ends
     nothing. A chained window then meets ruling 21's fallback.
   - The end itself is :need:`DEC_ADR_005_D7`'s, as amended by BUG_100: the
     same-process check (still ``claude``, the same start, the same tty), then
     ``closehost.end_then_close_tab``. Over Remote Control or outside
     Terminal.app, Claude ends and the window is left as the handoff leaves it.
   - **The model guard (ruling 12).** A self-exit opens no window, so it meets
     no model. Every window the chain opens next still goes through
     ``_open_claude_window`` with ``--model``, and a forbidden one is refused
     (:need:`DEC_ADR_030_D6`), unchanged.

.. dec:: The closer waits for the landing turn to end, checks the stamp again, and only then ends the host
   :id: DEC_ADR_031_D5
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CLI_HOST_CLOSE, COMP_ORACLE_ATTENTION, COMP_ORACLE_SIGNALS, COMP_DOMAINS_SESSION

   *Superseded in its waiting by* :need:`DEC_ADR_031_D15` *(ruling 14,
   2026-11-26). What follows is kept as the record of increment 1's closer:
   the stamp's* ``background`` *and* ``carrier`` *are still written, the
   outcome words are still read, but the closer no longer waits on the
   ledger, the carrier or the turn state, and no longer writes*
   ``ongoing``.

   The closer runs in the CLI layer, so it may read ``oracle/attention`` and
   ``oracle/signals``; it judges the window with ``signals.turn_state`` over
   the host's own attention record and per-process record, the one answer
   every reader uses (BUG_087). It waits at least
   ``claude_code_launch.CLOSE_DELAY_SECONDS`` (the hook budget of
   :need:`DEC_ADR_005_D7`), then looks every few seconds until ``wait``
   (``oracle.chain.end_window_wait``) has passed. It writes exactly one
   ``outcome`` on the landing record, through ``domains/session`` as a
   standstill write (the shape :need:`DEC_ADR_005_D6` gave a consumed note):

   **Telling the landing's own work from other work** (rulings 4 and 5).
   The engine only stamps and compares; the host supplies the facts:

   - The stamp (:need:`DEC_ADR_031_D2`) holds the ids of the background
     entries open at the teardown. The ``carrier`` says which of them, if
     any, carried the landing. The host adapter writes it on the landing
     record from the hook that saw the teardown's shell call, through
     ``domains/session``, within that hook's budget and so before the closer's
     first look. For Claude Code that is ``PostToolUse`` of the call: a
     subagent's call carries ``agent_id``, which the adapter keys its
     background ledger entry by, so the carrier is that entry (``task``); a
     call with no ``agent_id`` is the window's own turn (``main``). Proving
     that the entry and the call name the same id is increment 1's.
   - **Other work at the landing** is every stamped entry except the
     carrier's: all of them for ``main``, all but one for ``task``. A
     carrier that is ``null`` at the first look, or names an entry the stamp
     does not hold, is unknown, and then every stamped entry counts as other
     work: a doubt keeps the window open. A landing with no entry open needs
     no carrier.
   - **Waiting for the landing's own work.** The closer waits until the
     carrier's entry has left the background ledger (for ``task``) and the
     window's turn is idle: the parent's turn that the task's completion
     notice starts, in which it relays the report, is the landing's too. A
     completion notice is never counted as the person's prompt (the
     attention record counts only the person's turns), so it neither cancels
     the exit nor needs a carve-out.
   - **Other work after the landing** is whatever is open once the
     landing's own work is over: a background entry the stamp did not hold
     (the parent started more work), a permission prompt or a question, or a
     turn still running when ``wait`` runs out.

   +-------------+-------------------------------------------------------------+
   | Outcome     | When                                                        |
   +=============+=============================================================+
   | ``users``   | at any look, the prompt count is above the stamp: the       |
   |             | person typed after the landing (ruling 4); nothing is ended |
   +-------------+-------------------------------------------------------------+
   | ``ongoing`` | other work at the landing; or, once the landing's own work  |
   |             | is over, other work after it; or the landing's own work not |
   |             | over when ``wait`` runs out. Nothing is ended (ruling 4)    |
   +-------------+-------------------------------------------------------------+
   | ``unread``  | the stamp was ``null``, or the attention record cannot be   |
   |             | read at a look: nothing proves the window is free, so       |
   |             | nothing is ended                                            |
   +-------------+-------------------------------------------------------------+
   | ``ended``   | the landing's own work is over, the turn is idle (not busy, |
   |             | not waiting, no background work), the prompt count equals   |
   |             | the stamp when read again immediately before the signal,    |
   |             | and the process is still the same ``claude``: the host is   |
   |             | ended and its tab closed                                    |
   +-------------+-------------------------------------------------------------+
   | ``failed``  | the end raised, or the process was no longer the same one   |
   +-------------+-------------------------------------------------------------+

   - Every doubt keeps the window open: an unreadable record, an unknown
     carrier beside open work, an unknown liveness, a reused pid. Nothing here
     ever ends a window because a read failed.
   - The two reads of the count (the last look and the one just before the
     signal) leave a gap of well under a second in which a prompt sent cannot
     be seen. That is the risk :need:`DEC_ADR_027_D55` already took for
     someone typing without sending.
   - *The design pass's reading:* at most one task carries a landing, so the
     carrier names one entry. A host that cannot name it still ends a window
     whose landing ran with nothing else open; with work open, it keeps the
     window, and ruling 21's fallback or :need:`DEC_ADR_031_D8` settles it.

.. dec:: The chain step follows the landing record, and a window gone after its own exit is not a failure
   :id: DEC_ADR_031_D6
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN

   - The tick that marks a chained start done (:need:`DEC_ADR_027_D53`) reads
     the session's landing record (``chain.session_landing``, the inert read
     ``chain.session_landed`` already makes, widened to return the record)
     and puts it on ``landed`` as ``exit``. Two states join ruling 21's:
     ``ending`` (an exit scheduled, no outcome yet) and ``ongoing``; one
     outcome joins ``landings``: ``ended_itself``.
   - **Ending.** The step asks nothing and types nothing. The window gone
     after an ``ended`` outcome ends the landing ``ended_itself`` on that
     tick, with no ``GONE_SECONDS`` wait, so the next start comes on the next
     tick under the usual limits (ruling 1's "within seconds"). A window gone
     with no outcome yet ends ``ended_itself`` after ``GONE_SECONDS``, as
     today's ``gone``. Both release the session (:need:`DEC_ADR_027_D30`) and
     say so with a silent notice.
   - **Not D15's failure.** :need:`DEC_ADR_027_D15`'s window-gone failure
     judges only the ``current`` start, and only while its session is not
     torn down: once the session row is gone, ``chain.session_end`` reads the
     record first and a teardown with the plan complete is ``done``. A
     self-exit always follows the teardown, so it is followed under
     ``landed`` and can never be read as that failure. A window that dies
     before its teardown is that failure still, unchanged.
   - **The other outcomes.** ``users`` moves the window to ``kept``
     (:need:`DEC_ADR_031_D7`); ``ongoing`` is :need:`DEC_ADR_031_D8`'s;
     ``unread``, ``failed``, and an exit never scheduled (``kept_open``,
     ``no_closer``, ``off``, a session with no landing record) take ruling
     21's fallback from ``watching`` (:need:`DEC_ADR_031_D9`).
   - **A closer that never answered.** ``ending`` with no outcome once
     ``wait`` plus 120 s has passed since the landing (the closer died, the
     Mac slept) is the fallback too: ``watching``, then the ask once quiet.
   - The step keeps reading the person's prompts on every landed window, as
     :need:`DEC_ADR_027_D54` does: a prompt after the landing makes an
     ``ending`` window the user's even before the closer looks.

.. dec:: A window the user keeps is listed in the ledger's kept and holds nothing
   :id: DEC_ADR_031_D7
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_STARTSESSION, COMP_CMD_ORACLE

   - The project's ledger gains ``kept``: one record per landed chained
     window the user keeps (``session``, ``host``, ``name``, ``pid``,
     ``since``, ``why``: ``users``, ``ongoing`` once its work finished, or
     ``left_open``). The landing ends with that outcome in ``landings``, so
     ``landed`` is free for the next start's landing.
   - One at a time skips a live host that ``kept`` names, in the step and in
     ``oracle next`` alike: ``startsession.open_windows`` takes the hosts to
     pass over, as the step's session rule passes over ``released``
     sessions. A kept record leaves when its window is seen gone for
     ``GONE_SECONDS``.
   - **No cap** (ruling 6). The machine cap counts chained starts being
     followed (``current``), which a kept window is not, and the daily cap
     counts starts, which it is not either.
   - **Only landed chained windows** (ruling 6). A window started by hand, by
     ``start-session`` or by a handoff, holds its project as before, also
     under ``end_window: all``: that setting ends such a window, it does not
     release one the user keeps.
   - **A session started in a kept window holds.** If the user runs
     ``invariant session start`` there, its live session row holds the
     project under :need:`DEC_ADR_027_D5`'s session rule like any live
     session; the kept record only stops the window itself from holding.
   - Amends :need:`DEC_ADR_027_D5`'s "or a live Claude window, however it was
     started" and :need:`DEC_ADR_027_D30`'s "a live Claude window still holds
     the project, whoever's it is" for these windows only.

.. dec:: Ongoing work holds the project until the window is idle, then the window is the user's
   :id: DEC_ADR_031_D8
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_SIGNALS

   - A landing whose outcome is ``ongoing`` is followed in the ``ongoing``
     state, and it holds the project under one at a time while its window
     lives (ruling 5). The step never asks it, never types into it and never
     closes it.
   - The first tick whose row reads ``turn_state`` ``idle`` (not busy, not
     waiting on the person, no background work) moves it to ``kept`` with
     ``why: ongoing``, and the chain goes on beside it. A prompt the user
     sends meanwhile changes nothing until the window is idle: the running
     work is what holds.
   - A window gone while ongoing ends the landing ``gone``, and the chain goes
     on.
   - An attention record that cannot be read while ongoing is
     :need:`DEC_ADR_027_D54`'s ``unread``: the notice goes to the user, and
     the window holds until the user answers (:need:`DEC_ADR_031_D9`).
     *The design pass's reading:* an unreadable window errs toward an open
     window and a waiting chain, never toward a close and never toward two
     sessions working in one project unseen.

.. dec:: Ruling 21 is the fallback; Leave open, like the user's window, stops holding
   :id: DEC_ADR_031_D9
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINSTEP, COMP_CMD_ORACLE

   - A landed chained window that did not end itself (:need:`DEC_ADR_031_D6`'s
     list) is followed exactly as :need:`DEC_ADR_027_D53` to
     :need:`DEC_ADR_027_D60` say: quiet ``close_ask_after`` minutes, the typed
     ask, consent and the close, the notice with Close and Leave open. While
     it is watched, asked, consented, closing or notified it holds the
     project, as today: the oracle still expects to settle it.
   - **The user's window** (:need:`DEC_ADR_027_D54`'s ``users``) moves to
     ``kept``: it is never asked and never closed, and it no longer holds
     (ruling 2). Its one notice now says the chain goes on beside it.
   - **Leave open stops holding** (*the design pass's reading, confirmed by
     ruling 13*). Ruling 6 says the windows a user keeps never hold, and
     Leave open is the user keeping a window by an explicit answer, which is
     stronger evidence than a typed prompt. So ``leave-open`` moves the window
     to ``kept`` with ``why: left_open``, and the chain goes on beside it.
     Holding it would leave the fallback the one path that still stalls the
     chain on a window the user chose to keep.
   - An unanswered notice still holds, until Close or Leave open: the user
     has not chosen, and the window may be working.
   - Amends :need:`DEC_ADR_027_D54` (the user's window "holds the
     project") and :need:`DEC_ADR_027_D59` (Leave open "holds its project
     until the user closes it").

.. dec:: A session's follow-up goes on the queue by rank; a free label names its priority
   :id: DEC_ADR_031_D10
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CMD_QUEUE, COMP_ORACLE_CHAIN

   - ``invariant queue add`` run by a session (``added_by`` the session's id,
     :need:`DEC_ADR_027_D2`), with no ``--at``, places the entry by rank: before
     the first **queued ranked** entry that ranks after it, else at the end,
     :need:`DEC_ADR_027_D47`'s rule through ``core/queue.rank_key``. Ranked
     entries are the mirror's (``added_by: backlog``) and the ones placed by
     rank (``placed: rank`` on the entry). Hand-queued entries (``added_by:
     user``), the oracle's, and started, done and failed entries are never
     moved and never ranked against.
   - A work-item ``ref`` ranks by its item's tier, priority and id, read from
     the main checkout's backlog (or the store), as the mirror reads it. An
     item the main checkout does not hold yet (filed in the session's
     worktree) ranks as its ``--priority`` says, else last.
   - A free label from a session is refused (exit 2, nothing written) without
     ``--priority high|medium|low``. It ranks as an item of that priority,
     its tier taken from ``--tier N`` when given, else from the item it
     ``--serves``, else none, and an equal rank goes behind the entries
     already there. *The design pass's reading:* a free label with no tier
     ranks after every tiered item, as :need:`DEC_ADR_027_D12` ranks a
     missing tier; ``--tier`` or ``--serves`` places it among them. The
     entry keeps ``rank: {tier, priority}`` so the mirror places later items
     around it.
   - ``--at N`` from a session still places the entry exactly there, and it
     is then a hand-placed entry: the ruling's "by rank" is the default, not
     a ban. A user's ``queue add`` (no session bound) appends, as
     :need:`DEC_ADR_027_D10` says.
   - The mirror ranks a new item against the session-placed entries too, so
     an item and a follow-up of the same rank keep their order by id.
   - Amends :need:`DEC_ADR_027_D8` and :need:`DEC_ADR_027_D22` (the
     successor under ``THEN:`` is placed by rank, not appended),
     :need:`DEC_ADR_027_D10` (the append default, for a session's entry) and
     :need:`DEC_ADR_027_D47` (the ranked entries).

.. dec:: session handoff is deprecated, and no shipped text names it
   :id: DEC_ADR_031_D11
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CMD_SESSION, COMP_DATA_AGENTS, COMP_CORE_MANIFEST

   - ``invariant session handoff`` keeps working unchanged, for the user's own
     context resets (ruling 10). It prints one line on stderr before it acts:
     deprecated, a successor goes on the queue (``invariant queue add``), and
     the oracle starts it. ``--help`` says the same. It exits as before.
   - No shipped agent, skill or template names ``session handoff``: the
     compliance-reviewer's successor paragraph loses its "or ``invariant
     session handoff``", and any other shipped mention goes. A test reads the
     shipped data and fails on the name.
   - A window a handoff opens is a window started by hand: it holds its
     project under one at a time (:need:`DEC_ADR_027_D5`, unchanged) and is
     counted in chain status (:need:`DEC_ADR_031_D12`). Under ``end_window:
     all`` its final landing ends it as any other.
   - :need:`DEC_ADR_005_D7`'s closer stays, and now has two callers: the
     handoff and the landing (:need:`DEC_ADR_031_D4`).
   - Removing the command is a later ADR, once no managed project's
     instructions use it (ruling 3, :need:`DEC_ADR_031_D14`).
   - Amends ADR-027 ruling 7 and :need:`DEC_ADR_027_D8` ("``session handoff``
     keeps its meaning for the user") and :need:`DEC_ADR_005`.

.. dec:: Chain status counts every session started in the project; the daily cap counts chained starts
   :id: DEC_ADR_031_D12
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CMD_ORACLE, COMP_ORACLE_CHAINSTEP, COMP_DOMAINS_SESSION

   - ``oracle chain status`` shows "N started today (M chained)" per project.
     N is the project's sessions whose record was created on the machine's
     local day, read by the CLI through an inert store from the project's
     state root (torn-down and abandoned records included); M is the
     ledger's starts that day, the number :need:`DEC_ADR_027_D16`'s daily cap
     already counts. ``--json`` gives both, ``sessions_today`` and
     ``chained_today``.
   - The daily cap still counts M only (ruling 11). A project that chains
     through handoff shows its true starts in N with M at 0, which is what
     IDEA_064 found.
   - *The design pass's reading:* "started" is an invariant session started
     (its record created), not a window opened, since a window with no
     session leaves no record to count after it closes.

.. dec:: The phone says a window ended itself, and that a kept window lets the chain go on
   :id: DEC_ADR_031_D13
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL

   The words, settled here and written into :doc:`oracle-panel.md
   </architecture/oracle-panel>` when increment 4 builds them; no new screen,
   component or action (ADR-027 ruling 16):

   - The chain read carries ``landed``'s new states and the project's
     ``kept`` count, and the two counts of :need:`DEC_ADR_031_D12`.
   - **Now, while the chain follows no start**: "Landed · ending its own
     window" (``ending``); "Landed · work is still running in its window; the
     chain waits until it finishes" (``ongoing``). A window that ended itself
     is no longer shown.
   - **The kept window** is no longer shown on Now, since it holds nothing.
     The project's chain line adds " · N windows kept open" when nonzero.
   - **The Window open card** (fallback only): its note becomes "Close ends
     it; Leave open keeps it, and the chain goes on beside it." Its whys are
     unchanged. The "It landed, and its window still holds the project." why
     goes, since the user's window holds nothing.
   - **The Leave open sheet** says "The chain goes on beside it."
   - **What is going on** gains "N started today (M chained)".
   - Amends :need:`DEC_ADR_027_D61`.

.. dec:: Each other managed project moves to queue-and-end in a session of its own
   :id: DEC_ADR_031_D14
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_DATA_AGENTS

   - Ruling 3's migration is a chore per managed project, queued in that
     project (``invariant queue add --project <name>``) and run in its own
     session, never in this repository. Its brief: retire the project's
     instructions that tell a session to hand off (its instruction files, its
     briefs, its memory), re-render its agents (``invariant agents
     install``), and check that its chain status counts its starts.
   - This repository records no other project's name, instructions or
     content: the chore's brief is written when it is queued, in the project
     it serves.
   - Until a project has moved, its handoff windows hold its project as any
     window started by hand (:need:`DEC_ADR_031_D11`), and its chain status
     counts them.

.. dec:: The landing closer ends the window after the handoff's delay, unless the person typed since the landing
   :id: DEC_ADR_031_D15
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_031_D4, DEC_ADR_031_D5
   :affects: COMP_CLI_HOST_CLOSE, COMP_CMD_SESSION, COMP_DOMAINS_SESSION, COMP_ORACLE_CHAINSTEP

   Ruling 14. The scheduling side of :need:`DEC_ADR_031_D2` to
   :need:`DEC_ADR_031_D4` is unchanged: the same landing record, the same
   ``exit`` words, the same ``_landing_closer`` seam, the same detached
   process and the same host the seam accepts. Only what the detached
   closer does once started changes:

   - **One wait, then one decision.** It sleeps
     ``claude_code_launch.CLOSE_DELAY_SECONDS``, the delay the handoff's
     closer uses (:need:`DEC_ADR_005_D7`), past the budget of the hook that
     records the teardown's shell call. It then reads the window's attention
     record once. A prompt count above the stamp is ``users``: nothing is
     ended. A stamp that is ``null``, or a record that cannot be read or is
     missing, is ``unread``: nothing is ended, a doubt still keeps the window.
   - **The checks before the signal.** The prompt count is read again
     immediately before the signal (the same gap D5 already accepted), and the
     process must still be the same ``claude``: the same pid, start and tty
     ``ps`` described when the closer started. A process gone or changed is
     ``failed``. Then ``end_then_close_tab`` (as amended by
     :need:`DEC_ADR_031_D16`), and ``ended``; whatever it raises is
     ``failed``.
   - **The ledger wait is retired.** The closer no longer reads the background
     ledger, the ``carrier`` or ``signals.turn_state``, and never writes
     ``ongoing``. Its loop of looks (``LOOK_SECONDS``) goes with it. The code
     that served only that wait in ``cli/host_close`` is removed, not kept
     behind a flag: the oracle's own attention readings
     (``signals.turn_state``, the chain step's ``ongoing`` state for an older
     record) are separate code and stay. The stamp's ``background`` and the
     host hook's ``carrier`` are still written, as facts on the record that
     nothing decides on, so the record's shape and BUG_061's round trip are
     unchanged.
   - **``end_window_wait`` stays, for the chain step only.** It is still
     stamped as ``wait``; the chain step's bound (``wait`` + 120 s before an
     ``ending`` window falls back to watching, :need:`DEC_ADR_031_I2`) still
     reads it. The closer no longer does: its whole run is
     ``CLOSE_DELAY_SECONDS`` and the end's own bounded wait. The landing
     order keeps its five arguments, so a closer started by an older build
     still reads.
   - **No successor.** The closer opens no window; the chain step starts the
     next queue entry when it sees the window gone (:need:`DEC_ADR_031_D6`),
     under the usual limits and ADR-030's model guard (ruling 12).

   **Why cutting off background work after a final teardown is fine.** A
   final teardown runs only when the session's plan is complete: every
   deliverable is marked, the work is committed, merged onto the base branch
   and the worktree and branch are gone. What can still be running is the
   landing's own tail (the reviewer's hand-back, the parent's turn relaying
   its report) or work the session started and did not need to land. The
   first is already on record: the reviewer's report is in its transcript and
   the session record, the commit is in the history, and the chain step's
   ledger says how the window ended. The second cannot change what landed,
   because the worktree it would write to is gone, and any follow-up the
   session wanted is on the queue (:need:`DEC_ADR_031_D10`), not in a
   running task. The one thing a cut cannot recover is the person's own
   attention, and the prompt guard keeps exactly that: a window anyone typed
   into after the landing is never signalled. Waiting on the ledger instead
   bought nothing that guard does not, and in practice never passed (BUG_164,
   BUG_166, BUG_167, BUG_168), stalling every chained landing.

   - *Weighed against:* keeping the wait with a shorter bound (still stalls
     on a stale or unreported entry, the class the four bugs show); keeping
     the wait code for the oracle's use (the oracle already has its own
     ``turn_state`` reading, and a second copy in the CLI is dead weight).
   - BUG_168's landing symptom (a stale ledger entry holding the window) is
     gone with the wait; its other readers (the chain step's ``ongoing``,
     the panel) are its builder's to judge.

.. dec:: A window invariant launched closes itself when its Claude ends, through a terminal-app port
   :id: DEC_ADR_031_D16
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_031_D4, DEC_ADR_005_D7
   :affects: COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_CLI_HOST_CLOSE, COMP_ORACLE_CLOSEHOST

   Ruling 15. Today the typed line ``exec``-s ``/bin/sh <launch file>``, so
   the tab's own shell is gone and the tab's processes end with the launch
   file (IDEA_035). What is left is Terminal's: under a profile whose "when
   the shell exits" is "don't close" (Basic is), the tab stays as "[Process
   completed]". The fix is the launch file's, not the oracle's, and it does
   not touch the person's profiles.

   - **The port.** ``hosts/`` gains a terminal-app port,
     ``TerminalTabs`` (``patterns.rst#gof.strategy``; Terminal.app's adapter
     first), with two operations: *arm* (what a launch file runs, while it
     still holds its tty, to name its own tab and close it once the tab is
     empty) and *close by tty* (the existing ``TerminalTabCloser``, kept as
     the fallback). ``TerminalLauncher`` and the tab closer move behind it;
     ``plan_launch`` asks the port for the launch file's last lines rather
     than writing Terminal knowledge into the script itself. A host kind
     with no terminal port (or a platform that is not macOS) gets no lines,
     and its windows behave as today.
   - **How the tab closes itself (Terminal.app).** After ``claude`` returns,
     and after the pause below, the launch file runs the port's arm helper in
     the foreground, with its tty. While the launch file still holds that tty
     (so the tty cannot belong to anyone else), the helper asks Terminal for
     the ``id`` of the window whose tab is on it, and for the tab's place in
     that window. It then starts a detached child in a session of its own
     (``start_new_session``, no controlling terminal, none of the file's
     streams), so the child is not one of the tab's processes and does not keep the
     tab busy. The launch file then exits 0; the login process goes
     with it and the tab is empty. The child asks Terminal, every
     ``TAB_POLL_SECONDS`` for up to ``TAB_SETTLE_SECONDS``, to close the tab
     only if it is still in the window with that ``id``, still on that tty,
     and has no process left (not ``busy``); a window with that tab alone
     closes whole. Window ids are not reused while Terminal runs, so a tty
     reused by another window's tab is never touched; a tab of the same
     window that took the tty would have its own shell, so it is ``busy``
     and left alone. Any other answer (Terminal not running, not allowed,
     no such window) leaves the window as today, with nothing raised.
   - **Any route.** The helper runs after ``claude`` returns however it
     ended: the landing closer's or a handoff's SIGTERM, the person quitting,
     a crash. Only a tab whose ``/bin/sh`` itself was killed (the person
     closed the tab, which ends it anyway) never runs it.
   - **The pause is narrowed to start-up failures.** The launch file pauses
     with ``LAUNCH_PAUSE`` only when ``claude`` exited non-zero (up to 128)
     within ``LAUNCH_PAUSE_SECONDS`` (30) of starting: a start-up error
     that should stay readable. A later non-zero exit (a crash mid-session)
     does not pause. After a pause, Return closes the tab the same way. A
     launch file that could not enter the checkout ran no ``claude``, prints
     ``LAUNCH_NO_CHECKOUT`` and keeps its window, as before (BUG_129).
   - **The typed line marks the window.** The typed line sets
     ``INVARIANT_TAB=self_closing`` through its ``env`` prefix, which
     ``claude`` inherits. ``end_then_close_tab`` reads it from the process's
     environment (``process_environment_markers``, the IDEA_035 reader)
     BEFORE the signal, while the process exists: a self-closing window gets
     no tab close from the closer, whose last line says the tab closes
     itself. Any other window (started by hand, an older launch file, an
     environment that cannot be read) gets today's tab close unchanged, the
     fallback for windows invariant did not launch. This applies to all
     three callers: ``oracle close-host``, the handoff's closer and the
     landing closer.
   - **The oracle does nothing new.** No tick sweep closes tabs: the
     optional sweep IDEA_068 allowed is declined, because the launch-file
     close covers every route a launched window can take, and a sweep would
     be the oracle acting on windows, which ruling 15 rules out.
   - *Weighed against:* a Terminal settings set whose shell-exit action is
     "close" (Terminal's scripting dictionary does not expose the shell-exit
     action, so it would mean writing a profile into the person's Terminal
     preferences, which is out of bounds); closing the tab while the launch
     file still runs (the tab is ``busy`` and Terminal would ask before
     closing); closing by tty alone from the launch file (a tty reused after
     the tab ended could close someone else's tab).

.. dec:: ADR-031 increment 1 as built: the landing record, the exit seam, the landing closer and the start counts
   :id: DEC_ADR_031_I1
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CLI_HOST_CLOSE, COMP_HOSTS_CLAUDE_CODE, COMP_CORE_MANIFEST, COMP_CMD_ORACLE

   The build settles what :need:`DEC_ADR_031_D1` to :need:`DEC_ADR_031_D5`
   and :need:`DEC_ADR_031_D12` left to it. Every item below is a *design
   reading*; none changes a ruling.

   - **One landing field.** The session record already carries ``landing``,
     where each leg of a store project's session landed (ADR-014 D6:
     ``store``, ``repo``, ``failed``). D2's keys join that record rather
     than a second field beside it: they do not collide, ``landing_state``
     reads only its own three, and both say how one session landed. The
     final landing is the record's part that carries ``exit``
     (``Session.final_landing``); an in-repo session's ``landing`` is no
     longer null once it landed finally. The record is written in the save
     that moves the session to ``torn_down``, with ``at`` the heartbeat that
     save stamps, ``host`` the bound host session id, and ``carrier``,
     ``outcome`` and ``outcome_at`` null.
   - **A stamp is a value.** ``domains/session`` owns ``LandingStamp``
     (``patterns.rst#domain.value-object``): ``prompts``, ``background``,
     ``exit`` and ``wait``, which the CLI reads and decides and hands down.
     The domain writes the record only when no deliverable is open, so the
     CLI's own check of the plan before it reads the stamp is a saving, not
     the authority.
   - **What the stamp reads.** The host's attention record: a record with no
     ``prompts`` counts from nothing (0); no record, or one that cannot be
     read, is ``null`` for both ``prompts`` and ``background``.
     ``background`` is the sorted ids of the open ledger entries, ``[]``
     when none is open. ``wait`` is ``end_window_wait`` in whole seconds.
   - **The order of the exit.** ``--keep-open`` is ``kept_open``; else
     ``end_window: off`` is ``off``; else, under ``chained``, a session that
     is not the ledger's ``current`` start's is ``not_chained``; else no
     closer for the host kind, no bound host, or a host the closer will not
     end is ``no_closer``; else ``scheduled``. The teardown prints one line
     for every exit, saying the window ends itself or why it stays open.
   - **The seam, safe in every test.** ``_landing_closer`` answers the host
     kind's ``LandingCloser`` (``patterns.rst#gof.strategy``, chosen from
     ``cli/host_close.LANDING_CLOSERS`` by ``host.kind``; Claude Code's is the
     only entry), or none. Its one effect, starting the detached closer, goes
     through ``_handoff_closer``, which the suite already replaces for every
     test, so no test can end a process and ``tests/conftest.py``, a held
     path, is unchanged. A test about the landing replaces
     ``_landing_closer`` itself.
   - **Which host the closer ends.** ``CLAUDE_PID``, accepted when ``ps``
     names it ``claude`` and Claude Code's per-process record for that pid
     names the landing's host. A pid no record names is accepted when the
     host's own attention record names it (its hooks recorded it from
     ``CLAUDE_PID``, BUG_099's shape); records that cannot be read and no
     such pid is ``no_closer``.
   - **A closer that does not start.** When starting the detached closer
     raises after the save, the record keeps ``exit: scheduled`` and gets
     ``outcome: failed``, so the fallback settles the window.
   - **The closer's looks.** The first look is ``CLOSE_DELAY_SECONDS`` after
     it starts, then one every ``LOOK_SECONDS`` (5), until ``wait`` has passed
     since it started (at least the first look). The window's
     ``turn_state`` is read over a ``HostView`` built from the attention
     record, the per-process record's ``status`` for the pid and its
     liveness, with no last activity: the ledger does not lapse and a
     running turn is not stale within the bound. The process described at
     the start and again before the signal must be the same ``claude``; a
     process gone or changed before the end is ``failed``. Ending is
     ``closehost.end_then_close_tab``; whatever it raises is ``failed``.
   - **Exactly one outcome.** ``record_landing_outcome`` writes ``outcome``
     and ``outcome_at`` only on a final landing whose outcome is still null,
     with a standstill row ``landing <outcome>``, through a store alone (the
     detached closer holds the state root, not a manifest).
   - **The carrier.** ``{"kind": "main"}`` or ``{"kind": "task", "id":
     <agent id>}``, written once, by ``PostToolUse`` of a shell call that
     ran ``session teardown``: the session is the one its output names, and
     only a final landing whose ``host`` is the hook's host and whose carrier
     is still null is written. An ``agent_id`` that is not a plain task id
     writes nothing, so the carrier stays unknown. The id equality D5 asks
     for holds on this machine's own records: the background ledger key a
     launch opened (its ``agentId``) is the ``agent_id`` the audit recorded
     from that agent's own calls, and a test pins the two hook paths to it.
   - **When a session started.** The record gains ``created``, the epoch
     ``session start`` stamps. "N started today" counts the project's
     records whose ``created`` falls on the machine's local day
     (``chainstep.local_day``); a record written before the field existed
     carries none and is not counted. A project whose configuration does not
     load counts ``null``. ``--json`` keeps ``started_today`` beside the new
     ``sessions_today`` and ``chained_today``.

.. dec:: ADR-031 increment 2 as built: the chain step follows the landing record, and kept windows hold nothing
   :id: DEC_ADR_031_I2
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_STARTSESSION, COMP_CMD_ORACLE

   The build settles what :need:`DEC_ADR_031_D6` to :need:`DEC_ADR_031_D9`
   left to it. Every item below is a *design reading*; none changes a ruling.

   - **The read.** ``chain.session_landing`` returns the session's final
     landing (``Session.final_landing``) through an inert store, ``None`` when
     the record is gone or carries none. It is the step's ``landing`` seam,
     beside ``landed_at`` (the heartbeat), which still dates a landing with no
     record. A read that raises is no record: the window takes the fallback,
     which errs toward an ask, never toward a close.
   - **What ``landed.exit`` holds.** The record's ``exit``, ``wait``, ``at``,
     ``prompts``, ``outcome`` and ``outcome_at``, or ``null`` with no record.
     The record's ``at`` is ``landed_epoch`` when present. While ``ending``
     with no outcome, the step reads the record again every tick until the
     closer's outcome is there.
   - **The first state.** ``exit: scheduled`` starts ``ending``; anything else
     (``kept_open``, ``no_closer``, ``off``, ``not_chained``, no record)
     starts ``watching``, ruling 21's path unchanged.
   - **Ending, by outcome**, on a tick that sees the window alive: a prompt
     after the landing or a live session in the window (D54's test), or
     ``users``, moves it to ``kept`` (``why: users``); ``ongoing`` moves it to
     ``ongoing``; ``unread`` and ``failed`` move it to ``watching``. With no
     outcome, or ``ended`` while the scan still sees the window, it holds;
     once ``wait`` + 120 s has passed since the landing either one moves to
     ``watching``: a window an ``ended`` outcome left alive is not proven
     ended.
   - **Ending, the window gone.** After ``ended``: ``ended_itself`` on that
     tick. With no outcome: ``ended_itself`` after ``GONE_SECONDS``. With any
     other outcome (it arrived as the window closed): ``gone`` after
     ``GONE_SECONDS``, as any landed window. A landing that ends on a tick
     holds nothing from then on, so that tick goes on to decide, and the next
     start may come on it rather than the tick after: ruling 1's "within
     seconds", under the usual limits.
   - **Ongoing.** An attention record that cannot be read is the ``unread``
     notice first (D54, the fallback's Close and Leave open); else a row
     reading ``turn_state`` ``idle`` moves it to ``kept`` (``why: ongoing``);
     else it holds. Gone for ``GONE_SECONDS`` it ends ``gone``.
   - **A kept landing.** It ends in ``landings`` with its ``why`` as the
     outcome (``users``, ``ongoing`` or ``left_open``) and its session
     released, as every ended landing is. ``kept`` gains ``{session, host,
     name, pid, since, why, gone_since_epoch}``; ``host`` is the window's
     host session id as last seen alive. Each tick finds a kept window by its
     launched name or pid, as a landed one is found, and its ``host`` follows
     the window, so a new conversation in it (``/clear``) still passes over.
   - **Passing over kept windows.** ``startsession.open_windows(project,
     pass_over)`` leaves out the live hosts whose host session id is in
     ``pass_over``. The step passes the project's kept hosts to it in its own
     window rule and in :need:`DEC_ADR_027_D15`'s "no other live Claude window"
     check, so a kept window never hides a chained start's window that died;
     ``chainstep.limits`` returns them as ``kept`` for ``oracle next``. A kept
     window found by name or pid that is not seen alive for ``GONE_SECONDS``
     leaves ``kept``.
   - **The words.** The user's window keeps its one notice, with a sound, now
     saying the chain goes on beside it; ``kept`` for ``ongoing`` and
     ``ended_itself`` are silent notices; Leave open says the chain goes on
     beside it. ``oracle chain status`` adds ``kept`` to ``--json`` and a line
     counting the windows kept open; ``oracle next`` adds the kept hosts to
     its facts. The phone's words are increment 4's.
   - **A ledger from before.** A ledger with no ``kept`` reads as ``[]`` and
     keeps every other key (BUG_061's round trip). A ``landed`` record an
     earlier build left in ``users`` or ``left_open`` moves to ``kept`` with
     that ``why`` on the first tick that sees its window alive.
   - **Unchanged.** Hands without a closer still follow no landed window
     (:need:`DEC_ADR_027_D53`). ``consent`` refuses an ``ending`` or
     ``ongoing`` window, which nobody asked.

.. dec:: ADR-031 increment 6 as built: the handoff-style landing closer, and the launched tab that closes itself
   :id: DEC_ADR_031_I6
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CLI_HOST_CLOSE, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_TERMINAL_TABS, COMP_ORACLE_CLOSEHOST, COMP_CMD_SESSION

   The build settles what :need:`DEC_ADR_031_D15` and
   :need:`DEC_ADR_031_D16` left to it (IDEA_068). Every item below is a
   *design reading*; none changes a ruling.

   - **The stamp that counts.** ``watch_landing`` reads the stamp as
     ``unread`` when the record has no final landing, no ``host``, or a
     ``null`` ``prompts`` (on the record or the order). A ``null``
     ``background`` no longer makes it ``unread``: nothing decides on the
     ledger any more, so its being unreadable is no doubt about the person.
   - **The last checks.** Just before the signal the closer reads the prompt
     count again, then asks ``kill 0`` (a process gone is ``failed``), then
     ``ps`` (a process that is not the same ``claude``, start and tty is
     ``failed``). ``LandingSeams`` loses ``wall``, which only
     ``signals.turn_state`` read; ``cli/host_close`` no longer imports
     ``oracle/signals`` or ``oracle/scan``'s ``HostView``.
   - **The teardown's line.** ``session teardown``'s line for a scheduled end
     now says what happens: "this window ends itself about 20 s after this
     teardown; a prompt typed in it keeps it". ``end_window_wait``'s comment
     and its load refusal call it the chain step's bound on an ending window.
   - **The port.** ``hosts/terminal_tabs`` holds ``TerminalTabs``
     (``patterns.rst#gof.strategy``): ``arm_lines()``, the launch file's
     last lines, and ``close(tty)``, the fallback close.
     ``TerminalAppTabs`` is Terminal.app's, its ``close`` the existing
     ``TerminalTabCloser``. ``plan_launch`` takes ``tabs`` (``None``: no
     lines, no marker, a window as before); the CLI, the composition root,
     passes ``TerminalAppTabs`` where it opens a window
     (``_open_claude_window``) and in ``session handoff``'s preview, through
     the seam ``_terminal_tabs``. ``TerminalLauncher`` stays the
     ``Launcher`` seam: opening a window is the launch's, already injected
     through ``_handoff_launcher``, and nothing about the tab's end needs it
     behind the port. The tab is named by its window ``id`` and its tty
     alone; its place in the window is not kept, since another tab closing
     moves it and the two facts already tie the close to the launched tab.
   - **When the helper arms.** The launch file runs the helper only when its
     standard input is a terminal (``[ -t 0 ]``), with its output sent to
     ``/dev/null`` and its status ignored. The helper arms only a launch
     file Terminal itself runs: the shell that started it (its parent) is
     under ``login``, under Terminal.app, by ``ps``. A launch file run any
     other way (by hand, from a test's shell) asks Terminal nothing, so no
     test reaches ``osascript`` through it.
   - **The settle.** The detached child asks every ``TAB_POLL_SECONDS``
     (0.5 s) for up to ``TAB_SETTLE_SECONDS`` (5 s), the closer's own
     bounds (BUG_098), defined again in ``hosts/terminal_tabs`` because a
     host may not import the oracle. Only ``busy`` is asked again; a tab
     with any process left is ``busy``. Every other answer (``no_window``,
     ``no_tab``, ``not_running``, ``not_allowed``, ``failed``) ends the
     child with nothing closed.
   - **The marker.** ``INVARIANT_TAB`` joins ``HOST_MARKERS``: a window
     opened from a self-closing window must not inherit it, so the typed
     line unsets it before it sets its own, and ``osascript`` runs without
     it, so a Terminal.app a launch starts never hands it to a window opened
     by hand. The closers read it with ``terminal_tabs.self_closing`` over
     the IDEA_035 two-``ps`` read (``process_environment``); a read that
     fails is "not self-closing", the fallback close. ``HostSeams`` gains
     ``self_closing``, defaulting to "not self-closing", so a seam set built
     before it behaves as before. The closer's last line for it is
     ``self_closing``: "Claude ended; its Terminal window closes itself,
     as a window invariant launched does.", recorded as ``tab:
     self_closing`` in the actions audit log. It is read only for a window
     with a tty that Terminal.app owns; any other window keeps its line.
   - **The pause.** The launch file notes ``date +%s`` before ``claude`` and
     pauses only when the exit is non-zero, at most 128, at a terminal, and
     within ``LAUNCH_PAUSE_SECONDS`` of the start.
   - **BUG_168.** Its landing symptom is gone with the wait. Its other
     readers (the chain step's ``ongoing`` for an older record, the panel's
     background count) still read the ledger, and are left to its builder.
     Judged on 2026-12-05 (BUG_168 closed as already fixed): both read the
     turn state the oracle's assessment computes with the row's last
     activity, so the one shared lapse (``stuck_minutes``) applies to them
     and no second copy of the rule exists. ``tests/test_bug_168_repro.py``
     pins it end to end: a stale, never-closed entry holds the landing while
     the host is fresh and lets it go past the lapse.

.. dec:: ADR-031 increment 3 as built: a session's follow-up placed by rank, and session handoff deprecated
   :id: DEC_ADR_031_I3
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CMD_QUEUE, COMP_CMD_SESSION, COMP_DATA_AGENTS

   The build settles what :need:`DEC_ADR_031_D10` and
   :need:`DEC_ADR_031_D11` left to it. Every item below is a *design
   reading*; none changes a ruling.

   - **Who is a session.** ``queue add``'s adder is resolved as before
     (``--id``, ``INVARIANT_SESSION_ID``, a session the call proves, else
     ``user``). An adder that is a session's id is "run by a session"; the
     rule is ``domains/queue``'s, judged on ``added_by`` (neither ``user``,
     the oracle's nor the mirror's), so ``--project`` from a session ranks
     in the other project's queue against that project's backlog. The
     chain's own entries (triage, retry, a backlog start) never pass
     through ``add`` and are never placed by rank.
   - **The entry's two keys.** ``rank: {"tier", "priority"}`` (each ``null``
     when unknown) and ``placed: "rank"``, both left out while unset, as
     every optional key is; an older build keeps them (BUG_061). A
     ``rank`` that is not such an object (a hand edit) reads as no rank, so
     the entry ranks last; the queue is not refused for it.
   - **Ranked entries and their rank.** The queued entries ``added_by:
     backlog`` or ``placed: rank``. Each ranks by its item's tier, priority
     and id when its ``ref`` names an item the main checkout's backlog (or
     the store) holds, read as the mirror reads it, at the time of the
     placement; else by the ``rank`` it carries; else last, as the mirror
     already ranks an entry whose item it cannot find. So a follow-up item
     filed in a worktree ranks by its flags until it lands, then by its own
     fields.
   - **A label has no id.** Between two items the whole of
     ``core/queue.rank_key`` decides, the id last. Where either side is a
     free label, only tier and priority are compared, and a newcomer of the
     same tier and priority goes behind (``core/queue.ranks_after``). This
     holds for the mirror's insert as for a session's add, so a label is
     never overtaken by items filed after it at its own rank.
   - **An item's own fields win.** A work-item ``ref`` the main checkout
     holds ranks by the item; ``--priority`` and ``--tier`` serve only an
     item it does not hold yet. With neither flag, such an item ranks last
     and carries no ``rank``.
   - **The tier a label serves.** A free label's tier is ``--tier``, else
     its ``--serves`` item's tier, read from the main checkout's backlog and,
     for an item filed in the session's worktree, from the session's own
     backlog, where the served check already found it; else none, and it
     ranks after every tiered item (:need:`DEC_ADR_027_D12`'s missing tier).
   - **The flags and who may use them.** ``--priority`` is ``high``,
     ``medium`` or ``low``; ``--tier`` a whole number. A session's free
     label without ``--priority`` is refused (exit 2) with ``--at`` too:
     ruling 9 asks every follow-up with no work item to name its priority.
     With ``--at`` the entry is hand-placed (no ``placed``) and keeps its
     ``rank`` as a record of what the session said. A user's ``queue add``
     (no session) still appends; ``--priority`` or ``--tier`` there is
     refused (exit 2), since it would place nothing and a flag silently
     ignored misleads.
   - **What the add says.** The text names how the entry was placed: ``by
     rank``, at ``--at``, or appended. ``queue list`` marks an entry placed
     by rank, and ``--json`` carries ``rank`` and ``placed``.
   - **The deprecation line.** Every run of ``invariant session handoff``,
     ``--dry-run`` and ``--dismiss`` included, first prints on stderr:
     "invariant session handoff is deprecated (ADR-031 ruling 10): a
     successor goes on the queue with invariant queue add, and the oracle
     starts it." Its ``--help`` opens with the same words; its output,
     records and exit codes are unchanged.
   - **What is shipped text.** The package's data (``data/agents``,
     ``data/scaffold``, ``data/machines``, ``data/profiles``,
     ``data/questionnaire``, ``data/conformance``) and the manifest's
     shipped prompt templates (``DEFAULT_CHAIN_PROMPT``,
     ``DEFAULT_TRIAGE_PROMPT``, ``DEFAULT_REPRODUCE_PROMPT``). Only the
     compliance-reviewer's successor paragraph named the command. The
     handoff's own runtime words (the greeting's "not acting on it?" line,
     shown only when a handoff note exists) and code comments are not
     instructions and stay. A test reads that data and fails on the name;
     the agents are rendered again.
   - **The reviewer's successor.** The compliance-reviewer's paragraph says
     the entry goes in by rank, and that a ``THEN:`` ref that is no work item
     takes ``--priority``: the one the invocation names, else ``medium``,
     so a successor is not lost to the free-label refusal; and
     ``--serves`` when the invocation names the item it serves.

.. dec:: ADR-031 increment 4 as built: the phone's words for a window that ends itself, the kept count and the day's starts
   :id: DEC_ADR_031_I4
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_CHAINSTEP, COMP_CMD_ORACLE

   The build settles what :need:`DEC_ADR_031_D13` left to it. Every item
   below is a *design reading*; none changes a ruling.

   - **What the read adds.** Each project's chain in ``ChainReader.read``
     gains ``kept`` (the number of the ledger's ``kept`` records),
     ``chained_today`` (the ledger's starts on the machine's local day, the
     number the daily cap counts, through ``chainstep.started_today``, now
     public so the step, ``oracle chain status`` and the read share one
     count) and ``sessions_today``. ``landed`` gains ``outcome``, the landing
     record's outcome from ``landed.exit`` (``null`` without one); its
     ``state`` already carries ``ending`` and ``ongoing``. An unreadable
     ledger leaves ``kept`` 0 and ``chained_today`` ``null``.
   - **Who counts the sessions.** :need:`DEC_ADR_031_D12` has the CLI read
     them, so the read does not: ``ChainReader`` takes ``sessions``, a
     callable of the project's root and the read's clock, and the CLI's
     ``_oracle_chain_reader`` injects the count ``oracle chain status``
     already makes (``_sessions_started_on``). It is a callable seam beside
     ``usage``, not a new type. A reader without it, a count that raises, and
     a root whose configuration does not load give ``null``. The count is
     read again once a minute per project (``PATH_SECONDS``), as the queue's
     path is, since it reads the project's manifest and every session record.
   - **Now, while the chain follows no start.** ``ending`` reads "Landed ·
     ending its own window" and ``ongoing`` "Landed · work is still running
     in its window; the chain waits until it finishes", with no buttons
     (neither is offered). A landing whose closer recorded ``ended`` is not
     shown, though the step still follows it until the scan sees the window
     gone: the window ended itself. A ``landed`` record an earlier build left
     in ``users`` or ``left_open`` is not shown either: the step moves it to
     ``kept`` on its next tick (:need:`DEC_ADR_031_I2`), and a kept window
     is no longer shown on Now. The two lines that named those states go.
   - **The kept count on the chain line.** After the queued and proposed
     counts: " · 1 window kept open", " · N windows kept open" from 2, nothing
     at 0, and nothing on a chain that cannot be read, as the other counts.
   - **The Window open card.** The note is the why, then "Close ends it;
     Leave open keeps it, and the chain goes on beside it." A why the table
     does not know (none does today: a notice always carries one) shows the
     note alone, now that "It landed, and its window still holds the
     project." is gone.
   - **The Leave open sheet.** Its sentence is "Keeps the window where <ref>
     landed open. The oracle does not ask it again. The chain goes on beside
     it.", the last sentence D13's words.
   - **The start counts on What is going on.** One more sentence, last, on
     every Chain screen whose ledger was read: "N started today (M
     chained).", the words of ``oracle chain status`` with the full stop
     every sentence there has. With ``sessions_today`` ``null`` it reads "M
     chained started today; the others cannot be counted." An unreadable
     chain shows no count.
   - **Nothing new to draw.** The page already joins What is going on's
     sentences and draws Now only when the view gives one, so
     ``oracle/webpage`` is unchanged; no screen, component or action is
     added (ADR-027 ruling 16).

.. dec:: ADR-031 increment 5 as built: one migration chore queued in each other project still chaining through handoff
   :id: DEC_ADR_031_I5
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_DATA_AGENTS

   The build settles what :need:`DEC_ADR_031_D14` left to it. Every item
   below is a *design reading*; none changes a ruling. No engine code
   changes: ``queue add --project`` from a session already ranks in the
   other project's queue (:need:`DEC_ADR_031_I3`), and chain status already
   counts every start (:need:`DEC_ADR_031_I1`, :need:`DEC_ADR_031_D12`).

   - **Still chaining through session handoff.** A project is, when its own
     instruction files, command briefs, plan protocol or memory tell a
     session to run ``session handoff`` for its successor. A project whose
     only mention is the reviewer text rendered before
     :need:`DEC_ADR_031_I3` is not: that text forbids the command, and the
     project's next agents re-render clears it.
   - **How each chore is queued.** By this increment's session, with ``queue
     add --project``, as a session's follow-up placed by rank with
     ``--priority high --tier 1`` (a free label must name a priority, ruling
     9), auto rather than proposed, since the user asked for the migration.
   - **What each brief says.** Written for its project at queue time, it
     names that project's own files to retire; the rule that replaces them (a
     finished session puts any follow-up on the queue by rank and ends, its
     final teardown ends its window, the oracle starts the next entry);
     ``invariant agents install``; the chain status check; and it ends with
     "queue no successor and end". The briefs live only in those projects'
     queues, never in this repository (:need:`DEC_ADR_031_D14`).
   - **IDEA_064 stays accepted** until those chores land: its last
     acceptance line (no managed project's instructions tell a session to
     hand off) is met only then.
   - **Removing session handoff** stays a later ADR
     (:need:`DEC_ADR_031_D11`).

.. dec:: A chained session accounts for its brief before it lands
   :id: DEC_ADR_031_D17
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_031_D2
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CORE_RULES, COMP_MACHINE_SESSION, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE

   BUG_172, gap 1; :ref:`rulings 16 <adr-031-ruling-16>` and
   :ref:`18 <adr-031-ruling-18>`. Q149's session wrote its own plan with one
   deliverable of a three-part brief, completed it and landed; a complete plan
   is all :need:`DEC_ADR_027_D1`'s "done" asked, so nothing compared the
   brief with what landed. The engine cannot judge a brief's prose; what it
   holds is the session's own account and the facts the account names.

   - **Who owes it.** The session a queue entry names as its ``session``
     while the entry is ``started`` (``core/queue.serving``), triage and
     reproduce sessions included. It is the queue's fact, not the chain
     ledger's, so it holds with no oracle running, in any host and any
     managed project. A session no started entry names owes nothing.
   - **What it says.** ``invariant session brief met``, or ``invariant
     session brief left "<one line>" --carried-by <id> [<id>...]``: what of
     the brief did not land, and the open queue entries (``Qn``) or open
     backlog items that carry it. Recorded on the session record as
     ``brief``: ``{"state": "met" | "left", "left", "carried_by", "entry",
     "at"}``, under the round-trip contract (BUG_061), by
     ``SessionDomain.record_brief``. The line is vetted and bounded as a
     report note is. A later account replaces an earlier one. The verb is
     refused for a session no started entry names, and for ``left`` with no
     carrier or a carrier that does not hold.
   - **What holds as a carrier** (``core/queue.carrier_problems``, one
     owner for the verb and the gate): a queue entry in ``queued`` or
     ``started`` other than the session's own, or a backlog item in a state
     its machine does not mark terminal.
   - **The gate.** ``session.brief_accounted`` rides the session machine's
     ``reviewed`` entry beside ``session.deliverables_complete``: it blocks a
     session a started entry names until ``brief`` is recorded and each
     carrier still holds. N/A for every other session. It blocks in
     ``standard`` and ``strict`` and warns in ``loose``.
   - The engine does not judge whether ``met`` is true: the
     compliance-reviewer does, comparing the entry's brief with what landed
     (:need:`DEC_ADR_031_D19`).
   - *Weighed against:* flags on ``session report`` (a report is optional and
     skipped as easily) and on ``session teardown`` (a refusal after the merge
     has already happened); seeding the plan from the brief (splitting prose is
     a judgement the engine would be faking); reading the chain ledger to know
     the session is chained (the oracle is a reader of project records, never
     the source of a gate's facts).

.. dec:: The chain marks an entry done only when its brief is met or the rest is carried
   :id: DEC_ADR_031_D18
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_027_D1, DEC_ADR_027_D15, DEC_ADR_027_D18
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_DOMAINS_QUEUE, COMP_CMD_ORACLE

   :ref:`Ruling 17 <adr-031-ruling-17>`.

   - ``chain.session_end`` reads the ended session's ``brief`` beside its
     plan, through the same inert store. Torn down with no deliverable open
     and a ``brief`` that is ``met``, or ``left`` naming carriers, is
     ``done``. Torn down with no deliverable open and no ``brief``, or
     ``left`` with no carrier, is a new end, ``partial``.
   - **Done with a remainder.** A ``left`` account marks the entry ``done``
     with its ``reason`` saying what carries the rest ("the rest is carried
     by Q216, Q217"), read through ``chain.session_brief``; no new key on the
     entry, and ``ChainHands.mark`` keeps its shape.
   - **Partial.** The entry is marked ``failed``, its reason "the session
     landed part of its brief and nothing carries the rest", and
     ``ChainHands.fail`` queues ruling 9's triage at the head with no retry:
     part of the brief landed, and a retry of the whole brief would redo it.
     The triage session reads the brief and what landed, and queues the
     remainder (``queue add`` by rank) or reports ``needs-user``. The next
     entry waits behind the triage, so work that assumed the brief was
     finished does not start on top of it. A partial triage is ruling 9's
     failed triage, and pauses as one does.
   - The session did land, so its window is followed on ``landed`` as a
     done one's is (:need:`DEC_ADR_031_D6`).
   - A reproduce-first start (:need:`DEC_ADR_027_D51`) is routed by its
     item, as before, whether it ended ``done`` or ``partial``: the verdict
     on the item is the record of what it did.
   - The chain does not pause on a partial end (IDEA_078: only the user
     pauses the queue).

.. dec:: The reviewer compares the brief with what landed, and the shipped prompts name the account
   :id: DEC_ADR_031_D19
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_027_D62
   :affects: COMP_DATA_AGENTS, COMP_CORE_MANIFEST

   - The compliance-reviewer's FINAL mode, before the merge, reads the queue
     entry that names the session (``invariant queue list``), compares its
     brief with the change and records the account: ``session brief met``
     only when every part of the brief landed, else ``session brief left``
     naming the carriers it queued first. A false ``met`` is a review
     finding, as is a claim such as "increments queued" that the queue does
     not bear out.
   - ``DEFAULT_CHAIN_PROMPT``, ``DEFAULT_TRIAGE_PROMPT`` and
     ``DEFAULT_REPRODUCE_PROMPT`` (:need:`DEC_ADR_027_D62`) gain one clause
     naming the account before the landing. A project's own prompt is its
     own, as before. The agents are rendered again.

.. dec:: An accepted decision record lands only when each of its increments is carried
   :id: DEC_ADR_031_D20
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_018_D9
   :affects: COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_CORE_DOCFORMAT, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CMD_QUEUE

   BUG_172, gap 2; :ref:`rulings 19 to 21 <adr-031-ruling-19>`. ADR-035 was
   accepted with five increments listed, its commit said "increments
   queued", and none was on the queue or the backlog.
   ``docs.decisions_recorded`` asks only that each declared decision is a
   need.

   - **The rule.** ``docs.increments_carried``, in ``core/rules``, rides the
     landing role's entry beside ``docs.decisions_recorded``
     (``core/machines.DOCS_FIRST_GATES``), so every methodology's landing
     carries it. It blocks in ``standard`` and ``strict``, warns in
     ``loose``, and names each increment not carried and the command that
     carries it. A landing gate rather than a review judgement alone: the fact
     is mechanical.
   - **Which records.** Each decision record the session declares (``session
     decisions``, any of the record's own ids) or whose page its change
     differs in, whose record need's status is ``accepted``.
   - **The increments.** Read from the record page's section titled
     ``Increments`` by ``core/docformat.rst_increments``: its table (grid or
     ``list-table``), one row per increment, the first cell the increment's
     id (``1``, ``2b``, ``4c-1``); a row whose first cell is empty continues
     the one above. A record with no such section lists none.
   - **Carried.** An increment ``<record id>#<increment>`` is carried when a
     queue entry in ``queued``, ``started`` or ``done`` names it in its
     ``increment``, or a backlog item in an open state names it in its
     ``increment`` field (comma-separated, ``item set --add``); or its row is
     marked built (``**Built**``, any case, a full stop allowed); or its row
     is marked ``**Dropped**`` and cites a ruling (a ``:ref:`` whose target
     names a ruling). A deferred increment is a backlog item that carries it.
     **Amended by** :need:`DEC_ADR_031_B177`: a row whose id is not an
     increment number (``Later``, ``Fast follow``) and that cites a ruling
     is put out of scope by that ruling, not an increment, and is owed to
     nothing.
   - **The reference.** A queue entry's optional ``increment`` key, set by
     ``queue add --increment <record id>#<increment>`` and on an existing
     entry by ``queue increment <entry> <ref>`` (``--clear`` drops it); its
     shape is checked, and the rule judges the rest.
   - **No claim is parsed.** The rule does not read commit messages: a
     message saying "increments queued" is made true by the queue, or the
     landing is refused on the fact.

.. dec:: The one-off backfill: built rows marked, every unbuilt increment proposed
   :id: DEC_ADR_031_D21
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CORE_QUEUE

   :ref:`Ruling 21 <adr-031-ruling-21>`, done once in the BUG_172 fix.

   - Every accepted invariant record with an ``Increments`` section has each
     built row marked ``**Built.**``, read from its own status line, its
     as-built decisions (``_I<n>``) and the done queue entries naming it.
   - Each increment still open gets its reference: the open entries that
     already carried one by label (Q155, Q156, Q215 to Q219) through ``queue
     increment``; every other is queued with ``queue add --propose
     --increment``, never auto, labelled by the record and the row, on the
     default prompt.
   - Nothing else is changed in those records: their prose stays as written.
   - **Amended by** :ref:`ADR-027 ruling 24 <adr-027-ruling-24>`
     (:need:`DEC_ADR_027_D78`): ``--propose`` is the user's alone; a
     backfill queues with ``queue add --increment``, no ``--propose``.

.. dec:: ADR-031 increment 7 as built: the brief's account, the partial end, and carried increments
   :id: DEC_ADR_031_I7
   :status: accepted
   :part_of: DEC_ADR_031
   :affects: COMP_CORE_QUEUE, COMP_CORE_DOCFORMAT, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_DOMAINS_SESSION, COMP_DOMAINS_QUEUE, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_CMD_SESSION, COMP_CMD_QUEUE, COMP_DATA_AGENTS

   BUG_172's fix, built as :need:`DEC_ADR_031_D17` to
   :need:`DEC_ADR_031_D21` say. What the build settled, each a *design
   reading*:

   - **No new key on the entry for a remainder.** A ``left`` account marks
     the entry done with its existing ``reason`` naming the carriers, so
     ``ChainHands.mark`` keeps its shape; the session record keeps the
     account itself.
   - **A partial end is ruling 9's failure with the retry withheld**
     (``_fail(..., retry=False)``): a partial triage is a failed triage and
     pauses as one does; the landed window is still followed.
   - **The default triage prompt** tells a triage of a partial landing to
     queue the rest rather than wait for a retry.
   - **The increments reader** takes the first table in the section; a grid
     table's rows are those under its ``=`` line, a ``list-table``'s those
     after ``:header-rows:``; an empty first cell continues the row above.
     The built mark is bold (``**Built.**``), so prose such as "not built
     here" is never read as one.
   - **The conformance scenarios** expect ``docs.increments_carried`` to
     skip at every landing they reach: none declares or changes an accepted
     record.
   - **The backfill** (:need:`DEC_ADR_031_D21`) marked the built rows of
     ADR-010, ADR-014 to ADR-018, ADR-020, ADR-027 and ADR-031 to ADR-033;
     named the increments of Q155, Q156 and Q215 to Q219; and queued the rest
     as proposals, Q223 to Q235: ADR-010's fast follow, ADR-014's "Later",
     ADR-015 increments 3 and 4, ADR-018 increment 8 and ADR-034 increments
     1 to 8. The user removed Q223 and Q224 on 2026-12-02: those two rows
     were never increments (:need:`DEC_ADR_031_B177`).

.. dec:: BUG_177: a row a ruling put out of scope is not an increment
   :id: DEC_ADR_031_B177
   :status: accepted
   :part_of: DEC_ADR_031
   :amends: DEC_ADR_031_D20, DEC_ADR_031_D21
   :affects: COMP_CORE_DOCFORMAT, COMP_CORE_RULES

   BUG_177. :need:`DEC_ADR_031_D20` read every row of an accepted record's
   ``Increments`` table as an increment owed to the queue. Two rows are not:
   ADR-010's ``Fast follow`` ("out of v1 by ruling") and ADR-014's ``Later``
   ("ruling 6", "Not built here"). The backfill (:need:`DEC_ADR_031_D21`)
   queued them as Q223 and Q224, the user removed both, and the rule then
   refused any landing that declared or changed either record.

   *The design pass's readings*, each the fix's:

   - **What such a row is.** An increment's id is an increment number: it
     starts with a digit (``1``, ``2b``, ``4c-1``), as D20 already gave it.
     A row whose id does not (``Later``, ``Fast follow``) and whose text
     cites a ruling (the word "ruling" in its prose, or a ``:ref:`` to a
     ruling's label) is *ruled out*: work a ruling put outside the record's
     build, named so the next reader sees it, owed to no queue entry and no
     backlog item. ``core/docformat.rst_increments`` still returns the row,
     with ``Increment.ruled_out`` set; ``docs.increments_carried`` counts it
     carried, and its clean verdict says how many it set aside.
   - **Recognised as written, not by a new mark.** Both rows already say why
     they are out of scope; a new mark (``**Deferred**``) would make every
     record's author learn one more spelling for what the row's own first
     cell and prose already say. :ref:`Ruling 20 <adr-031-ruling-20>` holds:
     nothing leaves the record's scope without a ruling. A ``Later`` row that
     cites none is still an increment owed to the queue, and its failure
     says it cites no ruling.
   - **A numbered row stays an increment.** A numbered row that a ruling
     drops is marked ``**Dropped**`` and cites the ruling as a ``:ref:``, as
     before; prose alone does not drop a planned increment.
   - **The backfill.** It was done once, by hand, from the rule's list of
     increments carried by nothing; that list no longer names a ruled-out
     row, so a backfill run again queues neither. ADR-010's and ADR-014's
     rows are worded to name their ruling (ADR-014's as a ``:ref:`` to
     ruling 6); both were ruled out as first written.

Increments
----------

Each increment lands on its own; the ones before it are not needed for it to
be correct, only for the whole ruling set to hold.

+-----+------------------------------------------------------------------+
| Inc | Builds                                                           |
+=====+==================================================================+
| 1   | The landing record at a final ``session teardown``, ``--keep-    |
|     | open``, ``oracle.chain.end_window`` and ``end_window_wait``; the |
|     | ``_landing_closer`` seam, the host hook's ``carrier`` and        |
|     | ``cli/host_close``'s landing mode (wait for the landing's own    |
|     | work, check, end, outcome); "N started today (M chained)" in     |
|     | chain status (D1 to D5, D12). Alone it already ends a finished   |
|     | chained window, and today's step reads it as ``gone`` after      |
|     | ``GONE_SECONDS`` and starts the next entry.                      |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 2   | The chain step: the landing record on ``landed``, ``ending`` and |
|     | ``ended_itself`` with no wait, ``ongoing`` held until idle,      |
|     | ``kept`` and one at a time passing over it, ruling 21 as the     |
|     | fallback with the user's window and Leave open kept (D6 to D9);  |
|     | the ledger's shape in :doc:`state_model.md                       |
|     | </architecture/state_model>`.                                    |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 3   | A session's follow-up placed by rank, ``--priority`` and         |
|     | ``--tier`` on ``queue add``; ``session handoff`` deprecated; the |
|     | shipped agents and templates rid of its name, agents re-rendered |
|     | (D10, D11).                                                      |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 4   | The phone: Now's new lines, the kept count, the card's and the   |
|     | sheet's words, the start counts (D13), written into              |
|     | :doc:`oracle-panel.md </architecture/oracle-panel>`.             |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 5   | Per managed project, in that project's own session: hand-off     |
|     | instructions retired, agents re-rendered (D14). One chore each,  |
|     | queued there.                                                    |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 6   | IDEA_068: the landing closer's handoff-style end with the prompt |
|     | guard only, the ledger wait retired (D15); the terminal-app port,|
|     | the launch file that closes its own tab, the pause narrowed, the |
|     | closers' tab close kept as the fallback only (D16).              |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 7   | BUG_172: ``session brief`` and ``session.brief_accounted``; the  |
|     | chain's ``partial`` end and the entry's ``carried_by``; the      |
|     | reviewer's account and the prompts' clause; the rule             |
|     | ``docs.increments_carried`` and the ``increment`` reference      |
|     | (D17 to D21); the one-off backfill of the increment tables.      |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+

Consequences
------------

- A chained session that lands ends its own window once the landing's own
  work (its last turn, and the background agent that carried the landing) is
  over, and the oracle starts the next queue entry on the next tick, without
  anyone at the Mac. The consent is the teardown's engine record; nothing
  reads a transcript to decide a close.
- invariant ends a host at the end of every chained landing, not only at a
  handoff: a second caller of the closer whose rules BUG_100 settled. A
  window that cannot be shown free (a prompt after the landing, work
  running, a record that cannot be read) is never ended.
- One at a time is relaxed for one kind of window only: a landed chained
  window the user keeps. Such windows are uncounted and uncapped, so a user
  who keeps many has many open; the chain's own starts are still one at a
  time, under the daily and machine caps.
- Since rulings 14 and 15 (2026-11-26), a landed window ends
  ``CLOSE_DELAY_SECONDS`` after the teardown unless the person typed in it,
  whatever background work is still open: that work is cut off with the
  window (:need:`DEC_ADR_031_D15` says why that is fine). A window invariant
  launched leaves no "[Process completed]" tab behind, by whichever route its
  Claude ended; a window started by hand still gets the closers' tab close.
- Ruling 21's typed ask survives as a fallback, so a host with no closer, a
  project with ``end_window: off`` and a session from before this record
  still settle through it.
- A session's follow-up no longer jumps the backlog by being appended: it
  waits for its rank, and a free label must say how urgent it is.
- ``session handoff`` prints a deprecation line on every run and leaves the
  shipped instructions. Projects that still chain through it keep working,
  now counted in chain status, until their own migration session lands.
- The session record gains ``landing``; the chain ledger gains ``kept`` and
  two landed states (increment 2). Both are machine-local and never
  committed.
