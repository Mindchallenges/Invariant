.. _adr-046:

ADR-046 — A project's queue can run tasks side by side for a batch, only when it is sure they do not meet
=========================================================================================================

.. dec:: A project's queue can run tasks side by side for a batch, only when it is sure they do not meet
   :id: DEC_ADR_046
   :status: accepted
   :amends: DEC_ADR_012_D5, DEC_ADR_018_D7, DEC_ADR_027_D5, DEC_ADR_027_D13, DEC_ADR_027_D14, DEC_ADR_027_D15, DEC_ADR_027_D74, DEC_ADR_038_D4, DEC_ADR_038_D6, DEC_ADR_038_D8, DEC_ADR_038_D11, DEC_ADR_038_D12, DEC_ADR_038_D18, DEC_ADR_038_D21, DEC_ADR_038_D22, DEC_ADR_042_D10, DEC_ADR_042_D11, DEC_ADR_042_D13, DEC_ADR_045_D8, DEC_ADR_045_D17
   :affects: COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_STARTPOLICY, COMP_CORE_QUEUE, COMP_CORE_ITEMS, COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_DOMAINS_QUEUE, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_DOCS, COMP_DOMAINS_WORKITEM, COMP_HOSTS_CLAUDE_CODE, COMP_CLI_SESSION_NEXT, COMP_CMD_QUEUE, COMP_CMD_SESSION, COMP_CMD_PIPELINE, COMP_CMD_ORACLE, COMP_DATA_AGENTS

   - **Status:** Accepted (2026-12-23, :ref:`ruling 18 <adr-046-ruling-18>`).
     Rulings 1 to 20 are the user's. The decisions fill in what the rulings leave
     open: each is a *design reading* the user may overrule, except where it
     repeats a ruling. No question is open. Nothing was built by the session that
     wrote this record. Its 8 increments were each to be a session of their own;
     the ones open on 2026-12-23 were built in three (:ref:`ruling 20
     <adr-046-ruling-20>`), the last of them on 2026-12-24.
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

Rulings
-------

All are the user's, of 2026-12-23: 1 to 6 given in session 25609251, 7 to 19 in
session f7b4dc3a, 20 in session 40889492. 7 to 15 followed a drawing of the process,
16 to 18 this record as first written, 19 the look that 16 asked for, 20 the first
landings.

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
*Amended by* :ref:`ruling 20 <adr-046-ruling-20>` in how many sessions build them.

.. _adr-046-ruling-19:

**Ruling 19 — missing information costs no task its place** (2026-12-23, session
f7b4dc3a). Asked whether a task that the user or a session queued without saying its files
also gets a look, the user said: "Yes, look first and never deprioritize a task from the
queue because of missing information." It amends :ref:`ruling 3 <adr-046-ruling-3>` in its
last sentence, and :ref:`ruling 9 <adr-046-ruling-9>`.

.. _adr-046-ruling-20:

**Ruling 20 — three sessions for the open increments** (2026-12-23, session 40889492),
to save test runs: the increments still open are built in three sessions, 2 with 3 and
5, then 6 with 7, then 8. In the user's words: "I prefer to batch when it's possible, to
combine the developments and run tests once per batch." Every increment keeps its number,
its parts, its order and its own acceptance. A session builds its increments one after
the other in one worktree, with the new tests and those of the files it touches, and
makes one large run over all of them before it is judged. It amends :ref:`ruling 18
<adr-046-ruling-18>` in the number of sessions only.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/MUWvTdczkQJamdJTBr236V (the drawing of
the process the user saw before rulings 7 to 15).

Decisions
---------

- :need:`D1 <DEC_ADR_046_D1>`: Ruling 3: a part is a file, a folder or a named thing, and two parts overlap when one could hold the other
- :need:`D2 <DEC_ADR_046_D2>`: Parts are declared on the queue entry by whoever queues it, and the entries already queued get theirs from the records
- :need:`D3 <DEC_ADR_046_D3>`: Ruling 8: the list of common files, what is on it by itself and what this project adds
- :need:`D4 <DEC_ADR_046_D4>`: Rulings 2 and 7: the batch is a record on the chain ledger, a fixed list of entries that empties
- :need:`D5 <DEC_ADR_046_D5>`: Rulings 3, 4, 9 and 19: the queue is walked in its own order, everything that can run is started, and every entry passed over says why
- :need:`D6 <DEC_ADR_046_D6>`: Ruling 6: what an entry holds while it asks, is stuck or has lost its window
- :need:`D7 <DEC_ADR_046_D7>`: Who starts the next one: a finished session fills its own place, the oracle the others
- :need:`D8 <DEC_ADR_046_D8>`: The ledger follows several starts, each on its own; a project with no batch has a list of one
- :need:`D9 <DEC_ADR_046_D9>`: Sessions started by hand and open windows hold only what they have changed
- :need:`D10 <DEC_ADR_046_D10>`: Rulings 10 and 11: one command switches a batch on, asked at the Mac or signed on the oracle
- :need:`D22 <DEC_ADR_046_D22>`: Rulings 16 and 19: a task that has not said its files looks first, at its place, and is kept or put back; a task from the backlog fills a free place
- :need:`D23 <DEC_ADR_046_D23>`: Entries that share most of their parts are offered as one session, and never write in one worktree at the same time
- :need:`D11 <DEC_ADR_046_D11>`: A number is taken from one counter per kind that all worktrees share
- :need:`D12 <DEC_ADR_046_D12>`: Every record several tasks write, and what keeps each whole
- :need:`B108 <DEC_ADR_046_B108>`: BUG_108: every write of a session's record holds the record's own lock from its load to its save, and what it was decided on is read again under it
- :need:`D13 <DEC_ADR_046_D13>`: A running task holds its parts and every file it was the first to change, and an edit of a held file is refused until it was asked for
- :need:`D14 <DEC_ADR_046_D14>`: Rulings 12 and 13: the patch, from asked to landed, and what each side does
- :need:`D15 <DEC_ADR_046_D15>`: Ruling 13: the order never turns round, so no circle can form, however many tasks share
- :need:`D16 <DEC_ADR_046_D16>`: One session of a project lands at a time, from taking in the main branch to the merge
- :need:`D17 <DEC_ADR_046_D17>`: After taking in the main branch, what it changed is tested again, and a verdict is judged again only where its ground moved
- :need:`D18 <DEC_ADR_046_D18>`: Rulings 5 and 17: one heavy run at a time on the whole Mac, always
- :need:`D19 <DEC_ADR_046_D19>`: Ruling 10: the Mac is measured before each start of a batch
- :need:`D20 <DEC_ADR_046_D20>`: The modules by layer, the arrows, the principles and the patterns
- :need:`D21 <DEC_ADR_046_D21>`: Ruling 14: the Mac's commands say everything, the present page lists the running tasks, the new app gets the switch

.. toctree::
   :maxdepth: 1

   ADR-046/context
   ADR-046/D1
   ADR-046/D22
   ADR-046/D13
   ADR-046/D18
   ADR-046/increments
   ADR-046/I6
   ADR-046/I7
   ADR-046/I8

.. _adr-046-increments:

Increments
----------

Each is built documents first, then a failing test, with scoped tests only
(:need:`DEC_ADR_010_D10`). 1 and 4 landed as sessions of their own; 2, 3 and 5 share one
session, 6 and 7 the next, and 8 has the last (:ref:`ruling 20 <adr-046-ruling-20>`). By
:ref:`ruling 15 <adr-046-ruling-15>` they go to the front of the queue. Paths are under ``src/invariant/`` unless they begin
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
       proven first (D12). *Built:* :need:`DEC_ADR_046_B108`.
     - ``domains/session.py``, ``core/store.py``, ``hosts/claude_code.py``, and, not
       foreseen, ``core/doclock.py`` (what the lease owes a session's record)
     - Two processes that change one session's record, in the forced order of the bug's
       entry, both keep their change, for a file, a plan entry and a binding; a session's
       and a pipeline's lock no longer share a name.
     - none
   * - 2
     - **Numbers without doubles.** ``core/numbers``; ``item new`` and ``docs decision
       new`` take from it (D11). Here, ``items.commit_on_write`` is turned on with ADR-036's
       proof (D12). *Built* (:need:`DEC_ADR_046_I2`), the proof to be run after the merge.
     - ``core/numbers.py``, ``core/items.py``, ``domains/workitem.py``,
       ``domains/docs.py``, ``.claude/invariant.yaml``, and, not foreseen,
       ``core/doclock.py`` (a store's own folder); ``core/git.py`` needed no change
     - ``tests/test_adr_046_numbers.py``: twenty processes in two worktrees take twenty
       different numbers; a number on an unlanded branch is not given again; a dry run takes
       none; a failed write leaves a gap; ids made from titles are untouched. A write to the
       backlog leaves the main checkout clean.
     - none
   * - 3
     - **Parts on queue entries.** ``core/parts``; ``parts`` and ``looked`` on an entry;
       ``queue add --parts``, ``queue parts``, ``--unknown``; ``oracle.chain.common_files``; the
       agents' templates; the parts of the entries already queued (D1 to D3). *Built*
       (:need:`DEC_ADR_046_I3`); this project's own common file is set after the merge.
     - ``core/parts.py``, ``core/queue.py``, ``domains/queue.py``, ``core/manifest.py``,
       ``data/agents/``, ``.claude/invariant.yaml``, and, not foreseen,
       ``core/commonfiles.py``, ``domains/parts.py``, ``cli/commands/queue/``,
       ``hosts/claude_code.py`` and one name in ``core/rules.py``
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
       batch or not, and the agents' templates that go with it (D18, D19). *Built*
       (:need:`DEC_ADR_046_I5`); nothing asks for the measure before increment 8.
     - ``core/heavyturn.py``, ``core/room.py``, ``hosts/machine.py``, ``core/home.py``,
       ``core/rules.py``, ``core/shell.py``, ``core/kills.py``, ``data/profiles/``,
       ``domains/pipeline.py``, ``domains/sweep.py``, ``cli/commands/pipeline/``,
       ``data/agents/``, and, not foreseen, ``core/heavycommands.py``, ``domains/heavyrun.py``,
       ``core/errors.py``, ``adapters/base.py`` and ``adapters/sphinx.py`` (whose runs are heavy)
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
       :need:`BUG_205`, proven first in the same session. *Built* (:need:`DEC_ADR_046_I6`).
     - ``core/landingturn.py``, ``domains/landing.py``, ``domains/session.py``,
       ``domains/pipeline.py``, ``core/verdicts.py``,
       ``core/rules.py``, ``core/git.py``, ``data/profiles/``, ``data/machines/session.yaml``,
       ``data/agents/``, and, not foreseen, ``core/machines.py`` and ``cli/commands/session/``;
       ``domains/guidelines.py`` needed no change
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
       ``session.parts_declared``: a task that says its files first (D22). *Built*
       (:need:`DEC_ADR_046_I7`); nothing switches a batch on before increment 8.
     - ``core/sharing.py``, ``domains/sharing.py``, ``core/queue.py``, ``domains/queue.py``,
       ``core/rules.py``, ``data/profiles/``, ``data/machines/session.yaml``,
       ``hosts/claude_code.py``, ``oracle/chainstep.py``, ``cli/commands/session/``,
       ``data/agents/``, and, not foreseen, ``domains/telling.py``, ``domains/patches.py``,
       ``domains/looks.py``, ``core/git.py``, ``core/machines.py``, ``core/parts.py``, ``domains/session.py``, ``domains/pipeline.py`` and
       ``domains/landing.py``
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
       free places (D22); the offer to join entries that share most of their parts (D23).
       Carries :need:`BUG_209` and :need:`BUG_210`. *Built* (:need:`DEC_ADR_046_I8`).
     - ``oracle/batch.py``, ``oracle/chainstep.py``, ``oracle/chain.py``,
       ``oracle/chainview.py``, ``oracle/panel.py``, ``cli/session_next.py``,
       ``cli/commands/oracle/``, ``core/queue.py``, ``domains/queue.py`` (D23), and, not foreseen,
       ``oracle/batchstep.py``, ``oracle/batchswitch.py``, ``oracle/batchview.py``, ``core/joining.py``, ``core/sharing.py``,
       ``domains/sharing.py``, ``cli/commands/queue/`` and ``oracle/webpage.py``;
       ``oracle/startpolicy.py``, ``oracle/startsession.py`` and ``domains/signing.py`` needed no change
     - ``tests/test_adr_046_batch.py``: each row of D5's table; the limit is never passed, with
       the step and hand-overs racing; nothing starts with a busy Mac; no batch, no change; a
       restart in the middle goes on; a backlog task starts only beside one of the batch's
       own that runs, never takes a file one of them still needs, and none starts after the
       last own one; for every order of entries that declare, look and cannot say, and that
       wait on nothing, none is started later than one below it that wants the same file, but
       in the two cases the record allows: the task that has the file is stuck or asks (D5),
       or the entry's look is late, stuck, asks or lost its window (D22). No reason names what
       an entry did not say. Entries that share most of their parts are offered as one session,
       and stay apart until the user says yes. And the rehearsal below passes. :need:`IDEA_098` is
       done.
     - 2, 5, 7
