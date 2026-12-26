Parallel tracks
===============

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I26` and :need:`DEC_ADR_046`. Of the two drawings the user
picked B, a line that splits.

.. ui:: The app's screens for parallel tracks
   :id: UI_APP_PARALLEL
   :uses: COMP_APP_QUEUES
   :decided_by: DEC_ADR_045_I26, DEC_ADR_046_D21

   Several tasks of one project under way at once: how the line shows it, why a task waits, and
   starting and ending it.

Built already: the split itself, and one project's screen with several tasks under way (:doc:`line`). Everything below that
starts, ends or explains a batch is increment 28 of :need:`DEC_ADR_045`: several tasks of a project can be started since :need:`DEC_ADR_046`, by the command at the Mac,
and no button and no word of it is drawn here before.

Board 28, B · The line splits
-----------------------------

After the last finished stop the rail divides into one track for each task under way, each mark with its title and its line
beside it, one below the other, and joins again before what comes after. A task that looks at its files first has the large
dotted ring and "looks at its files". Its sentence: "3 tasks under way, your call on 1". The card says who waits: "**Billing
asks:** should the tax table keep last year's rates too? Only this task waits for you; the others go on."

On a phone every track is in sight and what comes after stands behind the join; on a Mac all of it is.

One project, and why each one waits
-----------------------------------

The project's screen: "3 tasks under way on parallel tracks, your call on 1", "13 to do, 36 finished. 4 at once at most.",
"Billing asks you one thing. That task waits for you; the others go on.", then "Answer" (main), "Add a task", "Back to one at
a time", "Pause". Down the rail each task says why it stands where it stands:

- "under way for 11 minutes, its tests wait for another test run"
- "looks which files it changes, then it goes on or waits"
- "waits until Tax table has landed"
- "waits for Invoice export, which is changing the same file"
- "comes after Rounding rules: both change the same file"
- "waits: its file is kept for Rounding rules, which comes first"
- "runs by itself, when the ones above have landed"
- "ready to depart, waits for a free place", or "until the Mac is less busy"
- "waits a few minutes: Currency signs, above it, is still looking at its files"
- "4 more", "not on the parallel tracks, one at a time after them"

**A waiting task, tapped:** its sheet says it in bold and then what comes: "Waits for another task", "Invoice export is
changing the same file. This one starts by itself as soon as that has landed, and nothing that needs the file is let past
it.", "Read its design", "Take it off the line", Technical details with the file by name.

Starting it
-----------

A sheet, "Billing", "Run tasks on parallel tracks?", "Up to four tasks are then under way at once. When they are done, Billing
goes back to one at a time by itself.":

1. **Which tasks,** each with a box, chosen ones first, "4 more chosen", then "4 others", "Not chosen. They come after the
   parallel tracks, one at a time."
2. **At most at once,** a number with − and +.
3. **What will happen,** worked out before anything starts: "**Start now:** Tax table and Customer numbers, beside Invoice
   export, which is already under way."; "**Looks first which files it changes:** Currency signs."; "**Wait:** Yearly statement,
   Rounding rules and 2 others, each for a task it depends on or shares a file with."; "**By itself, at the end:** Every name
   tidied."; "A place that stays free is filled from the backlog."; "The Mac has room now."
4. In ``warn``: "More is under way then with nobody there, so it needs your passkey.", and "Sign and start" (main).

**Back to one at a time:** "Go back to one at a time?", "The 4 tasks under way finish and land. Nothing new starts until the
last of them is done; then the line goes on, one after the other.", "It makes less run by itself, so it needs no passkey.",
"Back to one at a time" (main), "Leave it as it is".

**When all places wait for the user** one card says so: "**All 4 tasks of Billing wait for you.** Nothing else starts there
until you have answered one.", with "Answer the first".
