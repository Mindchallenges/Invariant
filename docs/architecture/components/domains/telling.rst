``domains/telling``
===================

.. comp:: ``domains/telling``
   :id: COMP_DOMAINS_TELLING
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D14, DEC_ADR_046_I7
   :uses: COMP_CORE_SHARING

   **Owns:** what the tasks beside each other are told, and in which words: what a patch means to each of
   its two sides, what of that a side was not told yet, the one line that is typed into a quiet window, how
   a patch stands in a list, and what a task still has to say about its own files.

   **Never does:** judge the record (``core/sharing``); lock, settle or write it (``domains/sharing``);
   word why something is refused (whoever refuses does); print or type.

- **By side and state.** What one side hears of a patch is an entry in a table. A pair that is not in it
  has nothing to hear, and a further text is a further entry.
- **Said once.** Each thing to say has a stage. A patch notes the last stage each side was told, and the
  last that was typed for it, so a thing is said again only when it changes. What waits for an answer is
  marked, and said at every turn.
- **Another agent's words** are quoted and said to be a quotation. They never stand in the typed line,
  which arrives as if a person had typed it.
- **Values** (``patterns.rst#domain.value-object``): ``Matter``, one thing to say to one side, and
  ``Line``, what is typed.

When each side hears of it: :doc:`/architecture/functions/a-file-two-tasks-need`.
