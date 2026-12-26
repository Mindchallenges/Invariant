Close a leftover window
=======================

The leftovers screen's "Close…" runs ``invariant oracle close-host <host-id> --pid N --start TOKEN [--tty ttysNNN]``, the recommendation of a closeable
orphan, as a ``run`` step in the project root: the server derives it from a
fresh scan for the confirm and again for the action, like every step, and
the client sends only the row key and the nonce. The decisions are ADR-009
D15's; the words are :doc:`oracle-panel.md </architecture/oracle-panel>`'s.

+------------------------------+--------------------------+----------------------+
| Module                       | Owns                     | Never does           |
+==============================+==========================+======================+
| ``closehost``                | ``CloseRequest``,        | Import ``hosts/``;   |
|                              | ``HostSeams``,           | send any signal but  |
|                              | ``close_host`` (the      | SIGTERM, and SIGKILL |
|                              | checks again, then       | after the bound its  |
|                              | ``end_then_close_tab``), | caller passed        |
|                              | ``end_then_close_tab``   | (ADR-042 D2), to one |
|                              | (the parent chain read,  | positive pid; close  |
|                              | the SIGTERM and the      | a tab before Claude  |
|                              | wait, the tab and its    | has exited           |
|                              | settle; the one way      |                      |
|                              | invariant ends a Claude  |                      |
|                              | window, shared with the  |                      |
|                              | handoff's closer,        |                      |
|                              | BUG_100),                |                      |
|                              | ``binding_refusal``,     |                      |
|                              | ``attention_refusal``    |                      |
|                              | (the fresh scan's word   |                      |
|                              | for a pid no record      |                      |
|                              | names, BUG_099),         |                      |
|                              | ``send_sigterm``,        |                      |
|                              | ``send_sigkill`` (the    |                      |
|                              | forced end, ADR-042      |                      |
|                              | D2), the                 |                      |
|                              | outcome lines and        |                      |
|                              | ``outcome_word`` (a line |                      |
|                              | back to its code,        |                      |
|                              | BUG_098)                 |                      |
+------------------------------+--------------------------+----------------------+
| ``webactions``               | Writes the close's       | Record the outcome   |
|                              | outcome code on the      | line or any other    |
|                              | audit log's done line    | output               |
|                              | (``tab``), through       |                      |
|                              | ``outcome_word``         |                      |
+------------------------------+--------------------------+----------------------+
| ``hosts/claude_code_launch`` | ``runs_in_terminal_app`` | Interpolate the tty  |
|                              | (Terminal.app in the     | into the script;     |
|                              | parent chain),           | start Terminal;      |
|                              | ``TerminalTabCloser``    | decide whether to    |
|                              | and                      | close                |
|                              | ``TERMINAL_TAB_SCRIPT``  |                      |
+------------------------------+--------------------------+----------------------+
| ``cli/host_close``           | ``claude_code_seams``    | Check a leftover     |
|                              | (the one join of Claude  | window (that is      |
|                              | Code's facts and effects | ``close_host``'s);   |
|                              | into ``HostSeams``),     | close a tab by any   |
|                              | ``end_handed_off_host``, | rule of its own      |
|                              | ``DetachedCloser`` and   |                      |
|                              | the detached process     |                      |
|                              | ``session handoff``      |                      |
|                              | starts (``main``)        |                      |
+------------------------------+--------------------------+----------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (leftovers)
       participant Srv as webactions
       participant Cmd as oracle close-host
       participant Seams as HostSeams (the CLI injects Claude Code's)
       Page->>Srv: GET /api/confirm?row=K|host:ID
       Srv-->>Page: destructive sheet: This ends, Checked just now, nonce
       Page->>Srv: POST /api/act {row, nonce}
       Srv->>Srv: fresh scan, same step? (else 409, nothing runs)
       Srv->>Cmd: run argv in the project root
       Cmd->>Seams: record for pid: same session id, same start?
       Note over Cmd: no record: a fresh scan still has the host's row at attention+ps, this pid, this start?
       Cmd->>Seams: kill 0; ps: claude, same start, same tty?
       Cmd->>Cmd: fresh scan of every project: no live session lists it?
       Note over Cmd: any mismatch: "nothing was done: …", exit 1
       Cmd->>Seams: Terminal.app in the parent chain?
       Cmd->>Seams: SIGTERM once; poll kill 0 up to 10 s
       Note over Cmd: still alive: "Claude did not exit … nothing else was done", exit 1
       loop while the tab answers busy, every 0.5 s for up to 5 s
           Cmd->>Seams: osascript with /dev/TTY as its argument: close the tab if only its shell is left
       end
       Cmd-->>Srv: last line: what happened, exit 0
       Srv->>Srv: audit done line: exit, ok, elapsed, tab (the outcome's code, never the line)
       Srv-->>Page: result sheet: What happened, or Why

+----------------------------------+----------------------------------+
| Check, at the moment it runs     | Refusal (nothing is signalled)   |
+==================================+==================================+
| ``--pid`` is a positive number,  | a process id must be a positive  |
| the host id a plain name         | number / is not a host id        |
+----------------------------------+----------------------------------+
| Claude Code's per-process        | the records cannot be read       |
| records can be read              |                                  |
+----------------------------------+----------------------------------+
| a record has this pid: its       | now belongs to another Claude    |
| ``sessionId`` is the host id,    | session / a newer process than   |
| its ``procStart`` the            | the one confirmed                |
| ``--start``                      |                                  |
+----------------------------------+----------------------------------+
| no record has this pid           | no record of process N, and the  |
| (BUG_099): a fresh ``scan_all``  | window's own record no longer    |
| and ``assess`` still show the    | verifies it as this Claude / …   |
| host's orphan row with this pid, | and nothing else names it any    |
| ``pid_source`` ``attention+ps``  | more                             |
| and ``process_start`` the        |                                  |
| ``--start``, every fact in "An   |                                  |
| attention pid no record          |                                  |
| describes" read again            |                                  |
+----------------------------------+----------------------------------+
| ``kill 0`` finds the pid         | process N has already exited     |
+----------------------------------+----------------------------------+
| ``ps`` describes it, as          | cannot describe / not Claude any |
| ``claude``, started at           | more / started at another time / |
| ``--start``, on ``--tty`` (or on | runs on another terminal         |
| none when no ``--tty``)          |                                  |
+----------------------------------+----------------------------------+
| no live session in any           | a live invariant session uses    |
| registered project lists the     | this Claude window now           |
| host (a fresh ``scan_all`` and   | (``<project>``, session          |
| ``assess``)                      | ``<id>``)                        |
+----------------------------------+----------------------------------+

**Ending Claude.** One SIGTERM, then ``kill 0`` every 0.25 s for up to
``oracle.chain.kill_after`` seconds (10), the bound ``cmd_oracle_close_host``
reads from the project it runs in (the page runs it in the host's project
root) and passes as ``close_host``'s ``force_after``. A pid that is gone
before the signal counts as ended. Since ADR-042 ruling 9
(:need:`DEC_ADR_042_D2`) a Claude still running after the wait gets
SIGKILL, to that one pid, and ``kill 0`` is asked again for up to 5 s; the
line says it was killed. A Claude still running after the kill is the
failure "Claude did not exit within 5 s of being killed; nothing else was
done", and its window is not touched. A caller that passes no bound (the
yield's close of a work-free chained start) keeps the one SIGTERM and the
10 s wait, with the failure "Claude did not exit within 10 s of being asked
to; nothing else was done".

**Closing the tab.** Only once Claude has exited, only with a tty, and only
when the parent chain read before the signal shows Terminal.app (Claude
under the tab's shell, under ``login``, under Terminal). ``osascript`` runs
``TERMINAL_TAB_SCRIPT`` with ``/dev/<tty>`` as its argument, without the host
markers, and with a 30-second timeout. The script returns at once when
Terminal is not running, so it never starts it. It finds the tab whose
``tty`` is the argument; a tab that is ``busy``, or whose ``processes`` hold
anything but a login shell, is left; the only tab of a window closes with
the window; one tab of several is closed alone, which Terminal may refuse.

**Letting the tab settle (BUG_098).** Claude's own children (``caffeinate``, a
language server) share its tty and can outlive it by a moment, so a tab
asked about the instant Claude has gone may still answer ``busy``. A ``busy``
answer is asked again every ``TAB_POLL_SECONDS`` (0.5 s) for up to
``TAB_SETTLE_SECONDS`` (5 s), and the tab closes as soon as only its shell is
left. Every other answer is final at once. Past the bound the last ``busy``
answer stands, naming what still runs. The script's own rule is unchanged:
nothing but a login shell may be left in a tab it closes. The worst case,
the 10 s wait, the 5 s settle and one 30-second ``osascript``, stays far
inside the 600-second limit on a page action's run (``RUN_TIMEOUT_SECONDS``).

+----------------------------------+----------------------------------+
| Answer                           | The last line                    |
+==================================+==================================+
| ``closed_tab`` /                 | Claude ended, and its Terminal   |
| ``closed_window``                | tab closed. / … window closed.   |
+----------------------------------+----------------------------------+
| no tty                           | Claude ended; the window was     |
|                                  | left open because it has no      |
|                                  | terminal (it runs over Remote    |
|                                  | Control or inside an editor).    |
+----------------------------------+----------------------------------+
| not Terminal / cannot tell       | … because it does not run in     |
|                                  | Terminal (another app, such as   |
|                                  | VS Code or iTerm, owns it). / …  |
|                                  | because invariant could not tell |
|                                  | which app owns it.               |
+----------------------------------+----------------------------------+
| ``busy <processes>``             | … because something else is      |
|                                  | running in its tab               |
|                                  | (``<processes>``).               |
+----------------------------------+----------------------------------+
| ``no_tab`` / ``not_running``     | Claude ended, and no Terminal    |
|                                  | tab is left on ``<tty>``: its    |
|                                  | window closed with it, or was    |
|                                  | already closed. (A window        |
|                                  | invariant launched ends with its |
|                                  | Claude, IDEA_035, so this is not |
|                                  | a window left open.)             |
+----------------------------------+----------------------------------+
| ``tab_not_closable``             | … because Terminal would not     |
|                                  | close one tab of several from a  |
|                                  | script (``<error>``).            |
+----------------------------------+----------------------------------+
| ``self_closing`` (the process's  | Claude ended; its Terminal       |
| environment carries              | window closes itself, as a       |
| ``INVARIANT_TAB=self_closing``,  | window invariant launched does.  |
| read before the signal; ADR-031  | (No tab is asked about.)         |
| D16)                             |                                  |
+----------------------------------+----------------------------------+
| ``not_allowed`` (error -1743,    | Claude ended; macOS has not      |
| "Not authorized", or a prompt    | allowed the oracle to control    |
| nobody answered in 30 s)         | Terminal, so the window was left |
|                                  | open. Allow it in System         |
|                                  | Settings > Privacy & Security >  |
|                                  | Automation …                     |
+----------------------------------+----------------------------------+
| anything else                    | … because Terminal could not be  |
|                                  | asked (``<error>``).             |
+----------------------------------+----------------------------------+

**What the audit log keeps.** The page's done line for a close that ran
gains ``tab``, the code of its last line (``closehost.outcome_word``):
``closed_tab``, ``closed_window``, ``not_allowed``, ``no_tty``, ``not_terminal``,
``unknown_app``, ``busy``, ``no_tab`` (also for ``not_running``, which says the same
sentence), ``tab_not_closable``, ``self_closing`` or ``failed``. Only the fixed words before a
reason's detail are matched, and a line that was cut for its length by its beginning
(:need:`DEC_ADR_045_I26B`), so the processes, the tty and any error stay
out of the log (:doc:`state_model.md </architecture/state_model>`, "The web actions' audit
log"). A refused or failed close, and every other step, has no ``tab``.

**The seams.** The CLI reaches every host fact and effect through
``_oracle_host_seams``, a ``HostSeams`` of Claude Code's built by
``host_close.claude_code_seams``: ``ClaudeCodeProbe``'s
``host_processes`` and ``process_facts``, ``scan.pid_exists``,
``closehost.send_sigterm``, ``runs_in_terminal_app``,
``TerminalAppTabs().close`` (``TerminalTabCloser``, behind the terminal-app
port) and ``terminal_tabs.self_closing``. The binding check and, for a pid no record
names, the attention check read one fresh scan through ``_oracle_cache``,
made once per run. The suite replaces ``_oracle_host_seams`` for every test with
seams that know no process, so the command refuses before it signals
anything. Beside the ``osascript`` guard, the ``conftest.py`` guard refuses
``os.kill`` and ``os.killpg`` with any signal but 0 unless the pid is a child
the test itself spawned through ``subprocess.Popen``, and raises
``RefusedProgram``. The one test that sends a real SIGTERM sends it to a
``python -c "sleep"`` child of its own.

**The handoff closes its window the same way (BUG_100).** ``session handoff``
ends the host that ran it once its successor is alive (cli.md; ADR-005 D7).
Its closer is ``end_then_close_tab`` too, behind a check of its own: the
handoff names its own ``CLAUDE_PID``, so there is no record, binding or
confirm to check again, only the process. ``DetachedCloser`` starts
``python -m invariant.cli.host_close <pid> <delay>`` in a session of its own,
holding none of the command's streams, with the interpreter that runs
invariant. That process describes the pid with ``ps`` at once, waits the
delay, describes it again, and ends it only if it is still ``claude``,
started at the same moment, on the same terminal; anything else is left
alone with nothing signalled. From there every rule above holds unchanged:
the parent chain read before the signal, one SIGTERM and the 10 s wait,
the tab only with a tty, only under Terminal.app, only when nothing but its
shell is left, asked again while it settles. No ``osascript`` appears in any
shell text; the tab closer finds it on ``PATH``. The suite replaces
``_handoff_closer`` everywhere, and BUG_100's repro runs the real detached
process with ``ps``, ``osascript`` and its signals faked.

**With a window that closes itself (IDEA_035, ADR-031 D16).** A window
invariant launched runs the launch shell in place of its own (the typed line
is ``exec``-ed, "Start a session" below), and since ADR-031 increment 6 its
launch file closes its own tab once Claude has ended by any route. Its
``claude`` carries ``INVARIANT_TAB=self_closing``, which
``end_then_close_tab`` reads from the process's environment
(``HostSeams.self_closing``) before the signal, for a window with a tty under
Terminal.app; such a window gets no tab close from the closer, whose last
line is ``self_closing``. Any other window (started by hand, by an older
launch file, or one whose environment cannot be read) gets the tab close
above unchanged: it is the fallback for windows invariant did not launch.
Close host, the handoff's closer and the landing closer meet it alike.

.. mermaid::

   sequenceDiagram
       participant Cmd as session handoff
       participant Det as host_close (detached process)
       participant Seams as HostSeams (claude_code_seams)
       Cmd->>Seams: ps: CLAUDE_PID names claude?
       Note over Cmd: not claude: "leaving this session open", nothing scheduled
       Cmd->>Det: start: pid, CLOSE_DELAY_SECONDS (own session, no streams)
       Cmd-->>Cmd: output printed, command returns
       Det->>Seams: ps: is claude, start, tty
       Det->>Det: sleep the delay
       Det->>Seams: ps again: still claude, same start, same tty?
       Note over Det: any mismatch: left alone, nothing signalled
       Det->>Det: end_then_close_tab(pid, tty): parent chain and INVARIANT_TAB, SIGTERM, wait, settled tab close (none for a self-closing window)

As built in increment 6
-----------------------

Orphan classes and close host (IDEA_025 scope v1, ADR-009 D15). Where the
build decided what this page left open:

+----------------------------------+-------------------------------------------------------------------------------+
| Question                         | As built                                                                      |
+==================================+===============================================================================+
| Where the class is made          | ``signals.orphan_class``, the ``orphan_host`` marker's ``cause``: ``gone``    |
|                                  | (its process is gone), ``unknown`` (no pid that can be asked, a conflict, or  |
|                                  | no activity known), ``active`` (alive and heard from within an hour,          |
|                                  | ``Thresholds.orphan_idle_minutes``, or mid-turn by ``signals.turn_state``:    |
|                                  | working, or waiting on the person), ``leftover`` (alive, idle, its session    |
|                                  | ended), ``unmanaged`` (alive, idle, never bound here). None alerts            |
+----------------------------------+-------------------------------------------------------------------------------+
| What mid-turn means (BUG_087)    | ``signals.turn_state``, the one answer the class, the ``waiting``, ``stuck``  |
|                                  | and ``your_turn`` signals, the gate cache and the Working group read. When    |
|                                  | Claude Code's per-process record verified the host (alive), its ``status``    |
|                                  | outranks the attention record: ``busy`` is working, ``idle`` is not mid-turn, |
|                                  | ``waiting`` is waiting on the person. Without it, a permission prompt or a    |
|                                  | question is waiting, an idle prompt ends the turn, and a ``running`` turn     |
|                                  | counts only while the host was heard from within ``orphan_idle_minutes``: a   |
|                                  | missed Stop leaves it ``running`` for ever, and six idle windows read         |
|                                  | "Active, no session" for up to 44 hours. BUG_094 adds ``background``: Claude  |
|                                  | Code's ``shell`` status, or an open entry in the attention record's           |
|                                  | background ledger, after the main turn ended. It is mid-turn, so the class is |
|                                  | ``active``, the gate cache waits, and the row is under Working, never         |
|                                  | ``your_turn`` (oracle.md, "Mid-turn")                                         |
+----------------------------------+-------------------------------------------------------------------------------+
| A window Claude says is waiting  | Never closeable: it is ``active``, and it raises the existing ``waiting``     |
|                                  | alert (cause ``input`` when the hooks recorded no prompt), so it sits in      |
|                                  | Needs you as "Waiting for you" with no button, never on the leftovers screen, |
|                                  | and ``recommend`` offers nothing to run (ADR-009 D8)                          |
+----------------------------------+-------------------------------------------------------------------------------+
| Who is offered Close             | A ``leftover`` or ``unmanaged`` row that is alive, whose pid is the           |
|                                  | per-process record's (``pid_source`` ``record`` or ``both``), or an attention |
|                                  | pid the scan verified with ``ps`` and ``lsof`` (``attention+ps``, BUG_099),   |
|                                  | with a start token and no ``pid_conflict``, whose ``cwd`` (the record's, or   |
|                                  | the one ``lsof`` read) is this project's root, a folder under it or one of    |
|                                  | its worktrees (``rooted_here``), and that no live session in another          |
|                                  | registered project lists (``claimed_elsewhere``, BUG_040). ``recommend``      |
|                                  | makes the close its step; an unmanaged host is offered Attach instead only    |
|                                  | when the match is unique both ways: the project has exactly one session it    |
|                                  | could take, and no other live orphan host here could take that session        |
|                                  | (``adopt_rivals``). Six windows that all list one session are each offered    |
|                                  | Close                                                                         |
+----------------------------------+-------------------------------------------------------------------------------+
| The pill                         | On the leftovers screen, by the row: the step's button ("Close…" or           |
|                                  | "Attach…") when the page may act, 36 px visible and 44 px to tap; it opens    |
|                                  | the confirm sheet over the leftovers screen, and Cancel returns there         |
+----------------------------------+-------------------------------------------------------------------------------+
| The sheet                        | The destructive sheet, with "This ends" for its red panel: "Claude in         |
|                                  | ``<project>`` · window <first 8>" and "Process ``<pid>`` · idle ``<age>``"    |
|                                  | (the age only when the last activity is known), "Checked just now" with its   |
|                                  | two lines, Cancel first, "Close window" in red, and the command behind "Exact |
|                                  | command". The sentence carries the ``claude --resume`` note IDEA_025 asks for |
+----------------------------------+-------------------------------------------------------------------------------+
| What runs                        | ``invariant oracle close-host <host> --pid N --start TOKEN [--tty ttysNNN]``, |
|                                  | a ``run`` step in the project root. It checks every fact again, sends one     |
|                                  | SIGTERM, waits ``oracle.chain.kill_after`` (10 s), then sends SIGKILL to the  |
|                                  | one pid still running (ADR-042 D2, ruling 9), and closes the tab only once    |
|                                  | Claude has gone, asking a tab still busy with Claude's lingering children     |
|                                  | again for up to 5 s (BUG_098; oracle.md, "Close host")                        |
+----------------------------------+-------------------------------------------------------------------------------+
| The result                       | A refusal is the "Why" panel ("invariant said: nothing was done: process      |
|                                  | 41001 has already exited"). A close that ran shows "What happened", the       |
|                                  | command's last line: "Claude ended, and its Terminal tab closed.", "… its     |
|                                  | Terminal window closed.", "Claude ended, and no Terminal tab is left on       |
|                                  | ``<tty>``: its window closed with it, or was already closed." (IDEA_035),     |
|                                  | "Claude ended; the window was left open because …", or the Automation         |
|                                  | sentence. The job's ``words`` gain ``outcome`` (``panel.outcome_words``),     |
|                                  | empty for every other step. The audit log's done line keeps only that         |
|                                  | outcome's code, ``tab`` (BUG_098; state_model.md, "The web actions' audit     |
|                                  | log")                                                                         |
+----------------------------------+-------------------------------------------------------------------------------+
| A window that fails a close      | No pill; its row's line gains "· cannot close from here: ``<why>``" after the |
| guard (BUG_099)                  | window, by the step's ``reason`` (``panel._NO_CLOSE``): ``close_ps``          |
|                                  | "invariant could not read its process", ``close_start`` "invariant could not  |
|                                  | read when its process started", ``close_newer`` "its process may be a newer   |
|                                  | one", ``close_records`` "invariant could not read Claude's process records",  |
|                                  | ``close_other`` "its process now runs another Claude conversation",           |
|                                  | ``close_cwd`` "invariant could not read its folder", ``close_not_rooted`` "it |
|                                  | was started outside this project", ``close_claimed`` "a session in another    |
|                                  | project uses it". The generic "start or resume" line is left to the rows no   |
|                                  | guard applies to                                                              |
+----------------------------------+-------------------------------------------------------------------------------+
| A conflict row                   | "Its process ids disagree" on the leftovers screen, and "process ids          |
|                                  | disagree: attention 3 (gone), record 4 (alive)" under Technical details,      |
|                                  | instead of "process id not recorded". Never a Needs you card from its         |
|                                  | attention record's wait: a prompt one window raised is not shown as pending   |
|                                  | once two windows hold the session (BUG_176, :need:`DEC_ADR_007_B176`)         |
+----------------------------------+-------------------------------------------------------------------------------+
| Close beside Attach (a known     | Not offered. A row has one step, the one ``recommend`` derives, and the       |
| gap)                             | confirm and the action are keyed by the row alone (ADR-008 D9), so a window   |
|                                  | offered "Attach…" cannot also reach "Close…" from the panel. A second action  |
|                                  | per row needs the route of its own that "More actions" waits for: a step      |
|                                  | selector bound into the nonce, re-derived on the server, and a second pill on |
|                                  | the leftovers row. Until then the unique-attach rule keeps Attach rare, and a |
|                                  | window that is attached can be closed through its session. Asked for          |
|                                  | 2026-10-25; left for increment 7                                              |
+----------------------------------+-------------------------------------------------------------------------------+
