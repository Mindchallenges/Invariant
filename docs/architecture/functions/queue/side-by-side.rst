Tasks side by side
==================

.. func:: Tasks side by side, for a batch
   :id: FUNC_SIDE_BY_SIDE
   :decided_by: DEC_ADR_046_D4, DEC_ADR_046_D5, DEC_ADR_046_D6, DEC_ADR_046_D7, DEC_ADR_046_D9, DEC_ADR_046_D10, DEC_ADR_046_I8

   One task at a time is the normal way. The user switches one project to side by side for a batch: its queued
   entries run at the same time where they do not meet, up to a limit, while the machine has room. When the last
   one has landed the project is back at one at a time by itself.

With no batch on, no task starts beside another, and no file is shared or kept: ``batch`` and ``sharing.json`` are not there.
What does not need one goes on as ever: joining entries, the numbers, the one landing at a time and the one heavy run
(below).

.. mermaid::

   stateDiagram-v2
       [*] --> Normal
       Normal --> SideBySide: you switch it on
       SideBySide --> SideBySide: an entry starts, lands or fails
       SideBySide --> SideBySide: one that cannot say its files runs by itself, at its place
       SideBySide --> SideBySide: a free place is filled from the backlog
       SideBySide --> Paused: you pause the chain
       Paused --> SideBySide: you resume it
       SideBySide --> Normal: its last own entry is finished, nothing else runs
       SideBySide --> Normal: nothing runs, and nothing left in it could ever start
       SideBySide --> Winding: its last own entry is finished, a backlog task still runs
       SideBySide --> Winding: you switch it off
       Winding --> Normal: the running ones have landed

What is in a batch
------------------

- **The entries queued when it is switched on,** or those named, and what already runs.
- **What one of them waits for,** and what that waits for: an entry by its id, a work item by the entry that
  serves it, a finished entry by the one that carries its rest, a failed one by its retry. That holds later too.
- **Left out, and said:** a proposal, which only the user starts; an entry from the backlog's mirror that nobody
  named. The latter may fill free places.
- **An entry leaves** when it is done, has failed or was taken off the queue. One that goes back to the queue
  stays in the batch.

Which one starts next
---------------------

``oracle/batch`` walks the batch's own queued entries in the queue's order. The first line that holds decides, and
its words stand beside the entry in ``oracle chain status`` and ``queue list`` until it starts:

.. list-table::
   :header-rows: 1
   :widths: 40 22 38

   * - The entry
     - Then
     - What is said
   * - is taken up by a session somebody started by hand
     - passed over, its parts kept
     - "is taken up by the session bug-7-q5-1a2b3c4d, which was started by hand", and how to close the entry if
       that session lands its work
   * - was taken up by such a session, whose window is gone
     - passed over
     - "was taken up by the session bug-7-q5-1a2b3c4d, started by hand, whose window is gone", and how to go on with that
       session or end it
   * - could not be started a moment ago, or was set aside twice before it said its files
     - passed over, its parts kept
     - "could not start just now", with why; "was set aside twice before it said its files"
   * - is held by a loop of waits
     - passed over
     - the loop, and the wait to drop
   * - waits on something not finished
     - passed over
     - "waits on Parts on queue entries, which is running"
   * - and a task that runs by itself works
     - passed over, its parts kept
     - "waits for Every module renamed, which runs by itself"
   * - stands below one that cannot say its files and has not run yet
     - passed over, its parts kept
     - "next, after Every module renamed, which runs by itself first"
   * - has said its files and stands below one that looks, or is about to
     - passed over, its parts kept
     - "next, after The Sphinx theme, which says its files first"
   * - has not said which files it changes
     - looks first (:doc:`look-first`)
     - "next: it says which files it changes first"
   * - cannot say its files
     - nothing below it starts; it starts when no other task of the queue works
     - "next, by itself, once Numbers without doubles has landed"
   * - overlaps a part of a running task, or a file one has changed
     - passed over, its parts kept
     - "waits for Numbers without doubles, which is changing core/items.py"
   * - overlaps a part kept for an entry above it
     - passed over, its parts kept
     - "core/items.py is kept for Parts on queue entries, which stands above"
   * - none of these
     - starts, or is next
     - "next, as soon as there is a place and room"

- **While nothing new may start,** for a pause, a limit or because the batch is switched off, nobody is promised a start:
  the entry that is next says what it waits for, and after a switch-off each one that only waited for the batch "stays on
  the queue". The ledger keeps the walk's own reason; ``oracle/batchview`` says it as it stands.
- **From the first moment.** Switching on and adding walk the queue in the same write, so each entry has its reason before
  the first tick.
- **Kept** means: no entry below may take it. So nobody is overtaken for ever, and none starts later than one below
  it that wants the same file. Two exceptions, both by :ref:`ruling 6 <adr-046-ruling-6>`: who has the file is stuck,
  asks the user or has lost its window; or the entry's own look is late, stuck, asks or has lost its window.
- **Not waited for:** a task that asks the user, is stuck or has lost its window. It keeps its place and its files, and
  what needs neither goes on. It asks the user when it reported so, and as long as a question it filed with
  ``invariant ask`` is open.
- **One session for each task.** A live session has taken up an entry when its name ends with the entry's id, as
  ``core/queue.taken_up`` reads it for a started one. The entry is not started beside it: not by the step, not by a finished
  session, not by ``oracle chain start``. The others go on, also below one that cannot say its files. Once that session has landed or
  was ended the entry is like any other again, so whoever did its work by hand closes it: ``invariant queue done``.
- **An entry that cannot be started is not asked for ever.** Where the reservation refuses it, the walk goes past it and asks
  again with the next look at the queue, a minute later at most. One whose session was set aside twice in a batch before it said its
  files waits for the user.
- **The queue's order is not changed.** An entry that starts ahead of others is told which ones and why at the end of
  its first prompt.
- **What is free** is ``core/sharing``'s to say, here as at a start and at the answer of a look.

**A free place that none of them can take** goes to the backlog, where ``oracle.chain.backlog`` is ``auto``: at least one of
the batch's own works, no look of theirs is open, none of them is ready, and the walk has not stopped at an entry that runs
by itself. The backlog's tasks go in their order. One takes no part that is held, kept, or named by any own entry
that is still queued. Nothing is kept for a backlog task that waits for something, or for a file whose task is stuck or
asks: the ones below it go on. One that cannot say its files stays on the queue and waits for nobody.

Who starts it
-------------

.. mermaid::

   sequenceDiagram
       actor U as You
       participant L as The ledger
       participant S as The step
       participant A as Task A
       participant B as Task B
       U->>L: switch on: these entries, up to 4
       S->>L: a place is free, the machine has room: reserve the first that can run
       S->>A: open its window
       S->>L: a minute later, the next one whose parts are free
       S->>B: open its window
       A->>L: landed: settle my entry, what next?
       L-->>A: the next entry, or nothing while others run
       A->>A: starts it, or just ends its window
       B->>L: landed, the last one: the batch is over
       B->>B: goes on as with no batch

- **A finished session fills its own place,** under the ledger's lock, where the choice is made once more. While others run
  and there is nothing for it to start, or the step was quicker, it settles its entry and ends its window. The last one ends the
  batch in that same write and then hands over as on any day (:doc:`hand-over`).
- **The step fills the others.** Each tick: a place is free, a minute has passed since its last start on this machine, the
  machine has room (:doc:`/architecture/components/core/room`) and a fresh scan of the project succeeds. It reserves one start under the lock and opens the window outside it. The queue is read when what runs
  has changed, else once a minute.
- **What holds every start:** a pause, a setting of the user's own that nobody allowed, the week's allowance, the caps, the hours and a busy machine. Too many
  entries in a row that did not come up stop the oracle's own starts until a resume: a free place stays empty, and a finished
  session may still go on to the next. The row is over when a start comes up, once for each: a task that came up long ago ends no row. The status says which. A finished session does not wait for the machine: it leaves.
- **A window whose session is over already** when the step first sees it, as a look that was put back at once, is settled by that
  session's record. It is not waited for.
- **By hand,** ``oracle chain start PROJECT --entry Q5`` starts an entry of the batch where a place and its files are free and no
  look above it is open, else it is refused with what holds it. Without ``--entry`` it is refused, and the page offers no Start.
- **A continuation** keeps its start, its place and its parts.

A session started by hand and an open window hold no place. Such a session holds the files it has changed, under the same
guard as every task (:doc:`/architecture/functions/a-file-two-tasks-need`). An entry that runs by itself does not wait for it.

What the page and the app say
-----------------------------

What is said of a batch follows from two things, and every pair of them has to be true on both:

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - The batch
     - No task runs
     - Tasks run
   * - has a next one; or waits for room, a look at the project, or the shared files
     - it starts soon, by itself
     - what the tasks ask, and that nobody waits for one that asks
   * - has none, since a session by hand has what is left
     - the work waits for that session
     - as above
   * - has none for a moment: a start was refused
     - nothing can start just now
     - as above
   * - is held by hours, a cap, the week's allowance or a loosened setting
     - the limit's own words
     - as above; the limit is met by the next start
   * - gave up starting
     - nothing starts until a resume
     - a free place stays empty until a resume
   * - is paused
     - nothing starts until a resume
     - what the tasks ask, and the same
   * - is ending
     - one runs at a time again in a moment
     - what the tasks ask; beside one alone nothing else starts

``tests/test_adr_046_states.py`` asks every pair, with each thing a task can do and two at a time.

How it ends
-----------

It is over when none of its own entries is left and nothing else runs; also when nothing runs and each entry
left is held by a loop, waits for something that no entry of it brings, waits for the user because it was set aside twice, was
taken up by hand in a session whose window is gone, or is marked started with no window. While somebody works on one of its entries by
hand, in a window that is there, the batch stays on. The step or the last session
closes the record of the shared files, writes the finished batch on the ledger, which keeps ten, and says once how many
landed, which file made entries wait and which entries are left on the queue. Where the record of the shared files cannot
be closed the batch stays, starts nothing, and is ended at the next look; a session that finishes meanwhile goes on.

- **All places taken by tasks that ask or are stuck:** nothing can start. It is said once, with a sound: "All 4
  tasks of Example wait for you".
- **Switched off:** nothing new starts, what runs finishes.
- **After a restart** of the watcher or the machine it goes on: the batch is on the ledger. A deleted ledger means one at
  a time; the shared files left over are closed once none of the tasks in them runs.

Joining entries
---------------

Entries that share most of what they change would wait for each other one by one. ``invariant queue join`` names them,
and so does the plan of a batch. On the user's yes they become one entry, whose session does them one after the
other in one worktree; each keeps its own acceptance (:need:`DEC_ADR_046_D23`). Two tasks never write in one worktree at the same time.

What it keeps
-------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - File
     - Holds
   * - ``oracle/chain.json``, in the oracle home
     - ``batch``, and the last ten in ``batches`` (:doc:`ledger`)
   * - ``sharing.json`` and ``sharing/<id>.patch`` in the state root
     - who holds which file, what is kept for whom, who lands after whom, and the patches between tasks
   * - ``numbers.json`` in the project's state root (a store record's in its store)
     - the last number given of each kind (:need:`DEC_ADR_046_D11`)
   * - ``landing.json`` in the state root
     - whose turn it is to land, and the line (:doc:`/architecture/functions/one-landing-at-a-time`)
   * - ``heavy-turn/`` in invariant's folder on this machine
     - the one heavy run and who waits (:doc:`/architecture/functions/heavy-runs`)

All are machine-local and never committed.

The parts: :doc:`/architecture/components/oracle/batch`, :doc:`/architecture/components/oracle/batchstep`,
:doc:`/architecture/components/oracle/batchswitch`, :doc:`/architecture/components/oracle/batchview`, :doc:`/architecture/components/cli/oracle-parallel`,
:doc:`/architecture/components/core/joining`. The commands:
:doc:`/architecture/interfaces/commands/oracle-chain`.
