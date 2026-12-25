``oracle/signals``
==================

.. comp:: ``oracle/signals``
   :id: COMP_ORACLE_SIGNALS
   :part_of: SUB_ORACLE

   **Owns:** ``classify(row, now, thresholds)``: alerts (waiting, gate blocked, stuck,
   finished, error, and ``docs_granted``: a docs-lock unit passed to the
   session, once per hand-over) and markers (among them ``docs_queued``, a
   place in a docs-lock queue), each with a stable key; ``turn_state``,
   whether a host is mid-turn (busy, waiting, or background: its turn over
   while work it started runs on, BUG_094), the one answer the class, the
   signals, the gate cache and the panel read (BUG_087); ``background_work``,
   what a background host waits on; which attention wait speaks for a host
   (``_record_wait``: none for a host whose pid sources disagree,
   :need:`DEC_ADR_007_B176`); the ``stuck`` marker of cause ``window`` on the
   row of a chained job whose window is gone and that nothing will reopen,
   from the lost job ``classify`` is handed (:need:`DEC_ADR_038_D22`)

   A session that waits on a question it filed is ``waiting`` with the cause
   ``filed`` and no alert: the question has a notice of its own. Its silence is
   neither stuck nor stalled (:need:`DEC_ADR_045_I8`). Where its program's own dialog
   asks the same question, that is this wait and no second one
   (:need:`DEC_ADR_045_B236B`). A dialog that still stands though all it asks is known to
   be answered (``HostView.dialog``) is ``waiting`` with the cause ``answered``, and alerts
   nobody: they answered it. One that is known to be open raises nothing on its window, since
   the question's own card says it. Of any other the signal is a dialog's as ever, the cause
   ``question``

   **Never does:** Read a store, a process table or the wall clock

``oracle/signals``
------------------

``classify(row, now, thresholds)`` is pure: the row and the clock it is handed,
nothing else. Alerts come first in the list it returns.

+----------------------+-------+--------------+------------------------+------------------------+
| Signal               | Alert | Severity     | Raised when            | Key discriminator      |
+======================+=======+==============+========================+========================+
| ``waiting``          | yes   | high; medium | the current host is    | ``<kind>@<since>``, or |
|                      |       | after 6 h    | waiting on the person  | ``input``              |
|                      |       |              | (``turn_state``        |                        |
|                      |       |              | ``waiting``): its      |                        |
|                      |       |              | ``waiting.kind`` is    |                        |
|                      |       |              | ``permission`` or      |                        |
|                      |       |              | ``question``, or       |                        |
|                      |       |              | Claude Code's own      |                        |
|                      |       |              | status says            |                        |
|                      |       |              | ``waiting`` (cause     |                        |
|                      |       |              | ``input`` when the     |                        |
|                      |       |              | hooks recorded no      |                        |
|                      |       |              | prompt; always high,   |                        |
|                      |       |              | it carries no time)    |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``gate_blocked``     | yes   | medium       | ``blocked`` is set and | the sorted rule ids    |
|                      |       |              | ``turn`` is ``ended``  |                        |
|                      |       |              | (ADR-007 D8)           |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``stuck``            | yes   | medium       | ``turn`` is            | ``turn_since``         |
|                      |       |              | ``running``, the host  |                        |
|                      |       |              | is mid-turn and        |                        |
|                      |       |              | working                |                        |
|                      |       |              | (``turn_state``        |                        |
|                      |       |              | ``busy``, "Mid-turn"   |                        |
|                      |       |              | below), and the last   |                        |
|                      |       |              | activity is older than |                        |
|                      |       |              | 20 minutes; or the     |                        |
|                      |       |              | host's turn ended with |                        |
|                      |       |              | background work still  |                        |
|                      |       |              | running                |                        |
|                      |       |              | (``turn_state``        |                        |
|                      |       |              | ``background``, cause  |                        |
|                      |       |              | ``background``,        |                        |
|                      |       |              | BUG_094) and the last  |                        |
|                      |       |              | activity is older than |                        |
|                      |       |              | 20 minutes             |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``stalled``          | yes   | medium       | a ``session`` row      | when the quiet began   |
|                      |       |              | whose current host is  | (``last_activity``)    |
|                      |       |              | known alive, with no   |                        |
|                      |       |              | activity for the       |                        |
|                      |       |              | project's              |                        |
|                      |       |              | ``stall_after`` of     |                        |
|                      |       |              | ``oracle.chain`` (2 h),|                        |
|                      |       |              | not ``waiting``; cause |                        |
|                      |       |              | ``limit``, ``error``   |                        |
|                      |       |              | or ``unknown`` from    |                        |
|                      |       |              | the host's last turn   |                        |
|                      |       |              | (ADR-027 ruling 11,    |                        |
|                      |       |              | D26, D27)              |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``finished``         | yes   | low          | the session is in its  | ``reviewed`` /         |
|                      |       |              | reviewed stage         | ``ready``              |
|                      |       |              | (``cause: reviewed``), |                        |
|                      |       |              | or in its working      |                        |
|                      |       |              | stage with a complete  |                        |
|                      |       |              | plan and a landed      |                        |
|                      |       |              | pipeline               |                        |
|                      |       |              | (``cause: ready``)     |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``error``            | yes   | high         | the last test run      | ``tests:<run count>``, |
|                      |       |              | failed, was not read   | ``degraded@<since>``,  |
|                      |       |              | as red, and was not in | ``scan``               |
|                      |       |              | the red phase          |                        |
|                      |       |              | (``tests``); a hook    |                        |
|                      |       |              | recorded ``degraded``  |                        |
|                      |       |              | (``degraded``); the    |                        |
|                      |       |              | row is an error row    |                        |
|                      |       |              | (``scan``)             |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``your_turn``        | no    | info         | ``waiting.kind`` is    | —                      |
|                      |       |              | ``idle``, the host is  |                        |
|                      |       |              | not gone, and it is    |                        |
|                      |       |              | not mid-turn           |                        |
|                      |       |              | (``turn_state``        |                        |
|                      |       |              | ``idle``): never while |                        |
|                      |       |              | background work it     |                        |
|                      |       |              | started runs on        |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``host_gone``        | no    | info         | the recorded pid is    | —                      |
|                      |       |              | not alive, and neither |                        |
|                      |       |              | the binding nor the    |                        |
|                      |       |              | record says the host   |                        |
|                      |       |              | ended                  |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``parked``           | no    | info         | the session's binding  | —                      |
|                      |       |              | is spent and its       |                        |
|                      |       |              | worktree is there      |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``stranded``         | no    | info         | the session's recorded | —                      |
|                      |       |              | worktree is gone       |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``teardown_pending`` | no    | info         | the session is in its  | —                      |
|                      |       |              | landed stage           |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``docs_granted``     | yes   | low          | in a store project,    | ``<unit>@<since>`` per |
|                      |       |              | the session's lease    | new unit, joined       |
|                      |       |              | holds a docs-lock unit |                        |
|                      |       |              | with no open span on   |                        |
|                      |       |              | its store leg: a       |                        |
|                      |       |              | release passed it on   |                        |
|                      |       |              | since the session last |                        |
|                      |       |              | looked (ADR-014 D5,    |                        |
|                      |       |              | increment 4b)          |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``docs_queued``      | no    | info         | the session queues for | —                      |
|                      |       |              | a docs-lock unit       |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``orphan_host``      | no    | info         | a ``host`` row; its    | —                      |
|                      |       |              | ``cause`` is the       |                        |
|                      |       |              | class: ``gone``,       |                        |
|                      |       |              | ``unknown``,           |                        |
|                      |       |              | ``active``,            |                        |
|                      |       |              | ``leftover``,          |                        |
|                      |       |              | ``unmanaged``          |                        |
|                      |       |              | (``orphan_class``,     |                        |
|                      |       |              | IDEA_025)              |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``inherited_env``    | no    | info         | the current host is    | the names, joined      |
|                      |       |              | alive and its          |                        |
|                      |       |              | ``inherited_env``      |                        |
|                      |       |              | names a marker it      |                        |
|                      |       |              | inherited from         |                        |
|                      |       |              | Terminal.app; the      |                        |
|                      |       |              | detail gives the       |                        |
|                      |       |              | remedy, "quit          |                        |
|                      |       |              | Terminal.app fully and |                        |
|                      |       |              | relaunch it from the   |                        |
|                      |       |              | Dock" (IDEA_035)       |                        |
+----------------------+-------+--------------+------------------------+------------------------+
| ``leaked_worktree``  | no    | info         | a ``worktree`` row     | —                      |
+----------------------+-------+--------------+------------------------+------------------------+

**Mid-turn** (BUG_087). Whether a host is mid-turn is one answer,
``turn_state(host, last_activity, now, thresholds)``: ``busy`` (working),
``waiting`` (on the person), ``background`` (its main turn ended, and work it
started in the background runs on, BUG_094) or ``idle`` (not mid-turn). The
orphan class, the ``waiting``, ``stuck`` and ``your_turn`` signals, the gate
cache's "Never while a turn runs" and the panel's Working group all read it,
so none can contradict another. ``mid_turn`` is "not ``idle``". ``assess`` writes
it on each row as ``turn_state``, the field the panel reads, and beside it
``background``: for a ``background`` row, what it waits on, ``{agents, commands}`` (``background_work``), and ``null`` for any other.

+----------------------------------+----------------------------------+
| Evidence, first that holds       | Answer                           |
+==================================+==================================+
| no current host, or it is known  | ``idle``                         |
| to be gone                       |                                  |
+----------------------------------+----------------------------------+
| alive, and Claude Code's         | ``background``: its turn is idle |
| per-process record joined it     | and a background shell runs      |
| with a ``status`` of ``shell``   |                                  |
+----------------------------------+----------------------------------+
| the same, with ``idle``, and an  | ``background``: Claude Code says |
| open ``agent`` in the ledger     | ``idle`` while a background      |
|                                  | agent runs                       |
+----------------------------------+----------------------------------+
| the same, with ``busy``,         | that status: the record outranks |
| ``idle`` or ``waiting``          | the attention record             |
+----------------------------------+----------------------------------+
| the attention record waits on a  | ``waiting``                      |
| ``permission`` or a              |                                  |
| ``question``, and the pid        |                                  |
| sources do not                   |                                  |
| disagree (a ``conflict`` host's  |                                  |
| wait is not read, BUG_176)       |                                  |
+----------------------------------+----------------------------------+
| a ``running`` turn with no       | ``busy``                         |
| ``idle`` prompt after it (an     |                                  |
| idle prompt is notified after    |                                  |
| the last prompt was submitted,   |                                  |
| so it is newer than the turn),   |                                  |
| heard from within                |                                  |
| ``orphan_idle_minutes`` (60), or |                                  |
| with no activity known           |                                  |
+----------------------------------+----------------------------------+
| an open ledger entry (the turn   | ``background``                   |
| ended, an ``idle`` prompt came   |                                  |
| after it, or a ``running`` turn  |                                  |
| went stale)                      |                                  |
+----------------------------------+----------------------------------+
| otherwise                        | ``idle``: a ``running`` turn     |
|                                  | quiet past the edge is stale,    |
|                                  | because a Stop that never        |
|                                  | arrived leaves ``running`` for   |
|                                  | ever                             |
+----------------------------------+----------------------------------+

**Background work** (BUG_094). The ledger on the attention record ("What
writes it" above) counts what the main turn left running. It lapses once
the host has been quiet for ``stuck_minutes`` (20), because Claude Code
absorbs a notification that arrives during a turn without a hook; no
activity known is no proof it lapsed. With BUG_096, a background agent's own
transcript is the host's activity, so a working agent keeps its entry open.
A verified Claude Code status answers for the commands, since it reads
``shell`` exactly while one runs: ``shell`` is at least one, any other status
none. The ledger's agents still count under an ``idle`` status.

.. mermaid::

   stateDiagram-v2
       [*] --> busy: a prompt, or a task-notification or hand-back turn
       busy --> background: Stop, with a ledger entry open or Claude Code saying shell
       busy --> idle: Stop, nothing left running
       background --> busy: a task-notification or hand-back turn closes its entries, or a prompt
       background --> idle: Claude Code says idle with no agent open, the last entry closes without a turn (a stop, an absorbed notice), or the ledger lapses
       background --> stuck: shell, and quiet past stuck_minutes
       idle --> [*]: SessionEnd clears the ledger

``stuck`` on background work needs the ``shell`` status: the ledger on its own
lapses at the same 20 minutes, so a missed notification never raises an
alert. A background command the host verifies as running, with the host
quiet for 99 minutes, reads "background work, silent for 99 min". A
background shell meant to run for a long time, such as a development
server, reads ``stuck`` too once the host has been quiet that long; the alert
is keyed on ``turn_since``, so it notifies once per turn.

The record's status is used only when the host is alive by the record's own
check, so a reused or unverified pid never speaks for the host; an unknown
or missing status falls back to the attention record. Without a record a
``running`` turn reads ``stuck`` between 20 and 60 minutes of silence and then
stops counting; with one, ``busy`` stays ``stuck`` however long, and ``idle``
never is. Six Heap hosts idle 14 to 44 hours read ``orphan_host`` ``active``,
five of them "idle at the prompt" and one "stuck for 880 min", because the
Stop hook never wrote ``turn-ended`` for them while their records said ``idle``.

**Waiting on the person is never closeable.** A host whose record says
``waiting`` is ``active``, and raises the existing ``waiting`` alert rather than a
signal of its own: ``recommend``'s first row then offers nothing to run, the
panel puts it in Needs you with no button (ADR-009 D8), and the TUI's and
the page's ``refusal`` refuses a step on it. When the hooks recorded the
prompt, the alert keeps their kind and text; otherwise its cause is ``input``
and its discriminator ``input``. A record that says ``idle`` or ``busy`` silences
an attention prompt left behind by a missed ``PostToolUse`` or Stop.

Only the current host's record is read; the hosts a session had before are
history. Every signal carries ``key = project|subject|kind|discriminator``, where
the subject is the session id, ``host:<id>``, ``worktree:<path>`` or ``project``. The
discriminator changes exactly when the condition is a new occurrence — a new
prompt, a different set of refusing rules, another test run, a new turn — so
the watcher's ledger can alert once per rising edge.

A failed run in the red phase is the proof ``test.new_test_fails`` asks for, not
an error, which is why the red phase is excluded alongside ``read_as_red``.
