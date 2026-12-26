A note on a document
====================

.. dom:: A note on a document
   :id: DOM_NOTE
   :decided_by: DEC_ADR_045_D12, DEC_ADR_045_I24, DEC_ADR_045_I24B

   What the user wrote beside a section of a project's documents, and what came of it. ``documents/notebook`` keeps it.

States
------

.. mermaid::

   stateDiagram-v2
       [*] --> Kept
       Kept --> Waits: handed over
       Kept --> TakenBack: by the user
       Waits --> TakenBack: by the user
       Waits --> Sorting: its turn has come
       Waits --> Stopped: that task was taken off, or did not start
       Sorting --> HasItem: filed, or covered by one that was there
       Sorting --> Nothing: no item, and why
       Sorting --> Waits: left out once
       Sorting --> Stopped: failed, or left out twice
       Stopped --> Waits: try again, other words, or the next note
       Stopped --> TakenBack: by the user
       Nothing --> Waits: other words
       Nothing --> TakenBack: by the user
       HasItem --> [*]: 90 days after its item is over
       Stopped --> [*]: after 90 days
       Nothing --> [*]: after 90 days
       TakenBack --> [*]: gone at once

What is kept
------------

One file for the user, ``<oracle home>/web/notes.json``, readable by its owner alone and written whole.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Key
     - What it is
   * - ``id``, ``once``
     - the note's own name, 12 hex; and the one the app gave it as its sheet opened, by which a second sending is the same note
   * - ``project``, ``page``, ``need``, ``place``, ``heading``
     - where it stands
   * - ``quote``, ``words``
     - the sentence it is about, at most 300 letters, and what the user wrote, at most 2000
   * - ``at``, ``device``
     - when, and from which trusted device
   * - ``asked``, ``rounds``
     - the entry of the line that sorts it, and how many such entries ended without it
   * - ``held``
     - since when it could not be handed over, unset while it can
   * - ``stopped``
     - ``failed``, ``twice`` or ``off``: why nobody sorts it any more
   * - ``item``, ``covered``, ``nothing``
     - what came of it: an item, whether that was there before, or why there is none
   * - ``left_out``
     - private text stood around the words, in the sentence, the heading, its address or the need's id, and is not kept with the note
   * - ``ended``
     - when it was over, which its 90 days are counted from

Rules
-----

- **Kept before it is answered,** and never with private text in it: words that have it are refused, and what the section has of it is left out, in every key: the
  heading and the page's title that would stand for it (then "This page"), the sentence, the need's id, and the address, which is made of the heading and so goes with it. The page's own name stays: it is
  where its file lies, and the note is nowhere without it.
- **What the line and the item say is read and never kept,** so a note cannot say another thing than they do: whether it waits, is being sorted, is on the line, is worked on, has landed.
- **One answer.** A note that has an item takes no other; the same answer twice changes nothing.
- **Changed or taken back only while nobody sorts it.**
- **Two programs write it,** each under the file's lock, which is never held while the line is asked.
