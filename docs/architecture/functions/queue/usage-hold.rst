Usage and stalls
================

Increment 2b adds two things the chain step acts on: the plan's weekly usage,
which holds it (:ref:`ruling 10 <adr-027-ruling-10>`), and the ``stalled``
signal, which nudges a chained session once (:ref:`rulings 11 <adr-027-ruling-11>`
and :ref:`12 <adr-027-ruling-12>`). A chained session the chain has finished
with no longer holds its project (:ref:`ruling 13 <adr-027-ruling-13>`).

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns                                  | Never does                |
+================================+=======================================+===========================+
| ``usage``                      | ``PlanUsage``, ``oracle/usage.json``  | Parse a host's output;    |
|                                | (``record_usage``, ``read_usage``),   | start or hold anything    |
|                                | ``weekly_max``, the pure ``hold``     |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``chainstep``                  | the hold once a tick and its notice,  | Type into or close a      |
|                                | ``greenlight``; ``current.stall``,    | window itself; pause on a |
|                                | the nudge outside the lock,           | stall                     |
|                                | ``stall_action``; ``released``        |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``signals`` / ``scan``         | ``stalled``; ``HostView.turn_end``,   | Read a clock or a store   |
|                                | ``Row.stall_after``                   | in ``classify``           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_usage``    | the status line's JSON into the fact, | Import the oracle         |
|                                | its text, ``install_statusline``      |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_launch``,  | ``TerminalTyper``; ``turn_ends``: a   | Type into a tab where     |
| ``claude_code_telemetry``      | failed request's code and its quota   | only a shell runs         |
|                                | window                                |                           |
+--------------------------------+---------------------------------------+---------------------------+

**The reading** (:need:`DEC_ADR_027_D24`). Claude Code writes no usage file.
``invariant hook statusline``, installed by the user with ``invariant hooks
statusline`` (which never replaces a ``statusLine`` already there), reads
the status line's ``rate_limits`` on stdin, records ``{weekly,
weekly_resets_at, five_hour, five_hour_resets_at, read_at, host}`` in
``<oracle home>/oracle/usage.json`` and prints ``week 41% · 5h 12%``.

.. mermaid::

   sequenceDiagram
       participant CC as Claude Code status line
       participant Cmd as invariant hook statusline
       participant Host as hosts/claude_code_usage
       participant U as oracle/usage
       participant S as chainstep (each tick)
       CC->>Cmd: JSON on stdin: rate_limits.seven_day, five_hour
       Cmd->>Host: reading_from_statusline(payload, now)
       Cmd->>U: record_usage(home, fact): oracle/usage.json
       Cmd-->>CC: "week 41% · 5h 12%"
       S->>U: read_usage (the injected seam), hold(reading, now, cap, greenlight)
       Note over S: over or unknown: no auto-start, no proposal, one notice

**The hold** (:need:`DEC_ADR_027_D25`). Judged once a tick for the whole
machine: a reading under 30 minutes old with a weekly figure at or over
``chain.weekly_usage_max`` (default 95, the user config) holds as ``over``;
a missing or stale one, or one without a weekly figure, holds as
``unknown`` until ``invariant oracle chain greenlight``, which a reading
newer than it spends. ``decide`` answers a ``wait`` naming ``weekly_usage``
for an auto-start and a proposal alike, after one at a time and before the
caps; ``oracle next`` and ``oracle chain status`` show it. A start the user
asks for is never held.

**Before it stands the user's own settings** (:need:`DEC_ADR_045_I17`). A value in the
user's file that is looser than they allowed holds the chain in the same places, as
``unallowed``, with its own one notice. ``oracle next`` and a hand-over name it as they name
this hold. No greenlight lifts it: it ends once the value is put back or signed.

**Between the two stands the free space** (:need:`DEC_ADR_051_D8`). Under 50 GB (``storage.starts_from``) the chain is held in the same places, as ``space``. Its one notice is the
watcher's alert, no greenlight lifts it, and it ends at the first step with room. A session's own continuation is not held.
:doc:`/architecture/functions/when-space-on-the-mac-runs-short` tells it whole.

**The limit is asked at each step** (:need:`DEC_ADR_050_D3`), as the page asks for it with each read.
Lowered while the watcher runs, it holds at the next step; raised, it lets go. While the file it stands in
cannot be read, everything is held as above, and what you see is that your settings cannot be checked.

**Stalled** (:need:`DEC_ADR_027_D26`, :need:`DEC_ADR_027_D27`). The signal
table above. Its cause reads ``HostView.turn_end``, which the probe's
transcripts answer from the last turn: Claude Code writes a failed request
as an entry with ``isApiErrorMessage``, an ``error`` code and, for a usage
limit, ``quotaLimits`` (``rateLimitType``, ``resetsAt``). A hand-started
session's stall is the watcher's alert and nothing more.

**The nudge** (:need:`DEC_ADR_027_D28`), **withdrawn by ADR-038 increment
2** with Continue, Retry and Close: the health check (:need:`DEC_ADR_038_D9`)
asks a long-running session instead, and the ``stalled`` signal stays the
watcher's alert. Until then, only the session bound to a
project's chained start, with no report made:

.. mermaid::

   stateDiagram-v2
       [*] --> stalled: the scan reads stalled
       stalled --> waiting_reset: a usage limit, before its reset + 60 s
       waiting_reset --> nudged: the reset passed
       stalled --> nudged: typed "continue" into its tab
       stalled --> not_nudged: no tab, no typer, or typing failed (a notice)
       nudged --> [*]: activity again (the stall clears)
       nudged --> still_stalled: one fuse later, or a new stall within one fuse of the nudge
       still_stalled --> nudged: oracle chain continue
       still_stalled --> [*]: oracle chain retry or close (released)
       not_nudged --> [*]: oracle chain retry or close (released)

The nudge is reserved under the chain lock and typed outside it through
``ChainHands.nudge``: ``TerminalTyper`` finds the Terminal tab by the host's
tty, refuses one where only a shell runs, and sends ``continue`` and a lone
Return. A stall never pauses the chain. Since ADR-042 increment 4
(:need:`DEC_ADR_042_I4`) the CLI puts ``hosts/tmux``'s ``TmuxTyper`` in
front of it: a tty that is a pane of a tmux session named ``invariant-`` is
typed into by its pane, with ``tmux send-keys`` for what a person sends and by
paste for a line of the oracle's own, and any other goes on to
``TerminalTyper``; the page's talk path reads such a pane with ``tmux
capture-pane`` the same way (``TmuxReader`` before ``TerminalReader``). The
oracle sees neither: its seams are keyed by the tty as before. A line of the
oracle's own goes only into an empty input line that was seen, and none into a
Terminal tab (:need:`DEC_ADR_038_B198`).

**Continue, Retry, Close** (:need:`DEC_ADR_027_D29`). ``invariant oracle chain
continue|retry|close <project>`` need a recorded stall on the project's
chained start. Continue types once more and re-arms the fuse. Retry and
Close end the window through ``closehost.close_host`` (close-host's seams,
every fact checked again); Retry puts the same entry back at the head
(``domains/queue.requeue`` at position 1, :need:`DEC_ADR_027_D75`, not ruling
9's retry), Close marks it failed with no triage.

**Yield and done** (:ref:`ruling 23 <adr-027-ruling-23>`,
:need:`DEC_ADR_027_D74`, :need:`DEC_ADR_027_D76`). ``invariant oracle chain
yield <project> [--to N]`` needs no stall: the chained start's bound session
must be work-free (``ChainStep.work_free``), else it is refused, naming the
session's abandon (which the chain triages) or Close. It closes the window
through the hands' ``close``, puts the entry back through ``requeue`` at N,
else at its place, records the start ``yielded``, releases the session, and
then the CLI abandons it. ``invariant queue done Qn --reason`` closes a
queued or started entry by the user's ruling; for the started entry the chain
follows, ``ChainStep.drop_done`` records the start ``done`` with the ruling,
drops it and releases its session, leaving its window open.

**Released** (:need:`DEC_ADR_027_D30`). Every failed chained start, every
Retry or Close, every yield and every started entry closed done by the user
adds the session to the ledger's ``released``; one at a time
skips those sessions in the step and in ``oracle next``, so the next work
starts beside the parked session, whose worktree is the user's to land or
abandon. A live Claude window still holds its project, unless it is a landed
chained window the ledger's ``kept`` names (:need:`DEC_ADR_031_D7`).
A chained session that landed is released too once its landing ends: closed
on its consent, ended itself, gone or kept ("A landed window asks to close",
ruling 21, and "Finished sessions end their own window" below).

The plan's usage reading
------------------------

``invariant hook statusline``, the opt-in status line (ADR-027 ruling 10,
:need:`DEC_ADR_027_D24`), writes ``<oracle home>/oracle/usage.json``:

.. code:: json

   {"weekly": 41.0, "weekly_resets_at": 1800000000.0, "five_hour": 12.0,
    "five_hour_resets_at": 1800000000.0, "read_at": 1800000000.0,
    "host": "claude_code"}

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Host-neutral**                 | Percentages and epoch seconds;   |
|                                  | the host adapter turned its own  |
|                                  | JSON into them, and the oracle   |
|                                  | reads only these keys.           |
+----------------------------------+----------------------------------+
| **Derived, safe to delete**      | Deleting it is a missing         |
|                                  | reading: the chain holds until a |
|                                  | new one arrives or a greenlight. |
+----------------------------------+----------------------------------+
| **Written on a change, or once a | Every status-line refresh would  |
| minute**                         | otherwise write; an atomic       |
|                                  | replace lets several windows     |
|                                  | record at once.                  |
+----------------------------------+----------------------------------+
| **Stale after 30 minutes**       | ``read_at`` is when it was read; |
|                                  | an older reading holds as        |
|                                  | unknown (D25).                   |
+----------------------------------+----------------------------------+
