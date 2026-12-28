``oracle/talk``
===============

.. comp:: ``oracle/talk``
   :id: COMP_ORACLE_TALK
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SCAN, COMP_ORACLE_ATTENTION, COMP_ORACLE_INDEX, COMP_CORE_STORE, COMP_CORE_ERRORS

   **Owns:** The host-neutral half of the page talking to running sessions
   (:need:`DEC_ADR_029_D4`). Increment 1: the ``SessionTalk`` protocol with
   ``conversation`` only, ``TalkHost``, the shapes of a conversation it
   reads, and ``last_message``, Claude's newest text and the prompt it
   answers (:need:`DEC_ADR_029_D14`). Increment 2: ``turns``, the newest 40
   entries served to the Conversation screen, capped again, a stop among them
   said; ``read_turns``, ``cursor`` and ``offered`` (:need:`DEC_ADR_029_D21`,
   :need:`DEC_ADR_029_D22`)

   Since increments 3 to 6, ``Talker``: what a paired device sends, stops or
   answers, held, checked against a fresh scan, typed through the seam and
   confirmed by its receipt; a permission answer through its confirm nonce,
   and an always's rule handed to ``phonerules`` (:need:`DEC_ADR_029_D50`
   to :need:`DEC_ADR_029_D53`)

   ``Glance`` is the part of ``SessionTalk`` a read asks: what was said, and which prompt waits
   (:need:`DEC_ADR_050_D5`)

   ``SessionTalk`` has ``earlier`` and ``commands``; ``capped`` is the one place an
   entry's text is cut, for both pages; and a queued send whose window's process
   has ended is refused rather than kept for ever, where the CLI hands in
   ``alive`` (:need:`DEC_ADR_045_I15`)

   **Never does:** Import ``hosts/``; write a session's text anywhere; put it
   in the ``assess`` document

``OTALK`` is the host-neutral half of the page talking to running sessions
(ADR-029 D4); increment 1 is the read of a live window's last message
(ADR-009 D17). ``OWEB --> OTALK`` is ``SessionTalk`` and ``last_message``:
on a paired device's state read, the web server reads each live window the
panel names (``panel.excerpt_hosts``) and hands the panel the texts, never
the ``assess`` document. ``CCTALK`` is Claude Code's side, the transcript read
that stops at the first shape it does not know, built on
``CCTALK --> CCTEL``'s tail reader. ``CLI -. injects SessionTalk … .-> CCTALK``
is ``_oracle_talk``, the probe's shape again, so no ``oracle → hosts`` arrow.
Increment 2 adds the Conversation screen over the same arrow: ``GET
/api/session`` reads one row's live window through ``SessionTalk`` and serves
``talk.turns``, the newest 40 with Claude's tool calls as one line each
(:need:`DEC_ADR_029_D19`); the seam grows no method. Increments 3 to 6 add
``talk.Talker``, which types what a paired device sends, stops or answers
through the same seam. ``OPHONE`` is increment 6's record of every "always
allow" a phone gave (:need:`DEC_ADR_029_D54`): ``OTALK --> OPHONE`` adds the
one rule an always's receipt found, ``OWEB --> OPHONE`` lists and removes
them for the page, and ``CLI --> OPHONE`` is ``oracle web rules``, its
``remove`` and ``revoke``'s listing. Taking a rule out of Claude Code's
settings is the host's (``SessionTalk.remove_rule``), handed in by the CLI,
so ``OPHONE`` imports no host either.
