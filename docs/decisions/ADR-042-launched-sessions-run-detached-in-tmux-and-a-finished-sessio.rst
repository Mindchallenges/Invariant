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

   *Narrowed by* :ref:`ruling 10 <adr-042-ruling-10>`: a window whose
   session is no longer on record is kept, not ended; an abandoned session's
   window is ended whatever ``oracle.chain.end_window`` says, unless the
   person typed into it after the abandon.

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

   *Amended 2026-12-23 by* :need:`DEC_ADR_046` (IDEA_098, accepted, not built): in a batch a
   hand-over that failed leaves its place to the step (:need:`DEC_ADR_046_D7`).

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

   *Amended by* :need:`DEC_ADR_038_D21` (ADR-038 ruling 16, 2026-12-22): the
   chain left idle so is started again by the oracle after ten quiet
   minutes, with its own bound.

.. dec:: The oracle page starts an idle chain at its first runnable entry
   :id: DEC_ADR_042_D11
   :status: accepted
   :part_of: DEC_ADR_042
   :amends: DEC_ADR_027_D34
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_WEBACTIONS

   *Amended 2026-12-23 by* :need:`DEC_ADR_046` (IDEA_098, accepted, not built): in a batch the page
   offers no Start (:need:`DEC_ADR_046_D7`).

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

.. dec:: A launched window's command lines carry no user id and no word a common pattern hits
   :id: DEC_ADR_042_D12
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_TMUX

   BUG_202. On 2026-12-22 an agent ran ``pkill -f 'cat$' -U <uid>`` to end a
   stray ``cat`` of its own, and the windows of other sessions, in two
   projects, ended. BSD ``pkill`` stops reading options at the first pattern,
   so the user id was one more pattern, and with ``-f`` it was searched in
   every whole command line. Two lines of each launched window outlive its
   start, and both held the id: the launch shell's (``/bin/sh <launch
   file>``), in a folder named ``invariant-handoff-<uid>``, and the tmux
   server's, which keeps the first launch's typed line for as long as it runs.

   The folder is now named by sixteen capital letters derived from the user
   id, and each launch file by eight random ones: ``<temporary
   directory>/<16 letters>/<8 letters>``. No digit, no lower-case letter and
   no word is in either name.

   *The design pass's readings*, each the fix's:

   - **Private to one user without naming them.** On a shared temporary root
     a fixed name would be the first user's and refuse every other, so the
     name still differs per user. It is the first 64 bits of a SHA-256 over a
     fixed text and the user id, each half-byte written as one of sixteen
     consonants. The same user gets the same folder every time, which is what
     the sweep and the preview need; two users do not collide in practice, and
     if they did, or if somebody made the folder first, the launch is refused
     as before. The digest hides nothing and need not: a user id is no secret,
     it only must not be there to match.
   - **Letters only is what makes it hold for every user.** A digest in
     hexadecimal, or the digits ``mkstemp`` puts in a random name, would hold a
     short id such as ``20`` or ``501`` by chance. With no digit in either
     name no user id can be in them.
   - **Capitals, no vowels, no suffix.** ``handoff-`` and ``.sh`` are gone from
     the file's name, and ``invariant-handoff-`` from the folder's: each is a
     word somebody ends processes by. ``pkill`` compares case unless given
     ``-i``, and the words people give it are lower-case; with no vowel the
     letters form no word under ``-i`` either, though a pattern of two or three
     consonants can still meet one by chance. ``X`` is left out of the
     alphabet, so a preview's ``XXXXXXXX`` is never a real file's name and is
     exactly as long as one.
   - **The checks stay.** The folder is outside every project, made mode 0700,
     and refused when it is a link or not this user's. The file is created
     exclusively, mode 0600, never through a link, by this module rather than
     ``mkstemp``, whose random part has digits; a name already taken is drawn
     again. The typed line is shorter than it was, so ``MAX_CANON`` holds.
   - **Old folders are still swept.** Each staging also sweeps
     ``invariant-handoff-<uid>`` beside today's folder, for launch files older
     than ``LAUNCH_FILE_TTL_SECONDS``. It is never created and never followed
     when it is a link, and one another user owns is left alone. In both
     folders only this module's own names are touched, in either spelling, and
     the age read is the entry's own, not that of a file it links to. The
     folder itself is left, empty.
   - **What cannot be taken out**, and what :need:`DEC_ADR_042_D13` covers
     instead: the ``invariant-`` prefix of the tmux session, which marks a
     session as invariant's own (:ref:`ruling 4 <adr-042-ruling-4>`), and the
     window's name after it; the checkout's path, tmux's ``-c``; the names of
     the variables the typed line sets and unsets, and the claim token, a
     session id and a time, whose digits can hold a short id by chance; the
     temporary directory's own path, which is the system's or the user's
     (``TMPDIR``) and on some systems holds the id; ``claude``'s own command
     line, with its name, flags and first prompt; and the names ``sh``,
     ``tmux`` and ``claude``. A tmux server already running keeps the line it
     was started with until it ends.
   - **No new abstraction.** A name function, a file creation and a sweep over
     two folders; no catalogue pattern is applied and none is needed.

.. dec:: A pre-tool rule refuses a kill that picks its processes by name or command line
   :id: DEC_ADR_042_D13
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CORE_KILLS, COMP_CORE_RULES, COMP_CORE_SHELL

   *Amended 2026-12-23 by* :need:`DEC_ADR_046` (IDEA_098, accepted, not built): the reader of what
   stands in front of a command moves to ``core/shell``, since a second rule needs it; what this
   rule refuses does not change (:need:`DEC_ADR_046_D18`).

   BUG_202. ``session.no_machine_wide_kill`` is evaluated at
   ``pre-tool-use``, on every call that carries a shell command, in a managed
   project, with or without a session. It refuses a command that signals
   processes picked by name or command line, because on a machine where
   several sessions run such a pick reaches other sessions' windows, and names
   the way that reaches only one's own: the pid recorded when the process was
   started.

   *The design pass's readings*, none a ruling of the user's:

   - **Level: block in all three profiles.** The profiles keep ``block`` in
     every one of them for damage that is expensive or impossible to undo, as
     the isolation rules do; a window ended in the middle of its work is that,
     and it is another session's. A project lowers it as it lowers any rule
     (``invariant rules loosen``, the user's ruling, ADR-021), and one call
     is let through by ``invariant override``.
   - **Refused.**

     * ``pkill`` with a pattern, or with only a user, group or terminal to
       pick by, whatever the signal, with or without ``-f``: plain ``pkill
       node`` ends every session's ``node``.
     * ``killall`` with a name, or with ``-u``, ``-t`` or ``-c``.
     * ``kill`` given what ``pgrep``, ``pidof`` or a whole-machine ``ps``
       lists, in a substitution (``kill $(pgrep -f x)``) or through a pipe
       (``ps aux | grep x | awk '{print $2}' | xargs kill``): the same pick in
       two steps.
     * ``kill -9 -1``: pid ``-1`` is every process the user may signal.
   - **Bounded, so not refused.** ``pkill`` and ``pgrep`` with ``-P <pid>``,
     ``-F <pidfile>``, ``-g <group>`` or ``-s <session>`` pick among processes
     a number names, whether or not a pattern narrows them further. Not when
     ``-v`` turns the pick round, nor for parent ``1`` or ``0``, whose
     children are every program the system started and the tmux server with
     them, nor when the number itself comes from an unbounded listing. ``-t``
     does not bound: a terminal is somebody's window.
   - **Options count only before the first pattern.** That is how macOS and
     the BSDs read ``pkill``, and it is the incident: ``pkill -f x -P 123``
     matches ``x``, ``-P`` and ``123``. Linux takes options anywhere, so there
     the same line is bounded; it is refused all the same, since the form
     with the option first means one thing on both, and the refusal says so.
   - **Signals nothing, so not refused.** ``pgrep``, ``pidof`` and ``ps``
     alone; signal ``0``; ``kill -l``; ``killall -l``; ``killall -d`` and
     ``killall -s``, which list on macOS. On Linux ``-s`` takes a signal, so
     ``killall -s KILL node`` is refused and ``killall -s node`` is not: the
     word after ``-s`` tells the two apart without asking which system it is.
   - **What it reads through.** A command after ``;``, ``&&``, ``||``, ``|``,
     ``&``, a newline or a reserved word, in parentheses or braces; behind
     variable assignments, a path, and ``env``, ``command``, ``exec``,
     ``builtin``, ``sudo``, ``doas``, ``nohup``, ``nice``, ``time``,
     ``timeout``, ``setsid``, ``stdbuf``, ``caffeinate`` and ``xargs``;
     inside ``$(...)`` and backquotes; and in the text given to ``sh -c`` (and
     ``bash``, ``zsh``, ``dash``, ``ksh``), ``eval`` and ``trap``.
   - **What it leaves as text.** A quoted argument, a commit message, a
     search pattern, a comment and a heredoc's body are words, not commands,
     and are never refused.
   - **What it cannot see.** The rule reads the text of one shell call and
     nothing else, so it is a guard against a slip, not a barrier. Not seen: a
     script or a make target that kills; a program or a pid list held in a
     variable (``pids=$(pgrep x); kill $pids``) or read by a loop; a heredoc
     fed to a shell; another language's kill call; a command behind a program
     not listed above (``find -exec``, ``watch``, ``env -S``) or in a
     ``function name { ... }``; a command
     run on another machine or in a container; other programs that end many
     processes at once (``tmux kill-server``, ``fuser -k``, ``launchctl``); a
     text whose quotes this reader cannot balance; and a pid that is simply
     somebody else's. As every rule, it is not evaluated where no hook runs.
   - **The wording.** What the command would have hit, in words ("every
     process on this machine whose whole command line matches ..."); that other
     sessions' windows are among them; where an option stood after the first
     pattern, that it is a pattern there. Then the way out, in this order:
     record the pid at the start and end that one (``<command> & echo $! >
     <file>``, later ``kill "$(cat <file>)"``); ``pkill -P <pid>``, options
     first, for what one of your processes started; ``pgrep -fl <pattern>`` to
     see what a pattern matches, which signals nothing; and, where only a name
     can reach it, asking the user before the one-call override.
   - **Where it lives.** ``core/shell`` gains ``commands``, the simple
     commands of a script as bash splits them, beside the readers it has; its
     lexer is shared, and what ``lex`` answers is unchanged. ``core/kills`` is
     new: what the kill programs' arguments mean changes when those programs
     do, not when the shell's grammar does. It is one pure function,
     ``machine_wide``, from the command's text to a ``WideKill`` or none. The
     rule in ``core/rules`` words the answer. No host and no application is
     named in any of them, and the host adapter is unchanged: it evaluates
     every ``pre-tool-use`` rule. This is host code, no plug-in.
   - **Patterns.** ``WideKill`` and ``SimpleCommand`` are values
     (``patterns.rst#domain.value-object``), as are the module's own
     ``_Program``, ``_Wrapper`` and ``_Pick``. Each kill program is a reader in
     a table keyed by its name, and so is each listing and each wrapper
     (``patterns.rst#gof.strategy``): a further program is an entry, not a
     branch.
   - **ADR-044's list of rules** (:need:`DEC_ADR_044_D3`) was written before
     this rule. Its answer there is the one the other pre-tool rules share:
     ``step``, asked again at the next command.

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

.. dec:: ADR-042 increment 5 as built: Open in Terminal
   :id: DEC_ADR_042_I5
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CMD_ORACLE, COMP_CLI_MAIN, COMP_HOSTS_TMUX, COMP_HOSTS_TERMINAL_TABS, COMP_ORACLE_SCAN, COMP_ORACLE_ATTACH, COMP_ORACLE_PANEL, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_WEBPAGE

   :need:`DEC_ADR_042_D4` as written, in session 1b0d4be8, with
   :ref:`ruling 4 <adr-042-ruling-4>`'s bound: only a tmux session invariant
   named is attached. Nothing of D5's reaper is built. *The design pass's
   readings*, each the increment's:

   - **What the command finds.** ``invariant oracle attach <session or
     host>`` reads every registered project once, as ``oracle list`` does,
     and looks the target up among the live rows (``oracle/attach.find``):
     a session by its id or its name, or a Claude window by its host session
     id, the one the page names. The window is the row's current host, and
     only while the scan knows it alive. Nothing found among the rows, the
     target may name one of invariant's own tmux sessions itself, as
     ``invariant-<name>`` or ``<name>`` (``TmuxPanes.named``): the failed
     start increment 4 leaves paused in its session, whose Claude never ran,
     so no row shows it. A target two rows answer is refused, naming each;
     one nothing answers is a usage error (exit 2).
   - **Which windows it attaches, and the refusal.** A window is attachable
     when the scan found its tty among the panes of a live tmux session
     named ``invariant-`` (ruling 4): the row's host then carries
     ``attach``, that session's name. Any other window (a Terminal tab, a
     tmux session invariant did not name, a window with no terminal the scan
     can see) is refused, exit 1, naming it: its project, its session or host
     id and where it runs, and that only a session invariant launched in tmux
     is attached. A session with no live window is refused the same way.
     Nothing is opened on a refusal.
   - **What opens.** ``hosts/tmux.attach`` asks tmux whether the session
     still exists (``has-session -t =<name>``, the ``=`` making the name
     exact, so ``invariant-demo`` never reaches ``invariant-demo-2``), then
     has Terminal open a new window typing ``exec env -u TMUX <tmux>
     attach-session -t =<name>``: the window holds the tmux client and
     nothing else, ``TMUX`` unset so a Terminal.app started from inside tmux
     still attaches. Closing the window hangs up the client, which detaches;
     the session and its Claude go on, and nothing in the command signals a
     process (D4). Detaching from inside the window (tmux's own keys) ends
     the client and leaves the window as Terminal's profile leaves an ended
     shell.
   - **The Terminal opener.** ``hosts/terminal_tabs.open_window`` runs one
     AppleScript, ``do script`` of the line it is given as its one ``on run
     argv`` argument, never as script text, with the host markers removed
     from ``osascript``'s environment as every launch does, and within
     ``OSASCRIPT_TIMEOUT_SECONDS``. A refusal (Automation not allowed, no
     answer, no ``osascript`` off macOS) is the command's error with the line
     to run by hand. It is a function, not an abstraction: the one caller
     hands it in.
   - **How the page knows.** The scan learns which windows run in such a
     session through a port the oracle owns, ``oracle/scan.WindowProbe``
     (``attachable()``: each attachable window's tty to the name it is
     attached by), injected into ``ScanCache`` by the composition root
     (``patterns.rst#enterprise.dependency-injection``) and asked once per
     cache ``ttl``, only when a live host has a tty. ``hosts/tmux.TmuxPanes``
     implements it over the same ``list-panes`` listing its links read,
     which makes it that port's adapter (``patterns.rst#gof.adapter``); it
     answers only live panes of ``invariant-`` sessions. A port missing, no
     tmux, no server or a listing that fails is no attachable window,
     never an error. The host view's ``attach`` is in the ``assess``
     document, so ``oracle list --json`` and the watcher's snapshot carry it.
   - **The page's action.** A session's detail offers "Open in Terminal…",
     a secondary button under "Open conversation", where the page may act
     and the row's current live host carries ``attach``; a row waiting on a
     prompt offers it too, since the Mac's window is where that prompt is
     answered. Its key is the row's own key with ``|attach`` after it
     (``oracle/attach.action_key``), which no scan row, chain action or
     overturn can have; the server reads the machine afresh, finds the row
     and derives ``invariant oracle attach <host id>`` in the project's root
     (``attach.derive``), and the confirm and the action take
     ``webactions``' keyed path as a chain action and an overturn do, one
     more entry in ``_keyed``. Its job is keyed by the row, so it is one
     action on the row at a time and shows in the row's Recent. The confirm
     is the safe sheet: "Open it in Terminal?", what it opens and that
     closing it only detaches. The leftovers screen's rows keep their one
     pill; a leftover window in tmux is attached from the CLI.
   - **Patterns.** ``WindowProbe`` is a port (dependency injection, its
     adapter ``TmuxPanes``); ``oracle/attach``'s ``Window``, what ``find``
     answers, is a value (``patterns.rst#domain.value-object``); its key,
     offer and step are functions, as ``reviewactions``' are, and add no
     abstraction. ``attach`` and ``open_window`` are functions.
   - **No test touches tmux, Terminal or a process.** ``hosts/tmux.attach``
     and ``TmuxPanes`` are tested over an injected ``Tmux`` runner,
     ``open_window`` over an injected ``run``; ``oracle attach`` over the
     CLI's seams ``_oracle_windows`` (the scan's port and the lookup by name)
     and ``_oracle_attach`` (the attach itself). The windows port is not
     replaced suite-wide: that is ``tests/conftest.py``'s, a held path whose
     change owes a full run (:need:`DEC_ADR_010_D10`); until it is, a scan
     reaches ``tmux list-panes`` only for a live Claude the process table
     vouches for, which no test's host is.

.. dec:: ADR-042 increment 6 as built: the reaper
   :id: DEC_ADR_042_I6
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_ORACLE_REAPER, COMP_ORACLE_WATCHER, COMP_HOSTS_TMUX, COMP_CLI_HOST_CLOSE, COMP_CLI_MAIN, COMP_CMD_ORACLE

   :need:`DEC_ADR_042_D5`, in session b5aeeef6, with :ref:`rulings 3 and 4
   <adr-042-ruling-3>` as its bounds and :ref:`ruling 10
   <adr-042-ruling-10>` as the user's answer to what it ends: only a Claude
   running in a tmux session invariant named is ever ended, and never one the
   person typed into after its session ended or was abandoned. *The design
   pass's readings*, each the increment's, with ruling 10's in place of the
   first writing's:

   - **Where it runs.** ``oracle/reaper.Reaper`` is a step of the watcher of
     its own, run after the chain step on every tick (``--once`` included)
     and handed to ``Watcher`` as ``reaper``, beside ``chain``; the tick's
     result carries what it did as ``reaped``. It is not a part of
     ``oracle/chainstep``: it reads and writes no chain ledger, it ends
     windows no chain started (a page's start) as well as chained ones, and
     the chain step's reasons to change (the queue, the hand-over's ledger)
     are not its. Since nothing in it acts without a candidate, a tick with
     no live Claude in an ``invariant-`` tmux session asks tmux nothing.
   - **Which windows are candidates.** Read from the tick's own ``assess``
     document, never from tmux alone: an orphan ``host`` row (no live
     session in any project lists the host, and none in another project
     claims it, ``claimed_elsewhere``) whose ``previous_session`` names the
     ended session the host was last bound to; its host alive, with a pid
     the process table vouches for (``pid_source`` ``record``, ``both`` or
     ``attention+ps``, nothing ``unverified``), a start and a tty, its
     ``attach`` an ``invariant-`` session (the scan's ``WindowProbe``,
     increment 5), and the row's ``turn_state`` idle. Before it judges any,
     the step asks the reaper's port once for the live panes of invariant's
     own sessions afresh, and a candidate whose tty is no longer in the same
     session is kept. A window in a Terminal tab, in a tmux session invariant
     did not name, or with no tty is never a candidate (ruling 4).
   - **What the record says, read afresh.** ``read_ending`` reads the ended
     session's record through ``domains/session`` over an inert store on the
     project's state root, as ``oracle/chain``'s readers do: whether it has
     ended (terminal or the abandon state) and whether it was abandoned (a
     state of the machine's abandon role), its final landing, its
     ``heartbeat``, the project's ``oracle.chain.end_window`` and
     ``oracle.chain.kill_after``, and, for a session not abandoned under
     ``end_window: chained``, whether a queue entry names the session
     (``core/queue``'s ``read_queue`` at ``queue_path``, as ``oracle/chain``
     reads it; a queue that cannot be read is not chained). An abandoned
     session's queue is never read: ruling 10 makes it no matter. It writes
     nothing.
   - **Which ended windows are reaped: what the project's own end would
     end.** The judgement (``judge``, pure over the window, its attention
     record as the document carries it, what the record says and the time)
     never ends a window a standing ruling or the project's settings keep;
     ADR-042 amends none of them, and the reaper is the backstop for windows
     nothing keeps. Every doubt keeps the window.

     * *A final landing names this host* (a torn-down session with no
       deliverable open). Kept when its exit is not ``scheduled`` or
       ``no_closer`` (``--keep-open``, ``oracle.chain.end_window: off``, or
       not chained under ``chained``: the settings that keep it, ADR-038
       D6); when its outcome is ``users`` or ``asked`` (ruling 3),
       ``withheld`` (the project's waiting window, :ref:`ADR-038 ruling 9
       <adr-038-ruling-9>`, :need:`DEC_ADR_038_D8`), ``unbound``
       (:ref:`ADR-038 ruling 4 <adr-038-ruling-4>`) or ``ongoing`` (kept once
       its work is over, ADR-031 D8); while no outcome is written within the
       landing's ``at`` plus its ``wait`` plus ``REAP_GRACE_SECONDS`` (60 s)
       (the hand-over still owns the window); when its ``prompts`` stamp
       cannot be read; and when the window's attention record counts more
       prompts than the stamp. What is left (an end that ``failed`` or read
       ``unread``, an ``ended`` window whose Claude still runs, a hand-over
       that never wrote an outcome) is reaped, the landing's stamp the guard.
     * *An abandoned session, no final landing naming this host*
       (:ref:`ruling 10 <adr-042-ruling-10>`). Always reaped, whether or not
       a queue entry names the session and whatever ``end_window`` says,
       unless the person typed into it after the abandon. The abandon's own
       time is the record's ``heartbeat``, which the abandon stamps; where an
       abandon wrote no stamp of its own (the repairs that mark a stranded
       session abandoned) the heartbeat is the record's last move before it,
       the best stamp the record gives, which errs toward keeping. Kept
       within ``REAP_GRACE_SECONDS`` (60 s) of it, when it or the attention
       record's ``prompted`` cannot be read, and when the last prompt began
       after it. Otherwise reaped, the attention record's count the guard.
     * *A torn-down session, no final landing naming this host* (a teardown
       with a deliverable open, or an earlier window of a landed session).
       Unchanged by ruling 10, which names abandoned sessions: a teardown is
       the project's own end, and its windows follow the setting that
       decides a landing's window (the landing's ``exit``, ADR-038 D6).
       ``end_window: off`` keeps it, and so does ``chained`` for a session
       no queue entry names; ``all``, or ``chained`` for one a queue entry
       names, reaps it on the same stamp, grace and typing checks as an
       abandoned session's (the ``heartbeat`` the teardown stamped, as
       ``oracle/chain.session_landed`` reads it for ruling 21).
     * *No record* (:ref:`ruling 10 <adr-042-ruling-10>`). A session whose
       record is gone between the scan and the read is kept, and so is a
       host no record names: with no record there is no end to read "typed
       into after its landing" against, and a window that never bound (the
       hand-over's busy window, :need:`DEC_ADR_042_D9`) looks the same. Such
       a window is the user's to close (``oracle close-host``, Open in
       Terminal), never the reaper's; ruling 10 narrows D5 to this.
   - **The end.** One way, the hand-over's: the port ``WindowEnder``, which
     the CLI implements as ``cli/host_close.ReapEnder``
     (``patterns.rst#gof.adapter`` over ``end_landed_window``). It first
     asks ``ps`` that the pid is still the Claude the scan saw (its start and
     tty), then ``end_landed_window`` reads the attention record twice
     against the stamp and ends the same ``claude``: SIGTERM, then SIGKILL
     after the project's ``oracle.chain.kill_after`` seconds. Only once its
     outcome is ``ended`` does the reaper end the tmux session (``tmux
     kill-session -t =<name>``), which has usually ended with its launch
     file already; then nothing is left of the window. Any other outcome
     leaves the session as it is. A window the reaper asked to end is not
     asked again for ``RETRY_SECONDS`` (10 minutes), so a Claude that does not die
     is not signalled every tick.
   - **The tmux side.** The port ``ReapWindows`` (``attachable()``, the
     ``WindowProbe``'s answer, and ``close(name)``), which
     ``hosts/tmux.TmuxSessions`` implements (``patterns.rst#gof.adapter``,
     over ``TmuxPanes`` and the ``Tmux`` runner); ``close`` refuses a name
     not ``invariant-``, ends only that one session by its exact name, and
     answers whether one was ended. ``TmuxPanes`` stays a read query.
   - **What is written.** One line per window the reaper asked to end, to
     the actions audit log (``web/actions.log``): ``event`` and ``kind``
     ``reap``, the ``row``, ``project``, ``session``, ``host``, ``window``
     (the tmux session), ``pid``, the ``outcome`` and whether the tmux
     session was ``closed``; no output. A kept window writes nothing. The
     tick's ``reaped`` lists each ``{project, action, detail}`` (``reaped``
     or ``not reaped``), and ``oracle watch`` prints each as a ``REAP``
     line.
   - **Composition.** ``cli/main._oracle_reaper`` (a seam over
     ``_real_oracle_reaper``) builds the reaper with ``TmuxSessions``, a
     ``ReapEnder`` over ``_oracle_host_seams`` and ``AuditLog.record``
     (``patterns.rst#enterprise.dependency-injection``); the oracle imports
     nothing of ``hosts/``. ``Window`` and ``Ending`` are values
     (``patterns.rst#domain.value-object``); ``Reaper`` names no catalogue
     pattern, as none fits: it is one step of the watcher's tick, as
     ``ChainStep`` is, and implements no interface.
   - **No test touches tmux, a process or the user's records.** The reaper
     is tested over fake ports and a fake reader; ``TmuxSessions`` over an
     injected ``Tmux`` runner; ``ReapEnder`` over inert host seams;
     ``read_ending`` over a project made in a temporary folder.
     ``tests/conftest.py`` is unchanged: the CLI's ``oracle watch`` composes
     the real reaper, which asks tmux only for a candidate, and no test's
     host is live in an ``invariant-`` tmux session.

.. dec:: ADR-042 increment 7 as built: tmux in doctor and init
   :id: DEC_ADR_042_I7
   :status: accepted
   :part_of: DEC_ADR_042
   :affects: COMP_CLI_ONBOARDING, COMP_CMD_SETUP, COMP_CLI_MAIN, COMP_HOSTS_TMUX, COMP_HOSTS_HOMEBREW

   :need:`DEC_ADR_042_D6` as written, in session a9da0135, with
   :ref:`ruling 2 <adr-042-ruling-2>`'s words: ``doctor``'s ``tmux`` row and
   ``init``'s "Install tmux with Homebrew now?". The launch's refusal with no
   tmux is increment 4's and is unchanged. *The design pass's readings*,
   each the increment's:

   - **What a launch host needs is data.** ``LaunchHost`` (``cli/main``)
     gains ``program``: what makes the program the launch host needs on this
     machine, or none. ``tmux``'s entry makes a ``hosts/tmux.TmuxProgram``;
     ``terminal``'s has none, so where ``host.launch`` is ``terminal``
     ``doctor`` shows no ``tmux`` row and ``init`` asks nothing: Terminal is
     part of macOS and nothing is installed for it. A further launch host
     that needs a program is an entry, not a branch in ``doctor`` or
     ``init``. ``_launch_program`` (a seam over ``_real_launch_program``)
     answers it for a ``host.launch`` value, through ``_launch_host_named``,
     the lookup ``_launch_host`` now shares, so an unknown name is refused in
     the launch's own words.
   - **The two roles, owned by their caller.** ``cli/onboarding`` holds the
     two shapes it and ``doctor`` ask through (``ProgramProbe``: ``name``,
     ``fix`` and ``probe()``, a ``(path, version)`` pair or none;
     ``ProgramInstall``, the
     probe plus ``installable()``, ``install()``, ``question`` and
     ``manual``), so ``doctor``'s row depends on the probe alone and nothing
     in ``cli/`` but the composition root names ``hosts/``. ``TmuxProgram``
     implements both (``patterns.rst#gof.adapter``: it adapts the ``Tmux``
     runner and the Homebrew facade to the CLI's roles). Its probe is ``tmux``
     on ``PATH`` through increment 4's ``Tmux`` runner, no second finder, and
     its version from ``tmux -V`` (``Tmux.version``); a version that cannot be
     read still finds the program. ``Found``, the pair's name in
     ``cli/onboarding``, is a value (``patterns.rst#domain.value-object``), a
     ``NamedTuple``, so ``hosts/tmux`` answers it as a plain tuple and imports
     nothing of the CLI.
   - **Homebrew in its own module.** ``hosts/homebrew.Homebrew``
     (``patterns.rst#gof.facade``) finds ``brew`` on ``PATH`` and runs
     ``brew install <formula>`` with the terminal's own output, uncaptured
     and with no timeout, since an install may take minutes and the person
     watches it. Homebrew is not tmux: the module changes when Homebrew's
     commands do. The composition root hands it to ``TmuxProgram``, so
     ``hosts/tmux`` imports nothing of it.
   - **The doctor row warns, never fails.** Inside a project, where
     ``host.launch`` resolves to ``tmux``, the row ``tmux`` reads ``tmux 3.4
     (/opt/homebrew/bin/tmux); host.launch is tmux``, or, missing, ``MISSING:
     not on PATH, and host.launch is tmux, so a window invariant opens is
     refused; install it: brew install tmux`` and warns. A missing tmux
     stops only the windows invariant opens, which the launch refuses with
     the same fix; the engine, the gates and every hand-run session work, and
     on a new machine every project takes the default, so a failing row
     would turn ``doctor`` red everywhere until then, the row that gets
     ignored (the ``oracle agent programs`` row warns for its programs the
     same way). An unknown ``host.launch`` fails a ``host.launch`` row naming
     the launch's refusal, since every launch would refuse it.
   - **The init question follows the ``host:install`` convention.** It is
     asked through its own seam, ``_program_install_prompter``, only where a
     run may ask (``prompts.interactive``) and never under ``--yes``, which
     takes the default; the default is no, as nothing is installed without
     the user saying so (ADR-020 ruling 8). It is asked after
     ``host:install`` and before any write, as every answer is (ADR-017 D5),
     and only where the program is missing and Homebrew is found; ``brew``
     runs after every other write, as the hook install does. With no
     Homebrew it is not asked, and the manual step is printed instead: install
     tmux with the system's package manager, or Homebrew and then ``brew
     install tmux``. A run that may not ask (``--dry-run``, ``--json``, no
     terminal, ``--yes``) installs nothing and names ``brew install tmux``
     (or the manual step) after its report. No flag answers yes: a script
     runs ``brew install tmux`` itself. ``--json`` carries
     ``launch_program``: ``{"program", "launch", "found", "asked",
     "installed", "next"}``, ``null`` where the launch host needs no program.
     A ``host.launch`` this build does not know offers nothing: ``doctor``'s
     ``host.launch`` row fails on it and every launch refuses it, so ``init``
     does not say it a third time.
   - **A failed install is said, never a failed init.** ``brew`` exiting
     non-zero, or finishing with tmux still not on ``PATH``, is a line naming
     what happened and the command to run by hand; ``init`` still exits 0, as
     a docs environment it could not create does.
   - **No test runs tmux or brew.** The suite replaces ``_launch_program``
     everywhere with a program already found, so no ``doctor`` or ``init``
     test probes the machine, and a test about the row or the question
     injects its own; ``TmuxProgram`` and ``Homebrew`` are tested over
     injected ``run`` and ``which``. ``brew`` joins the programs the suite's
     guard refuses by any route.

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
