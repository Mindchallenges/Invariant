.. _adr-051:

ADR-051 — Oracle clears away what ended tasks left and what can be made again, and warns before the disk is full
================================================================================================================

.. dec:: Oracle clears away what ended tasks left and what can be made again, and warns before the disk is full
   :id: DEC_ADR_051
   :status: accepted
   :amends: DEC_ADR_007_D18, DEC_ADR_009_D1, DEC_ADR_009_D7, DEC_ADR_027_D5, DEC_ADR_027_D25, DEC_ADR_045_I26B, DEC_ADR_046_D18, DEC_ADR_050_D6
   :affects: COMP_ORACLE_WATCHER, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_LEFTOVERS, COMP_ORACLE_HOSTCARDS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT, COMP_CLI_SESSION_NEXT, COMP_CORE_HEAVYTURN, COMP_CORE_HOME, COMP_CORE_SETTINGS_CATALOGUE, COMP_DOMAINS_HEAVYRUN, COMP_DOMAINS_MACSETTINGS, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_HOSTS_CLAUDE_CODE, COMP_HOSTS_MACHINE, COMP_ADAPTERS_BASE, COMP_CMD_ORACLE, COMP_APP_SDK

   - **Status:** Accepted by the user on 2026-12-31 (:ref:`ruling 14 <adr-051-ruling-14>`), with its departures from the mockup. :ref:`Rulings 0 to 14
     <adr-051-ruling-0>` are the user's. The decisions fill in what they leave open: each is a *design reading* the user may overrule, except where it
     repeats a ruling. No question is open.
   - **Backlog:** :need:`IDEA_120` (high, tier 2). Increment 1 is built (:need:`DEC_ADR_051_I1`), 2 to 5 are not.
   - **What must hold:** nothing of an open conversation, no work that never landed and no record of invariant is deleted. What is
     left over is *proved*; what is in doubt stays, and the screen says so.
   - **Related:** :need:`IDEA_121` (a conversation that is to be opened again keeps what it needs), :need:`IDEA_118` (the engine ends a
     session), :need:`BUG_286` (a list that recommended closing a window in use, since it had read one project alone).

Context
-------

On 2026-12-30 the disk ran full in the middle of a task. From then on every command of every open conversation was refused, and
nothing had warned. Temporary folders of conversations held 38 GB, going back four weeks; one tool's analysis cache held about 118 GB in
11 million files.

What was measured on this Mac on 2026-12-31, and what follows from it:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - What was found
     - What follows
   * - 137 GB of 960 are free
     - the warning of :ref:`ruling 4 <adr-051-ruling-4>` is near
   * - 929 temporary folders of conversations in two layouts. One names its conversation in its path. The other has a number and
       nothing else, and the host writes that number into the conversation's own record
     - whose a folder is can be proved, but by the adapter of the host alone (:need:`DEC_ADR_051_D3`)
   * - One of twelve such records named 14 different numbers: its own, and 13 it only spoke of
     - "the text names the folder" is **no** proof. The host's own entry about where it put the folder is
   * - A file that was read once is not marked again when it is read later. macOS moves the time of the last reading only at the first
       reading after a writing
     - a file somebody reads every day can look unused for weeks. So Oracle sets a mark first (:need:`DEC_ADR_051_D6`)
   * - Marking 20,000 files took 22 millionths of a second each, looking at them 4
     - 11 million files are marked once in about four minutes
   * - A count of 25 seconds did not finish for one cache
     - measuring is bounded in time, and a size can be "at least" (:need:`DEC_ADR_051_D10`)
   * - 22 GB of test copies gave back 3 GB when they were deleted
     - a size is never said to be what comes free
   * - Browsers without a window were still running four days after their task. Their command names a folder inside the task's temporary one
     - a program can be tied to a folder, and so to a task (:need:`DEC_ADR_051_D4`)
   * - The Mac lets no program look into the Trash, nor, without asking the user, into Downloads
     - two departures from the mockup, each since ruled (:ref:`rulings 11 <adr-051-ruling-11>` and :ref:`13 <adr-051-ruling-13>`)

Rulings
-------

All are the user's, given by question dialog, but for 12, which they typed. The choices they did not take are named where they were the recommended ones.

.. _adr-051-ruling-0:

**Ruling 0 — what goes by itself and what is only shown** (2026-12-30). Oracle deletes by itself the leftovers of ended tasks (test
copies, temporary folders, worktrees) and build caches, meaning what can be built or downloaded again. Anything else that is large it only
shows, with a button. It warns before the disk is full.

.. _adr-051-ruling-1:

**Ruling 1 — leftovers stay one day** (2026-12-31) after the task ended and its conversation closed: "One day, and at once when space is
short". It was said with the question: a folder with changes that never landed is not deleted, and an open conversation keeps all it has.

.. _adr-051-ruling-2:

**Ruling 2 — build caches go all the time,** "what was not used for a day": once a day, what nobody read or wrote for a day. Recommended
was a week.

.. _adr-051-ruling-3:

**Ruling 3 — four doubtful kinds go by themselves too:** "Files for phones that were connected once, System versions for simulators, unused
for a month, Simulated phones, unused for a month, Docker images that no container uses". The apps and test data on a simulated phone go
with it. Containers and their data are never touched.

.. _adr-051-ruling-4:

**Ruling 4 — "Warn under 100 GB, tasks wait under 50 GB".** An alert on the phone under 100 GB free. Under 50 GB no new task starts by
itself until there is room, and what is under way goes on. Both are settings. Recommended was 50 and 20.

.. _adr-051-ruling-5:

**Ruling 5 — programs an ended task left running:** "Oracle ends them with the leftovers". Only one that provably works in the folder of an
ended task, by its own number, just before the folder goes, and each is named in what was removed.

.. _adr-051-ruling-6:

**Ruling 6 — tasks under way:** "Test runs wait under 20 GB, and a large task is told to tidy up". Under 20 GB free no test run or build of
a task begins, and it is told why. A task whose temporary folder is over 10 GB is told to delete what it no longer needs.

.. _adr-051-ruling-7:

**Ruling 7 — the button on other large things:** "It puts them in the Trash", after one more question that names what goes. Emptying the
Trash is an entry of its own with a button. *Its last sentence is amended by* :ref:`ruling 11 <adr-051-ruling-11>`: there is no button.

.. _adr-051-ruling-8:

**Ruling 8 — the first clean-up:** "It shows you the list once, and your yes starts it". A row for each kind with its size, and each kind can
be left out. After that Oracle does it by itself.

.. _adr-051-ruling-9:

**Ruling 9 — the mockup is approved as drawn,** boards 38 to 44: "Yes, build it like this". In their words: "Regarding the large files do not
auto delete them just inform I can decide to put them in trash or not".

.. _adr-051-ruling-10:

**Ruling 10 — where large things are looked for:** "Your home folder, without what the Mac guards" (Documents, Desktop, Photos and the like), so that no
permission is ever asked for. Over 5 GB. The screen says how much was not looked at. In their words: "No auto delete". *Corrected by* :ref:`ruling 13
<adr-051-ruling-13>`: the question had named Downloads among what is found, which was wrong, since the Mac guards it too.

.. _adr-051-ruling-11:

**Ruling 11 — who empties the Trash** (2026-12-31): "You, at the Mac". Oracle has no button for it. The row says how much Oracle put there, and that its space comes free
once the user empties the Trash. Recommended was that Oracle does it through the Finder, with a permission given once at the Mac.

.. _adr-051-ruling-12:

**Ruling 12 — what goes to the Trash and what is deleted for good** (2026-12-31, typed in the conversation): "You should only put files in the trash that are important and
there is a chance that you make a mistake. For build caches and other stuff like that, you can just wipe them permanently." So the six kinds are deleted for good, by Oracle itself and
when the user presses "Remove these now". The Trash is for the other large things, on a press alone.

.. _adr-051-ruling-13:

**Ruling 13 — Downloads:** "No, leave it out" (2026-12-31). The Mac asks nothing, and the screen says that Downloads was not looked at. Recommended was to allow that one folder.

.. _adr-051-ruling-14:

**Ruling 14 — the design is accepted** (2026-12-31), with what departs from the mockup: "Yes, and put the five steps on the line". The question named that each kind asks for its yes when its
step is built; that the first list comes after a day of watching; that whatever cannot be proved to be left over stays, conversations outside the registered projects among it; and that the
Trash has no button.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/MGZu9SmbWtZQQfTQu4raT5 (the mockup of ruling 9; its projects, names and sizes are made up). The page of
record for the screens is :doc:`/architecture/interfaces/oracle-app/storage`.

Decisions
---------

What is deleted, and how it is known to be allowed (:doc:`ADR-051/D1`):

- :need:`D1 <DEC_ADR_051_D1>`: the rule that every action is confirmed first, amended for exactly six kinds
- :need:`D2 <DEC_ADR_051_D2>`: what is never touched
- :need:`D3 <DEC_ADR_051_D3>`: what proves that a folder is left over
- :need:`D4 <DEC_ADR_051_D4>`: which program is ended, and how
- :need:`D5 <DEC_ADR_051_D5>`: how a thing is removed: put aside, looked at once more, deleted
- :need:`D6 <DEC_ADR_051_D6>`: "not used for a day" is known by a mark Oracle sets
- :need:`D7 <DEC_ADR_051_D7>`: the caches and the four doubtful kinds, one by one

What is said, held and kept, and who does it (:doc:`ADR-051/D8`):

- :need:`D8 <DEC_ADR_051_D8>`: too little room holds new tasks and heavy runs, and a large task is told
- :need:`D9 <DEC_ADR_051_D9>`: when the alert is sent, and that it is not sent again and again
- :need:`D10 <DEC_ADR_051_D10>`: measuring is bounded, and a size is never a promise
- :need:`D11 <DEC_ADR_051_D11>`: who measures, who judges, who deletes, and in which program
- :need:`D12 <DEC_ADR_051_D12>`: the settings, which way is looser, and where the one yes is kept
- :need:`D13 <DEC_ADR_051_D13>`: what was removed is kept for 90 days, and names stay on the Mac
- :need:`D14 <DEC_ADR_051_D14>`: large things are shown, and go to the Trash on a press alone, which the user empties

The whole of it on one page:

.. mermaid::

   flowchart TD
       LOOK["A look: free space each 5 seconds, folders each hour, caches once a day"] --> KIND{"One of the six kinds?"}
       KIND -- "no, and over 5 GB" --> SHOW["Shown, with a button. Never deleted by Oracle"]
       KIND -- "yes" --> YES{"Did you say yes to this kind?"}
       YES -- "not yet" --> ASK["Asked once. Nothing goes"]
       YES -- "switched off" --> ONLY["Only shown, with a button"]
       YES -- "yes" --> PROOF{"Proved to be left over, or unused long enough?"}
       PROOF -- "no, or in doubt" --> STAYS["It stays"]
       PROOF -- "yes" --> ASIDE["Put aside, and looked at once more"]
       ASIDE -- "something changed" --> BACK["Put back"]
       ASIDE -- "still so" --> GONE["Deleted. Free space is measured before and after, and what went is written down"]

.. _adr-051-increments:

Increments
----------

Each lands by itself, is useful by itself, and is one session with one large test run. Nothing is deleted before increment 2, which
brings the first clean-up's yes with it. *Why the warning and the leftovers are two and not one:* the warning needs no yes, deletes nothing and
touches the chain and the heavy runs; the leftovers need the proof, the deleting, the record and the screen. Together they would be one landing
nobody can review, and the warning would wait for it. *Why 3 and 4 are two:* 3 rests on the mark and on folders; 4 asks three tools for
what they know and deletes through them.

Paths are under ``src/invariant/`` unless they begin otherwise. Left out, since every increment changes them: the architecture pages,
``cli/main.py``, and the app as it is built (``data/oracle_app/``).

.. list-table::
   :header-rows: 1
   :widths: 4 34 28 28 6

   * - #
     - What it builds
     - Parts it changes
     - Done when
     - Waits
   * - 1
     - **Oracle warns before the disk is full.** The free space is read at each tick; the row on the first screen, the two cards and the two
       alerts; under 50 GB nothing starts by itself, under 20 GB no heavy run begins, and a task whose temporary folder is over 10 GB is told
       (D8, D9; of D12 the four limits)
     - ``core/space.py``, ``core/home.py``, ``core/heavyturn.py``, ``core/settings_catalogue.py``, ``core/settings_words.py``, ``data/settings/catalogue.yaml``,
       ``domains/largetasks.py``, ``domains/macsettings.py``, ``hosts/disk.py``, ``hosts/claude_code.py``, ``hosts/claude_code_folders.py``,
       ``oracle/spacestep.py``, ``oracle/watcher.py``, ``oracle/chain.py``, ``oracle/chainstep.py``, ``oracle/chainview.py``, ``oracle/reads.py``, ``oracle/hostcards.py``,
       ``oracle/slots.py``, ``oracle/linehalts.py`` and who asks it, ``oracle/panel.py``, ``oracle/contract/``, ``cli/session_next.py``, ``cli/setting_facts.py``, ``cli/space_wiring.py``,
       ``oracle-app/src/``
     - with a free space the test sets: each side of each limit; one alert at each limit however often the space goes to and fro around it; a start by
       the user goes ahead; a hand-over and a batch wait too; a run that waits names the space and ends after 9 minutes with nothing recorded; an unknown free
       space holds nothing; a tick opens no file more than one and starts no program for it
     - none
   * - 2
     - **The leftovers of ended tasks go by themselves.** Temporary folders, test copies, worktrees of ended tasks and the programs in them; the
       first clean-up with its yes; the storage screen with this one kind; what was removed, for 90 days (D1 to D5, D10 to D13)
     - ``core/leftbehind.py``, ``core/home.py``, ``data/settings/catalogue.yaml``, ``domains/cleanup.py``, ``domains/session.py``, ``domains/macsettings.py``, ``hosts/disk.py``, ``hosts/programs.py``,
       ``hosts/claude_code_folders.py``, ``oracle/spacestep.py``, ``oracle/storage.py``, ``oracle/storagewords.py``, ``oracle/leftovers.py``, ``oracle/contract/``,
       ``cli/commands/oracle/``, ``cli/storage_wiring.py``, ``oracle-app/src/plugins/storage/``, ``oracle-app/src/plugins/registry.ts``, ``docs/guidelines/ruleset.yaml``
     - ``tests/`` over made-up projects, folders and programs: every row of the table of doubts in D3 stays, each by a test of its own; a project that cannot be read
       keeps everything; a link, another volume and another user's file are never followed or deleted; a program that starts to write between look and deletion keeps its
       folder; nothing goes before the yes, nor of a kind that was left out; an agent finds no command that deletes. Then once on this Mac, with the user's yes
     - 1
   * - 3
     - **Build caches that nobody used for a day go once a day.** The mark; the package stores and analysis caches of the tools, and the build
       folders of the registered projects (D6, D7)
     - ``core/unused.py``, ``domains/cleanup.py``, ``hosts/disk.py``, ``adapters/caches/``, ``adapters/base.py``, ``adapters/dart.py``, ``adapters/node.py``, ``adapters/python_.py``,
       ``adapters/swift_xcode.py``, ``data/settings/catalogue.yaml``, ``oracle/storagewords.py``, ``cli/storage_wiring.py``
     - a file that is read every day, and was written long ago, stays; one nobody read since its mark goes; where a volume keeps no reading times, only what is
       known by writing goes; a store whose pieces hang together goes whole or stays; an installed dependency and a file git keeps are never touched; a look that runs out of
       time goes on where it stopped
     - 2
   * - 4
     - **The four doubtful kinds go too:** files for phones once connected, simulator systems, simulated phones, Docker images (D7)
     - ``core/unused.py``, ``adapters/caches/``, ``data/settings/catalogue.yaml``, ``oracle/storagewords.py``, ``cli/storage_wiring.py``
     - each with a recorded answer of its tool: one that is in use, running, or of an unknown age stays; a tool that is not there or does not run is not started; no
       container, volume or container's data is in any command that is sent
     - 2
   * - 5
     - **Other large things are shown and can go to the Trash,** can be hidden, and the row that says what Oracle put in the Trash (D14)
     - ``domains/largethings.py``, ``hosts/disk.py``, ``hosts/trash.py``, ``data/settings/catalogue.yaml``, ``oracle/storage.py``, ``oracle/storagewords.py``, ``oracle/contract/``, ``cli/storage_wiring.py``,
       ``oracle-app/src/plugins/storage/``
     - nothing goes without the press, also under 20 GB; what changed since the look stays; no guarded folder is opened, Downloads among them (the test's file system says which were); nothing empties the Trash; no name of
       a file is in a log, an alert or the audit
     - 2

3, 4 and 5 wait for 2 alone, but all three change ``cli/storage_wiring.py`` and the settings' catalogue, so they go one after the other. :need:`IDEA_121` waits for none of
them and none waits for it: what it will keep is one more reason in the table of D3.

*The parts of 1 as they are built.* The record had named ``domains/heavyrun``, ``domains/pipeline``, ``domains/sweep``, ``oracle/batchstep``, ``oracle/linewords`` and the agents' texts too. None of them changes: the first three are handed the turn,
and the wait for space stands in it; the batch is handed the hold and its name by the chain's step.

What each building session owes besides: the pages of the new components, on their level, before its code; the plug-in's entry on the map and, for
each engine module that joins ``host.sdk.surface``, the user's signature (:ref:`ADR-045 ruling 40 <adr-045-ruling-40>`), asked for before the code rests on it.

Alternatives rejected
---------------------

- **By age or by name.** "Older than a week" would delete what an open task made on its first day, and "looks temporary" what a user put there.
- **A program of its own under launchd,** which would have to be installed, updated and watched as the two there are. The watcher starts a short one when there is something to do.
- **The watcher does it itself.** A look at the disk takes minutes, and the watcher has to be quick (:need:`ADR-050 <DEC_ADR_050>`).
- **The web page's program does it.** Not everybody has it, and what is left over is left over without it.
- **Each agent tidies up at its end.** It cannot be relied on, and one that was cut off never does it (:need:`IDEA_118`).
- **Oracle empties the Trash,** through the Finder (:ref:`ruling 11 <adr-051-ruling-11>`).
- **Everything goes to the Trash first.** It would take its space until somebody empties it, so a full disk would stay full (:ref:`ruling 12 <adr-051-ruling-12>`).
- **A cache's tool is switched to its own limit,** where it has one. That changes the user's settings of another program, and most have none.

.. toctree::
   :maxdepth: 1

   ADR-051/D1
   ADR-051/D8
   ADR-051/I1
