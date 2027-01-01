A finished session starts its successor
=======================================

A session that has landed starts the next one itself, from the queue, and
closes its own window only once that one runs (:ref:`ADR-038 rulings 2 to 7
<adr-038-ruling-2>`, :need:`DEC_ADR_038_D1` to :need:`DEC_ADR_038_D6`, as
built: :need:`DEC_ADR_038_I1`). The hand-over records its start in the same
ledger, under the same lock, so one at a time holds; since increment 2 the
step starts nothing but the next work of a chain left idle (ADR-038 ruling
16, "An idle chain" below).

+-----------------------------+---------------------------------------+---------------------------+
| Module                      | Owns                                  | Never does                |
+=============================+=======================================+===========================+
| ``cli/session_next``        | ``HandOver`` (the Command and its     | Decide what runs next;    |
|                             | steps), ``HandOverOrder``,            | end a window before its   |
|                             | ``HandOverHands``,                    | successor is bound; queue |
|                             | ``CliHandOverHands``; the detached    | a triage or a retry       |
|                             | run (``main``)                        |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``oracle/chain``            | ``successor``: the continuation, else | Read a store or a clock   |
|                             | the first runnable entry, and what    |                           |
|                             | withholds it                          |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``oracle/chainstep``        | ``settled_inputs``: the inputs over   | Launch the successor;     |
|                             | the queue as this session's own       | import ``hosts/``         |
|                             | start, settled, leaves it, writing    |                           |
|                             | nothing (D15); ``session_start``,     |                           |
|                             | ``session_launched``,                 |                           |
|                             | ``session_bound``,                    |                           |
|                             | ``session_failed`` under              |                           |
|                             | ``locks/chain.lock``                  |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``domains/queue``           | ``add_continuation``, ``begin``,      | Read the ledger           |
|                             | ``mark``; ``prune_triage``            |                           |
+-----------------------------+---------------------------------------+---------------------------+
| ``cli/host_close``          | ``LandingCloser.schedule`` starting   | Launch anything           |
|                             | the hand-over                         |                           |
|                             | (``DetachedCloser.hand_over``);       |                           |
|                             | ``end_landed_window``                 |                           |
+-----------------------------+---------------------------------------+---------------------------+
| CLI (``session next``,      | the order (pid through the landing    | Decide anything           |
| ``session teardown``)       | closer, the prompt stamp), the        | ``successor`` decides     |
|                             | detached start, ``--wait``,           |                           |
|                             | ``--dry-run``; ``_hand_over_hands``   |                           |
+-----------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant T as session teardown, or session next
       participant N as HandOver (cli/session_next, detached)
       participant C as oracle/chain.successor
       participant L as chainstep (oracle/chain.json, locks/chain.lock)
       participant Q as domains/queue
       participant W as start-session's launch
       participant P as the host's per-process records
       participant K as cli/host_close
       T->>N: HandOverOrder (root, session, pid, host, prompts, end, final)
       N->>L: settled_inputs: the ledger, then the queue, read, then this session's own start settled on them in memory, nothing written (D15)
       N->>C: successor(queue, ready, settings, pause, usage hold, caps, hours, continuation?)
       Note over N: withheld or nothing runnable: one notice, one line for this window, typed where it may be, it stays (rulings 7, 9)
       N->>Q: a continuation: add_continuation at the head (resumes), on the session's model, its own signing request waited for where the line asks one (ADR-037 D25), declined, on the default model (D32)
       N->>L: session_start: this session's own start followed to its end, then the successor reserved (by session)
       L->>Q: begin: the entry started
       N->>W: launch with the entry (its model verified, the model guard, the successor watch)
       N->>L: session_launched (name, pid)
       loop every 5 s, up to oracle.chain.bind_wait
           N->>P: the successor's pid names a host session
           N->>N: a live invariant session bound to it (the resumed one, for a continuation)
       end
       Note over N,W: not bound, or the launch raised: close that window, launch once more
       Note over N,W: not bound and busy (ADR-042 D9): told to bind where a line may be typed, else the user is told, waited for once more, then left running, its entry failed "unbound, needs attention"
       Note over N,Q: a second failure: the entry failed, one notice, a line for this window, it stays (ruling 4)
       N->>L: session_bound, and in Q the entry started with the session (a continuation's done)
       N->>K: end_landed_window: the prompt stamp, the same claude, end_then_close_tab, forced after oracle.chain.kill_after (ADR-042 D2)
       Note over N: the person typed since the landing: a line asks this window to close instead (ruling 10)

**A line for a window** goes only into an empty input line that was seen, and never into a
Terminal window (:need:`DEC_ADR_038_B198`). Wherever this page has a line typed, a window that
may show a dialog, or holds a draft, gets none. The notice carries the same words to the user,
and what the hand-over said keeps why nothing was typed.

**The order** (:need:`DEC_ADR_038_D1`). A final ``session teardown`` (plan
complete) starts it detached for the window that ran it, the pid the host
kind's landing closer names (Claude Code: ``CLAUDE_PID``, accepted only for
the landing's own host); with none, nothing starts and the line names
``invariant session next``. ``invariant session next`` starts it detached
too, and returns; ``--wait`` runs it in place, ``--keep-open`` keeps this
window, ``--dry-run`` prints the choice and changes nothing. The order says
whether the window ends once the successor is bound: under
``oracle.chain.end_window`` ``chained``, only a window whose session a queue
entry names (D6); ``all``, every one; ``off`` and ``--keep-open``, none. A
window kept this way still launches its successor.

**What it launches** (:need:`DEC_ADR_038_D4`, :need:`DEC_ADR_038_D5`). A
session still live with deliverables open hands over to its own
continuation: an entry at the head (``ref`` its name, ``resumes`` its id)
whose prompt runs ``invariant session resume`` and carries on the plan in
the same worktree. A landed session hands over to the first runnable entry,
chosen as ``oracle next`` chooses one (queued, not waiting, not a proposal,
the mirror's entries under ``oracle.chain.backlog``), reproduce-first for a
filed bug. The queue it chooses over is the one its own entry, settled,
leaves (BUG_196, :need:`DEC_ADR_038_D15`): ``ChainStep.settled_inputs``
follows the finished session's start to its end in memory, by the rules the
claim then applies, so an entry waiting only on the finished one is
runnable, and one whose wait a partial or failed landing broke is skipped
and said. ``--dry-run`` chooses from the same answer; a hand-over that
starts nothing writes nothing, and the step's next tick settles the entry. A
live session with no deliverable open is refused (exit 2): it
lands first. Withheld: the user's pause, the weekly-usage hold
(``chain.weekly_usage_max``, ``oracle chain greenlight``), a setting of the user's own
that was loosened with nobody's word (:need:`DEC_ADR_045_I17`) or a file of these settings that
cannot be read, too little free space (``storage.starts_from``, :need:`DEC_ADR_051_D8`; not for a session's
own continuation, which is no new task), and, only where set,
``oracle.chain.daily_cap``, ``chain.machine_cap`` and a closed
``oracle.chain.hours`` window. Any of them, or nothing runnable, keeps the
window open with one notice and one line for it, and records the
landing's outcome ``withheld``. Since :ref:`ruling 14 <adr-038-ruling-14>`
(:need:`DEC_ADR_038_D11` to :need:`DEC_ADR_038_D14`) the choice is
``chain.walk``'s: an entry held by a loop above the would-be start makes the
verdict ``held``, withheld the same way, its line naming the loop and the
wait to drop; a wait only lower entries can meet starts its dependency out
of rank; every entry skipped above the one started is said in the verdict's
reasons (so in ``--dry-run``) and at the end of the successor's first prompt.

**On the entry's model** (ADR-037 increment 7, :need:`DEC_ADR_037_D25`,
:need:`DEC_ADR_037_D26`). The launch passes the candidate's entry to the
start, and the CLI launches the window on that entry's ``model``: below the
user's minimum model as it stands, at or above it only when the entry's
signed record verifies for it (``QueueDomain.launch_model``), else on the
project's own with a notice: the task by its title, that it works as the
project has it, and why in plain words. A tap on it opens the project's line;
the ids are in the terminal and the log. The entry's route goes the same way
(:need:`DEC_ADR_045_I26C`): where its yes holds, the launch names it in the first
prompt; where it does not, the task takes the project's own, and the notice says so: one notice for all
that does not hold, headed "Route", "Model and effort" or "Route, model and effort", with a sentence for each
reason. A route the project no longer has is kept by a retry and a continuation, and said there too. The oracle carries the entry's id
and never a model. A continuation takes the model of the entry that started
or last continued the session; at or above the line, ``add_continuation``
files its own signing request in the claim and waits
(``signing.wait_minutes``); not signed in the wait, the claim is refused and
the hand-over withheld, the notice and the window's line naming the request:
sign it on the oracle page, then run ``invariant session next`` again.
Declined on the page (ADR-037 ruling 31, :need:`DEC_ADR_037_D32`), the
continuation is queued on the project's own model and effort, its reason
saying so, the user is told through the notifier, and the hand-over goes ahead.
The entry's ``effort`` goes the same way, beside the model (:need:`DEC_ADR_045_I18B`): the launch has both or
neither, a continuation keeps it, and no effort files a request by itself. An entry that carries a signature is held
to it below the line too, and an effort the host does not know counts as one that does not hold: the window opens on
the project's own model and effort. The reason is said once for each window that is opened, so a second try says it again.

**Running** (:need:`DEC_ADR_038_D2`). The window appearing is not enough:
the successor is running once its pid names a host session in the host's
per-process records and a live invariant session in the project is bound to
it, other than the finished one (for a continuation, the resumed session's
host is the new window's). It is polled every 5 s for
``oracle.chain.bind_wait`` seconds (600); a successor process gone ends the
wait early.

**One retry** (:need:`DEC_ADR_038_D3`). A launch that raises, or a
successor not bound in the wait, has its window ended (``end_then_close_tab``)
and is launched once more, unless its window is busy (ADR-042 increment 2,
:need:`DEC_ADR_042_D9`): a window whose host has recorded a prompt, a turn,
a wait or background work is never ended; a line for it says its
session is not bound and that ``invariant session resume <name>`` binds it, the notice
says whether it was told or what to run there by hand,
the hand-over waits once more, and, still unbound, the entry is marked
``failed`` with the reason "unbound, needs attention", the user notified,
the window left running and the finished one kept (``unbound``). An entry
that failed is followed by the next runnable one, chosen again, up to
``oracle.chain.failover`` further entries (1); spent, or with nothing else
runnable, one notice and the line in the finished window say that the
project's chain is idle and that the oracle page's Chain screen, or
``invariant oracle chain start <project>``, starts it (ADR-042 increment 3,
:need:`DEC_ADR_042_D10`). A second failure marks the entry ``failed`` with
the reason (``QueueDomain.mark``) and sends one notice; the finished window has the
reason as its line and stays (outcome ``unbound``). Nothing is queued.

**The end** (:need:`DEC_ADR_038_D6`). Once bound, the entry is marked
``started`` with the bound session (a continuation's entry ``done``), and the
finished window ends the way the landing closer ended it: the prompt count
against the landing's stamp, the same ``claude`` (pid, start, tty), then
``end_then_close_tab``, the launched tab closing itself (ADR-031 D16). A
prompt above the stamp means the person typed: a line for the window
names the running successor and asks it to close with ``invariant oracle
close-host`` on the person's yes (outcome ``asked``, ruling 10). The outcome
is written on the landing record for a final landing; the chain step keeps a
window ``withheld``, ``unbound`` or ``asked`` and lets it hold nothing. Since
ADR-042 increment 1 (:need:`DEC_ADR_042_D2`) the end is forced once every
guard holds: a ``claude`` still running ``oracle.chain.kill_after`` seconds
(10) after its SIGTERM gets SIGKILL, to that one pid; and the hand-back of
the agent that carried the teardown is not a prompt above the stamp, since
the attention ledger holds that agent (:need:`DEC_ADR_042_D1`).

**The ledger.** ``ChainStep.session_start`` runs under ``locks/chain.lock``:
the finished session's own chained start, found on ``current`` by its
session, is followed to its end by the tick's own rules first (done,
partial, failed or yielded, the reproduce-first verdict routed), so its entry
is marked as the step would have marked it, and as the choice took it to be
(``settled_inputs``, above); another start in the project
withholds the hand-over. The successor is reserved as the step reserves one,
its start recorded with ``by: session``; a continuation renews the window of
the start it continues and adds a ``starts`` row. ``session_launched``,
``session_bound`` and ``session_failed`` record the rest. Since increment 2
the step follows that start without a timer of its own: the hand-over owns
the bind, and a start no launcher owns is let go.

**In a batch** (:need:`DEC_ADR_046_D7`, :doc:`side-by-side`). The choice is ``oracle/batchstep``'s, made once more in the
claim, under the lock. With nothing to start while other tasks of the batch run, or when the step was quicker, the session
settles its own entry and ends this window; a window the person typed in stays open. The last session of the batch ends the
batch in the write that settles it, and hands over as above. Where the successor did not come up, no further entry is
tried: this window stays open and says so, and the oracle fills the place.

**The seams** are ``CliHandOverHands``'s, built by ``_hand_over_hands``: the
launch is ``_start_prepare`` and ``_start_launch`` (``_handoff_launcher``,
``_handoff_successor``), the per-process records ``_hand_over_probe``, the
window's end ``_oracle_host_seams``, the typer ``_chain_typer``, the
notifier ``_oracle_notifier``; the detached start goes through
``_handoff_closer``. The suite replaces each, so no test opens, types into or
ends a window.
