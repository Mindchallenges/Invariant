ADR-046: Increments (continued) to Alternatives rejected
========================================================

**Increment 8 makes IDEA_098 done,** and with it the ADR-045 entries that wait for that
item can start. The proof is a rehearsal, ``tests/test_adr_046_rehearsal.py``: a real
repository, a real state root and invariant's own commands, with a small program in place
of each Claude window. Nine entries of the batch and four from the backlog, with a limit of
four: two that need one file, a third that comes to need a file of the second's, one that
waits for another, one that says nothing and stands above some that did, one that cannot say
and runs by itself while another asks, one that asks the user and is answered late, one that
dies, and one whose bug and idea are filed while another files too; and of the backlog's, one
that is kept, one that is put back and starts later, one that cannot say, and one that is
never reached. It holds the whole of IDEA_098's acceptance to account: never more than four,
no number twice, no write lost, no place lost for saying nothing, each landing over the tree
it was tested on, and one at a time again at the end. It costs no usage. The user's first
real batch is looked at afterwards, and what it shows is filed.

**Why the patch comes before the batch.** Without it a batch would run, and the first two
tasks that need one file would have no answer but to stop, at night, with nobody there. It
costs one increment of waiting.

**Which of these could run side by side,** were there a mode to run them: 1 beside 2, 3, 4
or 5; 2 beside 1, 4 or 5; 3 beside 1 or 4; 4 beside 1, 2, 3, 5 or 6. There is none until 8, so
they run one by one in the table's order. If one is held up, any that waits for nothing may
go ahead.

.. dec:: ADR-046 increment 4 as built: lists in the ledger, and each function told which start it is about
   :id: DEC_ADR_046_I4
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CMD_ORACLE

   :need:`DEC_ADR_046_D8` and the page's half of :need:`DEC_ADR_046_D21` (2026-12-23).
   *The design pass's readings*, each the increment's:

   - **The conversion** is made on every read, in memory, and written with the next write
     that would have been made anyway, so no reader writes for it. A ledger without
     ``version`` counts as version 1, as it always did. A list that is there already is
     kept, whatever the version says. Any version but 1 and 2 is refused.
   - **``tried``** is ``{"entries": {"Q7": 1}, "failed": 0}``. A start that binds drops
     its own entry's count and ends the row of failures; the other entries keep theirs.
     The user's own start and ``oracle chain resume`` drop all of it, as before.
   - **Parts are not written yet.** An entry has no such field before increment 3 and
     nothing reads it off a start before increments 7 and 8. A start keeps every key it
     carries, so those add it without another version.
   - **Two landed windows** are both followed to their end. Version 1 forgot the first
     when a second task landed before its window had closed.
   - **"Asks or is stuck"** on the page is a task filed under Needs you there, or one whose
     window nothing reopens. Only one filed under Working is running; whatever else is
     neither reopening nor just starting may need a look, and is never said to go on. The
     fold is the queue's: three like cards, then "Show <n> more" in place.
   - **What D8's table leaves out,** and changes too: ``chainstep.resume`` renews the
     tries of every start; ``drop_done``, ``settled_inputs``, ``start_now`` and the
     settling of entries nobody follows find a start by its entry, its session or its id;
     ``oracle/webpage`` draws the cards. ``_succeeded`` asked for a later start *that had
     bound another session*, and its sentence now says the entry was started again.
   - **What it names and needs no change:** ``cli/session_next`` hands its session to
     ``session_start`` already, and ``oracle next`` reads counts only.
   - **An older build** still in memory refuses version 2 and starts nothing until it has
     restarted itself (BUG_089). Going back to version 1 is by hand.

.. _adr-046-older-steps:

The parts of the seven older steps
----------------------------------

Read from their records, for increment 3 to check against the code and set. Paths under
``src/invariant/``.

.. list-table::
   :header-rows: 1
   :widths: 30 58 12

   * - Step
     - Parts
     - Waits (of ADR-044)
   * - ADR-044 increment 1, the routes
     - ``core/routes.py``, ``core/blocked.py``, ``core/guidelines.py``, ``core/verdicts.py``,
       ``core/rules.py``, ``domains/guidelines.py``, ``domains/pipeline.py``
     - none
   * - ADR-044 increment 2, the engine's own gates
     - ``core/rules.py``, ``core/routes.py``, ``core/blocked.py``, ``hosts/claude_code.py``,
       ``data/agents/``
     - 1
   * - ADR-044 increment 3, a rule's own sentence
     - ``core/guidelines.py``, ``core/rules.py``, ``domains/guidelines.py``
     - 1
   * - ADR-044 increment 4, the choices of a signature
     - ``core/signing.py``, ``core/signingstore.py``, ``domains/signing.py``,
       ``oracle/signing.py``, ``data/agents/``
     - 1
   * - ADR-044 increment 5, the choices of a stuck session
     - ``oracle/gates.py``, ``core/blocked.py``, ``oracle/talk.py``
     - 2, 4
   * - ADR-044 increment 6, the signed forced advance
     - ``core/rulings.py``, ``core/rules.py``, ``core/routes.py``, ``core/signing.py``,
       ``domains/signing.py``, ``domains/pipeline.py``, ``cli/commands/pipeline/``,
       ``data/agents/``
     - 2, 4
   * - ADR-041 increment 8, explicit build and lint commands
     - ``core/home.py``, ``core/questionnaire.py``, ``core/rules.py``, ``core/guidelines.py``,
       ``domains/guidelines.py``, ``adapters/dart_markers.py``, ``cli/commands/configure/``,
       ``data/profiles/``
     - none

By this table the seven alone seldom run more than two at a time: five of them change
``core/rules.py``. The pairs are ADR-044's 3 with 4 or 5, 5 with 6, and ADR-041's with
ADR-044's 4 or 5. With IDEA_098 done, ADR-045's first two increments can join the same
batch and run beside each other; its three lanes come after its fourth.

Consequences
------------

- With nothing switched on a project works as today, with five differences: numbers are
  taken from a counter; heavy runs of all projects wait for each other; an agent's own test,
  coverage or build command is refused and pointed to the two ways that wait their turn; a
  landing holds a turn; and a landing that took in other work tests and judges what that moved.
- The user sees at any time why an entry is not running, in words, without a queue that was
  rearranged behind their back.
- A batch may finish backlog tasks nobody picked, in gaps that would be empty. A look at one
  that is put back costs a few minutes once, and its files stay known.
- A question left open stops only what depends on it. The price is its place among the four.
- Up to four tasks use the week's allowance at once. The hold at its limit stops new starts,
  not running ones.
- A task may land another task's change. The commit says so, and it was judged where it
  landed.
- Declaring too much costs speed, declaring too little costs a patch. Neither costs work.
- **Limit.** How much runs together depends on how the work was cut. A row of steps that each
  need the one before stays a row.
- Not saying which files a task changes costs its place nothing. It costs some minutes, in which
  nothing below it starts, and a task that cannot say costs what could have run beside it.
- **Limit.** A backlog task that was kept holds its place until it lands, so one of the batch's
  own that becomes ready meanwhile may wait for a place, never for a file; and an entry that
  runs by itself waits for it too, while it works.
- **Limit.** An entry that runs by itself is not quite alone when another task is stuck or the
  user works by hand. The guard and the patch stand between them, as between any two tasks.
- **Limit.** A look is a guess made before the design. What it missed is found by the guard.
- **Limit.** The check on heavy runs reads one shell call. A script or a make target that
  starts tests, a command that differs from the configured one, a run by hand in a terminal,
  and a program that is no agent's pass it. The measurement before a start sees their weight.
- **Limit.** The guard sees what goes through the host's edit tools; the shell is caught at the
  landing.
- **Limit.** The engine keeps tasks from writing the same place. It cannot tell that two
  changes in different places contradict each other; the tests and the judge can.
- **Limit.** One Mac. Two Macs that work on one project do not see each other's batch,
  numbers or turns.

Alternatives rejected
---------------------

- **Always side by side,** with a limit of one as the normal way. One switch fewer, but the
  user ruled that one at a time stays normal (ruling 1), and a limit would be a setting that
  stays on.
- **Every backlog task in the batch,** by the letter of ruling 7. On 2026-12-23 that was 92
  more entries on 59. The batch would last for weeks and an urgent task queued tonight would
  wait behind all of them. Ruling 16 settles it.
- **Looking at all backlog tasks in one go,** by a session of its own. Nobody building them
  would have read the code for it, most looks would be old when their turn comes, and one
  Claude session would do the first step of many tasks.
- **Entries that say nothing at the end,** as ruling 9 had it. They would have paid for what whoever
  queued them left out. Ruling 19 ended it.
- **No declared parts: start and see who collides.** Work would be thrown away at the end,
  after it was paid for. Ruling 3 asks to be sure first.
- **Let git judge the overlap** by merging every pair of branches as they grow. It sees lines,
  not things such as a simulator, and only once both tasks have been written.
- **One integration branch** all tasks of a batch land on, tested once at the end. One red test
  would hold everybody's work, and what fails could belong to anyone. Each task lands alone, as
  today.
- **A worker of its own that applies all patches,** as a fifth session. Ruling 12 gives the job
  to the task that has the file open and knows why it changes.
- **The second task waits until the first has landed,** in place of a patch. Simple, and it
  loses the hours the mode is for. Two tasks that need a file of each other would wait for ever.
- **Changing the queue's order for real.** The user's order would be lost, and a second batch
  would begin from the first one's leftovers.
- **Numbers given at the landing,** a stand-in until then. Every mention of the item in code,
  commits and records would have to be rewritten.
