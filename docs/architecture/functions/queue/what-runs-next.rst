What runs next
==============

``invariant oracle next <project> [--json]`` prints what the oracle would
start next in one registered project, and why. It starts nothing; the
watcher's chain step acts on the same verdict ("The chain step" below), and
``invariant oracle chain start`` starts it by hand. The rules are
:need:`DEC_ADR_027_D3` and :need:`DEC_ADR_027_D12`, with increment 2's caps,
resume and proposals (:need:`DEC_ADR_027_D16`, :need:`DEC_ADR_027_D17`,
:need:`DEC_ADR_027_D20`).

+------------------+-------------------------------------+---------------------------+
| Module           | Owns                                | Never does                |
+==================+=====================================+===========================+
| ``chain``        | ``decide`` (pure), ``rank``,        | Read a store or a clock;  |
|                  | ``in_hours``, ``ChainSettings``;    | start anything; import    |
|                  | ``ready_items`` and                 | ``hosts/``                |
|                  | ``live_sessions``, the inputs read  |                           |
+------------------+-------------------------------------+---------------------------+
| ``core/queue``   | The record the oracle reads         | Know what runs next       |
|                  | (``read_queue``, ``queue_path``)    |                           |
+------------------+-------------------------------------+---------------------------+
| CLI              | ``cmd_oracle_next``: the index      | Decide anything ``decide``|
|                  | match, one scan of the project, the | decides                   |
|                  | reads, the verdict printed          |                           |
+------------------+-------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Cmd as oracle next
       participant Index as oracle/index
       participant Scan as oracle/scan
       participant Ledger as oracle/chainstep
       participant Chain as oracle/chain
       Cmd->>Index: match(project): key, root or name
       Note over Cmd: not registered, or no manifest at its root: refused (exit 2)
       Cmd->>Chain: read_inputs(root): the queue (core/queue), the ready items (domains/workitem), oracle.chain
       Cmd->>Scan: scan_all(select=key), assess: live sessions (with their latest report), windows
       Cmd->>Ledger: limits(home, key): the pause, the last resume, the day's starts, the live chains
       Cmd->>Chain: decide(queue, ready, oracle.chain, live, windows, now, pause, resume, caps)
       Chain-->>Cmd: start (auto or propose), wait, paused or idle, and the reasons
       Note over Cmd: printed; nothing is launched

**The order.** A pause first: the chain ledger's, then a live session whose
latest report is ``blocked`` or ``needs-user`` and was made after the last
resume. Then the candidate: the queue's first ``queued`` entry of no
``propose`` mode, else the backlog's first ready item no entry names (in any
state, :need:`DEC_ADR_027_D18`), no live entry serves
(:need:`DEC_ADR_027_D48`) and the user did not dismiss (:need:`DEC_ADR_045_B287`), ranked by priority, tier and natural id (:ref:`the rank <queue-rank>`);
queued entries of ``propose`` mode ride the verdict as ``proposals``. An
entry the backlog mirror wrote (``added_by: backlog``, increment 5) takes
``oracle.chain.backlog``'s mode, not ``oracle.chain.queue``'s: under
``propose`` the first one rides ``proposals`` and under ``off`` they are
passed over, and the hand-queued work behind them runs
(:need:`DEC_ADR_027_D49`). A candidate naming a bug not yet reproduced
starts reproduce-first (:need:`DEC_ADR_027_D50`). A setting of ``off`` for a
hand-queued head is ``idle``, and that head never falls through to the
backlog. Then one at a time: any live session, or any live
Claude window the scan knows of (``startsession.open_windows``) other than a
kept one (the ledger's ``kept``, passed over by host, :need:`DEC_ADR_031_D7`),
is ``wait``, naming the candidate it holds back; a session that reported ``done`` waits for
its teardown. Then the caps, which hold an ``auto`` start as a ``wait`` naming
the ``limit``: the day's chained starts against ``oracle.chain.daily_cap``,
the machine's live chains against ``chain.machine_cap``. Last,
``oracle.chain.hours``: outside it an ``auto`` start is a ``wait`` naming
``hours``, never a proposal (:need:`DEC_ADR_027_D78`).

+-------------+---------------------------------------------------------------+
| Verdict     | When                                                          |
+=============+===============================================================+
| ``start``   | a candidate, its setting ``auto`` or ``propose``, nothing     |
|             | live in the project                                           |
+-------------+---------------------------------------------------------------+
| ``wait``    | a candidate, and a live session, a window, a cap or a closed  |
|             | ``oracle.chain.hours`` window holds it                        |
+-------------+---------------------------------------------------------------+
| ``paused``  | the ledger's pause, or a live session's stop report           |
+-------------+---------------------------------------------------------------+
| ``idle``    | nothing queued and nothing ready, or the candidate's setting  |
|             | is ``off``                                                    |
+-------------+---------------------------------------------------------------+

**What it reads.** Everything read-only: the queue from the main checkout (or
the store, D10), the backlog through ``domains/workitem`` with each type's
``ready`` states (the shipped machines mark ``proposed`` and ``accepted``
ideas and ``reproduced`` bugs) and ``reproduce`` states with the residue each
item owes (the shipped bug machine's ``filed``, increment 5),
``oracle.chain`` from the project's manifest,
and one scan of the project through ``_oracle_cache``, which the suite
replaces, so no test reads a process table. The scan's session row carries
the session's latest ``session report`` as ``report`` (:need:`DEC_ADR_027_D11`).
The chain ledger is read without its lock (``chainstep.limits``), and one
that cannot be read is reported as a pause, as the step treats it.
