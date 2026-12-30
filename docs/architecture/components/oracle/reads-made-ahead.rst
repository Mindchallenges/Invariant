Reads made ahead
================

What stands between a tap in the app and a read of the whole machine (:need:`DEC_ADR_050`). What a read says is
:doc:`reads`'; here is when it is made, from what, and who gets which.

.. mermaid::

   flowchart LR
       W["the watcher"] -- "snapshot.json, every 5 s" --> LL["lastlook: the document"]
       SC["the web agent's own scan"] -- "where that will not do" --> LL
       LL --> AH["ahead: one thread while somebody looks"]
       AH -- "a document" --> RD["reads: values"]
       RD -- "is this prompt still there?" --> GL["glances: a second at most"]
       RD --> AH
       AH -- "the last read, and its age" --> F["every feature's routes"]
       AH -- "each new read, while its screen is open" --> OP["a thread for the screens that ask for more"]
       OP -- "the screen, made of that read" --> AH
       F -- "something was sent" --> AH

.. comp:: ``oracle/ahead``
   :id: COMP_ORACLE_AHEAD
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_LASTLOOK, COMP_ORACLE_ROUTES

   **Owns:** ``ReadAhead``, a Proxy (``patterns.rst#gof.proxy``) for a read of the machine. While somebody
   looks, and the app does so for as long as it is open, its one thread reads again and again; ``read`` gives the
   last read and ``document`` what that was made of. ``drop`` says that something was done: only a read that began after it is given out from then on. ``screen``
   takes a screen as a function of a read and has it made with the read while it is asked for. With ``while_open`` it is one that asks for more than the read: it is made of each new read as well, but on a thread beside,
   and only until fifteen seconds after it was last asked for itself (``Pace.open``). ``latest`` gives
   whatever there is, for a name that decides nothing. ``Pace`` holds the figures of :need:`DEC_ADR_050_D1`. Who calls ``drop`` beside
   ``over`` is the page's audit, with each line it writes: a message that was typed, an action or a signed run that ended (:need:`DEC_ADR_050_D4`).

   ``over`` is the Decorator (``patterns.rst#gof.decorator``) the composition root puts around every route: one request gets one
   read, its answer the time of that read, a ``POST`` a read of its own, and what was read is let go of after it.

   **Never does:** scan; know what a read says; give out, to whoever asks after something was done, a read that began before it; run while nobody
   looks, or after the page has ended.

.. comp:: ``oracle/lastlook``
   :id: COMP_ORACLE_LASTLOOK
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_WATCHER

   **Owns:** ``Look``, the assessed document with the time its scan began, and ``LastLook``, where the app's comes from: the
   watcher's last one while that will do (:need:`DEC_ADR_050_D2`), else a scan it is handed. Its file is read again only when it
   changed. ``prepare`` scans once where so far the watcher did, so that what this process keeps by its text or its stamp is there before it is needed. A scan's rows that lack the checkpoints' answers get the last ones known.

   **Never does:** write; take a document of another build, or one it was told is too early.

.. comp:: ``oracle/glances``
   :id: COMP_ORACLE_GLANCES
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALK

   **Owns:** ``Glances``, a Proxy (``patterns.rst#gof.proxy``) for the two questions a read of many windows asks of the talk seam. It
   waits a second at most for what a window shows, then says that it cannot be read, and does not ask that window again before the slow
   answer is back (:need:`DEC_ADR_050_D5`).

   **Never does:** type; serve a conversation that is open, or a sending.

How a read is chosen
--------------------

.. list-table::
   :header-rows: 1
   :widths: 56 44

   * - What is kept
     - Who asks gets
   * - a read that began at most 30 s ago, with nothing done since
     - that, at once
   * - one that was made at most two minutes ago, the time the Mac slept counted, or no longer than a read takes, with nothing done since
     - a newer one if it comes within three seconds, else that
   * - an older one, one from before something was done, or none
     - the first one that begins after they asked, however old it is by then
   * - nothing for 15 seconds
     - "The Mac is too busy to answer this now. Look again in a moment."
   * - none, since the last one failed
     - the next one, or why it failed

Outside of a request, as for the builds of the Library, ``read`` follows the same table and counts as no look.
Those ask once a minute, so a read is made about as often while nobody looks, as before.

How old each thing in a read is
-------------------------------

The age an answer says is that of the oldest read it rests on (:need:`DEC_ADR_050_D3`). Nothing in that read is older, but for the last three rows, which say what can be and what it does. No row
is kept by a clock (:need:`DEC_ADR_050_D7`).

.. list-table::
   :header-rows: 1
   :widths: 30 38 32

   * - What
     - How it is read
     - What is kept, and until when
   * - Each project's settings, its machines
     - With each read, from their files
     - What a text says, for as long as it is the same text
   * - Its backlog: titles, how each item stands
     - With each read, every page
     - A page's entries, by its text
   * - Its house rules' titles
     - With each read: the ruleset and each file it names
     - The rules, until one of these texts is another
   * - Tasks, attention, pipelines: the records
     - Each is looked at with each read
     - Its content, by its stamp
   * - What a conversation did last
     - Each transcript is looked at with each read
     - Its last turn, by its stamp
   * - Working folders, whose a transcript is, where the queue lies
     - Git is asked with each read, once for each question, all projects side by side
     - Nothing
   * - Which programs there are
     - The host's own records, and one ``ps`` for all of them, with each read
     - Nothing
   * - The folder a program works in
     - The system is asked with each read, where the row needs it
     - Nothing
   * - Which windows can be opened in a terminal
     - One listing with each read
     - Nothing
   * - How much of the week may be used
     - The user's file with each read
     - Nothing. While that file cannot be read there is no limit to show: the budget's screen says that your settings cannot be checked and that nothing starts by itself, and each project that its settings cannot
       be read. The watcher asks for it at each of its steps, so what starts goes by the same file
   * - How many tasks began today
     - Counted with each read, for the day it is then
     - Nothing
   * - What never landed in a folder no task uses
     - Git is asked once for each read while that screen is open, after the read began, and by who asks where it was not open before
     - Nothing beyond that read, so it is younger than the age the answer says
   * - Which of two variables a program was given at its start
     - Once for each program
     - For as long as that program runs. It is what it was *started* with. Only one that starts itself anew in its own place, with the same number and the same start, would still show what it was given
       first: a hint on its row, on which no action rests
   * - Why a line waits: its hours, the day's starts, an open conversation, what a batch waits for
     - The watcher judges it at each of its steps, out of what is so then, and writes it down. The read takes what is written
     - The reason of the last step. *It can be up to one step older than the read and not say so,* about five seconds, longer on a busy Mac: hours that were taken away are named until the next step, and a
       conversation opened just now is not named before it. Nothing starts by it: a start is judged again before it is made. While the watcher does not run it stands as it was, and nothing starts by itself
   * - What the checkpoints answered
     - In the background, and again once the task has moved since: its state, its sign of life or its record
     - The last answer. It is marked as an earlier one where the task has moved since. *It can be older than the read and not say so:* where something else changed that a checkpoint looks at, a file in the
       task's folder or the project's settings, the task did not move and nobody asks again. So a stop can show what kept it although that is mended. The step itself asks anew when it is taken

When the thread reads
---------------------

It reads once when the page begins to be served, and at once where somebody waits or something was done. Else, while the last look is less than five minutes ago, it reads when the
watcher has looked again, or every five seconds where the web agent scans for itself. After a read it rests as long as that took, five seconds at most.

Once, when it has nothing to do for the first time, it has the source ``prepare``: the first scan of the web agent takes a second longer than any later one, and
would else come when somebody has just done something. A screen is not made of a read during which something was done, since nobody who asks from then on is given it.

**A screen that asks for more than the read,** as what was left behind asks git, is made of each new read as soon as that is given out. *Beside the thread:* a folder git is slow in so holds up that screen and no other, and no read.
One is made at a time: where the last one is not done yet, whoever asks makes it, as when the screen is opened first. Who asks for one that is being made waits for that one and does not begin another. *While it is open:* the open screen asks every five seconds,
so fifteen without a word say that nobody has it open. That the app is open, or its page is loaded, is no reason to make it. After something was done it goes with the read it was made of.

It ends with the page. A read that is under way then is waited for, ten seconds at most, and a screen that is made beside as long, as for the Library's own threads, so that
nothing is at work once the page has ended.
