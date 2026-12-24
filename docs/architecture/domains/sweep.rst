A sweep
=======

Not an FSM either (IDEA_032 increment 3, ADR-010 D4, D7, D9). A sweep is one
command, ``invariant sweep run``, that holds the gates a cadence moved off the
per-change path: it runs the whole suite once and files what is new since the
last sweep.

.. mermaid::

   sequenceDiagram
       participant S as sweep run
       participant G as git
       participant P as pipeline seam
       participant A as adapter
       participant W as workitem
       S->>G: main checkout? a branch? no tracked change?
       S->>G: last committed record on this branch (ls-tree, show at HEAD)
       S->>P: one run: commands.coverage, else commands.test
       S->>A: failing_test_ids
       S->>S: core/sweep diff: new, still broken, recovered, floor drops
       loop each new red, at most 20
           S->>A: selector_for(id, test_one template), none: kept red (ADR-041 inc 5)
           S->>P: commands.test_one alone: red again, or green (flaky)
       end
       loop each further declared ecosystem (ADR-045 inc 3)
           S->>P: its suite, by its own command and adapter
           S->>S: core/sweep suite_diff: against the last sweep that ran it
       end
       S->>S: core/rules removal_matrix: the plugins map's runs (ADR-033 inc 4)
       loop each filled removal run
           S->>P: commands.test_one with the filled selector: pass or fail
       end
       loop each declared target (ADR-041 inc 3)
           S->>P: its build, alone, bounded by its timeout: pass, fail or owed
           S->>P: its integration, unless the build was red or owed (unfilled)
           S->>A: the target ecosystem's adapter: read_run, failing_test_ids
       end
       S->>W: open items carrying sweep_key (non-terminal states)
       S->>W: new bug per unclaimed key, with sweep_key and sweep_range
       S->>S: write the record, privacy-scan it, the message and the items
       S->>G: commit --only the record and the filed items

+----------------------------------+----------------------------------+
| Invariant                        | How                              |
+==================================+==================================+
| The commit range is true of a    | Refused outside the main         |
| committed tree                   | checkout, on a detached HEAD, or |
|                                  | with a tracked change; checked   |
|                                  | before anything runs. The        |
|                                  | sweep's own writes come after    |
|                                  | the check, so they never count   |
|                                  | against it                       |
+----------------------------------+----------------------------------+
| A key is filed once              | Dedup against OPEN items (the    |
|                                  | machine's non-terminal states,   |
|                                  | so ``fixed`` and ``verified``    |
|                                  | count); ``test:<id>`` and        |
|                                  | ``flaky:<id>`` claim each other, |
|                                  | so a hand-filed item is claimed  |
|                                  | by adding ``sweep_key`` to its   |
|                                  | frontmatter                      |
+----------------------------------+----------------------------------+
| A flake is not a new red         | Each new red is re-run alone;    |
|                                  | green alone is ``flaky:<id>``; a |
|                                  | re-run that executed nothing, or |
|                                  | one carrying a hazard on its     |
|                                  | output or its command, is not    |
|                                  | proof of green, and a red the    |
|                                  | adapter builds no selector for   |
|                                  | is kept red                      |
+----------------------------------+----------------------------------+
| A systemic red is one item       | More than 20 new reds files one  |
|                                  | ``suite:red`` and no per-test    |
|                                  | items                            |
+----------------------------------+----------------------------------+
| The first sweep files nothing    | No record on the branch: the run |
|                                  | is recorded as the baseline      |
+----------------------------------+----------------------------------+
| A baseline is evidence           | Records are read from git at     |
|                                  | ``HEAD``, never the working      |
|                                  | tree; an uncommitted record is   |
|                                  | never a baseline, and an         |
|                                  | unreadable one is named and      |
|                                  | skipped                          |
+----------------------------------+----------------------------------+
| Two sweeps cannot double-file    | One lock under the state root,   |
|                                  | taken without waiting; a second  |
|                                  | sweep is refused                 |
+----------------------------------+----------------------------------+
| Nothing measured, nothing        | A run that executed no tests, or |
| recorded                         | a coverage run with no rows,     |
|                                  | raises before any write          |
+----------------------------------+----------------------------------+
| A removal red is filed once,     | Each filled run of the plugins   |
| and only against a matrix        | map's matrix is run alone; a red |
|                                  | one is ``removal:<key>``, diffed |
|                                  | and deduplicated like a test's   |
|                                  | red. A last sweep with no matrix |
|                                  | leaves its reds reported, not    |
|                                  | filed; an unfilled run is never  |
|                                  | filed (DEC_ADR_033_I4)           |
+----------------------------------+----------------------------------+
| A target leg's red is filed once | Each declared target's build and |
| per target and leg; an owed leg  | integration leg runs alone; a    |
| is reported, never filed         | red one is ``build:<target>`` or |
|                                  | ``integration:<target>``, diffed |
|                                  | and deduplicated like a test's   |
|                                  | red. A last sweep with no        |
|                                  | ``builds`` leaves its reds       |
|                                  | reported, not filed. An owed or  |
|                                  | unfilled leg files nothing and   |
|                                  | is neither still broken nor      |
|                                  | recovered (DEC_ADR_041_I3)       |
+----------------------------------+----------------------------------+

A floor drop is a HELD file below the floor now that was not below it, or did
not exist, at the last sweep. Both sides are judged by one policy,
``core.rules.sweep_below_floor`` — the floor's own ``non_source``,
``coverage_exclude`` and ``coverage_baseline`` ratchet — so a sweep and a change
cannot disagree about which file is held. When the last sweep ran no coverage,
files under the floor are reported and not filed: there is no previous figure
to have dropped from. Recovered keys are reported and never closed; closing a
bug goes through its own lifecycle.

A further ecosystem's suite is judged by the same rules, each against the last sweep that
ran *its* suite, so one that could not be started neither breaks nor recovers. A red sweep
stops nobody's change: it is filed.

Freshness
---------

``sweep.fresh`` (ADR-010 D6) reads the same committed records, at the session's
BASE branch rather than ``HEAD`` — a session's own branch never carries a sweep,
and a worktree cut before the latest sweep still sees it on its base — or at
the checked-out branch when no session is bound. The last record is the
highest ``seq`` on that branch; its age is today's UTC date minus its bare
``ran_on``, in whole days. No record, a branch git cannot read, or a date that
cannot be parsed warns; an age past ``cadence_days + grace_days`` warns naming
the age and commit; otherwise the verdict is clean and still names the age.
Nothing here is stored: the answer is recomputed from git on every
evaluation, so a clone that has not pulled the base sees an older sweep and
warns, which is the right answer for evidence it does not hold.

The removal matrix (:need:`DEC_ADR_033_I4`) is held by the same record. Where
the ruleset's plugins map names a plug-in and a removal selector is set, a last
sweep whose ``removal`` is ``null`` warns too, saying the matrix was not run;
otherwise the matrix is exactly as fresh as the sweep that recorded it.

The target matrix (ADR-041 D3, D4, :need:`DEC_ADR_041_I3`) is held the same
way. Where the manifest declares ``targets``, a last sweep whose ``builds`` is
``null`` warns. And an owed leg ages: for each leg the last record holds
``owed``, ``core/sweep.owed_legs`` walks the committed records on the branch
back by ``seq`` while the leg stays owed (any other outcome, a record with no
``builds`` or one without that leg ends the run). A run older than
``cadence_days + grace_days``, counted from its first record's ``ran_on`` to
today, warns, naming the target, the leg and the date of its last ``pass``,
or "never passed". The leg's next ``pass`` ends the run. Nothing is stored
outside the records. Every reason is joined into one ``warn`` verdict.

Every run a sweep makes, the suite, a re-run of a new red, a removal run and a
target leg, takes its adapter's reading of the resolved command (ADR-041 D6,
:need:`DEC_ADR_041_I6`). A hazard there fails a leg, and a re-run or a removal
run is read as trusted only when it passed with no hazard and executed tests.
A leg whose template carries its target's declared ``device`` is not asked
whether a device is named. A leg's entry in ``builds`` has no note, so the
reading's notes ("cannot tell whether a device is named" for a script runner)
are the sweep's notes, printed by ``sweep run`` as ``target <t>'s <leg> leg:
<note>`` and kept nowhere.

The record
----------

One JSON file per sweep, ``<paths.sweeps>/<date>-<first 12 hex of head>.json``,
committed by the sweep itself with the items it filed. Version 1 fields:
``version``, ``seq`` (one more than the last on the branch), ``ran_on`` (bare UTC
date), ``branch``, ``head`` and ``previous`` (the first 12 hex digits; ``previous`` null on
a baseline), ``command`` (the manifest key, ``coverage`` or ``test``, never the
resolved command, which names a bundle under the state root), ``executed``,
``failed``, ``passed``, ``failing`` (test identities, null where the adapter cannot
read them; flaky ones excluded), ``flaky``, ``files`` (``{project-relative path: pct}``; rows outside the project dropped), ``floor``, ``hazards`` (ids), ``filed``
(``[{key, item}]``), ``still_broken`` (``[{key, item, status}]``) and ``recovered``
(keys). ``passed`` is beside ``failed`` because an adapter that counts nothing
reports ``None`` for a green run and a red one alike. ``removal``
(:need:`DEC_ADR_033_I4`) is additive and keeps the record at version 1:
``null`` where the ruleset's plugins map names no plug-in or the ruleset does
not load, else one entry per run of the removal matrix, ``{key, mode, plugin,
profile, selector, outcome}``, ``outcome`` ``pass``, ``fail`` (red, or nothing
executed) or ``unfilled`` (no selector names it, so it was not run). A record
written before it reads as ``null``. ``builds`` (ADR-041 D3,
:need:`DEC_ADR_041_I3`) is additive in the same way: ``null`` where the
manifest declares no target, else one entry per declared leg, in the targets'
order, each build before its integration, ``{target, leg, ecosystem, outcome,
failing}``. ``leg`` is ``build`` or ``integration``; ``outcome`` is ``pass``,
``fail`` (red, timed out, not started, a hazard on its output or its command, or an integration leg that
executed nothing), ``owed`` (the target's ``owed_exit``) or ``unfilled`` (an
integration leg after a red or owed build, not run); ``failing`` is the
adapter's failing test identities for an integration leg recorded ``fail``,
else ``null``. Like ``command``, it never holds a resolved command. A record
written before it reads as ``null``.

``primary`` and ``suites`` (:need:`DEC_ADR_045_I3`) are additive as well. The flat fields
are the primary's suite, and ``primary`` its ecosystem's name; ``suites`` holds, by
ecosystem, a part for every further one: ``{command, outcome, why, executed, failed,
passed, failing, flaky, files, hazards}``, ``outcome`` being ``ran`` or ``unrun`` with why.
``SweepRecord.suite(ecosystem)`` answers for any of them, and a record without them is read
as the primary's alone.

No clock time, host, session, absolute path or full commit hash is in it, so
it is privacy-clean by construction, and checked anyway: the engine scans the
record, the commit message and the filed items with the project's own patterns
before committing, because its commit is a subprocess no hook sees. A finding
leaves all three uncommitted and exits 1, naming each by its project-relative
path; the record is untracked, so it blocks nothing and is never read as a
baseline.

Every hash the sweep writes is short — ``head``, ``previous``, the file name, the
commit message, and the ``sweep_range`` and commit-range line of each filed bug
— because the opt-in ``device_ids`` pattern matches any forty hex digits, and a
full hash there made the scan refuse every sweep on a project that enables it
(BUG_090, ADR-010 D9's amendment). Records committed before that keep their
full hashes and load unchanged under version 1. Nothing reads a recorded hash
back through git and the last record is chosen by ``seq``, so the one place two
spellings meet is a match on a head: ``core.sweep.same_commit`` compares by
prefix in either direction, seven digits at least, a new sweep shortens the
``previous`` it copies from an old record, and ``sweep show`` refuses a prefix
that names more than one swept commit.
