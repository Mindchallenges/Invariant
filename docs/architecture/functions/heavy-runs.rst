Heavy runs take turns
=====================

Tests, coverage and builds use every core. Two at once make both slow, and several make tests fail
that are right. So one heavy run goes at a time on the whole machine, for all projects, in a batch
or not (:need:`DEC_ADR_046_D18`, :need:`DEC_ADR_046_I5`).

.. mermaid::

   flowchart TD
       TYPED["An agent types the project's own test, coverage or build command"]
       NO["Refused, with the two ways named"]
       WAY["pipeline test, coverage, build: a run on record<br/>pipeline run -- command: any other run<br/>sweep run: suite by suite"]
       INSIDE{"Started by the run that has the turn now?"}
       CAN{"Can the lock file be used?"}
       SPACE{"Are 20 GB free on this machine?"}
       NOROOM["Waits for space, and says how much is free"]
       FREE{"Is the turn free?"}
       WAITS["Waits, and says for what and how long so far"]
       LONG{"9 minutes in all? (a sweep: for space alone)"}
       END["Ends: not run, and why. Nothing is recorded"]
       RUNS["Runs, with a watcher beside it"]
       GO["Runs"]
       OVER["The command has ended: the turn is free, whatever it left running"]
       KILLED["The holder was killed: the watcher ends the run, then the turn is free"]
       TYPED --> NO --> WAY --> INSIDE
       INSIDE -- yes --> GO
       INSIDE -- no --> SPACE
       SPACE -- "yes, or not known" --> CAN
       SPACE -- no --> NOROOM --> LONG
       CAN -- "no: said in one line" --> GO
       CAN -- yes --> FREE
       FREE -- yes --> RUNS
       FREE -- no --> WAITS --> LONG
       LONG -- yes --> END
       LONG -- no --> SPACE
       RUNS --> OVER
       RUNS --> KILLED

- **What takes the turn:** ``pipeline test``, ``pipeline coverage`` with the reading of its report,
  each build of ``pipeline build``, every run of a sweep, one by one, and ``pipeline run``.
- **What does not:** a lint, a documents build, a project's own steps, and one test file started
  without the project's parallel options.
- **The tree is signed after the wait,** right before the run, so a change made while waiting is
  part of what was tested. A build's time limit starts with the build, not with the wait.
- **Space comes before the turn** (:need:`DEC_ADR_051_D8`). Under 20 GB free (``storage.runs_from``) a run waits before it
  stands in the turn, so it keeps nobody waiting, and looks once more when it has the turn. It says how much is free and how much is needed:

  .. code-block:: text

     waits for space: 14 GB are free on this machine, and a test run or a build begins at 20; 30 seconds so far

  The nine minutes are for both waits together, and a sweep waits that long for space too. A space that cannot be read holds nothing.
- **Who comes next is not promised.** Everyone who waits looks twice a second.
- **Who waits is seen** in the command itself, in ``session status`` for that session, and in
  ``oracle chain status`` for the machine:

  .. code-block:: text

     heavy runs: the tests of Numbers without doubles, 2 minutes so far
       waits: the build of Parts on queue entries, 40 seconds so far

- **A waiter that is killed** leaves a file nobody holds. It is not counted.
- **The refusal** is ``session.heavy_run_in_turn``, at every shell call of an agent in a managed
  project. It reads the text of the call and nothing else; :doc:`/architecture/components/core/heavycommands`
  says what counts.
- **``pipeline run`` is no way round** ``sweep.no_full_run``. Before it waits it asks that rule about
  every program its command runs: behind ``env`` and the like, inside ``sh -c``, and each one of a
  line of several.
- **A project whose tests call invariant** is inside the run that tests it, so those calls neither
  wait nor write. If its tests give invariant a home folder of their own (``INVARIANT_HOME``), they
  have a turn of their own there.
- **Limits.** What a run hands to a service of the system, a simulator for example, is not in its
  group, and is not ended with it. A run typed by hand in a terminal passes the check.

The parts: :doc:`/architecture/components/core/heavyturn`, :doc:`/architecture/components/core/space`,
:doc:`/architecture/components/domains/heavyrun`,
:doc:`/architecture/components/core/heavycommands`.
