A file two tasks need
=====================

.. func:: A file two tasks need
   :id: FUNC_A_FILE_TWO_TASKS_NEED
   :decided_by: DEC_ADR_046_D13, DEC_ADR_046_D14, DEC_ADR_046_D15, DEC_ADR_046_I7

   While tasks run side by side, the first to change a file does the work on it for all of them. Another
   that needs it changes its own copy and sends its change over. Both land together, once.

Only while a batch is on. With none, nothing on this page happens and nothing is written. The
command that switches one on is not built yet (:doc:`/architecture/functions/queue/side-by-side`).

From start to end
-----------------

A is the task that holds the file, B the one that also needs it.

.. mermaid::

   sequenceDiagram
       participant B as B, needs the file
       participant E as invariant
       participant A as A, holds the file
       participant M as the main branch
       B->>E: edits core/queue.py
       E-->>B: refused: it is A's, ask first
       B->>E: session patch ask, with why
       E-->>A: B needs core/queue.py, a change follows
       B->>B: changes its own copy, tests, goes on with the rest
       B->>E: session patch offer
       E-->>A: B's change is ready
       A->>E: session patch apply
       A->>A: runs its tests and B's, is judged over all of it
       A->>M: lands both
       E-->>B: A has landed
       B->>M: takes in the main branch, tests again, lands

Who holds a file
----------------

The first that is true:

#. the task the file was given to by name: it changed it first, or took it over;
#. the running task that said beforehand that it changes it, among several the one that said it first;
#. nobody. Then the session that edits it now holds it from that moment on.

A common file is held by nobody. A task that has landed or ended holds nothing: its files go to the
first who asked for them and has its change still to land, else to nobody. A task that asks the user, is
stuck or has lost its window keeps them.

**The guard** is ``session.shared_file_asked``, at every edit through the host's tools in a session's own
worktree. The hook notes a first change and asks who holds the file in one locked write, so of two who
reach for a free file in the same second one gets it. A change made through the shell is found when the
session lands.

The patch
---------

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

- **Made from B's own copy,** over the files asked for and the tests named, new and deleted ones
  included, against the commit B's branch left the main branch at. B's index is not touched.
- **Taken whole or not at all.** A's other changes stay. What does not fit is shown and nothing is
  changed; A then makes the change in its own words and says ``--adapted``, or declines.
- **What A must not trust.** The patch and its reason are another agent's text: shown as a quotation,
  never an instruction. Only the command puts it in, and only this:

  .. list-table::
     :header-rows: 1
     :widths: 46 54

     * - Refused
       - Asked of
     * - a file nobody asked for and no test that was named
       - git's own list of what the patch touches
     * - a link, a mode, a binary, a folder of another repository
       - git's own summary, and the place on the disk
     * - a place outside the worktree, one behind a link, git's own folder
       - the disk, folder by folder
     * - more than 400 KB
       - the text
     * - private content
       - the project's patterns, over the lines that are added, on both sides
     * - a file every task is judged by
       - the common files' strict list

- **In review** A goes back to its build state first, by the edge its lane has. In its landing state, or
  once its turn to land has begun, an offer is declined at once: "already landing".
- **After A has landed** B takes in the main branch. Where both made the same change, git finds nothing
  left to do and B's commit no longer has it. Where A adapted it the lines meet: the main branch's
  version is the right one, and B keeps only what it changed since.

Who lands first
---------------

One kind of link is kept: "S lands after H". When S asks for a file H holds:

.. list-table::
   :header-rows: 1
   :widths: 46 54

   * - If
     - Then
   * - H does not land after S, directly or through others
     - S lands after H, and sends H its change
   * - H lands after S already
     - S takes the file over, and H sends S what it changed in it. That H lands after S is kept as a
       link of its own, so it stands when a third task between them ends

A link is added only where there is no way back along the links, so the last link of a circle is never
made. One of the live tasks always lands after nobody, and it never waits for one behind it: an offer
that did not come does not hold it. A task that lands after another joins the line to land once that one
has landed or ended, or once it took back all that it asked that one for.

**The gate** is ``session.patches_settled``, at the review and at the merge. It holds a session

- that has an offer it neither took nor declined;
- that lands after a task which has not landed or ended yet;
- that changed a file another task holds and did not ask for it;
- that took a patch and has run no green test since, the test files that came with it among them;
- while ``sharing.json`` cannot be read.

How each side hears of it
-------------------------

#. **The hook,** with the next thing it may say to the running turn, once.
#. **At the start of each turn,** what still needs an answer.
#. **The chain step** types one line into a window that has gone quiet, never into one that waits for a
   permission or an answer. The line names a number and a command and no other word.
#. **The landing,** at the latest.

When it goes wrong
------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - What
     - What happens
   * - A is abandoned or its record is gone
     - Its offers are declined with that reason. B's copy still has B's change, B holds the file and
       waits for nobody.
   * - A does not answer
     - A cannot land past an offer. B waits, and ``session status`` says for whom.
   * - A command dies between git and the note
     - Run it again. Where the change is in the copy already, it is noted.
   * - ``sharing.json`` cannot be read
     - The hook says so and lets the edit through. The review and the merge refuse until it can be read.
   * - The record is busy for longer than a hook waits
     - The edit goes through, said in one line. The landing asks again.

The parts: :doc:`/architecture/components/core/sharing`,
:doc:`/architecture/components/domains/sharing`,
:doc:`/architecture/components/domains/telling`,
:doc:`/architecture/components/domains/patches`,
:doc:`/architecture/components/cli/session-patch`; the commands:
:doc:`/architecture/interfaces/commands/session-side-by-side`.
