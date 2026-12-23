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
they run one by one in the table's order, in the sessions :ref:`ruling 20
<adr-046-ruling-20>` names. If one is held up, any that waits for nothing may go ahead.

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

.. dec:: ADR-046 increment 2 as built: the counter, which files are looked at, and what a damaged one does
   :id: DEC_ADR_046_I2
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_NUMBERS, COMP_CORE_ITEMS, COMP_CORE_DOCLOCK, COMP_DOMAINS_WORKITEM, COMP_DOMAINS_DOCS, COMP_MANIFEST_FILE

   :need:`DEC_ADR_046_D11` and what :need:`DEC_ADR_046_D12` gives this increment
   (2026-12-23). How it works is written in :doc:`/architecture/components/core/numbers`.
   *The design pass's readings*, each the increment's:

   - **The base branch's files** are the files in the main checkout, which has that branch
     checked out. Reading them needs nothing new of ``core/git``, and an entry written there
     and not committed yet counts too. *Weighed and not taken:* reading the branch itself
     through git, which misses that entry and starts a second reader of every format.
   - **Files are read before the lock,** the counter under it. The first command of a kind reads
     every worktree, which can take longer than others would wait for a lock. Several may do so
     at once; the counter still gives each its own number.
   - **A damaged counter is refused,** as is one that cannot be opened, a line that is no whole
     number, one that goes away while a number is taken, and a worktree git names whose files
     cannot be read. Nothing is written. Starting again at the highest number in sight would
     give out a number that an unlanded branch or a gap has used.
   - **Everyone who files an item** counts, not only the two commands: the number is taken in
     ``domains/workitem`` and ``new_decision``, so the sweep's findings and the follow-up of an
     overturned verdict have theirs from the same counter.
   - **Not counted, by reason:** ``docs migrate adr`` and ``item migrate`` keep the numbers their
     sources have, which is a number typed by hand; an ``--field id=`` the same. The queue's
     entries, a session's plan and its draft decisions number themselves inside one file under
     its own lock.
   - **The key is the kind alone,** not the place its files lie at, so a backlog that moves to
     another path on a branch goes on counting where it was. Two projects that share a state
     root or a store and a prefix share a line: they see gaps, never one number twice, except
     for what the second one had on unlanded branches before the counter existed.
   - **Principles.** *Single responsibility:* ``core/numbers`` counts and knows no format; the
     owner of a record says where it lies and how it is read. *Open/closed:* a further kind is
     a further ``Kind``. *Liskov substitution:* no interface is implemented. *Interface
     segregation:* the backends' protocol is not widened. *Dependency inversion:* the reader is
     handed in as a function. **Pattern:** ``Kind`` is a *Value Object*
     (``patterns.rst#domain.value-object``); for the counter none fits, as
     :need:`DEC_ADR_046_D20` says. **Plug-ins:** none, all host code.
   - **The switch of D12** is on; its proof is :need:`DEC_ADR_036_I2`'s.
   - **An older build** still in memory takes no number from the counter. What it files counts
     once it is in the main checkout.

.. dec:: ADR-046 increment 3 as built: what a part is refused for, when a common file does not count, and what is set on the queue
   :id: DEC_ADR_046_I3
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_PARTS, COMP_CORE_COMMONFILES, COMP_DOMAINS_PARTS, COMP_CLI_QUEUE_PARTS, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_HOSTS_CLAUDE_CODE, COMP_CMD_QUEUE, COMP_DATA_AGENTS, COMP_MANIFEST_FILE

   :need:`DEC_ADR_046_D1` to :need:`DEC_ADR_046_D3` (2026-12-23). How it works is written in
   :doc:`/architecture/components/core/parts`. *The design pass's readings*, each the
   increment's:

   - **Refused besides D1's three,** because each would be kept as the name of a file nobody
     changes, and so be called free: an empty part, a comma, a backslash, a colon after
     anything but ``thing``, a ``~`` at the start, a brace without its other half, a character
     nobody can see, a ``..`` after a wildcard, and a thing that is not one word.
   - **Kept in one spelling.** ``./``, doubled slashes and ``a/../b`` are taken out, and
     ``src/app/**`` is kept as the folder ``src/app/``. A path with no slash at its end may be a
     file or a folder, so it counts as both.
   - **Overlap refuses nothing.** It is asked about real file names too, and about what a newer
     build wrote. What it cannot read overlaps every file.
   - **When a common file does not count.** What two parts can share is the narrower of the two.
     Only when all of that lies in one common file or folder is the pair passed over. So
     ``src/cli/`` twice still overlaps where ``src/cli/main.py`` is common, and ``src/cli/`` with
     ``src/cli/main.py`` does not.
   - **A common file is a file or a folder.** The setting refuses a pattern: it counts as more
     than it names, which is the safe side for two tasks and the wrong one for an exemption. It
     refuses a thing, since only one task can use it.
   - **What is never common wins** over a common folder it lies in: the ruleset, its baseline and
     the other files that say how work is judged, and the configuration. Naming one of them
     in the setting is refused.
   - **One function,** ``core/commonfiles.common_files``, answers for a project. The pages
     invariant generates are asked of ``core/rules``, which knew them already; where a host
     keeps its agents and its instructions is handed in by the command line.
   - **What differs from the first drawing of** :need:`DEC_ADR_046_D20`, which is put right there.
     ``core/queue`` does not ask ``core/parts``: it keeps the text of a part and compares none.
     ``domains/queue`` asks, through ``domains/parts``, which vets a part and looks at the disk, two
     things the record of the queue must not do. ``core/commonfiles`` is a module of its own, since
     what is common follows from the settings, the ruleset and the pages invariant writes, and
     ``core/parts`` knows none of them. ``core/manifest`` asks ``core/parts`` too, to refuse a
     setting that is no file or folder.
   - **An entry already queued** takes ``queue parts --unknown --why`` too. Otherwise the ones
     queued before this increment that change everything could never say so.
   - **Parts or the reason,** never both: saying one drops the other, ``--clear`` drops both.
   - **A retry added by hand** has the parts of the failed entry unless it names its own, as it
     has its waits. A session's continuation has none: the start keeps them
     (:need:`DEC_ADR_046_D7`).
   - **A path that goes through a link** on this disk is kept with the place it leads to, so a
     file with two names is not called two files.
   - **Said, not refused:** a path that is not there yet, and a part that lies whole in a common
     file and so keeps nobody waiting.
   - **An empty list in the file** reads as nothing said, never as "changes nothing".
   - **What a signature covers** is unchanged: an entry's parts say nothing about its model.
   - **This project's own common file** is set in the main checkout once this has landed. A build
     that does not know a key refuses the whole configuration, and the build installed here is
     the main checkout's: set earlier, every check of the session would have been off.
   - **Limits.** Where a disk tells upper and lower case apart, two files whose names differ only
     in that count as one, also as a common file. A link inside a folder is found by the guard
     (:need:`DEC_ADR_046_D13`), not here.
   - **Principles.** *Single responsibility:* ``core/parts`` compares, ``core/commonfiles`` knows
     what is common, ``domains/parts`` looks at the disk and vets, the queue keeps. *Open/closed:*
     a further file invariant writes is a further line of one list. *Liskov substitution:* no
     interface is implemented. *Interface segregation:* the queue is handed one function, from a
     project to its common files. *Dependency inversion:* the host's files are handed in.
     **Patterns:** ``Part`` and ``Common`` are *Value Objects*
     (``patterns.rst#domain.value-object``). **Plug-ins:** ``cli/commands/queue`` is the plug-in
     ``queue``'s, the rest is host code.
   - **An older build** keeps both fields and does not show them (BUG_061's contract).

.. dec:: ADR-046 increment 5 as built: who keeps the lock open, which mark counts, and what the check reads
   :id: DEC_ADR_046_I5
   :status: accepted
   :part_of: DEC_ADR_046
   :affects: COMP_CORE_HEAVYTURN, COMP_CORE_HEAVYCOMMANDS, COMP_CORE_ROOM, COMP_CORE_SHELL, COMP_CORE_KILLS, COMP_CORE_HOME, COMP_CORE_ERRORS, COMP_CORE_RULES, COMP_DOMAINS_HEAVYRUN, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_HOSTS_MACHINE, COMP_ADAPTERS_BASE, COMP_ADAPTERS_SPHINX, COMP_CLI_PIPELINE, COMP_CLI_MAIN, COMP_CMD_PIPELINE, COMP_DATA_AGENTS, COMP_DATA_PROFILES

   :need:`DEC_ADR_046_D18` and :need:`DEC_ADR_046_D19` (2026-12-24). How it works is written in
   :doc:`/architecture/functions/heavy-runs`. *The design pass's readings*, each the increment's:

   - **Who keeps the lock file open.** D18 had it be the run's own programs. Then a build daemon or
     a watch server that a run leaves behind holds the turn of all projects for ever. With only the
     command that took the turn holding it, a killed one frees it while its tests still use every
     core. So the command holds it, with a watcher: a shell that waits on a pipe, ends the run's
     group when the pipe closes without a word, and only then lets go. *Weighed and not taken:*
     asking the next one in line to look whether the last one's group is still there: it would have
     to trust a number that may by then be somebody else's.
   - **A run is over when its command has ended,** not when its output is closed: a daemon keeps
     that open too. The output of a run with the turn therefore goes to a file and not a pipe.
   - **Ending the run of a killed command** is a kill by a number written down at the start
     (:need:`DEC_ADR_042_D13`). Before, such tests ran on with nobody to read them.
   - **The mark is the holding's own random word,** and it counts only while the lock is held and
     its file has that word. A flag would have let everything that outlives its run pass for ever.
   - **Looking and writing go under a second lock,** held for one look. Otherwise the word of a
     killed holder could be read for a moment as that of the next one.
   - **Who waits holds a lock on its own file,** so a waiter killed by its shell is not counted.
   - **A lock that cannot be made** lets the run go ahead, said in one line. The turn spares the
     machine and protects no data; a refusal would stop every project over a full disk.
   - **The wait comes before the tree is signed,** so the evidence is about what was tested.
   - **Exit 75** for "not run": not one of the codes that say something about the work, nor one
     that the common test programs use.
   - **The form for one test** counts as the project's own command where it asks for all the whole
     form asks for. Where it leaves words out, as one without the parallel options does, it is free.
     Where the two are different programs it counts: nothing says that it uses one core.
   - **Documents** are told by their adapter (``uses_every_core``), not by the name of an ecosystem.
   - **The first way named** is named only where it records something: ``pipeline build`` runs what
     the project's own configuration sets, and an adapter's default is not that.
   - **``pipeline run`` asks ``sweep.no_full_run``** about every program its command runs, those
     behind a wrapper and those inside ``sh -c`` included. The refusal sends agents to it, and it
     would otherwise have been the way round that rule. What the rule refuses at the hook is
     unchanged.
   - **``pipeline run`` runs words, not a line:** no shell reads them. At a terminal its command
     stays in the terminal's group, for Ctrl-C.
   - **The text says "this machine",** where the record says the Mac: Linux is measured too.
   - **Memory on Linux** has a limit of invariant's own, 10 % of the last minute, since the system
     gives a share and no verdict.
   - **A measured "busy" is never set aside.** The exception for a machine that cannot be measured
     is only for that.
   - **The turn is a protocol,** ``Turn``, with ``taken`` alone, beside its *Null Object* in
     ``core/heavyturn``, as ``RecordCommitter`` stands beside its own: ``domains/pipeline`` and
     ``domains/sweep`` are typed by it, not by the two that keep it.
   - **Two modules more than** :need:`DEC_ADR_046_D20` **first drew:** reading a call
     (``core/heavycommands``) changes when shells and settings do, and the program with its watcher
     (``domains/heavyrun``) when processes do; neither is the turn's business.
   - **Which texts send an agent into the refusal** was looked at in all five templates, the first
     prompts, the refusals of the gates, the hooks' texts, the instruction files' block and what
     ``init`` writes. Only three templates did.
   - **Limits.** A tree that a system service runs, a simulator say, is not in the run's group. The
     same tests started with other words, or with the words in another order, pass the check. A
     project whose tests call invariant while they are run by hand, outside any turn, takes turns
     with everyone unless its tests set ``INVARIANT_HOME``.
   - **Principles.** *Single responsibility:* the turn, the program that has it, and the reading of
     a call are three modules. *Open/closed:* a further wrapper, system or ecosystem is an entry or
     an attribute. *Liskov substitution:* ``NoTurn`` keeps ``HeavyTurn``'s promise, and nobody asks
     which it is; a reader of the machine never raises. *Interface segregation:* a domain is given
     one thing, ``taken``. *Dependency inversion:* the command line hands in the turn, the folder,
     the program that runs and where a line is said. **Patterns:** named on the components' pages.
     **Plug-ins:** ``cli/commands/pipeline`` is the plug-in ``pipeline``'s, the rest is host code.
   - **An older build** takes no turn and waits for none.

.. _adr-046-older-steps:

The parts of the seven older steps
----------------------------------

Read from their records, checked against the code by increment 3 and set on the queue, each
with the test files its record names. Paths under ``src/invariant/``. *Put right by it:*
ADR-044's increment 4 also changes what a waiting command answers for a queue entry
(``cli/signed_entries.py``), and its increment 5 the module that words what stops a session
(``oracle/recommend.py``).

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
       ``oracle/signing.py``, ``cli/signed_entries.py``, ``data/agents/``
     - 1
   * - ADR-044 increment 5, the choices of a stuck session
     - ``oracle/gates.py``, ``oracle/recommend.py``, ``core/blocked.py``, ``oracle/talk.py``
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

.. _adr-046-app-sessions:

The parts of ADR-045's 13 sessions
----------------------------------

An entry that builds several increments has the parts of all of them, read from ADR-045's
:ref:`table <adr-045-parallel>` and checked against the code. Paths under ``src/invariant/``
unless they begin otherwise. "app: x" is ``oracle-app/src/plugins/x/``, which is not there before
the session that builds it.

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Session (increments)
     - Parts
   * - 1 (1)
     - ``core/guidelines.py``, ``core/findings.py``, ``domains/guidelines.py``,
       ``docs/guidelines/ruleset.yaml``
   * - 2 (2, 3)
     - ``adapters/node*.py``, ``domains/pipeline.py``, ``domains/sweep.py``, ``core/sweep.py``,
       ``core/rules.py``
   * - 3 (4)
     - ``oracle-app/``, ``oracle/web.py``, ``oracle/appfiles.py``,
       ``docs/guidelines/ruleset.yaml``, ``.claude/invariant.yaml``
   * - 4 (5 to 7)
     - ``oracle/lines.py``, ``oracle/history.py``, ``oracle/chainstep.py``, app: queues,
       ``oracle/chainview.py``, ``core/queue.py``, ``domains/queue.py``,
       ``cli/commands/queue/``
   * - 5 (8, 9)
     - ``core/questions.py``, ``domains/questions.py``, ``cli/commands/ask/``, ``core/rules.py``,
       ``oracle/chainstep.py``, ``hosts/claude_code.py``, ``data/machines/session.yaml``,
       ``data/agents/``, app: questions, ``oracle/questions.py``
   * - 6 (10, 11)
     - app: questions, ``oracle/questions.py``, ``oracle/speech.py``, ``oracle/notify.py``
   * - 7 (12)
     - ``docs/architecture/interfaces/oracle-app/``, a common file: it keeps nobody waiting
   * - 8 (13 to 15)
     - app: signing, app: sessions, ``oracle/signing.py``, ``oracle/webactions.py``,
       ``oracle/talk.py``
   * - 9 (16, 17)
     - ``core/settings*.py``, ``domains/settings.py``, ``core/manifest.py``, ``core/rules.py``,
       ``core/rulings.py``, ``domains/signing.py``
   * - 10 (18, 19)
     - app: settings, ``oracle/settings.py``, ``oracle/push.py``, ``oracle/devices.py``,
       ``oracle/signing.py``, ``domains/guidelines.py``
   * - 11 (20 to 22)
     - ``oracle/documents/``, ``domains/docs.py``, app: documents
   * - 12 (23, 24)
     - app: documents, app: queues, ``core/needviews.py``, ``oracle/documents/``,
       ``domains/workitem.py``
   * - 13 (25 to 27)
     - it cannot say: its last increment takes the old page away and changes everything

The built files of the app (``data/oracle_app/``) are left out, as that record has it: whoever
lands second builds them again. Named as parts they would keep every two of these sessions
apart. They belong on this project's list of common files from the day the app is there.

**Left out, since no record states them:** every other entry on the queue on 2026-12-23. When
its turn comes in a batch, each looks for itself (:need:`DEC_ADR_046_D22`).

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
