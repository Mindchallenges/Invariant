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
     9 the user's answers to the record as first written.
     :need:`DEC_ADR_042_D1`, :need:`DEC_ADR_042_D2` and
     :need:`DEC_ADR_042_D7` to :need:`DEC_ADR_042_D11` are the bug fixes
     the rulings ask for and are built (increments 1 to 3,
     :need:`DEC_ADR_042_I1`, :need:`DEC_ADR_042_I2`, :need:`DEC_ADR_042_I3`).
     :need:`DEC_ADR_042_D3` to :need:`DEC_ADR_042_D6`, written as design
     readings for increments 4 to 7, are accepted as written by ruling 8;
     those increments follow as sessions of their own. Increment 4, D3, is
     built (:need:`DEC_ADR_042_I4`).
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

Decisions
---------

.. dec:: The agent that carried a final teardown is held by the background ledger until it hands back
   :id: DEC_ADR_042_D1
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_007_B164
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_ATTENTION

   BUG_189, :ref:`ruling 3 <adr-042-ruling-3>`. The ``PostToolUse`` of a
   subagent's shell call that ran ``session teardown`` and whose output
   names the session it tore down is the landing's carrier
   (:need:`DEC_ADR_031_D5`): the host adapter already names it there, ``task``
   with the call's ``agent_id``. From the same evidence it now also leaves
   ``background-started`` for that id, of the kind ``agent``, so the
   attention store opens a ledger entry for the carrier as it does for an
   agent the host answered as launched. The carrier's hand-back then names a
   sender the ledger holds: its entry closes and no prompt is counted, by
   :need:`DEC_ADR_007_B164`'s own judgement, which is unchanged.

   *The design pass's readings*, each the fix's:

   - **Why the ledger, not the end.** The attention record's ``prompts``
     counts the person's turns, and the panel, the chain's "the person typed"
     and the hand-over all read it. Opening the entry where the carrier is
     evidenced keeps that count true for every reader; discounting the
     hand-back only in the hand-over's end, by the landing record's carrier,
     would leave the record saying the person typed, need the end to read a
     second record and count twice, and fix one reader of four.
   - **Why only the carrier.** A subagent's tool call proves the agent is
     running, but ``PostToolUse`` fires on every call: opening an entry on
     each would write on every call, against the record's read-first rule,
     and an agent whose report returns as its tool result, not as a
     hand-back, would leave an entry to lapse. The teardown's call is the one
     place an agent's later hand-back decides anything, and it fires once.
   - **A reader in the sequence.** ``PostToolUse``'s launch evidence is a
     sequence of readers the handler asks in turn (``_LAUNCH_READERS``: the
     host's asynchronous launch, then the teardown's carrier), each answering
     a ``background-started`` signal or nothing, the way ``_PROMPT_READERS``
     and ``_ENDED_READERS`` are; a further form is an entry, not a branch. The
     carrier's form is one helper (``_teardown_carrier``) that the carrier's
     write and the reader share. No arrow is added.
   - **Unchanged.** A hand-back from a sender the ledger does not hold still
     counts as the person's prompt; the window's own teardown (``main``)
     opens nothing; the landing's stamp is taken by the teardown before this
     hook runs, and the hand-over's end reads neither the ledger nor the
     carrier. A carrier nested under another agent hands back to that agent,
     not to the window: its entry lapses as any unheard entry does
     (``signals.background_work``) and the prompt count does not move.

.. dec:: Once the successor is bound, the finished window's Claude is ended for sure, and so is the page's confirmed Close: SIGTERM, then a hard kill after a bound
   :id: DEC_ADR_042_D2
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_038_D6, DEC_ADR_009_D15
   :affects: COMP_ORACLE_CLOSEHOST, COMP_CLI_HOST_CLOSE, COMP_CLI_SESSION_NEXT, COMP_CORE_MANIFEST, COMP_ORACLE_CHAIN, COMP_CLI_MAIN

   :ref:`Ruling 1 <adr-042-ruling-1>`, and :ref:`ruling 9
   <adr-042-ruling-9>` for the page's Close. The hand-over's end
   (``cli/host_close.end_landed_window``), once every guard of
   :need:`DEC_ADR_038_D6` holds (a bound successor, the landing's prompt
   stamp readable and not exceeded, the same ``claude`` by pid, start and
   tty), sends the one SIGTERM, waits ``oracle.chain.kill_after`` seconds for
   it to exit, and, still alive, sends SIGKILL to that one pid and waits up
   to ``KILL_WAIT_SECONDS`` again. Exited, the outcome is ``ended`` and its
   lines say it was forced; still alive after the kill, ``failed``.

   The oracle page's confirmed Close is forced the same way
   (:ref:`ruling 9 <adr-042-ruling-9>`): ``oracle close-host``, once every
   check it makes again has passed, sends the one SIGTERM, waits
   ``oracle.chain.kill_after`` seconds and, Claude still running, sends
   SIGKILL to that one pid and waits up to ``KILL_WAIT_SECONDS``. Exited, it
   says so with the line that it was killed, then closes the tab as before;
   still alive after the kill, it exits 1 ("Claude did not exit within 5 s
   of being killed; nothing else was done") and the window is left.

   *The design pass's readings*, each the fix's:

   - **Where the force lives.** ``oracle/closehost.end_then_close_tab``
     stays the one way invariant ends a Claude window and takes the bound
     as an argument, ``force_after``: none, the default, is the one SIGTERM
     and the grace it always had; a number is the forced end. The SIGKILL is
     a seam beside the SIGTERM (``HostSeams.kill``, ``send_sigkill``: one
     pid, never a group); a seam set without one cannot force and keeps the
     grace. ``close_host`` takes the same ``force_after`` and hands it on
     after its checks. Two callers pass a bound: the hand-over's end and
     ``oracle close-host``.
   - **The page's bound.** ``oracle close-host`` reads
     ``oracle.chain.kill_after`` from the project it runs in
     (``Manifest.locate`` from the working directory, not required): the
     page runs it in the host's project root, so it is that project's
     setting; run outside any project, it is the user level's or the default,
     10. The composition root (``cli/main.cmd_oracle_close_host``) reads it
     and passes it; the oracle reads no setting of its own for it. A
     manifest that does not load refuses the close before anything is
     signalled, as every command in that project refuses.
   - **What stays unforced.** The close of a successor that never bound
     (an idle window, ruling 5 and D9) and the user's yield of a work-free
     chained start (``_chain_closer``, close-host's path without the
     command) keep the one SIGTERM: ruling 9 names the page's Close, and
     ruling 1 the finished session's end after the bind, and nothing else.
     A busy window that never bound is not ended at all (D9).
   - **What still keeps the window.** Every doubt the end had keeps it, as
     before: an unreadable stamp or record (``unread``), a changed process
     (``failed``), and a prompt above the stamp (``users``, then ``asked``,
     :ref:`ruling 3 <adr-042-ruling-3>`). The force acts only after all of
     them pass.
   - **The setting.** ``oracle.chain.kill_after``, whole seconds of at least
     1, default 10, the grace the single SIGTERM always had; a boolean, zero
     or text is refused at load. Read into ``oracle/chain.ChainSettings``
     and passed by the composition root (``cli/main._hand_over_hands``).
     The landing outcome stays ``ended``: whether it was forced is in the
     hand-over's lines, not a new outcome every reader would have to learn.

.. dec:: A launch runs in a detached tmux session by default, behind the launcher port
   :id: DEC_ADR_042_D3
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_031_D16
   :affects: COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_TERMINAL_TABS, COMP_CORE_MANIFEST, COMP_CLI_MAIN

   *Design reading, accepted as written by* :ref:`ruling 8
   <adr-042-ruling-8>`, increment 4, :ref:`rulings 1 and 2 <adr-042-ruling-1>`.
   Every window invariant opens (``oracle start-session``, the hand-over,
   the crash resume) goes through ``hosts/claude_code_launch.Launcher``,
   the port the CLI is handed. A new adapter, ``hosts/tmux``'s
   ``TmuxLauncher`` (``patterns.rst#gof.strategy`` beside
   ``TerminalLauncher``), runs the plan's line as the command of a detached
   tmux session, ``tmux new-session -d -s invariant-<label>``, so the
   session ends when its ``claude`` exits and nothing is left on a screen.
   The ``invariant-`` prefix is what marks a session as invariant's own
   (:ref:`ruling 4 <adr-042-ruling-4>`). Remote Control is passed as today.
   The launch host is a setting, ``host.launch`` (``tmux`` or
   ``terminal``), default ``tmux``; ``terminal`` keeps today's Terminal
   window and its self-closing tab. The tab-bound seams (the typer, the
   reader, the tab close) gain tmux adapters keyed by the session name, so
   the oracle's talk path and the hand-over's typed lines reach a tmux
   window too (``tmux send-keys``, ``tmux capture-pane``); the oracle keeps
   importing none of them.

.. dec:: Open in Terminal attaches a Terminal window to a running session
   :id: DEC_ADR_042_D4
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CMD_ORACLE, COMP_ORACLE_WEBACTIONS, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   *Design reading, accepted as written by* :ref:`ruling 8
   <adr-042-ruling-8>`, increment 5, :ref:`ruling 1 <adr-042-ruling-1>`.
   ``invariant oracle attach <session or host>`` opens a Terminal window
   running ``tmux attach -t <name>`` for a session invariant launched in
   tmux, and refuses any other (it names the window it cannot attach). The
   oracle page offers the same action as "Open in Terminal" on such a row,
   run through the page's action path. Closing the attached window detaches
   it; it never ends Claude.

.. dec:: A reaper ends invariant's own launched Claude once its invariant session has ended
   :id: DEC_ADR_042_D5
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_ORACLE_CHAINSTEP, COMP_CLI_HOST_CLOSE, COMP_DOMAINS_SESSION

   *Design reading, accepted as written by* :ref:`ruling 8
   <adr-042-ruling-8>`, increment 6, :ref:`rulings 1, 3 and 4
   <adr-042-ruling-1>`. A step of the oracle's watcher lists invariant's own
   tmux sessions (the ``invariant-`` prefix, through a port the CLI
   injects) and the ``claude`` each runs, and ends (SIGTERM, then
   ``oracle.chain.kill_after``, then SIGKILL, then the tmux session) one
   whose invariant session is torn down, abandoned or no longer on record,
   unless the person typed into it after its landing (ruling 3). A Claude
   in a Terminal window, or in a tmux session invariant did not name, is
   never touched (ruling 4). It runs on the watcher's cadence and writes
   one line per reaped session to the actions audit log.

.. dec:: init and doctor know tmux
   :id: DEC_ADR_042_D6
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CLI_ONBOARDING, COMP_CMD_SETUP

   *Design reading, accepted as written by* :ref:`ruling 8
   <adr-042-ruling-8>`, increment 7, :ref:`ruling 2 <adr-042-ruling-2>`.
   Where ``host.launch`` is ``tmux``, ``doctor`` has a ``tmux`` row: found
   (with its version), or missing with the fix line ``brew install tmux``.
   ``init`` asks "Install tmux with Homebrew now?" and runs ``brew install
   tmux`` only on yes; with no Homebrew it prints the manual step. A launch
   with tmux missing refuses, naming the same fix, rather than falling back
   silently.

.. dec:: The bind reads only the line its own command printed, and a bind that fails is said, never swallowed
   :id: DEC_ADR_042_D7
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_HOSTS_CLAUDE_CODE

   BUG_192. The ``PostToolUse`` of a shell call that ran ``session start``
   or ``session resume`` binds the window to the session the command
   printed. Its output is read as the command prints it: the JSON
   document's ``session.id`` first; else only a line that *is* the result,
   ``session <id> (<name>) registered`` or ``session <id> (<name>)
   resumed``, anchored at the start of a line, and the last such line when
   a compound call printed more than one. Any other "session X (" text in
   the output (a diff, a log, a queue ref) is not read. When adopting the
   id raises (the session is another window's, or this window holds
   another), the hook no longer swallows it silently: its response tells
   the window, as the hook's ``additionalContext``, that it was not bound,
   why, and the command that binds it (``invariant session resume <id>``).
   The command's own result is never changed.

.. dec:: A window that finds its task's session already started resumes it, which binds it
   :id: DEC_ADR_042_D8
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CORE_MANIFEST, COMP_CLI_SESSION_NEXT

   BUG_192, :ref:`ruling 6 <adr-042-ruling-6>`. A window carries on an
   existing session only through ``invariant session resume``, the command
   that binds a window to a session it did not start. The shipped chain and
   reproduce-first prompts (``DEFAULT_CHAIN_PROMPT``,
   ``DEFAULT_REPRODUCE_PROMPT``) still open with "First run invariant
   session start" (BUG_158), and now say: when this task's session already
   exists, run ``invariant session resume <its name>`` instead. The line the
   hand-over types into an unbound busy window (D9) says the same. A
   project's own prompt template is taken as written.

.. dec:: A successor not bound in the wait whose window is busy is told to bind and waited for again, then left running and marked as needing attention
   :id: DEC_ADR_042_D9
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_038_D3
   :affects: COMP_CLI_SESSION_NEXT, COMP_CLI_MAIN, COMP_ORACLE_ATTENTION

   BUG_192, :ref:`rulings 5 and 6 <adr-042-ruling-5>`. When the bind wait
   runs out, the hand-over asks whether the successor's window is busy
   before it does anything to it (``HandOverHands.busy``). Busy: the window
   is alive and its host has recorded any activity, a prompt, a turn, a
   wait on the person or background work, in its attention record, which
   its hooks write from its first prompt on. Idle: no live process, no host
   session for the pid, or no record. An idle window is closed and launched
   once more, as before. A busy window is never ended:

   1. it is told, by a line typed into it (``HandOverHands.nudge``), that
      its invariant session is not bound and what binds it: ``invariant
      session resume <name>`` as a command of its own when its task's
      session exists, else ``invariant session start`` (D8); then the
      hand-over waits ``oracle.chain.bind_wait`` once more;
   2. bound in that wait, the hand-over goes on as for any bound successor;
   3. still not bound, the entry is marked ``failed`` with the reason
      "unbound, needs attention" and the busy line as its detail, through
      the ledger's ``session_failed``, which notifies the user; the window
      is left running, and the finished window stays, its outcome
      ``unbound`` (ADR-038 ruling 4).

   *The design pass's readings*, each the fix's:

   - **Where the fact comes from.** The pid's host session id is the host's
     per-process records (``host_of``, already a hand); the activity is the
     attention record of that host under the project's state root, read
     through the composition root (``cli/main._hand_over_hands``,
     ``host_close.window_seams``). The judgement of a record,
     ``session_next.busy_window``, is pure over the document; the oracle
     imports nothing of ``hosts/``.
   - **Telling is host-neutral.** The line goes through the hand-over's
     ``type`` hand, the one the finished window's lines take, keyed by what
     the host gives the window (today the Terminal tab's tty, under the
     oracle's typist lock). Terminal's typing needs macOS's Apple Events
     permission and fails without it ("Access not allowed", -10003), so it
     is not reliable; increment 4's tmux launch host types with ``tmux
     send-keys`` into the session's pane, which needs no such permission,
     behind the same hand (D3). A line that cannot be typed, or a window
     waiting on a permission or a question, where typed text would answer
     the prompt, is not typed; the notice says so, and the wait goes on.
   - **Why "failed" carries it.** The queue has no state between
     ``started`` and ``failed`` that the chain leaves alone; ``failed`` is
     never relaunched and shows its reason, which is what "needs attention"
     asks. A queue state of its own is the user's call, not this fix's.
   - **Not built here.** The oracle's health check (ADR-038 D9) telling an
     unbound window the same; it already types its one message into a live
     session's window.

.. dec:: A failed hand-over goes on to the next runnable entry once, then leaves the chain visibly idle
   :id: DEC_ADR_042_D10
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_038_D3
   :affects: COMP_CLI_SESSION_NEXT, COMP_CORE_MANIFEST, COMP_ORACLE_CHAIN

   BUG_191. When an entry fails in the hand-over (its launch raised twice, or
   its idle window never bound twice, ADR-038 D3), the entry is marked
   failed as before, and the hand-over chooses again: the next runnable
   entry, by the same ``oracle/chain.successor``, is claimed, launched and
   waited for as the first was. It goes on to at most
   ``oracle.chain.failover`` further entries (whole number, at least 0,
   default 1): a failure that is the machine's, not the entry's (no
   ``claude``, a broken launch), would otherwise fail the whole queue. Once
   a further entry binds, the hand-over ends as any bound one does. When
   the failovers are spent, or nothing else is runnable, the chain follows
   nothing: one notice and the line typed into the finished window say
   that the project's chain is idle and how to start it (the oracle page's
   Chain screen, or ``invariant oracle chain start <project>``); the
   finished window stays, its outcome ``unbound``. A busy window left
   running (D9) is not failed over: its work goes on beside nothing else,
   and the user is already asked to attend to it.

.. dec:: The oracle page starts an idle chain at its first runnable entry
   :id: DEC_ADR_042_D11
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_027_D34
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_WEBACTIONS

   BUG_191, :ref:`ruling 7 <adr-042-ruling-7>`. A chain that follows
   nothing, is not paused and has a queued entry that is no proposal and
   waits on nothing offers ``start`` on that first runnable entry
   (``chainview._offers``), the action the page already runs for a
   proposal: the server derives ``invariant oracle chain start <project>
   --entry Q<n>`` from a fresh read, the confirm names it, and the step runs
   as every chain action does (``webactions``), so the oracle runs a CLI
   step and imports nothing of ``hosts/``. The Chain screen shows it on a
   "Nothing is running" card with a Start button, and beside a landed or
   waiting window's card when one is shown. A paused chain offers Resume,
   not Start.

   *The design pass's readings*, each the fix's:

   - **The rule it replaces.** ADR-027 increment 3 offered Start only for a
     propose-mode entry and a backlog proposal, since the oracle then started
     every auto entry itself (:need:`DEC_ADR_027_D34`). Since
     ADR-038 nothing starts an idle chain, so that rule left the user with no
     start (ruling 7). The suite's ``test_the_queue_offers_up_down_and_remove_by_position``
     (``tests/test_adr_027_inc3.py``) asserted the old rule for an idle auto
     entry and now asserts this one; a chain following a start still offers
     no Start (``test_a_running_start_offers_no_start_and_no_stall_action``).
   - **Only the first runnable entry.** Start begins the chain where it would
     have gone on; a later entry is reached by moving it up first, so the
     page offers one way to start, not a second queue order.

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
     - Open in Terminal (D4): ``oracle attach`` and the page's action. To
       follow as a session of its own.
   * - 6
     - The reaper (D5). To follow as a session of its own.
   * - 7
     - tmux in ``init`` and ``doctor`` (D6). To follow as a session of its
       own.

.. dec:: ADR-042 increment 1 as built: the carrier held, the forced end
   :id: DEC_ADR_042_I1
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_CLOSEHOST, COMP_CLI_HOST_CLOSE, COMP_CORE_MANIFEST, COMP_ORACLE_CHAIN

   :need:`DEC_ADR_042_D1` and :need:`DEC_ADR_042_D2` as written. The
   reproduction's test (``tests/test_bug_189_repro.py``) is green with its
   expected-failure marker gone and its assertion unchanged; its setup gains
   the carrier's ``PostToolUse`` (the teardown run by the agent whose
   hand-back follows), which every real landing with a recorded task carrier
   has. ``oracle close-host`` is forced after ``oracle.chain.kill_after`` as
   ruling 9 asks, built in the same session once the user had ruled:
   ``close_host`` takes ``force_after`` and the CLI's join passes the bound.
   Nothing of D3 to D6 is built: windows still open in Terminal, and
   nothing reaps.

.. dec:: ADR-042 increment 2 as built: the bind reads its own line, an unbound busy window is kept and told
   :id: DEC_ADR_042_I2
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_HOSTS_CLAUDE_CODE, COMP_CLI_SESSION_NEXT, COMP_CLI_MAIN, COMP_CORE_MANIFEST

   :need:`DEC_ADR_042_D7` to :need:`DEC_ADR_042_D9` as written, built in the
   same session as increment 1 (the user's scheduling ruling on BUG_192).
   ``HandOverHands`` gains ``busy`` and ``nudge``; ``HandOverParts`` gains
   ``activity``, the attention record of a host. The reason "unbound, needs
   attention" is ``session_next.ATTENTION_REASON``.

.. dec:: ADR-042 increment 3 as built: the hand-over fails over, and the page starts an idle chain
   :id: DEC_ADR_042_I3
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CLI_SESSION_NEXT, COMP_CORE_MANIFEST, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL

   :need:`DEC_ADR_042_D10` and :need:`DEC_ADR_042_D11` as written, built in
   the same session (the user's scheduling ruling on BUG_191).
   ``HandOver`` takes ``failover`` beside ``bind_wait``, from
   ``ChainSettings.failover``; the composition root hands both.

.. dec:: ADR-042 increment 4 as built: the tmux launch host
   :id: DEC_ADR_042_I4
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_HOSTS_TMUX, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_CORE_MANIFEST, COMP_CLI_MAIN, COMP_ORACLE_CLOSEHOST, COMP_ORACLE_LAUNCHD

   :need:`DEC_ADR_042_D3` as written, in session b50a9a81, with the
   refusal :need:`DEC_ADR_042_D6` asks of a launch with tmux missing, which
   sits in the launcher. Nothing of D4 to D6's ``init`` and ``doctor`` rows
   is built. *The design pass's readings*, each the increment's:

   - **The launcher.** ``hosts/tmux.TmuxLauncher`` is the second
     ``Launcher`` (``patterns.rst#gof.strategy``, beside
     ``TerminalLauncher``). It runs ``tmux new-session -d -s
     invariant-<name> -x 200 -y 50 -c <cwd> <typed line>``: the plan's own
     typed line (``exec env -u … /bin/sh <launch file>``), so the launch
     file, the claim token, the host markers unset, the checkout the file
     enters and the successor watch are the Terminal launch's, unchanged.
     ``<name>`` is the plan's name with every character tmux will not take in
     a session name (anything but letters, digits, ``_`` and ``-``) made
     ``-`` (``session_name``); the ``invariant-`` prefix marks the session as
     invariant's own (ruling 4). A detached session has no client to size
     it, so it is drawn 200 columns by 50 rows (``COLUMNS``, ``ROWS``), what
     the reader reads being a full screen as in a Terminal window; an
     attached client resizes it. ``tmux`` runs without the host markers and
     the claim token (``LAUNCH_UNSET``): a tmux server the launch starts
     keeps the environment it started with for every session, the user's own
     included. With no ``tmux`` on ``PATH`` the launch is refused before
     anything runs, naming ``brew install tmux``, ``invariant oracle
     install`` for an agent whose ``PATH`` does not find it, and
     ``host.launch: terminal`` (D6); a session tmux will not start (a name
     in use) is refused with tmux's reason and the line to run by hand.
   - **The setting.** ``host.launch``, ``tmux`` by default, is read where
     the window opens (``Manifest.locate`` at the root, the user level
     below it), as ``host.window_model`` is. The manifest judges its shape
     only, one line of text, as it judges ``host.kind``; which launch hosts
     exist is the composition root's registry, ``LAUNCH_HOSTS`` in
     ``cli/main`` (``tmux``, ``terminal``), which refuses any other name,
     naming them, before a plan is written. Each entry is data, not a branch,
     a ``LaunchHost`` (``patterns.rst#gof.abstract-factory``): the launcher,
     the terminal-app port the plan ends with (Terminal's
     ``TerminalAppTabs``, none for tmux), whether the window closes itself
     with nothing armed, and how the lines a start prints say where it runs.
   - **One way in.** ``_open_claude_window`` stays the one way invariant
     opens a Claude window, so ``oracle start-session``, the hand-over
     (through ``start-session``'s steps), the crash resume
     (``_chain_resumer``), ``session handoff`` and the dashboard's terminal
     step all launch with the root's ``host.launch``. The suite's seam
     ``_handoff_launcher`` is unchanged; its real launcher,
     ``ConfiguredLauncher`` (``patterns.rst#gof.proxy``), launches each plan
     with the launcher of the launch host at the plan's root.
   - **The window closes itself; the tab close needs no tmux command.** A
     tmux session ends with its command, the launch file, which ends with
     Claude, so nothing is left to close. The plan marks the typed line
     ``INVARIANT_TAB=self_closing`` as it does for an armed Terminal tab
     (``plan_launch(self_closing=True)``), and ``closehost`` reads the mark
     for any window with a tty, not only one Terminal owns: the hand-over's
     end, the stall's close and the page's Close say "Claude ended; its
     window closes itself", and ask Terminal nothing. The one tmux command
     that ends a session, ``kill-session``, is the reaper's (D5,
     increment 6).
   - **How a tmux window is addressed.** By its tty, as every window is:
     the tty is what the host's process facts give a ``claude``, in a
     Terminal tab or a tmux pane alike, so the hand-over's hands, the
     typist's lock, the oracle's talk path and every caller keep their key.
     ``TmuxTyper`` and ``TmuxReader`` (``patterns.rst#gof.chain-of-responsibility``)
     look the tty up among the panes of the tmux sessions named
     ``invariant-`` (``tmux list-panes -a``, ``TmuxPanes``) and address the
     one found by its pane id in that session: ``send-keys -l`` the line,
     then ``Enter`` after ``TYPE_PAUSE_SECONDS`` as Terminal's second
     Return; ``Escape``; ``Up`` and ``Down`` before an answer's text;
     ``capture-pane -p`` for what it shows. A tty no such pane holds (no
     tmux, no server, a Terminal tab, a session invariant did not name) goes
     to the next in the chain, Terminal's typer and reader, unchanged.
     Typing needs no Apple Events permission, which D9's nudge lacked.
     tmux reads an argument that ends in ``;`` as the end of a command, so a
     text that ends in one is sent with it escaped (``literal``).
   - **The runner and the pane finder.** ``Tmux`` is the one runner every
     ``tmux`` call goes through (``patterns.rst#gof.facade``): behind it
     are finding ``tmux`` on ``PATH``, the environment less
     ``LAUNCH_UNSET``, the timeout and the answer as a ``Ran``, and the
     launcher, the pane finder and both links ask it for the one operation
     they need, ``tmux <args>``. Injected, it is also the suite's one seam,
     which asserts the argv. ``TmuxPanes`` names no catalogue pattern, as
     none fits: it is one read query both links share, a tty to the
     ``Pane`` of an ``invariant-`` session or none; it stores and writes
     nothing and implements no interface an inner layer owns, so it is no
     repository, and it has no second implementation to make it a
     strategy. ``Ran`` and ``Pane``, what a call answered and what a
     listing found, are values (``patterns.rst#domain.value-object``).
   - **No shell-only refusal in tmux.** Terminal refuses a tab where only a
     shell runs. An invariant session's pane runs the launch file, which
     ends with Claude, so no shell is ever at its prompt; a pane whose
     process has died is ``no_claude``.
   - **The oracle's agents.** The watcher's crash resume and the page's start
     launch from the LaunchAgents, so ``tmux`` joins the programs their
     ``PATH`` is built to find (``NEEDED_PROGRAMS``, ``WEB_PROGRAMS``); an
     agent installed before this finds it once ``invariant oracle install``
     (and ``--web``) runs again, which ``doctor``'s programs row already
     says.
   - **A failed start in tmux.** The launch file still pauses for Return
     after a failed start (IDEA_035); in a detached session that leaves the
     session open until someone attaches (``tmux attach -t
     invariant-<name>``, increment 5's Open in Terminal) and presses Return.
     The launch still fails at once with the line to run by hand.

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
  reached through Remote Control, and ``tmux attach`` until increment 5
  puts Open in Terminal on the page. The windows the user has open today
  stay theirs to close.
