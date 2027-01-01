When space on the Mac runs short
================================

.. func:: When space on the Mac runs short
   :id: FUNC_WHEN_SPACE_ON_THE_MAC_RUNS_SHORT
   :decided_by: DEC_ADR_051_D8, DEC_ADR_051_D9, DEC_ADR_051_I1

   The user is told before the disk is full, new tasks and heavy runs wait until there is room, and a task with a large
   temporary folder is told to tidy up. Nothing is deleted.

From start to end
-----------------

.. mermaid::

   flowchart TD
       TICK(["The watcher looks, every five seconds"]):::actor --> ASK["hosts/disk: how much is free?"]:::function
       ASK --> LIMITS{"core/space: how does it stand?"}:::function
       LIMITS -- "enough, or not known" --> NONE["Nothing is held"]:::function
       LIMITS -- "under 100 GB" --> WARN["oracle/spacestep: one alert.<br/>The first screen has a card"]:::function
       LIMITS -- "under 50 GB" --> HOLD["oracle/chainstep: nothing starts by itself.<br/>One alert, another card, and each line says so"]:::function
       RUN(["A test run or a build is to begin"]):::actor --> ROOM{"20 GB free?"}:::function
       ROOM -- yes --> TURN["core/heavyturn: it stands in the turn"]:::function
       ROOM -- no --> WAIT["It waits, 9 minutes at most,<br/>and ends as not run"]:::function
       WAIT --> ROOM
       TICK -- "every hour" --> LOOK["cli/space_wiring: a program of its own<br/>measures the open conversations' folders"]:::function
       LOOK --> LARGE{"Over 10 GB?"}:::function
       LARGE -- yes --> TELL["The conversation's next step<br/>brings it one sentence"]:::function

**Who asks.** Whoever decides asks anew: the watcher at each look, a finished session before it hands over and once more
when it claims the start, ``oracle next`` and ``oracle chain status``, a heavy run, the page at each read. None keeps an answer for the others.

**What is held under 50 GB:** the start of an idle line, the free places of a batch, the hand-over of a finished task, and what would be
suggested or told to a waiting window. It is one more hold beside a loosened setting and the week's budget, asked in this order: the setting, the space, the budget.
No go-ahead lifts it. It ends at the next look with 50 GB, and the lines go on by themselves.

**What goes on:** what is under way; a session that goes on in a new conversation of its own; a conversation that is opened again after it was
lost; a start by the user.

**A heavy run** (:doc:`heavy-runs`) waits *before* it stands in the turn, so it keeps nobody waiting, and looks again once it has the turn: where the space went
meanwhile, it gives the turn back and waits again. The nine minutes are for both waits together. A run inside a run goes ahead. A sweep waits nine minutes for space and not longer,
however long it waits for its turn.

**What the app says of it.** That a task starts by itself once there is room is said on the next task alone, where nothing else holds it; everywhere else the app says that nothing starts by itself until then. The number is the one of
that read, in every sentence of a screen (:doc:`/architecture/interfaces/oracle-app/storage`, board 43).

**A large task** is told in the text the host's hook adds to its next step or its next turn, each time its folder has grown by another 10 GB. Its helpers are not
told: a helper would delete what its conversation still needs.

When it goes wrong
------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - What
     - What happens
   * - The free space cannot be read
     - Nothing is held and nobody is alerted. The first screen's row says so
   * - The user's file cannot be read
     - The lines are held for that, as before. The usual limits hold for the alert
   * - The limits are in the wrong order
     - The file is refused at load, naming both. On the Settings screen and by ``invariant config set`` such a change is not made: "This may not be more than “Tell me when less is free than”, which is 100 GB. Raise that one first."
   * - An alert cannot be sent
     - It stays owed, and is sent at a later look if it is still so. It keeps no other alert back, and no other one keeps it back
   * - The watcher does not run
     - Heavy runs wait all the same, and ``session start`` says how much is free. No folder is measured, and nobody is alerted
   * - The look at the folders takes long
     - It is left alone, and no second one begins beside it, also when the watcher has begun anew meanwhile: the program holds a lock. After an hour it is ended: by the watcher that began it, or by itself
   * - The space goes to and fro around 50 GB
     - One alert, and at most one look at the folders in ten minutes
