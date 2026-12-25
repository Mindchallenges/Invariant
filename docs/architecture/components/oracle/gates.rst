``oracle/gates``
================

.. comp:: ``oracle/gates``
   :id: COMP_ORACLE_GATES
   :part_of: SUB_ORACLE

   **Owns:** ``GateCache``: what each idle session's pipeline owes (idle by
   ``signals.turn_state``), evaluated by the domain over an inert store, off
   the tick, once per fingerprint, at most two at a time, with a timeout that
   keeps the last answer; ``GateReport``, the data ``recommend`` reads;
   ``evaluate_row`` takes the forbidden-model list in force from the CLI
   (``forbidden_for``), as it takes the instruction files
   (:need:`DEC_ADR_030_D4`)

   A report also says which checkpoints were asked and, for each thing that stops the work, the ways past it as
   ``core/routes`` has them (``choices``); ``declared`` answers for a checkpoint nobody can ask now, from its
   declaration alone (:need:`DEC_ADR_044_I5`)

   **Never does:** Write anything; evaluate while a turn runs; persist an
   answer; raise an alert

``OGATES`` is the gate cache (increment 5), and the one place the oracle runs
the engine's own evaluation rather than reading a record. ``OGATES --> PIPELINE`` is ``evaluate_gates_by_destination``, the call ``pipeline gates``
makes, so the oracle cannot answer differently from the command it would
recommend; ``OGATES --> SESSION`` reads the session record the rules are handed,
and ``OGATES --> STORE`` is the ``InertStore`` both domains are built on, so a
rule path that writes writes nothing. ``OGATES --> MANIFEST`` loads the session
worktree's manifest, ``OGATES --> RULES`` is the ``Evaluated`` verdicts it
summarises, and ``OGATES --> OSCAN`` reads the rows it fingerprints. ``CLI --> OGATES`` and ``OWATCH --> OGATES`` are its two callers, through the CLI's
``_oracle_gates`` seam. The dotted ``OSIG -. reads the GateReport shape of .-> OGATES`` is a type only: ``recommend`` takes the report as data and stays pure,
and nothing the cache answers reaches ``classify``, so it can never raise an
alert (ADR-007 D8, D16). ``OGATES --> GIT`` is one call,
``git.without_optional_locks()``, around the evaluation: every git read the
rules make in a worktree a host is working in runs with
``GIT_OPTIONAL_LOCKS=0``, so it cannot take ``index.lock`` there. The scope is a
context variable inside ``core/git``, so the engine's own commands, which run
in their own turn and worktree, are unchanged. The scope is one layer of
``core/git.repository_env(cwd)``, the environment every git call the engine
spawns runs with: ``os.environ`` without the variables that locate a
repository (``REPOSITORY_ENV``: git's own ``rev-parse --local-env-vars`` less
the two carrying ``git -c`` settings), so the ``cwd`` a call is given always
decides its repository, even under a git hook, ``git bisect run`` or ``git
rebase --exec``. A ``GIT_INDEX_FILE`` lying in that repository's own git
directory, the temporary index git names to a ``pre-commit`` hook for ``git
commit -a`` or ``git commit <paths>``, is kept so the store's screen reads
the index the commit is made from; any other is dropped. ``SESSION --> GIT``
and ``CLI --> GIT`` carry it for the git they spawn themselves
(:need:`DEC_ADR_007_B174`). ``PipelineDomain.relpath`` is public for this reader:
the fingerprint watches the pipeline record's write time, and must name the
file the domain writes rather than a second spelling of it.

Shipped: the gate cache
-----------------------

``oracle/gates``
~~~~~~~~~~~~~~~~

A row says a gate refused only when a refusal was actually met: ``blocked`` in
the attention sidecar (ADR-007 D8). It cannot say which gates are owed now, or
what each wants, and without that the best recommendation is "run ``pipeline gates``". ``GateCache`` supplies the detail by running
``PipelineDomain.evaluate_gates_by_destination``, the evaluation ``pipeline gates``
prints, and keeps the answer in memory.

+----------------------------------+----------------------------------------+
| Rule                             | How                                    |
+==================================+========================================+
| **Never a write**                | The domains are built on an            |
|                                  | ``InertStore`` over the row's state    |
|                                  | root. The manifest is the session      |
|                                  | worktree's own (the main checkout's if |
|                                  | the worktree has none), because the    |
|                                  | rules resolve the paths they compare   |
|                                  | against the manifest's root. The rules |
|                                  | run with ``cwd`` set to the worktree,  |
|                                  | so their git questions are asked       |
|                                  | there, and inside                      |
|                                  | ``core/git.without_optional_locks()``, |
|                                  | so every one runs with                 |
|                                  | ``GIT_OPTIONAL_LOCKS=0``: a plain      |
|                                  | ``git diff`` cannot refresh the index  |
|                                  | stat cache and take ``index.lock``     |
|                                  | under the host working there (ADR-007  |
|                                  | D16).                                  |
+----------------------------------+----------------------------------------+
| **Never while a turn runs**      | A host mid-turn is using that          |
|                                  | worktree, and its own git commands     |
|                                  | must not meet ours. Mid-turn is        |
|                                  | ``signals.turn_state``'s answer, the   |
|                                  | one the signals read ("Mid-turn"       |
|                                  | above): a host Claude Code says is     |
|                                  | busy or waiting, one waiting on a      |
|                                  | prompt, a ``running`` turn heard from  |
|                                  | within an hour, or a host whose turn   |
|                                  | ended with background work still       |
|                                  | running (``background``, BUG_094: a    |
|                                  | background reviewer may be committing  |
|                                  | there) is never evaluated. A session   |
|                                  | whose host is not mid-turn is          |
|                                  | evaluated at once when its ``turn`` is |
|                                  | ``ended``, and otherwise after 2       |
|                                  | minutes without activity: no turn      |
|                                  | known, a gone host, a record that says |
|                                  | ``idle``, or a ``running`` turn gone   |
|                                  | stale.                                 |
+----------------------------------+----------------------------------------+
| **Only when something moved**    | The fingerprint is the session's       |
|                                  | ``state`` and ``heartbeat``, the       |
|                                  | pipeline's ``state`` and transition    |
|                                  | count, and the pipeline record's       |
|                                  | ``st_mtime_ns``. Evidence is recorded  |
|                                  | without a transition, so the write     |
|                                  | time is what moves for a new test run  |
|                                  | or a doc read. The scan supplies all   |
|                                  | five (``PipelineView.transitions``,    |
|                                  | ``written_ns``), so fingerprinting     |
|                                  | costs no extra read.                   |
+----------------------------------+----------------------------------------+
| **Skipped when there is nothing  | A row that is not a session, has no    |
| to ask**                         | pipeline or a terminal one, is         |
|                                  | stranded, or whose worktree (else      |
|                                  | root) is not a directory.              |
+----------------------------------+----------------------------------------+
| **Bounded**                      | Each evaluation runs in a daemon       |
|                                  | thread, at most 2 at once across every |
|                                  | project, with a 10-second timeout. A   |
|                                  | worker that timed out keeps its slot   |
|                                  | until it really ends, so a hung        |
|                                  | ``git`` cannot multiply threads. Its   |
|                                  | answer counts when it comes, unless    |
|                                  | something newer is known by then.      |
+----------------------------------+----------------------------------------+
| **A failure keeps the last       | A timeout or an error keeps the        |
| answer**                         | previous result, flagged ``timed_out`` |
|                                  | or with ``error``, and that            |
|                                  | fingerprint is not tried again. The    |
|                                  | next change of fingerprint is.         |
+----------------------------------+----------------------------------------+
| **In memory**                    | Nothing is persisted. The watcher's    |
|                                  | cache lives across its ticks; a        |
|                                  | restarted watcher evaluates again. The |
|                                  | answer reaches the snapshot only as    |
|                                  | part of the assessed document.         |
+----------------------------------+----------------------------------------+

``refresh(snapshots, now, wait)`` starts what is owed, waits up to ``wait``
seconds and returns a ``GateReport`` per ``(state root, session id)``: the gates
not met, once each, blocking first, each with its level, the first line of
its message, its first fix and every edge out of the state that owes it, with the ways past what stops the work
(``PipelineDomain.ways_past``, asked once for each step something blocks). A
report whose fingerprint has moved since is ``stale``. The answers of sessions
that are no longer live in a scanned project are forgotten.

**It feeds the recommendation, never an alert.** ``recommend(row, signals, gates)`` takes the report as an argument, so it stays pure, and ``classify``
never sees it: the signals, and so the ledger and the notifications, are the
same with or without it. The suite checks that.

+----------------------------------+-------------------------------------------------------+
| Row                              | What the report adds                                  |
+==================================+=======================================================+
| ``gate_blocked`` (or failed      | ``detail``:                                           |
| tests on a refused row)          | ``owed: <rule> (<level>, to <edges>): <message>; …``. |
|                                  | A stale report is prefixed                            |
|                                  | ``as of <pipeline state>,``. A report with nothing    |
|                                  | owed says the refusal may already be cleared. A       |
|                                  | report with only a timeout or an error adds nothing.  |
+----------------------------------+-------------------------------------------------------+
| Any other session row with a     | ``detail``:                                           |
| step                             | ``next owed: <blocking rules> (to <first edge>)``,    |
|                                  | from a current report only.                           |
+----------------------------------+-------------------------------------------------------+
| A session row with no step       | The same hint becomes its step, an ``info`` one with  |
|                                  | no command.                                           |
+----------------------------------+-------------------------------------------------------+

**Where it is wired.**

+-----------------------------------+----------------------------------+
| Caller                            | Wait                             |
+===================================+==================================+
| ``Watcher(gates=…, gate_wait=0)`` | The loop never waits: a tick     |
|                                   | starts what is owed and reports  |
|                                   | what has finished. An evaluation |
|                                   | that finishes between ticks is   |
|                                   | the next tick's.                 |
+-----------------------------------+----------------------------------+
| ``oracle watch --once``           | Waits up to the timeout, because |
|                                   | it is a one-shot like ``list``.  |
+-----------------------------------+----------------------------------+
| ``oracle list``                   | Evaluates the eligible sessions  |
|                                   | once and waits up to the         |
|                                   | timeout.                         |
+-----------------------------------+----------------------------------+

The CLI reaches the cache through the ``_oracle_gates`` seam, as it does the scan
cache. The text output prints the detail on its own line under ``next``. The
seam also hands the cache the host's instruction files for each manifest
(``evaluate_row``'s ``instruction_files_for``), because the landing's
``guidelines.generated_current`` reads them as the default of
``guidelines.instruction_files`` and the oracle imports no host (ADR-012 D3).
Without that the cache could pass a drifted ``CLAUDE.md`` block that ``pipeline gates`` reports.

**Measured** on this repository's real state root, against a scratch
``INVARIANT_HOME``, on 2026-10-22: one live session, evaluated in 0.02 s in its
worker. Watcher ticks with the gate cache took 0.11 s cold and about 0.03 s
warm, the same as without it, and a ``watch --once`` that waited for the gates
took 0.12 s. The suite stalls an evaluation and checks that the tick still
returns in under 2 s.
