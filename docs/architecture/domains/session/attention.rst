Attention and host liveness
===========================

The session record says where a session is in its lifecycle. It cannot say
whether its host is sitting on a permission prompt right now, whether the last
turn ended on a refusal, or whether the host is still alive. Those facts belong
to a HOST session, which may have no invariant session at all. They change on
every turn. The oracle reads them from a sidecar per host (IDEA_012, ADR-007
D5):

.. code:: json

   {"host_session_id": "<id>", "pid": 4242,
    "waiting": {"kind": "permission|question|idle", "message": "<raw>", "since": "<iso>", "filed": true},
    "blocked": {"rules": ["<rule id>"], "surface": "stop|cli", "since": "<iso>"},
    "turn": "running|ended", "turn_since": "<iso>",
    "ended": false, "last_pid": null, "closes_dialogs": true,
    "degraded": {"event": "<hook>", "error": "<type: message>", "since": "<iso>"},
    "background": {"<task id>": {"kind": "agent|command", "since": "<iso>"}},
    "prompts": 3, "prompted": "<iso>",
    "received": {"kind": "message|question", "hash": "<sha256>", "at": "<iso>"}}

``prompts`` counts the turns the person started (a ``UserPromptSubmit`` of a
prompt, never a background task's notice, nor the hand-back of an agent the
ledger holds, :need:`DEC_ADR_007_B164`) and ``prompted`` is when the last
one began (ADR-027 ruling 21, :need:`DEC_ADR_027_D54`). The chain step reads
them to tell a turn the user typed into a landed session's window since its
teardown; a record written before them counts from nothing.

``received`` is the receipt the oracle's talk path waits for after it types
a message into the window (ADR-029 D3, :need:`DEC_ADR_029_D27`): every
``UserPromptSubmit`` with prompt text records the SHA-256 of that prompt, as
the host layer normalises it, and when it arrived, with the turn it starts.
It is a hash, never the text, beside a transcript on the same Mac that
already holds the text; a prompt with no text leaves the last receipt as it
was. A record written before it reads as no receipt. Since ADR-029 increment
5 a question the person answered records one too, of the kind ``question``
(:need:`DEC_ADR_029_D43`): the ``PostToolUse`` of ``AskUserQuestion`` leaves
the SHA-256 of the call's id and its answers, as the host layer normalises
them, never the answers, with the write that clears ``waiting``.

``background`` is the ledger of work the host's main turn started in the
background and has not heard finish (BUG_094): a launch opens an entry
under the id Claude Code gave the task, its task-notification or, for an
agent, its hand-back closes it (BUG_164), and ``SessionEnd`` clears the lot.
The agent that carried a final teardown is such work too, whether or not
the host answered its launch as background: the ``PostToolUse`` of its
teardown call opens its entry, so its hand-back after the landing closes
that entry and is not the person's prompt (BUG_189,
:need:`DEC_ADR_042_D1`). A hand-back from any other sender the ledger does
not hold closes nothing and counts as the person's prompt. Work the host learns ended outside a turn of its
own closes its entry too and changes nothing else (BUG_166,
:need:`DEC_ADR_007_B166`): a task the main turn stopped, and a notice
absorbed into a running turn, read from the transcript. It holds at most
32 entries, oldest out.

``waiting`` is replaced by each new wait, but for the kinds the wait says it
keeps (BUG_176, :need:`DEC_ADR_007_B176`): a host adapter whose permission
notice can be the prompt for a question already recorded says it keeps
``question``, and the store then leaves that wait in place and writes
nothing. The reader does not read ``waiting`` for a host whose pid sources
disagree (:doc:`oracle.md </architecture/oracle>`, "A conflict is not read
as waiting").

``waiting.filed`` is there where the question dialog asks what the task filed with
``invariant ask`` (:need:`DEC_ADR_045_B236B`): the oracle then says that wait once, with the
question. ``closes_dialogs`` says that the window's program was started with the hook that can
close such a dialog (:need:`DEC_ADR_045_B236C`).

Every field may be ``null`` or absent. A record nobody has written means nothing
is known about that host.

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **One writer, atomic replace, no | A file is written by its own     |
| lock**                           | host's hooks, which run one at a |
|                                  | time, so this is the             |
|                                  | per-session-file argument above. |
|                                  | The other writer is a refused    |
|                                  | CLI command, which writes the    |
|                                  | record of the host bound to the  |
|                                  | refused session, and that host   |
|                                  | is the caller.                   |
+----------------------------------+----------------------------------+
| **Read-first where it fires      | ``PostToolUse`` runs after every |
| constantly**                     | tool call. It reads, and writes  |
|                                  | only when something was waiting, |
|                                  | when the call launched work into |
|                                  | the background or was an agent's |
|                                  | final teardown (BUG_189), or     |
|                                  | when it closes an entry the      |
|                                  | ledger holds (BUG_166).          |
|                                  | ``SessionStart`` writes nothing, |
|                                  | so the rule that a hook must not |
|                                  | write on every start still       |
|                                  | holds.                           |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | ``since`` and ``turn_since`` are |
|                                  | UTC wall-clock times, to the     |
|                                  | second. They are the exception   |
|                                  | to "Storing what was measured,   |
|                                  | not when", and they are scoped   |
|                                  | by where they live: under the    |
|                                  | state root, which is never       |
|                                  | committed or rendered (ADR-007   |
|                                  | D9).                             |
+----------------------------------+----------------------------------+
| **Unknown keys survive; an       | The BUG_061 contract, as for the |
| unreadable record is replaced**  | session records. The difference  |
|                                  | is that this record is derived   |
|                                  | from events, so a corrupt one is |
|                                  | overwritten by the next event    |
|                                  | instead of wedging every hook.   |
+----------------------------------+----------------------------------+
| **A write never changes a        | One guarded helper in the CLI    |
| verdict**                        | applies every write after the    |
|                                  | response is computed and         |
|                                  | swallows any failure.            |
|                                  | ``doctor``'s probe writes        |
|                                  | nothing (ADR-007 D10).           |
+----------------------------------+----------------------------------+

**Host liveness.** ``pid`` is the first process id this library stores, and a
pid is a claim that can go stale. The hook records ``CLAUDE_PID`` when Claude
Code exports it to its hooks. Without it, a pid already on the record stands,
and a host with none walks the parent chain to the first process named
``claude``. ``SessionEnd`` clears the pid and keeps it as ``last_pid`` (BUG_201,
:need:`DEC_ADR_038_D17`): it ends the conversation, and on ``/clear`` the
process goes on, so ``ended`` alone does not say the window is gone. The scan
asks ``last_pid`` for such a host and reads it gone only when that process is
not running, is not ``claude`` or started after the end. A ``SessionStart`` on
a record that says ``ended`` (a ``claude --resume``, which keeps the host id)
clears it and records the pid. The reader, which is the oracle's scan,
treats a host as alive only if the pid exists and ``ps`` still names it
``claude``. Existence is checked on every scan; the name is kept for 60 seconds
and forgotten the moment the pid is seen dead. Both run at read time, because
the pid can be reused after the host exits. A host that crashed without
``SessionEnd`` therefore stops reading as "waiting" once its process is gone. A
record with no pid has unknown liveness, which no signal reads as gone. The
scan reads the record through an ``InertStore`` and never writes it (see
:doc:`oracle.md </architecture/oracle>`).

**A second source for the pid** (IDEA_024). Claude Code keeps its own
per-process record, ``<claude home>/sessions/<pid>.json``, for every running
process. It is Claude Code's state, not this library's: the oracle reads it,
never writes it, stores nothing from it, and opens only the ``<digits>.json``
files, never the ``.key`` files beside them. A host with no attention pid takes
the record's, which is checked as above plus one more test, the record's
process start against the live process's, against a reused pid. When the two
sources name different pids the row says so and its liveness is unknown. A
missing or unexpected record format leaves this section's rules exactly as
they are, and the scan reports the source as not used (:doc:`oracle.md </architecture/oracle>`,
"Host liveness").

**Two surfaces of "blocked".** The Stop hook records the closeout's blocking
rule ids, and a gated CLI command (``pipeline advance``, ``session transition``,
``review``, ``merge``) records the rules that refused it. A clean Stop clears only
a Stop block. The oracle reports a block once the turn has ended, so a CLI
refusal must outlive the Stop of the turn it happened in. The next prompt clears
both, and a CLI transition that succeeds clears a CLI block (ADR-007 D8).
