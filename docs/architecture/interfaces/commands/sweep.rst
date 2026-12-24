invariant sweep
===============

The whole suite on a cadence (IDEA_032, ADR-010 D4, D9). A scheduler, CI or a
person runs it; the engine judges the evidence it leaves, not what started it.

::

   invariant sweep run [--dry-run]
       Refused before anything runs outside the main checkout, on a detached
       HEAD, or with a tracked change (untracked files do not count), with
       items.backend 'none', or with a coverage_baseline that cannot be read.
       One run of commands.coverage when coverage.meets_floor is scheduled,
       else commands.test, through the seam `pipeline coverage` uses: a run
       that executed nothing, or measured no rows, records and files nothing.
       Failing tests are read through the adapter's failing_test_ids. Against
       the last COMMITTED record on this branch (read from git, never the
       working tree): each new red is re-run alone through commands.test_one,
       its selector built by the adapter's selector_for from the template (a
       red it builds none for is kept and noted "could not be re-run alone"),
       red again files test:<id>, green alone files flaky:<id>, and more than
       20 new reds files one suite:red instead; a held file under the floor
       that was not under it last time files floor:<path>, judged by the
       floor's own non_source, coverage_exclude and baseline policy. Each is a
       bug carrying sweep_key and sweep_range (<last head>..<this head>, both
       the first 12 hex digits, as every hash the sweep writes is), and a
       key an OPEN item holds (fixed and verified count) is reported as still
       broken instead, a fixed one flagged as a regression. Recovered keys are
       reported, never closed. The first sweep on a branch is a baseline and
       files nothing. Then the record is written to paths.sweeps, scanned with
       the project's privacy patterns together with the commit message and the
       filed items, and committed with `git commit --only` over exactly those
       paths. Never pushed. No full commit hash is written anywhere, so the
       opt-in device_ids pattern passes the sweep's own output (BUG_090). A
       privacy finding or a failed commit leaves them in the working tree and
       exits 1, each finding named by its project-relative path. A lock under
       the state root refuses a
       second concurrent sweep (exit 3).

       Each run it makes waits for the turn all heavy runs of this machine
       share, as long as it takes, and gives it back when it is over
       (ADR-046 D18), so a sweep and other projects' runs come one after
       the other. What it waits for is said on stderr.
       After the primary's suite each further declared ecosystem's runs the
       same way, with its own command, adapter and result folder
       (DEC_ADR_045_I3). It is compared with the last sweep that ran that
       suite, so its first run files nothing; its reds are filed like the
       primary's, one whose tests have no names as suite:red:<ecosystem>, and
       the cap of 20 counts each ecosystem by itself. One that could not be
       started (no command, or its tools are not installed) is recorded as
       not run, with the reason, files nothing and costs the primary nothing.

       Where the guidelines ruleset's plugins map names a plug-in, the
       removal matrix runs after the suite (ADR-033 D16, D19,
       DEC_ADR_033_I4): every plug-in's absent and locked (locked skipped
       for an essential one) and, for each plug-in another requires, its
       resolved (DEC_ADR_033_D28; none for an essential one), empty, every
       declared build profile and the
       implied all and none, each alone through commands.test_one with the
       removal selector filled, as `pipeline test --selector` spawns it. The
       record's removal field holds each run's key, mode, plug-in, profile,
       filled selector and outcome (pass, fail, or unfilled where no
       selector names it); a red run files removal:<key> like a red test,
       unless the last sweep recorded no matrix, when it is reported only
       ("red, no previous matrix"). One line counts the matrix's runs, passed,
       red and unfilled. A ruleset that does not load, a paused block or a
       commands.test_one that cannot be formed leaves removal null with a
       note.

       Where the manifest declares targets (ADR-041 D3, D4,
       DEC_ADR_041_I3), each target's build and then its integration leg
       runs after the removal matrix, each alone, bounded by the target's
       timeout. The record's builds field holds one entry per declared leg:
       target, leg, ecosystem, outcome (pass, fail, owed, or unfilled for an
       integration leg skipped after a red or owed build) and the failing
       test identities of a red integration leg. A red leg files
       build:<target> or integration:<target> like a red test, unless the
       last sweep recorded no builds, when it is reported only ("red, no
       previous matrix"). One line counts the legs by outcome, and every
       owed leg is named on its own line ("owed  build:<target>") on every
       sweep that records it; an owed leg files nothing. No leg is re-run.
       Each run's resolved command is read by its adapter (ADR-041 D6,
       DEC_ADR_041_I6): a hazard there fails a leg, and a re-run or a
       removal run carrying a hazard is not read as green; a leg whose
       template carries its target's device is not asked whether one is
       named. What the reading notes is printed as a note,
       "  note: target <t>'s <leg> leg: cannot tell whether a device is
       named" for a script runner, and kept nowhere.

       --dry-run runs and diffs, and writes no record, files nothing and
       commits nothing; it says what it would file.

   invariant sweep status [--branch <b>]
       The last sweep on the branch, its age in days, and the cadence and grace
       it is held to. With a cadence it ends with the `sweep.fresh` verdict for
       that branch, rendered as every gate renders it (`fresh` in --json), so
       `status` and the gates cannot disagree about whether the sweep is stale.

   invariant sweep show [<seq> | <record file name> | <head prefix>] [--branch <b>]
       One record, the latest by default. A head is matched by prefix either
       way, at least 7 digits, so a short name finds a record written before
       BUG_090 with a full head and a full hash finds a short one. A prefix
       matching records of more than one commit is refused with their seqs; one
       commit swept twice answers its latest record.

Freshness (``sweep.fresh``, ADR-010 D6) is not a command of its own. It is a
rule, injected beside every gate a cadence schedules, so it is reported on
each transition and ``pipeline gates`` call that carries one; ``invariant check``
evaluates it with every other unbound rule; and ``doctor`` prints a ``sweep cadence`` row naming the cadence, the scheduled gates, any ``held_paths`` and
the last sweep's age (``core.rules.sweep_cadence_summary``), informational and
never failing. It reads committed records on the session's base branch, or on
the checked-out branch with no session, so a worktree cut before the latest
sweep still sees it. It warns on no sweep, an unreadable branch, an unreadable
date, or an age past ``cadence_days + grace_days``, and, where the plugins map
names a plug-in and a removal selector is set, on a last sweep that recorded
no removal matrix (DEC_ADR_033_I4), and, where the manifest declares
``targets``, on a last sweep that recorded no ``builds`` and on each leg owed
for longer than ``cadence_days + grace_days``, naming the target, the leg and
the date it last passed or "never passed" (DEC_ADR_041_I3), and on each declared
ecosystem whose suite the last sweep did not run, with the reason
(DEC_ADR_045_I3); the manifest refuses it at ``block`` or ``ask``.

.. comp:: The sweep commands
   :id: COMP_CMD_SWEEP
   :part_of: COMP_CLI_MAIN

   The command group for the scheduled whole-suite run (ADR-010); each
   command's contract is in this section.
