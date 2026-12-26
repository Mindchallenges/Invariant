House rules
===========

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`. The design behind it is :need:`DEC_ADR_045_I19`, and :need:`DEC_ADR_045_I19B` as it is built;
that a rule may be changed while a task is under way is :ref:`ruling 44 <adr-045-ruling-44>`. What happens behind a change
is :doc:`/architecture/functions/oracle-app/a-house-rule-is-changed`.

.. ui:: The app's screens for the house rules
   :id: UI_APP_RULES
   :uses: COMP_APP_SETTINGS, COMP_ORACLE_RULEBOOK
   :decided_by: DEC_ADR_045_I19, DEC_ADR_045_I19B, DEC_ADR_045_I26, DEC_ADR_045_I1

   What every change is held to in a project, and changing it: a pass, looser or stricter, other words,
   removed, a new one.

Two screens of the settings' feature, both without a tab: ``rules`` (``?project=``) and ``rule`` (``?project=&id=``). The first
is behind each of the three rows under "House rules" on the settings' board (:doc:`screens`). On a Mac the list stands at the left and
the tapped rule at the right.

.. _oracle-app-rules-list:

Board 30 · The list
-------------------

**The list:** "Settings", back; the projects' buttons; "House rules"; its first line; then **Changed by you, 3,** each with what is
different about it ("1 file has a standing pass. By you, on 10 December."; "Only warns. By you, on 3 December."; "Your own words. By you,
on 1 December."), and **All rules, by topic,** a row each with how they hold and how many: "How the parts may use each other", "Every one
stops the work.", "12"; "How code is built", "1 only warns."; "Tests"; "Documents"; "Screens". At the end "Add a rule" (main).

*Where the board says nothing* (*design readings*):

- A topic opens in place and shows its rules, each with its name and how it holds, as a project's chapters open in the library.
- "Changed by you" has the newest first. Three stand, the rest behind one row, "<n> more", as in a group of the settings.
- A rule is in it where it has a pass that somebody ruled on, where it holds less than it could and somebody ruled on that, and where its
  words or places were changed and somebody ruled on that. A rule that was only added is not, unless it only warns: the Mac cannot tell that
  from one made looser. What is different is said whole, with the last
  ruling's day: "1 file has a standing pass. Only warns. By you, on 10 December."
- Passes are counted by what they are for: "1 file", "2 lines", "1 file and 2 lines have a standing pass." One that is written for more than one
  file is a "place". "Your own words." is said of the user's; where somebody else ruled on them, "Other words."
- "By you" is said where every passkey that can sign goes by one name and the ruling has it; else the name: "By Ada, on 10 December." A day
  of another year has its year. A pass nobody ruled on says "Written into the rules by hand."
- A topic says "Every one stops the work.", or what differs, counted: "1 only warns.", "2 only warn, 1 is switched off."

.. list-table:: The list, state by state
   :header-rows: 1
   :widths: 22 46 32

   * - State
     - What it says
     - What can be done
   * - It is there
     - "No calls for you here. The rules hold until you change one, and every change asks for your passkey."
     - open a rule, add one, another project
   * - Nothing changed yet
     - the same; the part "Changed by you" is not drawn
     - the same
   * - The project has no house rules
     - in the place of the first line: "Billing has no house rules yet. They are begun at the Mac. Until then no change is held to any."
     - the line to run, ``invariant guidelines adopt``, under Technical details; another project
   * - They cannot be read
     - in the place of the first line: "The house rules of Billing cannot be read. Look at them on the Mac. Until then none can be changed here."
     - the line that says what is wrong, ``invariant check guidelines.ruleset_valid``, under Technical details; another project
   * - They are in the older form
     - the first line ends after "The rules hold until you change one.", then, in the place of the button, "They are written in an older form, which
       keeps no word of yours, so they are changed at the Mac."
     - reading; the line under Technical details. A rule's own first line says it too, and its four rows say "A pass is given at the Mac.", "It is held
       otherwise at the Mac.", "It gets other words at the Mac.", "It is removed at the Mac."
   * - The project is gone
     - "This project is not here any more."
     - "To the settings"
   * - No project at all
     - "No project is registered on this Mac yet. The house rules of the first one stand here once it is."
     - "To the settings"
   * - The Mac does not answer
     - what was read stays, and the header says how old it is; before anything was read, the host's own sentence
     - it is asked again by itself

What stands in the first line's place stands nowhere else on the screen. A project that cannot be read says so on its button too, "Billing,
cannot be read", as in the settings.

.. _oracle-app-rule:

One rule
--------

"House rules", back; "**Billing**, how code is built"; its name; its first line; **What it asks,** its own words; a table; **Allowed to
break it, 1,** each with until when and by whom; **Change it,** four rows with the lock; Technical details: its id, the file the rules are in, each
place as it is written, and the line for the Mac.

.. list-table:: The table under its words
   :header-rows: 1
   :widths: 18 82

   * - Row
     - What it says
   * - How it holds
     - "It stops the work.", "It only warns.", "It is switched off."
   * - Who checks it
     - "An agent judges each change.", "A program checks each change.", "One of Oracle’s own checkpoints answers it."
   * - Where
     - "Everywhere in Billing."; for places that only name endings, "Every file that ends in .py or .ts."; else "In 4 places of Billing.", or "In 1
       place", each named under Technical details; where it leaves some out, "Everywhere in Billing, but for 2 places."
   * - Since
     - ruled on: "As it is now since 1 December, by you."; its words changed: "In these words since 1 December.", after the other where that is
       another day; one every project starts
       with: "It came with the rules every project starts with."; one that follows from a list: "It follows from the project’s list of layers.", "…
       of plug-ins."; else "It is Billing’s own."

*Corrected on purpose:* board 30 draws "All code of Billing." and "You added it on 1 December." The Mac cannot tell what is code, nor whether a
ruling added a rule or changed it later, so it says what it knows.

.. list-table:: One rule, state by state
   :header-rows: 1
   :widths: 22 46 32

   * - State
     - Its first line
     - What can be done
   * - It stops the work, or only warns
     - "No calls for you. It holds as it is until you change it."
     - its four rows
   * - It is switched off
     - "No calls for you. It is switched off until you change it."
     - its four rows; "Give a pass" says why not
   * - One of Oracle's own checkpoints answers it
     - the same as its level
     - its four rows; "Give a pass" says why not: "A checkpoint answers this rule, and no standing pass reaches that. What the checkpoint does is changed in
       Settings, under “Checkpoints”."
   * - It follows from a list
     - the same as its level
     - "Give a pass" where its list takes one. Each other row says what of it the list decides: "It holds as the whole list of layers does. The list is
       changed at the Mac.", "Its words are made from the list of layers, so they change with it, at the Mac.", "It goes only with what the list of
       layers says of it, and that is changed at the Mac."; a pass no list takes, "The project’s list of plug-ins takes no pass for one of its
       rules. It is changed at the Mac." The lines for it are under Technical details
   * - It is gone meanwhile
     - "This rule is not in the house rules any more." It stands alone, whether the rule was on the screen or never was
     - "To the house rules"
   * - The rules cannot be read any more
     - "The house rules of Billing cannot be read. Look at them on the Mac. Until then none can be changed here." It stands alone
     - "To the house rules"; it is asked again by itself
   * - The address names none
     - the list is shown in its place
     - as there

**Allowed to break it.** Each pass has the file, "Until somebody takes the pass out. By you, on 10 December.", and for one line "One line of it."
before that. No pass has an end, and no command takes one out, so nothing is drawn for that (*design reading*). Without a pass the part is not
there; past three the rest stands behind "<n> more".

.. _oracle-app-rule-change:

Changing it
-----------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Row
     - What its sheet has
   * - Give a pass, "One file, or one line."
     - "The rule stops asking there, from now on, until somebody takes the pass out."; "One file" or "One line in a file"
       ("If the line changes, the rule asks again."); Which file; Why; "It stands in the rules, with your name and the
       date."; "It allows more, so it needs your passkey."; "Sign and allow"
   * - Make it looser, "Only warn, or switch it off and keep it."
     - "How should it hold?": "It stops the work", "now"; "It only warns", "It still looks and reports, but stops nothing.";
       "Switched off, but kept", "Nobody looks, and you can switch it on again."; Why; "What lands in the meantime is never
       asked about."; "Sign and save"
   * - Change its words, "What it asks, or where it holds."
     - "Every agent is held to the new words from the next task on. What was found by the old words is inspected again."; the
       words; Where it holds; Why; the words as they were, struck through; "Sign and save"
   * - Remove it, "For good, in this project."
     - the warning "**Be careful.** No work is held to this rule any more."; "It goes to the list of removed rules, with your
       name, the date and your reason. It comes back only as a new rule."; Why; "Sign and remove", "Go back"

Each of these has the row "The exact lines you sign", which opens them whole; it is there once there are lines, which is once the sheet is filled in.

**A new one:** "Billing", "Add a rule", "Every change after this one is held to it."; Its name; What it asks; Where it holds; How
it holds ("It stops the work", or "It only warns", "A good start for a new rule on old code."); Why; "An agent judges each change
by it. A rule that a program checks is added at the Mac."; "Sign and add". Every change in its places is held to it, one of comments alone too: its entry
names no case in which nothing is owed.

*Where the board says nothing* (*design readings*):

- **The row that loosens is named after what it can do.** For a rule that only warns: "Make it stricter or looser", "Stop the work again, or
  switch it off and keep it."; for one that is switched off: "Switch it on again", "Stop the work again, or only warn." Each way asks for
  the passkey, since the first line says that every change does. For these two the sheet says "What lands while it is looser is never asked
  about."
- **A way that is not open** stands in the list with why in the place of its second line, and has no ring, so it cannot be picked: "It says itself which finds stop the
  work, so it cannot only warn."
- **One line in a file** is offered where a program checks the rule: only there is a break one line. The file comes first, then the lines of
  it that break the rule now are the choices, each with its number and its text; the same text on several lines is one choice, "Lines 12 and
  40". Fifty at most, then "These are the first 50 of 312. For the others, give the file a pass." For a rule an agent judges the row says
  "One file." and nothing is picked before the file. Where nobody can tell which lines break it (the file cannot be read as text, or what checks the
  rule names no line), it says so, and never that nothing breaks it.
- **Which file** is typed as it stands in the project, with its folders.
- **Where it holds** has the places with commas between them, as they are written, and is the whole list: what is taken out of it does not
  hold there any more. Under the field stand what goes and what comes, "Not there any more: docs/old/**.", "There from now on: src/new/**."
- For a rule that is switched off, "Change its words" says "It is switched off, so nobody is held to the new words until you switch it on."
- **What a change of a rule leaves as it is** is said on the sheet, at the passkey and at the end, since a rule is not always what does the work. Of
  a rule one of Oracle's own checkpoints answers, whether it is held otherwise, reworded or removed: "Its checkpoint goes on all the same. What that
  does is changed in Settings, under “Checkpoints”." Of new words for a rule a program checks: "Every agent reads the new words from the next task on. The program that
  checks it does not read these words: what it looks for stays the same."

.. _oracle-app-rule-warning:

**A task under way** (:ref:`ruling 44 <adr-045-ruling-44>`). A change is never refused for it. The warning stands above the button and again
at the passkey, in the form of :doc:`be-careful`, from the moment a sheet is open, and only where it is so:

- one: "A task is under way in Billing. It may have to repeat its checks, which can cost it an hour or more.";
- several: "3 tasks are under way in Billing. They may have to repeat their checks, which can cost each an hour or more.";
- where nobody can tell: "It cannot be told whether a task is under way in Billing. One that is may have to repeat its checks, which can
  cost it an hour or more."

For a removal it follows "No work is held to this rule any more." in the same warning, since a sheet has one. A task that starts after the
sheet was read makes the plan another one, so nobody signs without having been told.

.. list-table:: A sheet, state by state
   :header-rows: 1
   :widths: 24 50 26

   * - State
     - What it says
     - What can be done
   * - Not filled in
     - what the sheet is for, and the warning where there is one, from the moment it opens; no button and no lines. What the Mac finds empty all the
       same it names: "Type which file it is for.", "Pick how it should hold.", "Give it a name.", "Say what it asks.", "Say where it
       holds.", "Say why. It is kept with the change."
     - fill it in, or close it
   * - Being looked at
     - the button waits, "One moment"
     - go on typing
   * - It can be signed
     - "It allows more, so it needs your passkey." for a pass and for what gets looser; else "Every change of a house rule needs your
       passkey."; the warning, where there is one
     - the button, and the exact lines
   * - It stands like that already
     - "It stands like this already."; for a pass "This file has a pass already.", "This line has a pass already."
     - pick or type something else
   * - The file is not there
     - "There is no such file in Billing. Type it as it stands in the project, with its folders."
     - type another
   * - The rule does not look at the file
     - "The rule does not look at this file, so it needs no pass."
     - type another
   * - No line breaks it now
     - "Nothing in this file breaks the rule now, so there is no line to pick. Name another file, or give the whole file a pass."
     - as it says
   * - Which lines break it cannot be told
     - "Which lines of this file break the rule cannot be told. Give the whole file a pass."
     - as it says
   * - The line was changed meanwhile
     - "This line does not break the rule any more. Pick another one, or give the whole file a pass."
     - as it says
   * - A place that cannot be read as one
     - "One of these places cannot be read. Put a comma between two of them, as in: src/**, docs/**."
     - type it again
   * - A private text in it
     - "There is something private in these words, such as an address or a key. Take it out: the rules are shared with the project."
     - type it again
   * - Words the rules cannot take
     - "These words cannot be taken as they are. Type them in another way."
     - type them again
   * - The rules have changes nobody has kept
     - "The house rules of Billing have changes nobody has kept yet. Keep them at the Mac, then try again."
     - what is typed stays; it is asked again with the next letter or by "Try again"
   * - Something else is written there
     - "Something else is being written in Billing right now. Try again in a minute."
     - the same
   * - A task holds the documents
     - "A task is writing in the documents of Billing, where its house rules are. Try again once it is done."
     - the same
   * - Git gives no answer
     - "The history of Billing cannot be read right now. Look at it on the Mac."
     - the same
   * - A page made from the rules was changed by hand
     - "A page that is made from these rules was changed by hand. Put it right at the Mac first."
     - the line under Technical details
   * - The pages made from the rules cannot be made with the change in them
     - "The pages made from these rules cannot be made with this change. Change something in it, or do it at the Mac."
     - type it otherwise
   * - The rules are written in a way the Mac cannot change in place
     - "The Mac cannot write this into the rules by itself. Do it there, by hand."
     - the exact lines, to copy
   * - The passkey cannot be asked here
     - why, in the button's place, as on board 7, then "Run this line at the Mac:". No passkey for this page: "No passkey is registered for this
       page yet. Make one under “Who can sign”."
     - the line, with "Copy"
   * - Another change of this device is not over
     - "Another change is still being made. Wait until it is done."
     - wait; what is typed stays
   * - The rule is gone, or cannot be read
     - the rule's own screen says so, in the place of the sheet
     - as there

"Try again" stands under every refusal of a sheet, and asks about what is typed once more. What is typed is kept in this tab until it is signed, put away or saved, through a refusal and through a reload.

The passkey, and after it
-------------------------

What a table here says of a change is all that is signed, in words; what the change leaves as it is follows it (:ref:`above <oracle-app-rule-change>`).

**For any of them:** "In Billing", "Your signature", the rule, how it was, struck through, and how it becomes, in large letters; "Your
signature is kept with the change. Without it, nothing changes."; "Use my passkey" (main), "Go back". The row with the exact lines and the
warning stand there too. So that nothing is signed that is not said (*design reading*):

.. list-table::
   :header-rows: 1
   :widths: 18 34 48

   * - What
     - How it was
     - How it becomes
   * - A pass
     - "It asks here: src/billing/sums.py"
     - "It asks nothing here any more: src/billing/sums.py"; for a line, with the numbers its choice has, "It asks nothing about line 12 any more: <the
       line>, in src/billing/sums.py", or "about lines 12 and 40", and in both "The same line anywhere else in this file has the pass too."
   * - How it holds
     - "It stops the work."
     - "It only warns.", "It is switched off."
   * - Its words, its places, or both
     - the old words; "It holds in: …"
     - the new words; "It holds in: …", each only where it changes; and what goes, "Not there any more: docs/old/\*\*"; of a rule that is switched off
       "It is switched off, so nobody is held to it until you switch it on."
   * - Removed
     - "It stops the work." or how it held
     - "It is gone, for good."
   * - A new one
     - "There is no such rule."
     - what it asks; "It holds in: …"; how it holds; "It stands under “Your own rules”, and an agent judges each change
       by it."

.. list-table:: From the tap to the end
   :header-rows: 1
   :widths: 24 46 30

   * - State
     - What it says
     - What can be done
   * - Under way
     - "Getting it ready to sign.", then the passkey; after it "Writing it down."
     - "Go back" while it is not signed
   * - It is not what was shown any more
     - "Something changed since this was shown. Nothing was written. Look again first."
     - the sheet with what was typed, looked at anew
   * - Signed and written
     - a pass "It may break the rule from now on: src/billing/sums.py", for a line "Line 12 may break the rule from now on: <the line>, in
       src/billing/sums.py", or "Lines 12 and 40"; how it holds "It only warns from now on.", "It stops the work from
       now on.", "It is switched off from now on."; words "The rule has your words now.", and where only its places changed "The rule holds here from now on: src/\*\*"; removed "The rule is removed."; new "The rule is
       added."; and "In Billing, from the next task on." New words or places of a rule that is switched off hold nobody yet, so there it is "The rule has your
       words now. It is switched off, so nobody is held to it until you switch it on.", for places alone "The rule has these places now: src/\*\*. It is
       …", and "In Billing."
     - "Done": the rule, looked at anew; after a removal and after a new one, the list
   * - "Go back" at the passkey
     - the sheet as it was; nothing is signed or written
     - sign again, or close it
   * - Declined elsewhere, or nobody signed in three minutes
     - "You went back. Nothing was changed.", "Nobody signed in time. Nothing was changed."
     - the sheet, with what was typed
   * - The passkey did not fit
     - "This passkey did not fit. Nothing was signed. Try again."
     - try again, or go back
   * - It could not be written
     - why, in the words of the table above; without a reason "It could not be changed. Look at it on the Mac."
     - the sheet, with what was typed
   * - The Mac stopped answering
     - the host's own sentence; the change is looked for and never sent a second time
     - wait
