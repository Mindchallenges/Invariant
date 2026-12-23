``hosts/claude_code_talk``
==========================

.. comp:: ``hosts/claude_code_talk``
   :id: COMP_HOSTS_CLAUDE_CODE_TALK
   :part_of: COMP_HOSTS_CLAUDE_CODE

   **Owns:** ``SessionTalk`` for Claude Code (:need:`DEC_ADR_029_D4`).
   Increment 1: ``ClaudeCodeTalk.conversation``, a live window's recent
   turns with text, read backwards from its transcript through
   ``claude_code_telemetry``'s tail reader, capped as ADR-009 D17 says, and
   stopped at the first shape it does not know (:need:`DEC_ADR_029_D16`);
   which ``user`` entries are Claude Code's own (:need:`DEC_ADR_029_D15`); the
   transcript found by host id and kept in memory against its size and time
   (:need:`DEC_ADR_029_D17`). Increment 2: each tool call as one line
   (``tool_line``, :need:`DEC_ADR_029_D20`), and the read that goes on to
   Claude's newest text (:need:`DEC_ADR_029_D19`).

   **Never does:** import the oracle; write anything; read a shape it does
   not know as anything but ``Unreadable``.
