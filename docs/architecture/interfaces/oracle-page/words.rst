Its words
=========

One table in ``oracle/panel``, and the only place these strings are spelled
(ADR-009 D3). Buttons are sentence case. A button that opens a confirm ends
with "…". A button that acts is named for the deed.

Groups and tiles
----------------

+-----------+-----------+------------+---------------------------------+
| Group     | Heading   | Tile label | Who is in it                    |
+===========+===========+============+=================================+
| needs     | Needs you | Need you   | ``waiting`` (permission,        |
|           |           |            | question, input); ``finished``  |
|           |           |            | (reviewed, ready);              |
|           |           |            | ``docs_granted`` (ADR-014 D5,   |
|           |           |            | increment 4b); ``stuck`` with   |
|           |           |            | cause ``reported`` (ADR-043     |
|           |           |            | increment 6)                    |
+-----------+-----------+------------+---------------------------------+
| problems  | Problems  | Problems   | the oracle itself when it is    |
|           |           |            | older than the installed        |
|           |           |            | invariant (one card, first,     |
|           |           |            | BUG_089); ``error`` (tests,     |
|           |           |            | degraded, scan);                |
|           |           |            | ``gate_blocked``; ``stuck``     |
|           |           |            | but a report;                   |
|           |           |            | ``host_gone``; ``stranded``     |
+-----------+-----------+------------+---------------------------------+
| working   | Working   | Working    | the row's ``turn_state`` is     |
|           |           |            | ``busy`` (the current host is   |
|           |           |            | mid-turn and working,           |
|           |           |            | ``signals.turn_state``,         |
|           |           |            | BUG_087) or ``background`` (its |
|           |           |            | turn ended while work it        |
|           |           |            | started in the background runs  |
|           |           |            | on, BUG_094), nothing above     |
+-----------+-----------+------------+---------------------------------+
| idle      | Idle      | (no tile)  | every other live session:       |
|           |           |            | ``your_turn``, ``parked``,      |
|           |           |            | ``teardown_pending``, no signal |
+-----------+-----------+------------+---------------------------------+
| leftovers | Leftovers | Leftovers  | ``orphan_host`` and             |
|           |           |            | ``leaked_worktree`` rows with   |
|           |           |            | no alert                        |
+-----------+-----------+------------+---------------------------------+

States (chips and sentences)
----------------------------

+----------------------+-------------------+---------+-------------------+
| Fact                 | Chip              | Tone    | Sentence for      |
|                      |                   |         | "What is going    |
|                      |                   |         | on"               |
+======================+===================+=========+===================+
| ``waiting``,         | Waiting for your  | needs   | Claude asked for  |
| permission           | permission        |         | permission N min  |
|                      |                   |         | ago. Answer it    |
|                      |                   |         | here or on the    |
|                      |                   |         | Mac.              |
+----------------------+-------------------+---------+-------------------+
| ``waiting``,         | Waiting for your  | needs   | Claude asked you  |
| question             | answer            |         | a question N min  |
|                      |                   |         | ago. Answer it    |
|                      |                   |         | here or on the    |
|                      |                   |         | Mac.              |
+----------------------+-------------------+---------+-------------------+
| ``waiting``, filed   | Waiting for your  | needs   | Claude asked you: |
| (ADR-045 I8, B236)   | answer            |         | <the question>    |
|                      |                   |         | or: Claude asked  |
|                      |                   |         | you N questions,  |
|                      |                   |         | each in its own   |
|                      |                   |         | words, numbered.  |
|                      |                   |         | Without the app:  |
|                      |                   |         | Answer it in its  |
|                      |                   |         | own window on the |
|                      |                   |         | Mac.              |
+----------------------+-------------------+---------+-------------------+
| ``waiting``, input   | Waiting for you   | needs   | Claude is waiting |
| (only Claude Code's  |                   |         | for your next     |
| own status says it   |                   |         | message.          |
| waits, BUG_087)      |                   |         |                   |
+----------------------+-------------------+---------+-------------------+
| ``finished``,        | Finished, ready   | needs   | The review checks |
| reviewed             | to merge          |         | passed. It can be |
|                      |                   |         | merged.           |
+----------------------+-------------------+---------+-------------------+
| ``finished``, ready  | Finished, ready   | needs   | Its plan is       |
|                      | for review        |         | complete and its  |
|                      |                   |         | lane has landed.  |
|                      |                   |         | It is ready for   |
|                      |                   |         | the review        |
|                      |                   |         | checks.           |
+----------------------+-------------------+---------+-------------------+
| ``docs_granted``     | Its docs are      | needs   | The docs it was   |
| (ADR-014 D5,         | free, go on       |         | waiting for are   |
| increment 4b)        |                   |         | now its own. Tell |
|                      |                   |         | Claude to go on:  |
|                      |                   |         | it reads them     |
|                      |                   |         | again before it   |
|                      |                   |         | designs.          |
+----------------------+-------------------+---------+-------------------+
| ``docs_queued``      | Waiting for the   | idle    | Another session   |
| (a marker)           | docs              |         | is working on the |
|                      |                   |         | docs it needs. It |
|                      |                   |         | goes next when    |
|                      |                   |         | they finish.      |
+----------------------+-------------------+---------+-------------------+
| ``error``, tests     | N tests failing   | problem | The last test run |
|                      | (else Tests       |         | had N failures.   |
|                      | failing)          |         |                   |
+----------------------+-------------------+---------+-------------------+
| ``gate_blocked``     | Blocked by a      | problem | A check refused   |
|                      | check             |         | the last step:    |
|                      |                   |         | <rule, in plain   |
|                      |                   |         | words where the   |
|                      |                   |         | table knows it>.  |
+----------------------+-------------------+---------+-------------------+
| ``stuck``            | No progress for N | problem | Claude has been   |
|                      | min               |         | working for N min |
|                      |                   |         | with no sign of   |
|                      |                   |         | progress.         |
+----------------------+-------------------+---------+-------------------+
| ``stuck``,           | No progress for N | problem | Its background    |
| background (BUG_094) | min               |         | work has shown no |
|                      |                   |         | sign of progress  |
|                      |                   |         | for N min.        |
+----------------------+-------------------+---------+-------------------+
| ``error``, degraded  | A hook failed     | problem | One of            |
|                      |                   |         | invariant's hooks |
|                      |                   |         | failed in this    |
|                      |                   |         | session.          |
+----------------------+-------------------+---------+-------------------+
| ``error``, scan      | Cannot read this  | problem | invariant cannot  |
|                      | project           |         | read this         |
|                      |                   |         | project's         |
|                      |                   |         | settings.         |
+----------------------+-------------------+---------+-------------------+
| the oracle older     | Restarting        | problem | invariant was     |
| than the install,    |                   |         | updated on the    |
| ``changed``          |                   |         | Mac after the     |
| (BUG_089)            |                   |         | oracle started.   |
|                      |                   |         | The oracle        |
|                      |                   |         | restarts itself   |
|                      |                   |         | to catch up,      |
|                      |                   |         | within a minute.  |
|                      |                   |         | Then: Until then  |
|                      |                   |         | it cannot read N  |
|                      |                   |         | projects:         |
|                      |                   |         | ``<names>``. (1   |
|                      |                   |         | project)          |
+----------------------+-------------------+---------+-------------------+
| the oracle older     | Restart needed    | problem | The oracle on the |
| than the install,    |                   |         | Mac is older than |
| ``rules`` only       |                   |         | the invariant     |
|                      |                   |         | installed there.  |
|                      |                   |         | Restarting it     |
|                      |                   |         | fixes this;       |
|                      |                   |         | Technical details |
|                      |                   |         | has the command.  |
|                      |                   |         | Then the same     |
|                      |                   |         | "Until then"      |
|                      |                   |         | sentence          |
+----------------------+-------------------+---------+-------------------+
| ``host_gone``        | Paused            | idle    | Its Claude window |
|                      |                   |         | closed without    |
|                      |                   |         | saying so, N ago, |
|                      |                   |         | so nothing is     |
|                      |                   |         | happening until   |
|                      |                   |         | you resume it.    |
+----------------------+-------------------+---------+-------------------+
| ``stranded``         | Its folder is     | problem | The session's     |
|                      | gone              |         | folder no longer  |
|                      |                   |         | exists.           |
+----------------------+-------------------+---------+-------------------+
| ``turn_state``       | Claude is working | working | Claude is working |
| ``busy``             |                   |         | on it; active N   |
|                      |                   |         | min ago.          |
+----------------------+-------------------+---------+-------------------+
| ``turn_state``       | Waiting on N      | working | Claude finished   |
| ``background``       | agent(s), Waiting |         | its turn and is   |
| (BUG_094)            | on N background   |         | waiting on its    |
|                      | command(s), or    |         | background work;  |
|                      | both joined by    |         | active N min ago. |
|                      | "and" ("Waiting   |         |                   |
|                      | on 1 agent and 2  |         |                   |
|                      | background        |         |                   |
|                      | commands");       |         |                   |
|                      | Waiting on        |         |                   |
|                      | background work   |         |                   |
|                      | when the row      |         |                   |
|                      | carries no count  |         |                   |
+----------------------+-------------------+---------+-------------------+
| ``your_turn``        | Waiting for your  | idle    | Claude finished   |
|                      | next message      |         | its turn and is   |
|                      |                   |         | waiting for you.  |
+----------------------+-------------------+---------+-------------------+
| ``parked``           | Paused            | idle    | No Claude window  |
|                      |                   |         | is working on it. |
|                      |                   |         | Resume it to go   |
|                      |                   |         | on.               |
+----------------------+-------------------+---------+-------------------+
| ``teardown_pending`` | Merged, ready to  | idle    | It is merged. Its |
|                      | clean up          |         | folder and branch |
|                      |                   |         | can be removed.   |
+----------------------+-------------------+---------+-------------------+
| ``inherited_env``    | Terminal.app      | idle    | This Claude       |
| (IDEA_035)           | needs a restart   |         | inherited         |
|                      |                   |         | settings from its |
|                      |                   |         | Terminal.app that |
|                      |                   |         | are meant for a   |
|                      |                   |         | Claude window's   |
|                      |                   |         | own tools, so it  |
|                      |                   |         | may draw white    |
|                      |                   |         | blocks and keep   |
|                      |                   |         | no transcript.    |
|                      |                   |         | Quit Terminal.app |
|                      |                   |         | fully and         |
|                      |                   |         | relaunch it from  |
|                      |                   |         | the Dock.         |
+----------------------+-------------------+---------+-------------------+
| unknown              | (none)            | —       | (none)            |
+----------------------+-------------------+---------+-------------------+

**As built with ADR-029 increment 5** (:need:`DEC_ADR_029_D45`). "This panel
never answers prompts." is gone from every waiting sentence: the panel answers
a question and replies to a window waiting for input. **As built with
increment 6** (:need:`DEC_ADR_029_D55`) the permission sentence is "Answer
it here or on the Mac." too, since the panel answers permission prompts.

Lanes and phases
----------------

+----------------+---------+-------------------------------------------+
| Methodology    | Lane    | Phases                                    |
+================+=========+===========================================+
| ``tdd``        | feature | designing: Designing; red: Writing tests; |
|                |         | green: Making tests pass; refactor:       |
|                |         | Tidying up; reviewing: In review          |
+----------------+---------+-------------------------------------------+
| ``bugfix``     | bug fix | triaging: Looking at the bug;             |
|                |         | reproducing: Reproducing the bug;         |
|                |         | reproduced: Bug reproduced;               |
|                |         | not_reproducible: Could not reproduce;    |
|                |         | fixing: Fixing a bug; verifying: Checking |
|                |         | the fix                                   |
+----------------+---------+-------------------------------------------+
| ``chore``      | chore   | doing: Working; reviewing: In review      |
+----------------+---------+-------------------------------------------+
| ``spec-first`` | feature | designing: Designing; specified: Spec     |
|                |         | written; implementing: Building;          |
|                |         | reviewing: In review                      |
+----------------+---------+-------------------------------------------+
| ``docs``       | docs    | drafting: Writing docs; reviewing: In     |
|                |         | review                                    |
+----------------+---------+-------------------------------------------+
| ``docs-``      | docs    | drafting: Writing docs; reviewing: In     |
| ``project``    |         | review                                    |
+----------------+---------+-------------------------------------------+
| ``none``       | (none)  | working: Working                          |
+----------------+---------+-------------------------------------------+
| any other      | (none)  | (none)                                    |
+----------------+---------+-------------------------------------------+

A terminal or abandoned phase is never shown on a live card. A machine a
project defines itself gets no phrase, unless its state name is one of
these (ADR-009 D3).

Times
-----

Ages are relative and short: "now" under a minute, "N min" under an hour,
"N h" under two days, then "N days". "Active N min ago" on a compact card.
"Recent" shows the local clock time for today, and the date otherwise. An
age is shown only when the fact has a recorded time (BUG_078 makes the last
activity true).
