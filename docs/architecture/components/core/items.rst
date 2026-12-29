``core/items``
==============

.. comp:: ``core/items``
   :id: COMP_CORE_ITEMS
   :part_of: SUB_ENGINE

   **Owns:** The work-item model and the pluggable store backends that read and write it;
   the ids a backend has spent across its open and declared closed store
   (``items.closed_path``), and minting from them; what the number of a new item is counted
   by (``counted``: the kind, where its copies lie and how one is read, for ``core/numbers``,
   :need:`DEC_ADR_046_D11`; an id made from a title is not counted); where a new entry is placed;
   the markup each backend writes a body in (``body_format``: Markdown, or rST
   for ``sphinx_needs``, ADR-018 ruling 20); which field names a backend
   cannot hold (``field_refusal``: on ``sphinx_needs``, the need directive's own
   options, :need:`DEC_ADR_023_D1`); the paths a backend writes
   (``store_paths``: the items path, a file or the markdown backend's
   directory; none for ``none``) and whether a project's item writes are
   committed where they are made (``commits_on_write``: ``items.commit_on_write``
   set and the project root the main checkout, :need:`DEC_ADR_036_D3`)

   **Never does:** Know an item's lifecycle, or which of its keys ``item new``
   may set — that is ``domains/workitem``

**A folder of pages is one store** (``gof.composite``, :need:`DEC_ADR_047_D7`). ``store_at`` opens
every store: a page or a folder, by the path. In a folder, ideas and bugs are apart, each in the
order of their ids; an item lies on the page with the highest first id not above its own, and the
write that makes a page too long cuts it, new pages first. No page is ever renamed, an index that is
there is never changed, and an id on two pages is refused by name. It uses ``core/pages`` for length,
packing, sections and signposts.

**A page is read each time and taken apart once** (:need:`DEC_ADR_050_D7`). What stands on a page follows from its text alone, so
its entries are kept by that text (:need:`COMP_CORE_KEPT`), a copy for each who asks. Which pages there are is looked up each time, so one that is new or gone is
seen at once. A page that cannot be read is read again each time, for its error.
