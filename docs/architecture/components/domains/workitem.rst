``domains/workitem``
====================

.. comp:: ``domains/workitem``
   :id: COMP_DOMAINS_WORKITEM
   :part_of: SUB_USE_CASES

   ideas and bugs, their statuses, and the transitions between
   them, including a ruled transition whose rows record who ruled and on which
   commit, and a plain one whose rows record the commit it rests on
   (:need:`DEC_ADR_022_D1`); and what ``item new`` may set — an explicit id it checks is unspent,
   and the item's own keys it refuses (BUG_074). It changes an existing
   item's fields (``set_fields``, ``item set``; IDEA_051, :need:`DEC_ADR_023`):
   sets, adds to and removes from them in any state, refuses the item's own
   keys and any key the backend's ``field_refusal`` names, and records one
   field row per field changed, which names no ``from`` and ``to`` so the
   status walk never reads it as a move. Persisted through
   ``core/items`` into whichever backend the project uses. Before any write
   saves, it asks ``items.decisions_linked`` of the text the write adds (ADR-018
   D8, increment 5): a blocking verdict refuses the write, a warning is kept
   on ``warnings`` for the CLI to print, and ``transition --force --reason``
   passes it.
   It migrates (``migrate``, ADR-018 D14, increment 6): every item of the
   store and its closed store moved into another backend's stores, made on
   a staged copy and read back by ``core/items.differences`` before anything is
   written; with a closed store named, an item in a terminal state of its
   machine goes there. The source store and the manifest are not written.
   A body moves as written between backends of one body format, and from
   Markdown to rST is converted through ``domains/docs``'
   ``item_body_converter`` and read back as converted (ruling 20); each
   construct left unconverted is named by ``unconverted_in``'s line. rST to
   Markdown is refused for any item carrying a body.
   ADR-036 (:need:`DEC_ADR_036_D2`, :need:`DEC_ADR_036_D4`): it takes an
   injected ``RecordCommitter`` and a write guard (a context-manager
   factory, the lock). ``new``, ``transition``, ``set_fields``,
   ``add_residue`` and ``clear_residue`` save and then hand the backend's
   ``store_paths`` to the committer under the guard, with ``Backlog: <verb>
   <id>``; a note is kept on ``notes`` and never fails the write. With
   nothing injected (every builder but the CLI's item commands: the sweep,
   the queue, the oracle) it commits nothing and takes no lock.

   ``ways_past`` (:need:`DEC_ADR_044_I2`): the ways past what refused an item's move or a write to it,
   for the CLI to print; only a move has a line that pushes it through.

**A new item's number** (:need:`DEC_ADR_046_D11`). ``new`` takes it from ``core/numbers`` once
the fields, the title and the links have been checked, and before it takes the items lock. It does so
whoever built the domain, so the sweep, the follow-up of an overturned verdict and ``item new`` count
together. An id given by hand and one made from the title take none.

**Moving into a folder** (:need:`DEC_ADR_047_D7`). ``item migrate`` makes the whole move on a copy of
each target, reads every item back, and only then writes, new files first. Between two rST stores an
entry moving into a folder takes its own lines along. What becomes of a page the items leave is
``domains/leftpage``'s. The items lock covers the whole store, never one page.
