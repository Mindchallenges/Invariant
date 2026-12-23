``core/mdconvert``
==================

.. comp:: ``core/mdconvert``
   :id: COMP_CORE_MDCONVERT
   :part_of: SUB_ENGINE

   **Owns:** Markdown converted to reStructuredText (ADR-018 D14, increment 6) through
   pandoc's JSON tree, pandoc handed in as a callable (``Pandoc``): the tree
   read (``-t json``), rewritten, and written (``-f json -t rst``); a link
   mapped by the caller's ``link(url)`` (``Target``) to ``:need:`` or
   ``:doc:``, kept, or refused; raw HTML and a refused link leaving the
   smallest block holding it as ``.. invariant-unconverted::``
   (``UNCONVERTED``) with its Markdown, an HTML comment kept as an rST comment,
   ``mermaid`` and ``plantuml`` blocks as their directives, section ids
   dropped; a prose page (``convert_prose``; with ``nested``, text standing
   inside a directive, as an item body does, its headings rubrics and a
   horizontal rule left unconverted, ruling 20) and a decision record
   (``convert_adr``): the record need holding the metadata, its status and
   ``amends``/``supersedes`` read from it, each ``D<k>`` heading a need
   ``part_of`` it, deeper headings rubrics, each ruling under its
   ``adr-<nnn>-ruling-<k>`` label (``Converted``)

   **Never does:** Run pandoc, read or write a file, decide what a link names
   (the caller's ``link`` does), or invent an element need
