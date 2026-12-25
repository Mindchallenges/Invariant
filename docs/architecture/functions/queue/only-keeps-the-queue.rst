The oracle only keeps the queue
===============================

Since increment 2 the oracle launches no session's successor, pauses nothing
and nudges nothing (:ref:`ADR-038 rulings 1, 8, 11 and 12 <adr-038-ruling-1>`,
:need:`DEC_ADR_038_D7` to :need:`DEC_ADR_038_D10`, as built:
:need:`DEC_ADR_038_I2`). Sessions hand over to each other ("A finished
session starts its successor", above); the watcher's chain step keeps the
ledger, the backlog mirror, the user's pause and resume, the weekly-usage
hold and its greenlight, and the views, and adds three things it only
watches and says: the waiting window, the health check and the crashed
window. Since BUG_201 (:ref:`ruling 15 <adr-038-ruling-15>`) it retrieves a
followed job whose window is gone, and never says such a chain is running,
and since :ref:`ruling 16 <adr-038-ruling-16>` it starts the next work of a
chain that has been idle for ten minutes.

+-----------------------------+---------------------------------------+---------------------------+
| Module                      | Owns                                  | Never does                |
+=============================+=======================================+===========================+
| ``oracle/chainstep``        | following a start (bound, ended, let  | Launch a session's        |
|                             |                                       | successor; pause;         |
|                             | go), the landed window's end, the     | fail a start for a timer; |
|                             | waiting window's line (D8), the       | close a window on a       |
|                             | health check (D9), the crash resume   | health answer; import     |
|                             | (D10, D17 to D19), ``current.lost``,  | ``hosts/``                |
|                             | the idle chain's start and the        |                           |
|                             | entries nobody follows (D20 to D22),  |                           |
|                             | ``ChainHands.resume`` and ``look``    |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``oracle/chain``            | ``HEALTH_LINE``, ``waiting_line``,    | Read a clock or a store   |
|                             | ``crash_line``; ``health_after``,     |                           |
|                             | ``health_reply``, ``read_settings``;  |                           |
|                             | ``decide`` no longer pausing on a     |                           |
|                             | report (a stuck one is named in one   |                           |
|                             | at a time's reason)                   |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``oracle/signals``          | ``STUCK_REPORTS``,                    | Read the ledger           |
|                             | ``reported_stuck``; ``stuck`` with    |                           |
|                             | cause ``reported`` on a session row   |                           |
|                             | whose last report is stuck, blocked   |                           |
|                             | or needs-user                         |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``oracle/chainview``,       | ``stuck`` sessions and the waiting    | Offer Continue, Retry,    |
| ``oracle/panel``            | window in the read; the stuck card;   | Close, Close window or    |
|                             | the waiting window on the Chain       | Leave open                |
|                             | screen and the Projects line          |                           |
+-----------------------------+---------------------------------------+---------------------------+
| CLI                         | ``_real_chain_hands``' ``resume``:    | Decide anything the step  |
|                             | ``_open_claude_window(resume=...)``   | decides                   |
|                             | under the model guard (ADR-030);      |                           |
|                             | ``session report``'s ``working`` and  |                           |
|                             | ``stuck``; ``oracle chain start``'s   |                           |
|                             | refusal while a chained window lives  |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_launch``| ``plan_launch(resume=...)``: ``claude | Import the oracle         |
|                             | --resume <host session id>``          |                           |
+-----------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant W as watcher tick
       participant S as chainstep
       participant L as oracle/chain.json (locks/chain.lock)
       participant H as ChainHands (the CLI)
       W->>S: step(assess document, now)
       S->>L: lock, read
       loop each project the tick read
           S->>S: follow the current start: bind; the session's end (done, partial, yielded, failed); let go a start no launcher owns
           S->>S: the job's window: open, beside, gone or unknown (job_window, D18), and gone with a try due: reserve a resume (three tries, D19, a pause withholds it)
           S->>S: no try left, or not to be told: current.lost, one notice (D22)
           S->>S: every 600 s: started entries nobody follows, settled by their session's record (D20)
           S->>S: the landed window: ending, ongoing, else kept (no ask)
           S->>S: each live session past oracle.chain.health_after: reserve one health check
           Note over S: paused, a start to follow, a live session or window: nothing more
           S->>S: mirror, decide (no caps, no hours): proposals, stranded
           S->>S: a runnable entry and a waiting window not told of it: reserve its line
           S->>S: a runnable entry, no waiting window and nothing open for 600 s: plan its start (D21)
       end
       S->>L: write, unlock
       S->>H: nudge(tty, line) under the tab's typist lock: the health check, the waiting window's line
       S->>H: look(key): the project scanned afresh, and the job's window no longer gone withdraws the reopen (D18)
       S->>H: resume(key, cwd, host, label, crash_line, entry): claude --resume in a new window, on the entry's model
       S->>L: lock: what was typed or opened, the notices owed
       opt an idle chain's start is planned (D21)
           S->>H: look(key): the project scanned afresh
           S->>L: lock: judge it all again, reserve the start, by oracle
           S->>H: start(key, label, prompt, entry): a new window
           S->>L: lock: the window's name and pid, or a start that did not come up (once more, then failed)
       end
       S->>S: deliver the notices

**Only the user pauses** (:ref:`ruling 8 <adr-038-ruling-8>`). ``oracle chain
pause`` is the only pause. A ``blocked``, ``needs-user`` or ``stuck`` report
raises the ``stuck`` status: ``oracle/signals`` adds the ``stuck`` signal
with cause ``reported`` to the session's row (an alert, so the watcher
notifies once per report), and the phone's chain read lists the session as
stuck on its project. The chain does not pause; it waits on that session as
on any live one, and a later ``working`` or ``done`` report clears it.
``decide`` no longer answers ``paused`` for a report.

**Following a start.** The step still binds a start to the session its window
started and follows that session to its end by its record (done, partial,
yielded, failed: "The chain step" above). It no longer fails a start on a
timer: the hand-over owns the bind (:need:`DEC_ADR_038_D2`). A start no
launcher owns any more is *let go*: a ``launching`` reservation older than
120 s or whose launcher's process is gone, or an unbound window whose
launcher's process is gone and which is gone itself (60 s) or never seen alive
10 minutes after it appeared. A window that was seen and has no host left in
the read is gone when the pid its launch recorded is no longer running: one
that ended cleanly before it bound leaves no row (BUG_201,
:need:`DEC_ADR_038_D17`). Other windows in the project do not hold it back.
Its entry goes back ``queued`` at its place
(``ChainHands.requeue``), the start's outcome is ``let_go``, nothing is marked
failed and one notice says so.

**The landed window.** ``ending`` and ``ongoing`` stay; ruling 21's ask is
withdrawn, and with it ``oracle chain consent``, ``close-window`` and
``leave-open``. A landed window that did not end itself (no landing record,
an exit not scheduled, the closer's ``unread`` or ``failed``, or no end by
``wait`` + 120 s) moves to ``kept`` (``why``: ``open``) with one notice that
it stays open for the user; the user's window (``users``) is kept as before.

**The waiting window** (:need:`DEC_ADR_038_D8`). A kept window whose landing
outcome was ``withheld`` (nothing runnable, or a limit) is the project's
waiting window while it lives. When ``decide`` names an ``auto`` start and the
chain is not paused and the weekly usage holds nothing, the step types
``chain.waiting_line`` into it once per entry ("The queue has <entry> <ref>.
Run invariant session next."), reserved under the lock (``kept.told``) and typed
outside it through ``ChainHands.nudge`` under the tab's typist lock. It
launches nothing. A line that cannot be typed is one notice. With no waiting
window, the user starts the chain, or the step does once it has been idle for
ten minutes ("An idle chain" below).

**The health check** (:need:`DEC_ADR_038_D9`). Every live session with a
live window, chained or not, is checked once ``oracle.chain.health_after``
seconds (14400) have passed since its window started (its host's
``started``), or since its last check. The step types ``HEALTH_LINE`` into
its tab, reserved under the lock and typed outside it as above. The answer is
the session's report made after the ask: ``working`` closes the check and
stops nothing; ``stuck``, ``blocked`` or ``needs-user`` notify the user with
the note and the session's last activity. No report within
``oracle.chain.health_reply`` seconds (900), a tab that cannot be found or a
line that cannot be typed notify the user too. Nothing is closed, retried or
launched. While the window's last turn ended at a usage limit whose reset is
ahead (``HostView.turn_end``), the check waits until 60 s past the reset.
Each check is recorded on the ledger's ``health``, by session, once per
window and interval.

*Where nothing is typed* (:need:`DEC_ADR_038_B198`). A session that waits on the
user is not checked, and its hours begin anew when it no longer does: it filed a
question that is open, its window shows a dialog, or its latest report is
``stuck``, ``blocked`` or ``needs-user``. For every other window the screen
decides, for this line and for each line of the oracle's own:

.. mermaid::

   sequenceDiagram
       participant S as chainstep
       participant L as claude_code_line
       participant W as the window
       S->>S: look at the project once more: a window that waits on the user gets nothing
       S->>L: type(tty, line), under the tab's typist lock
       L->>W: read the screen
       alt it does not say that a line may be typed
           L-->>S: nothing was typed, and why
       else an empty input line, Claude's own lines above and under it
           L->>W: the text, without a Return, only while that line stands there empty
           L->>W: read the screen again
           alt the line stands in the input line, Claude's own lines around it
               L->>W: Return
               L-->>S: typed
           else anything else
               L-->>S: the line was not sent, and why
           end
       end
       S->>S: not typed: one notice with the reason, but none for a health check the look at the project held back

A Terminal tab takes no text without a Return, so nothing is typed there and the
notice says why.

**The crashed window** (:need:`DEC_ADR_038_D10`, :ref:`ruling 15
<adr-038-ruling-15>`). A followed start whose session is live must have a
window. Each tick ``startsession.job_window`` reads the ``assess`` document
and answers for that one job (:need:`DEC_ADR_038_D18`):

+-------------+-------------------------------------------+---------------------------------+
| Answer      | When                                      | The step                        |
+=============+===========================================+=================================+
| ``open``    | a host of the job's session row is alive: | follows it; clears ``lost``     |
|             | the current one, or an earlier one that   |                                 |
|             | does not serve another live session       |                                 |
+-------------+-------------------------------------------+---------------------------------+
| ``beside``  | the start's own window is alive under     | opens nothing; after 10 minutes |
|             | another conversation (``/clear``), or a   | says so once                    |
|             | window bound to nothing is open in the    |                                 |
|             | job's worktree                            |                                 |
+-------------+-------------------------------------------+---------------------------------+
| ``gone``    | the session's current host is not alive   | reopens it when a try is due    |
|             | (however it ended), or it has none        |                                 |
+-------------+-------------------------------------------+---------------------------------+
| ``unknown`` | anything else: a pid conflict with no     | opens nothing; after 10 minutes |
|             | live candidate, a check that cannot be    | says so once                    |
|             | answered                                  |                                 |
+-------------+-------------------------------------------+---------------------------------+

Any other Claude window in the project, an orphan in the main checkout or one
bound to another session, holds nothing back. Gone, with no successor started
after its start, the step reserves the resume under the lock and, outside it,
looks once more through ``ChainHands.look`` (that project scanned afresh); if
the job's window is no longer gone the reservation is withdrawn and no try is
spent. A look that cannot be made is a try that failed. Else ``ChainHands.resume`` opens a window in the session's worktree
(else the main checkout) running ``claude --resume <host session id>``, its
first line ``chain.crash_line`` (naming ``invariant session resume`` for a
window that comes up unbound). The CLI opens it through
``_open_claude_window``, under the window model and its forbidden list
(ADR-030 D6) and at the window's effort level (ADR-039 D4); ``resume``
carries the start's entry, so the window runs on the entry's model as its
first launch did (:need:`DEC_ADR_037_D26`).

*The tries* (:need:`DEC_ADR_038_D19`). At most three in a series, 60 s, 5
minutes and 15 minutes after the loss each answers, opened or failed. A
window seen open for half an hour without a break begins a new series.
After the third nothing more is opened: the entry stays ``started``, nothing
is failed or paused, and one notice with a sound says how to go on. A window
the user opens is followed again; ``oracle chain resume`` renews the tries. A
pause withholds a try and spends none. Without the hand, or without a host
session id, one notice.

.. mermaid::

   stateDiagram-v2
       [*] --> Open: bound
       Open --> Gone: its process is dead, however it ended
       Open --> Unsure: /clear, a window in its worktree, or liveness not known
       Unsure --> Open: a host of its session is alive
       Unsure --> Gone: its process is dead
       Gone --> Opening: a try is due (60 s, 5 min, 15 min), not paused, a fresh look agrees
       Opening --> Open: seen alive (half an hour of it renews the tries)
       Opening --> Gone: it failed to open, or died again
       Gone --> Spent: three tries used, or no conversation to resume
       Spent --> Open: the user opened a window
       Spent --> Gone: oracle chain resume
       Open --> [*]: its session ended (its record decides)
       note right of Spent: reported stuck, said once, never paused or failed
       note right of Unsure: never reopened, stuck and said once after 10 min

**Stuck, idle and what is left over** (:need:`DEC_ADR_038_D20` to
:need:`DEC_ADR_038_D22`). While the followed job has no window the step keeps
``current.lost`` (since when, why, the next try), and the chain is reported
``stuck``: by ``oracle chain status``, by the page's chain line and Chain
screen, and, with no try left, by the ``stuck`` signal with cause ``window`` on
the job's own row, which ``assess`` raises from ``chainstep.lost_jobs``. The
step's one notice is the alert; the signal adds none. Every ten
minutes the step also settles each ``started`` entry that nobody follows by
its session's own record, with the rules a followed one ends by; a live
session, one started by hand included, is left alone. Since ADR-046 increment
4 (:need:`DEC_ADR_046_D8`) all of this is done for each followed start by
itself; still nothing starts while one is followed.

**An idle chain** (:need:`DEC_ADR_038_D21`, :ref:`ruling 16
<adr-038-ruling-16>`). An unpaused chain that follows nothing, with no waiting
window, no open window but the kept ones and an entry a hand-over would start,
is idle, and after ten minutes of that the step starts the entry itself. The
choice is ``chain.successor``'s, so loops, waits, proposals, the weekly usage
and the limits a user set hold it as they hold a hand-over. Outside the lock
the project is scanned afresh; then everything is judged again under the
lock and the start reserved, ``by: oracle``, so a hand-over's claim, ``oracle
chain start`` or a window just opened is never raced and no two ticks start
two. A start that does not come up is made once more ten minutes later, then
its entry is marked failed and the next one follows; after ``1 +
oracle.chain.failover`` such entries in a row nothing more starts by itself,
which is said once (``tried``). That is the oracle's entry in the table of
starters (``oracle/startpolicy``); a start of the user's or a finished
session's has its own, and one of an unknown starter is let go and never
failed. A window open and unbound after two bind waits
is left running and its entry failed, "unbound, needs attention". Until the
start, ``idle`` on the ledger says what the chain waits for: the ten minutes,
a limit, or the open window that holds the queue, by name.

.. mermaid::

   stateDiagram-v2
       [*] --> Idle: unpaused, nothing followed, nothing open, an entry could start
       Idle --> Held: a window opens, or a limit withholds it
       Held --> Idle: it closes, or lifts (the wait starts over)
       Idle --> Starting: ten minutes, a fresh look agrees
       Idle --> Told: a waiting window is there (D8)
       Starting --> Running: its session is bound (the count starts over)
       Starting --> Idle: did not come up, once more
       Starting --> Failed: did not come up twice, or open and unbound too long
       Failed --> Idle: the next entry
       Failed --> Said: too many entries failed in a row
       Said --> Idle: oracle chain resume, or oracle chain start

**``oracle chain start``** (:ref:`ruling 1 <adr-038-ruling-1>`). It starts
the queue's top runnable entry (or the ``--entry`` or ``--item`` named) as
one session recorded ``by: user``, and is refused (exit 2) while the project
has a live chained window: a start the ledger follows, or a waiting window,
whose name the refusal gives with ``invariant session next`` to run there.

**Withdrawn.** ``ChainStep.stall_action`` and ``oracle chain
continue|retry|close``; ``consent``, ``landed_action`` and ``oracle chain
consent|close-window|leave-open``; the report pause; the step's auto start,
its daily, machine and hours limits and its ``held`` notices; ``chain.ask_line``
and the ``oracle.chain.close_*`` settings, refused at load with the
withdrawal's words. The ``stalled`` signal stays the watcher's alert.

**The seams** are the hands' ``nudge`` (``_chain_typer``), ``resume``
(``_chain_resumer``, over ``_open_claude_window``) and ``look``
(``_chain_looker``, over ``scan_all`` and ``assess``), the step's ``settings``
(``chain.read_settings``); the suite replaces each, so no test types into a
terminal or opens a window.
