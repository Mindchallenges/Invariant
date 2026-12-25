``oracle/attention``
====================

.. comp:: ``oracle/attention``
   :id: COMP_ORACLE_ATTENTION
   :part_of: SUB_ORACLE

   **Owns:** ``<state_root>/attention/<host-id>.json`` — what one host session is waiting
   on, how its turn ended, its pid, the background work its turn left running
   (BUG_094), the person's prompts it counted and when the last began
   (``prompts``, ``prompted``, ADR-027 ruling 21); the write and clear rules
   per event, among them whether an agent's hand-back is a completion or the
   person's prompt, judged by whether its ledger holds the sender
   (``handed_back``, :need:`DEC_ADR_007_B164`); closing work the host
   learned ended outside a turn, only the entries the ledger holds and
   nothing else on the record (``background_ended``,
   :need:`DEC_ADR_007_B166`); leaving a wait of a kind the new wait says it
   keeps in place (``wait(..., keeps=)``, :need:`DEC_ADR_007_B176`); keeping
   the pid a ``SessionEnd`` clears as ``last_pid``, and marking an ended
   conversation started again (``host_started``,
   :need:`DEC_ADR_038_D17`)

   ``heard``: the hash and time of a window's last twenty prompts, never a word,
   by which an answer typed in the window is known to be a person's
   (:need:`DEC_ADR_045_I8`). No row's document shows them

   ``closes_dialogs``: whether this window's program began with the hook that can close its
   question dialog. A process keeps what it began with, over ``/clear`` too
   (:need:`DEC_ADR_045_B236C`)

   **Never does:** Decide what a hook event means (the host adapter does);
   lock; raise into a hook (the CLI guards every call)

``CLI --> OATTN`` and ``OATTN --> STORE`` are the attention sidecar (ADR-007 D5,
D6). The writes run in the same ``hook`` command, for the same reason. The host
adapter turns each event into an ``AttentionSignal`` (a normalised fact, the
``NORMALISED_PAYLOAD_KEYS`` shape) and leaves it on ``ClaudeCodeHost.attention``.
A Stop also has a signal before any work runs, ``arrival_attention``, which the
CLI records before calling the handler (BUG_095). The CLI applies each
signal through ``oracle/attention`` to the hook's own ``JsonStore``.
That store is why the file lands in the project's state root, and why the
probe's inert store discards it. The gated CLI commands write a refusal the
same way. The host pid the record carries comes from ``claude_code_launch``
(``host_pid``, else ``find_host_pid``), which is the existing dotted
``CLI → CCLAUNCH`` arrow carrying two more names. The same ruleset rule and a
test both scan ``hosts/`` for oracle imports, so no ``hosts → oracle`` arrow can
appear unnoticed.

Shipped: the attention sidecar
------------------------------

``oracle/attention``
~~~~~~~~~~~~~~~~~~~~

``AttentionStore(store)`` reads and writes
``<state_root>/attention/<host-id>.json``, one record per host session. The
format is specified in :doc:`state_model.md </architecture/state_model>`, "Attention and host
liveness". In summary:

- ``waiting`` is ``{kind, message, since}``, where ``kind`` is ``permission``,
  ``question`` or ``idle``, and ``message`` is the host's raw text. ``filed: true`` beside
  them says that the question is one the task filed (:need:`DEC_ADR_045_B236B`), which the
  session's own signal names already. ``blocked`` is
  ``{rules, surface, since}``, where ``surface`` is ``stop`` or ``cli``. Then ``turn``
  (``running`` or ``ended``) and ``turn_since``, ``ended``, ``pid``, ``degraded``
  (``{event, error, since}``), and ``background``, the ledger of work the main
  turn started in the background and has not heard finish: ``{<task id>: {kind, since}}``, where ``kind`` is ``agent`` or ``command`` (BUG_094). It keeps
  at most 32 entries, oldest out.
- The store is built on the caller's ``JsonStore``, so the probe's inert store
  discards these writes along with every other.
- One writer per file, atomic replace, no lock. Unknown keys are kept. A
  record that cannot be read is replaced by the next write.
- A host id must be a plain name before it becomes a file name.

What writes it
~~~~~~~~~~~~~~

The host adapter turns each hook event into an ``AttentionSignal``, and,
beside it, the event's evidence of background work that ended
(``background-ended``, BUG_166). The CLI applies each through one guarded
helper, ``_record_attention``, which looks its write up by the signal's op
in one table (``_signal_writes``): a new signal is a new entry. The
evidence is applied first.

+------------------------+------------------------+-----------------------------+
| Event                  | Signal                 | Effect on the record        |
+========================+========================+=============================+
| ``Notification`` (new, | ``waiting``            | ``waiting`` set.            |
| the 7th hook)          |                        | ``notification_type``       |
|                        |                        | ``permission_prompt`` →     |
|                        |                        | ``permission``,             |
|                        |                        | ``elicitation_dialog`` →    |
|                        |                        | ``question``,               |
|                        |                        | ``idle_prompt`` → ``idle``. |
|                        |                        | When the type is missing or |
|                        |                        | unknown, the message is     |
|                        |                        | matched instead. A          |
|                        |                        | notification that matches   |
|                        |                        | nothing writes nothing.     |
|                        |                        | A ``permission`` notice     |
|                        |                        | leaves a ``question``       |
|                        |                        | already waiting in place    |
|                        |                        | and writes nothing: Claude  |
|                        |                        | Code puts the               |
|                        |                        | ``AskUserQuestion`` dialog  |
|                        |                        | up through its permission   |
|                        |                        | prompt, so the signal says  |
|                        |                        | it keeps ``question``       |
|                        |                        | (``keeps``, BUG_176).       |
+------------------------+------------------------+-----------------------------+
| ``PreToolUse``,        | ``waiting``            | ``waiting: question``, with |
| ``AskUserQuestion``    |                        | the first question's text.  |
|                        |                        | Not when the hook denies    |
|                        |                        | the call. ``filed`` where   |
|                        |                        | it asks a filed question.   |
+------------------------+------------------------+-----------------------------+
| ``PostToolUse``        | ``answered``           | ``waiting`` cleared. Reads  |
|                        |                        | first, and writes only if   |
|                        |                        | something was waiting.      |
+------------------------+------------------------+-----------------------------+
| ``PostToolUse`` of a   | ``background-started`` | A ledger entry opened under |
| launch into the        |                        | the task id, ``waiting``    |
| background             |                        | cleared. A launch is an     |
|                        |                        | ``Agent`` or ``Task`` call  |
|                        |                        | answered as launched        |
|                        |                        | (``isAsync``, or            |
|                        |                        | ``status: async_launched``; |
|                        |                        | the id is ``agentId``), or  |
|                        |                        | a ``Bash`` call answered    |
|                        |                        | with a                      |
|                        |                        | ``backgroundTaskId``. A     |
|                        |                        | subagent's own call (the    |
|                        |                        | payload carries             |
|                        |                        | ``agent_id``) is not one:   |
|                        |                        | its completion notifies the |
|                        |                        | subagent.                   |
+------------------------+------------------------+-----------------------------+
| ``UserPromptSubmit``   | ``prompt``             | ``turn: running``.          |
|                        |                        | ``waiting``, ``blocked``    |
|                        |                        | and ``degraded`` cleared,   |
|                        |                        | ``ended: false``. The       |
|                        |                        | ledger is kept.             |
|                        |                        | ``prompts`` counts one more |
|                        |                        | and ``prompted`` is now     |
|                        |                        | (ADR-027 ruling 21).        |
+------------------------+------------------------+-----------------------------+
| ``UserPromptSubmit``   | ``background-done``    | The entries it names        |
| of a task-notification |                        | closed; ``turn: running``,  |
|                        |                        | ``waiting`` cleared.        |
|                        |                        | ``blocked`` and             |
|                        |                        | ``degraded`` are kept,      |
|                        |                        | because the person has not  |
|                        |                        | spoken.                     |
+------------------------+------------------------+-----------------------------+
| ``UserPromptSubmit``   | ``handed-back``        | Judged against the ledger   |
| of an agent's          |                        | (BUG_164): a sender the     |
| hand-back              |                        | ledger holds is closed as   |
|                        |                        | ``background-done`` closes  |
|                        |                        | it, and no prompt is        |
|                        |                        | counted; any other sender   |
|                        |                        | is written as ``prompt``.   |
+------------------------+------------------------+-----------------------------+
| ``PostToolUse`` of a   | ``background-ended``,  | The entries it names that   |
| ``TaskStop``; and      | beside the event's own | the ledger holds closed     |
| ``PreToolUse``,        | signal and written     | (BUG_166). Nothing else     |
| ``PostToolUse``,       | before it              | changes: it is not a turn.  |
| ``Stop`` whose         |                        | Holding none of them, it    |
| transcript shows a     |                        | writes nothing.             |
| completion absorbed    |                        |                             |
| into a running turn    |                        |                             |
+------------------------+------------------------+-----------------------------+
| ``Stop``, on arrival   | ``turn-stopped``       | ``turn: ended``,            |
|                        |                        | ``waiting`` cleared.        |
|                        |                        | Written before the closeout |
|                        |                        | runs (BUG_095). ``blocked`` |
|                        |                        | is left alone.              |
+------------------------+------------------------+-----------------------------+
| ``Stop``               | ``turn-ended``         | ``turn: ended``,            |
|                        |                        | ``waiting`` cleared.        |
|                        |                        | ``blocked`` set to the      |
|                        |                        | closeout's blocking rule    |
|                        |                        | ids, or, on a clean stop,   |
|                        |                        | cleared if the Stop had set |
|                        |                        | it. A CLI block is kept.    |
+------------------------+------------------------+-----------------------------+
| ``SessionEnd``         | ``host-ended``         | ``ended: true``. Everything |
|                        |                        | else cleared, including     |
|                        |                        | ``pid`` and the ledger. The |
|                        |                        | pid is kept as ``last_pid`` |
|                        |                        | (BUG_201,                   |
|                        |                        | :need:`DEC_ADR_038_D17`).   |
+------------------------+------------------------+-----------------------------+
| ``SessionStart`` of a  | ``host-started``       | ``ended: false`` and the    |
| conversation whose     |                        | pid. Reads first, and       |
| record says ``ended``  |                        | writes only to such a       |
| (a ``claude            |                        | record (BUG_201).           |
| --resume``)            |                        |                             |
+------------------------+------------------------+-----------------------------+
| ``SessionStart`` of a  | ``host-started`` with  | ``closes_dialogs`` and the  |
| process nobody knew    | ``closes_dialogs``     | pid, where the hook that    |
|                        |                        | closes a question dialog is |
|                        |                        | wired. A process that was   |
|                        |                        | known keeps what it had,    |
|                        |                        | under a new host id too     |
|                        |                        | (:need:`DEC_ADR_045_B236C`).|
+------------------------+------------------------+-----------------------------+
| ``PermissionRequest``  | ``turn-stopped``, or   | The user left the dialog    |
| beside a filed         | ``answered``           | with Esc: ``waiting``       |
| question's dialog      |                        | cleared, ``turn: ended``,   |
|                        |                        | which no other hook says.   |
|                        |                        | Oracle closed it:           |
|                        |                        | ``waiting`` cleared.        |
+------------------------+------------------------+-----------------------------+
| ``invariant hook``     | —                      | ``degraded`` set, with the  |
| handler raised         |                        | event and the error.        |
+------------------------+------------------------+-----------------------------+
| ``pipeline advance``,  | —                      | ``blocked: {surface: cli}`` |
| ``session transition`` |                        | on the bound host's record, |
| / ``review`` /         |                        | if the session has a live   |
| ``merge`` refused      |                        | host. Cleared when one of   |
|                        |                        | those commands later        |
|                        |                        | succeeds.                   |
+------------------------+------------------------+-----------------------------+

Any other ``SessionStart`` writes nothing: a process is noted once, when it
begins. The rule that a hook must not write on every start still holds.

**What a task-notification is** (BUG_094). Claude Code tells the main turn
that background work ended with a user turn of its own, which fires
``UserPromptSubmit`` like a prompt. Its text starts with ``<task-notification>``
and holds one block per task, each with the task's ``<task-id>`` (the id the
launch answered with) and a ``<status>``. The host adapter reads those tags
and nothing else of the text, with one exception: a block whose ``<note>``
says the agent stopped "with background work of its own still running" will
notify again, so it closes nothing. A status of ``completed``, ``failed``,
``killed`` or ``stopped`` closes the task; any other closes nothing. A prompt
that does not start with the tag is the person speaking, whatever it
quotes. These are Claude Code internals, not a contract: if the tags change,
entries stop closing, and the ledger's lapse ("Mid-turn" below) bounds what
that costs.

**What a hand-back is** (BUG_164, :need:`DEC_ADR_007_B164`; BUG_167,
:need:`DEC_ADR_007_B167`). Claude Code also delivers a finished background
subagent's report as a user turn of its own. The prompt the
``UserPromptSubmit`` hook receives is the text Claude Code enqueued: it
starts, leading whitespace aside, with an
``<agent-message from="<agent id>">`` element whose text starts
"[Subagent hand-back]". The transcript renders that turn with a sentence
before it ("Another Claude session sent a message:"), but the hook never
receives the sentence, so a prompt that starts with it is the person's
(BUG_167). The agent id is the one the launch answered with, so
it is the ledger's key. The host adapter reads that form, and only at the
start of the prompt, as it reads the task-notification, and says
``handed-back`` with the sender; it cannot see the ledger, so it does not
decide whose the turn is. ``oracle/attention`` does, in the one write: a
sender its ledger holds is closed, the turn runs, and nothing is counted, as
for a task-notification; any other sender (another Claude session, an id no
launch opened) is the person's prompt, counted, with its receipt. A missing
or malformed id, an agent-message that is not a hand-back, and the form
quoted in a person's text are the person's prompt.

**What the ledger misses.** A notification that arrives while a turn is
already running is absorbed into that turn, and no hook fires for it. On
this machine about half the notifications in recent transcripts arrived
that way, so an entry often outlived its task. Since BUG_166
(:need:`DEC_ADR_007_B166`) the host adapter reads those from the
transcript: Claude Code writes an absorbed notice as a ``queue-operation``
row removed with reason ``absorbed_mid_turn`` and a ``queued_command``
attachment of the ``task-notification`` mode, just before the turn's next
request. Each ``PreToolUse``, ``PostToolUse`` and ``Stop`` reads the
transcript's tail (at most ``ENDED_TAIL_BYTES``, 512 KiB) for those rows,
reads their blocks as the prompt-time reader reads a notice, and says
``background-ended`` with the finished tasks. A notice that is only
enqueued is not read, since it may yet arrive as a prompt. The same signal
carries the task a ``TaskStop`` stopped, from its ``PostToolUse``
response's ``task_id``: a stopped command used to stay in the ledger, as
it sends no notice the main turn hears. What is still missed is a notice
absorbed further back than the tail's budget since the last hook. The
reader therefore still lets the ledger lapse after ``stuck_minutes``
without activity, and a verified Claude Code status answers for the
commands: it reads ``shell`` exactly while a background shell runs.

A Stop writes twice. The host adapter's ``arrival_attention`` names what an
event says before any work runs, and only a Stop says anything then: the turn
is over. The CLI records that ``turn-stopped`` signal first, and only then
calls the handler, whose closeout evaluation is the slow part of the Stop
path. The handler's ``turn-ended`` signal then adds the closeout's verdict.
When the closeout never finishes, ``blocked`` keeps its last value. That value
is a CLI refusal from this turn, or the block an earlier Stop in this turn
recorded. A closeout that was cancelled refused nothing, and it lifted
nothing either. The user confirmed this choice: on a cancelled closeout,
``blocked`` keeps its last value.

The three guarantees
~~~~~~~~~~~~~~~~~~~~

**A failed write never changes a verdict.** The helper neither reads nor
returns the response, and it swallows every failure. Every write runs after
the response is computed and before it is printed, except a Stop's arrival.
That write runs before the closeout and cannot see the response either. The
suite checks this by breaking the store and comparing the output byte for
byte (ADR-007 D10).

**A delivered Stop ends the turn** (BUG_095). The host cancels a hook at its
15 s timeout, and a cancelled process writes nothing more. So ``turn: ended``
is written before the closeout runs, and a Stop whose closeout outlasts the
timeout still leaves the turn ended. A stale ``running`` would otherwise read
as mid-turn (``busy``, then ``stuck``) until a later event corrected it. The
timeout itself is unchanged. The fix does not depend on it, and a longer
timeout would only make the host wait longer on a slow closeout.

**The probe writes nothing.** ``doctor``'s probe payloads, including the new
``Notification`` one, skip the helper outright. They are run against the inert
store anyway.

The host pid
~~~~~~~~~~~~

The hook records ``CLAUDE_PID`` whenever the environment carries it. Without it,
a pid already recorded stands, and a host with no pid yet walks the parent
chain with ``ps`` to the first process named ``claude``
(``claude_code_launch.find_host_pid``). Both paths exist because both were seen
on this machine (ADR-007 D7). The CLI refusal path records no pid.
