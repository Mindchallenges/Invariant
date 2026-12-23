A project's own steps
=====================

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 1; D2 to D4,
:need:`DEC_ADR_021_I1`).** A step a project declares (manifest.md, "A
project's own steps") is a rule, ``step.<name>``, and an entry gate of the
state its point names: ``pipeline.enter.<state>`` on that state of every
pipeline machine that has it, ``session.before_merge`` on ``merged``,
``session.before_teardown`` on ``torn_down``, and ``session.after_merge``,
which holds ``torn_down`` (increment 2, below). The rule is resolved from the
manifest when it is asked for (``core/rules.step_spec``), never registered,
so a process judging two projects never sees one's steps in the other.

**The lifecycle command runs the step; the rule reads the record.** The
command whose edge the point guards runs every step due there (every one not
``off``) and records each run, then asks the edge's gates. ``pipeline
gates``, ``check``, the oracle and the hooks never run a step. A run
records its command, the tree it ran in, its exit code, its outcome, the
session, the commit, a digest of the tree before and after it, its duration
and the last 20 lines of its output.

**A run counts at the tree it judged.** The tree is the session worktree,
or the main checkout for ``session.before_handoff``, and it is named by its
commit and a digest of ``git diff HEAD`` and every untracked file git does
not ignore (``core/git.tree_signature``). The rule finds the latest run
whose commit matches and whose digest, taken before the run or after it,
matches the tree now: a step may write its own output, and an edit after
the run, committed or not, leaves no matching run. The latest such run
decides:

+-------------+---------------------------------------------------------+
| Outcome     | The rule                                                |
+=============+=========================================================+
| ``pass``    | passes                                                  |
+-------------+---------------------------------------------------------+
| ``owed``    | passes, naming the debt the run recorded                |
+-------------+---------------------------------------------------------+
| ``fail``    | fails with the exit code and the output's last line;    |
|             | the fix is ``invariant step run <name>``                |
+-------------+---------------------------------------------------------+
| no run here | fails, saying the point runs it and naming the same fix |
+-------------+---------------------------------------------------------+

**Owed is a debt, never held against the work** (D4). A run that exits with
the step's ``owed_exit`` is ``owed``. A timeout, a missing command, a crash
and a tree that does not exist are ``fail``. An owed run records a debt for
the project: the step, the session, the commit and the run's last output
line. Debts outlive the session, and a later ``pass`` of the step clears
every open debt of that step (ruling 4). No transition waits on a debt:
``session status``, ``step list``, the handoff note and the oracle show
them instead.

**After the merge, a failing step holds; it never refuses** (ruling 2, D5;
increment 2, :need:`DEC_ADR_021_I2`). ``session merge`` runs the
``session.after_merge`` steps in the main checkout once the session is
``merged``, so a run's commit is the merged one. The rule judges a session
in ``merged`` or ``pushed`` at its merged commit, the tip of its branch
(which the fast-forward made the base's), and nothing else: a session that
has not merged is never held. A merged session whose branch git cannot read
(deleted by hand before teardown) is held too, fail closed (the user's ruling
of 2026-12-04, BUG_144, :need:`DEC_ADR_021_B144`): its merged commit is read
from the oldest run of the step tagged with the session, which ``session
merge`` recorded at the merge, and with no such run it is held until
``invariant step run <name> --id <session>`` records one. The newest
run at the merged commit or at a later commit containing it decides: a
``pass`` or ``owed`` releases the hold (one install of the newest build
covers every merge before it), and a ``fail`` holds it. No such run holds
too, fail closed (the parent's ruling of 2026-11-15, under ADR-001 D25): a
forced merge and a ``session transition merged`` run no step, and a session
merged before the step was declared has none, so each is held until one
``invariant step run`` passes or exits owed; nothing is exempt. The main
checkout's uncommitted digest is not read. A held session's ``session teardown`` and ``session transition
torn_down`` are refused by the gate, and ``session handoff`` judges the
same rule without running the step; ``invariant step run <name>`` runs it
again, in the main checkout.

The routes past a failing step are a deliberate re-run once it is fixed
(``invariant step run``), a forced transition where the edge takes one
(``pipeline advance --force --reason``, ``session merge --force``,
``session transition --force``), ``invariant standdown``, ``pipeline ack``
for a ``warn`` step, and re-levelling the step. Each is recorded where the
route records.

A project's own steps
---------------------

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 1; D1 to D4,
:need:`DEC_ADR_021_I1`).** ``steps`` maps a step name to a shell command the
project wants run at one lifecycle point, and each step is a rule,
``step.<name>``:

.. code:: yaml

   steps:
     lint:
       at: pipeline.enter.committed   # one point, below
       run: make lint                 # filled from vars and discover
       level: block                   # block | warn | off; block by default
       owed_exit: 75                  # the exit code that means "cannot run
                                      # now"; unset, nothing is owed
       timeout: 600                   # seconds; past it the run has failed
       summary: lint before landing   # the rule's one line

The points this build runs are before-points, where a failing ``block``
step refuses the action:

- ``pipeline.enter.<state>``: an entry gate of ``<state>`` in every pipeline
  machine that has it, run by ``pipeline advance`` in the session worktree;
- ``session.before_merge``: an entry gate of ``merged``, run by ``session
  merge`` (and ``session transition merged``) in the session worktree,
  before git runs;
- ``session.before_teardown``: an entry gate of ``torn_down``, run by
  ``session teardown`` in the worktree it is about to remove, before
  anything is removed;
- ``session.before_handoff``: run and judged by ``session handoff`` in the
  main checkout, before the note is recorded.

**Built (increment 2, :need:`DEC_ADR_021_I2`).** One after-point, where the
action has happened and cannot be refused:

- ``session.after_merge``: run by ``session merge`` in the main checkout,
  at the merged commit, once the session is ``merged``. The merge stands
  whatever it does. A failing ``block`` step holds ``teardown`` and
  ``handoff`` (an entry gate of ``torn_down``, which ``session handoff``
  judges too) until a run passes or exits owed, and ``invariant step run``
  is how it is run again; the edge into ``torn_down`` never re-runs it. A
  merge that ran none (forced, ``session transition merged``, or from before
  the step was declared) is held the same way, fail closed. A ``warn``
  step's failure is shown and holds nothing.

A forced transition runs no step, and passes its gates, recorded,
as it passes any. A step's run is judged at the tree it ran over, its commit
and everything uncommitted, so a run from before the last edit does not
count; a run whose exit is the step's ``owed_exit`` passes and records a
debt, which the next pass of the step clears ("A project's own steps' runs",
state_model.md). The command receives ``INVARIANT_STEP``,
``INVARIANT_STEP_SESSION`` and ``INVARIANT_WORKTREE``, beside the child
environment every command gets, and never ``INVARIANT_SESSION_ID``. An
after-merge step also receives ``INVARIANT_MERGED_SHA``, the main
checkout's commit when it runs: the merged one at the merge, and the newest
when ``step run`` runs it again.

The section resolves through the config levels like any other, merged by
step name. A manifest that declares no step has no ``steps`` key resolved,
no ``step.*`` rule, and machines exactly as before.
