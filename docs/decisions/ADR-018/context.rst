ADR-018: Context
================

The docs-first rule today says that architecture docs exist and are kept up
to date. It does not say where design lives or in what shape. invariant's
own decisions are spread over seventeen Markdown ADRs, backlog item bodies,
plans and agent reports. No decision has a stable id, nothing links a
decision to the element it shapes, and nothing checks that the docs build.
Heap keeps its architecture as sphinx-needs (rST, typed element needs,
typed links, items as needs), and the user reports that it "worked really
well". dang, a newer project, has decision, requirement, rule and screen
needs and documents a strict build command.

IDEA_045 holds the user's words. The user wants this to be the rule for
every managed project, and froze all other invariant work until it is
implemented.

What was run to write this
--------------------------

Labels as in ADR-014. **Run** means run on 2026-11-09 in throwaway virtual
environments under a scratch directory, built from each project's own
``docs/requirements.txt``, with output written outside both trees. **Read**
means read in the code at 0cf3e28. **Reasoned** means neither.

- **Heap, strict.** With ``sphinx-build -q -E -W --keep-going -n -b html``
  (Sphinx 9.1.0, sphinx-needs 8.1.1, as pinned), the build exits 1 with 153
  warnings: 50 docutils, 55 ``needs.directive`` (the backlog's ``:residue:``
  option is not registered in ``conf.py``, which BUG_073's residue notes), 10
  ``toc.not_included``, 9 ``ref.ref``, 7 ``needs.link_ref`` and 6
  ``needs.link_outgoing`` (links to needs that do not exist), and 16 of five
  other kinds. The same build without ``-W`` exits 0, and Heap's Makefile
  passes no ``-W``, so none of this has ever failed a build there. The full
  build takes minutes. Heap holds 1,291 needs: 452 bug, 267 service, 238
  idea, 159 view, 89 model, 51 dataflow, 20 util, 10 component and 5 iface.
  It has no decision, requirement, rule or ui need.
- **dang, strict.** Its documented command (``-E -W --keep-going -n -b html``, sphinx-needs 9.2.0) exits 0 with no warning. Under the ``dummy``
  builder the same tree exits 1 with five ``needs.needflow`` warnings
  ("NeedflowGraphiz is only supported for HTML output"). A needflow
  directive therefore fails any strict non-HTML build, which is why D5
  builds HTML and does not use ADR-015 D1's ``linkcheck`` and ``needs`` builders
  for this gate. dang holds 236 needs across ten types, including dec 42,
  req 21, rule 15 and screen 18.
- **needs.json.** The ``needs`` builder writes ``needs.json`` for both projects
  with the same top-level shape per version: ``needs``, ``needs_amount`` and
  ``needs_schema``. Each need carries ``id``, ``type``, ``docname``, ``lineno``, its
  link options and their ``_back`` counterparts, across both sphinx-needs
  majors. Heap sets ``needs_build_json = True``, so its HTML build writes the
  file as well.
- **The two majors configure differently.** Heap (8.1) uses ``needs_types``,
  ``needs_extra_options`` and ``needs_extra_links``. dang (9.2) uses
  ``needs_types``, ``needs_fields`` and ``needs_links``. Whatever invariant
  checks must be read from the built output, not from ``conf.py``.
- **The engine today** (read). ``core/items.SphinxNeedsBackend`` patches one
  ``.rst`` file and does not persist history (BUG_073; its user-approved fix
  of 2026-10-21 is option B, an ``.. invariant-history::`` comment block
  inside the directive body). No ``sphinx`` adapter exists, and
  ``core/docformat`` has a Markdown reader only. ``domains/docs`` holds ADR-016
  increments 1 to 4. The pre-tool-use rules are declared with
  ``@rule(..., events=("pre-tool-use",))`` and run from
  ``hosts/claude_code._pre_tool_use``. The docs-first gates are injected by
  ``core/machines.DOCS_FIRST_GATES`` on every pipeline machine, and
  ``core/machines`` names rule ids without importing ``core/rules``. Gates
  answer from recorded evidence, and the oracle's gate cache evaluates them
  over an inert store, so no gate runs a command. ``docs.read_architecture``
  counts any read under ``paths.docs``, and ``docs.updated`` any change there.
  The items backend reads only ``.. idea::`` and ``.. bug::`` directives, and
  mints ``<items.id_prefix><TYPE>_<n>``. ``docs.format`` has no load-time enum.
  ``guidelines render`` already writes an rST checklist under
  ``docs.format: sphinx``. invariant's own ``docs/conf.py`` is a MyST Sphinx
  site over the Markdown sources, without sphinx-needs.
- **Not run:** ``needs_external_needs`` against a real documentation
  repository, PlantUML rendering under ``-W``, and every new command below.
  Those parts are reasoned.
