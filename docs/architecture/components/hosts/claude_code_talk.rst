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

   Each entry has a ``key``, where its line starts in the transcript and a mark
   of that line's first bytes; ``earlier`` reads on back from one, at most forty
   entries within the same bytes, and answers ``None`` where the transcript was
   written anew; ``commands`` lists the slash commands a phone may send, with
   what each does (:need:`DEC_ADR_045_I15`)

   ``pending`` answers with the question or the permission prompt a window waits on, or with ``None``, and ``None`` is a
   finding: its transcript has no open question, and its tab shows Claude's input box and no prompt. Where it could not
   look it is ``Unreadable``, since the agent may be held there: no transcript is found or it cannot be opened, the tab cannot be
   read, or it shows a prompt no open call of the window's own asks for, as a subagent's
   (:need:`DEC_ADR_029_D49`, :need:`DEC_ADR_045_I15B`). Numbered choices between two rules are a menu and no input box

   ``input_box`` finds Claude Code's input line and says whether it is empty, in a window with a name
   too; ``as_known`` is the one translation of what such a window draws, and ``claude_code_line`` uses
   both. A line across the whole window above the box is a dialog's edge, so there is no box.
   ``as_typed`` turns a tab captured with its styles into the text of a plain capture, without a faint
   suggestion in that line, which nobody typed. Whatever is in doubt stays (:need:`DEC_ADR_029_B248`)

   **Never does:** import the oracle; write anything; read a shape it does
   not know as anything but ``Unreadable``; say that nothing is asked where it did not look.
