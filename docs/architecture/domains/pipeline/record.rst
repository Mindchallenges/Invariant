A pipeline's record
===================

One session is many writers, so every read-modify-write of ``pipelines/<sid>.json``
holds the store's lock across its load and its save (BUG_107). The writers:
``start``, ``acknowledge``, ``advance``, ``record_docs_read``, ``record_agent_run``,
``record_verdicts``, ``stamp_verdict_agent``, ``record_audit``, ``record_coverage``,
``_record_test_run`` (``run_tests`` and ``run_coverage`` reach it), ``_record_build_run`` (``run_builds``, ADR-041
increment 1) and ``_record_lint_run`` (``run_lints``, increment 2). A test lists them and scans the domain for a writer it
does not list. Reads take no lock, because a write is atomic.

- **Nothing slow runs under it.** A test run, a coverage run, a gate evaluation,
  a usage reading, the ruleset pin and the design snapshot all happen before the lock is taken. It is
  held for one load, one mutation and one save, milliseconds on a normal record,
  so a hook is never queued behind somebody's suite.
- **A write that changes nothing takes no lock.** ``record_docs_read``,
  ``record_agent_run``, ``stamp_verdict_agent`` and ``record_audit`` go through
  ``_change``, which first asks a plain read. An agent already on the record is the
  usual answer on every tool call a subagent makes, and it writes nothing, waits
  for nothing and creates no lock file. Anything else is decided again from a
  read under the lock.
- **``record_verdicts`` checks the state under the lock**, so "the pipeline moved
  after the verdicts were checked" and the append are one step.
- **``advance`` evaluates outside the lock and commits only what it judged.**
  Gates can run git and read the tree, so they cannot sit under a lock every hook
  waits on. The price is that a verdict answers about the record as it stood.

.. mermaid::

   sequenceDiagram
       participant A as advance
       participant R as record
       participant G as gates
       loop at most ADVANCE_ATTEMPTS
           A->>R: read, no lock (seen)
           A->>G: edge and gates, no lock
           G-->>A: verdicts (a block refuses here)
           opt the edge leaves a design state
               A->>G: design snapshot, no lock
           end
           A->>R: take the lock, read again
           alt the record equals seen, audit aside
               A->>R: history row, design snapshot, state, save, release
           else anything changed
               A->>R: release, decide again from the top
           end
       end
       A-->>A: still moving: refuse, nothing written

Any change a gate could read sends it round, not only a change of state: a red
run landing during the evaluation is what a stale green verdict must not pass
over, and evidence landing during it survives, because the transition is applied
to the re-read record. The audit record alone is left out of the comparison,
since ``RuleContext`` removes it from what every gate reads, and it lands on a
subagent's first call, so it would otherwise cost an evaluation for nothing. A
gate is a read, and none runs a suite, so a second evaluation costs only the
time. If the state moved, the edge is decided again from the new state, so a
stale advance refuses rather than walking backwards. A record still changing
after the last attempt is refused as a ``StateError`` naming the retry; nothing is
recorded. Each pass takes as long as the gates do, several seconds here, so a
parallel agent making a new write in each of the five can cause that refusal: a
new file read is such a write, because ``docs_read`` keeps every path. Run it again
once that agent has stopped.

**When the lock cannot be had.** A command waits the store's 10 seconds, and a
hook waits ``HOOK_LOCK_SECONDS`` (2 seconds), because one tool call can reach four
writes and the host cancels a hook at ``HOOK_TIMEOUT_SECONDS`` (15 seconds). The
wait belongs to ``PipelineDomain``, and to ``SessionDomain`` for the session record
(BUG_108), which adds at most two writes to one call. ``invariant hook`` sets both
through ``Context``, across a crossing into another project too. The registry's
wait is unchanged.

+-------------------------+-----------------------+----------------------+
| Writer                  | Who calls it          | On a timeout         |
+=========================+=======================+======================+
| ``advance``, ``start``, | A command             | Exit 3 and the       |
| ``acknowledge``,        |                       | store's message; the |
| ``record_verdicts``     |                       | record is untouched; |
|                         |                       | run it again         |
+-------------------------+-----------------------+----------------------+
| ``_record_test_run``,   | ``pipeline test``,    | The same. The run    |
| ``record_coverage``     | ``pipeline coverage`` | happened and is not  |
|                         |                       | on the record, so    |
|                         |                       | the gate reads what  |
|                         |                       | it read before; run  |
|                         |                       | it again             |
+-------------------------+-----------------------+----------------------+
| ``record_docs_read``    | Hook                  | Absorbed. Fails      |
|                         |                       | closed: the docs     |
|                         |                       | gate blocks until    |
|                         |                       | the doc is read      |
|                         |                       | again                |
+-------------------------+-----------------------+----------------------+
| ``record_agent_run``    | Hook                  | Absorbed. Fails      |
|                         |                       | closed: the agent's  |
|                         |                       | next call records    |
|                         |                       | it, and a dispatch   |
|                         |                       | re-records on the    |
|                         |                       | next dispatch        |
+-------------------------+-----------------------+----------------------+
| ``stamp_verdict_agent`` | Hook                  | Absorbed. The stamp  |
|                         |                       | is lost for good,    |
|                         |                       | and it is audit      |
|                         |                       | only: no gate reads  |
|                         |                       | it                   |
+-------------------------+-----------------------+----------------------+
| ``record_audit``        | Hook                  | Absorbed. A first    |
|                         |                       | act is asked again   |
|                         |                       | on the run's next    |
|                         |                       | call, because the    |
|                         |                       | run is still unread; |
|                         |                       | a dispatch's         |
|                         |                       | requested model is   |
|                         |                       | lost. No gate reads  |
|                         |                       | it                   |
+-------------------------+-----------------------+----------------------+

The hook's answer is the same in every case. A failure to open or take the lock
is a ``StateError`` like the timeout, so the hook's existing ``except InvariantError``
absorbs it. The doctor probe's ``InertStore`` takes no lock and creates no lock file.

The gate receipt is the coverage record
---------------------------------------

(:need:`ADR-026 <DEC_ADR_026>`.) ``run_coverage`` signs the tree it runs in
before the run and after it with ``core/git.tree_signature``, the signature
ADR-021's steps use: the commit, ``git diff HEAD`` and every untracked file git
does not ignore, by content, plus what those two reads leave out (an untracked
file's executable bit, an untracked symlink's target, a submodule's or an
embedded repository's contents, a tracked file flagged ``--assume-unchanged``
or ``--skip-worktree``). A file ``.gitignore`` names is outside the tree, and
staging alone moves nothing, since no file on disk changed. Both land in
``coverage_runs.<ecosystem>.run.tree`` (``root``,
``commit``, ``before``, ``commit_after``, ``after``) in the same write as the
rest of that ecosystem's entry, or ``None`` when git cannot name the tree.

``gate_receipt`` (``invariant pipeline receipt``) is a read and takes no lock.
It matches when all five hold for every ecosystem that has a coverage run on record or
owns a touched source file (:need:`DEC_ADR_045_I3`), and names each one that does not:

.. mermaid::

   flowchart TD
       R[a coverage run on record, tree signed?] -->|no| N[NO MATCH, exit 1]
       R -->|yes| H[before == after: the tree held still for the run?]
       H -->|no| N
       H -->|yes| T[signature now == before: same commit, same digest?]
       T -->|no| N
       T -->|yes| S[the run's suite passed?]
       S -->|no| N
       S -->|yes| F[coverage.meets_floor passes now?]
       F -->|no| N
       F -->|yes| M[MATCH, exit 0: the reviewer reuses the run]

Every condition is asked even after one fails, so the answer lists them all.
The tree is the root the record names, so a reviewer standing elsewhere
compares the tree the run measured. Unlike a step's run, which counts at the
tree before it or after it, a receipt needs the two equal: coverage numbers
from a tree that changed during the run may not describe the tree it left.

A malformed field reads as empty to a writer
--------------------------------------------

A writer that adds to an evidence field reads it first, and the field may hold the
wrong shape. So ``agents_run``, ``docs_read`` (whose rows are paths, or
``{"path", "lease", "unit"}`` for a store doc, ADR-014 increment 4b),
``test_runs``, ``build_runs``, ``lint_runs``, ``verdicts``,
``guidelines_landings``, ``design_snapshots``, ``agents_run_how`` and ``acknowledged`` go through
``_evidence_list`` or ``_evidence_mapping``: anything but the right shape reads as
empty and is replaced (ADR-012 A7 increment 4). The fact the caller came to record
is what counts. A raise would lose it with the save, and a hook would still exit
0, so a gate would answer differently at the landing with nothing said in between.

- **``stamp_verdict_agent``** finds nothing to stamp in a malformed ``verdicts`` and
  leaves it as it is.
- **``record_audit``** records nothing on a malformed audit and leaves it as it is,
  since no gate waits for that record.
- **``record_coverage``** replaces one ecosystem's entry of ``coverage_runs`` whole. The pair
  a record from before holds, ``coverage`` and ``coverage_run``, is read as the entry of the
  ecosystem its run names, until that one runs again (``core/suites``).
- **``record_landed``** (ADR-040 increment 3, :need:`DEC_ADR_040_I3`) sets
  ``landed``, ``{"commit", "at"}``, whole: the commit a ``session merge``
  landed, read by the oracle's Recent reviews feed and by no gate. A pipeline
  record outlives ``session teardown`` in every records mode, since
  ``pipelines/`` is under the state root and teardown removes the worktree,
  the branch and the registry entry only.
- **Readers are another matter.** A rule that raises on a malformed field fails
  loudly through ``evaluate``. ``apply_acknowledgements`` has no such net, so it checks
  the shape itself: an ``acknowledged`` that is not a mapping acknowledges nothing,
  and the verdicts come back as they were.
