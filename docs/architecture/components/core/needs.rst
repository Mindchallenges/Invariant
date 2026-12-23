``core/needs``
==============

.. comp:: ``core/needs``
   :id: COMP_CORE_NEEDS
   :part_of: SUB_ENGINE

   **Owns:** The docs project's needs (ADR-018 increment 3): the seven roles and their
   default types, the item types' prefixes following ``items.id_prefix``
   (``default_types``, ``types_of``, ``type_of_role``); what a need id is
   (``NEED_ID``, ``is_need_id``) and the part after its prefix (``id_stem``,
   increment 4); the load check of ``docs.needs.types`` and
   ``docs.needs.require_links`` that ``core/manifest`` calls
   (``type_problems``, ``link_rule_problems``); the docs project's source
   directory (``resolve_srcdir``, ``srcdir_of``, against a session's tree when
   asked, and against the store's main checkout whatever is asked when the docs
   are kept in a store, ``docs_store_root``: ``docs.needs.srcdir``, or its default rule, ``default_srcdir``, the
   nearest ``conf.py`` at or above ``paths.docs`` strictly below the root,
   moved here from the ``sphinx`` adapter by ADR-020 D8); a built ``needs.json`` read (``parse_needs_json``,
   ``load_needs_json``: sphinx-needs 8.x and 9.x write ``versions``, the
   current version, ``needs``; link options from ``needs_schema``'s
   ``field_type: links``, or the keys with a ``_back`` twin), each need's file
   and line; the check against the types, the required-link rules and
   ``docs.needs.decision_statuses`` (``check``, ``Problem``), an external need
   held to nothing and a role with no needs no failure, each problem tagged
   with the setting that settles it (``SETTINGS``), counted by it
   (``by_setting``), sampled in turn from each kind (``sample``) and turned
   into one fix line per kind naming the setting and what the needs carry
   (``advise``, BUG_128); counts by role and type
   (``classify``); the strict build's record (``BuildRecord``,
   ``record_relpath``, ``read_record``) keyed by the source tree's digest
   (``tree_digest``: every file's path and bytes, hidden directories and
   ``_build`` left out), and the last one recorded that kept a ``needs.json``
   (``latest_record``, increment 5); for D8 and D9 (increment 5), the default
   refused homes (``DEFAULT_REFUSED_PATHS``), the prefixes of a set of roles'
   types (``prefixes_of``) and the need ids a text cites with one, whole tokens
   only (``cited_ids``); the directives of a set of roles' types
   (``directives_of``, ADR-032 increment 3), by which a page holding a
   decision need is told

   **Never does:** Run a build or any command; parse rST; write the record
   (``domains/docs`` does)

``ITEMS_FOLDER`` is the backlog's folder under the source directory, the default of ``item
migrate``; ``ITEMS_PAGE`` is the single page a project may keep (:need:`DEC_ADR_047_D7`).

The default types are the seven of the baseline and seven more elements after ``comp``: ``sys``, ``sub``,
``dom``, ``func``, ``iface``, ``hw``, ``node`` (:need:`DEC_ADR_047_D1`). A role may have several types;
``type_of_role`` answers its first. ``tree_files`` and ``in_tree`` say which files belong to the source
directory: no hidden folder, no build output.
