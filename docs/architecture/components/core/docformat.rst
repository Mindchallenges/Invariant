``core/docformat``
==================

.. comp:: ``core/docformat``
   :id: COMP_CORE_DOCFORMAT
   :part_of: SUB_ENGINE

   **Owns:** One reader per ``docs.format`` (ADR-016 D1, ruling 5): the file suffixes a
   doc carries, its headings and its links with their 1-based lines, fenced
   code skipped. Markdown in increment 1 (ATX and setext headings, inline and
   reference links, code spans skipped); reStructuredText as ``sphinx``
   (``RstReader``, ADR-018 increment 2): section titles under an underline, or
   between an overline and a matching underline, starting in the first column
   after a blank line unless an overline insets them, an adornment shorter than
   its title kept from four characters, as docutils keeps it; links from
   ``:doc:`` and ``toctree`` entries (``Link.document``: a document name
   without its suffix), ``:download:``, the ``include``, ``literalinclude``,
   ``image`` and ``figure`` arguments, embedded hyperlink targets and target
   definitions, ``:ref:`` read as the label it is, not a file; literal blocks,
   code directives (``code-block``, ``mermaid``, ``math`` and their kin),
   doctest blocks, inline literals and comments skipped; ``reader_for`` answers
   ``None`` for a format without one; ``normalise_heading``, whitespace
   collapsed and case folded; ``rst_directives`` (ADR-018 increment 4), each
   rST directive's name, argument, options and content, for the element needs;
   ``detect_format`` (increment 4), the format most of a set of file names
   carry, ``.rst`` as ``sphinx``, a tie to the name sorting first, for ``docs
   adopt``

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D20`): ``rst_increments``,
   the rows of a page's ``Increments`` section, read from its grid table or
   ``list-table`` (``Increment``: the first cell's id, the row's text, whether
   it is marked built or dropped and the ruling it cites). Since BUG_177
   (:need:`DEC_ADR_031_B177`): whether the row is ruled out, its id not an
   increment number (``Later``, ``Fast follow``) and its text citing a
   ruling.

   **Never does:** Read a file; decide what a gap is (``domains/docs`` does)
