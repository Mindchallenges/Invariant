.. _adr-046:

ADR-046 — A project's queue can run tasks side by side for a batch, only when it is sure they do not meet
=========================================================================================================

.. dec:: A project's queue can run tasks side by side for a batch, only when it is sure they do not meet
   :id: DEC_ADR_046
   :status: accepted
   :amends: DEC_ADR_012_D5, DEC_ADR_018_D7, DEC_ADR_027_D5, DEC_ADR_027_D13, DEC_ADR_027_D14, DEC_ADR_027_D15, DEC_ADR_027_D74, DEC_ADR_038_D4, DEC_ADR_038_D6, DEC_ADR_038_D8, DEC_ADR_038_D11, DEC_ADR_038_D12, DEC_ADR_038_D18, DEC_ADR_038_D21, DEC_ADR_038_D22, DEC_ADR_042_D10, DEC_ADR_042_D11, DEC_ADR_042_D13, DEC_ADR_045_D8, DEC_ADR_045_D17
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_STARTPOLICY, COMP_CORE_QUEUE, COMP_CORE_ITEMS, COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_DOMAINS_QUEUE, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_DOCS, COMP_DOMAINS_WORKITEM, COMP_HOSTS_CLAUDE_CODE, COMP_CLI_SESSION_NEXT, COMP_CMD_QUEUE, COMP_CMD_SESSION, COMP_CMD_PIPELINE, COMP_CMD_ORACLE, COMP_DATA_AGENTS

   - **Status:** Accepted (2026-12-23, :ref:`ruling 18 <adr-046-ruling-18>`).
     Rulings 1 to 19 are the user's. The decisions fill in what the rulings leave
     open: each is a *design reading* the user may overrule, except where it
     repeats a ruling. No question is open. Nothing is built by the session that
     writes this record: its 8 increments are each a session of their own.
   - **Date:** 2026-12-23
   - **Backlog:** :need:`IDEA_098` (high, T1), built before the increments of
     :need:`DEC_ADR_045`. Carries :need:`BUG_108`, :need:`BUG_205` and the second
     increment of :need:`DEC_ADR_036` (:need:`IDEA_081`).
   - **Amends,** only while a batch is on unless it says otherwise:

     - One task at a time per project, and what follows one start only:
       :need:`DEC_ADR_027_D5`, :need:`DEC_ADR_027_D13`,
       :need:`DEC_ADR_027_D15`, :need:`DEC_ADR_027_D74`.
     - The chain ledger's shape, always: :need:`DEC_ADR_027_D14`,
       :need:`DEC_ADR_038_D22`.
     - The hand-over and the idle start: :need:`DEC_ADR_038_D4`,
       :need:`DEC_ADR_038_D6`, :need:`DEC_ADR_038_D8`,
       :need:`DEC_ADR_038_D21`, :need:`DEC_ADR_042_D10`,
       :need:`DEC_ADR_042_D11`.
     - What a loop, a wait and other work hold: :need:`DEC_ADR_038_D11`,
       :need:`DEC_ADR_038_D12`, :need:`DEC_ADR_038_D18`.
     - Numbers, always: :need:`DEC_ADR_018_D7`. When a verdict goes stale,
       always: :need:`DEC_ADR_012_D5`. Where the reader of a shell call's first
       words lives, always: :need:`DEC_ADR_042_D13`.
     - The new app: :need:`DEC_ADR_045_D8` and :need:`DEC_ADR_045_D17` gain
       the switch.

     A note on each names this record.
   - **Related:** ADR-010 (scoped tests, :need:`DEC_ADR_010_D10`), ADR-014 (the
     docs lock), ADR-035 (the queue in a data store), ADR-036 (a backlog write is
     committed as it is made), ADR-037 (signing), ADR-045
     (:ref:`which of its increments could run side by side <adr-045-parallel>`;
     several running stops on a line, :need:`DEC_ADR_045_D3`), :need:`BUG_107`,
     :need:`BUG_156`.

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

Rulings
-------

All are the user's, of 2026-12-23: 1 to 6 given in session 25609251, 7 to 19 in
session f7b4dc3a. 7 to 15 followed a drawing of the process, 16 to 18 this record as
first written, 19 the look that 16 asked for.

.. _adr-046-ruling-1:

**Ruling 1 — one at a time stays normal.** With nothing switched on, a project runs
one task at a time, as today.

.. _adr-046-ruling-2:

**Ruling 2 — switched on per project, for a batch.** The user switches one project
to parallel for a batch. The others stay as they are. When the batch is done the
project goes back to one at a time by itself.

.. _adr-046-ruling-3:

**Ruling 3 — together only when it is sure.** Each entry says beforehand which parts
it changes. Entries run together only when none of their parts overlap and none
waits for another. An entry that declares nothing runs alone. *Amended by*
:ref:`ruling 19 <adr-046-ruling-19>`: it looks first, and runs alone only if it cannot
say which parts it changes.

.. _adr-046-ruling-4:

**Ruling 4 — the order may change for it.** The orchestrator may change the order or
the priority of entries that conflict, so that more can run in parallel.

.. _adr-046-ruling-5:

**Ruling 5 — as many as the Mac can take,** under a limit the user sets. Heavy test
runs wait for each other.

.. _adr-046-ruling-6:

**Ruling 6 — the others go on.** An entry that is stuck, or asks the user something,
keeps its place, and the others go on.

.. _adr-046-ruling-7:

**Ruling 7 — what a batch is** (2026-12-23, session f7b4dc3a). Everything queued at
the moment it is switched on, or the entries the user names. Something queued later
is not in it and runs after the batch, unless the user adds it or an entry of the
batch waits on it. The batch ends when its last entry is finished, and the project
is back at one at a time by itself.

.. _adr-046-ruling-8:

**Ruling 8 — common files** (2026-12-23, session f7b4dc3a). The project keeps a short
list of common files (here the backlog, the architecture pages and the one big
command file) that do not count as overlap. Each task takes in the newest version
before it lands. If both changed the same lines, the later one sorts it out and runs
its tests again. All other files stay strict.

.. _adr-046-ruling-9:

**Ruling 9 — an entry that must run alone** (2026-12-23, session f7b4dc3a), because it
declared no parts, runs after the side-by-side ones, at the end of the batch;
earlier if another entry waits for it. The queue shows that it was moved and why. A
place the user gave an entry stays. *Amended by* :ref:`ruling 19 <adr-046-ruling-19>`: an
entry keeps its place whatever it said, looks first, and if it must run alone does so at
its place, not at the end.

.. _adr-046-ruling-10:

**Ruling 10 — four at once** (2026-12-23, session f7b4dc3a) is the limit by default.
Another number can be given each time a batch is switched on. The Mac is measured
before each start, and nothing starts while it is busy.

.. _adr-046-ruling-11:

**Ruling 11 — the passkey** (2026-12-23, session f7b4dc3a), in the user's words:
"Passkey is required if a user wants to do it through Oracle." So a switch-on
through the oracle is signed. At the Mac's terminal it is a command without a
passkey.

.. _adr-046-ruling-12:

**Ruling 12 — shared code between running tasks** (2026-12-23, session f7b4dc3a), in
the user's words: "regarding the shared code between different parallel tasks, I
think we can consider having a common worker, and then one of the file like windows
that touch that file first should take care of the other sessions changes as well.
Basically, the other session informs that I need to change one of your files, or
this is my patch, and one session will apply it and they will merge together."

The reading the user confirmed ("Yes, like this"): the task that changed the file
first (A) owns it. The other (B) makes its change in its own copy, keeps working and
testing, and sends A the patch. A applies it, runs its own tests and lands both. B
takes in the newest main branch, where its patch already is, and lands after A. If A
cannot take it (it does not fit, or A is already landing), A says why and B lands it
itself after A.

.. _adr-046-ruling-13:

**Ruling 13 — the same the other way round** (2026-12-23, session f7b4dc3a). If A later
needs a file of B's, A takes that file over too: the task asked first stays the
worker for everything the two share. B sends A its changes to that file, A lands
all, then B. The order never turns round.

.. _adr-046-ruling-14:

**Ruling 14 — small now, full in the new app** (2026-12-23, session f7b4dc3a). Now, a
command on the Mac switches it on, and the present page lists the running tasks and
nothing more. The switch as a button comes with the new app (:need:`DEC_ADR_045`).
The present page gets no new surface, so no mockup is owed for it.

.. _adr-046-ruling-15:

**Ruling 15 — at the very front** (2026-12-23, session f7b4dc3a). The increments that
build this go to the front of the queue, ahead of ADR-044's increments, ADR-041's
increment 8 and ADR-045's. Those seven older steps then run in the first batch.

.. _adr-046-ruling-16:

**Ruling 16 — tasks that came from the backlog by themselves** (2026-12-23, session
f7b4dc3a). Asked whether "everything queued" takes them in, since none of them says
what it changes, the user said: "as you recommended, only when I'm naming them, or in
case you run out of the tasks, you run each of them, and then within a small job at the
beginning, you identify which files they may touch, and then you decide to keep them or
like put them back in the queue."

Asked how long a batch goes on taking them, the user chose "Only fill free places": they
are taken while some of the batch's own tasks still run and a place is empty that none
of the batch's own can take. When the batch's own tasks are finished no new one is
taken, and the project is back at one at a time.

.. _adr-046-ruling-17:

**Ruling 17 — heavy test runs take turns always** (2026-12-23, session f7b4dc3a), for all
projects on the Mac, in a batch or not.

.. _adr-046-ruling-18:

**Ruling 18 — acceptance** (2026-12-23, session f7b4dc3a). The record is accepted. It
lands on the main branch without a push, its eight increments go to the very front of the
queue, each a session of its own, and the first starts by itself after this session.

.. _adr-046-ruling-19:

**Ruling 19 — missing information costs no task its place** (2026-12-23, session
f7b4dc3a). Asked whether a task that the user or a session queued without saying its files
also gets a look, the user said: "Yes, look first and never deprioritize a task from the
queue because of missing information." It amends :ref:`ruling 3 <adr-046-ruling-3>` in its
last sentence, and :ref:`ruling 9 <adr-046-ruling-9>`.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/MUWvTdczkQJamdJTBr236V (the drawing of
the process the user saw before rulings 7 to 15).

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

Decisions
---------

What runs together
~~~~~~~~~~~~~~~~~~

.. dec:: Ruling 3: a part is a file, a folder or a named thing, and two parts overlap when one could hold the other
   :id: DEC_ADR_046_D1
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE

   - **A part** is written in one of four ways, relative to the repository:

     .. list-table::
        :header-rows: 1
        :widths: 38 62

        * - Written
          - Means
        * - ``src/app/store.py``
          - that file, there already or not yet
        * - ``src/app/reports/``
          - that folder and all in it
        * - ``src/app/report_*.py``
          - every file the pattern could name
        * - ``thing:simulator``
          - something that is not a file and that only one task can use: a
            simulator, a device, a port. The same word is the same thing

   - **Overlap** is judged on the safe side. Two paths overlap when they are the
     same, or one is a folder over the other. A pattern counts as everything that
     begins with its text before the first ``*``, ``?`` or ``[``. So two patterns
     may be called overlapping though no file is in both, never the other way
     round. Upper and lower case are the same, as they are on a Mac's disk. A thing
     overlaps only itself.
   - **Refused:** an absolute path, one that leaves the
     repository, and a pattern over the whole repository. An entry that changes
     everything says so with ``--unknown`` (:need:`DEC_ADR_046_D2`).
   - **No component ids.** An architecture component could stand for its files, but
     no record says which files a component has: its need holds a title and links.
     Writing that map for this would be a second place to keep true, so a part is a
     path. If the documents ever hold the map, a fifth way can be added.
   - **Tests are parts too,** where it is known which. A test file nobody named is
     held by the task that changes it first (:need:`DEC_ADR_046_D13`).
   - ``core/parts`` (new, Entities) owns the spelling, the checks and
     ``overlap(parts, parts, common)``. All of it is pure.

.. dec:: Parts are declared on the queue entry by whoever queues it, and the entries already queued get theirs from the records
   :id: DEC_ADR_046_D2
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CMD_QUEUE, COMP_DATA_AGENTS

   - **On the entry:** ``parts``, a list, left out while unset, as ``waits_on`` is.
     An older build keeps it (BUG_061's contract). An entry without it keeps its place
     and looks first (:need:`DEC_ADR_046_D22`).
   - **The commands:** ``invariant queue add ... --parts <part>`` (repeatable, or
     with commas) and ``invariant queue parts Q5 <part>... | --clear``, which
     replaces the whole list of an entry still queued. ``queue list`` shows them.
     ``--unknown --why "<line>"`` in place of parts is for an entry of which it is known
     that nobody can say it, such as one that changes everything: it is kept as
     ``looked``, needs no look and runs by itself at its place. Each is checked as a
     brief is (one line, scanned for private content). A path that no file or folder
     answers to is said, not refused: the file may be new.
   - **Who declares.** Whoever queues the entry: a person, or the session that
     designed the work. A record's table of increments has a column for the parts,
     as this one's does, and the reviewer's ``THEN:`` line takes ``| parts ...`` as
     it takes ``| waits-on ...``. The agents' templates say so once.
   - **Entries queued before.** The increment that builds this (3) sets them with
     the command, from ADR-045's :ref:`table <adr-045-parallel>`, from the table
     :ref:`below <adr-046-older-steps>` for the seven older steps, and leaves out
     what no record states. It reads each against the code first.
   - **An entry from the backlog's mirror** has none. A backlog item gets no field for
     it: which files a task changes is known when somebody looks at the work, not when
     it is filed.
   - **What nobody said, the task finds out.** The session of an entry with no parts,
     whoever queued it, looks first and declares them itself, with ``invariant session
     parts`` (:need:`DEC_ADR_046_D22`), the one way parts are set on an entry already
     started.
   - **A declaration is a promise, not a wall.** What a task really changes is
     watched while it runs (:need:`DEC_ADR_046_D13`).

.. dec:: Ruling 8: the list of common files, what is on it by itself and what this project adds
   :id: DEC_ADR_046_D3
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_MANIFEST, COMP_MANIFEST_FILE, COMP_CORE_QUEUE

   - **On it in every project,** read from the configuration it has already:

     - the backlog's file or folder (``items.path``, ``items.closed_path``);
     - the architecture pages (``paths.docs``) and the decision records' folder;
     - what invariant writes itself: the rendered agents, the rules page, the
       checklist, the block in the instruction files, the plan page;
     - records that only grow: the log of signed rulings, the sweeps' records.
   - **A project adds its own** with ``oracle.chain.common_files``, a list of parts,
     empty by default. This project adds ``src/invariant/cli/main.py``, which 29 of 99
     commits changed: it holds every command.
   - **What was measured and stays strict:** ``oracle/panel.py`` (20 of 99),
     ``core/rules.py`` (18), ``core/manifest.py`` (16), ``oracle/webpage.py`` (15).
     The last goes with ADR-045. The others hold logic that two tasks can break for
     each other without touching the same line. A finished batch says
     which file made how many entries wait (:need:`DEC_ADR_046_D4`), so the list
     grows from what was seen.
   - **Never common:** the ruleset, the baseline, the configuration. A change to
     what every task is judged by is strict.
   - **Common does not mean unguarded.** Two tasks that changed the same lines meet
     at the rebase (:need:`DEC_ADR_046_D16`). A file invariant writes is written
     again, never merged by hand.
   - **A task that rewrites a common file** (splits it, moves half of it) is queued with
     ``--unknown`` and runs by itself.

The batch
~~~~~~~~~

.. dec:: Rulings 2 and 7: the batch is a record on the chain ledger, a fixed list of entries that empties
   :id: DEC_ADR_046_D4
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_CMD_ORACLE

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
          SideBySide --> Winding: its last own entry is finished, a backlog task still runs
          SideBySide --> Winding: you switch it off
          Winding --> Normal: the running ones have landed

   - **Where.** ``batch`` beside the project's starts on the chain ledger: the
     entries by id, the limit, since when, how it was switched on (at the Mac, or
     signed by whom, with the signed record) and, for each entry passed over, why.
     Not on the queue, which others may share, and not a setting: a batch is an
     event of this Mac.
   - **What is in it.** The entries still queued at that moment, or those named. An
     entry of the batch that waits on a queued entry outside it brings that entry
     in, and what that one waits on; a wait on a work item brings in the entry that
     serves the item. Left out, and said: a proposal, since only the user starts
     one.
   - **An entry that came from the backlog by itself** is the batch's own only when it is
     named, or when an entry of the batch waits on it. The others may fill free places
     while the batch's own run (:ref:`ruling 16 <adr-046-ruling-16>`,
     :need:`DEC_ADR_046_D22`). They are never on the batch's list, so they never make it
     longer.
   - **Queued later:** not in it. It joins when an entry of the batch comes to wait
     on it, or with ``--add``. Everything else that was queued outside the batch waits
     until it is over.
   - **An entry leaves the batch** when it is done, has failed or was taken off the
     queue. One that goes back to the queue (yielded, or a bug proven first and
     fixed next) is still in it. A failed one is said as today, and what can now
     never start is failed with its reason, as :need:`DEC_ADR_027_D78` says.
   - **It ends** when none of its own entries is left. A task from the backlog that still
     runs then finishes, keeping its parts and the guard; nothing starts beside it, and
     after it the project is at one at a time. That is today's rule over a longer list,
     so nobody has to do anything. It also ends when nothing of it runs and
     what is left waits on work that is in no queue, or is held by a loop: nothing
     could start in it any more. Those entries stay queued, and the notice names
     them. One notice says the batch is over, how many landed and which file made
     entries wait.
   - **It survives** the watcher's restart and the Mac's, since it is on disk. After a
     reboot each start's window is reopened by its own tries
     (:need:`DEC_ADR_038_D19`), one a minute. A ledger that was deleted means one at
     a time, the safe side.
   - The last ten finished batches stay on the ledger, so that "did it ever pass its
     limit" has an answer.

.. dec:: Rulings 3, 4, 9 and 19: the queue is walked in its own order, everything that can run is started, and every entry passed over says why
   :id: DEC_ADR_046_D5
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_038_D4, DEC_ADR_038_D11, DEC_ADR_038_D12
   :affects: COMP_ORACLE_CHAIN, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE

   ``oracle/batch`` (new) answers one question: given the queue, the batch, what
   runs, and the common files, which entry starts next, and why was each one before
   it passed over. It walks the batch's own queued entries from the top. The first line
   that holds decides:

   .. list-table::
      :header-rows: 1
      :widths: 34 26 40

      * - The entry
        - Then
        - What is said
      * - is held by a loop of waits
        - passed over
        - the loop and the wait to drop, as :need:`DEC_ADR_038_D13`
      * - waits on something not finished
        - passed over
        - "waits on Parts on queue entries, which is running"
      * - stands below one that is looking now
        - starts, if it is to look as well; else waits for that answer, some minutes
        - "next, after The Sphinx theme, which is looking at its files"
      * - has not said which files it changes
        - looks, if there is a place and room (:need:`DEC_ADR_046_D22`)
        - "looking which files it changes"
      * - has looked and cannot say
        - nothing below it starts; it starts as soon as no other task works
        - "next, by itself, when The ledger follows several starts has landed"
      * - overlaps a part of a running task, or a file one has changed
        - passed over, and its parts are **kept for it**
        - "waits for Numbers without doubles, which is changing core/items.py"
      * - overlaps a part kept for an entry above it
        - passed over
        - "core/items.py is kept for the entry above"
      * - none of these
        - starts, if there is a place and room
        - nothing, or what it went ahead of

   - **Nobody is overtaken for ever.** An entry that is ready but finds a part taken
     keeps its parts free of everything below it, so it runs next. One exception:
     while the running task that blocks it is itself stuck or asking, nothing is
     kept for it, or one unanswered question would stop entry after entry against
     ruling 6. A batch does not grow by itself, so even then it comes to its turn.
   - **Saying nothing costs no place** (:ref:`ruling 19 <adr-046-ruling-19>`). An entry with no
     parts looks when the walk reaches it, ahead of lower ones that did declare. If its files
     are free it goes on beside the others. If one is taken it goes back to its place, and
     from that same write on its parts are kept for it as for any other. No text gives
     missing information as the reason for a later start.
   - **When a place stays free** because none of the batch's own can start, a task from
     the backlog may fill it (:need:`DEC_ADR_046_D22`).
   - **By itself** is what an entry runs that cannot say its files. The walk stops at it:
     nothing below it starts, no task from the backlog either, until those that work have
     landed. Then it runs, and then the rest go on. It waits only for tasks that work:

     - *A running task that is stuck or asks the user* is not waited for. It changes nothing
       meanwhile and its files are known, so the entry starts beside it, and the guard
       (:need:`DEC_ADR_046_D13`) keeps those files. So one open question neither stops the
       batch nor makes this entry wait for ever, and nobody is let past it.
     - *When it asks or is stuck itself,* the others go on around the files it has changed so
       far, by ruling 6. Once it works again nothing new starts until it has landed; those
       that started stay, all under the guard.
     - *As soon as it knows its files,* after its design as a rule, it says them with
       ``session parts`` and is a task like the others: the walk goes on at once.
   - **The order on the queue is not rewritten.** What moved is only when an entry
     starts. The reason stands beside the entry in ``oracle chain status`` and
     ``queue list`` for as long as it is passed over, and in the first prompt of an
     entry that went ahead of others (:need:`DEC_ADR_038_D14`).
   - **What never moves:** the entry's rank; a wait; and, but for the exception above, the
     order of two entries that overlap. A place the user gave needs no mark of its own, since
     every entry keeps the one it has.
   - **What stays as it is:** a bug is proven before it is fixed; an entry's model and
     its signature; a proposal starts only by hand; the weekly allowance, the caps and
     the hours hold every start of a batch as they hold a hand-over.
   - **A loop** stops the whole chain today, so that nothing unrelated starts silently
     in place of the head (:ref:`ADR-038 ruling 14 <adr-038-ruling-14>`). In a batch
     nothing is silent and the others go on by ruling 6, so a loop holds its own
     entries and what waits into it. When the batch is over the old hold stands
     again. Starting a dependency out of rank (:need:`DEC_ADR_038_D12`) is not needed
     here: it is in the batch and is reached by itself.

.. dec:: Ruling 6: what an entry holds while it asks, is stuck or has lost its window
   :id: DEC_ADR_046_D6
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP

   - It keeps its place among the four and its parts. So it holds back the entries
     that wait on it and those that overlap its parts. Nothing else: an entry that runs
     by itself does not wait for it either (:need:`DEC_ADR_046_D5`).
   - **Not chosen:** giving its place away while it waits. When the answer comes there
     would be five.
   - It gives up a turn: a session that reports that it needs the user, or is stuck,
     gives back its turn to land (:need:`DEC_ADR_046_D16`). A heavy run ends by
     itself.
   - **All places taken by such entries:** nothing starts, and that is said once, with
     a sound: "All 4 tasks of Example wait for you". It is not a pause.
   - Only the user pauses (:ref:`ADR-038 ruling 8 <adr-038-ruling-8>`). A pause starts
     nothing new; the running ones finish and land. The batch stays, and a resume goes
     on with it.
   - An open question keeps the health check away, as :need:`DEC_ADR_045_D21` will
     have it.

.. dec:: Who starts the next one: a finished session fills its own place, the oracle the others
   :id: DEC_ADR_046_D7
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_038_D6, DEC_ADR_038_D8, DEC_ADR_038_D21, DEC_ADR_042_D10, DEC_ADR_042_D11
   :affects: COMP_CLI_SESSION_NEXT, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_STARTPOLICY, COMP_ORACLE_CHAINVIEW, COMP_CMD_ORACLE

   - **The hand-over stays** (:ref:`ADR-038 ruling 2 <adr-038-ruling-2>`). A session
     that has landed settles its own entry, asks ``oracle/batch`` for one entry,
     starts it, waits until it is bound and ends its window. It never starts two. What it
     is given may be an entry that looks first, or a task from the backlog that fills the
     place (:need:`DEC_ADR_046_D22`). Where the walk has stopped at an entry that runs by
     itself, it gets that one if no other task works, else nothing.
   - **Nothing for it to start.** While others of the batch run, it ends its window:
     the project still has a session open, which is what ruling 9 of ADR-038 is for.
     The last one of the batch ends the batch in the same write and then behaves as
     today: it hands over to the next entry, one at a time, or keeps its window open.
     Two that finish together are told apart by the ledger's lock: the first sees the
     second still running.
   - **The oracle's step fills the other places.** Each tick (5 seconds), on a project
     with a batch: a place is free, an entry can start, the Mac has room
     (:need:`DEC_ADR_046_D19`), and a fresh look at the project agrees. Then it
     reserves one start under the ledger's lock and opens the window outside it, the
     way it starts an idle chain today. The ten quiet minutes do not apply: the user
     has asked for speed, and the lock keeps the two starters apart.
   - **The step makes one start a minute on the whole Mac,** so that the measurement
     before the next one can see the last one. A hand-over is not held up by this: it
     puts one task in place of one that ended.
   - **A start that does not come up** is judged by its starter's entry in
     ``STARTERS`` as today; the oracle's second try comes after a minute, not ten. The
     tries are counted per entry. Too many entries failed in a row still stop the
     oracle from starting more, and that is said once; what runs goes on. A hand-over
     that failed leaves its place to the step.
   - **A start by hand.** ``oracle chain start --entry Q5`` starts an entry in a batch
     if a place is free and its parts are, else it is refused with what holds it. One
     that has not said its files looks first.
     Without ``--entry`` it is refused: the batch starts by itself, and the page
     offers no Start. ``oracle start-session`` opens a window by hand as ever.
   - **A continuation** (:need:`DEC_ADR_038_D5`) keeps its start, its place, its parts
     and what others sent it. It is the same task in a new window, so "one Claude
     session per task" holds: several tasks, each with one.
   - **A window waiting for work** (:need:`DEC_ADR_038_D8`) is not told of a batch's
     entries. The step starts them; the window stays the user's.

.. dec:: The ledger follows several starts, each on its own; a project with no batch has a list of one
   :id: DEC_ADR_046_D8
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_027_D13, DEC_ADR_027_D14, DEC_ADR_027_D15, DEC_ADR_027_D74, DEC_ADR_038_D18, DEC_ADR_038_D22
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_CLI_SESSION_NEXT, COMP_CMD_ORACLE

   - ``current`` becomes a list of starts and ``landed`` a list of landed windows. A
     start also keeps its entry's parts, from the start or from the end of its look. Each is
     followed, bound, reopened, settled, let go and failed on its own, by the rules
     there are; the code takes the start it is about as an argument, where it reads
     the one there is today. ``tried`` counts the starts of each entry apart, and the
     entries failed in a row for the project.
   - **A landed window** whose session is over holds no place and no part, even while its
     last turn still runs. Without a batch it holds the project until then, as today.
   - **Version 2.** A ledger of version 1 is read as a list of one, or none, and
     written as version 2. A build that knows only version 1 says so and starts
     nothing, as :need:`DEC_ADR_027_D14` has it, so an old and a new build never
     disagree about who runs.
   - **Not in a batch,** a claim is still refused while any start is followed. The
     change is one of shape, and the suite proves that nothing else changed.
   - **Who reads it,** all of them:

     .. list-table::
        :header-rows: 1
        :widths: 36 64

        * - Reader
          - With several
        * - ``chainstep``: following, settling, the health check
          - loops over the starts; a start is found by its session or its id
        * - ``chainstep.session_start`` and what follows it
          - finds the finished session's own start; the claim's id names the new one
        * - ``chainstep._succeeded``
          - asks whether the **same entry** was started again, not whether anything
            was. Today any later start means the job was replaced
        * - ``chainstep.limits``, ``started_today``, the Mac's cap
          - counts every start
        * - ``chainstep.standing``
          - answers for one start; a project is stuck when a start is, running when
            one runs, and says both with a count
        * - ``chainstep.lost_jobs``, and through it the watcher, the list and the page
          - is keyed by project and session already
        * - ``chainstep.yield_start`` and ``oracle chain yield``
          - takes ``--entry`` when more than one start is followed, and lists them
            when it is missing
        * - ``cli``: ``chain status``, ``chain start``, ``oracle next``, the hand-over's
            limits
          - one line per start
        * - ``cli/session_next``
          - its own start, by its session
        * - ``chainview``, ``panel``
          - one card per running task (:need:`DEC_ADR_046_D21`)
        * - ``oracle/lines`` (:need:`DEC_ADR_045_D3`, not built)
          - takes a list from the start

     ``reviews``, ``attach``, ``talk`` and the dashboard read a window's or a
     pipeline's ``current``, another thing by the same name, and do not change.
   - **The queue is read while work runs** in a batch: once a minute, and on the tick a
     place comes free. Without one it is not, as today.

.. dec:: Sessions started by hand and open windows hold only what they have changed
   :id: DEC_ADR_046_D9
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_027_D5
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN

   One at a time holds a project for any live session and any open window. If that
   stood, a window the user left open would stop a batch.

   - **A window with no session** holds nothing. An agent in it may not edit the
     project anyway (``session.isolated_before_edit``).
   - **A live session outside the batch** holds the files it has changed, read from its
     worktree at the switch-on and at each first change after
     (:need:`DEC_ADR_046_D13`). It takes no place among the four, since the limit is
     the batch's; the measurement sees its weight.
   - **It is under the same guard,** both ways: it says when it needs a file of a
     running task, and lands in its turn.
   - **An entry that runs by itself** does not wait for it: a window the user works in for
     days would otherwise stop the batch at that entry. The guard is between them.
   - ``oracle chain parallel`` names them before it asks, so the user can close one
     first.

.. dec:: Rulings 10 and 11: one command switches a batch on, asked at the Mac or signed on the oracle
   :id: DEC_ADR_046_D10
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CMD_ORACLE, COMP_DOMAINS_SIGNING, COMP_ORACLE_CHAINSTEP

   .. code-block:: text

      invariant oracle chain parallel <project> [--entries Q5,Q7-Q9] [--limit 4]
                                      [--to <signer>] [--dry-run] [--json]
      invariant oracle chain parallel <project> --add Q12
      invariant oracle chain parallel <project> --limit 6
      invariant oracle chain parallel <project> --off

   .. list-table::
      :header-rows: 1
      :widths: 40 30 30

      * - What
        - At the Mac's terminal
        - Anywhere else
      * - switch on; add an entry; raise the limit
        - it shows the plan and asks ``[y/N]``
        - the passkey, with ``--to <signer>``
      * - lower the limit; switch off; ``--dry-run``
        - at once
        - at once
      * - pause, resume
        - as today
        - as today

   - **The plan it shows:** the entries in the batch and those that joined through a
     wait; which start first, which look first, which run by themselves at their place, and
     what each of the others waits for; what was left out; how many tasks from the backlog
     may fill free places; the sessions running by hand; the limit; what the Mac measures
     now. ``--dry-run`` shows the same and asks nothing.
   - **At the terminal** no passkey and no name is asked (ruling 11). The question
     needs a real terminal, as every ruling's does (:need:`DEC_ADR_021_D7`), which an
     agent's shell does not give. An agent that makes itself one is not told apart
     from the user, the limit the user accepted in :ref:`ADR-045 ruling 27
     <adr-045-ruling-27>`. The ledger says it was switched on at the Mac.
   - **Signed,** it is an ordinary signing request (:need:`DEC_ADR_037_D1`), so it
     appears on the page as every request does. The plan signed holds the project, the
     entries and the limit; if the queue changed so that the batch would be another
     one, it is another plan. The signed record is kept with the batch on the ledger.
     It writes no file of a project. An agent asks for it only when the user told it
     to switch a batch on.
   - **The limit** is a whole number of at least 2. A number over the Mac's cores is
     refused. It counts per project: two projects in a batch run up to four each, and
     the measurement holds the sum.
   - **Lowering it or switching off** ends nothing: what runs finishes. After ``--off``
     nothing new starts until the last one has landed, which is today's rule over a
     longer list.
   - **While a task already runs,** switching on takes it in as it is: with parts, others
     start beside it now; without, it is told to say its files, and until it has nothing
     starts beside it. It is asked in its next turn, as of a patch.
   - **Refused:** no entry could be in it; a batch is already on (use ``--add``); a
     ledger that cannot be read.

.. dec:: Rulings 16 and 19: a task that has not said its files looks first, at its place, and is kept or put back; a task from the backlog fills a free place
   :id: DEC_ADR_046_D22
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_RULES, COMP_MACHINE_SESSION, COMP_CMD_SESSION

   .. mermaid::

      stateDiagram-v2
          [*] --> Queued: on the queue, its files not said
          Queued --> Looking: its turn comes and a place is free
          Looking --> Building: says its files, all free, keep
          Looking --> Known: says its files, one is taken, back to its place
          Looking --> Unknown: cannot say, back to its place
          Known --> Building: a place and its files are free
          Unknown --> ByItself: its turn, no other task works
          Looking --> ByItself: cannot say, and no other task works
          ByItself --> Building: it knows its files now and says them
          Building --> [*]: it lands
          ByItself --> [*]: it lands

   Everything here is a *design reading* of the two rulings.

   **The look,** for every entry with no parts, whoever queued it.

   - **What it is:** the beginning of the task's own session in its own window, so there is
     still one Claude session per task. The first prompt (``chain.LOOK_PROMPT``, beside the
     ones there are) tells it, in this order: start the session under the usual name; make
     no worktree, no plan and no change yet; read the item, the pages and the code it
     concerns; ask the user nothing; then say once which files it will change. After that
     it holds the ordinary first prompt, to follow if it is kept. It is a start like any
     other: the limit, the Mac's room, the weekly allowance, the caps, the hours, a pause and
     the minute between two starts apply.
   - **The answer** is one command:

     .. code-block:: text

        invariant session parts <part>...
        invariant session parts --unknown --why "<one line>"

     Under the queue's lock and that of ``sharing.json`` it writes the parts on the task's
     own entry, asks whether they are free and, if so, takes them. It then prints one of:

     - *keep:* go on and build. From here it is a running task like the others: it holds
       its parts, is under the guard, sends and takes patches, and lands in its turn;
     - *put back:* which file is taken and by which task. The same write keeps the parts for
       it (:need:`DEC_ADR_046_D5`), ends the session, and tells the agent to stop;
     - *by itself,* to ``--unknown``: go on, if no other task works (one that only looks
       does not count); else put back to its place, where nothing below it starts until it
       has run.

     A task that runs by itself uses the command once more when it knows its files. What is
     free it takes, and for the rest it is told to ask for the patch. Any other second use is
     refused: a file found while building is held by the first change
     (:need:`DEC_ADR_046_D13`). A pattern over the whole repository is refused as ever; such a
     task answers ``--unknown``.
   - **No look costs a place,** though several run at once, one per free place. What the lock
     needs is not one look at a time but answers in the queue's order:

     - an entry below a look that has declared its parts waits until the look has answered,
       or it could take the very file the look is about to name;
     - a look below a look may run, but its answer is decided after the one above it. The
       command waits for that, as for a signature, and is run again if its minutes are over.
       If the one above cannot say its files, those below are put back with theirs known and
       kept, since the one above runs first;
     - a look that has not answered after 15 minutes, or that is stuck, asks or has lost its
       window, is not waited for any longer, by ruling 6. The status then says that it is late.
   - **Nothing is changed before the answer.** The session machine enforces it, not the
     guard: a session that has made no worktree may not edit
     (``session.isolated_before_edit``), and making one has a new entry gate,
     ``session.parts_declared`` (``block``), for a session whose entry is looking. It is
     asked before the worktree is made, and names the command. Which entry a session took
     up is read from its name, as ``session start``'s warning does
     (:need:`DEC_ADR_038_D14`), and from the step once it has seen the window. What an
     agent writes through the shell is not seen, as everywhere.
   - **Put back is the yield there is** (:need:`DEC_ADR_027_D73`). Because the look made no
     worktree, no branch and no plan, its session is work-free. The command abandons it, and
     the step puts the entry back at its place, records the start as ``yielded`` and gives
     the place free. It is no failure and counts towards no bound of failures; the daily
     cap, where one is set, counts it as it counts every start. The window is ended by the
     reaper, as that of every abandoned session is (:ref:`ADR-042 ruling 10
     <adr-042-ruling-10>`); until then it holds nothing. Where windows open in a terminal
     of their own (``host.launch``) the reaper leaves them, and the user closes it. It
     starts no successor: the step fills the place.
   - **Never looked at twice.** The entry now has its parts, which stay on the queue. In
     this batch or any later one it starts without a look, once its files are free. So a
     task that is put back cannot come round again and again. What cannot say its files
     carries ``looked`` with the reason and is not asked again. ``queue parts --clear``
     forgets both.
   - **A bug not proven yet** looks before it is proven. The parts it names are for the
     proof and the fix together, as well as they can be told, and it is held to them in
     both. After the proof its entry goes back to the queue with its parts
     (:need:`DEC_ADR_027_D51`), and the fix starts like any entry that declared.
   - **An item that needs the user's answer first.** The look asks nothing, since others wait
     for it. If the files are clear whatever the answer, it is kept and asks when it designs.
     If they depend on the answer it says ``--unknown``, runs by itself at its place and asks
     then; while it asks, the others go on (:need:`DEC_ADR_046_D5`).

   **Tasks that came from the backlog by themselves** join only by name, through a wait, or to
   fill a free place. That is ruling 16's word about where they come from, not a price for
   what they did not say: with known files they are treated the same.

   - **When.** At least one of the batch's own tasks works (one that only waits for the user
     or is stuck does not count), a place is free, no look is open above, and the walk of
     :need:`DEC_ADR_046_D5` finds nothing of the batch's own to start and has not stopped
     at an entry that runs by itself. Where ``oracle.chain.backlog`` is not ``auto``, none
     starts by itself, as today.
   - **Which.** They come after all of the batch's own and keep their order among each other
     by the rules above. The queue decides, not whether the files are known: the next one
     starts if its files are known and free, looks if they are not known, and is passed over
     with its files kept, against the backlog tasks below it, if one is taken.
   - **The batch's own come first.** A backlog task never takes a part that is held, that
     is kept for one of the batch's own, or that any of the batch's own entries still queued
     names. It fills a gap and makes nobody wait for a file. It does hold its place until
     it lands.
   - **One that cannot say its files** cannot fill a gap beside others, which is all a backlog
     task joins for. It keeps its place on the queue and runs there when the project is at one
     at a time, or in a batch that names it.
   - **When the batch's own are finished,** a look or a task that is running finishes, and
     no other starts. A look then ends as ever, kept if its files are free. The batch is over
     at that moment; what is left is today's rule over a list of one or two
     (:need:`DEC_ADR_046_D4`).
   - **A backlog task the user named,** or that came in because one of the batch waits on
     it, is the batch's own, with the place it has on the queue.

   **No new abstraction.** A look is a mark on a start and a prompt; the choice is part of
   ``oracle/batch``.

What is shared and written by several
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. dec:: A number is taken from one counter per kind that all worktrees share
   :id: DEC_ADR_046_D11
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_018_D7
   :affects: COMP_CORE_ITEMS, COMP_DOMAINS_WORKITEM, COMP_DOMAINS_DOCS, COMP_CORE_STORE

   - **The counter.** ``core/numbers`` (new, Entities) keeps ``numbers.json`` in the
     state root, which every worktree of a repository shares, one line per kind
     (``BUG``, ``IDEA``, a decision record; with the project's prefix). Taking a number
     is one read and one write under ``locks/numbers.lock``: one past the highest of
     the counter, this worktree's files and the base branch's. The caller gets it
     before it writes its page or entry and holds no lock while it writes.
   - **The first time,** when there is no counter, the files of every worktree of the
     repository are read, so numbers given on an unfinished branch count.
   - **Gaps are allowed, using one twice is not.** A write that fails after taking a
     number leaves a gap. ``--dry-run`` takes none.
   - **Two kinds use it:** ``invariant item new``, where ids are numbers (a project
     whose ids are made from titles needs none), and ``invariant docs decision new``.
   - **The queue's numbers need nothing:** its one file, in the store or the main
     checkout, holds the next number and is read and written under one lock in the
     shared state root, whichever worktree asks. The ledger's are safe the same way.
   - **A record kept in a store** has its counter in that store's own git folder, beside
     the docs lock, because several repositories may use it.
   - **Not covered:** a number typed by hand, and another machine or clone. The strict
     documents build refuses an id used twice, and it runs again when documents came in
     from the main branch (:need:`DEC_ADR_046_D17`), so the later one is renamed before
     it lands.
   - It is useful with nothing switched on, so it comes early.

.. dec:: Every record several tasks write, and what keeps each whole
   :id: DEC_ADR_046_D12
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_STORE, COMP_DOMAINS_SESSION, COMP_DOMAINS_WORKITEM, COMP_DOMAINS_QUEUE, COMP_MANIFEST_FILE

   .. list-table::
      :header-rows: 1
      :widths: 26 74

      * - Record
        - With several tasks
      * - A session's record
        - one per session, but several processes write it: hooks, commands, the
          hand-over. Writes can be lost today (:need:`BUG_108`). Increment 1 fixes it,
          in the lane for bugs, proven first
      * - A pipeline's record
        - safe: each write is under its own lock (:need:`BUG_107`)
      * - The queue, its numbers, the plan page
        - safe: one file, one lock, the page written under the same lock. A landing
          writes the page from the queue, never from a branch
      * - The backlog, from a worktree
        - on the task's own branch; the landing brings the versions together. Two new
          entries at the same place are lines to sort out by the later one, as ruling 8
          says
      * - The backlog, in the main checkout
        - under a lock; but a write that is not committed stops the next landing that
          touches the backlog. ADR-036 has the switch that commits each write.
          Increment 2 turns it on here and brings its proof
          (:need:`DEC_ADR_036_D9`, its second increment)
      * - Numbers
        - :need:`DEC_ADR_046_D11`
      * - Decision records, architecture pages
        - on the branch, like the backlog. The list of records gets a line from each:
          both stay
      * - Documents kept in a store
        - the docs lock (:need:`DEC_ADR_014_D5`): a second task waits until the first
          has written its pages, then designs on them. That makes the design phases
          wait for each other, not the code. Unchanged. This project keeps its
          documents in the repository and has no such lock
      * - What invariant writes itself
        - written again after taking in the main branch, never merged by hand
      * - The log of signed rulings, the sweeps' records
        - they only grow: both sides' lines stay
      * - The main checkout
        - one landing at a time (:need:`DEC_ADR_046_D16`)

   **Not chosen:** telling git to keep both sides of a conflict by itself (its "union"
   merge). It suits a list that only grows. In the backlog two edits of one entry
   would both stay and nobody would notice.

When two tasks need the same file
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. dec:: A running task holds its parts and every file it was the first to change, and an edit of a held file is refused until it was asked for
   :id: DEC_ADR_046_D13
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_RULES, COMP_HOSTS_CLAUDE_CODE, COMP_DOMAINS_SESSION

   - **The record.** ``sharing.json`` in the project's shared state root: whether a
     batch is on, for each live session its parts and the files it has changed, which
     session lands after which, and what was asked and offered. One lock covers all of
     it. ``core/sharing`` (new, Entities) judges it, ``domains/sharing`` (new, Use
     Cases) writes it. The switch-on, a start and a landing write it through a hand
     the CLI gives the chain step, since the oracle writes no record of a project
     (:need:`DEC_ADR_027_D9`).
   - **Who holds a file,** the first that is true:

     1. the running task whose declared parts it is under. It said beforehand that it
        changes it, so it counts as the first there though it has not begun;
     2. the live session that changed it first;
     3. nobody. Then the session that edits it now holds it from now on, and entries
        that would start later see it as taken.

     A common file is held by nobody. "Declared counts as changed first" is this
     record's reading of ruling 12, whose words speak of the first change.
   - **A start takes its parts here too.** Reserving an entry with parts notes them in the
     same locked write that finds them free, and so does a look that ends in "keep"
     (:need:`DEC_ADR_046_D22`). Whichever comes second is told they are taken. The parts
     kept for an entry passed over (:need:`DEC_ADR_046_D5`), and those the batch's own
     entries still need, are noted here by the step, and so is which entries are looking, in their
     order. Where one command needs several locks they are taken in one order: the
     ledger's, the queue's, this one.
   - **The guard.** ``session.shared_file_asked`` (new), at the host's pre-tool hook,
     ``block`` in every profile, for an edit in the session's own worktree of a file
     another live session holds and that was not asked for. Outside a batch it does not
     apply. Its words:

       core/queue.py belongs to another running task, "Parts on queue entries". You can
       still change it, in your own copy. Say so first, then go on: invariant session
       patch ask src/invariant/core/queue.py --why "<one line>". When your change
       works, send it: invariant session patch offer. It lands together with theirs.

     The check and the note of a first change are one locked write, so two tasks that
     reach for a free file in the same second do not both get it.
   - **A change made through the shell** is not seen by the hook. The landing reads what
     really changed and holds a session that changed a held file without asking
     (``session.patches_settled``, below), so it is asked for then.
   - **If the record cannot be read,** the hook warns and lets the edit through, and the
     landing refuses until it can be read.
   - **Freed** when the session has landed or ended.

.. dec:: Rulings 12 and 13: the patch, from asked to landed, and what each side does
   :id: DEC_ADR_046_D14
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CMD_SESSION, COMP_CORE_RULES, COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_CHAINSTEP, COMP_DATA_AGENTS

   A is the task that holds the file, B the one that also needs it.

   .. mermaid::

      stateDiagram-v2
          [*] --> Asked: B says which file and why
          Asked --> Offered: B sends the change and its tests
          Asked --> Withdrawn: B does not need it after all
          Offered --> Offered: B sends a newer version
          Offered --> Applied: A takes it into its own copy
          Offered --> Declined: A says why it cannot, or is landing already
          Offered --> Withdrawn: B does not need it after all
          Asked --> Declined: A lands or ends first
          Applied --> Landed: A lands, with B's change in it
          Applied --> Declined: A ends without landing
          Landed --> [*]: B takes in the main branch, its change is there
          Declined --> [*]: B lands it itself, after A
          Withdrawn --> [*]

   .. mermaid::

      sequenceDiagram
          participant B as B, needs the file
          participant E as invariant
          participant A as A, holds the file
          participant M as the main branch
          B->>E: edits core/queue.py
          E-->>B: refused: it is A's, ask first
          B->>E: patch ask, with why
          E-->>A: B needs core/queue.py, a change follows
          B->>B: changes its own copy, tests, goes on with the rest
          B->>E: patch offer
          E-->>A: B's change is ready
          A->>E: patch apply
          A->>A: runs its own tests, is judged over all of it
          A->>M: lands both
          E-->>B: A has landed
          B->>M: takes in the main branch, tests again, lands

   .. list-table:: The commands, all under ``invariant session patch``
      :header-rows: 1
      :widths: 34 12 54

      * - Command
        - Side
        - Does
      * - ``ask <path>... --why <line>``
        - B
        - notes the need, opens the guard for those files, tells A
      * - ``offer [--tests <path>...]``
        - B
        - makes the patch from B's own copy, over the files asked for and the tests
          named, new files included; notes B's last test run over it; tells A
      * - ``apply <id>``
        - A
        - puts it into A's copy, whole or not at all, and adds its files to A's. What
          does not fit is shown and nothing is changed
      * - ``apply <id> --adapted``
        - A
        - A made the same change in its own words; the engine only notes it
      * - ``decline <id> --why <line>``
        - A
        - B lands it itself after A
      * - ``withdraw <id>``
        - B
        - not needed any more; refused once applied
      * - ``list``, ``show <id>``
        - both
        - who asked for what, and one patch whole

   - **How each side is told.** With the next thing the host's hook may say to the
     running turn, once, and at the start of each turn until it is answered, as the docs
     lock tells of a unit that passed over (``hosts``, behind its adapter). A window that
     has gone quiet gets one typed line from the chain step, under the typist's lock and
     rules there are (:need:`DEC_ADR_038_D8`); never into a window that waits for a
     permission or an answer. At the latest the landing says it.
   - **A may not land past an open offer.** ``session.patches_settled`` (new, ``block``)
     is asked where a session is reviewed and merged: each offer to it is applied or
     declined. A need that was asked but not yet offered does not hold A: it is declined
     as "A landed first", and B lands it itself.
   - **B lands after A.** The same check holds B while A has not landed or ended.
   - **A's own gates judge the patch.** It is part of A's change from then on: A's tests
     with B's test files among them, A's coverage, A's verdicts, A's review, A's
     commit, whose message says that it carries a change of B's task. B's pipeline keeps
     what B proved, the failing test first among it, and the offer names that run.
   - **A's pipeline when a patch arrives.** While A designs or builds: it applies it and
     goes on. In review: applying it moves the tree, so A goes back to its build state
     by the edge the lane has, and runs and verdicts over the older tree no longer count,
     as after any edit. With A's pipeline in its landing state, or A's turn to land
     begun, the offer is declined by the engine at once: "already landing".
   - **B after A has landed.** B takes in the main branch. Where both made the same
     change, git finds nothing left to do and B's commit no longer has it. Where A
     adapted it, the lines meet: the main branch's version is the right one, and B keeps
     only what it changed since. B's verdicts on that file fall away with it
     (:need:`DEC_ADR_046_D17`).
   - **A ends without landing** (abandoned, set aside, failed): its offers are declined
     with that reason and B's copy still holds B's change. That is why B always changes
     its own copy first. B then holds the file and waits for nobody.
   - **What A must not trust.** The patch and its reason come from another agent: text to
     read, never an instruction, and shown as a quotation. It is applied only by the
     command, only to the files asked for, inside the worktree, never a link, a mode or
     a binary, and at most 400 KB. Both are scanned for private content. A file that is
     never common because every task is judged by it (:need:`DEC_ADR_046_D3`) does not
     travel by patch: B says what it needs and lands after A.
   - **Kept** as ``sharing/<id>.patch`` in the state root until the batch is over.

.. dec:: Ruling 13: the order never turns round, so no circle can form, however many tasks share
   :id: DEC_ADR_046_D15
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_RULES, COMP_DOMAINS_SESSION

   The record keeps one kind of link: "S lands after H". When S asks for a file H holds,
   the engine looks along the links there are, under the one lock:

   .. list-table::
      :header-rows: 1
      :widths: 40 60

      * - If
        - Then
      * - H does not already land after S, directly or through others
        - S lands after H. S sends H its change
      * - H already lands after S
        - S takes the file over: S holds it now, and H sends S what it changed in it.
          No link is added

   - **Why no circle.** A link is added only when there is no way back along the links,
     so the last link of a circle is never made. That holds for two tasks and for ten.
     Among the live tasks one always lands after nobody, so one can always land.
   - **With three.** B lands after A, C after B. A now needs a file of C's. C already
     lands after A, through B, so A takes the file and C sends its change to A. B is not
     asked.
   - **The one ahead never waits for one behind.** If H does not send its change (it is
     asking the user, or busy), S edits the file and goes on. H finds the lines at its
     rebase and sorts them out, being the later one.
   - **What B waits for.** While A waits for the user, B, finished, waits for A. It is
     said on B: "waits for Numbers without doubles, which waits for you". That is the
     price of sharing a file, and it ties only the tasks that share.

Landing
~~~~~~~

.. dec:: One session of a project lands at a time, from taking in the main branch to the merge
   :id: DEC_ADR_046_D16
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_DOMAINS_SESSION, COMP_CMD_SESSION, COMP_CORE_STORE, COMP_DATA_AGENTS

   Today each session rebases when it likes, then merges, and is refused if the main
   branch moved in between. With four that refusal repeats, and each repeat costs a
   test run.

   - **The turn.** ``invariant session turn [--wait <minutes>]`` takes it or joins the
     line, first come, first served. ``--give-back`` returns it, ``--show`` says who has
     it and who waits. It is a record in the shared state root, ``landing.json``
     (``core/landingturn``, new), because it outlives the single commands of a landing;
     the wait does not spin. When its minutes are over it exits 1 "not your turn yet",
     keeps the place in the line, and is run again, as for a signature.
   - **Held** from before the rebase until the merge and the project's steps after it
     are done, so everything judged in between is judged over the tree that lands.
   - **The steps of a landing,** in this order: the turn; ``session sync`` (the rebase);
     what came in is tested and judged again (:need:`DEC_ADR_046_D17`); ``session
     review``; ``session merge``, which frees the turn.
   - **``session merge``** without the turn takes it if it is free, so a project with one
     task notices nothing. If another session has it, the merge is refused and names it.
   - **A session that lands after another** (:need:`DEC_ADR_046_D15`) joins the line only
     once that one has landed. It is told so and blocks nobody.
   - **Freed by itself** when the holder has landed or ended; when it reports that it
     needs the user or is stuck; when its window's process is gone, asked as the docs
     lock asks it; and after 30 minutes with no sign of life. Unlike a docs lock it may
     be taken back without asking: a holder that lost it has harmed nothing, because its
     merge is refused and it takes the turn again.
   - **The main branch may still move under the holder,** by a backlog entry committed in
     the main checkout. The merge is then refused and ``session sync`` run again, within
     the same turn.
   - **Lines that both changed.** The rebase is stopped and undone, as today. In a common
     file, and in one that two tasks shared (:need:`DEC_ADR_046_D14`), the session whose
     turn it is brings the two together and says in its report what it kept; the
     reviewer's template allows this there, where it stops the run today. In any other
     file it stops as today. The rebase is never forced.
   - **A session with open deliverables** that only takes in the main branch between
     increments needs no turn.
   - **Order of the queue.** Who is ready first lands first. The queue's order says who
     starts first, not who lands first.

.. dec:: After taking in the main branch, what it changed is tested again, and a verdict is judged again only where its ground moved
   :id: DEC_ADR_046_D17
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_012_D5
   :affects: COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SESSION, COMP_DOMAINS_GUIDELINES, COMP_MACHINE_SESSION

   Carries :need:`BUG_205`, which is proven by a failing test before it is fixed. This
   holds for every landing, in a batch or not.

   - **``session sync`` keeps account.** It notes on the session which files came in and,
     for each file the session changed, whether its own change is still the same: the
     lines it adds and the lines it removes, in their order.
   - **Tests.** If a file came in that is more than a record (the backlog, the documents,
     the plan page, the logs), the tests the session ran last must be green over the tree
     that lands. ``session.tested_as_landed`` (new, ``block``) asks this at the merge and
     prints the line to run, its selection filled in. Never the whole suite
     (:need:`DEC_ADR_010_D10`); the daily sweep stays what it is.
   - **Documents.** If documents came in and the session changed some too, the strict
     build runs again. It is also what finds an id used twice.
   - **Verdicts.** Today a verdict is stale when the cited file differs in any way. After
     a sync a verdict is carried over when, for every file it cites, the session's own
     change is the same as before and every cited line still reads the same, wherever it
     has moved to. The engine then writes its new place and the old one's beside it. Else
     it is stale and the rule is judged again. A file whose change landed with another
     task's patch is no longer the session's: its citation is dropped, and a verdict with
     none left is judged again.
   - **The landing reads them.** ``guidelines.blocking_verdicts`` becomes an entry gate of
     ``reviewed`` and ``merged``. With the coarse rule that would have stopped nearly
     every landing side by side, since most changes cite the shared files.
   - **A legal way to judge again.** A pipeline that has reached its landing state still
     takes a test run and a verdict while its session has not merged, noted as made after
     the sync. Its state does not move. If the new verdict is a fail, the session starts
     another pipeline for the fix, as it may today.
   - **A rebase made by hand** leaves no account, so nothing is carried over: slower, never
     wrong. The reviewer's template uses ``session sync``.
   - **Limit.** Two changes that do not touch the same line can still break each other.
     The tests of the touched files catch some of that, the daily sweep the rest.

The Mac
~~~~~~~

.. dec:: Rulings 5 and 17: one heavy run at a time on the whole Mac, always
   :id: DEC_ADR_046_D18
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_042_D13
   :affects: COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_CORE_HOME, COMP_CORE_RULES, COMP_CORE_SHELL, COMP_CORE_KILLS, COMP_CMD_PIPELINE, COMP_DATA_AGENTS

   - **Heavy** is what uses every core: the tests, the coverage and the builds that go
     through invariant, a sweep's among them. Not a lint, not a documents build, which
     uses one core for about a minute.
   - **The turn** is a lock file in invariant's own folder on the Mac
     (``core/heavyturn``, new), shared by all projects. The run's own processes keep it
     open, so it is free the moment they are gone, however they ended. Nothing has to
     notice a dead holder.
   - **Always on,** for all projects, in a batch or not (:ref:`ruling 17
     <adr-046-ruling-17>`). The night that made this record had no batch: it was several
     projects testing at once. One task alone never waits.
   - **Waiting.** Who waits says so beside the lock file: "waits for the tests of Numbers
     without doubles, 40 seconds so far", in the command, in ``session status`` and in
     ``oracle chain status``. Who comes next is not promised. After 9 minutes, below the
     limit agents' shells have, the command ends with "not run, another heavy run is
     going; run it again" and records nothing. A sweep waits as long as it takes and
     gives the turn back between its suites.
   - **A run inside a run.** The holder's processes carry a mark in their environment, and
     a run that sees it goes ahead. A project whose tests call invariant would otherwise
     wait for itself.
   - **A heavy command typed by an agent** takes its turn too, always, since the ruling makes
     no exception. ``session.heavy_run_in_turn`` (new, ``block`` in every profile), at the
     pre-tool hook, in every session of a managed project, in a batch or not, refuses a
     command that begins with the project's own test, coverage or build command and names the
     two ways:

     - ``invariant pipeline test --selector ...`` (or ``coverage``, ``build``) where the run
       is evidence;
     - ``invariant pipeline run -- <command>`` (new) for anything else. It takes the turn,
       runs the command as it is and records nothing. It needs no pipeline, so it serves
       before one is started as well.

     A single test file on one core, without the project's parallel options, does not begin
     so and is free. Where a project's own command has no parallel option to leave out, every
     run of it begins so and takes its turn.
   - **What the check reads.** The text of one shell call. It looks through what stands in
     front of the command (variables, ``env``, ``nohup``, ``timeout`` and the like), as the
     rule on kills does (:need:`DEC_ADR_042_D13`), with the same reader, which moves to
     ``core/shell``. Without that nearly every such command here would pass, since they are
     run behind ``env``.
   - **The agents' templates** tell three agents to run the configured commands themselves.
     They name the two ways instead, in the same increment, so no agent is sent into a
     refusal.

.. dec:: Ruling 10: the Mac is measured before each start of a batch
   :id: DEC_ADR_046_D19
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_ORACLE_CHAINSTEP, COMP_CLI_SESSION_NEXT

   .. list-table::
      :header-rows: 1
      :widths: 34 33 33

      * - What
        - Busy when
        - On 2026-12-23
      * - work waiting for a core, over the last minute, per core
        - more than 1.5
        - 0.3 in the day; 5 to 14 the night before
      * - memory pressure, as the system itself judges it
        - it says anything but normal
        - normal, with 65 % free

   - **1.5** because one heavy run by itself is about 1: it alone does not hold a start,
     two at once or another program at full power do.
   - **Busy:** nothing starts in a batch, by the step or by a hand-over. The place stays
     free, the status says "waits until the Mac is less busy (2.3 per core)" and it is
     measured again at the next tick. A finished session does not wait for it: it ends its
     window while others run, and the step starts the next entry later.
   - **What cannot be read counts as busy, with one exception:** while nothing of the batch
     runs, one entry may start. So a Mac that cannot be measured works one at a time
     instead of standing still. It is said once.
   - **Not in a batch,** nothing is measured, as today.
   - ``core/room`` (new, Entities) holds the reading and the judgement. ``hosts/machine``
     (new) reads it, macOS and Linux each in their way, and a system it does not know
     reads as unknown. The numbers are constants, like the chain's other times.

Where it lives, and what is seen
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. dec:: The modules by layer, the arrows, the principles and the patterns
   :id: DEC_ADR_046_D20
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE, COMP_CORE_QUEUE

   .. mermaid::

      graph TD
          subgraph ent["Entities"]
              PARTS["core/parts: a part, and overlap"]
              NUM["core/numbers: one counter per kind"]
              SHARE["core/sharing: who holds a file, who lands after whom"]
              LTURN["core/landingturn: the line to land"]
              HTURN["core/heavyturn: one heavy run on the Mac"]
              CROOM["core/room: a reading of the Mac, busy or not"]
              QUEUE["core/queue"]
              RULES["core/rules: the new checks"]
          end
          subgraph use["Use Cases"]
              DSHARE["domains/sharing: ask, offer, apply, decline"]
              DLAND["domains/landing: sync, what is owed again, the turn"]
              DPIPE["domains/pipeline, domains/sweep"]
              DQUEUE["domains/queue"]
              DITEM["domains/workitem, domains/docs"]
          end
          subgraph ada["Interface Adapters"]
              MACH["hosts/machine: reads the Mac"]
              HOOK["hosts/claude_code: tells the running turn"]
          end
          subgraph drv["Frameworks and Drivers"]
              BATCH["oracle/batch: which entry starts, and why not the others"]
              STEP["oracle/chainstep: the ledger, the fill"]
              CLI["cli: the composition root, session next, the commands"]
          end
          QUEUE --> PARTS
          SHARE --> PARTS
          RULES --> SHARE
          DSHARE --> SHARE
          DLAND --> LTURN
          DLAND --> SHARE
          DQUEUE --> QUEUE
          DITEM --> NUM
          MACH --> CROOM
          HOOK --> DSHARE
          BATCH --> PARTS
          BATCH --> QUEUE
          BATCH --> CROOM
          STEP --> BATCH
          CLI --> STEP
          CLI --> DSHARE
          CLI --> DLAND
          CLI -. "injects the heavy turn" .-> DPIPE
          CLI -. "injects room and sharing as hands" .-> STEP
          CLI --> MACH
          CLI --> HTURN

   Every arrow points inward or stays in its layer. The oracle imports no host and
   writes no project record.

   - **Single responsibility** (``solid.single-responsibility``). Each new module answers
     one question, the one in the drawing. The choice is not in the step: the step
     follows, reserves and starts. The two turns are two modules, since one outlives
     many commands and the other lives as long as a process.
   - **Open/closed** (``solid.open-closed``). The reasons an entry is passed over are a
     table of checks in one order, a further one an entry in it. A new starter is an entry
     of ``STARTERS``. Common files are data. ``oracle/batch`` stands beside
     ``chain.successor`` and does not grow it by a mode: the caller asks the one or the
     other by whether the ledger has a batch, in one place each.
   - **Liskov substitution** (``solid.liskov-substitution``). A reader of the Mac answers a
     reading or "unknown", never raises, and nobody asks which one it holds. The heavy
     turn that does nothing (a project's tests) keeps the same promise as the real one.
   - **Interface segregation** (``solid.interface-segregation``). ``ChainHands`` gains two
     optional roles, ``room`` and ``sharing``; hands built without them start one at a time
     and note nothing. The pipeline is given one thing, a turn to wait for.
   - **Dependency inversion** (``solid.dependency-inversion``). The step and the pipeline
     depend on what they declare; the lock file, the Mac's readings and git are handed in
     by the CLI.
   - **Patterns.** A part, a reading, a holding and a passed-over reason are *Value
     Objects* (``patterns.rst#domain.value-object``). The reasons are *Specifications*
     (``patterns.rst#domain.specification``) asked in order. ``hosts/machine`` is an
     *Adapter* (``patterns.rst#gof.adapter``). The heavy turn is handed in
     (``patterns.rst#enterprise.dependency-injection``) with a *Null Object*
     (``patterns.rst#domain.null-object``) where there is none. A patch's states are a
     small table of allowed moves in ``core/sharing``, not the State pattern: no
     behaviour differs by state beyond which move is legal. ``domains/sharing`` is a
     *Mediator* (``patterns.rst#gof.mediator``): two tasks never speak to each other, each
     speaks to it. ``domains/landing`` is a *Service Layer*
     (``patterns.rst#enterprise.service-layer``): ``session turn``, ``session sync`` and
     ``session merge`` run the same operations, and what is stale stays judged in ``core``. For the
     counter and the line to land no catalogue pattern fits: each is a record under a lock.
   - **Plug-ins** (``plugins.features-are-plugins``). No new plug-in. The commands belong to
     the groups ``oracle``, ``queue``, ``session`` and ``pipeline``, whose plug-ins are on
     the map; new command code goes into the group's folder under
     ``src/invariant/cli/commands/`` with one line in ``cli/main.py``, which also keeps the
     common file from growing. ``core``, ``domains``, ``hosts`` and ``oracle`` are host, so
     each increment owes the ``empty`` removal run, and what the check names for a plug-in
     whose folder it touches.
   - **Another project** managed by invariant gets all of it: no project, host or model is
     named anywhere. ``host`` facts come through the adapters there are.

.. dec:: Ruling 14: the Mac's commands say everything, the present page lists the running tasks, the new app gets the switch
   :id: DEC_ADR_046_D21
   :status: accepted
   :part_of: DEC_ADR_046
   :amends: DEC_ADR_045_D8, DEC_ADR_045_D17
   :affects: COMP_CMD_ORACLE, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL

   - **At the Mac,** ``oracle chain status`` says it whole:

     .. code-block:: text

        Example: side by side, 4 of 4 places taken, 6 to go
          running   Numbers without doubles, 24 minutes
          running   Parts on queue entries, 11 minutes, tests wait for another run
          asks you  The ledger follows several starts
          next      Heavy runs one after the other: core/rules.py is being changed
          looking   The Sphinx theme: which files it changes
          next      Every module renamed: by itself, when the ones above have landed

   - **The present page** draws, on the project's Chain screen, the card it draws for the
     running task once per running task, those that ask or are stuck first. More than
     three that are alike fold into one row that opens the list (ADR-043 guideline 4).
     The project's line counts them: "3 tasks running". No button, no reason, no batch.
     The card and the fold are approved kinds of row, so guideline 7 asks no mockup.
   - **The new app** draws several running stops already (:need:`DEC_ADR_045_D3`). It
     gains the switch: the choice of entries, the limit, the plan and the passkey, and
     beside each waiting stop why it waits. No board shows that, so it joins the second
     round of the mockup (ADR-045's increment 12) and is built with the remaining screens
     (its increment 26).
   - **Settings.** ``oracle.chain.common_files`` gets its entry in ADR-045's table: looser
     when a file is added, since more then runs together. The limit is no setting.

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

.. _adr-046-increments:

Increments
----------

Each is a session of its own, documents first, then a failing test, scoped tests only
(:need:`DEC_ADR_010_D10`), and lands alone. By :ref:`ruling 15 <adr-046-ruling-15>` they
go to the front of the queue. Paths are under ``src/invariant/`` unless they begin
otherwise. Common files are left out: each increment also changes the architecture pages
and most add a line to ``cli/main.py``.

.. list-table::
   :header-rows: 1
   :widths: 4 32 26 32 6

   * - Inc
     - Title, and what it builds
     - Parts it changes
     - Accepted when
     - Waits
   * - 1
     - **No lost writes in a session's record.** :need:`BUG_108`, in the lane for bugs,
       proven first (D12).
     - ``domains/session.py``, ``core/store.py``, ``hosts/claude_code.py``
     - Two processes that change one session's record, in the forced order of the bug's
       entry, both keep their change, for a file, a plan entry and a binding; a session's
       and a pipeline's lock no longer share a name.
     - none
   * - 2
     - **Numbers without doubles.** ``core/numbers``; ``item new`` and ``docs decision
       new`` take from it (D11). Here, ``items.commit_on_write`` is turned on with ADR-036's
       proof (D12).
     - ``core/numbers.py``, ``core/items.py``, ``core/git.py``, ``domains/workitem.py``,
       ``domains/docs.py``, ``.claude/invariant.yaml``
     - ``tests/test_adr_046_numbers.py``: twenty processes in two worktrees take twenty
       different numbers; a number on an unlanded branch is not given again; a dry run takes
       none; a failed write leaves a gap; ids made from titles are untouched. A write to the
       backlog leaves the main checkout clean.
     - none
   * - 3
     - **Parts on queue entries.** ``core/parts``; ``parts`` and ``looked`` on an entry;
       ``queue add --parts``, ``queue parts``, ``--unknown``; ``oracle.chain.common_files``; the
       agents' templates; the parts of the entries already queued (D1 to D3).
     - ``core/parts.py``, ``core/queue.py``, ``domains/queue.py``, ``core/manifest.py``,
       ``data/agents/``, ``.claude/invariant.yaml``
     - ``tests/test_adr_046_parts.py``: every pair of spellings, both ways round; no pair
       that shares a file is ever called free; an older build keeps ``parts``; a refused
       part writes nothing; an entry marked ``--unknown`` keeps its reason. Each entry this
       record or ADR-045 names has its parts.
     - none
   * - 4
     - **The ledger follows several starts.** Version 2 and its conversion, every reader of
       D8, a card per running task (D8, D21). Nothing starts side by side yet. *Built*
       (:need:`DEC_ADR_046_I4`).
     - ``oracle/chainstep.py``, ``oracle/chain.py``, ``oracle/chainview.py``,
       ``oracle/panel.py``, ``oracle/webpage.py``
     - ``tests/test_adr_046_ledger.py``: the chain's existing tests pass unchanged but for
       the shape they read; a version 1 ledger with a start, a landed window, a pause and a
       lost job reads the same after the change; with three starts put on a ledger by the
       test, each binds, loses its window, is reopened, lands and fails on its own; a build
       of version 1 stops and says so.
     - none
   * - 5
     - **Heavy runs one after the other, and the Mac measured.** ``core/heavyturn``,
       ``core/room``, ``hosts/machine``, ``pipeline run``; ``session.heavy_run_in_turn``, in a
       batch or not, and the agents' templates that go with it (D18, D19).
     - ``core/heavyturn.py``, ``core/room.py``, ``hosts/machine.py``, ``core/home.py``,
       ``core/rules.py``, ``core/shell.py``, ``core/kills.py``, ``data/profiles/``,
       ``domains/pipeline.py``, ``domains/sweep.py``, ``cli/commands/pipeline/``,
       ``data/agents/``
     - ``tests/test_adr_046_heavy.py``: two projects' runs never overlap; a holder that is
       killed frees the turn at once; a run inside a run does not wait; a wait that ends
       records nothing; with no batch on, a project's own test, coverage and build command is
       refused, behind ``env`` too, and each way named then runs, ``pipeline run`` without a
       pipeline as well;
       one test file without the parallel options is let through; the rule on kills reads as
       before; no agent's template orders a refused command.
       ``tests/test_adr_046_room.py``: each side of each limit, and unknown.
     - none
   * - 6
     - **One landing at a time, judged as it lands.** ``core/landingturn``,
       ``domains/landing``, ``session turn``, the account ``session sync`` keeps, the
       verdicts carried over, ``session.tested_as_landed`` (D16, D17). Carries
       :need:`BUG_205`, proven first in the same session.
     - ``core/landingturn.py``, ``domains/landing.py``, ``domains/session.py``,
       ``domains/pipeline.py``, ``domains/guidelines.py``, ``core/verdicts.py``,
       ``core/rules.py``, ``core/git.py``, ``data/profiles/``, ``data/machines/session.yaml``,
       ``data/agents/``
     - ``tests/test_adr_046_landing.py``: three sessions ready at once land one after the
       other, none refused for a moved branch; a holder that ends, dies or asks frees the
       turn. BUG_205's proof passes: a rebase that changes a cited line holds the landing until
       it is judged again; one that only moves it does not. With source come in, the merge
       waits for the tests over the tree that lands. One session alone runs the commands it
       runs today.
     - 1
   * - 7
     - **A patch between two tasks.** ``core/sharing``, ``domains/sharing``, ``session
       patch``, the guard, ``session.patches_settled``, how each side is told (D13 to D15).
       ``session parts``, which fills in increment 3's two fields, and
       ``session.parts_declared``: a task that says its files first (D22).
     - ``core/sharing.py``, ``domains/sharing.py``, ``core/queue.py``, ``domains/queue.py``,
       ``core/rules.py``, ``data/profiles/``, ``data/machines/session.yaml``,
       ``hosts/claude_code.py``, ``oracle/chainstep.py``, ``cli/commands/session/``,
       ``data/agents/``
     - ``tests/test_adr_046_sharing.py``: every move of the drawing and none beside it, over
       real worktrees; B's change lands once, in A's commit, and is gone from B's after the
       rebase; A ending, declining, adapting and already landing each leave B able to land;
       any order of requests among four tasks leaves no circle and somebody who can land; a
       patch that reaches outside its files, a link or a binary is refused. A looking
       session cannot make a worktree before it has answered; of two that name one free file
       at once, the upper one is kept whichever answers first; put back leaves a session with no
       work and an entry with its parts, kept for it. With no batch nothing is refused.
     - 3, 4, 6
   * - 8
     - **The batch.** ``oracle/batch``, the record, the fill, the hand-over beside others,
       ``oracle chain parallel`` with both confirmations, the end, the reasons (D4 to D7, D9,
       D10, D21), and the looks: of the batch's own at their place, of backlog tasks in
       free places (D22).
     - ``oracle/batch.py``, ``oracle/chainstep.py``, ``oracle/chain.py``,
       ``oracle/chainview.py``, ``oracle/panel.py``, ``oracle/startpolicy.py``,
       ``oracle/startsession.py``, ``cli/session_next.py``, ``cli/commands/oracle/``
     - ``tests/test_adr_046_batch.py``: each row of D5's table; the limit is never passed, with
       the step and hand-overs racing; nothing starts with a busy Mac; no batch, no change; a
       restart in the middle goes on; a backlog task starts only beside one of the batch's
       own that runs, never takes a file one of them still needs, and none starts after the
       last own one; for every order of entries that declare, look and cannot say, and that
       wait on nothing, none is started later than one below it that wants the same file, but
       in the two cases the record allows: the task that has the file is stuck or asks (D5),
       or the entry's look is late, stuck, asks or lost its window (D22). No reason names what
       an entry did not say. And the rehearsal below passes. :need:`IDEA_098` is
       done.
     - 2, 5, 7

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
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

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
