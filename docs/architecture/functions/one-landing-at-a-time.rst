One landing at a time
=====================

.. func:: One landing at a time
   :id: FUNC_ONE_LANDING_AT_A_TIME
   :decided_by: DEC_ADR_046_D16, DEC_ADR_046_D17, DEC_ADR_046_I6

   Sessions of one project land one after the other. Whoever has the turn takes in the main
   branch, has what that changed tested and judged again, and merges exactly that.

From start to end
-----------------

.. mermaid::

   flowchart TD
       READY(["A session is committed and has nothing open"])
       TURN["session turn: take the turn, or a place in the line"]
       MINE{"Your turn?"}
       SYNC["session sync: the main branch comes in"]
       LINES{"Both changed the same lines?"}
       HAND["Undone. In a common file, or one shared with another task, you bring the two together; in any other you stop"]
       CAME{"What came in?"}
       TEST["More than records: your last tests run again.<br/>Documents, and you changed some: the strict build too"]
       JUDGE{"Did the ground of a verdict move?"}
       KEPT["No: it is carried over to its new place"]
       AGAIN["Yes: the rule is judged again"]
       REVIEW["session review: the verdicts are asked"]
       MERGE["session merge: the verdicts and the tests are asked"]
       MOVED{"Has the main branch moved again?"}
       NEXT(["Landed. The turn goes to the next in line"])
       READY --> TURN --> MINE
       MINE -- "no: run it again, a place in the line is kept" --> TURN
       MINE -- yes --> SYNC --> LINES
       LINES -- yes --> HAND
       LINES -- no --> CAME
       CAME --> TEST --> JUDGE
       CAME -- "records only, or nothing" --> JUDGE
       JUDGE --> KEPT --> REVIEW
       JUDGE --> AGAIN --> REVIEW
       REVIEW --> MERGE --> MOVED
       MOVED -- "yes: the same turn goes on" --> SYNC
       MOVED -- no --> NEXT

- **The turn** is one per project, kept in ``landing.json`` in the project's shared state root.
  ``session turn --wait <minutes>`` takes it or joins the line, first come, first served. When the
  minutes are over it exits 1 and says who is landing; the place in the line is kept.
- **A project with one task** needs none of it: ``session merge`` takes a free turn by itself and
  gives it back.
- **``session merge`` while somebody else has the turn** is refused and names them. ``--force``
  passes gates, not another session's turn.
- **``session sync``** may be run without a turn, as between two increments.
- **A task that shares a file** with one that has to land first joins the line only after that one has
  landed. Until then it has no place, and the command says so
  (:doc:`/architecture/functions/a-file-two-tasks-need`). Lines both changed in such a file may be
  brought together by hand, as in a common file.
- **What the tests are asked** is ``session.tested_as_landed``, at the merge. Where files came in
  from the main branch since the session's tests began, and one of them is more than a record, the
  tests the session ran last must be green over the very tree that lands. The gate prints the line
  to run, never the whole suite. Records are the backlog, the documents, the memory, the queue
  with its plan page, and the reports and sweeps, where the project keeps them. What the project is
  judged by, the ruleset first, is never one of them.
- **What the documents are asked** is part of the same gate: documents came in and the session
  changed some too, so the strict build is green for the documents as they land.
- **What the verdicts are asked** is ``guidelines.blocking_verdicts``, at the review and at the
  merge of a project with a ruleset. A pipeline that has landed takes a verdict and a test run until
  its session has merged. Its state does not move.
- **A lane that asks for no verdict,** a proof that ends in ``reproduced`` for one, is not asked for
  one at the merge.

When a verdict is carried over
------------------------------

``session sync`` compares the session's own change before and after: per file the lines it adds and
the lines it removes, in their order.

.. list-table::
   :header-rows: 1
   :widths: 62 38

   * - The verdict
     - After the sync
   * - cites lines that read the same and still stand together, in files whose own change is the same
     - carried over: the new lines and the new content of the file are noted, the old beside them
   * - cites a line the main branch changed, or into whose middle it put something
     - judged again
   * - cites a file whose own change is not the same any more
     - judged again
   * - cites a file that is no longer part of the session's change, since the same change landed
       with another task
     - that citation is dropped; with none left, judged again
   * - cites nothing: an "applies not", or one that rests on tests alone
     - carried over only when the session's change is the same in every file
   * - is the user's overturn
     - untouched: it stands until it is answered

**A rebase made by hand** leaves no account, so nothing is carried over. A verdict that cites
nothing knows the commit of the main branch it was judged on, so it does not stand by accident either.

**When the ruleset itself came in** the verdicts are carried over all the same, since they speak of
lines. Whether each still counts is asked of the ruleset the pipeline was started under, which is
read from the place the branch stood at before the sync. A rule whose words, files or check the main
branch changed is not answered by an old verdict, nor by a new one in this pipeline: a new pipeline is
started for it. After a rebase by hand that place is not known, and :need:`BUG_220` describes what
happens then.

When it goes wrong
------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - What
     - What happens
   * - The holder has landed or ended
     - The turn is free. While a merge still runs the project's steps after it, it is not.
   * - The holder reports that it is stuck, blocked or needs the user
     - The turn is free. When the session goes on, it takes the turn again.
   * - The holder's window is gone
     - The turn is free at once.
   * - Nothing was heard of the holder for 30 minutes
     - The turn is free. A window that is at work counts as heard of, a long test run included.
   * - A holder that lost its turn merges all the same
     - Refused if somebody else has it. Nothing is harmed.
   * - The same happens to somebody in the line
     - The place is given up.
   * - The main branch moves under the holder, by a backlog entry for example
     - The merge is refused and names ``session sync``. The turn is kept.
   * - A gate holds the merge
     - A turn taken with ``session turn`` is kept. One the merge took by itself is given back.
   * - ``landing.json`` cannot be read
     - The command fails and says so. Nobody lands on a guess.

**Limits.** Two changes that do not touch the same line can still break each other. The tests of the
touched files catch some of that, the daily sweep the rest. ``git merge`` typed by hand in the main
checkout asks for no turn.

The parts: :doc:`/architecture/components/core/landingturn`,
:doc:`/architecture/components/domains/landing`,
:doc:`/architecture/components/cli/session-turn`,
:doc:`/architecture/components/cli/session-sync`; the commands:
:doc:`/architecture/interfaces/commands/session`.
