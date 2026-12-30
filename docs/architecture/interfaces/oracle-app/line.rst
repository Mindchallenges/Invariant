A project's line
================

Boards 1, 2 and 4 of the approved canvas, and board 28 of its second round: what a project's
line draws, and one project's screen. Two guidelines let this page name a project's tasks one
by one, as stops on its line and never as cards, tiles or alerts
(``oracle.information-is-counted``, ``oracle.only-exceptions-are-named``): the user signed
their exception on 2026-12-23 (ADR-045 :ref:`ruling 14 <adr-045-ruling-14>`,
:need:`DEC_ADR_045_D4`). This page is the design of record for it; :need:`DEC_ADR_045_D24` held
it until then. The words are the user's (:ref:`ruling 37 <adr-045-ruling-37>`), the colours,
sizes and type those of :doc:`look`.

.. mermaid::

   flowchart LR
       E["82 earlier"] --> F["finished"] --> N["now: under way, or your call"]
       N --> D["next to depart"] --> W["waits"] --> M["120 more"]
       N -. "several at once: one track each" .-> T["tracks, joined again after them"]
       T -.-> D

The line
--------

Stops stand 124 px apart on a phone and 148 on a Mac. The rail is 8 px thick through what is
finished and 4 px through what is to come, in the project's colour, and changes at now. The
line opens with now near its left edge, so that one finished stop is still in view on a phone
and more on a Mac. Board 2 is the same screen scrolled back some six stops. It scrolls sideways
by itself, without the page, and "Now" in its head brings it back.

Its head: the project's name in its colour, a button to the project's own screen; the line's
sentence ("Under way", "Under way, 7 tasks cut off", "Held by 2 open conversations"); in
``dim`` how much is to do, finished and only suggested ("37 to do, 36 finished", "4 finished",
"1 suggestion"), without what there is none of and without suggestions put off (:doc:`suggestions`); at the right "Now".

The sentence is ``warn`` where it is the user's call and ``bad`` where nothing moves and
something is wrong: "Held by 2 open conversations", as the stop under it is, or "Nothing under
way, 1 task cut off". Beside work that goes on, tasks that are cut off colour it not: they have
a card and a red stop of their own.

A stop
------

A mark over its title (15 px; bold where it is under way, your call or cut off) over one line
saying how it stands (13 px).

.. list-table::
   :header-rows: 1
   :widths: 20 44 36

   * - Stop
     - Mark
     - Its line, for example
   * - Finished
     - a filled disc, 22 px
     - "12 Dec, 21 h"
   * - Failed
     - a hollow diamond in ``stop``
     - "10 Dec, failed"
   * - Under way
     - a disc of 36 px with a white centre
     - "under way for 8 days"
   * - Your call
     - a yellow disc of 38 px with "?"
     - "your call since this morning", in ``warn``
   * - Next to depart, ready to depart
     - a ring
     - "next to depart"
   * - Waits
     - a dashed ring
     - "after the import"
   * - Cut off, held
     - a square in ``stop``
     - "cut off", or "held by 2 open conversations", in ``bad``
   * - Quiet
     - a ring in ``dim``
     - "still for 10 days"
   * - A suggestion
     - a dotted ring in ``dim``
     - "a suggestion: your yes starts it"
   * - Looks at its files first
     - a large dotted ring in the project's colour
     - "looks which files it changes"
   * - Reopening
     - the disc of "under way", its centre dimmed
     - "its conversation closed, reopening by itself", in ``dim``
   * - Closed for good
     - the square of "cut off"
     - "its conversation closed, your call", in ``bad``
   * - A count
     - a dot of 12 px in ``dim``
     - "82 earlier", "120 more", "open the full list"

The marks differ in shape as well as in colour, so nothing is said by colour alone. The two
states of a closed conversation have no mark on the boards (*design readings*). A stop no
longer drawn one by one is counted, never left out without a word.

Several tasks under way
-----------------------

Where a project runs several tasks the line splits after the last finished stop into one track
for each, and joins again after them (board 28 B, :ref:`ruling 36 <adr-045-ruling-36>`). On a
phone all of them are in sight one below the other, each mark with its title and its line at
its right; what comes after stands behind the join. The line opens at the split, and its
sentence counts them: "3 tasks under way, your call on 1". A task whose conversation is gone is
not under way, so a call on it reads "2 tasks under way, your call on 1 other". With one task
there is no split.
How it is built is :need:`DEC_ADR_045_I26`'s, and what starts and ends such a batch
:doc:`parallel-tracks`.

One project, top to bottom
--------------------------

Board 4: the name, the line's sentence and its counts; one line saying whether anything is
asked ("Corrected on purpose" in :doc:`screens`); the buttons; then the same stops down the
page, the rail at the left of 38 px, each stop's title beside its mark at 17 px. At most 760 px
wide. The buttons: "Add a task" (main, :doc:`new-task`), "New conversation", "Parallel tracks", "Pause" and
"Settings", each once what it opens is built. "Add a task" is not drawn where the project cannot be read; "New conversation" is there in an app that has the conversations, since a project whose line cannot be read may need one, and its sheet says where none can be opened.
