invariant pipeline
==================

::

   invariant pipeline start [--methodology <id>] [--task <text>]
       --methodology overrides the manifest's methodology for THIS pipeline —
       a chore in a TDD project is the motivating case. The choice is recorded
       on the pipeline and every later command resolves the machine from that
       record, so neither the override nor a mid-pipeline manifest edit can
       swap a running pipeline's gate set (AUD-02/03).

       A session the queue started for an entry with a route of its own
       (DEC_ADR_045_I26C) is held to it: with no --methodology the pipeline
       runs on the entry's; with one that has no fewer checkpoints it runs on
       that, and start prints "this task's own route was <lane>"; one with
       fewer is refused (exit 1), nothing started: "Your user chose another
       route for this task, and this one leaves out 2 of its checkpoints." The
       project's own route is read from its main checkout, so a worktree that
       changed its configuration makes no route weaker: one only that worktree
       knows is refused as one with fewer checkpoints. An
       entry whose yes does not hold any more, a bug that is proven first, and
       a queue that cannot be read change nothing.

       With guidelines.ruleset configured, the ruleset is pinned the same way
       (ADR-012 D3): the record's `ruleset` holds its path and digest, read
       from the tree in hand as guidelines.ruleset_valid reads it, and start
       prints "ruleset <path> pinned at <digest>". A ruleset that does not load
       does not refuse the start (ruling DN-D): the record keeps the path, a
       null digest and the reason in `error`, start names it, and the landing
       refuses it through guidelines.ruleset_valid until it loads. The
       guidelines landing gates stay on a pipeline that pinned a ruleset even
       if the manifest key is cleared later. With no ruleset configured nothing
       is pinned and `ruleset` is null.
   invariant pipeline status [--json]
       The methodology, task, state and legal successors, and the pinned
       ruleset: "ruleset <path> @ <digest>", or the reason it could not be
       loaded at start. No line when nothing was pinned. --json is the record,
       `ruleset` included, and the evidence, each landing's guidelines record
       and `audit` included.

       One more line when the host recorded subagents (ADR-012 A7.3):
       "audit   <host>: <agent> tier <t>, asked <m>, observed <m> + <m>; ...",
       with "none" for a fact it does not hold. asked is the model requested at
       dispatch, or the one on the agent's installed model line. observed is what
       the run's own transcript showed. No gate reads any of it but whether
       host.forbidden_models holds a model (ADR-030 D4), and a pipeline older
       than the record prints no line.

       And a line when an agent ran with no model known, so the forbidden list
       could not judge it and its gate passed on the role alone (ADR-030 D3):
       "models  not checked against the forbidden list (<entries>): <agent>, ...
       ran with no model known".
   invariant pipeline advance <state> [--force]
       Validates the transition against the FSM and runs the gates. --force
       records an override with a required --reason rather than bypassing
       silently; the override is visible in status and in the session record.
       An advance that succeeds into the landing state, with guidelines gates
       on the edge, appends what they decided to
       evidence["guidelines_landings"] (ADR-012 DN-7, A4 increment 6): each
       guidelines.* gate's outcome and level, its ruleset digest, the findings
       and standings, and each grant spent or held, copied from this advance's
       verdicts. A forced landing records the same, with `forced: true`; a
       refused advance records nothing. It prints nothing new.
       Built (ADR-021 increment 1): the project's `pipeline.enter.<state>`
       steps run first, in the session worktree, and are recorded; their
       `step.<name>` gates then read the runs. A forced advance runs none.
       Built (ADR-032 increment 3, DEC_ADR_032_I3): an advance out of a
       design-role state into a build state records the design snapshot in
       evidence["design_snapshots"] and prints it after the gates:
         "design snapshot  <n> design document(s) changed: <path>, ..."
       or, with none changed,
         "design snapshot  no design document differs from the merge base"
         "  a structural change will fail docs.ahead_of_code at review: write
          the doc now"
       or why it could not be read. --json carries it as `design_snapshot`.
       docs.ahead_of_code judges it on entering the review state.
       Built (ADR-044, DEC_ADR_044_I1, DEC_ADR_044_I2): an advance a gate
       refuses prints, after the gates, a block for each rule and each check that stops it: what
       was found, what follows if the work lands without a fix, and each way it
       can be settled with what it reaches, costs and records, who may take it
       and the line to type; last, the ways that are not open, each with why.
       Rules whose ways read the same share one block. --json gives each such
       gate `choices`: a list of {case, follows, offers, withheld}. Functions,
       "The ways past a block", says how it is worked out.
   invariant pipeline gates [--state <id>]
       List the gates for a state and their current verdicts, without advancing.
       A step's gate is read, never run: before the advance that runs it, it
       reads "no run ... over this tree".
       A gate that would stop the step says, in one line under it,
       which command shows how it can be settled: invariant check <gate>.
   invariant pipeline ack <gate> --reason <why>
       Lets a gate that only warns report as skipped, with the reason, until this
       pipeline ends. A gate that stops the work is refused: the refusal is the
       block above, or says that nothing stops it now.
   invariant pipeline build [--ecosystem <eco>] [--json]
       Built (ADR-041 D1, increment 1, DEC_ADR_041_I1). Runs each armed
       build, one after another, in the session's tree, and records each in
       evidence["build_runs"]: {ecosystem, command, passed, exit_code,
       timed_out, hazards, note, tree}. A build is armed for a declared
       ecosystem when its commands.build (commands.<eco>.build for a further
       one) is set at the repository, store or user level; an adapter
       default arms nothing. --ecosystem runs that one alone, refused (exit
       2, nothing run) when the project does not declare it or it is not
       armed. Each run is bounded by methodology.gates.build_timeout: past
       it the process group is killed and the run recorded red with
       timed_out true. One line per run:
         "passed  python  uv build"
         "FAILED  python  make  (exit 2)"   with "  note: <its last line>"
         "TIMED OUT  python  make"           with the note naming the bound
       and "  hazards: <ids>" where the output matched one or the adapter's
       reading of the resolved command found one (ADR-041 D6,
       DEC_ADR_041_I6), whose notes join the run's note. With nothing
       armed it runs and records nothing and says why, naming each declared
       ecosystem's command and where it comes from, exit 0. Exits 1 when a
       build it recorded is red. build.passes reads the runs at the landing.
       Its handler is the pipeline plug-in's (cli/commands/pipeline), the
       rest of the group stays in cli/main.py (ADR-041 D11).
   invariant pipeline lint [--ecosystem <eco>] [--json]
       Built (ADR-041 D5, increment 2, DEC_ADR_041_I2). Runs each armed
       lint, one after another, in the session's tree, and records each in
       evidence["lint_runs"]: {ecosystem, command, exit_code, findings,
       tree, note, hazards}; hazards are what the adapter's reading of the
       resolved command found (DEC_ADR_041_I6), which lint.clean fails as
       build.passes does. A lint is armed for a declared ecosystem when its
       commands.lint (commands.<eco>.lint for a further one) is set at the
       repository, store or user level; an adapter default arms nothing.
       --ecosystem runs that one alone, refused (exit 2, nothing run) when
       the project does not declare it or it is not armed. No timeout.
       findings are what the ecosystem's adapter read from the output
       (lint_findings), each {path, line, code, message} with a
       project-relative path, or null where they could not be read. One
       line per run, then what was read:
         "passed  python  uv run ruff check ."
         "FAILED  python  uv run ruff check .  (exit 1)"
         "  findings: 63 read; lint.clean fails on those in files the change touches"
         "  findings: not read by path and line; lint.clean reads the exit status"
       and "  note: <its last line>" for a run that exited non-zero or
       could not start. With nothing armed it runs and records nothing and
       says why, exit 0. Exits 1 when a lint it recorded exited non-zero or
       could not start, as the tool did; lint.clean, at the landing, fails
       only on the findings in files the change touches. Its handler is the
       pipeline plug-in's, beside build's (ADR-041 D11).
   invariant pipeline run -- <command>
       Built (ADR-046 D18, increment 5, DEC_ADR_046_I5). Waits for the turn
       all heavy runs of this machine share, runs the command as it is, in
       the directory it was called in, and hands its output through and its
       exit code back (128 and the signal's number where one ended it, 127
       where it could not be found, 126 where it could not be started). The
       words behind `--` are the command: no shell reads them, so a line
       with `&&` in it is `-- sh -c '<line>'`, and a variable stands behind
       `--` too, with `env`. It records nothing and needs no pipeline, no
       session and no managed project. In a managed project under a sweep
       cadence it asks sweep.no_full_run first, as `pipeline test` does,
       about every program the command runs, those inside `sh -c '<line>'`
       included. No command given is refused (exit 2).

**The turn** (:need:`DEC_ADR_046_D18`). ``pipeline test``, ``coverage``, ``build`` and ``run`` wait while
another heavy run is going, of this project or another, and say on stderr for what and how long:

.. code-block:: text

   waits for the tests of Numbers without doubles, 40 seconds so far

After 9 minutes they end with "not run, another heavy run is going ...; run it again" and exit 75,
having recorded nothing. With too little free space on this machine they wait before that, and end after the same 9 minutes with
"not run: only 14 GB are free on this machine ..." and exit 75 (:need:`DEC_ADR_051_D8`). ``pipeline build`` keeps the builds it had recorded before. Where the lock
cannot be made they say so and run at once. ``pipeline lint`` never waits.
:doc:`/architecture/functions/heavy-runs` tells it whole.

``pipeline gates`` is deliberately separate from ``advance``. Asking "what is owed
here" must not have the side effect of moving.

.. comp:: The pipeline commands
   :id: COMP_CMD_PIPELINE
   :part_of: COMP_CLI_MAIN

   The command group for starting, advancing and recording a pipeline: its test,
   coverage, build and lint runs and its gates, and for a run that only takes its
   turn; each command's contract is in this section. ``pipeline build``'s,
   ``pipeline lint``'s and ``pipeline run``'s handlers are the
   ``pipeline`` plug-in's (``COMP_CLI_PIPELINE``, ADR-041 D11); the rest of the
   group is in ``cli/main.py`` until it moves (IDEA_072).
