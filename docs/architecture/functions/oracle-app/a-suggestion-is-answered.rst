A suggestion is answered
========================

.. func:: A suggestion is read, put off, dismissed or taken from the app
   :id: FUNC_APP_SUGGESTION_ANSWERED
   :uses: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_DEEDS, COMP_ORACLE_READS, COMP_ORACLE_STOPSHEET, COMP_ORACLE_LINESCREENS, COMP_CLI_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_SUGGESTIONS, COMP_APP_QUEUES
   :decided_by: DEC_ADR_045_B287, DEC_ADR_043_D9, DEC_ADR_027_D70

   What an agent or the backlog suggested is counted once a project, read whole, and answered: on the line, started, away until a
   day, or gone.

What each screen says is :doc:`/architecture/interfaces/oracle-app/suggestions`; what an entry keeps, :doc:`/architecture/domains/queue`.

From start to end
-----------------

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The app
       participant S as oracle/linescreens, stopsheet
       participant V as oracle/chainview, deeds
       participant C as invariant queue
       participant L as The line
       P->>S: GET /lines
       S->>V: what is suggested, put off until when, who waits for it?
       S-->>P: a row a project, "7 suggestions", without those put off
       U->>P: taps the row, then a suggestion
       P->>S: GET /suggestions, then GET /stop
       S-->>P: the whole text, what can be done, those that wait for it
       U->>P: a time, or all of them, or only this one
       P->>V: GET /confirm: the command, with the line's digest
       U->>P: yes
       P->>C: POST /act: queue put-off, or queue dismiss
       C->>L: under the line's lock: still the line that was shown? write once
       C-->>P: done, and the list is read anew

Who waits for it
----------------

.. mermaid::

   flowchart RL
       B["a suggestion that waits"]:::component -- "waits on its entry, or on its item" --> S(["the suggestion"]):::component
       D["a finished task that left its rest to it"]:::component --> S
       W["a suggestion that waits"]:::component -- "waits on" --> D
       B2["a suggestion behind that one"]:::component -- "waits on" --> B
       T["a task on the line"]:::external -- "waits on" --> S
       B3["a suggestion behind the task"]:::external -- "waits on" --> T

"Dismiss all" takes the suggestion and what is drawn like it. What is drawn otherwise stays: the task stops waiting, and what stands
behind the task waits for the task as before. "Only this one" takes nothing else, and each that waited for it directly lets go of
that one wait. Whatever else either waits for stays.

A wait that led to the suggestion through a finished task (it left its rest to several) is replaced by what is left of that rest, so
that nothing waits for what is gone and nothing starts too early.

What was under way for it, or failed, lets go as well: put back on the line or tried again, it would else wait for ever.

After it is dismissed
---------------------

The item it names stays in the backlog, and nothing takes it up by itself: not the mirror, and not the chain where the line is empty. On the Mac ``invariant queue add <item>`` puts
it on the line again. Where the project has the mirror, closing and reopening the item makes it one like any other too.

An item it only serves is let go: that is the work it was a part of, and it stands as it stood before the part was suggested. Where the project takes work from the
backlog by itself it may start now, where the setting only offers it it may be suggested, and the confirm says which. It says nothing of it where the item is over or was dismissed itself,
where another entry names it, or where one that is on the line, under way or suggested serves it: then nothing changes for it.

When it comes back
------------------

Nothing runs for it. ``put_off`` is compared with the Mac's day at each read: up to the day before it is put off, on the day it is
counted again. The chain says a suggestion once, when it first sees it, and says it no second time. One it has not said yet while it
is put off is noted without a notice. What the project's own setting offers it says each time the line comes to it, and not while that is put off.

When it goes wrong
------------------

- **The line changed between the sheet and the yes:** the command refuses, writes nothing, and the app says "The line changed since you
  looked. Nothing was done."
- **It was taken or started meanwhile:** it is no suggestion any more, so nothing is offered on it, and the sheet shows the task it is now.
- **The day passes between the question and the yes:** the yes is refused and nothing is done, since the day in the command would be
  another by then. Asked once more, it names the right one.
- **The line cannot be written:** nothing was done, and the output says why. A dismissal is one write, so it is never half done.
