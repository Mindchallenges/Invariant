The settings of the documents
=============================

**Built (:need:`ADR-018 <DEC_ADR_018>` increment 3; D1 to D3, D5, D6, D10).** ``docs`` has a ``needs`` block:

.. code:: yaml

   docs:
     diagrams: [mermaid, plantuml]   # a list; one name still loads as a list of one
     needs:
       state: migrating              # migrating | enforced; the default
       types:                        # null: the seven baseline types; a list replaces them whole
         - {directive: component, prefix: COMP_, role: element}
         - {directive: dec,       prefix: DEC_,  role: decision}
         - {directive: instr,     prefix: INSTR_}       # no role: an extension type
       srcdir: null                  # null: the nearest dir at or above paths.docs with a conf.py
       require_links:                # each need of role `from` links to one of role `to`
         - {from: decision, to: element}
         - {from: bug, to: element}
         # - {from: rule, to: decision, via: [decided_by]}   # only through those options
       decision_statuses: [proposed, accepted, superseded, rejected]
       refused_paths: null           # null: docs/adr/**, **/ADR-*.md, **/adr-*.md; a list replaces them

- **``state``** reads ``migrating`` where absent, so upgrading invariant blocks
  nothing. ``enforced`` is written by the migration's last step (D14).
- **``types``** maps the project's sphinx-needs directives to the seven roles
  ``requirement``, ``decision``, ``element``, ``ui``, ``rule``, ``idea`` and ``bug``. Null
  is the baseline: ``req``/``REQ_``, ``dec``/``DEC_``, ``comp``/``COMP_``, ``ui``/``UI_``,
  ``rule``/``RULE_``, ``idea`` and ``bug``, whose prefixes are what the items backend
  mints, ``items.id_prefix`` followed by ``IDEA_`` or ``BUG_``. A list replaces
  the baseline whole, so it names every role.
- **``srcdir``** is the docs project's source directory, read against the
  repository (or the store, under ``records.docs: store``; it is a docs path
  key). Null is the default rule, ``core/needs.default_srcdir``: the nearest
  directory at or above ``paths.docs`` holding a ``conf.py``, strictly below
  the root. ``init`` writes it for a new project, ``invariant-docs`` (ADR-020
  D8, built in its increment 1), and the ``sphinx`` adapter's detection skips
  the directory it resolves to.
- **``require_links``** and **``decision_statuses``** are what
  ``docs.needs_traceable`` holds a built ``needs.json`` to (state_model.md).
- **A docs project built by hand** (BUG_128, :need:`DEC_ADR_018_B128`) is
  described by ``types``, ``decision_statuses`` and ``require_links``, never
  derived from its ``conf.py``: ``needs_types`` names no roles, a status
  ``enum`` is every type's list, and a link rule fitted to the needs as they
  stand would hide the ones it exists to name. ``init`` names the three
  where it finds a ``conf.py`` loading ``sphinx_needs`` at or above
  ``paths.docs`` (over a starter it then does not write, or around a
  ``paths.docs`` already there while the configuration is not ``docs.format:
  sphinx``), with the directives
  it declares beyond the configured types, and writes none of them;
  ``docs.needs_traceable`` names the setting that settles each problem.

Refused at load, naming it: an unknown key under ``docs.needs``; a ``state``
outside the two; in ``types``, an entry that is not a mapping of
``directive``, ``prefix`` and ``role``, a role with no type, an unknown role, a
directive or prefix used twice, a prefix not matching ``^[A-Z][A-Z0-9_]*_$``,
an ``idea`` or ``bug`` role with any type but its own directive, and an item
type whose prefix differs from what the items backend mints; in
``require_links``, an entry with an unknown role, without ``from`` or ``to``, or
whose ``via`` is not a non-empty list; an empty or multi-line
``decision_statuses``; a ``srcdir`` that is not one line; and a ``docs.diagrams``
that is neither a name nor a list of names. **When enforced**, also:
``docs.format`` other than ``sphinx``, ``items.backend`` other than
``sphinx_needs``, ``records.backlog`` differing from ``records.docs``, no docs
project (no ``conf.py`` at or above ``paths.docs`` and no ``srcdir``), and an
``items.path`` or ``items.closed_path`` outside the source directory.

``enforcement.rules`` gains ``docs.builds_strict`` and ``docs.needs_traceable``,
``warn`` in every profile; an enforced project's load raises both to ``block``
from its profile (provenance ``profile:<name> (docs.needs.state: enforced)``),
and a level may still set them until increment 5's floor. ``paths.docs`` keeps
its meaning: the architecture pages.

**Built (:need:`ADR-018 <DEC_ADR_018>` increment 5; D8, D9, D10).** ``docs.needs.refused_paths``
is the globs ``docs.design_home`` refuses a write under (state_model.md):
null is D8's three, ``docs/adr/**``, ``**/ADR-*.md`` and ``**/adr-*.md``, and a
list replaces them whole. Markdown under ``paths.docs`` or
``<srcdir>/decisions/`` is refused beside them whatever the list says. A value
that is not a list of one-line globs is refused at load.
``enforcement.rules`` gains ``docs.design_home``, ``docs.decisions_recorded`` and
``items.decisions_linked``, ``warn`` in every profile and raised to ``block`` by an
enforced load with the two build rules, and ``docs.mandate_kept``, ``block`` in
every profile. All six carry the floor of ``block`` (see "An override either
takes effect or says it did not").

**Accepted, not yet built (ADR-018 D13, increment 8, build 8b).** For a
documentation repository ``docs.needs`` gains ``external``
(:need:`DEC_ADR_018_I8D`). D13's ``home`` is not a key: ``records.docs`` already
says where the docs project lives (:need:`DEC_ADR_018_I8C`).

**Built (:need:`ADR-016 <DEC_ADR_016>` D9, increment 1).** ``docs.assess`` configures the
docs assessment (``invariant docs assess``, cli.md), and ``enforcement.rules``
gains ``docs.assessment``, ``warn`` in every profile:

.. code:: yaml

   docs:
     assess:
       checks: [sections, areas, links]   # any subset; [] turns the assessment off
       sections:                    # required headings, found in any doc
         - Layers
         - Component responsibilities
         - Compliance checklist
       areas:
         from: adapter              # adapter | globs | declared
         globs: []                  # from: globs; each directory a glob matches
         declared: []               # from: declared; [{path, name}], name optional
         exclude: []                # globs held out of every source

The defaults are the docs starter's overview shape, and they change nothing
but ``doctor``'s informational ``docs assessment`` row. ``Manifest`` refuses at
load, naming it, an unknown key under ``docs.assess`` or ``docs.assess.areas``,
an unknown or repeated check, a ``from`` outside the three, a glob that climbs
out of the project, and a declared entry with no project-relative ``path``,
another key, or a ``name`` that is not one line. These are source areas,
directories of the project's code, not ADR-014 D5's lock areas, which are
patterns over the docs.

**Built (ADR-016 D9, increment 2).** ``docs.onboarding`` records how the
gaps are to be closed, chosen by ``init``'s offer (cli.md):

.. code:: yaml

   docs:
     onboarding: off                # off | incremental | all_at_once

``off``, the default, is today's behaviour. ``incremental`` arms
``docs.area_documented`` (increment 3, below); ``all_at_once`` is
provenance for the plan ``docs assess --plan`` records and arms nothing.
YAML reads an unquoted ``off`` as false, so false reads as ``off``; any other
value is refused at load, naming the key and the three modes. Every key
under ``docs`` is now checked: one this build does not read (``format``,
``diagrams``, ``index``, ``require_diagram_update``, ``assess``, ``onboarding``,
``adopt``) is refused naming it.

**Built (ADR-016 D9, increment 3).** ``enforcement.rules`` gains
``docs.area_documented``: ``warn`` in ``loose`` and ``standard``, ``block`` in
``strict``, and any level a project sets there wins over its profile. It is
injected at the landing only under ``docs.onboarding: incremental``, so a
project that sets neither key lands exactly as before (state_model.md, the
docs gates).

**Built (ADR-016 D9, increment 4).** ``docs.adopt`` records an adoption of
existing documentation, written by ``invariant docs adopt`` (cli.md):

.. code:: yaml

   docs:
     adopt:
       mode: null                   # null | in_place | copy
       source: null                 # required with a mode

Null, the default, adopts nothing, and a project setting neither key
behaves exactly as before. Refused at load, naming it: an unknown key under
``docs.adopt``, a mode outside the two, a mode with no source and a source
with no mode (each would load and adopt nothing), and a source that is not
one line. The source is relative to the root ``records.docs`` names, the
repo's or the store's, and a ``..`` climbing out of it is refused. Under
``copy`` it may instead be absolute: a source outside both roots is recorded
as given (D8). Under ``in_place`` an absolute source is refused, because
``paths.docs`` is pointed at it and a path key cannot be absolute (ADR-014
D1), and the source must be ``paths.docs`` itself, spelled either way, or the
mode would say one location while the docs resolve to another. ``docs adopt``
also writes ``docs.format``, the format it detected in the source.

**Levels and pages** (:need:`DEC_ADR_047_D1`, :need:`DEC_ADR_047_D2`). ``docs.levels`` is null for the eight levels
of the template, or a list that replaces them whole: each entry has an ``id`` and a ``folder`` and may give
``title``, ``question``, ``type``, ``drawing`` and ``required``. ``docs.pages.max_lines`` is the most lines a page
may have, 500 by default, null for no limit.

.. code:: yaml

   docs:
     levels: null                   # the eight of the template
     pages:
       max_lines: 500
