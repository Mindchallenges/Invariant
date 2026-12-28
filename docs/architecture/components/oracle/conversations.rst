Conversations, for the app
==========================

The second door to what ADR-029 built. Today's page and the app read a conversation through
the same module and send through the same ``Talker``, so neither can show or allow what the
other does not (:need:`DEC_ADR_045_I15`). That module, ``oracle/talkreads``, is the host's and lent
to the features (:ref:`ruling 42 <adr-045-ruling-42>`); the page and its words are the plug-in
``oracle-sessions``', whose entry is :need:`COMP_ORACLE_TASKS`.

.. comp:: ``oracle/talkreads``
   :id: COMP_ORACLE_TALKREADS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALK, COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS, COMP_ORACLE_CALLREADS, COMP_ORACLE_SESSIONREADS, COMP_ORACLE_DEVICES

   **Owns:** what a read of one conversation finds, as values: whose window a key names
   (``find``; a conversation that got a task while it was open answers to the key it had before, too, by ``scan.conversation_row``), with the name it was opened with and whether its agent's turn waits, what its transcript says and what it waits for (``read``, ``asked``), what may
   be sent and what a sending is bound to (``bind``, ``confirm``). ``stands`` is how it is: closed, not known, left by
   its program, asking, ready, busy or still (:need:`DEC_ADR_045_I15B`). A record that names a prompt asks nothing once the prompt was looked for and is gone. ``seen`` gives a row of the scan as its conversation shows it now, which is lent to ``reads``. It and ``read`` ask a ``Glance`` alone, the part of the talk seam a read needs, so that a read of many windows can be given one with less patience (:need:`COMP_ORACLE_GLANCES`). ``pieces`` makes of the
   host's entries a text each and puts tool calls next to each other together; ``since``
   answers only what a reader who has some already still needs, from the key and the digest
   that reader brings.

   **Never does:** remember what it has served; word anything.

.. comp:: ``oracle/talkwords``
   :id: COMP_ORACLE_TALKWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALK, COMP_ORACLE_TALKREADS, COMP_ORACLE_READS, COMP_ORACLE_SLOTS, COMP_ORACLE_CONTRACT

   **Owns:** what the app says of a conversation: who waits for whom, what may be sent and
   what became of it, from ``oracle/talk``'s states and reasons. An agent works in a
   conversation, and no sentence names a program. ``FIRST`` is the first line with its few words for a folded head and its
   tone, each entry with the way it needs. A permission's sheet says what the yes covers, for how long and where it is kept; ``STANDING`` names
   the place where that is taken back, Settings, under "Trusted devices" (:need:`DEC_ADR_045_I19B`).

   **Never does:** change a text of the conversation itself; name a way that is not on the screen; say of a yes less than it
   allows.

.. comp:: ``oracle/conversations``
   :id: COMP_ORACLE_CONVERSATIONS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALKREADS, COMP_ORACLE_TALKWORDS, COMP_ORACLE_TALK, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_CORE_QUESTIONS

   **Owns:** the eight routes under ``/conversation``, ``ConversationPage``, a Facade
   (``patterns.rst#gof.facade``) over the reads, the talk seam and the talker. The nonce, the
   hold with its Undo, the wait for a turn's end, the typing, the receipt and the audit line
   are ``Talker``'s, untouched. A look takes whose window it is and how that stands from the shared read, a message about something and the sheet
   of a permission from a scan of their own (:need:`DEC_ADR_050_D4`). What a message is about is named by the app and worded here,
   and one that does not hold any more is not sent.

   It is made by the feature's entry and served in its one group. ``about`` is lent to it: the
   sentence of a rule and a way comes from :need:`COMP_ORACLE_TASKS`; a note is refused, since it goes to
   an agent as a message of its own (:need:`DEC_ADR_045_I24B`). ``outside`` is lent too: what waits for the
   user outside of the conversation, a sign-off, a filed question or its task, with the way there (``answer``). ``heard`` answers for a
   task's screen what was said last by each, whether a message can be sent, and whether what it asks can be answered.

   **Never does:** keep or compress a conversation.
