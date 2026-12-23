ADR-046: Context to What was open, and where it is answered
===========================================================

Context
-------

One task at a time is fixed in every project: any live window or session holds the
queue. On 2026-12-23, accepting ADR-045 with its 27 increments, the user asked for a
way to go faster when they want it: "the normal way is stay as one task at a time,
but sometimes ... I want to do something faster. I don't care about the usage or
costs, so I unleash the parallelism and tasks run in parallel without making a
mess." They want it as soon as possible, before the work of ADR-045 starts.

Observed the night before: three sessions of one registered project, started by
hand side by side, gave two pairs of bugs the same numbers; and with several
projects and their tests running, a Mac with 16 cores and 32 GB had many times more
to do than it can handle.

What was read in the code and the records that day:

- **The ledger holds one start.** ``oracle/chainstep`` keeps one ``current`` and one
  ``landed`` per project, and a claim is refused while another is there.
- **A number is the highest one seen, plus one,** seen in the files of the worktree
  the command runs in (``core/items._next_id``, ``domains/docs.new_decision``). Two
  worktrees cannot see each other's, which is how the numbers were given twice. The
  queue's own numbers are safe: one file, one lock, whatever worktree asks
  (``core/queue.editing``).
- **Almost every change touches the same few files.** Of the repository's 99
  commits, 60 changed the backlog, 36 the overview page, 31 the page of commands
  and 29 the one file with all commands. If those counted as overlap, nothing
  could run side by side.
- **Most of the queue came from the backlog.** Of 151 queued entries, 92 were put
  there by the backlog's mirror (:ref:`ADR-027 ruling 18 <adr-027-ruling-18>`), and
  none of them says what it changes.
- **A landing after a rebase judges nothing again** (:need:`BUG_205`), and the rule
  that would is too coarse to switch on: it calls a verdict stale when anything in
  the cited file changed, which side by side is every landing.

The shape
---------

.. mermaid::

   flowchart TD
       ON["You switch a project on: everything queued, or the ones you name, up to 4 at once"]
       PICK{"Your order, from the top: the next entry that waits on nothing?"}
       BACK["A place is empty and some of the batch's own still work: the next task from the backlog"]
       ROOM{"A place free, and the Mac not busy?"}
       SAID{"Has it said which files it changes?"}
       LOOK["It looks first, at its place in the order: which files will it change?"]
       FREE{"Are those files free?"}
       KEPT["Back to its place, its files kept for it"]
       WHOSE{"Is it one of the batch's own?"}
       STAYS["It keeps its place on the queue, for when the project is at one at a time"]
       SELF["It runs by itself, at its place: what works lands first, nothing below starts"]
       RUN["It runs in its own copy and its own window"]
       NEED{"It needs a file another running task holds?"}
       PATCH["It says so, changes its own copy and sends the other task its patch"]
       HEAVY["Tests: one heavy run at a time on the whole Mac"]
       TURN["Its turn to land: takes in the newest main branch"]
       AGAIN["What came in is tested again; what it changed under a verdict is judged again"]
       LAND["It lands and frees its place and its parts"]
       MORE{"Anything of the batch left?"}
       OFF["The project is back at one at a time"]
       ON --> PICK
       PICK -- "yes" --> ROOM
       PICK -- "none can start now" --> BACK
       BACK --> ROOM
       ROOM -- "yes" --> SAID
       ROOM -- "no: wait, and say why" --> PICK
       SAID -- "yes" --> FREE
       SAID -- "not yet" --> LOOK
       LOOK -- "it can say" --> FREE
       SAID -- "it cannot say" --> WHOSE
       LOOK -- "it cannot say" --> WHOSE
       WHOSE -- "yes" --> SELF
       WHOSE -- "no, it came from the backlog to fill a gap" --> STAYS
       STAYS --> PICK
       FREE -- "yes" --> RUN
       FREE -- "no" --> KEPT
       KEPT --> PICK
       SELF --> HEAVY
       RUN --> NEED
       NEED -- "yes" --> PATCH
       PATCH --> HEAVY
       NEED -- "no" --> HEAVY
       HEAVY --> TURN
       TURN --> AGAIN
       AGAIN --> LAND
       LAND --> MORE
       MORE -- "yes" --> PICK
       MORE -- "no" --> OFF

Several entries are in the middle of this at once. An entry that asks you something
or is stuck stays where it is, with its place and its parts, and the rest go round
it (:ref:`ruling 6 <adr-046-ruling-6>`).

What was open, and where it is answered
---------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 62 38

   * - The question
     - Answer
   * - What a batch is and how it is marked
     - rulings 7 and 16, :need:`DEC_ADR_046_D4`, :need:`DEC_ADR_046_D22`
   * - What a part is, who declares it, and the entries queued before
     - :need:`DEC_ADR_046_D1`, :need:`DEC_ADR_046_D2`
   * - What may never move, and how a change of order shows
     - rulings 4, 9 and 19, :need:`DEC_ADR_046_D5`
   * - How the Mac is measured, the limit, which runs are heavy
     - rulings 10 and 17, :need:`DEC_ADR_046_D18`, :need:`DEC_ADR_046_D19`
   * - How shared files, numbers, records and generated files are changed by several
     - rulings 8, 12 and 13, :need:`DEC_ADR_046_D3`, :need:`DEC_ADR_046_D11` to
       :need:`DEC_ADR_046_D15`
   * - In which order work lands, and work built on an older main branch
     - :need:`DEC_ADR_046_D16`, :need:`DEC_ADR_046_D17`
   * - What an entry does that waits for a stuck or asking one
     - ruling 6, :need:`DEC_ADR_046_D6`
   * - How the ledger follows several starts, and how a hand-over picks beside others
     - :need:`DEC_ADR_046_D7`, :need:`DEC_ADR_046_D8`
   * - Whether switching it on asks for the passkey
     - ruling 11, :need:`DEC_ADR_046_D10`
   * - "One Claude session per task" and "only the user pauses"
     - :need:`DEC_ADR_046_D7`, :need:`DEC_ADR_046_D6`
