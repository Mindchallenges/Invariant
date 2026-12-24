One key of a file, every other line as it was
=============================================

.. comp:: ``core/inplace``
   :id: COMP_CORE_INPLACE
   :part_of: SUB_ENGINE

   **Owns:** ``edited``, a YAML text with one key put (``Put``) or taken out
   (``TakeOut``), every other comment, blank line and line end as it was, CRLF among them
   (BUG_148, :need:`DEC_ADR_045_I17`). Where a value stands is asked of the YAML reader and
   never guessed from the look of a line. The text is read again after each change and must
   be exactly what was meant; what cannot be edited so is ``NotInPlace``, with one plain
   sentence: a mapping written on one line, a value other places use, a key written twice.
   ``core/rulings`` writes its rulings through it as well.

   **Never does:** read or write a file; decide what may be changed.

.. comp:: ``core/textfile``
   :id: COMP_CORE_TEXTFILE
   :part_of: SUB_ENGINE

   **Owns:** ``read_exact`` and ``write_exact``: a file's text with its line ends as they
   are, written whole or not at all. ``Path.read_text`` would turn every CRLF into LF, and
   the next write would change every line.

   **Never does:** know what is in the file.
