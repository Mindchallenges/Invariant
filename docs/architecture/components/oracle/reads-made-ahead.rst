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
       F -- "something was sent" --> AH

.. comp:: ``oracle/ahead``
   :id: COMP_ORACLE_AHEAD
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_LASTLOOK, COMP_ORACLE_ROUTES

   **Owns:** ``ReadAhead``, a Proxy (``patterns.rst#gof.proxy``) for a read of the machine. While somebody
   looks, and the app does so for as long as it is open, its one thread reads again and again; ``read`` gives the
   last read and ``document`` what that was made of. ``drop`` says that something was done: only a read that began after it is given out from then on. ``screen``
   takes a screen as a function of a read and has it made with the read while it is asked for. ``latest`` gives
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
   changed. A scan's rows that lack the checkpoints' answers get the last ones known.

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

When the thread reads
---------------------

It reads once when the page begins to be served, and at once where somebody waits or something was done. Else, while the last look is less than five minutes ago, it reads when the
watcher has looked again, or every five seconds where the web agent scans for itself. After a read it rests as long as that took, five seconds at most.

It ends with the page. A read that is under way then is waited for, ten seconds at most, as for the Library's own threads, so that
nothing is at work once the page has ended.
