How a finished window ends
==========================

**Withdrawn by ADR-038 increment 2** (:need:`DEC_ADR_038_D7`): the oracle no
longer asks a landed window, and ``oracle chain consent``, ``close-window``
and ``leave-open`` are gone; a landed window that did not end itself is kept
open for the user ("The oracle only keeps the queue" below). What follows is
how the ask worked until then.

A chained session that lands (torn down with its plan complete) leaves its
Claude window open, and a live window holds its project under one at a time
(:need:`DEC_ADR_027_D5`). The chain step follows that window until it closes:
once it has been quiet it asks the session, in its own tab, whether the
window may close, and closes it when the session consents
(:ref:`ruling 21 <adr-027-ruling-21>`, :need:`DEC_ADR_027_D53` to
:need:`DEC_ADR_027_D61`). Consent is an engine record the session writes with
a command, never text read from its transcript. A window the user typed in
since the teardown is the user's, and is never asked or closed.

**The fallback** (:need:`DEC_ADR_031_D9`, built in increment 2,
:need:`DEC_ADR_031_I2`). A chained session's final teardown ends its own
window, and this ask is the fallback for a landed chained window that did not
end itself: its landing's ``exit`` was not ``scheduled`` (``kept_open``,
``no_closer``, ``off``, ``not_chained``, or a session with no landing
record), its closer's outcome was ``unread`` or ``failed``, or it was still
``ending`` ``wait`` + 120 s after the landing. The user's window and one left
open move to the ledger's ``kept`` and no longer hold the project; see
"Finished sessions end their own window" below for ``ending``, ``ongoing``
and ``kept``.

+------------------+---------------------------------------+---------------------------+
| Module           | Owns                                  | Never does                |
+==================+=======================================+===========================+
| ``chainstep``    | ``landed`` from the tick a start is   | Type into or close a      |
|                  | done; the quiet check, the ask        | window itself; read       |
|                  | reserved and typed outside the lock,  | consent from a transcript;|
|                  | the close on consent, the notice;     | close the user's window   |
|                  | ``consent``, ``landed_action``;       |                           |
|                  | ``landings``                          |                           |
+------------------+---------------------------------------+---------------------------+
| ``chain``        | ``ask_line``, ``session_landed``      | Read a clock              |
|                  | (the teardown's heartbeat), the       |                           |
|                  | ``close_*`` settings                  |                           |
+------------------+---------------------------------------+---------------------------+
| ``attention``    | ``prompts`` and ``prompted``: the     | Count a background task's |
|                  | person's prompts                      | notice                    |
+------------------+---------------------------------------+---------------------------+
| ``chainview``,   | the landed window in the read, its    | Offer Close or Leave open |
| ``panel``        | offers, card, Now line and sheets     | before the notice         |
+------------------+---------------------------------------+---------------------------+
| CLI              | ``oracle chain consent``,             | Close a window by any     |
|                  | ``close-window``, ``leave-open``;     | rule of its own           |
|                  | ``_chain_landed_host`` (a fresh scan);|                           |
|                  | the typer and closer the hands carry  |                           |
+------------------+---------------------------------------+---------------------------+

.. mermaid::

   stateDiagram-v2
       [*] --> ending: the start is done and its landing's exit is scheduled
       [*] --> watching: the start is done, its exit not scheduled or no landing record
       ending --> [*]: the window gone (after ended at once, else after 60 s): ended_itself
       ending --> kept: users, or a prompt or a live session since the landing
       ending --> ongoing: the closer's outcome is ongoing
       ending --> watching: unread or failed, or no end by wait + 120 s
       ongoing --> kept: its turn idle (why ongoing)
       ongoing --> notified: the attention record cannot be read
       ongoing --> [*]: the window gone: gone
       watching --> asking: quiet close_ask_after minutes (idle turn, no activity)
       asking --> asked: typed into its tab
       asking --> notified: no tab, a shell-only tab, no typer, typing failed
       asked --> consented: consent --close
       asked --> watching: consent --not-yet (asked again close_ask_again minutes later)
       asked --> notified: no answer within close_answer_within, or the last "not yet"
       consented --> closing: its turn idle, or 60 s after the consent
       closing --> [*]: closed through close-host's path (released, the chain goes on)
       closing --> notified: the close failed
       notified --> consented: a late consent --close
       notified --> [*]: close-window (the user)
       notified --> kept: leave-open (the user; why left_open)
       watching --> kept: a turn the user typed since the teardown (why users)
       asked --> kept: more prompts than the oracle's asks (why users)
       watching --> notified: the attention record cannot be read
       kept --> [*]: the window seen gone for 60 s (it held nothing meanwhile)

**Finding the window** (:need:`DEC_ADR_027_D53`). By its launched name or pid,
as a start is bound, on the orphan host row it becomes once its session is
torn down. Seen gone for 60 s it ends as ``gone``. While it lives it holds the
project as any live window does, so ``decide`` is unchanged, until it moves
to ``kept``; the settings of
the day (:need:`DEC_ADR_027_D60`, four ``oracle.chain.close_*`` numbers) are
read once, when it lands.

**The user's window** (:need:`DEC_ADR_027_D54`). The attention record counts
the person's prompts (``prompts``) and stamps the last (``prompted``). Before
the first ask, a prompt later than the session's teardown (its record's last
``heartbeat``) makes the window the user's; after it, more prompts than the
oracle's own asks do. A live session in the window is the user's too. The
window moves to the ledger's ``kept`` (``why: users``) and holds nothing; one
notice says the chain goes on beside it; it is never asked and never closed.
A record that cannot be read is never taken for quiet: the user is asked
instead, with the notice below.

**The ask** (:need:`DEC_ADR_027_D55`, :need:`DEC_ADR_027_D56`). Quiet is the
window's turn ``idle`` and its last activity ``close_ask_after`` minutes old.
The line, ``chain.ask_line``, is reserved under the chain lock and typed
outside it through ``ChainHands.nudge``, the "continue"'s typer: the tab by
its tty, never a tab where only a shell runs, then a lone Return.

**The answer** (:need:`DEC_ADR_027_D57`). ``invariant oracle chain consent
<project> --close | --not-yet --note TEXT``, run by the session, records it
under the chain lock; the note is vetted as a handoff note is. An answer from
another Claude (``CLAUDE_PID``) is refused, and so is one nobody asked for.
"Not yet" is asked again ``close_ask_again`` minutes later, once quiet,
``close_asks`` times in all.

**The close** (:need:`DEC_ADR_027_D58`). The command only records; the next
tick, once the answering turn is over or 60 s later, closes the window
through ``ChainHands.close`` (``closehost.close_host`` with close-host's
seams, every fact checked again) and releases the session. The next tick
after that starts the next work.

**The notice** (:need:`DEC_ADR_027_D59`). No answer within
``close_answer_within`` minutes, the last "not yet", an ask that could not be
typed, a record that cannot be read, or a close that failed: one notice, with
a sound, naming ``invariant oracle chain close-window <project>`` and
``leave-open <project>``, and no more asks. Close ends the window the same
way; Leave open keeps it, never asked again: it moves to ``kept`` (``why:
left_open``) and the chain goes on beside it. The phone
offers both on a card (:need:`DEC_ADR_027_D61`, :doc:`oracle-panel.md
</architecture/oracle-panel>`).

**The seams** are the hands' ``nudge`` and ``close`` (``_chain_typer``,
``_chain_closer``), the step's ``landed_at`` (``chain.session_landed``) and ``landing``
(``chain.session_landing``), and
the CLI's ``_chain_landed_host`` over ``_oracle_landed_rows``; the suite
replaces each, so no test types into a terminal or closes a window.

Finished sessions end their own window (IDEA_064, ADR-031)
----------------------------------------------------------

**Increments 1, 2 and 6 built, increments 3 to 5 planned.** ADR-031 is accepted
(2026-11-25, :ref:`ruling 13 <adr-031-ruling-13>`), and amended by rulings 14
and 15 (2026-11-26, IDEA_068); its increments are queued, one session each. Increment 1 (:need:`DEC_ADR_031_I1`) built the
landing record, the exit seam and the landing closer, and the start counts in
``oracle chain status``. Increment 2 (:need:`DEC_ADR_031_I2`) built the chain
step's reading of the record: ``ending``, ``ended_itself`` with no wait,
``ongoing`` held until idle, the ledger's ``kept`` that one at a time passes
over, and ruling 21 as the fallback. Increment 6 (:need:`DEC_ADR_031_I6`)
made the closer end the window the way a handoff does, with the person's
prompt as its only guard (:need:`DEC_ADR_031_D15`), and a window invariant
launched close itself when its Claude ends (:need:`DEC_ADR_031_D16`). This
section says where each part lives and how it joins what is built.

A chained session's final teardown records its consent to close on the
session record and schedules its own exit; the closer ends the window
``CLOSE_DELAY_SECONDS`` after the teardown unless the person's prompt count
has moved since the landing, whatever background work is still open, and the
chain step sees the window gone and starts the next entry on the next tick
(:need:`DEC_ADR_031_D1` to :need:`DEC_ADR_031_D6`). A landed chained window
the user keeps (typed into after the landing, or left open) stays open and no
longer holds its project (:need:`DEC_ADR_031_D7`, :need:`DEC_ADR_031_D9`);
one with other work still running holds it only until that work is over
(:need:`DEC_ADR_031_D8`). Ruling 21's ask, above, is the fallback.

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns                                  | Never does                |
+================================+=======================================+===========================+
| ``domains/session``            | the ``landing`` record, written in    | Import ``oracle/`` or     |
|                                | the final teardown's save; its        | ``hosts/``; end a process |
|                                | ``outcome``, written by the closer    |                           |
+--------------------------------+---------------------------------------+---------------------------+
| CLI (``session teardown``,     | ``oracle.chain.end_window``, the      | Decide what runs next;    |
| ``cli/host_close``)            | stamp read from the attention record, | wait on the background    |
|                                | the ``_landing_closer`` seam, the     | ledger; launch a          |
|                                | detached closer's delay, check and end| successor                 |
+--------------------------------+---------------------------------------+---------------------------+
| ``chainstep``, ``chain``       | the landing record on ``landed``      | Import ``hosts/``; end a  |
|                                | (``chain.session_landing``, the       | window on this path; read |
|                                | step's ``landing`` seam),             | consent from a transcript;|
|                                | ``ending``, ``ongoing``,              | type into an ``ending`` or|
|                                | ``ended_itself``, the ledger's        | ``ongoing`` window        |
|                                | ``kept``; ``limits`` names the kept   |                           |
|                                | hosts                                 |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``startsession``               | ``open_windows(project, pass_over)``: | Decide which windows are  |
|                                | the live windows, the kept hosts left | kept                      |
|                                | out                                   |                           |
+--------------------------------+---------------------------------------+---------------------------+
| CLI (``oracle next``,          | the kept hosts passed to              | Decide anything the step  |
| ``oracle chain status``,       | ``open_windows``; ``kept`` in status; | decides                   |
| ``leave-open``)                | Leave open's words                    |                           |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant R as compliance-reviewer (FINAL)
       participant T as session teardown (CLI)
       participant D as domains/session
       participant K as cli/host_close (detached)
       participant S as chainstep (watcher tick)
       R->>T: invariant session teardown, plan complete
       T->>D: torn_down, and the landing record (at, host, prompts, background, exit, wait)
       T->>K: start the closer (CLAUDE_PID through the host seam)
       T->>D: the host hook adds the carrier (main, or the background task that ran teardown)
       Note over K: sleeps CLOSE_DELAY_SECONDS, then reads the stamp and the attention record once
       K->>K: prompts above the stamp is users, an unreadable stamp or record is unread
       K->>K: count again, same claude (pid, start, tty), then end_then_close_tab (a launched tab closes itself)
       K->>D: outcome (ended, users, unread or failed)
       S->>D: read the landing record (inert store)
       S->>S: exit scheduled: ending; nothing asked or typed
       S->>S: window gone after ended: ended_itself on that tick; nothing holds, so the next start comes under the usual limits
       S->>S: users or left open go to kept and hold nothing, ongoing holds until idle, then kept
       S->>S: no exit, unread, failed, or no end by wait + 120 s: ruling 21's ask, as above

The settings are ``oracle.chain.end_window`` (``chained``, ``all`` or
``off``) and ``oracle.chain.end_window_wait`` (minutes), per project
(:need:`DEC_ADR_031_D3`); since increment 6 ``end_window_wait`` bounds only
the chain step's ``ending`` state (``wait`` + 120 s). **The closer**
(``cli/host_close``'s landing mode, as amended by :need:`DEC_ADR_031_D15`)
sleeps ``CLOSE_DELAY_SECONDS`` after the teardown, past the budget of the hook
that records the teardown's call, then decides once. Its outcomes: ``users``
(a prompt above the stamp), ``unread`` (no stamp, no host, a ``null`` prompt
count, or an attention record that is missing or cannot be read), ``ended``,
``failed`` (the process gone or not the same ``claude`` just before the
signal, or the end raised). It no longer reads the background ledger, the
carrier or the turn, and never writes ``ongoing``; the stamp's
``background`` and the hook's ``carrier`` are still written, as facts nothing
decides on. A background task still running is cut off with the window
(:need:`DEC_ADR_031_D15` says why that is fine after a final teardown). It
launches no successor: the chain step starts the next entry. Since ADR-038
increment 1 the teardown starts the hand-over instead of this closer, and
the hand-over ends the window only once its successor is bound ("A finished
session starts its successor", below). Chain status counts every session started in the
project beside the chained ones (:need:`DEC_ADR_031_D12`). A session's
follow-up goes on the queue by rank, and ``session handoff`` is deprecated
(:need:`DEC_ADR_031_D10`, :need:`DEC_ADR_031_D11`; built in increment 3,
:need:`DEC_ADR_031_I3`).

The reaper (ADR-042 increment 6)
--------------------------------

A window invariant launched runs in a detached tmux session named
``invariant-<name>`` (ADR-042 increment 4) and is ended by its hand-over once
its successor is bound (D2). The reaper is the backstop for the windows that
were not: a step of the watcher, after the chain step, on every tick
(:need:`DEC_ADR_042_D5`, :need:`DEC_ADR_042_I6`). It ends only a Claude
running in a tmux session invariant named (ruling 4), only once its invariant
session is torn down or abandoned: a torn-down session's window only where
the project's own end of a window would end it, an abandoned session's
always unless the person typed into it after the abandon (ruling 10). Every
other ruling and doubt that keeps a window keeps it.

.. mermaid::

   flowchart TD
       D["the tick's assess document"] --> C{"an orphan host row: previous_session set, not claimed elsewhere; alive, pid vouched for, start and tty; attach invariant-...; turn idle?"}
       C -->|no| K0["not a candidate: nothing is asked"]
       C -->|yes| P{"ReapWindows.attachable(): its tty still in the same invariant- session?"}
       P -->|no| K1["kept"]
       P -->|yes| R{"read_ending: the session's record"}
       R -->|"gone, or live again"| K1
       R -->|"a final landing names this host"| L{"exit scheduled or no_closer; outcome not users, asked, withheld, unbound or ongoing; outcome written or at + wait + 60 s passed; stamp readable and not exceeded?"}
       R -->|"abandoned, no final landing for this host"| B{"60 s past heartbeat; prompted readable and not after heartbeat? (ruling 10: whatever end_window says)"}
       R -->|"torn down, no final landing for this host"| W{"end_window all, or chained and a queue entry names it?"}
       W -->|yes| B
       L -->|no| K1
       W -->|no| K1
       B -->|no| K1
       L -->|yes| E["WindowEnder.end: the same Claude (pid, start, tty), the stamp read again, SIGTERM, kill_after, SIGKILL"]
       B -->|yes| E
       E -->|ended| X["ReapWindows.close: tmux kill-session -t =name"]
       E -->|"any other outcome"| A
       X --> A["one reap line in web/actions.log; a REAP line in oracle watch"]

**Which windows are kept.** A live session in any project listing the host;
a host bound to no session the project has a record of (ruling 10: a window
that never bound, which the hand-over keeps when it is busy, D9, looks the
same as one whose record is gone, and both are the user's to close); a
window in a Terminal tab or a tmux session invariant did not name; a window
mid-turn, waiting on the person or running background work; one the person
typed into after its session ended or was abandoned (the landing's prompt
stamp exceeded, or, with no landing, a prompt begun after the record last
moved, which the abandon or the teardown stamped); the landing outcomes
``users``, ``asked``, ``withheld`` (the waiting window, ADR-038 ruling 9),
``unbound`` (ADR-038 ruling 4) and ``ongoing``; the exits ``kept_open``,
``off`` and ``not_chained``, and, for a torn-down session with no landing for
the host, ``oracle.chain.end_window: off`` or ``chained`` for a session no
queue entry names; a landing whose hand-over may still be running (no
outcome within its ``wait`` and 60 s); and anything that cannot be read.

**An abandoned session is always reaped** (ruling 10). With no final landing
naming the host, an abandoned session's idle window is ended whether or not
a queue entry names the session and whatever ``oracle.chain.end_window``
says; only the person's typing after the abandon, the 60 s grace and a
stamp that cannot be read keep it.

**The end.** The hand-over's own (``cli/host_close.end_landed_window``,
through the CLI's ``ReapEnder``): the pid must still be the Claude the scan
saw, the attention record is read again against the stamp, then SIGTERM and,
after the project's ``oracle.chain.kill_after`` seconds, SIGKILL. Only once
Claude has ended is the tmux session ended, by its exact name. A window the
reaper asked to end is not asked again for 10 minutes.

**What is written.** One line per window it asked to end, in
``web/actions.log`` (:doc:`state_model.md </architecture/state_model>`, "The
web actions' audit log"); nothing under a project's state root, and nothing
for a window it keeps.

As built for ADR-027 ruling 21: a landed window asks to close
-------------------------------------------------------------

A chained session that landed keeps its window, which holds its project
until it closes (IDEA_062, :need:`DEC_ADR_027_D61`). The oracle asks the
session itself; only when that cannot settle it does the phone ask the user.
Built from the panel's existing components with no mockup round (ruling 16):
one more card kind under Needs you, the Now card of the Chain screen, and the
two sheets. Every word below is ``panel``'s chain set.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs-you card                   | Kicker the project's name, title the work's  |
|                                  | ref, one needs chip "Window open", and a     |
|                                  | note: the why, then "Close ends it; Leave    |
|                                  | open keeps it, and the chain goes on beside  |
|                                  | it." (ADR-031 D13; it said "and the chain    |
|                                  | waits." before). The whys: "It landed, but   |
|                                  | did not answer when asked whether its window |
|                                  | may close." / "It landed, and said not yet N |
|                                  | times: “<note>”." / "It landed, but the      |
|                                  | oracle could not ask it: its Terminal tab    |
|                                  | was not found, or typing failed." / "It      |
|                                  | landed, and the oracle cannot tell whether   |
|                                  | you typed in its window since." / "It agreed |
|                                  | to close, but closing its window failed."    |
|                                  | The fallback why "It landed, and its window  |
|                                  | still holds the project." is gone (D13): a   |
|                                  | why the table does not know shows the note   |
|                                  | alone. Close… and Leave open… sit with       |
|                                  | Details in the stall card's two-column grid; |
|                                  | it ranks with a stall, its age from the      |
|                                  | notice. Fallback only: a window that ends    |
|                                  | itself never gets a notice                   |
+----------------------------------+----------------------------------------------+
| When it is a card                | Only once the oracle sent its notice (no     |
|                                  | answer, the last "not yet", an ask that      |
|                                  | could not be typed, a record it cannot read, |
|                                  | a close that failed). A window still being   |
|                                  | asked, closing on consent, left open, or the |
|                                  | user's own is no card: nothing is asked of   |
|                                  | the user                                     |
+----------------------------------+----------------------------------------------+
| Now card, the step's line        | "Landed · its window is asked to close once  |
|                                  | it is quiet" / "Landed · said not yet:       |
|                                  | “<note>”; asked again later" /               |
|                                  | "Landed · asked whether its window may       |
|                                  | close" / "Landed · closing its window, as it |
|                                  | agreed" / "Landed · its window is still open |
|                                  | and waits for you". Shown only while the     |
|                                  | chain follows no start. ADR-031 increment 4  |
|                                  | adds the lines for ``ending`` and            |
|                                  | ``ongoing`` and drops the two for a window   |
|                                  | left open or the user's, which are kept and  |
|                                  | no longer shown (below)                      |
+----------------------------------+----------------------------------------------+
| Close…                           | The destructive sheet (ruling 14, D37's):    |
|                                  | "Close Q5's window?", "This ends" with the   |
|                                  | window and its process from the fresh scan,  |
|                                  | or "Its window has already closed; nothing   |
|                                  | is ended"; Checked just now: "It is still    |
|                                  | the window where Q5 landed, and it still     |
|                                  | waits for you" · "Checked again the moment   |
|                                  | you press Close window"                      |
+----------------------------------+----------------------------------------------+
| Leave open…                      | The safe sheet, "Leave Q5's window open?",   |
|                                  | its place "In <project> › main checkout";    |
|                                  | its sentence ends "The chain goes on beside  |
|                                  | it." (ADR-031 D13)                           |
+----------------------------------+----------------------------------------------+
| Keys                             | ``<project key>|chain:close-window`` and     |
|                                  | ``|chain:leave-open``, offered only while    |
|                                  | the landed window waits for the user; the    |
|                                  | deeds are "Close window" and "Leave open"    |
+----------------------------------+----------------------------------------------+

As built for ADR-031 increment 4: a window that ends itself
-----------------------------------------------------------

A chained session's final landing now ends its own window, and a landed
window the user keeps no longer holds the chain (ADR-031 rulings 1 and 2).
The phone's words for it (:need:`DEC_ADR_031_D13`, readings in
:need:`DEC_ADR_031_I4`), from the panel's existing components with no mockup
round (ADR-027 ruling 16): no new screen, component or action, and
``oracle/webpage`` is unchanged. Every word below is ``panel``'s chain set.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| The chain read                   | Each project's chain gains ``kept`` (how     |
|                                  | many windows the ledger's ``kept`` lists),   |
|                                  | ``chained_today`` (the ledger's starts on    |
|                                  | the local day, the daily cap's number;       |
|                                  | ``null`` when the ledger cannot be read) and |
|                                  | ``sessions_today`` (every session started    |
|                                  | in the project that day, counted by the      |
|                                  | CLI's injected ``sessions`` reader, with     |
|                                  | each read; ``null`` without a                |
|                                  | reader or a count). ``landed.state`` carries |
|                                  | ``ending`` and ``ongoing``; ``landed``       |
|                                  | gains ``outcome``, the landing record's      |
|                                  | outcome                                      |
+----------------------------------+----------------------------------------------+
| Now card, the step's line        | "Landed · ending its own window" while       |
|                                  | ``ending``; "Landed · work is still running  |
|                                  | in its window; the chain waits until it      |
|                                  | finishes" while ``ongoing``. Neither has a   |
|                                  | button. Shown only while the chain follows   |
|                                  | no start                                     |
+----------------------------------+----------------------------------------------+
| Not shown on Now                 | A window that ended itself (its closer       |
|                                  | recorded ``ended``, or the step ended the    |
|                                  | landing ``ended_itself``), and a window the  |
|                                  | user keeps (``kept``, and a landed record an |
|                                  | earlier build left in ``users`` or           |
|                                  | ``left_open``, which the step moves to       |
|                                  | ``kept`` on its next tick)                   |
+----------------------------------+----------------------------------------------+
| The project's chain line         | After the queued and proposed counts, " · 1  |
|                                  | window kept open" or " · N windows kept      |
|                                  | open", when any is kept: "Chain: waiting · 2 |
|                                  | queued · 1 window kept open"                 |
+----------------------------------+----------------------------------------------+
| The Window open card             | Fallback only. Its note is the why, then     |
|                                  | "Close ends it; Leave open keeps it, and the |
|                                  | chain goes on beside it." Its whys are       |
|                                  | unchanged; "It landed, and its window still  |
|                                  | holds the project." is gone                  |
+----------------------------------+----------------------------------------------+
| The Leave open sheet             | "Keeps the window where <ref> landed open.   |
|                                  | The oracle does not ask it again. The chain  |
|                                  | goes on beside it."                          |
+----------------------------------+----------------------------------------------+
| What is going on                 | Last, on a chain whose ledger was read: "N   |
|                                  | started today (M chained)."; with the        |
|                                  | sessions not counted, "M chained started     |
|                                  | today; the others cannot be counted."        |
+----------------------------------+----------------------------------------------+
