Conversations, for the app
==========================

The second door to what ADR-029 built. Today's page and the app read a conversation through
the same module and send through the same ``Talker``, so neither can show or allow what the
other does not (:need:`DEC_ADR_045_I15`).

.. comp:: ``oracle/talkreads``
   :id: COMP_ORACLE_TALKREADS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALK, COMP_ORACLE_SCAN, COMP_ORACLE_DEVICES

   **Owns:** what a read of one conversation finds, as values: whose window a key names
   (``find``), what its transcript says and what it waits for (``read``, ``asked``), what may
   be sent and what a sending is bound to (``bind``, ``confirm``). ``pieces`` makes of the
   host's entries a text each and puts tool calls next to each other together; ``since``
   answers only what a reader who has some already still needs, from the key and the digest
   that reader brings.

   **Never does:** remember what it has served; word anything.

.. comp:: ``oracle/talkwords``
   :id: COMP_ORACLE_TALKWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALK, COMP_ORACLE_TALKREADS, COMP_ORACLE_CONTRACT

   **Owns:** what the app says of a conversation: who waits for whom, what may be sent and
   what became of it, from ``oracle/talk``'s states and reasons. An agent works in a
   conversation, and no sentence names a program.

   **Never does:** change a text of the conversation itself.

.. comp:: ``oracle/conversations``
   :id: COMP_ORACLE_CONVERSATIONS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_TALKREADS, COMP_ORACLE_TALKWORDS, COMP_ORACLE_TALK, COMP_ORACLE_READS, COMP_ORACLE_SESSIONREADS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES

   **Owns:** the eight routes under ``/conversation``, ``ConversationPage``, a Facade
   (``patterns.rst#gof.facade``) over the reads, the talk seam and the talker. The nonce, the
   hold with its Undo, the wait for a turn's end, the typing, the receipt and the audit line
   are ``Talker``'s, untouched. What a message is about is named by the app and worded here,
   and one that does not hold any more is not sent.

   The routes are served. No screen of the app asks them yet, and nothing hands in what words
   a rule or a note (``about``), so a message about one is refused
   (:need:`DEC_ADR_045_I14`, :need:`DEC_ADR_045_I24`).

   **Never does:** keep or compress a conversation.
