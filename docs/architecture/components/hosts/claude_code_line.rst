``hosts/claude_code_line``
==========================

.. comp:: ``hosts/claude_code_line``
   :id: COMP_HOSTS_CLAUDE_CODE_LINE
   :part_of: COMP_HOSTS_CLAUDE_CODE
   :uses: COMP_HOSTS_CLAUDE_CODE_TALK
   :decided_by: DEC_ADR_038_B198

   **Owns:** whether a line of the oracle's own may be typed into a window, and typing it only
   then. ``input_line`` reads a screen and answers with an ``InputLine``
   (``patterns.rst#domain.value-object``): what Claude Code's input line holds and the row it
   stands in, or ``None`` where the screen does not say that a line may be typed. It finds the
   box with ``claude_code_talk``'s ``input_box``, which knows a window with a name and refuses one
   with a dialog's edge above the box (:need:`DEC_ADR_029_B248`), and answers only
   where Claude's own line of being at rest or at work stands right above it and the line with
   the mode right under it. ``LineTyper`` stands in front of a typer with the same ``type``
   (``patterns.rst#gof.proxy``): it looks, has the text put down, looks again, and has the
   Return sent only where the line stands in the input line. Each refusal is a word and a
   sentence for the user.

   ``Hands`` (``draft``, ``keys``) and ``Screens`` (``read``) are what it asks of the typer and
   the reader behind it; the CLI hands both in. They follow no pattern of the catalogue: the
   typers and readers had these operations, so nothing is adapted, and nobody chooses among them
   while it runs, so they are no strategies.

   **Never does:** import the oracle; answer for a screen without Claude's own lines around the
   input line, of which it knows the form and not the words (:need:`DEC_ADR_038_B198` names what
   that lets through); send a Return into a window it has not just read; clear or change what stands there; say
   which question a dialog asks.
