.. _adr-042:

ADR-042 — Launched sessions run detached in tmux, and a finished session's Claude is ended for sure
===================================================================================================

.. dec:: Launched sessions run detached in tmux, and a finished session's Claude is ended for sure
   :id: DEC_ADR_042
   :status: accepted
   :amends: DEC_ADR_007_B164, DEC_ADR_038_D6, DEC_ADR_038_D3, DEC_ADR_031_D16, DEC_ADR_009_D15
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_ATTENTION, COMP_ORACLE_CLOSEHOST, COMP_CLI_HOST_CLOSE, COMP_CLI_SESSION_NEXT, COMP_CORE_MANIFEST, COMP_ORACLE_CHAIN, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_TERMINAL_TABS, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL

   - **Status:** Accepted (2026-12-09, :ref:`ruling 8 <adr-042-ruling-8>`).
     The rulings below are the user's, given on 2026-12-09 and relayed to
     the session that writes this record (ff390ad0): rulings 1 to 4 with
     BUG_189, rulings 2 and 4 carrying the user's answers to the interview
     held that day, rulings 5 and 6 with BUG_192, ruling 7 with BUG_191,
     both of which the user folded into the same session, and rulings 8 and
     9 the user's answers to the record as first written. :ref:`Ruling 10
     <adr-042-ruling-10>` is the user's answer of 2026-12-10, given in the
     session that builds increment 6 (b5aeeef6), to the reaper's open
     questions: an abandoned session's window is always reaped unless the
     person typed into it after the abandon, and a window whose session is
     no longer on record is kept, narrowing :need:`DEC_ADR_042_D5`.
     :need:`DEC_ADR_042_D1`, :need:`DEC_ADR_042_D2` and
     :need:`DEC_ADR_042_D7` to :need:`DEC_ADR_042_D11` are the bug fixes
     the rulings ask for and are built (increments 1 to 3,
     :need:`DEC_ADR_042_I1`, :need:`DEC_ADR_042_I2`, :need:`DEC_ADR_042_I3`).
     :need:`DEC_ADR_042_D3` to :need:`DEC_ADR_042_D6`, written as design
     readings for increments 4 to 7, are accepted as written by ruling 8;
     those increments follow as sessions of their own. Increment 4, D3, is
     built (:need:`DEC_ADR_042_I4`), and so are increment 5, D4
     (:need:`DEC_ADR_042_I5`), increment 6, D5 (:need:`DEC_ADR_042_I6`), and
     increment 7, D6 (:need:`DEC_ADR_042_I7`).
   - **Date:** 2026-12-09
   - **Backlog:** BUG_189 (critical, high): a finished chained or launched
     Claude never exits, so Terminal windows pile up. BUG_192 (critical,
     high): the hand-over ends a busy successor window whose session never
     bound. BUG_191 (high, high): a failed hand-over leaves the chain with
     nothing to drive it, and the oracle page cannot start an idle chain.
   - **Amends:** :need:`DEC_ADR_007_B164`: the background ledger also holds
     the agent that carried a final teardown, so its hand-back is not the
     person's prompt (D1). :need:`DEC_ADR_038_D6`: once the successor is
     bound, the finished window's ``claude`` is ended for sure, SIGTERM then
     a hard kill after a bound (D2). :need:`DEC_ADR_038_D3`: a successor
     not bound in the wait whose window is busy is neither closed nor
     launched again (D9). :need:`DEC_ADR_031_D16`: a launched session runs in
     a detached tmux session rather than a Terminal tab, so nothing is left
     to close once its ``claude`` has gone (D3, increment 4).
     :need:`DEC_ADR_009_D15`: the page's confirmed Close is forced as the
     hand-over's end is, where D15 rejected SIGKILL after the grace (D2,
     :ref:`ruling 9 <adr-042-ruling-9>`).
   - **Amended 2026-12-23 for BUG_202** by :need:`DEC_ADR_042_D12` (what a
     launched window's command lines carry) and :need:`DEC_ADR_042_D13` (a
     pre-tool rule refuses a kill by name or command line). Both are the
     design pass's, made from the bug's entry; neither is a ruling of the
     user's.
   - **Amended 2026-12-23 for IDEA_098** by :need:`DEC_ADR_046` (accepted, not built):
     D10 and D11 in a batch, D13 always, as noted on each.
   - **Related:** ADR-005 (the launch), ADR-027 (the chain), ADR-029 (the
     oracle types into a window), BUG_098, BUG_100, BUG_164, BUG_166,
     BUG_167, BUG_168 (earlier window-end defects, each assuming Claude
     exits), IDEA_064, IDEA_068.

Context
-------

On 2026-12-09 eleven Terminal windows were open on the user's Mac, each with
a live ``claude`` in it. None was a "Process completed" tab: the tab
self-close of :need:`DEC_ADR_031_D16` acts only once Claude has exited, and
none had. One was a chained session in another managed project that had
landed and handed over; its successor was bound and running, yet the
finished window's ``claude`` was still alive hours later. The user called it
the highest-priority bug: "it is spamming the system".

The reproduction (BUG_189, ``tests/test_bug_189_repro.py``, 4787878) found
the cause on the hand-over's path. The teardown of each such landing ran in
an agent the window had dispatched; the attention record's background ledger
did not hold that agent (it opens an entry only for a launch the host
answered as asynchronous), so when the agent handed its report back to the
window, the hand-back counted as the person's prompt
(:need:`DEC_ADR_007_B164`: "an agent-message from a sender the ledger does
not hold is still a person's prompt"). The hand-over's end then read a
prompt above the landing's stamp, answered ``users``, typed its "may this
window close?" line and recorded ``asked``. Every ``asked`` outcome since
ADR-038 (seven) is this; every landing whose carrier the ledger held (forty)
ended. The landing record already names the carrier task; nothing in the end
read it.

A second weakness sits behind the first: the end sends one SIGTERM and,
when Claude does not exit within its grace, gives up and leaves the window.
And a window invariant opened is a Terminal tab, which stays on the screen
for as long as its Claude does.

The same day the user reported the opposite failure (BUG_192): a hand-over
ended two successor windows mid-work, each waiting on a question to the
user, because their invariant session never bound. The first window ran
``git diff docs/queue.json && invariant session start ...``; the diff held a
queue ref reading "chore: retire session handoff (queue-and-end)", the bind
hook's pattern matched "session handoff (" before the real start line,
adopting the id ``handoff`` raised, and the error was swallowed. The retry
window found that unbound session with ``session status`` and carried on
without ``session resume``, so it never bound either. Each time the bind
wait ran out, the hand-over closed the window with SIGTERM and finally marked
the entry failed.

That failure showed a third gap (BUG_191). The hand-over ended after the one
failed entry without trying another runnable one, and since ADR-038 the
oracle starts nothing on its own, so the chain read "running; following
nothing" with runnable entries queued. The oracle page offered no way to
start it; only ``invariant oracle chain start`` did.

Rulings
-------

.. _adr-042-ruling-1:

**Ruling 1 — background launch, and a reliable end** (2026-12-09).
Launched and chained Claude sessions run inside a detached tmux session
instead of a Terminal window. The user sees them through Claude Code Remote
Control (already passed as ``--remote-control``), and an open-in-Terminal
action, in the CLI and on the oracle page, attaches a Terminal window when
the user wants to take over at the Mac. Plus a forced end: once the
successor has bound, the finished session's Claude is terminated (SIGTERM,
then a hard kill after a bound), and a sweep reaps launched Claude processes
whose invariant session has landed, been abandoned or torn down.

.. _adr-042-ruling-2:

**Ruling 2 — tmux is the multiplexer** (2026-12-09). Interview answer: when
tmux is missing, ``doctor`` reports it with the fix line; ``init`` asks
"install tmux with Homebrew now?" and runs ``brew install tmux`` only on
yes; with no Homebrew it prints the manual step. Tests never touch a real
tmux.

.. _adr-042-ruling-3:

**Ruling 3 — a window the user typed into is theirs** (2026-12-09). The
existing ruling stands (:ref:`ADR-038 ruling 10 <adr-038-ruling-10>`): a
landed session the user typed into is never ended automatically. With
background launch it stays reachable through Remote Control and attach. So
the fix is to stop mistaking the carrier agent's hand-back for the person
typing, not to drop the typed-into exemption.

.. _adr-042-ruling-4:

**Ruling 4 — only invariant's own** (2026-12-09). The stale windows open
today are the user's to close; nothing touches them. Interview answer: the
reaper reaps only Claude processes invariant itself started in its own tmux
sessions; a Claude launched in Terminal before is never touched.

.. _adr-042-ruling-5:

**Ruling 5 — the hand-over never ends a busy window** (2026-12-09, BUG_192).
If, when the bind wait runs out, the successor's window has prompted, run
tools, or is waiting on the user, the hand-over leaves it running, marks the
entry "unbound, needs attention" and notifies the user; it ends only a
window that sat idle with no activity.

.. _adr-042-ruling-6:

**Ruling 6 — tell it rather than kill it** (2026-12-09, BUG_192, the user's
words): "Oracle or the session managers can send a message to the session
which is not following the correct orders and ask it to behave properly
instead of killing it."

.. _adr-042-ruling-7:

**Ruling 7 — an idle chain is started from the oracle page** (2026-12-09,
BUG_191). Fixed in this same session. The user expects to be able to start
or run a project's idle chain from the oracle page.

.. _adr-042-ruling-8:

**Ruling 8 — acceptance** (2026-12-09). Shown the record as first written,
the user accepted :need:`DEC_ADR_042_D3` to :need:`DEC_ADR_042_D6` as
written: the tmux launch host as the manifest's ``host.launch``, default
``tmux``; Open in Terminal in the CLI and on the page; a reaper of
invariant-named tmux sessions only; and tmux in ``init`` and ``doctor``,
asking before ``brew``. The record is accepted with them.

.. _adr-042-ruling-9:

**Ruling 9 — the page's Close is forced too** (2026-12-09). The oracle
page's confirmed Close (``oracle close-host``) also ends Claude for sure:
SIGTERM, then SIGKILL after ``oracle.chain.kill_after`` seconds when Claude
has not exited. It overturns the first writing of :need:`DEC_ADR_042_D2`,
which kept that Close to the one SIGTERM, and :need:`DEC_ADR_009_D15`'s
rejection of SIGKILL after the grace. :ref:`Ruling 5 <adr-042-ruling-5>`
is unchanged: a busy successor window that never bound is never ended.

.. _adr-042-ruling-10:

**Ruling 10 — what the reaper ends** (2026-12-10, session b5aeeef6, the
user's answers to the reaper's open questions). An abandoned session is
always reaped: the idle Claude of every abandoned session in an
``invariant-`` tmux session is ended, whether or not a queue entry names the
session and whatever ``oracle.chain.end_window`` says, unless the person
typed into the window after the abandon (:ref:`ruling 3
<adr-042-ruling-3>`). A window bound to a session no longer on record is
kept: it is the user's to close, never the reaper's. This narrows
:need:`DEC_ADR_042_D5`, which named a session "no longer on record" among
those the reaper ends.

Decisions
---------

- :need:`D1 <DEC_ADR_042_D1>`: The agent that carried a final teardown is held by the background ledger until it hands back
- :need:`D2 <DEC_ADR_042_D2>`: Once the successor is bound, the finished window's Claude is ended for sure, and so is the page's confirmed Close: SIGTERM, then a hard kill after a bound
- :need:`D3 <DEC_ADR_042_D3>`: A launch runs in a detached tmux session by default, behind the launcher port
- :need:`D4 <DEC_ADR_042_D4>`: Open in Terminal attaches a Terminal window to a running session
- :need:`D5 <DEC_ADR_042_D5>`: A reaper ends invariant's own launched Claude once its invariant session has ended
- :need:`D6 <DEC_ADR_042_D6>`: init and doctor know tmux
- :need:`D7 <DEC_ADR_042_D7>`: The bind reads only the line its own command printed, and a bind that fails is said, never swallowed
- :need:`D8 <DEC_ADR_042_D8>`: A window that finds its task's session already started resumes it, which binds it
- :need:`D9 <DEC_ADR_042_D9>`: A successor not bound in the wait whose window is busy is told to bind and waited for again, then left running and marked as needing attention
- :need:`D10 <DEC_ADR_042_D10>`: A failed hand-over goes on to the next runnable entry once, then leaves the chain visibly idle
- :need:`D11 <DEC_ADR_042_D11>`: The oracle page starts an idle chain at its first runnable entry
- :need:`D12 <DEC_ADR_042_D12>`: A launched window's command lines carry no user id and no word a common pattern hits
- :need:`D13 <DEC_ADR_042_D13>`: A pre-tool rule refuses a kill that picks its processes by name or command line
- :need:`I1 <DEC_ADR_042_I1>`: ADR-042 increment 1 as built: the carrier held, the forced end
- :need:`I2 <DEC_ADR_042_I2>`: ADR-042 increment 2 as built: the bind reads its own line, an unbound busy window is kept and told
- :need:`I3 <DEC_ADR_042_I3>`: ADR-042 increment 3 as built: the hand-over fails over, and the page starts an idle chain
- :need:`I4 <DEC_ADR_042_I4>`: ADR-042 increment 4 as built: the tmux launch host
- :need:`I5 <DEC_ADR_042_I5>`: ADR-042 increment 5 as built: Open in Terminal
- :need:`I6 <DEC_ADR_042_I6>`: ADR-042 increment 6 as built: the reaper
- :need:`I7 <DEC_ADR_042_I7>`: ADR-042 increment 7 as built: tmux in doctor and init

.. toctree::
   :maxdepth: 1

   ADR-042/D1
   ADR-042/D13
   ADR-042/I7

Increments
----------

Increments 1 to 3 are built in session ff390ad0; increments 4 to 7 follow,
each as a session of its own.

.. list-table::
   :header-rows: 1

   * - Increment
     - Builds
   * - 1
     - The core of BUG_189: the ledger holds the teardown's carrier (D1),
       and the hand-over's forced end with ``oracle.chain.kill_after`` (D2),
       with the page's forced Close of ruling 9. **Built**
       (:need:`DEC_ADR_042_I1`).
   * - 2
     - BUG_192: the bind reads its own line and says a failed bind (D7), a
       window that finds its session resumes it (D8), and a busy unbound
       successor is told, waited for again, then left running (D9). **Built**
       (:need:`DEC_ADR_042_I2`).
   * - 3
     - BUG_191: a failed hand-over fails over once, then leaves the chain
       visibly idle (D10), and the oracle page starts an idle chain (D11).
       **Built** (:need:`DEC_ADR_042_I3`).
   * - 4
     - The tmux launch host (D3): ``hosts/tmux``, ``host.launch``, the tmux
       typer, reader and close, the hand-over and the crash resume through
       it. **Built** (:need:`DEC_ADR_042_I4`), with D6's refusal of a launch
       with no tmux.
   * - 5
     - Open in Terminal (D4): ``oracle attach`` and the page's action.
       **Built** (:need:`DEC_ADR_042_I5`).
   * - 6
     - The reaper (D5): ``oracle/reaper``, a step of the watcher, ending
       invariant's own launched Claude once its session has ended.
       **Built** (:need:`DEC_ADR_042_I6`).
   * - 7
     - tmux in ``init`` and ``doctor`` (D6): the ``tmux`` row, and the
       question before ``brew install tmux``. **Built**
       (:need:`DEC_ADR_042_I7`).

Consequences
------------

- A landing carried by an agent ends its window once the successor is
  bound, as one carried by the window's own turn always did.
- A finished Claude that ignores SIGTERM no longer keeps its window: it is
  killed after ``oracle.chain.kill_after`` seconds, and so is one the user
  closes from the oracle page.
- A window the person typed into is still asked, never ended.
- Since increment 4, a launched session runs in a detached tmux session
  named ``invariant-<name>`` unless ``host.launch`` is ``terminal``; it is
  reached through Remote Control, and at the Mac through Open in Terminal
  (increment 5). The windows the user has open today stay theirs to close.
- Since increment 5, ``invariant oracle attach <session or host>`` and the
  page's "Open in Terminal…" on a session's detail open a Terminal window
  attached to the tmux session its Claude runs in; closing that window only
  detaches it. A window in no tmux session invariant named is refused, by
  name.
- Since increment 6, the watcher's reaper ends a Claude invariant launched in
  one of its own tmux sessions once its invariant session is torn down or
  abandoned and nothing keeps the window: not the user's typing after the
  end, not the waiting window, not ``--keep-open`` or, for a torn-down
  session, ``oracle.chain.end_window``. An abandoned session's window is
  always ended unless the user typed into it after the abandon (ruling 10).
  Each end is a line in the actions audit log. A window whose session has
  no record is left to the user.
- Since increment 7, ``doctor`` names tmux where ``host.launch`` is ``tmux``
  (found with its version, or missing with ``brew install tmux``), and an
  interactive ``init`` on a machine without it asks before running ``brew
  install tmux``.
- Since BUG_202, a launch file's path holds no user id and no word, so a
  pattern meant for something else does not meet a launched window there. A
  launch file is found by the path the command prints or ``--json`` carries,
  no longer by a telling name in the temporary directory.
- An agent in a managed project that runs ``pkill <name>``, ``killall
  <name>`` or ``kill $(pgrep ...)`` is refused, on a machine with one session
  as with many, and records its processes' pids instead.
