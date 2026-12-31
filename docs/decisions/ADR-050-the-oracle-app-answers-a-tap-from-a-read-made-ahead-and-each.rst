.. _adr-050:

ADR-050 — The Oracle app answers a tap from a read made ahead, and each screen keeps a budget in milliseconds
=============================================================================================================

.. dec:: The Oracle app answers a tap from a read made ahead, and each screen keeps a budget in milliseconds
   :id: DEC_ADR_050
   :status: accepted
   :amends: DEC_ADR_045_I5, DEC_ADR_045_I15
   :affects: COMP_ORACLE_AHEAD, COMP_ORACLE_LASTLOOK, COMP_ORACLE_SCAN, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_LEFTOVERS, COMP_ORACLE_GLANCES, COMP_ORACLE_READS, COMP_ORACLE_CONVERSATIONS, COMP_ORACLE_APPAPI, COMP_ORACLE_APPFILES, COMP_ORACLE_REVIEWS, COMP_ORACLE_WATCHER, COMP_APP_ENTITIES, COMP_APP_USE_CASES, COMP_APP_UI, COMP_APP_SDK, COMP_CORE_KEPT, COMP_CORE_YAMLREAD, COMP_CORE_ONELOOK, COMP_ORACLE_DOCUMENTS_LOOKED, COMP_ORACLE_DOCUMENTS_TASKS

   - **Status:** Accepted (2026-12-28). The user ordered it on 2026-12-27: the app first, then its
     performance, "it's extremely slow"; measured first, then a budget for each screen, a test that keeps
     it, and the mends in the order of what they save. The figures of the budget and the order are *design
     readings*, which the user may overrule.
   - **Closes:** BUG_243, one slow window that held up every screen.
   - **What must hold:** nothing shown is untrue or older than it says. What decides a sending, a sign-off,
     an action or a landing is still read anew.

Context: what was measured
--------------------------

On 2026-12-28 over a copy of this Mac's own records: six projects, about 360 session records in the largest.
A phone was stood for by a browser of 390 pixels, its processor slowed four times, 40 ms away.

.. list-table::
   :header-rows: 1
   :widths: 46 27 27

   * - What
     - From the tap to its content
     - The Mac's part of it
   * - The app opens at the lines
     - 2565 ms
     - 1600 to 2450 ms
   * - A project
     - 1945 ms
     - 1556 ms
   * - A question
     - 1708 ms
     - 1581 ms
   * - A conversation
     - 9654 ms
     - 3580 ms, each time
   * - Settings
     - 727 ms
     - 1300 ms, 536 ms at once again
   * - The Library, the first time since Oracle began
     - not taken
     - 10 to 18 s

**Two causes, told apart.** Free memory was 5 GB and the load 5 to 12, and the lines still took about two
seconds. So *the code's own work* is the cause on a quiet Mac: each poll read the whole machine again, since a
read was kept for two seconds and the app asks every five. *Load* multiplies it: of the watcher's last 2000 looks
the median took 2.7 s, one in ten more than 9.4 s, the worst 216 s, and the slow ones fell in the hour in which
another project's tests ran.

**Where two seconds went:** the scan 1.4 s, the chain 0.2 s, the landings read three times 0.26 s, three windows 0.1 s, and
0.4 s to draw the answer, in which the filed questions were read seven times. The watcher had made the same scan at
most five seconds before, in its own process, and written it down.

**What does not help enough.** With a parser of YAML twelve times as fast, and nothing parsed twice, the lines
still took 1.7 to 2.5 s. So a tap must not wait for a read of the machine at all.

Decisions
---------

.. dec:: The machine is read ahead while a device looks, and a request is answered from the last read
   :id: DEC_ADR_050_D1
   :status: accepted
   :part_of: DEC_ADR_050
   :amends: DEC_ADR_045_I5
   :affects: COMP_ORACLE_AHEAD, COMP_ORACLE_READS

   One background thread of the web agent reads the machine, and requests take what it read last. How:
   :doc:`/architecture/components/oracle/reads-made-ahead`.

   - **While somebody looks.** Each request of a trusted device to the app counts as a look, on whatever screen it is open, and the app's own page
     too, so that the read is under way before the page asks for its lines. Five minutes after the last look the
     thread rests until the next. *Why five:* a phone put away for a moment is answered at once when it is taken
     up again. Reading costs about a seventh of one processor for that long.
   - **One at a time.** A read is never begun while one runs, and after a slow one the thread rests as
     long as that took, five seconds at most. Nothing piles up.
   - **How old an answer may be.** Up to 30 s it is given at once; from 15 s on the app calls it
     stale, as it always did. An older one is given only when three seconds of waiting brought no newer, and only while it is two minutes at
     most since it was *made*, or no longer than a read takes where that is more. The time a Mac slept counts too, though one of its clocks
     stands still meanwhile. Under heavy load a tap so shows what was, with its age, where it showed an error before.
   - **Whoever waits gets the first read that began after they asked,** whatever its age is by the time it is made: there is none newer, and
     its age is said. So a Mac on which each read takes minutes still answers.
   - **Nobody waits for ever** for the shared read. After 15 seconds a request is refused in plain words. *Why 15:* the app itself gives up on an
     answer then, so a longer wait answers nobody and only keeps one of the web agent's places. It began to count earlier, so the sentence
     is seldom seen. The next poll takes what was made meanwhile. What scans for itself (a permission's or an action's sheet, a sending) waits as long as its scan takes, as before.
   - **A read that fails** takes away what was kept. Who asks then hears that it failed, as before.
   - **The first screen is made with the read,** for as long as somebody asks for it, so that a tap on it
     opens no file but the one that says who is trusted.
   - **A screen that asks for more than the read** is made ahead only while it is open itself, beside the thread and not on it (:need:`DEC_ADR_050_I5`).
   - **It ends with the page.** Before it begins and after it has ended each request reads for itself.
   - *Weighed and not taken:* a longer keeping without a thread, since the first to ask after it ran out waits as long as
     ever; a push to the phone instead of its polls, since that mends no first tap; a program of its own for the reads, since
     the watcher is one already.

.. dec:: What the watcher saw is what the app shows; the web agent scans by itself only where that will not do
   :id: DEC_ADR_050_D2
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_ORACLE_LASTLOOK, COMP_ORACLE_WATCHER

   The watcher writes the assessed document every five seconds (``oracle/snapshot.json``). The old page has read
   it since it was built. Now the app's reads take it too, so the Mac is scanned once and not twice.

   - **It will do** where it is whole, was made by the same build as the web agent runs, and began at
     most 30 s ago; and, after something was done from the app, only where it began after that.
     *Why the same build:* another one may name things otherwise, and says of itself what this one would say untruly.
   - **Else** the web agent scans, every five seconds while somebody looks.
   - **It is as old as its scan's beginning,** not as its file: nothing in it is older.
   - **The checkpoints' answers.** The watcher asks them in the background, and so has them where a
     first scan of the web agent has none yet. Such a scan takes them over from the last document, marked as
     earlier answers where the task has moved since, which is what the cache itself says of them.
   - *Weighed:* what waits for a filed question and what an open dialog asks stand in the document as in the web agent's
     own scan, by the same hands. How long a task may be silent is then the watcher's setting for both, where the two could differ.

.. dec:: Every answer says how old its read is, and the app counts from there
   :id: DEC_ADR_050_D3
   :status: accepted
   :part_of: DEC_ADR_050
   :amends: DEC_ADR_045_I4
   :affects: COMP_ORACLE_APPAPI, COMP_ORACLE_AHEAD, COMP_APP_ENTITIES, COMP_APP_USE_CASES, COMP_APP_UI

   The envelope has ``age`` beside ``data``: the seconds since the oldest read began that the answer rests on, or null
   where it rests on none.

   - **An age and not a time,** since the clocks of a phone and a Mac differ.
   - **The app counts from when it asked,** less that age. The way back is so never left out, nor is a phone that slept while
     the answer was on its way.
   - **The header says the oldest of all that is read again and again on the open page:** what the Mac says of itself, and
     whatever the open screen and its sheets show. It went by the first alone, which rests on no read of the machine. A read that
     fails or takes long leaves what stands there as old as it was, so the header counts on. Only what is not asked any more, since its screen or
     its sheet is closed, is not counted.
   - **What is read once is not counted:** further stops, what was said before, a page of the Library. Nor are the Library's notes and the tasks behind
     a page, which are read at a slower beat of their own and would call every page stale between two of them. **Drawn again from the app's memory it would be older than anybody says,** so it is not kept there; only
     further stops are, and those are counted until they are read again (:need:`DEC_ADR_050_D10`).
   - **What the age does not say.** Until increment 2 some things were read again only once a minute, and could be that much older
     than the age: settings, backlog, house rules' titles, programs and their folders, the tasks that began today, what git says of a folder. The week's limit was read once, when the page began to be served. Now each of
     them is read, looked at or asked with the read itself (:need:`DEC_ADR_050_D7`). Where the user's own file cannot be read, nothing from before stands in its place: the screen says that it
     cannot be checked and that nothing starts by itself until it can, which is what the watcher does then. Three things are left. *Which of two variables a program was given when it
     was started* is asked once for each program: that is over when it starts, so it cannot become another. *What the checkpoints answered* comes from the
     background, and is marked as an earlier answer where the task has moved since. Where something else changed that they look at, as a file in the task's folder, the answer can be older than the read and
     does not say so. The step itself asks anew when it is taken. *Why a line waits* is what the watcher
     wrote down at its last step, which judges it anew each time. It can be up to one step older than the read, about five seconds, longer on a busy Mac. So what ended just now can be named until the next step; a start
     is judged again before it is made. While the watcher does not run it stands as it was, and nothing starts by itself either. The whole list is in
     :doc:`/architecture/components/oracle/reads-made-ahead`.
   - **What acts is as fresh as what is shown.** A setting the page reads with each read is asked anew by the program that acts on it too, at each of its steps. Else the page would say truly what is set,
     and untruly what comes of it.
   - **One request, one read.** All of an answer is of the same moment, also where a new read came meanwhile.

.. dec:: What was done is seen by the next look, and what decides is read anew
   :id: DEC_ADR_050_D4
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_ORACLE_AHEAD, COMP_ORACLE_CONVERSATIONS

   - After anything sent from the app, and after an action has ended, whoever asks then is given only a read that began later. The thread
     begins it at once, before anybody asks. A look that waited already when it happened may get one that began before it, after the look
     itself: its age is said, and the next poll has the later one. Otherwise many deeds one after the other would keep a look waiting.
   - A request that changes something reads anew itself wherever it asks for the machine, so nothing is decided on what was
     read ahead. The talker, the actions and the landings scan for themselves, as before.
   - **An action, and the sheet that asks before it, scan the one project they are about.** What it is judged on is what a scan of all projects would say of that project, the facts of
     other projects among it (:need:`DEC_ADR_050_I5`).
   - ``GET /conversation`` takes the shared read for whose window it is and how it stands. What was said and what it asks are read
     from the conversation for each look, as before. A sending still begins with a scan of its own, and so does the sheet of a permission.
   - **When it has really happened.** A message is typed five seconds after it was sent, and an action or a signed run ends later than its
     tap. Each of these writes a line in the page's audit when it does. What was read is let go of with every such line, so also when a message was
     typed and when it arrived. That holds for the old page too, whose deeds write the same lines.
   - **What is done elsewhere,** at the keyboard, in a conversation or by the watcher, lets go of nothing. Until the watcher looks again,
     a screen shows what was before it, and its age says so.
   - The name of a task on a running action's strip is taken from whatever was read last: it decides nothing.

.. dec:: A slow window costs its own row, and no screen
   :id: DEC_ADR_050_D5
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_ORACLE_GLANCES, COMP_ORACLE_READS, COMP_ORACLE_TALKREADS

   Where a record names a prompt and the program says nothing itself, its window is looked at. That look now waits a second at
   most, and while a slow one has not come back its window is not asked again. The row then stands as its
   record has it, which is what is done with any window nobody can look into. A conversation that is open in the app, and a
   sending, still wait for their window as long as it needs.

.. dec:: Each screen has a budget, and a test keeps what can be counted of it
   :id: DEC_ADR_050_D6
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_ORACLE_AHEAD, COMP_ORACLE_APPAPI

   The budget is for a quiet Mac and the slowed browser above, while the app is open. *Where the figures
   are from:* up to a tenth of a second reads as at once and up to a second keeps a thought together. The way to the Mac and
   back and the drawing on a slow phone take 200 to 500 ms of it, so the Mac has what is left. "The Mac's part" is
   the route's answer on the Mac itself.

   .. list-table::
      :header-rows: 1
      :widths: 40 22 20 18

      * - Screen
        - Tap to content
        - The Mac's part
        - Met with
      * - The app opens at the lines
        - 1500 ms
        - 100 ms
        - 1
      * - A project
        - 700 ms
        - 250 ms
        - 1
      * - A stop's sheet, a task
        - 700 ms
        - 250 ms
        - 1
      * - A question
        - 700 ms
        - 100 ms
        - 1
      * - A conversation
        - 1000 ms
        - 400 ms
        - 1
      * - Inspections, the week's budget
        - 700 ms
        - 150 ms
        - 1
      * - Settings, a new task, a new conversation
        - 700 ms
        - 250 ms
        - 2
      * - House rules
        - 1000 ms
        - 300 ms
        - 2
      * - The Library, a page of it, its search
        - 1000 ms
        - 200 ms
        - 3
      * - What was left behind
        - 1000 ms
        - 300 ms
        - 5
      * - An action's sheet
        - 700 ms
        - 250 ms
        - 5
      * - The storage (:need:`DEC_ADR_051_D10`)
        - 700 ms
        - 250 ms
        - ADR-051, 2
      * - Any screen that was open before
        - 100 ms
        - none: its last answer is drawn
        - 4

   Beside them, in the Mac's part: the first look after nobody looked for five minutes 2000 ms, then 1000 ms with 2; the
   first look after something was done 3000 ms, then 1500 ms with 2; the first look since Oracle began 6000 ms,
   then 3000 ms with 2. The first load of the app, 1100 KB, then 400 KB with 6.

   **The test** (``tests/test_oracle_speed.py``) makes a machine of this size and asks the served app. It counts, since a count is
   the same on a busy Mac: a look that finds a read ready starts no program, reads no YAML and opens no file but
   those its row in the test's table names; a second look at an unchanged machine reads nothing again; the first load is no
   bigger than its budget. Its one time is that of the *processor* for a route, not of the clock, and may be three
   times the budget: other programs take away the clock and not the processor's count, and a processor that shares its caches is slower by less than that.
   A later increment lowers its figures there in the same change.

   **Three figures were not met** when increment 1 was measured: the first look after a pause in one of three, and in two of twelve the first after something was
   done; and the Mac's part of the inspections was over once, the first time they were asked for (:need:`DEC_ADR_050_I1`). No figure was changed for that.
   Increment 2 met the first two, and the inspections took 29 ms that first time. In its own rows Settings was over in eight of 49 looks and a new task in one of 49, on a Mac that was not quiet
   (:need:`DEC_ADR_050_I2`). No figure was changed for that either.
   Increment 3 met its row but for two searches of sixty, of 201 and 360 ms (:need:`DEC_ADR_050_I3`).
   Increment 5 met its two rows but for the sheets that are asked for while the thread reads: more than one in ten took over 250 ms on the Mac, and one tap of 24 took 713 ms (:need:`DEC_ADR_050_I5`).
   Increment 6 met its figure: the page and the files it names are 325 KB, counted in thousands, where they were 1069, and 369 KB with the typeface and the headers, which is what the test counts (:need:`DEC_ADR_050_I6`).
   **The last row does not hold for every screen,** by the design of increment 4: a conversation, a task, what was left behind, a page of the Library and the alerts' sheet are not kept, and nothing is drawn that is from before something was done or older than ten minutes.
   :need:`DEC_ADR_050_I4` says why for each, and has what was measured of the others.

.. dec:: What did not change is known by its text or its stamp, never by a clock
   :id: DEC_ADR_050_D7
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_CORE_KEPT, COMP_CORE_ITEMS, COMP_ORACLE_SCAN, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_REVIEWS, COMP_ORACLE_KEPTRULES, COMP_ORACLE_SETTINGS

   How: :doc:`/architecture/components/core/kept`.

   - **By its text** where a value follows from one text alone: YAML and a page of the backlog. The file is read each time, which takes a
     twentieth of a millisecond, and only the parsing is saved. *Why not by the file's stamp:* a text is known for certain, and no question is left of which files a value was made from.
     So it may serve a gate too. A machine of states is kept so as well.
   - **By its stamp** where reading itself is what costs: the hundreds of records of a project. Only Oracle's readers have that. A command reads its records as before.
   - **What is made of several files,** a project's settings above all, is not kept. It is made anew from kept parts, in 2 to 6 ms a project. A ruleset takes up to 100 ms, so it is kept by all
     it was made from (:need:`COMP_ORACLE_KEPTRULES`).
   - **What has no file is asked with each read:** git, the table of programs, the windows. Side by side while the files are read, and each question once
     (:need:`DEC_ADR_050_D9`). That is two small programs for each project with each scan, two for all of them together, and two more for each project
     where a read is made of it, where 77 ran once a minute. *What it costs:* more of them in all, some ten milliseconds of the processor each, and far less than the parsing that is gone.
   - *Weighed:* counting a minute's keeping into the age would call every screen stale, since the app does so from 15 s on. Keeping git's
     answers by the files of ``.git`` was not taken: what git answers rests on more of them than can be named (its settings may include others).

.. dec:: The fast parser reads only what both parsers are known to read alike
   :id: DEC_ADR_050_D8
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_CORE_YAMLREAD, COMP_CORE_MANIFEST, COMP_CORE_GUIDELINES, COMP_CORE_ITEMS

   ``core/yamlread`` is the one place that knows of two parsers. How it chooses, and how the forms were found: :doc:`/architecture/components/core/yamlread`.

   - **Every error is the slow parser's,** so its words and its place are what they were.
   - **Sorted out beforehand, not afterwards.** The fast parser reads thousands of texts the slow one refuses, so "try the fast one first" would have let a broken settings file pass.
   - **Who goes through it:** whatever is on the way of a read or of a screen of the app. The others may follow, one line each. ``yaml.compose``, which says where in a text something stands, stays the slow parser's:
     it is asked only for a change.

.. dec:: What several readers ask of one moment is asked once
   :id: DEC_ADR_050_D9
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_CORE_ONELOOK, COMP_CORE_GIT, COMP_ORACLE_PROJECTREADS, COMP_ORACLE_SCAN, COMP_ORACLE_READS, COMP_ORACLE_AHEAD

   A look is a scan, the read made of its document, or one request that only shows something: :doc:`/architecture/components/core/onelook`.
   In it a project's settings, its backlog and git's word on a folder are asked once.

   - **It ends with the look,** so it never makes anything older than the look's beginning, which is what the age says.
   - **Not for what decides.** A request that changes something opens none, nor does any command. A scan opens one of its own, so a scan that is made for a decision asks everything anew.
   - *Weighed:* handing the settings from reader to reader. The readers are four, made in three places, and each would have had to know what the others need.

.. dec:: A screen is drawn from its last answer at once, with its age, and never from before something was done
   :id: DEC_ADR_050_D10
   :status: accepted
   :part_of: DEC_ADR_050
   :affects: COMP_APP_ENTITIES, COMP_APP_USE_CASES, COMP_APP_UI, COMP_APP_SDK, COMP_APP_QUEUES

   The app remembers the last answer to each question it asks again and again, in the page's memory and nowhere else. A screen that is opened again is drawn from it in its first drawing, and asks the Mac in the same moment.
   How: :need:`COMP_APP_USE_CASES` and :doc:`/architecture/functions/oracle-app/a-tap-finds-its-answer-ready`.

   - **It is as old as it was.** It counts in the header's age from the moment it is drawn, by the time it is from, until a newer answer stands in its place.
   - **Ten minutes at most,** and twenty answers. The time a phone slept counts. After that an answer is not only not drawn: its text is gone from the memory, whether or not anybody asks for it.
   - **Whatever is sent empties it,** when it is sent and again when it has ended, and so does an action, a change, a message or a sign-off that the app sees come to its end. What was asked for before that is not remembered when it comes.
     What is sent and changes nothing, or one thing alone, says so itself.
   - **A refusal takes it away,** from the screen and from the memory. Silence does not. Where the device is not trusted any more, the page has moved or the Mac speaks another version, everything goes, whoever was told so: a read, a sending or a picture. So does what stands on an open screen from the memory alone. What the Mac said to that very screen stays, as before.
   - **It decides nothing.** What is sent on the strength of what a screen shows is judged by the Mac as things stand then, as before (:need:`DEC_ADR_050_D4`). Where the Mac could not tell, the answer is not remembered, or nothing is sent from it until the Mac has said it again, as with a question and a passkey that waits.
   - **What must go for privacy is never in it:** a conversation, a task, what was left behind (:need:`DEC_ADR_029_D24`). An answer is remembered only where its feature asks for that, so to forget to ask keeps nothing.
   - **By its whole address,** so no screen is drawn with the answer of another.
   - **The screen's page is kept with it.** The page is a file without anything of the Mac's in it. The router keeps that of each address somebody came to for as long as the app is loaded, so that a screen opened again asks the Mac for nothing before it is drawn, also without a connection.

Increments
----------

In the order of what they save, which is how long it is times how often it is met. Each lands by itself. What 1 saved is
measured (:need:`DEC_ADR_050_I1`), and so is what 6 saved; the savings of the others are expected, from what was measured after 1.

.. list-table::
   :header-rows: 1
   :widths: 4 20 26 28 22

   * - #
     - What
     - What it saves
     - Done when
     - What it changes
   * - 1
     - **Built.** The machine is read ahead (D1 to D5), and the test of the budget (D6)
     - 1.5 to 9 s at almost every tap
     - The first six rows of the budget hold, but for what :need:`DEC_ADR_050_I1` lists as not measured or not met; BUG_243 is closed
     - ``src/invariant/oracle/``, ``src/invariant/cli/``, ``oracle-app/src/``
   * - 2
     - **Built.** What did not change is not parsed again: settings files, house rules, records and the backlog are kept by their
       text or their stamp (D7, D9), and YAML is read by the fast parser where that is certain, with the same results, the same errors and their places (D8)
     - 0.5 s at each look at a new task, 1 s at Settings and 3 s at the house rules where a minute has passed, about 1 s of
       the look after a pause and of the one after something was done; the watcher's own look gets shorter for all
     - Rows 7 and 8 and the three figures below the table hold; every text of an error is the same with either parser; nothing shown is older than
       its age says (D3, "What the age does not say")
     - ``src/invariant/core/``, ``src/invariant/oracle/``, ``src/invariant/cli/``, ``src/invariant/hosts/``
   * - 3
     - **Built.** The Library reads its marks once a look and not once a page, and asks git once for all pages of a task
     - 12 s at its first opening after each start of Oracle and 7 s each time somebody comes back to it from a page, 1.5 s at each "Tasks behind this page"
     - Row 9 holds, its first opening within 3000 ms
     - ``src/invariant/oracle/documents/``, ``src/invariant/core/git.py``
   * - 4
     - **Built.** The app keeps each screen's last answer in its memory and draws it at once, with its age; what was let go for
       privacy is not kept (D10)
     - 0.1 to 0.5 s at each screen that was open before, more on a poor connection, and the words "Opening it."
     - The last row holds, but for what :need:`DEC_ADR_050_I4` lists as not kept or not met; what is drawn says its true age
     - ``oracle-app/src/``
   * - 5
     - **Built.** What was left behind is looked at ahead while its screen is open, and the sheet of an action scans its own project alone
     - 1 s there once a minute, 1 s at each sheet that asks before it does
     - Rows 10 and 11 hold, but for what :need:`DEC_ADR_050_I5` lists as not measured or not met
     - ``src/invariant/oracle/``, ``src/invariant/cli/``
   * - 6
     - **Built.** The app's own files are sent compressed to whoever takes that
     - 700 KB of the first load: 0.2 s over a good connection, near the Mac or far away, and 3 s of 6.6 over a slow one, 1.6 Mbit/s (measured, :need:`DEC_ADR_050_I6`)
     - The first load is under 400 KB; no answer with a secret is compressed
     - ``src/invariant/oracle/appfiles.py``, ``src/invariant/oracle/appapi.py``, ``src/invariant/oracle/exchange.py``, ``src/invariant/oracle/web.py``
   * - 7
     - The landings are matched with what follows them through a table and not each with each, and projects are scanned side by side
     - 0.1 to 0.3 s of each read, half of the watcher's look
     - A look of the watcher takes under 700 ms on this Mac
     - ``src/invariant/oracle/reviews.py``, ``src/invariant/oracle/scan.py``

.. toctree::
   :maxdepth: 1

   ADR-050/I1
   ADR-050/I2
   ADR-050/I3
   ADR-050/I4
   ADR-050/I5
   ADR-050/I6
