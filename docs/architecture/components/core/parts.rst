``core/parts``
==============

.. comp:: ``core/parts``
   :id: COMP_CORE_PARTS
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D1, DEC_ADR_046_I3

   **Owns:** what a part of a project is, which is what a task says it changes: its four
   spellings and the one each is kept in, what is refused as a part, whether two lists of
   parts could meet in one file, and when a common file does not count (``check``,
   ``overlap``, ``covers``, ``names_a_place``, the values ``Part`` and ``Common``).

   **Never does:** read a disk, git or a setting; know which files are common
   (``core/commonfiles``) or who declared a part (``core/queue``); say in its own words what an
   entry is refused for.

   **Uses:** nothing of the engine but its errors. All of it is pure.

What a part means
-----------------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - Written
     - Counts as
   * - ``src/app/store.py``
     - that path and all under it, since it may be a file or a folder
   * - ``src/app/reports/``
     - that folder and all under it; ``src/app/reports/**`` is kept this way
   * - ``src/app/report_*.py``
     - every path that begins with ``src/app/report_``, the text before the first ``*``, ``?``
       or ``[``
   * - ``thing:simulator``
     - no file; only the same word is the same thing

Two parts are compared without upper and lower case and in one Unicode form, as names are on
a Mac's disk. A pattern counts as more than it names, so two may be called overlapping though
no file is in both, never the other way round.

.. mermaid::

   flowchart TD
       TWO["A part of each task"] --> NEST{"Does one lie in the other?"}
       NEST -- no --> FREE["They share nothing"]
       NEST -- yes --> NARROW["What they can share: the narrower one"]
       NARROW --> STRICT{"Could it be a file that is never common?"}
       STRICT -- yes --> SHARED["They overlap"]
       STRICT -- no --> COMMON{"Does all of it lie in one common file or folder?"}
       COMMON -- yes --> FREE
       COMMON -- no --> SHARED

``overlap`` answers with what is shared, each narrower part once, and nothing where the two
lists are free of each other. An empty list shares nothing, so a caller asks first whether an
entry has said its parts at all.

What is refused
---------------

A part over the whole repository, one outside it (absolute, ``..`` past the root, ``~``), and
whatever would be kept as the name of a file nobody changes: an empty part, a comma, a
backslash, a colon after anything but ``thing``, half a pair of braces, an invisible
character, a ``..`` after a wildcard, a thing that is not one word.

``overlap`` refuses nothing. It is asked about real file names, and about parts a newer build
wrote; one it cannot place overlaps every file.

**Real files.** ``covers_file`` says whether a file on the disk lies in a part, and ``common_file`` whether
it is a common one. A file's name is taken as it is: in ``app/[id]/page.tsx`` the bracket is a letter,
where in a part it would begin a pattern. ``same_name`` says whether two names are one file on a Mac's
disk. ``core/sharing`` asks all three.
