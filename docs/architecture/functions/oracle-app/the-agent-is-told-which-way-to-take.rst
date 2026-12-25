The agent is told which way to take
===================================

.. func:: The agent is told which way to take
   :id: FUNC_APP_WAY_TOLD
   :uses: COMP_APP_SESSIONS, COMP_ORACLE_TASKS, COMP_ORACLE_CONVERSATIONS
   :decided_by: DEC_ADR_045_I14, DEC_ADR_045_I15, DEC_ADR_044_D9

   A rule stopped a task, the user picks one of the ways past it, and the agent reads that choice in
   its own conversation, once.

What the screen shows: :doc:`/architecture/interfaces/oracle-app/task`. How a message reaches a
conversation: :doc:`/architecture/functions/conversation/send`.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The app
       participant M as The Mac
       participant A as The agent's conversation
       P->>M: GET /task, every five seconds
       M-->>P: what stops it, and the ways past each
       U->>P: opens a way, adds a word if they like, and taps
       P->>M: GET /conversation, for a turn and what was sent before
       P->>M: POST /conversation/send, with the rule, the way and what was added
       alt the rule does not stop it any more, or has no such way
           M-->>P: This has changed. Look again.
           P->>M: GET /task, at once
       else it still holds
           M->>M: words it, and holds it for five seconds
           M-->>P: Sending, with its words, and until when it can be undone
           P->>P: opens the conversation with it
           opt Undo in time
               P->>M: POST /conversation/undo
           end
           M->>A: types it, once the agent is done with its turn
           P->>M: GET /conversation, until it is delivered or not
       end

One choice, sent once
---------------------

The app sends the rule and the way by their ids and never the sentence: the Mac words it, and checks at
the tap that it still holds. A turn is good for one sending, so it is read in the tap itself. While one
choice is on its way no other can be tapped. What the Mac worded goes along to the conversation's screen in
the page's memory, and is kept nowhere (:doc:`a-conversation-is-read-and-answered`).

**No answer from the Mac is not a no.** The app then looks among what this device sent to that
conversation. One that was not there before the tap is its own, and is followed. Where there is none it
says so, and only then can it be tapped again. It never sends one twice by itself.

What is typed is kept in the tab's own store, for its task, rule and way, until it is delivered. A
refusal, an Undo, a refresh and a reload leave it. Which sending was made is kept there too, so that a
reload finds what became of it.

When it goes wrong
------------------

- The rule or the way is gone meanwhile: nothing is sent, the screen is read again, and what was typed
  stands there to be copied or put away.
- The page cannot write to the conversation: the way shows what to say or to run at the Mac instead of
  its button.
- It was not delivered: the Mac says why, in the way's own place, and where sending it again can help the
  button is back.
- The conversation is gone before it is known: the last that was said of the sending stays, with why no
  more can be read.
