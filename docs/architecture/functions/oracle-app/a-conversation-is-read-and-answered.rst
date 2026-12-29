A conversation is read and answered
===================================

.. func:: A conversation is read and answered
   :id: FUNC_APP_CONVERSATION
   :uses: COMP_APP_SESSIONS, COMP_ORACLE_CONVERSATIONS
   :decided_by: DEC_ADR_045_I15, DEC_ADR_029

   The app shows what was said between the user and an agent, in pieces, and sends into it what the user
   types, picks or allows, each once.

What the screen shows: :doc:`/architecture/interfaces/oracle-app/conversation`. How a message reaches the
conversation on the Mac: :doc:`/architecture/functions/conversation/send`.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant T as talking, on the screen
       participant X as exchange, one at a time
       participant M as The Mac
       loop every two seconds, every second while something is on its way
           T->>X: read, from the last turn it has
           X->>M: GET /conversation, with that turn's key and the mark
           M-->>X: what is new, how things stand, and a turn for one sending
           X-->>T: joined to what is there
       end
       opt the reader nears the top
           T->>M: GET /conversation/earlier
       end
       U->>T: writes and taps the arrow
       T->>X: send
       X->>M: POST /conversation/send, with the newest turn
       alt the Mac answers
           M-->>X: Sending, its words, and until when it can be undone
       else nobody answers
           X->>M: GET /conversation, until it answers
           M-->>X: what this device sent
           X->>X: one that was not there before is this one
       end
       X-->>T: what became of it, followed until it arrived or cannot
       opt Undo in time
           T->>M: POST /conversation/undo
       end

One at a time
-------------

Each read gives a turn for one sending and ends the one before. So one screen has one ``exchange`` for a
conversation, and whatever reads it or sends to it goes through that, one after the other: also the task
beside it on a Mac, which tells the agent which way to take. A sending takes the turn of the newest read. Where that is
spent or was never there, it reads first.

An answer names its choices by their place. So it is sent only while the newest read asks what the user saw;
else nothing is sent, and "This has changed. Look again." stands there.

A permission has a turn of its own: a tap on a choice asks the Mac what exactly that choice does
(``GET /conversation/choice``), the sheet shows it, and only the yes on the sheet sends it, with that turn.

**No answer from the Mac is not a no.** Whatever was sent is then looked for among what this device sent. Nothing is
sent a second time but by a tap.

What the page holds
-------------------

What was said, what is typed and what was sent are in the page's memory and nowhere else. What is typed, picked and
opened is kept apart from what the Mac says, so no answer touches it. Leaving the screen or loading the page again loses all of it.
So it is read anew each time it is opened: the memory other screens are drawn from (:need:`DEC_ADR_050_D10`) never has any of it.

Hidden, the page asks nothing, and a search for a sending nobody answered rests with it; it goes on when somebody looks.
A read or an answer that was under way brings no text back. After a minute every text of the conversation goes from the screen and from memory
(:need:`DEC_ADR_029_D24`, :need:`DEC_ADR_029_D30`): what was said, what is asked with the line on an open sheet, the task beside it on a Mac,
and the words of whatever was sent, whether it arrived or not. Of a sending its line stays, by its kind alone, and it cannot be sent
again from here. What stands in the field is the user's own and stays. When somebody looks again, all else is read anew.

From a task's screen
--------------------

Where a way was told there (:doc:`the-agent-is-told-which-way-to-take`), the conversation opens with that sending: ``handing``
gives it from one screen to the next, once. It is followed here like any other.

When it goes wrong
------------------

- The turn is spent or too old: nothing was sent, the Mac says so, and the screen reads again.
- The key of the last turn is not among the newest any more: all of it comes again, and the page starts over.
- What is further back has changed meanwhile: why stands at the top, and "Try again" starts over.
- The conversation is gone: what is typed stands there to be copied, and nothing can be sent.
- The Mac started again: what was on its way there is not known any more, and that is said.
