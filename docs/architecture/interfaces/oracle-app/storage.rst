Storage
=======

.. ui:: The app's screen for storage
   :id: UI_APP_STORAGE
   :uses: COMP_APP_SDK, COMP_ORACLE_SLOTS, COMP_ORACLE_HOSTCARDS
   :decided_by: DEC_ADR_051, DEC_ADR_051_D12, DEC_ADR_051_D13, DEC_ADR_051_D14

   How much is free on the Mac, what the user has to decide about, what Oracle removes by itself, and what it removed.

**Approved. Increment 1 is built, the rest is not.** Boards 38 to 44, drawn and approved on 2026-12-31 (:ref:`ruling 9 <adr-051-ruling-9>`), and accepted with what departs from them (:ref:`ruling 14 <adr-051-ruling-14>`), in the words of :ref:`ADR-045 ruling 37 <adr-045-ruling-37>`. The mockup is
not in the repository, so this page is the design of record. Which increment brings which part is said at the part (:ref:`adr-051-increments`). What is deleted, and what proves that it may be, is :need:`DEC_ADR_051`.

.. mermaid::

   stateDiagram-v2
       Lines --> Storage: the row "137 GB free on the Mac", or a card's "See what is large"
       Lines --> FirstCleanUp: "Look at the list", on its card
       FirstCleanUp --> Storage: Remove these
       FirstCleanUp --> Lines: Not now
       Storage --> Large: a large thing
       Storage --> Kind: what Oracle removes by itself
       Storage --> FirstCleanUp: a kind that waits for your yes
       Storage --> Removed: What was removed
       Kind --> Storage: Only show it from now on
       Kind --> Passkey: Let Oracle remove it
       Removed --> OneOfThem: a row
       Removed --> Storage: Storage, back

One screen, ``storage``, and one behind it, ``removed``, both with the tab "Lines" lit. The projects, names and sizes on this page are made up.

38 · The first screen
---------------------

Under the lines, the first of the counts: "**137 GB free on the Mac**", below it in ``dim`` "Oracle removed 6.7 GB in files today.", and an arrow. The whole row opens the storage. *Increment 1,* where there is no such screen yet, opens Settings at the first of the four limits, "Tell me when less is free than", with the group "Storage" behind it.

.. list-table:: Its second line, the first that holds
   :header-rows: 1
   :widths: 48 52

   * - Case
     - It says
   * - something is being removed now
     - "Oracle is removing leftovers now."
   * - a kind waits for the yes, and nothing was ever removed
     - "Nothing is removed yet."
   * - something was removed today
     - "Oracle removed 6.7 GB in files today."
   * - else
     - "Oracle removed nothing today."
   * - before increment 2: 100 GB or more are free
     - "You are told under 100 GB."
   * - before increment 2: under 100 GB
     - "Under 50 GB no new task starts by itself."; under 50 "New tasks wait until 50 GB are free."; under 20 "New tasks wait until 50 GB are free, test runs until 20."
   * - the free space cannot be read
     - the row says "The space on the Mac cannot be read now" and has no second line

A count with a second line is such a row, as high and as wide as that of the suggestions (:doc:`suggestions`). A count without one stands with the others in ``dim``, also this one while the space cannot be read (*design reading*). In an app without the screen it leads to, the row has no arrow and is no link.

39 · The first clean-up asks once
---------------------------------

*Increment 2, and once more when 3 and 4 bring further kinds.* **One card among the calls for all kinds that wait,** however many there are, after what holds an agent and before what is cut off:

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - What waits
     - The card
   * - every kind that is there, since nothing was agreed yet
     - "**The first clean-up waits for your yes.** About 157 GB in files that ended tasks left behind or that can be made again. Until then Oracle removes nothing."
   * - one kind that came later
     - "**One more kind waits for your yes:** Docker images, about 14 GB in files. Until then none of them is removed."
   * - several that came later
     - "**4 more kinds wait for your yes.** About 62 GB in files. Until then none of that is removed."

Its button is "Look at the list" each time, and it opens the one list below, with a switch for each kind that waits. In the first day of a kind there is no card for it, since Oracle has to have watched for a day (:need:`DEC_ADR_051_D3`, :need:`DEC_ADR_051_D6`); its row on the
storage says "Oracle watches for a day first."

The sheet, under "Asked once": "The first clean-up", later "One more kind" or "4 more kinds". "This goes now, and from then on Oracle removes the same kinds by itself, without asking. It cannot be brought back." Then a row for each kind, with a switch that is on:

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - The row
     - Below it
   * - "Leftovers of ended tasks, about 31 GB"
     - "212 temporary folders, 2 task folders, and 3 programs that still run in them. A day after the task’s end."
   * - "Build caches, about 64 GB"
     - "Build folders of your projects, package stores and the analysis cache. What nobody used for a day."
   * - "Files for phones once connected, about 12 GB"
     - "Made again when such a phone is connected."
   * - "System versions for simulators, about 27 GB"
     - "2 of 4, unused for a month. Needed again, each is a long download."
   * - "Simulated phones, about 9 GB"
     - "6, unused for a month. The apps on them go too, with what was entered there."
   * - "Docker images, about 14 GB"
     - "11 that no container uses. Containers and their data stay."

A row without anything in it is not drawn; what comes later under that kind asks then. In ``dim`` "Never touched: open conversations, changes that never landed, Oracle’s own records." The buttons: "Remove these, about 157 GB in files" (main), whose sum follows the switches; "Not now". With every
switch off the first is gone.

After the yes the storage is open, and says first "It is being removed now, which can take some minutes. What came free is measured afterwards."

40 · Storage
------------

From the top: "All lines", back; "137 GB free" as the title and in ``dim`` "of 960 GB on the Mac"; a bar with what is in use filled, read aloud as "823 of 960 GB in use"; the first line; then what you decide, what Oracle removes by itself, what was removed, and what was not looked at.

**The first line says whether something is asked, and what happens if you do nothing.** Where something was just done here, what became of it stands before it: "It is in the Trash. Its space comes free once you empty the Trash on the Mac." or "It is not shown again."

.. list-table:: The first line, the first that holds
   :header-rows: 1
   :widths: 34 66

   * - Case
     - It says
   * - Oracle keeps no watch
     - "This is your call. Oracle keeps no watch on this Mac now, so nothing is removed and nothing is measured until it does. Start its watch on the Mac: invariant oracle install."
   * - the free space cannot be read
     - "The space on the Mac cannot be read now. Oracle asks again by itself."
   * - a kind waits for your yes
     - "This is your call: the first clean-up waits for your yes. Nothing is removed before it.", or "One more kind waits for your yes. None of it is removed before that.", or "4 more kinds wait for your yes. None of that is removed before it.", with "Look at the list" below it. Under 50 GB then "New tasks wait until 50 GB are free."
   * - under 50 GB
     - "This is your call: new tasks wait until 50 GB are free. What is large stays until you decide about it."; under 20 GB also "Test runs wait until 20 GB are free."
   * - under 100 GB
     - "This is your call: space is getting short. What is large stays until you decide about it, and under 50 GB new tasks wait."
   * - else
     - "No calls for you here. There is room, and what is large stays until you decide about it. You are told under 100 GB, and under 50 GB new tasks wait."

Where the list has nothing large, and before increment 5, "What is large stays …" is not said. Below 100 GB there stands in its place "Make room on the Mac: delete what you no longer need there."

**For you to decide.** *Increment 5.* "Oracle never removes these by itself." A row for each large thing, the largest first: its name, what is known of it, "about 38 GB" at the right, and an arrow. "App archives", "14 builds that were sent out. They cannot be made again."; "A virtual computer, “Windows test”", "Last changed 3 weeks
ago"; "A language model, 2 files", "Last changed in October". Past ten, "4 more" opens them in place. Last the row "The Trash" (below). With nothing here: "Nothing else over 5 GB was found." Folded at the end "1 thing is not shown", with "Show it again" on each.

**Oracle removes by itself.** A row for each kind that is there on this Mac:

.. list-table::
   :header-rows: 1
   :widths: 36 64

   * - How it stands
     - It says
   * - it removes it
     - "A day after a task has ended.", "Once a day, what nobody used for a day.", "Once a day, what nobody used for a month."
   * - it waits for the yes
     - "Waits for your yes.", with its size
   * - it was left out, or switched off
     - "You left this out. It is only shown.", with its size
   * - it is watched for the first time
     - "Oracle watches for a day first."
   * - some of it stays in doubt
     - after the sentence above "3 folders stay, since it is not certain that they are left over."
   * - it cannot be told
     - "Website cannot be read, so nothing of ended tasks is removed until it can."; "Docker does not run, so its images were not looked at."

**What was removed,** one row: "6.7 GB in files today, 22 GB yesterday".

At the end in ``dim``: "About 460 GB lie where the Mac lets no program look, or were not looked at. Downloads, Documents and Desktop are among them. A size is what the files measure. Less than that can come free, since copies share their space. Looked at 40 minutes ago."

A size is "about 31 GB". Where the look did not finish it is "at least 118 GB", and before there was one "not measured yet".

A kind, opened
~~~~~~~~~~~~~~

A sheet under "Oracle removes by itself": the kind's name and what it is, as on the first clean-up. Which of its things stay in doubt, each with its reason, "“Round the totals”, Billing: a change in its folder never landed.", three and then "2 more". Then in ``dim`` "If you switch it off, it is only shown from then on, with a button. To
switch it on again needs your passkey, since what goes cannot be brought back." and "Only show it from now on"; "Go back".

One that is only shown: "It is only shown. To let Oracle remove it by itself needs your passkey.", with "Let Oracle remove it", which goes on as every looser setting does (:doc:`/architecture/functions/oracle-app/a-setting-is-changed`), and "Remove these now", which asks "Remove these now?" with how many there are and that they cannot be brought back: they are deleted, and do not go to the Trash (:ref:`ruling 12 <adr-051-ruling-12>`).

41 · Something large, opened
----------------------------

*Increment 5.* A sheet under "For you to decide": the thing's name; "About 38 GB. A folder, last changed in August."; on the ground of a block "**Put it in the Trash?** You can take it back from there on the Mac. The space comes free once you empty the Trash there."; in ``dim`` "Looked at once more when you confirm. If it changed since, it stays."; Technical details with
where it lies. "Put it in the Trash" (main), "Do not show it again", "Go back".

.. list-table:: After it, and why there is no button
   :header-rows: 1
   :widths: 42 58

   * - Case
     - It says
   * - it is in the Trash
     - "It is in the Trash. Its space comes free once you empty the Trash on the Mac.", and it is gone from the list
   * - it changed, or a program has it open
     - "It is not as it was when you looked, so it stays." or "A program has it open, so it stays."
   * - it is a registered project, Oracle's own, or what the agents' program keeps
     - in the button's place "This is one of your projects.", "Oracle needs this.", "Your conversations are kept here."
   * - this system has no Trash Oracle knows
     - in the button's place "It can only be removed on the computer itself."

The Trash
~~~~~~~~~

*Increment 5.* A row with no arrow and no button (:ref:`ruling 11 <adr-051-ruling-11>`): "The Trash", "Oracle put about 38 GB there in the last 30 days. Its space comes free once you empty the Trash on the Mac." It is there only while Oracle has put something in within that time.

42 · Under 100 GB: you are told
-------------------------------

*Increment 1.* A card among the calls (its kind is ``space``), after what holds a task or a line and before what is cut off: "**86 GB are free on the Mac.** Under 50 GB no new task starts by itself." After it one sentence on what Oracle does, where one is true:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Case
     - It says
   * - it is removing something now, or a clean-up for this shortage has not ended
     - "Oracle is removing what it may."
   * - a clean-up that began after the space fell under the limit has ended, nothing was cut off in it, and no kind waits for the yes
     - "Oracle has removed all it may; four large things are for you to decide.", without a large thing "Oracle has removed all it may."
   * - a kind waits for the yes; Oracle keeps no watch; or it is increment 1, which removes nothing
     - nothing. The card of board 39 stands above this one, where a kind waits

The button is "See what is large"; before there is such a list "Open the storage"; and in increment 1, where nothing can be done from here, "Make room on the Mac: delete what you no longer need there." stands in its place.

**The alert** says the first two sentences and no name (:need:`DEC_ADR_051_D9`). A tap on it opens the storage, and in increment 1, which has no such screen, the first screen, where the card is.

43 · Under 50 GB: new tasks wait
--------------------------------

*Increment 1.* The same card with other words, in the place of board 42's: "**Only 44 GB are free on the Mac.** No new task starts by itself until 50 GB are free again. What is under way goes on.", then what Oracle does, by the table above, and under 20 GB "Test runs and builds wait until 20 GB are free." **It has board 42's button:** "See what is large"; before there is
such a list "Open the storage"; in increment 1 the sentence in its place.

.. list-table:: What the lines say meanwhile, each with the number as it is now
   :header-rows: 1
   :widths: 42 58

   * - Where
     - It says
   * - a line with a next task, where nothing is under way
     - "The next task waits until there is space."
   * - the next task, where the space is all it waits for
     - under it on the line "next to depart, once there is space". Its sheet: "It waits for its turn." and "It starts by itself once 50 GB are free on the Mac. Now it is 44." Its button "Start it now" stays, since a start by you is not held
   * - the next task, where something else holds it too: the service hours, the day's starts, the most tasks at once, the week's budget, an open conversation
     - "next to depart, not before there is space". Its sheet: "It waits for its turn." and "Nothing starts by itself until 50 GB are free on the Mac. Now it is 44."
   * - every other sheet on which it would be said when a task starts: of a task under way and of the next one behind it, of one that waits for another task or for an open conversation, of several behind one task, and a task that is added
     - "Nothing starts by itself until 50 GB are free on the Mac. Now it is 44." in the place of that sentence. What the task waits for besides is said before it
   * - the project's screen
     - "Nothing starts here by itself until 50 GB are free on the Mac. Now it is 44. Make room there, or start the next task yourself." The last half only while it can be started: not while another task is under way, nor while tasks run side by side. The call itself is the card on the first screen
   * - Technical details, "What holds it"
     - the engine's own sentence, with the same number as the rest of the screen

**Only the sentence "It starts by itself once 50 GB are free" is a promise,** and it is made where the chain itself says that nothing but the space holds the next task. What cannot be told is no promise: a line the watcher has not judged yet, tasks that run side by side, a task that is only being added.
A suggestion says nothing of space, since only your yes starts it. Nor does a line whose next task only you start, as the project has it set: no space is waited for there, so the line, that stop and the project's screen say what they say with room. Its sheet says that nothing starts by itself, as every other.

What stands before it: a pause, tasks that wait in a circle, starts that did not come up, and a setting that was loosened or cannot be checked. What stands behind it: the week's budget. A line without a next task says nothing of space.

44 · What was removed
---------------------

*Increment 2.* "Storage", back; "What was removed"; and the first line: "No calls for you here. This is what went in the last 90 days, and nothing changes if you leave it. Nothing here can be brought back." With nothing in that time: "No calls for you here. Nothing was removed in the last 90 days." For each day a heading, "Today", "Yesterday", "29 December", with "6.7 GB in files, 4.9 GB came free." below it, and a row for each kind: "Leftovers of 3 ended tasks", "4.1 GB in 9 folders. One browser without a window was ended in one
of them."; "Build caches", "2.6 GB that nobody used for a day." Seven days, then "12 more days", which opens in place.

Where far less came free than was measured: "22 GB in files, 3 GB came free: copies share their space with what they were made from." The reason stands there only for what holds copies; else it is "Less came free than the files measure." Where nothing did: "None came free that could be measured."

A row opens a sheet, "Removed today": a row for each task, those first in which a program was ended or that were cut off, then the largest; three, and then "2 more", which opens in place. "“Round the totals”, Billing", "6 folders, 3.2 GB. A browser without a window was ended first."; "A task in Website" where it has no name that is plain words
(as on :doc:`leftovers`); "A conversation in Website", "1 folder, 0.1 GB. It never had a task." Technical details: the paths, each program's name and number, and why each was known to be left over. A row that was not finished says "It was cut off and is finished at the next look."

Where it departs from the mockup
--------------------------------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - The mockup
     - What is built, and why
   * - The Trash has a size, and a sheet with a button that empties it
     - Only what Oracle put there is said, since the Mac lets no program look into the Trash. There is no sheet and no button: the user empties it at the Mac (:ref:`ruling 11 <adr-051-ruling-11>`)
   * - "Downloads, “Course videos”" is among the large things
     - Downloads is not looked into, and the screen says so (:ref:`ruling 13 <adr-051-ruling-13>`)
   * - "Last used 3 weeks ago" of a large thing
     - "Last changed": when something was last read is not known there (:need:`DEC_ADR_051_D6`), and Oracle sets no mark on the user's own files
   * - All six kinds are on the first clean-up
     - They come with increments 2 to 4, so each asks once when it comes, and the list has those that are there
   * - The list is there at once
     - After Oracle has watched for a day
   * - A tap on "Remove these" or "Put it in the Trash" does it
     - The same: these sheets are themselves the question, with no second one after them. They run no command, so none is shown
   * - "Test runs wait until 20 GB are free."
     - "Test runs and builds wait …", since a build waits too
   * - A card under 100 GB with a button from the beginning
     - In increment 1 it has a sentence in the button's place, since there is no list yet
   * - The call and the alert under 100 GB come "only after Oracle has removed all it may"
     - The card is there at the limit itself, and the alert after fifteen minutes at the latest (:need:`DEC_ADR_051_D9`), so that a slow clean-up never makes the warning come too late. "Oracle has removed all it may" is said only once it is true
   * - The storage's first line says how much room there is, that of what was removed how far back it goes
     - Both say first whether something is asked and what happens if you do nothing, as every screen of the app does
   * - One card, for the first clean-up
     - The same one card again when further kinds come, naming one or counting several
   * - *Not drawn, and added*
     - - what stays in doubt and why; how old the look is; a project, a tool or the watch that is not there
       - what is hidden, and the way back; "Remove these now" for a kind that is only shown
       - the sentences under 20 GB; "Oracle is removing what it may."
       - a large thing without a button, and why; Technical details on its sheet
       - "4 more" past ten large things, "2 more" past three on the sheet of what was removed, "12 more days" past seven
       - the sentence on the next task's sheet
       - "It was cut off and is finished at the next look."
       - "Look at the list" on the storage while a kind waits
