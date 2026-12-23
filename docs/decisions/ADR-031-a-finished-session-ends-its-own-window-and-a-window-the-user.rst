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

- :need:`D1 <DEC_ADR_031_D1>`: The engine records the landing, the CLI schedules the exit through a host seam, the oracle follows
- :need:`D2 <DEC_ADR_031_D2>`: A final teardown writes the landing record, the consent the closer acts on
- :need:`D3 <DEC_ADR_031_D3>`: Whose landing schedules an exit is oracle.chain.end_window, judged at the teardown
- :need:`D4 <DEC_ADR_031_D4>`: The exit is a host seam; Claude Code's is the handoff's detached closer on CLAUDE_PID
- :need:`D5 <DEC_ADR_031_D5>`: The closer waits for the landing turn to end, checks the stamp again, and only then ends the host
- :need:`D6 <DEC_ADR_031_D6>`: The chain step follows the landing record, and a window gone after its own exit is not a failure
- :need:`D7 <DEC_ADR_031_D7>`: A window the user keeps is listed in the ledger's kept and holds nothing
- :need:`D8 <DEC_ADR_031_D8>`: Ongoing work holds the project until the window is idle, then the window is the user's
- :need:`D9 <DEC_ADR_031_D9>`: Ruling 21 is the fallback; Leave open, like the user's window, stops holding
- :need:`D10 <DEC_ADR_031_D10>`: A session's follow-up goes on the queue by rank; a free label names its priority
- :need:`D11 <DEC_ADR_031_D11>`: session handoff is deprecated, and no shipped text names it
- :need:`D12 <DEC_ADR_031_D12>`: Chain status counts every session started in the project; the daily cap counts chained starts
- :need:`D13 <DEC_ADR_031_D13>`: The phone says a window ended itself, and that a kept window lets the chain go on
- :need:`D14 <DEC_ADR_031_D14>`: Each other managed project moves to queue-and-end in a session of its own
- :need:`D15 <DEC_ADR_031_D15>`: The landing closer ends the window after the handoff's delay, unless the person typed since the landing
- :need:`D16 <DEC_ADR_031_D16>`: A window invariant launched closes itself when its Claude ends, through a terminal-app port
- :need:`I1 <DEC_ADR_031_I1>`: ADR-031 increment 1 as built: the landing record, the exit seam, the landing closer and the start counts
- :need:`I2 <DEC_ADR_031_I2>`: ADR-031 increment 2 as built: the chain step follows the landing record, and kept windows hold nothing
- :need:`I6 <DEC_ADR_031_I6>`: ADR-031 increment 6 as built: the handoff-style landing closer, and the launched tab that closes itself
- :need:`I3 <DEC_ADR_031_I3>`: ADR-031 increment 3 as built: a session's follow-up placed by rank, and session handoff deprecated
- :need:`I4 <DEC_ADR_031_I4>`: ADR-031 increment 4 as built: the phone's words for a window that ends itself, the kept count and the day's starts
- :need:`I5 <DEC_ADR_031_I5>`: ADR-031 increment 5 as built: one migration chore queued in each other project still chaining through handoff
- :need:`D17 <DEC_ADR_031_D17>`: A chained session accounts for its brief before it lands
- :need:`D18 <DEC_ADR_031_D18>`: The chain marks an entry done only when its brief is met or the rest is carried
- :need:`D19 <DEC_ADR_031_D19>`: The reviewer compares the brief with what landed, and the shipped prompts name the account
- :need:`D20 <DEC_ADR_031_D20>`: An accepted decision record lands only when each of its increments is carried
- :need:`D21 <DEC_ADR_031_D21>`: The one-off backfill: built rows marked, every unbuilt increment proposed
- :need:`I7 <DEC_ADR_031_I7>`: ADR-031 increment 7 as built: the brief's account, the partial end, and carried increments
- :need:`B177 <DEC_ADR_031_B177>`: BUG_177: a row a ruling put out of scope is not an increment
- :need:`D22 <DEC_ADR_031_D22>`: A reference may name a run of increments, and carries each of them

.. toctree::
   :maxdepth: 1

   ADR-031/D1
   ADR-031/D15
   ADR-031/I4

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
